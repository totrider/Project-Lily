using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// The walking machine (rules of <see cref="OverlayWindow"/>): a chest on four legs with one great eye. It plays drawn moves
/// (assets/sprites/walker, written by Art/Pipeline/lily_chest_export.py), rolls, walks and turns round, holds a thing and tosses it over. What
/// it does and when is its owner's (Brain.Walker.cs). One window over the ground of the whole screen, of which only the machine is let
/// through; it takes clicks. Its pictures are loaded when it comes and let go when it leaves.
/// </summary>
public partial class WalkerWindow : OverlayWindow
{
    public const string Dir = "res://assets/sprites/walker";
    const float High = 190;                                  // art px of room above the ground (what it tosses goes over her head)
    static readonly bool Headless = DisplayServer.GetName() == "headless";
    static readonly Color[] DustTones = { new("dcd0ba"), new("cebea6") };
    static readonly Color Light = new("8aecb0");

    protected override bool CatchesClicks => true;

    /// <summary>One move: which picture each frame is, how long a frame shows (s), the ground each covers (art px).</summary>
    public sealed class Clip
    {
        public string Name = "";
        public float Frame;
        public bool Loop;
        public Vector2I Cell, At, OverCell, OverAt;
        public int Cols, OverCols;
        public int[] Order = Array.Empty<int>(), OverOrder = Array.Empty<int>();
        public Rect2I[] Boxes = Array.Empty<Rect2I>();
        public float[]? Go;
        public Vector2I?[]? Item;
        public bool Over;
        public int Count => Order.Length;
        public float Seconds => Count * Frame;
        public float Ground => Go?.Sum() ?? 0;
    }

    sealed class Bit { public Vector2 At, Vel; public float Age, Life, Size; public Color Colour; }

    readonly Painter _painter;
    readonly RandomNumberGenerator _dice = new();
    readonly List<Bit> _bits = new();
    readonly Dictionary<string, Texture2D> _sheets = new();
    readonly Dictionary<string, Vector2> _points = new();
    readonly Dictionary<string, float> _numbers = new();
    public IReadOnlyDictionary<string, Clip> Clips { get; }
    /// <summary>The frames of "spit" at which a coin leaves its snout.</summary>
    public int[] CoinFrames { get; } = Array.Empty<int>();

    Clip? _clip;
    Action? _done, _arrived;
    float _time, _rate = 1, _ground, _from, _dust, _ring = -1;
    bool _back, _shown;
    int _frame = -1;
    string _drive = "";                                      // "" | "launch" | "roll" | "brake" | "walk"
    float _target;
    bool _away;                                              // it rolls on out of the picture
    Rect2 _region;
    Vector2 _tossFrom, _ringAt;
    Func<Vector2>? _tossTo;
    Action? _caught;
    float _toss;

    public bool InUse { get; private set; }
    /// <summary>The middle of its feet (desktop px).</summary>
    public float X { get; private set; }
    /// <summary>It faces right (all of it is mirrored; seen from the front its tail is on the left then).</summary>
    public bool Right { get; private set; }
    /// <summary>Seen from the front, not from the side.</summary>
    public bool Front { get; private set; }
    public string Playing => _clip?.Name ?? "";
    public bool Rolling => _drive is "launch" or "roll" or "brake";
    public bool Moving => _drive.Length > 0;
    public float Speed { get; set; } = 1;
    /// <summary>What it holds in the moves of the gift.</summary>
    public Texture2D? Item { get; set; }
    public bool Loaded => Clips.Count > 0;
    /// <summary>Clicked: true = with the right button.</summary>
    public event Action<bool>? Clicked;

    static float Art => BodySprite.ArtScale;

