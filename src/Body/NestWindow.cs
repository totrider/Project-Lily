using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>What is on the pictures of the baby dinosaurs (assets/data/dinos.json, written by Art/Pipeline/lily_dino_export.py, which explains it).</summary>
public sealed class DinoArt
{
    public sealed record Baby(string Id, Vector2 Mouth, Vector2? Cap, Rect2 Box);

    public Dictionary<string, (int First, int Count)> Frames { get; } = new();
    public Dictionary<string, Baby> Babies { get; } = new();

    static DinoArt? _loaded;
    public static DinoArt Load() => _loaded ??= Read();

    static DinoArt Read()
    {
        var art = new DinoArt();
        var parsed = Json.ParseString(FileAccess.GetFileAsString("res://assets/data/dinos.json"));
        if (parsed.VariantType != Variant.Type.Dictionary) return art;
        static float[] Row(Variant v) => v.AsGodotArray().Select(x => x.AsSingle()).ToArray();
        var d = parsed.AsGodotDictionary();
        foreach (var (name, v) in d["frames"].AsGodotDictionary()) { var a = Row(v); art.Frames[name.AsString()] = ((int)a[0], (int)a[1]); }
        foreach (var (name, v) in d["babies"].AsGodotDictionary())
        {
            var b = v.AsGodotDictionary();
            var (mouth, box) = (Row(b["mouth"]), Row(b["box"]));
            var cap = b["cap"].VariantType == Variant.Type.Array ? Row(b["cap"]) : null;
            art.Babies[name.AsString()] = new Baby(name.AsString(), new Vector2(mouth[0], mouth[1]), cap == null ? null : new Vector2(cap[0], cap[1]), new Rect2(box[0], box[1], box[2], box[3]));
        }
        return art;
    }
}

/// <summary>
/// The dinosaur's egg and the baby out of it (rules of <see cref="OverlayWindow"/>): the egg stands in the crater, stirs, cracks and hatches;
/// the baby hops out, keeps near her wherever she goes, runs off and comes back with something in its mouth, and one day trots away for good.
/// When it does what is its owner's (Brain.Dino.cs). One window over the ground of one screen, of which only what is there is let through;
/// egg and baby take clicks. A frame callback only while it is here.
/// </summary>
public partial class NestWindow : OverlayWindow
{
    protected override bool CatchesClicks => true;

    static readonly Vector2 Cell = new(56, 46), NestCell = new(50, 52);
    const float Base = 44, NestBase = 46, Middle = 28;      // ground rows, and the middle of a baby's cell (art px)
    const int Row = 10, HalfAt = 15, CapAt = 16;
    const float High = 190;                                 // what it tosses goes over her head
    const float WalkCycle = 13.33f, RunCycle = 18.33f;      // ground a stride covers without the feet sliding
    const float WalkPace = 30, RunPace = 92;                // art px a second
    static readonly bool Headless = DisplayServer.GetName() == "headless";

    sealed record Act(float Seconds, Action<float> Step, Action? End);
    sealed class Bit { public Vector2 At, Vel; public float Age, Life; public Color Colour; public bool Heart; }

    readonly Painter _painter;
    readonly RandomNumberGenerator _dice = new();
    readonly Queue<Act> _acts = new();
    readonly List<Bit> _bits = new();
    Texture2D? _sheet, _nest;
    DinoArt _art = DinoArt.Load();
    DinoArt.Baby? _baby;
    float _act, _idle, _stir, _stride, _hop = 6;
    bool _shown;
    Rect2 _region, _last;
    Rect2I _screen;
    float _ground;                                          // desktop px

    // what shows (desktop px and art px)
    int _egg = -1, _tilt = 2;                               // the egg's stage, and which of its five tilts
    float _eggUp;
    bool _half, _capOn;
    Vector2 _cap;
    int _capTurn;
    string _pose = "";                                      // "" = no baby to be seen
    int _frame;
    bool _right;                                            // it looks right (the drawings look left)
    float _x, _up;
    int _side = -1;
    Vector2 _tossFrom;
    Func<Vector2>? _tossTo;
    Action? _caught;
    float _toss;
    Texture2D? _tossed;

