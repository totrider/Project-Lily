using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// The bomb of the bomb flower, from her hands on (rules of <see cref="OverlayWindow"/>): over her head, its wick burning, through the
/// air, on the ground, the blast, the crater, and the gems that rain out of it and lie there until she gathers them or the user clicks
/// them. One window over the stretch of ground it all happens on. Only a gem takes a click, once the smoke has gone. A frame callback only while
/// something moves. Its owner (Brain.Bomb.cs) says what lies there and hears of the blast.
/// </summary>
public partial class BombWindow : OverlayWindow
{
    public sealed class Gem
    {
        public Texture2D Picture = null!;
        public string Find = "";                 // a find of hers; "" = a bit of gem, worth Drack
        public float X;                          // where it lies, or will (desktop px)
        public float Fly, High = 60, Late;       // 0 = in the ground, 1 = it lies there; how high it is thrown (art px); seconds until it is
        public bool Out = true;                  // false while something else has its place
        public float Gone = -1;                  // below 0 = still to be had, else how far it has been taken (0..1)
        public bool Lies => Fly >= 1 && Gone < 0;
    }

    protected override bool CatchesClicks => true;

    sealed class Bit { public Vector2 At, Vel; public float Age, Life, Fall; public int Smoke; public Color Colour; public Texture2D? Picture; }

    /// <summary>What the bomb is doing: "" (none), "held", "air", "lies", "blast" (and the smoke after it), "gems".</summary>
    public string State { get; private set; } = "";

    public const int Radius = 13;                // the bomb, art px (lily_bomb.py)
    public const int Wick = 34;                  // from its middle to the tip of its wick
    // the wick, as in lily_bomb.py (CURL): aside, and along from the bomb's middle
    static readonly Vector2[] Curl = Curve(new(0, 12.5f), new(3, 18), new(1.8f, 24), new(-3, 28), new(-1, 34));
    const int Stub = 11;                         // the point of it where the fire is at the bang: clear of the petals
    static readonly Color[] Cord = { new("a89468"), new("e4d8b4"), new("c8b88c") };
    static readonly Color CordLine = new("2c2010"), Char = new("241c20");
    static readonly Color[] Smoke = { new("d8d4d6"), new("bcb6bc"), new("9c96a0") };
    const int Steps = 9;                         // pictures of the blast
    const float StepSeconds = 0.085f, FlySeconds = 0.62f, GemSeconds = 0.8f, TakeSeconds = 0.4f;
    /// <summary>Seconds it lies there before it goes off.</summary>
    public const float LieSeconds = 1.8f;
    const float HoldSeconds = 4, LandSeconds = FlySeconds + Hop + Roll, Hop = 0.3f, Roll = 0.25f;     // how long it burns in her hands, and until it lies still
    static readonly bool Headless = DisplayServer.GetName() == "headless";
    static readonly Color[] Fire = { new("fffce0"), new("ffe470"), new("ffbc34"), new("f88c1c") };
    static readonly Color[] Glint = { new("ffffff"), new("d8f4ff"), new("fff2b0") };

    readonly Painter _painter;
    readonly Timer _glint = new() { OneShot = true };
    readonly RandomNumberGenerator _dice = new();
    readonly List<Bit> _bits = new();
    readonly Texture2D?[] _bomb = new Texture2D?[8], _hot = new Texture2D?[8], _warm = new Texture2D?[8], _white = new Texture2D?[8], _flame = new Texture2D?[6], _blast = new Texture2D?[Steps], _airBlast = new Texture2D?[Steps], _clods = new Texture2D?[3];
    readonly Texture2D? _crater;
    Vector2 _at, _from;
    float _high;                                 // how far above the ground it went off (a chest over her head); 0 = on it, with a crater
    float _clock, _to, _turn, _spin, _spark, _ground;
    float _burning, _burnt, _beat, _puff;        // seconds it has burnt; how much of the wick is gone (0..1); beats of the flash so far
    bool _inUse, _shown;
    Rect2 _region;

