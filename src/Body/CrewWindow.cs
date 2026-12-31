using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// The rootlings (rules of <see cref="OverlayWindow"/>): five little root people. In the ground only their sprigs show; plucked, they pop out,
/// trot after whoever leads them in a line, run off the edge of the screen in groups and carry something home over their heads, the number
/// of carriers above it, and at last dig themselves in again. They do all of this by themselves: their owner (Brain.Rootlings.cs) only says
/// who is plucked, who goes and what they bring. One window over the ground of the whole screen, of which only what stands there is let through;
/// one of them, or what they have brought, takes a click. On every frame only while something moves.
/// </summary>
public partial class CrewWindow : OverlayWindow
{
    protected override bool CatchesClicks => true;

    public static readonly string[] Kinds = { "carrot", "radish", "beet", "parsnip", "turnip" };
    static readonly string[] Tips = { "leaf", "bud", "flower" };
    /// <summary>Where they stand in the row, art px from its middle.</summary>
    public static readonly int[] Row = { -28, -14, 0, 14, 28 };
    static readonly int[] Hands = { 26, 24, 25, 20, 25 };      // how high each holds a load, art px
    const int Cell = 44, Tall = 50, Bends = 9;                 // lily_rootlings.py: a row of poses for every bend of the stalk (-4..4 art px)
    const float High = 158;                                    // art px of room above the ground (what they toss goes over her head)
    static readonly bool Headless = DisplayServer.GetName() == "headless";
    static readonly Color[] Soil = { new("8e6442"), new("5c3a24"), new("744c30") };
    static readonly Color[] Glint = { new("ffffff"), new("fff2b0"), new("dcfcb4") };

    public enum Doing { Planted, Air, Stand, Walk, Away, Carry, Cheer, Sink, Gone }

    public sealed class Kin
    {
        public int Kind, Tip;                    // Tip: leaf, bud, flower
        public Doing Doing;
        public float X, Up;                      // desktop px; art px above the ground
        public bool Right;                       // the way it looks
        public float Clock, Walked, Wait, Ripe;  // Ripe: how long it has had this tip in the ground
        public Haul? Haul;
        internal float From, To;                 // a jump
        /// <summary>How far its stalk is bent, art px: + = back, away from where it looks (in the ground: to the right).</summary>
        public float Bend;
        internal float BendSpeed, WasX, WasUp, Went, Climbed;
        internal bool WasRight;
        internal int Step;
        public bool Out => Doing is not (Doing.Planted or Doing.Gone);
    }

    public sealed class Load
    {
        public Texture2D Picture = null!;
        public string Find = "";                 // a find of hers; "" = the big coin
        public float X, Up;                      // desktop px; art px above the ground
        public bool Lies, Out = true;            // Out: false while something else has its place
        public float Gone = -1;                  // below 0 = still to be had, else how far it has been taken (0..1)
        internal float Fall;
        internal Toss? Flight;
        public bool Tossed => Flight != null;
        public bool Here => Lies && Gone < 0;
    }

    public sealed class Haul
    {
        public Kin[] Crew = Array.Empty<Kin>();
        public Load Load = null!;
        internal int Side, Step;                 // the edge they go to; 0 = off they run, 1 = out there, 2 = on the way home
        internal float To, Wait, Run, Bear;
    }

    internal sealed class Toss { public Vector2 From; public Func<Vector2> To = null!; public float Age, Shrink; public bool There; public Action Done = null!; }

    sealed class Bit { public Vector2 At, Vel; public float Age, Life, Fall; public Color Colour; }

    readonly Painter _painter;
    readonly Timer _tick = new();
    readonly RandomNumberGenerator _dice = new();
    readonly List<Bit> _bits = new();
    readonly List<Haul> _hauls = new();
    readonly List<Kin> _line = new();            // in the order they were plucked
    readonly Texture2D?[,] _walks = new Texture2D?[5, 3], _sprigs = new Texture2D?[5, 3];      // (by kind, then tip; only while they are about)
    int[] _skyline = Array.Empty<int>();
    float _ground, _clock, _wind;
    bool _inUse, _shown, _rowOut = true;

