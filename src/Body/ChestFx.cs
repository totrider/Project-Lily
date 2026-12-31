using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

/// <summary>
/// What a cursed chest over her head gives off, in front of her in her own window: tears and the puddle they make, sparks and steam,
/// foam bubbles and notes, hearts. Small pixel shapes, never turned, under one dark outline. A frame callback only while something moves.
/// The caller keeps the window open for it (BodySprite.FindRegion).
/// </summary>
public partial class ChestFx : Node2D
{
    static readonly Dictionary<string, string[]> Shapes = new()
    {
        ["tear"] = new[] { " a ", " b ", "bab", "bbb", " c " },
        ["drop"] = new[] { "ab", "bc" },
        ["spark"] = new[] { "a" },
        ["ember"] = new[] { " b ", "bab", " b " },
        ["bubble"] = new[] { " bb ", "ba b", "b  b", " bb " },
        ["note"] = new[] { "  bb", "  b ", "  b ", "abb ", "bbb " },
        ["notes"] = new[] { " bbbb", " b  b", " b  b", "ab ab", "bb bb" },
        ["heart"] = new[] { "ab bb", "abbbb", "bbbbc", " bbc ", "  c  " },
        ["steam1"] = new[] { " a ", "aaa", " a " },
        ["steam2"] = new[] { " aa  ", "aaaa ", "aaaaa", " aaa " },
    };
    static readonly Color Line = new("241a2c");
    static readonly Color[] Water = { new("f0fcff"), new("8cd4ff"), new("4ca4e8") };
    static readonly Color[] Fire = { new("fff6b0"), new("ffb030"), new("f06018") };
    static readonly Color[] Steam = { new("e8e4ec"), new("d0ccd8"), new("b0acbc") };
    static readonly Color[] Foam = { new("ffffff"), new("fff0c8"), new("e0c890") };
    static readonly Color[] Tune = { new("ffe890"), new("ffc848"), new("d89020") };
    static readonly Color[] Love = { new("ffd0dc"), new("f0607c"), new("b03054") };

    sealed class Bit { public string Shape = ""; public Color[] Tones = Water; public Vector2 At, Vel; public float Fall, Life, Age, Floor = float.MaxValue, Sway; public bool Dry; }

    readonly List<Bit> _bits = new();
    readonly RandomNumberGenerator _dice = new();
    float _puddle, _ripple;

    /// <summary>The ground (window px), and the middle of the puddle.</summary>
    public Vector2 Ground { get; set; }
    /// <summary>1 = as designed; the self-test speeds it up.</summary>
    public float Speed { get; set; } = 1f;
    public int Bits => _bits.Count;
    /// <summary>How far the puddle has spread, 0..1.</summary>
    public float Puddle => _puddle;

    static float Art => BodySprite.ArtScale;

    public ChestFx()
    {
        TextureFilter = TextureFilterEnum.Nearest;
        _dice.Randomize();
        SetProcess(false);
        AddChild(_pool = new Pool { Of = this, ZIndex = -1 });
    }

    /// <summary>The puddle, behind her: she stands in it.</summary>
    sealed partial class Pool : Node2D
    {
        public ChestFx Of = null!;
        public override void _Draw() { if (Of._puddle > 0.03f) Of.DrawPuddle(this); }
    }

    readonly Pool _pool;

    void Redraw() { QueueRedraw(); _pool.QueueRedraw(); }

    void Add(Bit bit) { _bits.Add(bit); SetProcess(true); }
    float R(float a, float b) => _dice.RandfRange(a, b);

    public void SetPuddle(float size)
    {
        _puddle = Math.Clamp(size, 0f, 1f);
        SetProcess(true);
        Redraw();
    }

    public void Tear(Vector2 from) => Add(new Bit { Shape = "tear", At = from, Vel = new Vector2(R(-6, 6), R(0, 20)) * Art, Fall = 260, Life = 3f, Floor = Ground.Y });

    /// <summary>Water flies up: a tear on the ground, a foot in the puddle.</summary>
    public void Splash(Vector2 at, int count, float high)
    {
        for (var i = 0; i < Effects.Few(count); i++)
            Add(new Bit { Shape = "drop", At = at, Vel = new Vector2(R(-46, 46), -R(0.4f, 1f) * high) * Art, Fall = 260, Life = R(0.3f, 0.6f), Floor = Ground.Y + Art, Dry = true });
    }

    /// <summary>The user throws water at it: it runs together from all round and hisses off as steam.</summary>
    public void Douse(Vector2 at)
    {
        for (var i = 0; i < Effects.Few(12); i++) Add(new Bit { Shape = i % 3 == 0 ? "tear" : "drop", At = at + new Vector2(R(-18, 18), R(-20, -6)) * Art, Vel = new Vector2(R(-20, 20), R(-10, 40)) * Art, Fall = 220, Life = R(0.3f, 0.6f) });
        for (var i = 0; i < Effects.Few(7); i++) Puff(at + new Vector2(R(-16, 16), R(-14, 0)) * Art);
    }

