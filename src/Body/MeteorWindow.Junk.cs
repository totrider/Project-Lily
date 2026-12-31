using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Body;

// Space junk on the ground (Brain.Junk.cs, JunkArt): one of eight things in its crater. Every blow knocks a part off, which flies away from
// whoever struck, turning over, comes down and lies there a little. The first satellite still beeps; the slab hums, and is gone.
public partial class MeteorWindow
{
    sealed class Loose { public JunkArt.Part Part = null!; public Vector2 At, Vel; public float Turn, Spin, Age, Down = -1; }

    const float LooseLies = 1.6f, LooseFades = 0.7f, LooseFall = 420, BeepEvery = 1.5f, BeepSeconds = 0.75f;

    readonly List<Loose> _loose = new();
    readonly Timer _beep = new() { OneShot = true };
    Texture2D? _junkEarth, _junkSheet, _junkBits;
    JunkArt.Piece? _piece;
    int _knocked;
    float _beeping = 1, _hum, _humWant, _vanish;

    public bool IsJunk => _kind == "junk";
    /// <summary>Which of them the next one is ("satellite", "slab", ...); set before <see cref="Begin"/>.</summary>
    public string Junk { get; set; } = "satellite";
    /// <summary>Which way what comes off flies (-1 = left): away from her.</summary>
    public int Fling { get; set; } = -1;
    public int LooseParts => _loose.Count;
    /// <summary>How brightly the slab lights up (0..1).</summary>
    public float Humming => _hum;
    /// <summary>It is simply not there any more.</summary>
    public bool Vanished { get; private set; }
    public bool Beeping => _beeping < 1;
    bool Beeps => IsJunk && _piece?.Lamp != null && State == "rock" && _knocked < _piece.Blows;

    public static bool HasJunk(string id) => JunkArt.Load().Pieces.TryGetValue(id, out var piece) && BodySprite.Part("meteor_junkearth_00.png") != null
        && BodySprite.Part($"meteor_junk{id}_00.png") != null && (piece.Blows == 0 || BodySprite.Part($"meteor_junkbits{id}_00.png") != null);

    bool DressJunk()
    {
        _junkEarth = BodySprite.Part("meteor_junkearth_00.png");
        _junkSheet = BodySprite.Part($"meteor_junk{Junk}_00.png");
        _piece = JunkArt.Load().Pieces.GetValueOrDefault(Junk);
        _junkBits = _piece is { Blows: > 0 } ? BodySprite.Part($"meteor_junkbits{Junk}_00.png") : null;
        return HasJunk(Junk);
    }

    void ResetJunk()
    {
        _loose.Clear();
        _beep.Stop();
        (_knocked, _beeping, _hum, _humWant, _vanish, Vanished) = (0, 1, 0, 0, 0, false);
    }

    /// <summary>One more blow: off comes what is due.</summary>
    void KnockJunk()
    {
        if (_piece == null || _knocked >= _piece.Blows) return;
        if (_piece.Parts[_knocked++] is not { } part) return;
        var side = Fling >= 0 ? 1 : -1;
        _loose.Add(new Loose
        {
            Part = part, At = Foot + part.At * Art, Vel = new Vector2(side * _dice.RandfRange(44, 74), -_dice.RandfRange(120, 165)) * Art, Spin = side * _dice.RandfRange(7, 10),
        });
    }

    /// <summary>It gives, but holds (the user pushes while she sits on it).</summary>
    public void Jolt()
    {
        _jolt = 1;
        SetProcess(true);
    }

    /// <summary>The slab lights up, or goes dark again.</summary>
    public void Hum(float bright)
    {
        _humWant = bright;
        SetProcess(true);
    }

    /// <summary>From one moment to the next there is only a hole in the ground.</summary>
    public void Vanish()
    {
        if (State != "rock" || Vanished) return;
        (Vanished, _humWant, Stage) = (true, 0, 4);
        Twinkle(Foot - new Vector2(0, 26 * Art), 14);
        SetProcess(true);
    }

    /// <summary>False: nothing of it moves any more.</summary>
    bool TickJunk(float dt)
    {
        if (!IsJunk) return false;
        _hum = Mathf.MoveToward(_hum, _humWant, dt * 0.8f);
        if (Vanished) _vanish = Math.Min(1, _vanish + dt * 5);
        if (_beeping < 1) _beeping = Math.Min(1, _beeping + dt / BeepSeconds);
        foreach (var l in _loose)
        {
            l.Age += dt;
            if (l.Down >= 0) { l.Down += dt; continue; }
            l.Turn += l.Spin * dt;
            l.Vel.Y += LooseFall * Art * dt;
            l.At += l.Vel * dt;
            // it stays in the window's reach, and comes to lie on the ground
            l.At.X = Math.Clamp(l.At.X, Position.X + l.Part.Cell.X * Art / 2, Position.X + Size.X - l.Part.Cell.X * Art / 2);
            var low = Foot.Y - (l.Part.Rest[TurnOf(l)] - 1) * Art;
            if (l.Vel.Y <= 0 || l.At.Y < low) continue;
            l.At.Y = low;
            if (l.Vel.Y > 90 * Art) { l.Vel = new Vector2(l.Vel.X * 0.5f, -l.Vel.Y * 0.3f); l.Spin *= 0.5f; }   // one small bounce
            else l.Down = 0;
        }
        _loose.RemoveAll(l => l.Down >= LooseLies + LooseFades);
        if (Beeps && Heat <= 0 && _beeping >= 1 && _beep.IsStopped()) _beep.Start(BeepEvery / Math.Max(0.1f, Speed));
        return _loose.Count > 0 || _beeping < 1 || !Mathf.IsEqualApprox(_hum, _humWant) || _hum > 0 || (Vanished && _vanish < 1);
    }