    public bool InUse { get; private set; }
    public string Id => _baby?.Id ?? "";
    /// <summary>The egg's (and the empty shell's) place on the ground.</summary>
    public Vector2 Foot { get; private set; }
    /// <summary>"egg", "hatch", "hello" (out of the shell, acting), "follow", "away" (gone to fetch something), "back" (on its way with it), "bye", "gone"; "" = nothing here.</summary>
    public string State { get; private set; } = "";
    /// <summary>0 = whole, 1 = cracked, 2 = eyes look out; -1 = no egg any more.</summary>
    public int Stage => _egg;
    /// <summary>The lower half of the shell lies there.</summary>
    public bool ShellThere => _half;
    public bool BabyThere => InUse && _pose.Length > 0;
    public float BabyX => _x;
    public bool BabyRight => _right;
    public string Pose => _pose;
    /// <summary>What it has in its mouth.</summary>
    public Texture2D? Item { get; set; }
    public float Speed { get; set; } = 1;
    /// <summary>False while something else has the egg's place.</summary>
    public bool Out { get; set; } = true;
    public Rect2I ScreenArea => _screen;
    /// <summary>Where she is: the middle of her (desktop px) and her screen.</summary>
    public Func<(float X, Rect2I Screen)>? Her { get; set; }
    public event Action? EggClicked;
    public event Action? BabyClicked;
    /// <summary>"cap" (the top flies off), "hello" (it looks over the rim), "out" (it stands on the ground), "gone" (off to fetch), "back" (beside her with it), "look" (one last look back), "bye".</summary>
    public event Action<string>? Moment;
    /// <summary>Every frame while it is here (seconds).</summary>
    public event Action<double>? Stepped;

    static float Art => BodySprite.ArtScale;
    /// <summary>The drawings of the scene have her on the egg's left.</summary>
    float Way => _side < 0 ? 1 : -1;

    public NestWindow()
    {
        _painter = new Painter { Of = this, TextureFilter = CanvasItem.TextureFilterEnum.Nearest, Visible = false };
        AddChild(_painter);
        SetProcess(false);
        _dice.Randomize();
    }

    /// <summary>All the pictures for this one are there.</summary>
    public bool Has(string id) => _art.Babies.ContainsKey(id) && _art.Frames.Count > 0 && BodySprite.Part($"meteor_baby{id}_00.png") != null && BodySprite.Part($"meteor_nest{id}_00.png") != null;

    // ---- coming and going ------------------------------------------------------------------------

    /// <summary>The egg stands here now: it has popped up out of the broken stone.</summary>
    public void Begin(string id, Vector2 foot, Rect2I screen)
    {
        if (!Has(id)) return;
        PutAway();
        (_baby, _sheet, _nest) = (_art.Babies[id], BodySprite.Part($"meteor_baby{id}_00.png"), BodySprite.Part($"meteor_nest{id}_00.png"));
        (Foot, InUse, State, _egg, _tilt, _eggUp, _half, _capOn, _pose, Item, Out) = (foot, true, "egg", 0, 2, 0, false, false, "", null, true);
        (_stir, _side) = (_dice.RandfRange(2, 4), -1);
        Cover(screen);
        Do(0.42f, t => _eggUp = 16 * 4 * t * (1 - t));
        Do(0.16f, t => _eggUp = 3 * 4 * t * (1 - t), () => _eggUp = 0);
    }

    void Cover(Rect2I screen)
    {
        var generation = Restart();
        _painter.Visible = _shown = false;
        Hold();
        (_screen, _ground) = (screen, screen.End.Y);
        var high = (int)(High * Art);
        var fit = Fit(new Rect2I(screen.Position.X, screen.End.Y - high, screen.Size.X, high));
        Position = fit.Position;
        Size = fit.Size;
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
        (InUse, State, _pose, _egg, _half, _capOn, Item) = (false, "", "", -1, false, false, null);
        Cancel();
        Drop();
        _acts.Clear();
        _bits.Clear();
        SetProcess(false);
        _shown = false;
        Hold();
        MousePassthrough = true;
        _painter.Visible = false;
        Size = IdleSize;
    }

    protected override void Hold()
    {
        (_region, _last) = (default, default);
        base.Hold();
    }

    // ---- acting: one thing after the other -------------------------------------------------------