    public WalkerWindow()
    {
        _painter = new Painter { Of = this, TextureFilter = CanvasItem.TextureFilterEnum.Nearest, Visible = false };
        AddChild(_painter);
        SetProcess(false);
        _dice.Randomize();
        var clips = new Dictionary<string, Clip>();
        Clips = clips;
        if (Json.ParseString(FileAccess.GetFileAsString($"{Dir}/walker.json")) is not { VariantType: Variant.Type.Dictionary } parsed) return;
        var d = parsed.AsGodotDictionary();
        foreach (var (name, v) in d["points"].AsGodotDictionary())
        {
            if (name.AsString() == "coins") { CoinFrames = v.AsGodotArray().Select(x => x.AsInt32()).ToArray(); continue; }
            if (v.VariantType == Variant.Type.Array) { var a = v.AsGodotArray(); _points[name.AsString()] = new Vector2(a[0].AsSingle(), a[1].AsSingle()); }
            else _numbers[name.AsString()] = v.AsSingle();
        }
        static Vector2I Pair(Variant v) { var a = v.AsGodotArray(); return new Vector2I(a[0].AsInt32(), a[1].AsInt32()); }
        static int[] Row(Variant v) => v.AsGodotArray().Select(x => x.AsInt32()).ToArray();
        foreach (var (name, v) in d["clips"].AsGodotDictionary())
        {
            var c = v.AsGodotDictionary();
            var clip = new Clip
            {
                Name = name.AsString(), Frame = c["ms"].AsInt32() / 1000f, Loop = c["loop"].AsBool(), Cell = Pair(c["cell"]), At = Pair(c["at"]), Cols = c["cols"].AsInt32(), Order = Row(c["order"]),
                Boxes = c["boxes"].AsGodotArray().Select(b => { var a = Row(b); return new Rect2I(a[0], a[1], a[2], a[3]); }).ToArray(),
                Go = c.ContainsKey("go") ? c["go"].AsGodotArray().Select(x => x.AsSingle()).ToArray() : null,
                Item = c.ContainsKey("item") ? c["item"].AsGodotArray().Select(x => x.VariantType == Variant.Type.Array ? Pair(x) : (Vector2I?)null).ToArray() : null,
            };
            if (c.ContainsKey("over"))
            {
                var o = c["over"].AsGodotDictionary();
                (clip.Over, clip.OverCell, clip.OverAt, clip.OverCols, clip.OverOrder) = (true, Pair(o["cell"]), Pair(o["at"]), o["cols"].AsInt32(), Row(o["order"]));
            }
            clips[clip.Name] = clip;
        }
    }

    IEnumerable<(string Key, string Path)> Files => Clips.Values.SelectMany(c => c.Over ? new[] { c.Name, c.Name + "_over" } : new[] { c.Name }).Select(n => (n, $"{Dir}/{n}.png"));

    /// <summary>All its pictures are there.</summary>
    public bool Complete => Loaded && Files.All(f => ResourceLoader.Exists(f.Path));
    /// <summary>Its pictures are in memory (only while it is here).</summary>
    public int Held => _sheets.Count;

    /// <summary>It is due soon: its pictures are loaded meanwhile, off the main thread.</summary>
    public void Prepare() => Ahead.Ask(Files.Select(f => f.Path));

    /// <summary>A number of the drawings (art px, frames): "sync_apart", "gift_apart", "ring", "top".</summary>
    public float Number(string name) => _numbers.GetValueOrDefault(name);

    /// <summary>A place on it (desktop px): "meet" (its open hand), "eye", "eye_front", "snout", "give".</summary>
    public Vector2 Point(string name) => Place(_points.GetValueOrDefault(name));

    Vector2 Place(Vector2 art) => new(X + (Right ? -1 : 1) * art.X * Art, _ground + art.Y * Art);

    /// <summary>Over its lid: where its speech bubble hangs.</summary>
    public Vector2I Head => (Vector2I)new Vector2(X + (Front ? 0 : (Right ? -12 : 12) * Art), _ground + Number("top") * Art);

    /// <summary>How much ground it needs to get up to speed and to stop again (desktop px); less than that and it walks.</summary>
    public float RollLeast => (Clips["launch"].Ground + Clips["brake"].Ground) * Art;
    /// <summary>Seconds it takes to roll so far (desktop px), from standing to standing.</summary>
    public float RollSeconds(float far) => Clips["launch"].Seconds + Clips["brake"].Seconds + Math.Max(0, far - RollLeast) / RollSpeed;
    static float PerSecond(Clip c) => c.Ground / c.Seconds * Art;
    public float RollSpeed => PerSecond(Clips["roll"]);

    // ---- coming and going ------------------------------------------------------------------------

    /// <summary>It is there from now on, on the ground of this screen, standing at <paramref name="x"/> (which may lie outside of it).</summary>
    public void Begin(Rect2I screen, float x, bool right)
    {
        PutAway();
        var generation = Restart();
        foreach (var (key, path) in Files) _sheets[key] = Ahead.Take(path);
        (InUse, X, Right, Front, _ground) = (true, x, right, false, screen.End.Y);
        var high = (int)(High * Art);
        var fit = Fit(new Rect2I(screen.Position.X, screen.End.Y - high, screen.Size.X, high + 4 * (int)Art));      // (a foot presses in by a row)
        Position = fit.Position;
        Size = fit.Size;
        Rest();
        SetProcess(true);
        Reveal(generation);
    }