    public List<Gem> Gems { get; } = new();
    public bool InUse => _inUse;
    /// <summary>1 = as designed; the self-test speeds it up.</summary>
    public float Speed { get; set; } = 1;
    public bool Lit { get; private set; }
    /// <summary>The bomb's middle; after the blast the place on the ground where it was (desktop px).</summary>
    public Vector2 Bomb => _at;
    /// <summary>It goes off, here.</summary>
    public event Action<Vector2>? Banged;
    public event Action<Gem>? Clicked;

    static float Art => BodySprite.ArtScale;

    /// <summary>All its pictures are there.</summary>
    public bool Loaded => _crater != null && new[] { _bomb, _warm, _hot, _white, _flame, _blast, _airBlast, _clods }.All(row => row.All(p => p != null));
    public static Texture2D? Shard(int n) => BodySprite.Part($"bombbit_shard_{n & 3:00}.png");

    public BombWindow()
    {
        _painter = new Painter { Of = this, TextureFilter = CanvasItem.TextureFilterEnum.Nearest, Visible = false };
        AddChild(_painter);
        AddChild(_glint);
        _glint.Timeout += Glitter;
        SetProcess(false);
        _dice.Randomize();
        static void Fill(Texture2D?[] row, string name) { for (var i = 0; i < row.Length; i++) row[i] = BodySprite.Part($"bombbit_{name}_{i:00}.png"); }
        Fill(_bomb, "bomb");
        Fill(_hot, "hot");
        Fill(_warm, "warm");
        Fill(_white, "white");
        Fill(_flame, "spark");
        Fill(_blast, "blast");
        Fill(_airBlast, "airblast");
        Fill(_clods, "clod");
        _crater = BodySprite.Part("bombbit_crater_00.png");
    }

    /// <summary>Over <paramref name="box"/>, whose bottom is the ground. Ready a moment later: call it when she bends down for the bomb.</summary>
    public void Begin(Rect2I box)
    {
        var generation = Restart();
        Clear();
        _inUse = true;
        Hold();
        MousePassthrough = true;
        _painter.Visible = _shown = false;
        var fit = Fit(box);
        _ground = fit.End.Y;
        Position = fit.Position;
        Size = fit.Size;
        Reveal(generation);
    }

    async void Reveal(int generation)
    {
        if (!Headless && !await Settle(generation)) return;
        _painter.Visible = _shown = true;
        Refresh();
    }

    void Clear()
    {
        (State, Lit, _clock, _turn, _spin) = ("", false, 0, 0, 0);
        _burning = _burnt = _beat = _puff = _high = 0;
        Gems.Clear();
        _bits.Clear();
        _glint.Stop();
        SetProcess(false);
    }

    public void PutAway()
    {
        if (!_inUse) return;
        _inUse = _shown = false;
        Cancel();
        Clear();
        Hold();
        MousePassthrough = true;
        _painter.Visible = false;
        Size = IdleSize;
    }

    /// <summary>In her hands: its middle at this place (desktop px).</summary>
    public void Carry(Vector2 at)
    {
        if (!_inUse || State is not ("" or "held")) return;
        (State, _at) = ("held", at);
        Refresh();
    }

    /// <summary>The wick catches.</summary>
    public void Light()
    {
        if (State.Length == 0 || Lit) return;
        Lit = true;
        Sparks(Effects.Few(12), 80);
        SetProcess(true);
    }

    /// <summary>It leaves her hands and comes down at <paramref name="x"/> (desktop px); there it lies a moment, and goes off.</summary>
    public void Throw(float x)
    {
        if (State != "held") return;
        Lit = true;
        (_from, _to, _clock, State) = (_at, x, 0, "air");
        _spin = Math.Sign(x - _at.X) * 1.4f;     // turns a second
        SetProcess(true);
    }

    static Vector2[] Curve(params Vector2[] through)
    {
        var line = new List<Vector2>();
        for (var i = 0; i < through.Length - 1; i++)
            for (var k = 0; k < 8; k++)
                line.Add(through[i].CubicInterpolate(through[i + 1], through[Math.Max(0, i - 1)], through[Math.Min(through.Length - 1, i + 2)], k / 8f));
        line.Add(through[^1]);
        return line.ToArray();
    }