    public List<Kin> Crew { get; } = new();
    public List<Load> Loads { get; } = new();
    public IReadOnlyList<Haul> Hauls => _hauls;
    public bool InUse => _inUse;
    /// <summary>1 = as designed; the self-test speeds it up.</summary>
    public float Speed { get; set; } = 1;
    /// <summary>Seconds in the ground from leaf to bud, and again from bud to flower; 0 = they stay as they are.</summary>
    public float Ripen { get; set; }
    /// <summary>Who they follow (desktop px); null = they stay where they are.</summary>
    public Func<float?>? Leader { get; set; }
    /// <summary>They are home with it: can it be tossed to somebody? (0 = no, they lay it down; 1 = not yet, they stand and hold it; 2 = up it goes:
    /// whoever says so calls <see cref="Throw"/>.)</summary>
    public Func<Load, int>? Catcher { get; set; }
    public event Action<Load>? Delivered, Clicked, Returning;
    public event Action<Kin>? Poked;

    static float Art => BodySprite.ArtScale;

    public CrewWindow()
    {
        _painter = new Painter { Of = this, TextureFilter = CanvasItem.TextureFilterEnum.Nearest, Visible = false };
        AddChild(_painter);
        AddChild(_tick);
        _tick.Timeout += Tick;
        SetProcess(false);
        _dice.Randomize();
        Pictures(true);
        Loaded = Coin != null && _walks.Cast<Texture2D?>().Concat(_sprigs.Cast<Texture2D?>()).All(p => p != null);
        Pictures(false);
    }

    /// <summary>All their pictures are there.</summary>
    public bool Loaded { get; }

    void Pictures(bool here)
    {
        for (var k = 0; k < 5; k++)
            for (var i = 0; i < 3; i++)
                (_walks[k, i], _sprigs[k, i]) = here
                    ? (BodySprite.Part($"rootkin_{Kinds[k]}_{Tips[i]}_00.png"), BodySprite.Part($"rootkin_sprig_{Kinds[k]}_{Tips[i]}_00.png")) : (null, null);
    }

    public static Texture2D? Coin => BodySprite.Part("rootkin_coin_00.png");

    /// <summary>The row stands in the ground, its middle at <paramref name="foot"/>, on a screen that reaches from <paramref name="left"/> to <paramref name="right"/>.</summary>
    public void Begin(Vector2 foot, int left, int right)
    {
        var generation = Restart();
        Clear();
        _inUse = true;
        Pictures(true);
        Hold();
        MousePassthrough = true;
        _painter.Visible = _shown = false;
        var high = Mathf.CeilToInt(High * Art);
        var box = Fit(new Rect2I(left, (int)foot.Y - high, right - left, high));
        _ground = box.End.Y;
        Position = box.Position;
        Size = box.Size;
        for (var i = 0; i < Row.Length; i++) Crew.Add(new Kin { Kind = i, X = foot.X + Row[i] * Art, Clock = i * 0.7f });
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
        Crew.Clear();
        Loads.Clear();
        _hauls.Clear();
        _line.Clear();
        _bits.Clear();
        _tick.Stop();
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
        Pictures(false);
        Size = IdleSize;
    }

    /// <summary>Is their row in the ground to be seen?</summary>
    public bool RowOut { set { if (_rowOut == value) return; _rowOut = value; Refresh(); } }

    // ---- what they are told -----------------------------------------------------------------------

    /// <summary>Out of the ground: up in a spray of earth, and down on its feet a little further on.</summary>
    public void Pluck(Kin kin)
    {
        if (kin.Doing != Doing.Planted) return;
        Crumbs(kin.X, 9);
        _line.Add(kin);
        Jump(kin, kin.X + _dice.RandfRange(-9, 9) * Art);
    }

    void Jump(Kin kin, float to)
    {
        (kin.Doing, kin.Clock, kin.From, kin.To) = (Doing.Air, 0, kin.X, Inside(to));
        SetProcess(true);
    }

    float Inside(float x) => Math.Clamp(x, Position.X + 12 * Art, Math.Max(Position.X + 12 * Art, Position.X + Size.X - 12 * Art));