    void Do(float seconds, Action<float> step, Action? end = null) => _acts.Enqueue(new Act(seconds, step, end));
    void Now(Action act) => _acts.Enqueue(new Act(0, _ => { }, act));
    void Stop() { _acts.Clear(); (_act, _up) = (0, 0); }

    void Show(string pose, int frame = 0) => (_pose, _frame) = (pose, frame);

    /// <summary>Something in the egg moves (<paramref name="hard"/>: under her, it lifts off the ground). It cannot when it is open.</summary>
    public void Stir(bool hard = false)
    {
        if (State != "egg" || _acts.Count > 0) return;
        Do(0.6f, t =>
        {
            _tilt = 2 + (int)Mathf.Round(Mathf.Sin(t * Mathf.Tau * 2) * 2 * (1 - 0.5f * t));
            _eggUp = hard ? Mathf.Round(3 * Math.Abs(Mathf.Sin(t * Mathf.Tau))) : 0;
        }, () => (_tilt, _eggUp) = (2, 0));
    }

    /// <summary>How far the egg is off the ground just now (art px): she sits on it.</summary>
    public float EggUp => _eggUp;

    public void Crack()
    {
        if (_egg == 0) _egg = 1;
        Refresh();
    }

    /// <summary>Time to come out. <paramref name="side"/>: where she is (-1 = left of it), that way it looks.</summary>
    public void Hatch(int side)
    {
        if (State != "egg") return;
        Stop();
        (State, _side, _right, _egg, _tilt, _eggUp) = ("hatch", side, side > 0, 1, 2, 0);
        void Shake(float seconds, float hop) => Do(seconds, t =>
        {
            _tilt = 2 + (int)Mathf.Round(Mathf.Sin(t * seconds * 26) * 2);
            _eggUp = Mathf.Round(hop * Math.Abs(Mathf.Sin(t * seconds * 13)));
        }, () => (_tilt, _eggUp) = (2, 0));
        Shake(0.8f, 2);
        Now(() => _egg = 2);                                                 // two eyes in the dark
        Do(0.9f, _ => { });
        Shake(0.35f, 1);
        Now(() => { (_egg, _half, _capOn, _x) = (-1, true, true, Foot.X); Crumbs(8); Moment?.Invoke("cap"); });
        var hat = _baby!.Cap;
        var rest = Foot + new Vector2((((hat?.X ?? 46) - Middle) * Way), (hat?.Y ?? 40) - Base) * Art;      // on its head, or on the ground behind it
        var from = Foot + new Vector2(0, -34) * Art;
        Do(0.5f, t =>
        {
            Show("rise", Math.Min(9, (int)(t * 10)));
            _cap = from.Lerp(rest, t) - new Vector2(0, 26 * Art * Mathf.Sin(Mathf.Pi * t));
            _capTurn = hat == null ? (int)(6 * t) : (int)(12 * t) % 12;
        }, () => { (_cap, _capTurn) = (rest, hat == null ? 6 : 0); Moment?.Invoke("hello"); });
        Do(2.4f, t =>                                                        // a look round
        {
            var q = (int)(t * 48);
            var pose = q is 9 or 10 or 11 or 16 or 17 ? 1 : q is > 20 and < 40 ? 3 : q % 12 < 3 ? 2 : 0;
            Show("peek", pose);
            if (hat != null) _cap = rest + new Vector2(pose == 3 ? -Way : 0, pose == 2 ? 1 : 0) * Art;
        });
        Do(0.2f, t => { Show("peek", t < 0.35f ? 4 : 5); if (hat != null) _cap = rest + new Vector2(0, t < 0.35f ? 1 : 2) * Art; });
        var land = Foot + new Vector2(30 * Way, -7) * Art;
        Do(0.55f, t =>                                                       // and out; its hat stays behind
        {
            Show("air", t < 0.5f ? 0 : 1);
            _x = Foot.X - 27 * Way * Art * t;
            _up = 22 * 4 * t * (1 - t);
            if (hat == null) return;
            _cap = new Vector2(Mathf.Lerp(rest.X, land.X, t), rest.Y + (land.Y - rest.Y) * t * t - 22 * Art * Mathf.Sin(Mathf.Pi * t));
            _capTurn = (int)(6 * t);
        }, () => { _up = 0; if (hat != null) (_cap, _capTurn) = (land, 6); State = "hello"; });
        Bend(3);
        Do(1.6f, t => Stand((int)(t * 32)), () => { if (State == "hello") { State = "follow"; Moment?.Invoke("out"); } });
        Refresh();
    }