    async void Reveal(int generation)
    {
        if (!Headless && !await Settle(generation)) return;
        _painter.Visible = _shown = true;
        Refresh();
    }

    public void PutAway()
    {
        if (!InUse) return;
        InUse = false;
        Cancel();
        (_clip, _done, _arrived, _drive, _tossTo, _caught, Item, _ring, _frame) = (null, null, null, "", null, null, null, -1, -1);
        _bits.Clear();
        _sheets.Clear();
        SetProcess(false);
        _shown = false;
        Hold();
        MousePassthrough = true;
        _painter.Visible = false;
        Size = IdleSize;
    }

    protected override void Hold()
    {
        _region = default;
        base.Hold();
    }

    // ---- what it does ----------------------------------------------------------------------------

    /// <summary>One of its moves, in place of what it was doing. A move that repeats never says it is done.</summary>
    public void Play(string name, Action? done = null, bool backwards = false, float rate = 1)
    {
        _drive = "";
        _arrived = null;
        Start(name, done, backwards, rate);
    }

    void Start(string name, Action? done, bool backwards = false, float rate = 1)
    {
        if (!InUse || !Clips.TryGetValue(name, out var clip)) return;
        (_clip, _done, _back, _rate, _time, _frame, _from) = (clip, done, backwards, rate, 0, -1, X);
        Show(0);
    }

    /// <summary>It stands and waits, as it is turned now.</summary>
    public void Rest() => Play(Front ? "calm" : "still");

    /// <summary>Round to the front.</summary>
    public void FaceFront(Action? done = null)
    {
        if (Front) { Rest(); done?.Invoke(); return; }
        Play("turn", () => { Front = true; Rest(); done?.Invoke(); }, true);
    }

    /// <summary>Round to one side, by way of the front if need be.</summary>
    public void FaceSide(bool right, Action? done = null)
    {
        if (!Front && Right == right) { if (Playing != "still") Rest(); done?.Invoke(); return; }
        if (!Front) { FaceFront(() => FaceSide(right, done)); return; }
        var other = Right != right;
        Right = right;
        Front = false;
        Play(other ? "turn_other" : "turn", () => { Rest(); done?.Invoke(); });
    }

    /// <summary>The move that comes next ("give") turns it to the side as it goes.</summary>
    public void TurnedToHer() => Front = false;

    /// <summary>Rolls the way it faces to <paramref name="x"/>; too near for that, it walks. <paramref name="fast"/>: it is at full speed already.</summary>
    public void RollTo(float x, Action? arrived = null, bool fast = false)
    {
        if (!fast && Math.Abs(x - X) < RollLeast) { WalkTo(x, arrived); return; }
        (_target, _away, _arrived) = (x, false, arrived);
        Drive(fast ? "roll" : "launch");
    }

    /// <summary>Rolls off the way it faces, out of the picture.</summary>
    public void RollAway(Action? gone = null)
    {
        (_away, _arrived) = (true, gone);
        _target = Right ? Position.X + Size.X + 130 * Art : Position.X - 130 * Art;
        Drive("launch");
    }

    public void WalkTo(float x, Action? arrived = null)
    {
        if (Math.Abs(x - X) < 2 * Art) { Rest(); arrived?.Invoke(); return; }
        (_target, _arrived) = (x, arrived);
        Drive("walk");
    }

    void Drive(string how)
    {
        Front = false;
        _drive = how;
        Start(how, null);
    }

    void Arrive()
    {
        var then = _arrived;
        (_drive, _arrived) = ("", null);
        if (!_away) Rest();
        _away = false;
        then?.Invoke();
    }

    /// <summary>What it holds flies over to somewhere that may move.</summary>
    public void Toss(Func<Vector2> to, Action caught)
    {
        (_tossFrom, _tossTo, _caught, _toss) = (Point("give"), to, caught, 0);
    }

    /// <summary>What was in the air is gone (she was called away).</summary>
    public void Drop() => (_tossTo, _caught, Item) = (null, null, null);

    /// <summary>A ring of light goes out from a place.</summary>
    public void Ring(Vector2 at) => (_ringAt, _ring) = (at, 0);