    /// <summary>These run off to the nearer end of the ground (or the one <paramref name="side"/> names) and bring this to <paramref name="to"/>.</summary>
    public void Send(IEnumerable<Kin> crew, Load load, float to, int side)
    {
        var haul = new Haul { Crew = crew.ToArray(), Load = load, Side = side, To = Inside(to), Wait = _dice.RandfRange(0.9f, 1.8f) };
        var way = (side > 0 ? Position.X + Size.X - to : to - Position.X) / Art + 40;
        (haul.Run, haul.Bear) = (Math.Max(84, way / 3.2f), Math.Max(44, way / 5.5f));
        foreach (var kin in haul.Crew) (kin.Haul, kin.Wait) = (haul, _dice.RandfRange(0, 0.35f));
        _hauls.Add(haul);
        SetProcess(true);
    }

    /// <summary>Up it goes, in an arc to a place (the middle of the thing, desktop px, asked all the way); <paramref name="shrink"/>: how small it is there.</summary>
    public void Throw(Load load, Func<Vector2> to, float shrink, Action done)
    {
        load.Flight = new Toss { From = Middle(load), To = to, Shrink = shrink, Done = done };
        SetProcess(true);
    }

    /// <summary>Nobody is there to catch it any more: what is in the air comes down and lies there.</summary>
    public void Miss()
    {
        foreach (var load in Loads.Where(l => l.Flight is { There: false }))
        {
            (load.Flight, load.Lies, load.Fall) = (null, true, 0);
            load.X = Inside(load.X);
        }
        SetProcess(true);
    }

    Vector2 Middle(Load load) => new(load.X, _ground - (load.Up + load.Picture.GetHeight() / 2f) * Art);

    /// <summary>A thing in the air. True once it can go.</summary>
    bool Fly(Load load, float dt)
    {
        var f = load.Flight!;
        f.Age += dt;
        if (f.There) return f.Age > 0.15f;                       // (a moment on top of the one she holds up now, so that it does not blink)
        var t = Math.Min(1, f.Age / 0.62f);
        var to = f.To();
        var at = f.From.Lerp(to, t) - new Vector2(0, (to.Y < f.From.Y - 40 * Art ? 16 : 40) * Art * 4 * t * (1 - t));
        (load.X, load.Up) = (at.X, (_ground - at.Y) / Art - load.Picture.GetHeight() / 2f);
        if (t < 1) return false;
        (f.There, f.Age) = (true, 0);
        f.Done();
        return f.Shrink < 1;
    }

    public void Take(Load load)
    {
        if (load.Gone >= 0) return;
        load.Gone = 0;
        Sparkle(new Vector2(load.X, _ground - load.Picture.GetHeight() * Art / 2), 10);
        SetProcess(true);
    }

    /// <summary>Everybody jumps for joy (seconds).</summary>
    public void Cheer(float seconds) { foreach (var kin in Crew.Where(k => k.Out && k.Haul == null)) Cheer(kin, seconds + _dice.RandfRange(0, 0.3f)); }

    void Cheer(Kin kin, float seconds)
    {
        if (kin.Doing is Doing.Air or Doing.Sink) return;
        (kin.Doing, kin.Clock, kin.Wait) = (Doing.Cheer, _dice.Randf(), seconds);
        SetProcess(true);
    }

    /// <summary>A last cheer, and one after the other they dig themselves in again.</summary>
    public void Leave()
    {
        Leader = null;
        _hauls.Clear();
        var n = 0;
        foreach (var kin in Crew.Where(k => k.Out))
        {
            kin.Haul = null;
            if (kin.Doing == Doing.Away) { kin.Doing = Doing.Gone; continue; }
            (kin.Doing, kin.Clock, kin.Wait, kin.Up) = (Doing.Cheer, 0, 1.6f + 0.35f * n++, 0);
            kin.From = float.NaN;                // (then it digs in)
        }
        SetProcess(true);
    }

    // ---- how they move ----------------------------------------------------------------------------

