using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// The seeds of the dandelion in the air (rules of <see cref="OverlayWindow"/>): blown off, they ride the wind, rise, and sink slowly to the
/// ground. Some make for the pointer and cling to it, until it is shaken or they have had enough. The golden one clings to nothing: it goes
/// into the ground with a sparkle. One window over the whole screen while they fly, which lets every click through; it runs a frame callback
/// only as long. Its owner (Brain.Dandelion.cs) hears where each one ends (<see cref="Ended"/>). Nothing here moves the pointer.
/// </summary>
public partial class SeedWindow : OverlayWindow
{
    public enum Kind { Seed, Wish, Far }

    public sealed class Seed
    {
        public Kind Kind;
        public Vector2 At, Vel, Grip;            // desktop px; Grip = where on the pointer it holds on
        public float Age, Phase, On = -1, Stay;  // On: seconds it has clung (below 0 = it does not), Stay: how long it means to
        public bool Seeks, Shaken;               // it makes for the pointer; it has been on it already
        public float Down = -1;                  // seconds it has stood in the ground
        public bool Clings => On >= 0;
    }

    sealed class Bit { public Vector2 At, Vel; public float Age, Life; public Color Colour; }
    sealed class Gust { public Vector2 At; public int Dir; public float Age; }

    const float Drift = 26, Sink = 15, Near = 130, Catch = 9;   // art px (a second)
    const float LongestFlight = 34, StandSeconds = 1.3f, GustSeconds = 0.55f;
    static readonly bool Headless = DisplayServer.GetName() == "headless";
    static readonly Color[] Gold = { new("fff6c4"), new("ffd860"), new("f0ba38") };

    readonly Painter _painter;
    readonly RandomNumberGenerator _dice = new();
    readonly List<Bit> _bits = new();
    readonly List<Gust> _gusts = new();
    readonly Dictionary<Kind, Texture2D?[]> _pictures = new();
    readonly Texture2D?[] _puffs = new Texture2D?[3];
    Vector2 _pointer, _pointerVel;
    float _ground, _turned = 9, _turnAge = 9;
    int _turns;
    bool _inUse;

    public List<Seed> Seeds { get; } = new();
    public bool InUse => _inUse;
    /// <summary>1 = as designed; the self-test speeds it up.</summary>
    public float Speed { get; set; } = 1;
    public Func<Vector2I> Pointer { get; set; } = DisplayServer.MouseGetPosition;
    public int Clinging => Seeds.Count(s => s.Clings);
    /// <summary>Where a seed's journey ended (desktop px): true = shaken off the pointer or let go of it, false = in the ground.</summary>
    public event Action<Seed, bool>? Ended;
    /// <summary>The first of them has taken hold of the pointer.</summary>
    public event Action? Clung;

    static float Art => BodySprite.ArtScale;

    public SeedWindow()
    {
        _painter = new Painter { Of = this, TextureFilter = CanvasItem.TextureFilterEnum.Nearest, Visible = false };
        AddChild(_painter);
        SetProcess(false);
        _dice.Randomize();
        _pictures[Kind.Seed] = Enumerable.Range(0, 3).Select(i => BodySprite.Part($"clockbit_seed_{i:00}.png")).ToArray();
        _pictures[Kind.Wish] = Enumerable.Range(0, 3).Select(i => BodySprite.Part($"clockbit_wish_{i:00}.png")).ToArray();
        _pictures[Kind.Far] = Enumerable.Range(0, 2).Select(i => BodySprite.Part($"clockbit_far_{i:00}.png")).ToArray();
        for (var i = 0; i < 3; i++) _puffs[i] = BodySprite.Part($"clockbit_puff_{i:00}.png");
    }

    /// <summary>Over <paramref name="screen"/>, whose bottom is the ground they come down on. Ready before the first breath.</summary>
    public void Begin(Rect2I screen)
    {
        if (_inUse && Position == Fit(screen).Position && Size == Fit(screen).Size) return;
        var generation = Restart();
        _inUse = true;
        Hold();
        _painter.Visible = false;
        var box = Fit(screen);
        _ground = box.End.Y;
        Position = box.Position;
        Size = box.Size;
        _pointer = Pointer();
        Reveal(generation);
    }

    async void Reveal(int generation)
    {
        if (!Headless && !await Settle(generation)) return;
        _painter.Visible = true;
        var s = (Vector2)Size;
        DisplayServer.WindowSetMousePassthrough(new[] { Vector2.Zero, new Vector2(s.X, 0), s, new Vector2(0, s.Y) }, GetWindowId());
        _painter.QueueRedraw();
    }

    public void PutAway()
    {
        if (!_inUse) return;
        _inUse = false;
        Cancel();
        Seeds.Clear();
        _bits.Clear();
        _gusts.Clear();
        SetProcess(false);
        Hold();
        _painter.Visible = false;
        Size = IdleSize;
    }