    /// <summary>It lands: down and up again.</summary>
    void Bend(int deep) => Do(0.05f * (deep + 1), t => { var d = deep - (int)(t * (deep + 1)); if (d > 0) Show("squash", d - 1); else Show("idle"); });

    void Stand(int tick) => Show(tick % 40 is 14 or 15 ? "blink" : "idle", tick % 40 is 14 or 15 ? 0 : tick / 2 % 8);

    /// <summary>It hops on the spot for joy.</summary>
    public void Joy(int hops = 1)
    {
        if (State is not ("follow" or "hello") || _acts.Count > 0) return;
        for (var i = 0; i < hops; i++)
        {
            Do(0.38f, t => { Show("air", t < 0.5f ? 0 : 1); _up = 8 * 4 * t * (1 - t); }, () => _up = 0);
            Bend(2);
        }
        Now(() => Love(1));
    }

    public void Love(int count)
    {
        var head = new Vector2(_x + (_right ? 1 : -1) * 6 * Art, _ground - 42 * Art);
        for (var i = 0; i < Effects.Few(count); i++)
            _bits.Add(new Bit { At = head + new Vector2(_dice.RandfRange(-9, 9), -5 * i) * Art, Vel = new Vector2(_dice.RandfRange(-3, 3), -15) * Art, Life = 1.4f, Heart = true });
    }

    /// <summary>Hearts over the egg: it is warm now.</summary>
    public void EggLove()
    {
        for (var i = 0; i < 2; i++) _bits.Add(new Bit { At = Foot + new Vector2(_dice.RandfRange(-18, 18), -40 - 6 * i) * Art, Vel = new Vector2(0, -15) * Art, Life = 1.2f, Heart = true });
    }

    void Crumbs(int count)
    {
        for (var i = 0; i < Effects.Few(count); i++)
            _bits.Add(new Bit { At = Foot - new Vector2(_dice.RandfRange(-9, 9), 28) * Art, Vel = Vector2.FromAngle(-_dice.RandfRange(0.1f, 0.9f) * Mathf.Pi) * _dice.RandfRange(30, 80) * Art, Life = _dice.RandfRange(0.3f, 0.6f), Colour = new Color("f2e4c8") });
    }

    /// <summary>The empty shell lies there, both halves of it, or she has it.</summary>
    public void ShowShell(bool there)
    {
        (_half, _capOn) = (there, there);
        Refresh();
    }

    /// <summary>The middle of the empty shell (desktop px).</summary>
    public Vector2 ShellAt => Foot - new Vector2(0, 9 * Art);

    /// <summary>Off it runs, away from her, out of the picture. <see cref="Moment"/> says "gone".</summary>
    public void RunOff()
    {
        if (State != "follow") return;
        Stop();
        for (var i = 0; i < 2; i++) Do(0.16f, t => Show("squash", t < 0.5f ? 0 : 1));                  // it has an idea
        Do(0.35f, t => { Show("air", t < 0.5f ? 0 : 1); _up = 10 * 4 * t * (1 - t); }, () => (_up, State) = (0, "away"));
        var her = Her?.Invoke().X ?? _x;
        _right = _x > her || (Math.Abs(_x - her) < 2 && _x > _screen.GetCenter().X);
    }

    /// <summary>Here it is again, with something in its mouth.</summary>
    public void ComeBack(Texture2D item)
    {
        if (State != "gone") return;
        (Item, State, _right) = (item, "back", !_right);
        if (Her is { } her && her().Screen is var now && now != _screen) Cover(now);
        _x = _right ? _screen.Position.X - 30 * Art : _screen.End.X + 30 * Art;
        Show("run");
    }