    void Tick()
    {
        if (IsProcessing()) return;
        _clock += (float)_tick.WaitTime * Speed;
        Grow((float)_tick.WaitTime * Speed);
        Swing((float)_tick.WaitTime);
        if (Wanted()) { SetProcess(true); return; }
        Refresh();
    }

    /// <summary>The breeze at a place (art px of bend): slow waves that wander along the ground, never quite the same.</summary>
    float Breeze(Kin kin)
    {
        var x = kin.X / Art;
        return 0.9f * Mathf.Sin(_wind * 1.3f - x * 0.035f) + 0.7f * Mathf.Sin(_wind * 2.17f - x * 0.05f + kin.Kind) + 0.5f * Mathf.Sin(_wind * 0.41f + kin.Kind * 2.3f);
    }

    /// <summary>Every stalk is a little spring of its own: it trails behind a runner, whips forward when it stops, nods at each step and
    /// each landing, and gives way to the breeze. True while one of them still swings hard. (Real seconds: the self-test's speed is not in it.)</summary>
    bool Swing(float seconds)
    {
        _wind += seconds;
        var lively = false;
        foreach (var kin in Crew)
        {
            if (kin.Doing is Doing.Away or Doing.Gone) { (kin.WasX, kin.Went, kin.Climbed) = (kin.X, 0, 0); continue; }
            if (kin.WasX == 0) kin.WasX = kin.X;
            var planted = kin.Doing == Doing.Planted;
            if (!planted && kin.Right != kin.WasRight) (kin.Bend, kin.BendSpeed) = (-kin.Bend, -kin.BendSpeed);      // (it turned round: what was behind is now in front)
            kin.WasRight = kin.Right;
            var went = (kin.X - kin.WasX) / Art / Math.Max(seconds, 0.001f) * (kin.Right ? 1 : -1) / Speed;       // art px a second, forward
            var climbed = (kin.Up - kin.WasUp) / Math.Max(seconds, 0.001f) / Speed;
            var jerk = Math.Clamp((went - kin.Went) * 0.35f, -30, 30);                 // set off: back; stopped: forward
            var nod = Math.Clamp((climbed - kin.Climbed) * 0.12f, -22, 22) * (kin.Kind % 2 == 0 ? 1 : -1);
            (kin.WasX, kin.WasUp, kin.Went, kin.Climbed) = (kin.X, kin.Up, went, climbed);
            var step = (int)(kin.Walked / 8);
            if (step != kin.Step) { kin.Step = step; nod += _dice.RandfRange(6, 17) * (step % 2 == 0 ? 1 : -1); }
            kin.BendSpeed += jerk + nod;
            var rest = (planted ? 0 : Math.Clamp(went / 55, -1.5f, 2.2f)) + Breeze(kin) * (planted ? 1.1f : 0.7f);
            var (stiff, slack) = (11.5f - kin.Kind * 0.7f, 3.2f + kin.Tip * 0.3f);      // each its own pace
            for (var left = seconds; left > 0; left -= 0.012f)
            {
                var h = Math.Min(left, 0.012f);
                kin.BendSpeed += (stiff * stiff * (rest - kin.Bend) - slack * kin.BendSpeed) * h;
                kin.Bend += kin.BendSpeed * h;
            }
            if (Math.Abs(kin.Bend) > 4.4f) (kin.Bend, kin.BendSpeed) = (Math.Clamp(kin.Bend, -4.4f, 4.4f), kin.BendSpeed * -0.2f);
            lively |= !planted && Math.Abs(kin.BendSpeed) > 9;
        }
        return lively;
    }

    /// <summary>Left in the ground they ripen, each in its own time: leaf, bud, flower.</summary>
    void Grow(float dt)
    {
        if (Ripen <= 0 || !_shown) return;
        foreach (var kin in Crew)
        {
            if (kin.Doing != Doing.Planted || kin.Tip >= 2 || (kin.Ripe += dt) < Ripen * (1 + 0.13f * (kin.Kind * 3 % 5))) continue;
            (kin.Tip, kin.Ripe) = (kin.Tip + 1, 0);
            if (_rowOut) { Sparkle(new Vector2(kin.X, _ground - 30 * Art), 5); SetProcess(true); }
        }
    }