    public void Puff(Vector2 at) => Add(new Bit { Shape = R(0, 1) < 0.5f ? "steam1" : "steam2", Tones = Steam, At = at, Vel = new Vector2(R(-6, 6), R(-34, -18)) * Art, Life = R(0.6f, 1.1f), Sway = 5 });
    public void Ember(Vector2 at) => Add(new Bit { Shape = R(0, 1) < 0.4f ? "ember" : "spark", Tones = Fire, At = at, Vel = new Vector2(R(-26, 26), R(-52, -14)) * Art, Fall = 60, Life = R(0.4f, 0.9f) });
    // (the top of the window is close above a chest: these go off to the sides)
    public void Bubble(Vector2 at, int side) => Add(new Bit { Shape = "bubble", Tones = Foam, At = at, Vel = new Vector2(side * R(8, 20), R(-9, 3)) * Art, Life = R(0.8f, 1.5f), Sway = 2 });
    public void Note(Vector2 at, int side) => Add(new Bit { Shape = R(0, 1) < 0.5f ? "note" : "notes", Tones = Tune, At = at, Vel = new Vector2(side * R(10, 20), R(-9, 0)) * Art, Life = R(1f, 1.6f), Sway = 3 });
    public void Heart(Vector2 at) => Add(new Bit { Shape = "heart", Tones = Love, At = at, Vel = new Vector2(R(-22, 22), R(-26, -10)) * Art, Life = R(0.8f, 1.3f), Sway = 6 });

    public void Clear()
    {
        _bits.Clear();
        _puddle = 0;
        SetProcess(false);
        Redraw();
    }

    public override void _Process(double delta)
    {
        var dt = (float)Math.Min(delta, 0.05) * Speed;
        _ripple += dt;
        for (var i = _bits.Count - 1; i >= 0; i--)
        {
            var b = _bits[i];
            b.Age += dt;
            b.Vel.Y += b.Fall * Art * dt;
            b.At += b.Vel * dt;
            if (b.At.Y < b.Floor && b.Age < b.Life) continue;
            _bits.RemoveAt(i);
            if (b.At.Y >= b.Floor && !b.Dry) Splash(new Vector2(b.At.X, b.Floor - Art), 3, 34);
        }
        if (_bits.Count == 0 && _puddle <= 0) SetProcess(false);
        Redraw();
    }

    public override void _Draw()
    {
        // all the outlines first, so that shapes that touch run together
        foreach (var pass in new[] { true, false })
            foreach (var b in _bits)
            {
                var rows = Shapes[b.Shape];
                var at = ((b.At + new Vector2(b.Sway * Art * Mathf.Sin(b.Age * 4f), 0)) / Art).Round() - new Vector2(rows[0].Length / 2, rows.Length / 2);
                var left = b.Life - b.Age;
                var soft = b.Tones == Steam;
                if (pass && (soft || b.Shape == "spark")) continue;
                var alpha = soft ? 0.75f * Mathf.Clamp(left / b.Life, 0, 1) : Mathf.Clamp(left / 0.2f, 0, 1);
                for (var y = 0; y < rows.Length; y++)
                    for (var x = 0; x < rows[y].Length; x++)
                    {
                        if (rows[y][x] == ' ') continue;
                        var p = (at + new Vector2(x, y)) * Art;
                        if (pass) { DrawRect(new Rect2(p - new Vector2(Art, 0), new Vector2(3, 1) * Art), new Color(Line, alpha)); DrawRect(new Rect2(p - new Vector2(0, Art), new Vector2(1, 3) * Art), new Color(Line, alpha)); }
                        else DrawRect(new Rect2(p, Vector2.One * Art), new Color(b.Tones[rows[y][x] - 'a'], alpha));
                    }
            }
    }

    void DrawPuddle(Node2D on)
    {
        var foot = (Ground / Art).Round();
        var half = 6 + Mathf.RoundToInt(24 * _puddle);
        var rows = _puddle < 0.35f ? 2 : _puddle < 0.7f ? 3 : 4;
        for (var y = -1; y <= rows; y++)
        {
            var u = (y + 0.5f - rows / 2f) / (rows / 2f + 1f);
            var wide = Mathf.RoundToInt(half * Mathf.Sqrt(Math.Max(0, 1 - u * u)));
            var row = foot + new Vector2(-wide, y - rows + 2);
            on.DrawRect(new Rect2((row - Vector2.Right) * Art, new Vector2(wide * 2 + 2, 1) * Art), new Color("1c5490"));
            if (y < 0 || y == rows) continue;
            on.DrawRect(new Rect2(row * Art, new Vector2(wide * 2, 1) * Art), Water[y == 0 ? 1 : 2]);
            var x = Mathf.PosMod((int)(_ripple * 7) + y * 13, Math.Max(1, wide * 2 - 5));
            on.DrawRect(new Rect2((row + new Vector2(x, 0)) * Art, new Vector2(4, 1) * Art), Water[0]);
        }
    }
}