    /// <summary>It trots away, looks back once, and is gone.</summary>
    public void Leave()
    {
        if (State is not ("follow" or "back")) return;
        Stop();
        State = "bye";
        var her = Her?.Invoke().X ?? _x;
        _right = _x > her;
        var room = _right ? _screen.End.X - _x : _x - _screen.Position.X;
        var from = _x;
        var far = Math.Max(0, Math.Min(80 * Art, room - 40 * Art)) * (_right ? 1 : -1);
        if (Math.Abs(far) > 4 * Art) Do(Math.Abs(far) / (42 * Art), t => Go(from + far * t, false));
        Now(() => { _right = !_right; Love(1); Moment?.Invoke("look"); });
        Do(1.6f, t => Stand((int)(t * 32)), () => _right = !_right);
    }

    /// <summary>What it holds (or the shell) flies over to somewhere that may move.</summary>
    public void Toss(Texture2D picture, Vector2 from, Func<Vector2> to, Action caught)
    {
        (_tossed, _tossFrom, _tossTo, _caught, _toss) = (picture, from, to, caught, 0);
        SetProcess(InUse);
    }

    /// <summary>What was in the air is gone (she was called away): it is where it was before.</summary>
    public void Drop() => (_tossed, _tossTo, _caught) = (null, null, null);
    public bool Tossing => _tossed != null;

    /// <summary>The middle of what it has in its mouth (desktop px).</summary>
    public Vector2 ItemAt(Texture2D item)
    {
        var mouth = _baby!.Mouth;
        return new Vector2(_x + (mouth.X - item.GetWidth() / 2f - Middle) * Art * (_right ? -1 : 1), _ground + (mouth.Y - Base - _up) * Art);
    }

    // ---- frame by frame --------------------------------------------------------------------------

    /// <summary>A step along the ground; the feet keep up with it.</summary>
    void Go(float x, bool run)
    {
        _stride = (_stride + Math.Abs(x - _x) / Art / (run ? RunCycle : WalkCycle)) % 1;
        _x = x;
        Show(run ? "run" : "walk", (int)(_stride * 12) % 12);
    }

    public override void _Process(double delta)
    {
        if (!InUse) return;
        var dt = (float)Math.Clamp(delta, 0.001, 0.05) * Speed;
        if (_acts.Count > 0)
        {
            var act = _acts.Peek();
            _act += dt;
            act.Step(act.Seconds <= 0 ? 1 : Math.Min(1, _act / act.Seconds));
            if (_act >= act.Seconds)
            {
                _act = 0;
                if (_acts.Count > 0 && ReferenceEquals(_acts.Peek(), act)) _acts.Dequeue();
                act.End?.Invoke();
                if (!InUse) return;
            }
        }
        else if (State == "egg") { if ((_stir -= dt) <= 0) { _stir = _dice.RandfRange(2.5f, 6); Stir(); } }
        else Roam(dt);
        if (!InUse) return;
        if (_tossTo != null && (_toss += dt / 0.55f) >= 1)
        {
            var caught = _caught;
            Drop();
            caught?.Invoke();
            if (!InUse) return;
        }
        foreach (var b in _bits)
        {
            b.Age += dt;
            if (!b.Heart) b.Vel.Y += 260 * Art * dt;
            b.At += b.Vel * dt;
        }
        _bits.RemoveAll(b => b.Age >= b.Life);
        Refresh();
        Stepped?.Invoke(dt);
    }

    bool OffScreen => _x < _screen.Position.X - 30 * Art || _x > _screen.End.X + 30 * Art;