    /// <summary>The riper, the faster: a bud a tenth, a flower a fifth.</summary>
    static float Quick(Kin kin) => 1 + 0.1f * kin.Tip;

    /// <summary>Does the one they follow want them somewhere else?</summary>
    bool Wanted() => Follow(0);

    /// <summary>In a line: the first keeps near the leader, each other one near the one before it. True if somebody has to walk.</summary>
    bool Follow(float dt)
    {
        if (Leader?.Invoke() is not { } ahead) return false;
        var (any, gap) = (false, 27f);
        foreach (var kin in _line)
        {
            if (kin.Haul != null || !kin.Out) continue;
            if (kin.Doing is Doing.Stand or Doing.Walk)
            {
                var off = kin.X - ahead;
                var side = off != 0 ? Math.Sign(off) : kin.Right ? -1 : 1;
                var slack = kin.Doing == Doing.Walk ? 0.5f : 5;
                var want = Inside(ahead + side * gap * Art);
                if (Math.Abs(off) > (gap + slack) * Art && Math.Abs(want - kin.X) > Art) { any = true; if (dt > 0) Go(kin, want, Math.Clamp(Math.Abs(want - kin.X) / Art * 2.2f, 40, 170), dt); }
                else if (dt > 0) { if (kin.Doing == Doing.Walk) (kin.Doing, kin.Clock) = (Doing.Stand, _dice.Randf() * 3); kin.Right = off < 0; }
            }
            (ahead, gap) = (kin.X, 17);
        }
        return any;
    }

    /// <summary>A step toward a place; true once it is there.</summary>
    static bool Go(Kin kin, float to, float speed, float dt)
    {
        var step = Math.Min(Math.Abs(to - kin.X), speed * Art * dt);
        kin.Right = to > kin.X;
        kin.X += kin.Right ? step : -step;
        kin.Walked += step / Art;
        kin.Doing = Doing.Walk;
        return Math.Abs(to - kin.X) < 0.5f;
    }

    public override void _Process(double delta)
    {
        var dt = (float)Math.Clamp(delta, 0.001, 0.05) * Speed;
        _clock += dt;
        Grow(dt);
        var busy = false;
        foreach (var kin in Crew)
        {
            kin.Clock += dt;
            switch (kin.Doing)
            {
                case Doing.Air:
                    busy = true;
                    var t = Math.Min(1, kin.Clock / 0.55f);
                    (kin.X, kin.Up) = (Mathf.Lerp(kin.From, kin.To, t), 30 * 4 * t * (1 - t));
                    if (t >= 1) { (kin.Doing, kin.Up, kin.Clock) = (Doing.Stand, 0, 0); Crumbs(kin.X, 3); }
                    break;
                case Doing.Cheer:
                    busy = true;
                    kin.Up = 6 * Math.Abs(Mathf.Sin(kin.Clock * 8));
                    if ((kin.Wait -= dt) > 0) break;
                    kin.Up = 0;
                    if (float.IsNaN(kin.From)) { (kin.Doing, kin.Clock) = (Doing.Sink, 0); Crumbs(kin.X, 8); }
                    else (kin.Doing, kin.Clock) = (Doing.Stand, 0);
                    break;
                case Doing.Sink:
                    busy = true;
                    kin.Up = 5 * Mathf.Sin(Math.Min(1, kin.Clock / 0.2f) * Mathf.Pi) - Tall * Math.Max(0, kin.Clock - 0.2f) / 0.6f;
                    if (kin.Up < -Tall) kin.Doing = Doing.Gone;
                    break;
            }
        }
        foreach (var haul in _hauls.ToList()) { busy = true; Bring(haul, dt); if (!_inUse) return; }
        busy |= Follow(dt);
        var flown = new List<Load>();
        foreach (var load in Loads.ToList())
        {
            if (load.Gone >= 0) { load.Gone += dt / 0.4f; busy = true; continue; }
            if (load.Flight != null) { busy = true; if (Fly(load, dt)) flown.Add(load); if (!_inUse) return; continue; }
            if (!load.Lies || load.Up <= 0) continue;
            busy = true;
            load.Fall += 420 * dt;
            load.Up = Math.Max(0, load.Up - load.Fall * dt);
        }
        Loads.RemoveAll(l => l.Gone >= 1 || flown.Contains(l));
        foreach (var b in _bits)
        {
            b.Age += dt;
            b.Vel.Y += b.Fall * Art * dt;
            b.At += b.Vel * dt;
        }
        _bits.RemoveAll(b => b.Age >= b.Life || (b.Fall > 0 && b.At.Y > _ground));
        busy |= Swing(dt / Speed);
        if (!busy && _bits.Count == 0) SetProcess(false);
        Refresh();
    }