    /// <summary>The frame of the move it is at.</summary>
    public int Frame => Math.Max(0, _frame);

    void Show(int frame)
    {
        if (_frame == frame) return;
        _frame = frame;
        _painter.QueueRedraw();
    }

    // ---- frame by frame --------------------------------------------------------------------------

    public override void _Process(double delta)
    {
        if (_clip == null) return;
        var dt = (float)Math.Clamp(delta, 0.001, 0.05) * Speed;
        _time += dt * _rate;
        Move(dt);
        if (!InUse || _clip == null) return;
        var n = (int)(_time / _clip.Frame);
        if (_clip.Loop) Show(n % _clip.Count);
        else if (n < _clip.Count) Show(_back ? _clip.Count - 1 - n : n);
        else if (_drive.Length == 0)
        {
            Show(_back ? 0 : _clip.Count - 1);
            var done = _done;
            _done = null;
            done?.Invoke();
            if (!InUse) return;
        }
        if (_tossTo != null && (_toss += dt / 0.32f) >= 1)
        {
            var caught = _caught;
            Drop();
            caught?.Invoke();
            if (!InUse) return;
        }
        if (_ring >= 0 && (_ring += dt / 0.45f) >= 1) _ring = -1;
        foreach (var b in _bits)
        {
            b.Age += dt;
            b.At += b.Vel * dt;
            b.Vel *= Mathf.Exp(-dt * 3);
        }
        _bits.RemoveAll(b => b.Age >= b.Life);
        Refresh();
    }

    void Move(float dt)
    {
        if (_drive.Length == 0 || _clip is not { Go: { } go } clip) return;
        var way = Right ? 1 : -1;
        _painter.QueueRedraw();
        if (_drive is "launch" or "brake")
        {
            var at = Math.Min(_time / clip.Frame, clip.Count);
            var whole = (int)at;
            X = _from + way * Art * (go.Take(whole).Sum() + (whole < clip.Count ? go[whole] * (at - whole) : 0));
            if (whole > 6) Dust(dt, go[Math.Min(whole, clip.Count - 1)]);
            if (at < clip.Count) return;
            if (_drive == "launch") { Drive("roll"); return; }
            X = _target;
            Arrive();
            return;
        }
        var left = (_target - X) * way;
        var stop = _drive == "roll" && !_away ? Clips["brake"].Ground * Art : 0;
        var step = PerSecond(clip) * dt;
        if (_drive == "roll") Dust(dt * 0.35f, 9);
        if (left - step > stop) { X += way * step; return; }
        X = _target - way * stop;
        if (stop > 0) Drive("brake"); else Arrive();
    }

    void Dust(float dt, float ground)
    {
        if (ground < 1 || (_dust -= dt) > 0) return;
        _dust = Effects.Every(0.035f);
        var way = Right ? 1 : -1;
        var from = _drive == "brake" ? -24 : 34;             // brakes with its front wheels, digs in with the hind ones
        _bits.Add(new Bit
        {
            At = new Vector2(X - way * (from + _dice.RandfRange(-8, 8)) * Art, _ground - 2 * Art), Vel = new Vector2(way * (_drive == "brake" ? 1 : -1) * _dice.RandfRange(10, 45), -_dice.RandfRange(6, 30)) * Art,
            Life = _dice.RandfRange(0.3f, 0.7f), Size = _dice.RandfRange(2, 4.5f), Colour = DustTones[_dice.RandiRange(0, 1)],
        });
    }

    Vector2? ItemAt => _tossTo is { } to
        ? new Vector2(Mathf.Lerp(_tossFrom.X, to().X, _toss), Mathf.Lerp(_tossFrom.Y, to().Y, _toss) - 10 * Art * Mathf.Sin(_toss * Mathf.Pi))
        : Item != null && _clip?.Item is { } places && places[Frame] is { } at ? Place(at + new Vector2(0.5f, 0.5f)) : null;

    /// <summary>Where the machine itself is just now (desktop px).</summary>
    public Rect2 Body
    {
        get
        {
            if (_clip == null) return default;
            var box = _clip.Boxes[_clip.Order[Frame]];
            var a = Place(box.Position);
            var z = Place(box.End);
            return new Rect2(Math.Min(a.X, z.X), a.Y, Math.Abs(z.X - a.X), z.Y - a.Y);
        }
    }