    /// <summary>A breath from <paramref name="mouth"/> hits the clock at <paramref name="head"/>: so many seeds are off on the wind (dir 1 = to the right).</summary>
    public void Blow(Vector2 mouth, Vector2 head, int dir, int seeds, bool wish)
    {
        if (!_inUse) return;
        for (var i = 0; i < 3; i++) _gusts.Add(new Gust { At = mouth + new Vector2(dir * i * 9, i * 5 - 2) * Art, Dir = dir, Age = -i * 0.16f });
        void Off(Kind kind, float late)
        {
            var from = head + Vector2.FromAngle(_dice.Randf() * Mathf.Tau) * _dice.RandfRange(4, 13) * Art;
            Seeds.Add(new Seed
            {
                Kind = kind, At = from, Vel = new Vector2(dir * _dice.RandfRange(70, 190), _dice.RandfRange(-95, 5)) * Art, Age = -late,
                Phase = _dice.Randf() * Mathf.Tau, Seeks = kind == Kind.Seed && _dice.Randf() < 0.65f, Stay = _dice.RandfRange(9, 15),
            });
        }
        for (var i = 0; i < seeds; i++) Off(wish && i == seeds - 1 ? Kind.Wish : Kind.Seed, _dice.RandfRange(0, 0.45f));
        for (var i = 0; i < Effects.Few(12); i++) Off(Kind.Far, _dice.RandfRange(0, 0.6f));
        SetProcess(true);
    }

    /// <summary>All that is still in the air comes down now.</summary>
    public void Settled()
    {
        foreach (var s in Seeds.Where(s => s.Kind != Kind.Far && s.Down < 0).ToList()) End(s, s.Clings);
    }

    void End(Seed s, bool shaken)
    {
        if (!shaken) s.Down = 0;
        (s.On, s.Seeks, s.Shaken) = (-1, false, shaken || s.Shaken);
        if (s.Kind == Kind.Wish)
            for (var i = 0; i < Effects.Few(22); i++)
                _bits.Add(new Bit { At = s.At, Vel = Vector2.FromAngle(-_dice.Randf() * Mathf.Pi) * _dice.RandfRange(16, 60) * Art, Life = _dice.RandfRange(0.5f, 1.3f), Colour = Gold[_dice.RandiRange(0, 2)] });
        Ended?.Invoke(s, shaken);
    }

    public override void _Process(double delta)
    {
        var real = (float)Math.Clamp(delta, 0.001, 0.05);
        var dt = real * Speed;
        WatchPointer(real);
        var over = Seeds.Count == 0 && _bits.Count == 0 && _gusts.Count == 0;
        foreach (var s in Seeds.ToList())
        {
            if ((s.Age += dt) < 0) continue;
            if (s.Down >= 0) { s.Down += dt; continue; }
            if (s.Clings) Cling(s, dt);
            else Fly(s, dt);
            if (!_inUse) return;                   // (its owner has put everything away)
        }
        Seeds.RemoveAll(s => s.Down > StandSeconds || s.Kind == Kind.Far && s.Age > 4.5f || s.Shaken && !s.Clings && s.Down < 0 && s.Age - s.Stay > 2);
        foreach (var b in _bits) { b.Age += dt; b.Vel += new Vector2(0, 40 * Art) * dt; b.At += b.Vel * dt; }
        _bits.RemoveAll(b => b.Age >= b.Life);
        foreach (var g in _gusts) { g.Age += dt; if (g.Age > 0) g.At += new Vector2(g.Dir * 46 * Art * dt, 0); }
        _gusts.RemoveAll(g => g.Age >= GustSeconds);
        if (over) SetProcess(false);
        _painter.QueueRedraw();
    }

    void Fly(Seed s, float dt)
    {
        var way = Math.Sign(s.Vel.X) is var d && d != 0 ? d : 1;
        var kept = Mathf.Exp(-1.5f * dt);
        // the breath dies down to the wind; it lifts them first, then they sink, swaying
        var want = new Vector2(way * Drift * (s.Kind == Kind.Far ? 2.2f : 1) * (1 + 0.5f * Mathf.Sin(s.Age * 0.7f + s.Phase)),
            s.Kind == Kind.Far ? -26 : s.Age < 2.2f ? -20 : Sink) * Art;
        want.X += Mathf.Cos(s.Age * 1.9f + s.Phase) * 12 * Art;
        if (!s.Shaken && s.Kind == Kind.Seed && s.Age > 1.2f)
        {
            var to = _pointer - s.At;
            var inside = _pointer.X >= Position.X && _pointer.X < Position.X + Size.X && _pointer.Y >= Position.Y && _pointer.Y < _ground;
            if (inside && to.Length() < Catch * Art)
            {
                var first = Clinging == 0;
                (s.On, s.Grip, s.Vel) = (0, Vector2.FromAngle(s.Phase + s.Age) * _dice.RandfRange(3, 9) * Art + new Vector2(4, 7) * Art, Vector2.Zero);
                if (first) Clung?.Invoke();
                return;
            }
            if (inside && (s.Seeks || to.Length() < Near * 0.4f * Art)) want = want * 0.4f + to.Normalized() * Near * Art * Math.Min(1, (s.Age - 1.2f) / 2);
        }
        s.Vel = want + (s.Vel - want) * kept;
        s.At += s.Vel * dt;
        // it stays on its screen: at the edge the wind turns
        var room = 8 * Art;
        if (s.Kind != Kind.Far && (s.At.X < Position.X + room || s.At.X > Position.X + Size.X - room))
        {
            s.At.X = Math.Clamp(s.At.X, Position.X + room, Position.X + Size.X - room);
            s.Vel.X = -s.Vel.X;
        }
        if (s.Kind != Kind.Far) s.At.Y = Math.Max(s.At.Y, Position.Y + room);
        if (s.Shaken || s.Kind == Kind.Far) return;                // (it has done what it had to: it only fades)
        if (s.At.Y >= _ground || s.Age > LongestFlight) { s.At.Y = Math.Min(s.At.Y, _ground); End(s, false); }
    }