    /// <summary>A point of the wick (desktop px), turned with the bomb by eighths.</summary>
    Vector2 OnWick(int i) => _at + (new Vector2(Curl[i].X, -Curl[i].Y) * Art).Rotated(Mathf.Round(_turn * 8) / 8 * Mathf.Tau);

    /// <summary>The last point of the wick that is still there: at the bang the fire has just reached the blossom.</summary>
    int WickEnd => Math.Clamp(Mathf.RoundToInt(Mathf.Lerp(Curl.Length - 1, Stub, _burnt)), 0, Curl.Length - 1);
    Vector2 Tip => OnWick(WickEnd);

    /// <summary>Seconds until it goes off, as far as one can tell.</summary>
    float Left => State switch
    {
        "held" => Math.Max(0, HoldSeconds - _burning) + LandSeconds + LieSeconds,
        "air" => Math.Max(0, LandSeconds - _clock) + LieSeconds,
        _ => Math.Max(0, LieSeconds - _clock),
    };
    /// <summary>Flashes a second: about one when the wick catches, faster and faster to the end.</summary>
    public float FlashRate => Lit ? 0.9f + 7.6f * Mathf.Pow(1 - Math.Min(1, Left / (HoldSeconds + LandSeconds + LieSeconds)), 2.2f) : 0;
    /// <summary>How much of the wick is gone, 0..1.</summary>
    public float Burnt => _burnt;

    /// <summary>The wick burns down, just in time for the bang; the flash beats faster; sparks fly and a thread of smoke stays behind.</summary>
    void Burn(float dt)
    {
        _burning += dt;
        _burnt = Math.Min(1, _burnt + (1 - _burnt) * dt / Math.Max(Left, dt));
        _beat += FlashRate * dt;
        if ((_spark -= dt) <= 0) { Sparks(Effects.Few(3), 52); _spark = 0.04f; }
        if ((_puff -= dt) > 0) return;
        _puff = Effects.Every(0.11f);
        _bits.Add(new Bit { At = Tip - new Vector2(0, 3 * Art), Vel = new Vector2(_dice.RandfRange(-4, 4), _dice.RandfRange(-20, -13)) * Art, Life = _dice.RandfRange(0.7f, 1.1f), Smoke = 1 });
    }

    void Sparks(int count, float fast)
    {
        for (var i = 0; i < count; i++)
            _bits.Add(new Bit { At = Tip, Vel = Vector2.FromAngle(_dice.Randf() * Mathf.Tau) * _dice.RandfRange(0.3f, 1) * fast * Art, Life = _dice.RandfRange(0.18f, 0.5f), Fall = 130, Colour = Fire[_dice.RandiRange(0, 3)] });
    }

    /// <summary>No bomb of its own: something else goes off here (desktop px, in the air). What flew out is for <see cref="Rain"/>.</summary>
    public void Burst(Vector2 at)
    {
        if (!_inUse) return;
        _high = Math.Max(0, _ground - at.Y);
        _at = at;
        SetProcess(true);
        Bang();
    }

    void Bang()
    {
        (State, Lit, _clock) = ("blast", false, 0);
        _at = new Vector2(_at.X, _ground - _high);
        for (var i = 0; i < (_high > 0 ? 0 : Effects.Few(22)); i++)
            _bits.Add(new Bit
            {
                At = _at - new Vector2(_dice.RandfRange(-14, 14), 6) * Art, Vel = Vector2.FromAngle(-_dice.RandfRange(0.25f, 0.75f) * Mathf.Pi) * _dice.RandfRange(110, 230) * Art,
                Life = 1.6f, Fall = 420, Picture = _clods[_dice.RandiRange(0, 2)],
            });
        for (var i = 0; i < Effects.Few(26); i++)
            _bits.Add(new Bit { At = _at - new Vector2(0, 12) * Art, Vel = Vector2.FromAngle(-_dice.Randf() * Mathf.Pi) * _dice.RandfRange(90, 260) * Art, Life = _dice.RandfRange(0.3f, 0.8f), Fall = 120, Colour = Fire[_dice.RandiRange(0, 3)] });
        _at.Y = _ground;
        Banged?.Invoke(_at);
    }