    void Roam(float dt)
    {
        if (State is "away" or "bye")
        {
            Go(_x + (_right ? 1 : -1) * (State == "away" ? RunPace : 42) * Art * dt, State == "away");
            if (!OffScreen) return;
            _pose = "";
            var bye = State == "bye";
            State = "gone";
            Moment?.Invoke(bye ? "bye" : "gone");
            return;
        }
        if (State is not ("follow" or "back") || Her == null) return;
        var (hers, screen) = Her();
        if (screen != _screen)                                              // she is on another monitor: over there after her
        {
            _right = screen.GetCenter().X > _screen.GetCenter().X;
            Go(_x + (_right ? 1 : -1) * RunPace * Art * dt, true);
            if (!OffScreen) return;
            Cover(screen);
            _x = _right ? screen.Position.X - 28 * Art : screen.End.X + 28 * Art;
            return;
        }
        // beside her, on the side it is on; at the very edge of the screen on the other
        const float gap = 42, slack = 14;                                    // (near enough for her to catch what it tosses without a step)
        var side = _x >= hers ? 1 : -1;
        var edge = 30 * Art;
        float Spot(int s) => hers + s * gap * Art;
        if (Spot(side) < screen.Position.X + edge || Spot(side) > screen.End.X - edge) side = -side;
        var to = Math.Clamp(Spot(side), screen.Position.X + edge, screen.End.X - edge);
        var off = to - _x;
        var moving = _pose is "walk" or "run";
        if (Math.Abs(off) > (moving ? 2 : slack) * Art)
        {
            _right = off > 0;
            var run = Math.Abs(off) > (_pose == "run" ? 30 : 110) * Art || State == "back" && Math.Abs(off) > 30 * Art;
            var step = (run ? RunPace : WalkPace) * Art * dt;
            Go(Math.Abs(off) <= step ? to : _x + Math.Sign(off) * step, run);
            _idle = 0;
            return;
        }
        _right = hers > _x;                                                 // it looks up at her
        if (State == "back") { State = "follow"; Moment?.Invoke("back"); return; }
        _idle += dt;
        Stand((int)(_idle * 20));
        if (_idle > _hop && Item == null) { (_idle, _hop) = (0, _dice.RandfRange(5, 14)); Joy(_dice.RandiRange(1, 2)); }
    }

    // ---- what is let through, and clicks --------------------------------------------------------

    Rect2? EggBox => InUse && _egg >= 0 && Out ? new Rect2(Foot - new Vector2(17, 42 + _eggUp) * Art, new Vector2(34, 42 + _eggUp) * Art) : null;

    /// <summary>What the baby takes up (desktop px); null = not to be seen.</summary>
    public Rect2? BabyBox
    {
        get
        {
            if (!BabyThere || _baby == null) return null;
            var b = _baby.Box;
            var left = _right ? 2 * Middle - b.End.X : b.Position.X;
            return new Rect2(_x + (left - Middle) * Art, _ground + (b.Position.Y - Base - _up) * Art, b.Size.X * Art, (Base - b.Position.Y + 1) * Art);
        }
    }

    void Refresh()
    {
        if (!InUse || !_shown) return;
        _painter.QueueRedraw();
        MousePassthrough = EggBox == null && !(BabyThere && State is "follow" or "back" or "hello");
        Rect2? box = null;
        void Add(Rect2 r) => box = box?.Merge(r) ?? r;
        if (EggBox is { } egg) Add(egg);
        if (_half && Out) Add(new Rect2(Foot - new Vector2(20, 24) * Art, new Vector2(40, 24) * Art));
        if (_capOn && Out) Add(new Rect2(_cap - Vector2.One * 18 * Art, Vector2.One * 36 * Art));
        if (BabyBox is { } baby) Add(baby.Grow(4 * Art));
        if (Item is { } item && BabyThere && !Tossing) Add(new Rect2(ItemAt(item) - item.GetSize() * Art / 2, item.GetSize() * Art));
        if (_tossed is { } flying) Add(new Rect2(Flying - flying.GetSize() * Art / 2, flying.GetSize() * Art));
        foreach (var b in _bits) Add(new Rect2(b.At - Vector2.One * 5 * Art, Vector2.One * 10 * Art));
        if (box is not { } now) { if (_region.Size != Vector2.Zero) Hold(); return; }
        now = now.Grow(2 * Art);
        var all = _last.Size == Vector2.Zero ? now : now.Merge(_last);       // (the picture comes a frame after the region)
        _last = now;
        const int step = 16;
        var (a, z) = (((all.Position - Position) / step).Floor() * step, ((all.End - Position) / step).Ceil() * step);
        var want = new Rect2(a, z - a).Intersection(new Rect2(Vector2.Zero, Size));
        if (want == _region) return;
        if (want.Size.X < 3 || want.Size.Y < 3) { if (_region.Size != Vector2.Zero) Hold(); return; }
        _region = want;
        DisplayServer.WindowSetMousePassthrough(new[] { want.Position, new Vector2(want.End.X, want.Position.Y), want.End, new Vector2(want.Position.X, want.End.Y) }, GetWindowId());
    }