    void Refresh()
    {
        if (!InUse || !_shown || _clip == null) return;
        if (_tossTo != null || _ring >= 0 || _bits.Count > 0) _painter.QueueRedraw();
        MousePassthrough = false;
        // no larger than what shows: this window can be clicked, so what is under it must stay within reach
        var box = Body.Grow(4 * Art);
        if (Moving) box = box.GrowIndividual(16 * Art, 0, 16 * Art, 0);
        if (ItemAt is { } item) box = box.Merge(new Rect2(item - Vector2.One * 14 * Art, Vector2.One * 28 * Art));
        if (_ring >= 0) box = box.Merge(new Rect2(_ringAt - Vector2.One * 56 * Art, Vector2.One * 112 * Art));
        foreach (var b in _bits) box = box.Merge(new Rect2(b.At - Vector2.One * 6 * Art, Vector2.One * 12 * Art));
        const int step = 16;
        var (a, z) = (((box.Position - Position) / step).Floor() * step, ((box.End - Position) / step).Ceil() * step);
        var want = new Rect2(a, z - a).Intersection(new Rect2(Vector2.Zero, Size));
        if (want.Size.X < 3 || want.Size.Y < 3) { if (_region.Size != Vector2.Zero) Hold(); return; }
        if (want == _region) return;
        _region = want;
        DisplayServer.WindowSetMousePassthrough(new[] { want.Position, new Vector2(want.End.X, want.Position.Y), want.End, new Vector2(want.Position.X, want.End.Y) }, GetWindowId());
    }

    public override void _Input(InputEvent e)
    {
        if (e is InputEventMouseButton { Pressed: true, ButtonIndex: MouseButton.Left or MouseButton.Right } click)
            Click(click.Position + Position, click.ButtonIndex == MouseButton.Right);
    }

    /// <summary>A click at a place in desktop pixels (the mouse, or a test).</summary>
    public void Click(Vector2 place, bool right = false)
    {
        if (InUse && Body.HasPoint(place)) Clicked?.Invoke(right);
    }

    sealed partial class Painter : Node2D
    {
        public WalkerWindow Of = null!;

        void Cell(string sheet, Vector2I cell, Vector2I at, int cols, int n)
        {
            if (Of._sheets.GetValueOrDefault(sheet) is { } picture)
                DrawTextureRectRegion(picture, new Rect2(at, cell), new Rect2(new Vector2(n % cols, n / cols) * cell, cell));
        }

        public override void _Draw()
        {
            if (Of._clip is not { } clip) return;
            foreach (var b in Of._bits)
            {
                var (p, half) = (((b.At - Of.Position) / Art).Round(), (int)Math.Round(b.Size * (0.6f + 0.6f * b.Age / b.Life)));
                for (var y = -half; y <= half; y++)
                {
                    var wide = (int)Math.Round(Math.Sqrt(half * half - y * y));
                    DrawRect(new Rect2((p + new Vector2(-wide, y)) * Art, new Vector2(wide * 2 + 1, 1) * Art), b.Colour with { A = 0.85f * (1 - b.Age / b.Life) });
                }
            }
            var foot = (new Vector2(Of.X, Of._ground) - Of.Position).Round();
            void Turned() => DrawSetTransform(foot, 0, new Vector2(Of.Right ? -Art : Art, Art));
            Turned();
            Cell(clip.Name, clip.Cell, clip.At, clip.Cols, clip.Order[Of.Frame]);
            DrawSetTransform(Vector2.Zero);
            if (Of.Item is { } thing && Of.ItemAt is { } at)
            {
                var size = thing.GetSize() * Art;
                DrawTextureRect(thing, new Rect2((at - Of.Position - size / 2).Round(), size), false);
                if (Of._tossTo == null && clip.Over) { Turned(); Cell(clip.Name + "_over", clip.OverCell, clip.OverAt, clip.OverCols, clip.OverOrder[Of.Frame]); DrawSetTransform(Vector2.Zero); }
            }
            if (Of._ring < 0) return;
            var r = 8 + 45 * Of._ring;
            var middle = ((Of._ringAt - Of.Position) / Art).Round();
            var count = (int)(r * Mathf.Tau);
            for (var i = 0; i < count; i++)
            {
                var a = i * Mathf.Tau / count;
                if (Of._ring > 0.55f && Mathf.Sin(a * 9) < 0) continue;
                DrawRect(new Rect2((middle + Vector2.FromAngle(a) * r).Round() * Art, Vector2.One * Art), Light);
            }
        }
    }
}