    /// <summary>A gem that was in the ground here: up it goes and comes down at <paramref name="x"/>.</summary>
    public Gem Rain(Texture2D picture, string find, float x, float late)
    {
        var gem = new Gem { Picture = picture, Find = find, X = x, Late = late, High = _dice.RandfRange(48, 84) };
        Gems.Add(gem);
        SetProcess(true);
        return gem;
    }

    public void Take(Gem gem)
    {
        if (gem.Gone >= 0) return;
        gem.Gone = 0;
        if (gem.Out) Twinkle(Place(gem), 10);
        SetProcess(true);
    }

    void Twinkle(Vector2 at, int count)
    {
        for (var i = 0; i < Effects.Few(count); i++)
            _bits.Add(new Bit { At = at, Vel = Vector2.FromAngle(_dice.Randf() * Mathf.Tau) * _dice.RandfRange(8, 42) * Art, Life = _dice.RandfRange(0.25f, 0.6f), Colour = Glint[_dice.RandiRange(0, 2)] });
    }

    /// <summary>The middle of a gem (desktop px).</summary>
    public Vector2 Place(Gem gem)
    {
        var rest = new Vector2(gem.X, _ground - gem.Picture.GetHeight() * Art / 2);
        if (gem.Fly >= 1) return rest - new Vector2(0, gem.Gone > 0 ? 18 * Art * Mathf.Sin(gem.Gone * Mathf.Pi / 2) : 0);
        const float down = 0.8f;                                              // then one little bounce
        if (gem.Fly > down) return rest - new Vector2(0, 5 * Art * Mathf.Sin((gem.Fly - down) / (1 - down) * Mathf.Pi));
        var t = gem.Fly / down;
        return new Vector2(Mathf.Lerp(_at.X, rest.X, t), rest.Y - _high * (1 - t) - gem.High * Art * 4 * t * (1 - t));
    }

    public override void _Process(double delta)
    {
        var dt = (float)Math.Clamp(delta, 0.001, 0.05) * Speed;
        _clock += dt;
        if (State == "air") Fly(dt);
        else if (State == "lies" && _clock >= LieSeconds) { Bang(); if (!_inUse) return; }
        else if (State == "blast" && _clock >= Steps * StepSeconds + 0.5f) State = "gems";
        if (Lit) Burn(dt);
        foreach (var g in Gems)
        {
            if (g.Gone >= 0) { g.Gone += dt / TakeSeconds; continue; }
            if ((g.Late -= dt) > 0 || g.Fly >= 1) continue;
            g.Fly = Math.Min(1, g.Fly + dt / GemSeconds);
        }
        Gems.RemoveAll(g => g.Gone >= 1);
        foreach (var b in _bits)
        {
            b.Age += dt;
            b.Vel.Y += b.Fall * Art * dt;
            b.At += b.Vel * dt;
            if (b.At.Y > _ground - (b.Picture != null ? 3 : 1) * Art && b.Vel.Y > 0) b.Age = b.Life;
        }
        _bits.RemoveAll(b => b.Age >= b.Life);
        if (State == "gems" && _bits.Count == 0 && Gems.All(g => g.Lies)) Rest();
        Refresh();
    }

    void Fly(float dt)
    {
        const float hop = Hop, roll = Roll;                                   // two small hops after the long one
        var span = _to - _from.X;
        _turn += _spin * dt * (_clock < FlySeconds ? 1 : 0.5f);
        var rest = _ground - Radius * Art;
        float Arc(float t, float high) => high * Art * 4 * t * (1 - t);
        if (_clock < FlySeconds)
        {
            var t = _clock / FlySeconds;
            _at = new Vector2(_from.X + span * 0.8f * t, Mathf.Lerp(_from.Y, rest, t * t) - Arc(t, 14));
        }
        else if (_clock < FlySeconds + hop)
        {
            var t = (_clock - FlySeconds) / hop;
            _at = new Vector2(_from.X + span * (0.8f + 0.14f * t), rest - Arc(t, 15));
        }
        else if (_clock < FlySeconds + hop + roll)
        {
            var t = (_clock - FlySeconds - hop) / roll;
            _at = new Vector2(_from.X + span * (0.94f + 0.06f * t), rest - Arc(t, 4));
        }
        else (State, _clock, _at) = ("lies", 0, new Vector2(_to, rest));
    }