    Vector2 Flying
    {
        get
        {
            if (_tossTo is not { } to) return _tossFrom;
            var (t, end) = (_toss, to());
            return _tossFrom.Lerp(end, t) - new Vector2(0, 26 * Art * 4 * t * (1 - t) * (1 - 0.5f * t));
        }
    }

    public override void _Input(InputEvent e)
    {
        if (e is InputEventMouseButton { ButtonIndex: MouseButton.Left, Pressed: true } click) Click(click.Position + Position);
    }

    /// <summary>A click at a place in desktop pixels (the mouse, or a test).</summary>
    public void Click(Vector2 place)
    {
        if (EggBox is { } egg && egg.HasPoint(place)) { EggClicked?.Invoke(); return; }
        if (State is not ("follow" or "back" or "hello") || BabyBox is not { } baby) return;
        if (Item is { } item && !Tossing) baby = baby.Merge(new Rect2(ItemAt(item) - item.GetSize() * Art / 2, item.GetSize() * Art));
        if (baby.Grow(3 * Art).HasPoint(place)) BabyClicked?.Invoke();
    }

    sealed partial class Painter : Node2D
    {
        public NestWindow Of = null!;

        void Cut(Texture2D? sheet, int cell, Vector2 size, Vector2 pivot, Vector2 at, bool mirrored)
        {
            if (sheet == null) return;
            DrawSetTransform((at - Of.Position).Round(), 0, new Vector2(mirrored ? -Art : Art, Art));
            DrawTextureRectRegion(sheet, new Rect2(-pivot, size), new Rect2(cell % Row * size.X, cell / Row * size.Y, size));
            DrawSetTransform(Vector2.Zero);
        }

        void Whole(Texture2D picture, Vector2 middle)
        {
            var size = picture.GetSize() * Art;
            DrawTextureRect(picture, new Rect2((middle - Of.Position - size / 2).Round(), size), false);
        }

        void Baby()
        {
            if (Of._pose.Length == 0) return;
            var (first, count) = Of._art.Frames[Of._pose];
            Cut(Of._sheet, first + Math.Clamp(Of._frame, 0, count - 1), Cell, new Vector2(Middle, Base), new Vector2(Of._x, Of._ground - Mathf.Round(Of._up) * Art), Of._right);
        }

        public override void _Draw()
        {
            if (!Of.InUse) return;
            var nest = new Vector2(NestCell.X / 2, NestBase);
            var inside = Of._pose is "rise" or "peek";
            if (inside) Baby();
            if (Of.Out)
            {
                if (Of._egg >= 0) Cut(Of._nest, Of._egg * 5 + Math.Clamp(Of._tilt, 0, 4), NestCell, nest, Of.Foot - new Vector2(0, Of._eggUp * Art), Of._side > 0 && Of._egg == 2);
                if (Of._half) Cut(Of._nest, HalfAt, NestCell, nest, Of.Foot, false);
                if (Of._capOn) Cut(Of._nest, CapAt + Of._capTurn % 12, NestCell, NestCell / 2, Of._cap, Of._right && inside);
            }
            if (!inside) Baby();
            if (Of.Item is { } item && Of.BabyThere && !Of.Tossing) Whole(item, Of.ItemAt(item));
            if (Of._tossed is { } flying) Whole(flying, Of.Flying);
            foreach (var b in Of._bits)
            {
                var p = ((b.At - Of.Position) / Art).Round() * Art;
                var fade = Math.Clamp(3 * (1 - b.Age / b.Life), 0, 1);
                if (!b.Heart) { DrawRect(new Rect2(p, Vector2.One * Art), b.Colour); continue; }
                void Px(int x, int y, int w, Color c) => DrawRect(new Rect2(p + new Vector2(x, y) * Art, new Vector2(w, 1) * Art), c with { A = fade });
                Color red = new("e84a6a"), dark = new("a82a4c");
                Px(-2, -2, 2, red); Px(1, -2, 2, red); Px(-2, -1, 5, red); Px(-1, 0, 3, dark); Px(0, 1, 1, dark);
                Px(-2, -2, 1, new Color("ffb0c0"));
            }
        }
    }
}