    void Bring(Haul haul, float dt)
    {
        var edge = haul.Side > 0 ? Position.X + Size.X : Position.X;
        var beyond = edge + haul.Side * 26 * Art;
        if (haul.Step == 0)
        {
            foreach (var kin in haul.Crew)
            {
                if (kin.Doing is Doing.Air or Doing.Cheer or Doing.Away || (kin.Wait -= dt) > 0) continue;
                if (Go(kin, beyond, (haul.Run + kin.Kind * 3) * Quick(kin), dt)) kin.Doing = Doing.Away;
            }
            if (haul.Crew.All(k => k.Doing == Doing.Away)) haul.Step = 1;
            return;
        }
        if (haul.Step == 1)
        {
            if ((haul.Wait -= dt) > 0) return;
            haul.Step = 2;
            haul.Load.X = beyond;
            haul.Load.Up = haul.Crew.Max(k => Hands[k.Kind]);
            Loads.Add(haul.Load);
            foreach (var kin in haul.Crew) kin.Doing = Doing.Carry;
            Returning?.Invoke(haul.Load);
            if (!_inUse) return;
        }
        var load = haul.Load;
        var step = Math.Min(Math.Abs(haul.To - load.X), haul.Bear * haul.Crew.Average(Quick) * Art * dt);
        var right = haul.To > load.X;
        load.X += right ? step : -step;
        var apart = haul.Crew.Length > 3 ? 9f : 14f;
        for (var i = 0; i < haul.Crew.Length; i++)
        {
            var kin = haul.Crew[i];
            kin.X = load.X + (i - (haul.Crew.Length - 1) / 2f) * apart * Art;
            kin.Right = right;
            kin.Walked += step / Art;
        }
        load.Up = haul.Crew.Max(k => Hands[k.Kind]) + ((int)(haul.Crew[0].Walked / 4) & 1);
        if (Math.Abs(haul.To - load.X) > 0.5f) return;
        var way = Catcher?.Invoke(load) ?? 0;
        if (!_inUse || way == 1) return;
        // home: up or down with it, and hooray; what is on their heads has grown a little
        _hauls.Remove(haul);
        if (way == 0) (load.Lies, load.Fall) = (true, 0);
        foreach (var kin in haul.Crew)
        {
            kin.Haul = null;
            kin.Doing = Doing.Stand;
            if (kin.Tip < 2) { kin.Tip++; Sparkle(new Vector2(kin.X, _ground - 34 * Art), 4); }
            Cheer(kin, 1.3f + _dice.RandfRange(0, 0.3f));
        }
        Delivered?.Invoke(load);
    }

    void Crumbs(float x, int count)
    {
        for (var i = 0; i < Effects.Few(count); i++)
            _bits.Add(new Bit { At = new Vector2(x + _dice.RandfRange(-4, 4) * Art, _ground - 3 * Art), Vel = Vector2.FromAngle(-_dice.RandfRange(0.2f, 0.8f) * Mathf.Pi) * _dice.RandfRange(40, 105) * Art, Life = 1, Fall = 300, Colour = Soil[_dice.RandiRange(0, 2)] });
        SetProcess(true);
    }

    void Sparkle(Vector2 at, int count)
    {
        for (var i = 0; i < Effects.Few(count); i++)
            _bits.Add(new Bit { At = at, Vel = Vector2.FromAngle(_dice.Randf() * Mathf.Tau) * _dice.RandfRange(8, 40) * Art, Life = _dice.RandfRange(0.25f, 0.6f), Colour = Glint[_dice.RandiRange(0, 2)] });
    }