    /// <summary>Nothing moves any more: a glint now and then, no frame callback.</summary>
    void Rest()
    {
        SetProcess(false);
        _glint.Start(_dice.RandfRange(1.2f, 3.2f));
    }

    void Glitter()
    {
        if (!_inUse || State != "gems" || IsProcessing()) return;
        var lying = Gems.Where(g => g.Lies && g.Out).ToList();
        if (lying.Count == 0) { Rest(); return; }
        Twinkle(Place(lying[_dice.RandiRange(0, lying.Count - 1)]) + new Vector2(_dice.RandfRange(-3, 3), -3) * Art, 4);
        SetProcess(true);
    }

    // ---- what is let through, and clicks --------------------------------------------------------

    public void Refresh()
    {
        if (!_inUse || !_shown) return;
        _painter.QueueRedraw();
        MousePassthrough = State != "gems" || !Gems.Any(g => g.Out && g.Gone < 0);
        Region();
    }

    /// <summary>A box round what there is to see, in coarse steps so that it is not set anew on every frame; it only grows until the smoke has gone.</summary>
    void Region()
    {
        Rect2? box = null;
        void Add(Vector2 at, float half) { var r = new Rect2(at - Vector2.One * half * Art, Vector2.One * half * 2 * Art); box = box?.Merge(r) ?? r; }
        if (State is "held" or "air" or "lies") Add(_at, Wick + 14);
        if (State == "blast")
        {
            box = new Rect2(_at - new Vector2(80, 124) * Art - new Vector2(0, _high), new Vector2(160, 124) * Art + new Vector2(0, _high));
            foreach (var b in _bits) Add(b.At, 6);
        }
        foreach (var g in Gems.Where(g => g.Out)) Add(Place(g), g.Lies ? 12 : 16);
        if (State == "gems") Add(_at - new Vector2(0, 6 * Art), 6);
        if (box is not { } all) { if (_region.Size != Vector2.Zero) Hold(); return; }
        const int step = 24;
        var (a, z) = (((all.Position - Position) / step).Floor() * step, ((all.End - Position) / step).Ceil() * step);
        var want = new Rect2(a, z - a).Intersection(new Rect2(Vector2.Zero, Size));
        if (State is "air" or "blast" && _region.Size != Vector2.Zero) want = want.Merge(_region);
        if (want == _region || want.Size.X < 3 || want.Size.Y < 3) return;
        _region = want;
        DisplayServer.WindowSetMousePassthrough(new[] { want.Position, new Vector2(want.End.X, want.Position.Y), want.End, new Vector2(want.Position.X, want.End.Y) }, GetWindowId());
    }

    protected override void Hold()
    {
        _region = default;
        base.Hold();
    }

    public override void _Input(InputEvent e)
    {
        if (e is InputEventMouseButton { ButtonIndex: MouseButton.Left, Pressed: true } click) Click(click.Position + Position);
    }

    /// <summary>A click at a place in desktop pixels (the mouse, or a test): the nearest gem under it.</summary>
    public void Click(Vector2 place)
    {
        if (!_inUse || State != "gems") return;
        var hit = Gems.Where(g => g.Lies && g.Out && Place(g).DistanceTo(place) <= 13 * Art).OrderBy(g => Place(g).DistanceTo(place)).FirstOrDefault();
        if (hit != null) Clicked?.Invoke(hit);
    }

    sealed partial class Painter : Node2D
    {
        public BombWindow Of = null!;

        void Put(Texture2D? picture, Vector2 middle, float scale = 1, float alpha = 1)
        {
            if (picture == null) return;
            var size = picture.GetSize() * Art * scale;
            DrawTextureRect(picture, new Rect2((middle - Of.Position - size / 2).Round(), size), false, new Color(1, 1, 1, alpha));
        }