    void Beep()
    {
        if (!InUse || !Beeps) return;
        _beeping = 0;
        SetProcess(true);
    }

    static int TurnOf(Loose l) => ((int)Mathf.Floor(l.Turn / (Mathf.Tau / JunkArt.Turns)) % JunkArt.Turns + JunkArt.Turns) % JunkArt.Turns;

    /// <summary>What it takes up of the screen (desktop px), with all that has come off it.</summary>
    void AddJunk(Action<Rect2> add)
    {
        add(new Rect2(Foot - new Vector2(JunkArt.Wide / 2f, 30) * Art, new Vector2(JunkArt.Wide, 30) * Art));
        if (_piece is { } piece && !(Vanished && _vanish >= 1))
            add(new Rect2(Foot + new Vector2(piece.Left - 2, -piece.Tall - 3) * Art, new Vector2(piece.Right - piece.Left + 4, piece.Tall + 3) * Art));
        foreach (var l in _loose) add(new Rect2(l.At - (Vector2)l.Part.Cell * Art / 2, (Vector2)l.Part.Cell * Art).Grow(6 * Art));
        if (_beeping < 1 && _piece?.Lamp is { } lamp) add(new Rect2(Foot + lamp * Art, Vector2.Zero).Grow(26 * Art));
    }

    Rect2 JunkBox => _piece is { } p ? new Rect2(Foot + new Vector2(p.Left, -p.Tall) * Art, new Vector2(p.Right - p.Left, p.Tall) * Art) : new Rect2(Foot, Vector2.Zero);

    sealed partial class Painter
    {
        void Cell(Texture2D? sheet, Rect2 from, Vector2 corner, Color tint)
        {
            if (sheet != null) DrawTextureRectRegion(sheet, new Rect2((corner - Of.Position).Round(), from.Size * Art), from, tint);
        }

        void DrawJunk(Vector2 shake, float fade)
        {
            const int wide = JunkArt.Wide, high = JunkArt.High;
            var corner = Of.Foot - new Vector2(wide / 2f, high) * Art;
            var clear = Colors.White with { A = fade };
            Rect2 From(int cell) => new(cell % JunkArt.Row * wide, cell / JunkArt.Row * high, wide, high);
            Cell(Of._junkEarth, new Rect2(0, 0, wide, high), corner, clear);
            if (Of._piece is { } piece && !(Of.Vanished && Of._vanish >= 1))
            {
                var there = clear with { A = fade * (1 - Of._vanish) };
                Cell(Of._junkSheet, From(Of._knocked), corner + shake, there);
                var light = Of.Junk == "slab" ? Of._hum * (0.72f + 0.28f * Mathf.Sin(Of._clock * 4.2f)) : Math.Clamp(Of.Heat * 1.35f, 0, 1) * (0.93f + 0.07f * Mathf.Sin(Of._clock * 5));
                if (light > 0.01f && Of._knocked == 0) Cell(Of._junkSheet, From(piece.Blows + 1), corner + shake, there with { A = there.A * light });
                if (Of._beeping < 1 && piece.Lamp is { } lamp) DrawBeep(Of.Foot + lamp * Art + shake);
            }
            Cell(Of._junkEarth, new Rect2(wide, 0, wide, high), corner, clear);
            foreach (var l in Of._loose)
            {
                var cell = l.Part.Cell;
                var sheetCell = Of._junkBits!.GetWidth() / JunkArt.Turns;                 // (each part lies in the middle of its place in the row)
                Cell(Of._junkBits, new Rect2(TurnOf(l) * sheetCell + (sheetCell - cell.X) / 2, l.Part.Row, cell.X, cell.Y), l.At - (Vector2)cell * Art / 2,
                    Colors.White with { A = fade * Math.Clamp(1 - (l.Down - LooseLies) / LooseFades, 0, 1) });
            }
        }

        /// <summary>Its lamp lights up, and two rings go out from it.</summary>
        void DrawBeep(Vector2 lamp)
        {
            var t = Of._beeping;
            var at = ((lamp - Of.Position) / Art).Round() * Art;
            void Dot(Vector2 d, Color c) => DrawRect(new Rect2(at + d.Round() * Art, Vector2.One * Art), c);
            if (t < 0.5f)
                for (var y = -2; y <= 2; y++)
                    for (var x = -2; x <= 2; x++)
                        if (x * x + y * y <= 5) Dot(new Vector2(x, y), x * x + y * y <= 1 ? new Color("fff0d8") : new Color("ff5a48") with { A = 0.75f });
            foreach (var late in new[] { 0f, 0.28f })
            {
                var s = (t - late) / 0.7f;
                if (s is <= 0 or >= 1) continue;
                var r = 5 + 17 * s;
                for (var a = 0; a < 40; a++)
                {
                    var turn = a * Mathf.Tau / 40;
                    if (Math.Abs(Mathf.Sin(turn)) < 0.75f) Dot(Vector2.FromAngle(turn) * r, new Color("ffb0a0") with { A = 0.85f * (1 - s) });
                }
            }
        }
    }
}