    // ---- what is let through, and clicks ----------------------------------------------------------

    public void Refresh()
    {
        if (!_inUse || !_shown) return;
        if (_tick.IsStopped()) _tick.Start(Effects.Light ? 0.25 : 0.15);
        MousePassthrough = !Crew.Any(k => k.Out) && !Loads.Any(l => l.Here && l.Out);
        _painter.QueueRedraw();
        Region();
    }

    /// <summary>Steps along the ground: columns where somebody stands, nothing between.</summary>
    void Region()
    {
        const int step = 8;                                                   // art px a column
        var line = new int[Mathf.CeilToInt(Size.X / (step * Art))];
        void Raise(float x, float half, float high)
        {
            var (a, b) = ((int)Mathf.Floor((x - half * Art - Position.X) / (step * Art)), (int)Mathf.Floor((x + half * Art - Position.X) / (step * Art)));
            var up = (Mathf.CeilToInt(high) / 8 + 1) * 8;
            for (var i = Math.Max(0, a); i <= Math.Min(line.Length - 1, b); i++) line[i] = Math.Max(line[i], up);
        }
        foreach (var k in Crew)
        {
            if (k.Doing == Doing.Planted) { if (_rowOut) Raise(k.X, 15, 40); }
            else if (k.Doing is not (Doing.Away or Doing.Gone)) Raise(k.X, k.Doing == Doing.Stand ? 22 : 24, Tall + Math.Max(0, k.Up) + (k.Doing == Doing.Air ? 6 : 0));
        }
        foreach (var l in Loads.Where(l => l.Out)) Raise(l.X, l.Picture.GetWidth() / 2f + 6, l.Up + l.Picture.GetHeight() + (l.Lies ? 14 : 12));
        foreach (var b in _bits) Raise(b.At.X, 5, (_ground - b.At.Y) / Art + 6);
        if (line.AsSpan().SequenceEqual(_skyline)) return;
        _skyline = line;
        if (line.All(h => h == 0)) { Hold(); return; }
        var ground = (float)Size.Y;
        var points = new List<Vector2> { new(0, ground) };
        for (var i = 0; i < line.Length; i++)
        {
            if (i > 0 && line[i] == line[i - 1]) continue;
            var x = i * step * Art;
            points.Add(new Vector2(x, i == 0 ? ground : ground - line[i - 1] * Art));
            points.Add(new Vector2(x, ground - line[i] * Art));
        }
        points.Add(new Vector2(Size.X, ground - line[^1] * Art));
        points.Add(new Vector2(Size.X, ground));
        DisplayServer.WindowSetMousePassthrough(points.ToArray(), GetWindowId());
    }

    protected override void Hold()
    {
        _skyline = Array.Empty<int>();
        base.Hold();
    }

    public override void _Input(InputEvent e)
    {
        if (e is InputEventMouseButton { ButtonIndex: MouseButton.Left, Pressed: true } click) Click(click.Position + Position);
    }

    /// <summary>A click at a place in desktop pixels (the mouse, or a test): what they have brought, else one of them, who jumps.</summary>
    public void Click(Vector2 place)
    {
        if (!_inUse) return;
        var load = Loads.Where(l => l.Here && l.Out && new Vector2(l.X, _ground - l.Picture.GetHeight() * Art / 2).DistanceTo(place) <= (l.Picture.GetWidth() / 2f + 3) * Art)
            .OrderBy(l => Math.Abs(l.X - place.X)).FirstOrDefault();
        if (load != null) { Clicked?.Invoke(load); return; }
        var kin = Crew.Where(k => k.Doing is Doing.Stand or Doing.Walk && k.Haul == null && Math.Abs(k.X - place.X) <= 9 * Art && place.Y > _ground - Tall * Art).OrderBy(k => Math.Abs(k.X - place.X)).FirstOrDefault();
        if (kin == null) return;
        Jump(kin, kin.X);
        Poked?.Invoke(kin);
    }

    sealed partial class Painter : Node2D
    {
        public CrewWindow Of = null!;
        static readonly string[] Digits = { "", "010110010010111", "111001111100111", "111001011001111", "101101111001001", "111100111001111" };      // 3 x 5