        void Stand(Texture2D? picture, Vector2 foot, float alpha = 1) { if (picture != null) Put(picture, foot - new Vector2(0, picture.GetHeight() * Art / 2), 1, alpha); }

        /// <summary>What is left of the wick, in art pixels: a twisted cord with a dark line round it, charred at the end, and the fire on it.</summary>
        void Cords(Vector2 shift)
        {
            var end = Of.WickEnd;
            var one = Vector2.One * Art;
            Vector2 Pixel(int i) => ((Of.OnWick(i) + shift - Of.Position) / Art).Floor() * Art;
            for (var i = 0; i <= end; i++) DrawRect(new Rect2(Pixel(i) - one, one * 4), CordLine);
            for (var i = 0; i <= end; i++) DrawRect(new Rect2(Pixel(i), one * 2), Of.Lit && i > end - 4 ? Char : Cord[i / 3 % 3]);
            if (!Of.Lit) return;
            var flame = Of._flame[(int)(Of._burning * 16) % Of._flame.Length];
            Put(flame, Of.Tip + shift);
        }

        /// <summary>A small round puff that widens and thins as it rises.</summary>
        void Haze(Bit b)
        {
            var age = b.Age / b.Life;
            var half = age < 0.3f ? 1 : age < 0.7f ? 2 : 3;
            var at = ((b.At - Of.Position) / Art).Round() * Art;
            var colour = new Color(Smoke[Math.Min(2, (int)(age * 3))], 0.6f * (1 - age));
            for (var y = -half; y <= half; y++)
            {
                var wide = Math.Abs(y) == half ? half - 1 : half;
                DrawRect(new Rect2(at + new Vector2(-wide, y) * Art, new Vector2(wide * 2 + 1, 1) * Art), colour);
            }
        }

        public override void _Draw()
        {
            var step = Of.State == "blast" ? (int)(Of._clock / StepSeconds) : -1;
            if (Of._high <= 0 && (Of.State == "gems" || step >= 2)) Stand(Of._crater, Of._at);
            foreach (var g in Of.Gems)
                if (g.Out && g.Late <= 0) Put(g.Picture, Of.Place(g), g.Gone >= 0 ? 1 + 0.3f * g.Gone : 1, g.Gone >= 0 ? 1 - g.Gone : 1);
            if (Of.State is "held" or "air" or "lies")
            {
                // it flushes at every beat, at once, and cools again; near the end it glows white, and swells
                var soon = Of.State == "lies" ? Of._clock / LieSeconds : 0;
                var beat = Of.Lit ? Mathf.PosMod(Of._beat, 1) : 1;
                var glow = (beat < 0.3f ? 2 : beat < 0.55f ? 1 : 0) + (soon > 0.4f && beat < 0.75f ? 1 : 0);
                var swell = soon > 0.7f ? 1 + 0.16f * (soon - 0.7f) / 0.3f : 1;
                var turn = Mathf.PosMod(Mathf.RoundToInt(Of._turn * 8), 8);
                var at = Of._at - new Vector2(0, (swell - 1) * Radius * Art);
                Put(new[] { Of._bomb, Of._warm, Of._hot, Of._white }[glow][turn], at, swell);
                Cords(at - Of._at);
            }
            if (step is >= 0 and < Steps)
            {
                var alpha = step < Steps - 3 ? 1 : 1 - 0.25f * (step - Steps + 4);
                if (Of._high > 0) Put(Of._airBlast[step], Of._at - new Vector2(0, Of._high), 1, alpha);
                else Stand(Of._blast[step], Of._at, alpha);
            }
            foreach (var b in Of._bits)
            {
                if (b.Picture != null) { Put(b.Picture, b.At); continue; }
                if (b.Smoke > 0) { Haze(b); continue; }
                var at = ((b.At - Of.Position) / Art).Round() * Art;
                DrawRect(new Rect2(at, Vector2.One * Art), b.Colour);
                if (b.Age > b.Life * 0.4f) continue;
                foreach (var d in new[] { Vector2.Left, Vector2.Right, Vector2.Up, Vector2.Down }) DrawRect(new Rect2(at + d * Art, Vector2.One * Art), b.Colour.Darkened(0.12f));
            }
        }
    }
}