    void Cling(Seed s, float dt)
    {
        s.On += dt;
        // it trails behind a little, and flutters
        var at = _pointer + s.Grip + new Vector2(Mathf.Sin(s.Age * 5 + s.Phase), 0) * Art;
        s.At = at + (s.At - at) * Mathf.Exp(-22 * dt / Math.Max(1, Speed));
        if (s.On >= s.Stay || _pointer.X < Position.X || _pointer.X >= Position.X + Size.X || _pointer.Y < Position.Y) LetGo(s);
    }

    void LetGo(Seed s)
    {
        s.Stay = s.Age;                                            // (from here it counts how long it has been off)
        s.At = s.At.Clamp(Position, Position + (Vector2)Size);
        s.Vel = (_pointerVel * 0.25f).LimitLength(240 * Art) + new Vector2(_dice.RandfRange(-30, 30), -40) * Art;
        End(s, true);
    }

    /// <summary>To and fro and it is a shake: from the second turn on, every turn throws one or two off.</summary>
    void WatchPointer(float dt)
    {
        var at = (Vector2)Pointer();
        var vel = (at - _pointer) / dt;
        _pointer = at;
        (_turned, _turnAge) = (_turned + dt, _turnAge + dt);
        if (vel.Length() < 420 * BodySprite.UiFactor) return;
        var turned = _turnAge < 0.4f && vel.Dot(_pointerVel) < 0;
        (_pointerVel, _turnAge) = (vel, 0);
        if (!turned) return;
        _turns = _turned < 0.6f ? _turns + 1 : 1;
        _turned = 0;
        if (_turns < 2) return;
        foreach (var s in Seeds.Where(s => s.Clings).Take(_turns > 3 ? 2 : 1).ToList()) if (_inUse) LetGo(s);
    }

    sealed partial class Painter : Node2D
    {
        public SeedWindow Of = null!;

        void Show(Texture2D? picture, Vector2 at, float alpha, bool flip = false)
        {
            if (picture == null || alpha <= 0) return;
            var size = picture.GetSize() * Art;
            var corner = (at - Of.Position - size / 2).Round();
            DrawTextureRect(picture, new Rect2(corner, flip ? new Vector2(-size.X, size.Y) : size), false, new Color(1, 1, 1, Math.Min(1, alpha)));
        }

        public override void _Draw()
        {
            foreach (var g in Of._gusts)
                if (g.Age >= 0) Show(Of._puffs[Math.Min(2, (int)(g.Age / GustSeconds * 3))], g.At, 2 * (1 - g.Age / GustSeconds), g.Dir < 0);
            foreach (var s in Of.Seeds)
            {
                if (s.Age < 0) continue;
                var row = Of._pictures[s.Kind];
                var lean = s.Vel.X / Art + 10 * Mathf.Sin(s.Age * 1.9f + s.Phase);
                var pick = s.Kind == Kind.Far ? (int)(s.Age * 2 + s.Phase) & 1 : s.Down >= 0 ? 1 : lean > 16 ? 2 : lean < -16 ? 0 : 1;
                var alpha = s.Kind == Kind.Far ? (4.5f - s.Age) / 1.5f : s.Down >= 0 ? (StandSeconds - s.Down) * 2 : s.Shaken && !s.Clings ? 2 - (s.Age - s.Stay) : 1;
                Show(row[pick], s.At - new Vector2(0, s.Down >= 0 ? 5 * Art : 0), alpha);
                if (s.Kind == Kind.Wish && s.Down < 0 && ((int)(s.Age * 6) & 1) == 0)       // it glitters on its way
                {
                    var at = s.At - Of.Position + Vector2.FromAngle(s.Age * 7) * 7 * Art;
                    DrawRect(new Rect2((at / Art).Round() * Art, Vector2.One * Art), Gold[0]);
                }
            }
            foreach (var b in Of._bits) DrawRect(new Rect2(((b.At - Of.Position) / Art).Round() * Art, Vector2.One * Art), b.Colour);
        }
    }
}