        public override void _Draw()
        {
            foreach (var l in Of.Loads) if (l.Out && l.Lies) DrawLoad(l);
            foreach (var k in Of.Crew)
            {
                if (k.Doing == Doing.Planted)
                {
                    if (!Of._rowOut) continue;
                    if (Of._sprigs[k.Kind, k.Tip] is { } sprig) Put(sprig, new Rect2(Row(k) * Cell, 0, Cell, sprig.GetHeight()), k.X, 2, false);
                    continue;
                }
                if (k.Doing is Doing.Away or Doing.Gone || Of._walks[k.Kind, k.Tip] is not { } strip) continue;
                var stride = (int)(k.Walked / 4) & 3;
                var frame = k.Doing switch
                {
                    Doing.Air => 6,
                    Doing.Cheer or Doing.Sink => 7,
                    Doing.Walk => 2 + stride,
                    Doing.Carry => 8 + stride,
                    _ => Mathf.PosMod(Of._clock + k.Kind * 0.83f, 3.1f) < 0.16f ? 1 : 0,
                };
                Put(strip, new Rect2(frame * Cell, Row(k) * Tall, Cell, Tall), k.X, k.Up, k.Right);
            }
            foreach (var h in Of._hauls) if (h.Step == 2) { DrawLoad(h.Load); Count(h); }      // (over their leaves)
            foreach (var l in Of.Loads) if (l.Tossed) DrawLoad(l);
            foreach (var b in Of._bits) DrawRect(new Rect2(((b.At - Of.Position) / Art).Round() * Art, Vector2.One * Art * (b.Fall > 0 ? 2 : 1)), b.Colour);
        }

        static int Row(Kin k) => Math.Clamp(Mathf.RoundToInt(k.Bend), -Bends / 2, Bends / 2) + Bends / 2;

        void Put(Texture2D picture, Rect2 part, float x, float up, bool flip)
        {
            var size = part.Size * Art;
            var at = new Vector2(x - Of.Position.X - size.X / 2, Of._ground - Of.Position.Y - size.Y - Mathf.Round(up) * Art).Round();
            DrawTextureRectRegion(picture, new Rect2(at, flip ? new Vector2(-size.X, size.Y) : size), part);
        }

        void DrawLoad(Load l)
        {
            var scale = Art * (l.Gone >= 0 ? 1 + 0.3f * l.Gone : 1);
            if (l.Flight is { } f) scale *= Mathf.Lerp(1, f.Shrink, Mathf.SmoothStep(0.45f, 1, f.There ? 1 : f.Age / 0.62f));
            var size = l.Picture.GetSize() * scale;
            var up = l.Up + (l.Gone > 0 ? 18 * Mathf.Sin(l.Gone * Mathf.Pi / 2) : 0);
            var at = new Vector2(l.X - Of.Position.X - size.X / 2, Of._ground - Of.Position.Y - size.Y - Mathf.Round(up) * Art - (l.Flight != null ? (l.Picture.GetHeight() * Art - size.Y) / 2 : 0)).Round();
            DrawTextureRect(l.Picture, new Rect2(at, size), false, new Color(1, 1, 1, l.Gone >= 0 ? 1 - l.Gone : 1));
        }

        /// <summary>How many of them have hold of it, over the thing.</summary>
        void Count(Haul h)
        {
            var bits = Digits[Math.Min(h.Crew.Length, 5)];
            var at = (new Vector2(h.Load.X - Of.Position.X, Of._ground - Of.Position.Y - (h.Load.Up + h.Load.Picture.GetHeight() + 9) * Art) / Art).Round();
            foreach (var edge in new[] { true, false })
                for (var i = 0; i < 15; i++)
                    if (bits[i] == '1')
                        DrawRect(new Rect2((at + new Vector2(i % 3 - 1, i / 3) - (edge ? Vector2.One : Vector2.Zero)) * Art, Vector2.One * Art * (edge ? 3 : 1)), edge ? new Color("1c3014") : new Color("f4ffd8"));
        }
    }
}
