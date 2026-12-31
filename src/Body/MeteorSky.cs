using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// A meteor on its way (rules of <see cref="OverlayWindow"/>): a light in the sky that grows, the fall with its burning tail, the smoke it
/// leaves hanging, and the strike. Clicks go through all of it. A frame callback from the first light until the last of the smoke has gone;
/// then it puts itself away. What lies on the ground afterwards is <see cref="MeteorWindow"/>.
/// </summary>
public partial class MeteorSky : OverlayWindow
{
    sealed class Bit { public Vector2 At, Vel; public float Age, Life, Fall; public Color Colour; public Texture2D? Picture; public bool Puff; }

    const int Steps = 9;
    const float StepSeconds = 0.085f;
    public const float SignSeconds = 2.6f;
    /// <summary>The middle of the rock above the ground as it lies, art px.</summary>
    public const float Lying = 16;
    /// <summary>What it can come in at, degrees off straight down: one drawing for each (ANGLES in lily_meteor.py).</summary>
    public static readonly int[] Angles = { 10, 26, 41, 55, 67 };
    static readonly Vector2 Heart = new(122, 122);         // the middle of the rock in the falling picture
    const int FallCell = 150;
    const float Reach = 92;                                // from its middle to the end of its tail, art px
    static readonly Dictionary<string, Color[]> Tones = new()
    {
        ["stone"] = new Color[] { new("fffce0"), new("ffe470"), new("ffbc34"), new("f88c1c") },
        ["geode"] = new Color[] { new("fff8ff"), new("f0ccff"), new("dc9cff"), new("bc68f0") },
        ["tib"] = new Color[] { new("fbfff0"), new("d0ffa4"), new("98fc6c"), new("58e044") },
        ["blue"] = new Color[] { new("f8ffff"), new("c0f0ff"), new("84d8ff"), new("4cacfc") },
        ["egg"] = new Color[] { new("fbffe0"), new("e4f48c"), new("b8d850"), new("e08c34") },
        ["junk"] = new Color[] { new("fff6e0"), new("ffd88c"), new("ffac54"), new("f07c34") },
        ["star"] = new Color[] { new("ffffff"), new("fff8c4"), new("ffec88"), new("ffd44c") },
    };

    readonly Painter _painter;
    readonly RandomNumberGenerator _dice = new();
    readonly List<Bit> _bits = new();
    readonly Texture2D?[] _fall = new Texture2D?[5], _blast = new Texture2D?[Steps], _puff = new Texture2D?[5], _sign = new Texture2D?[6], _clods = new Texture2D?[3];
    string _kind = "stone";
    Texture2D? _tumble;
    Vector2 _from, _foot;
    int _angle;
    float _clock, _trail;
    bool _shown;
    Rect2 _region;

    /// <summary>"" (none), "sign", "fall", "blast" (and the smoke after it).</summary>
    public string State { get; private set; } = "";
    public bool InUse => State.Length > 0;
    public float Speed { get; set; } = 1;
    /// <summary>Which piece of space junk comes down, when it is one; set before <see cref="Begin"/>.</summary>
    public string Junk { get; set; } = "satellite";
    /// <summary>Where the light is, and which of <see cref="Angles"/> it comes in at.</summary>
    public Vector2 From => _from;
    public int Angle => _angle;
    /// <summary>How long the fall takes: a longer way takes longer, though not in proportion.</summary>
    public float FallSeconds { get; private set; } = 0.75f;
    /// <summary>The middle of the light, then of the falling rock (desktop px).</summary>
    public Vector2 At { get; private set; }
    /// <summary>It lets go of the sky.</summary>
    public event Action? Falls;
    /// <summary>It strikes the ground.</summary>
    public event Action? Struck;

    static float Art => BodySprite.ArtScale;
    public static Color Tone(string kind, int n) => (Tones.GetValueOrDefault(kind) ?? Tones["stone"])[n & 3];

    public MeteorSky()
    {
        _painter = new Painter { Of = this, TextureFilter = CanvasItem.TextureFilterEnum.Nearest, Visible = false };
        AddChild(_painter);
        SetProcess(false);
        _dice.Randomize();
        Fill(_puff, "meteor_puff");
        Fill(_sign, "meteor_sign");
        Fill(_clods, "bombbit_clod");
        Dress("stone");
    }

    static void Fill(Texture2D?[] row, string name) { for (var i = 0; i < row.Length; i++) row[i] = BodySprite.Part($"{name}_{i:00}.png"); }

    void Dress(string kind)
    {
        _kind = kind;
        _tumble = kind == "junk" ? BodySprite.Part($"meteor_junkfall{Junk}_00.png") : null;
        if (kind is "egg" or "dino" or "junk") kind = "stone";                  // (on its way it is one more burning rock)
        Fill(_fall, "meteor_fall" + kind);
        Fill(_blast, kind == "stone" ? "bombbit_blast" : "meteor_blast" + kind);
    }

    /// <summary>All the pictures for this kind are there.</summary>
    public bool Has(string kind)
    {
        Dress(kind);
        return new[] { _fall, _blast, _puff, _sign, _clods }.All(row => row.All(p => p != null)) && (kind != "junk" || _tumble != null);
    }

    /// <summary>A light appears at <paramref name="from"/>; what it is comes down at <paramref name="foot"/> (desktop px, on the ground) along <see cref="Angles"/>[<paramref name="angle"/>].</summary>
    public void Begin(string kind, Vector2 from, Vector2 foot, int angle)
    {
        var generation = Restart();
        PutAway();
        Dress(kind);
        (_from, _foot, At, _clock, _trail, State) = (from, foot, from, 0, 0, "sign");
        _angle = angle;
        FallSeconds = Math.Clamp(from.DistanceTo(foot) / (760 * Art), 0.7f, 1.9f);
        var side = 100 * Art;
        var box = new Rect2(new Vector2(Math.Min(from.X, foot.X) - side, from.Y - 26 * Art), new Vector2(Math.Abs(foot.X - from.X) + 2 * side, foot.Y - from.Y + 26 * Art));
        var fit = Fit(new Rect2I((Vector2I)box.Position, (Vector2I)box.Size));
        Position = fit.Position;
        Size = fit.Size;
        SetProcess(true);
        Reveal(generation);
    }

    async void Reveal(int generation)
    {
        if (DisplayServer.GetName() != "headless" && !await Settle(generation)) return;
        _painter.Visible = _shown = true;
        Refresh();
    }

    public void PutAway()
    {
        if (!InUse) return;
        State = "";
        Cancel();
        _bits.Clear();
        SetProcess(false);
        _shown = false;
        Hold();
        _painter.Visible = false;
        Size = IdleSize;
    }

    protected override void Hold()
    {
        _region = default;
        base.Hold();
    }

    public override void _Process(double delta)
    {
        var dt = (float)Math.Clamp(delta, 0.001, 0.05) * Speed;
        _clock += dt;
        if (State == "sign" && _clock >= SignSeconds) { (State, _clock) = ("fall", 0); Falls?.Invoke(); }
        else if (State == "fall") Fall();
        else if (State == "blast" && _clock > Steps * StepSeconds && _bits.Count == 0) { PutAway(); return; }
        if (!InUse) return;
        foreach (var b in _bits)
        {
            b.Age += dt;
            b.Vel.Y += b.Fall * Art * dt;
            b.At += b.Vel * dt;
            if (!b.Puff && b.At.Y > _foot.Y - Art && b.Vel.Y > 0) b.Age = b.Life;
        }
        _bits.RemoveAll(b => b.Age >= b.Life);
        Refresh();
    }

    void Fall()
    {
        var t = Math.Min(1, _clock / FallSeconds);
        var to = _foot - new Vector2(0, Lying * Art);
        At = _from.Lerp(to, Mathf.Pow(t, 1.25f));
        // smoke where the end of its tail was, and sparks torn off it
        var gap = Effects.Every(11) * Art;
        var back = (_from - to).Normalized() * Reach * Art;
        for (var way = At.DistanceTo(_from) - Reach * Art; _trail < way; _trail += gap)
        {
            var at = _from + (to - _from).Normalized() * _trail + new Vector2(_dice.RandfRange(-3, 3), _dice.RandfRange(-3, 3)) * Art;
            _bits.Add(new Bit { At = at, Vel = new Vector2(_dice.RandfRange(-3, 3), _dice.RandfRange(-9, -4)) * Art, Life = _dice.RandfRange(1.0f, 1.6f), Puff = true });
        }
        if (_dice.Randf() < 0.6f) Spark(At + back * _dice.RandfRange(0.05f, 0.5f), 30, 1);
        if (t >= 1) Strike();
    }

    void Spark(Vector2 at, float fast, int count)
    {
        for (var i = 0; i < count; i++)
            _bits.Add(new Bit { At = at, Vel = Vector2.FromAngle(_dice.Randf() * Mathf.Tau) * _dice.RandfRange(0.3f, 1) * fast * Art, Life = _dice.RandfRange(0.25f, 0.6f), Fall = 90, Colour = Tone(_kind, _dice.RandiRange(0, 3)) });
    }

    void Strike()
    {
        // the rest of the trail, down to the ground
        var to = _foot - new Vector2(0, Lying * Art);
        for (var far = _from.DistanceTo(to) - 24 * Art; _trail < far; _trail += Effects.Every(11) * Art)
            _bits.Add(new Bit { At = _from + (to - _from).Normalized() * _trail, Vel = new Vector2(_dice.RandfRange(-3, 3), -6) * Art, Life = _dice.RandfRange(1.1f, 1.7f), Puff = true });
        (State, _clock) = ("blast", 0);
        // earth goes up in a wide crown, more of it the way it was going
        var way = Math.Sign(_foot.X - _from.X);
        for (var i = 0; i < Effects.Few(26); i++)
        {
            var a = _dice.RandfRange(0.18f, 0.46f) * Mathf.Pi;
            var side = _dice.Randf() < 0.62f ? way : -way;
            _bits.Add(new Bit
            {
                At = _foot + new Vector2(side * _dice.RandfRange(4, 20), -5) * Art, Vel = new Vector2(side * Mathf.Cos(a), -Mathf.Sin(a)) * _dice.RandfRange(110, 240) * Art,
                Life = 1.6f, Fall = 430, Picture = _clods[_dice.RandiRange(0, 2)],
            });
        }
        Spark(_foot - new Vector2(0, 14 * Art), 230, Effects.Few(26));
        Struck?.Invoke();
    }

    void Refresh()
    {
        if (!InUse || !_shown) return;
        _painter.QueueRedraw();
        // a box round what there is to see, in coarse steps
        Rect2? box = null;
        void Add(Vector2 at, float half) { var r = new Rect2(at - Vector2.One * half * Art, Vector2.One * half * 2 * Art); box = box?.Merge(r) ?? r; }
        if (State == "sign") Add(_from, 25);
        if (State == "fall") { Add(At, _tumble != null ? 47 : 30); Add(At + (_from - _foot).Normalized() * 90 * Art, 30); }
        if (State == "blast") box = new Rect2(_foot - new Vector2(82, 124) * Art, new Vector2(164, 124) * Art);
        foreach (var b in _bits) Add(b.At, b.Puff ? 13 : 6);
        if (box is not { } all) return;
        const int step = 24;
        var (a, z) = (((all.Position - Position) / step).Floor() * step, ((all.End - Position) / step).Ceil() * step);
        var want = new Rect2(a, z - a).Intersection(new Rect2(Vector2.Zero, Size));
        if (want == _region || want.Size.X < 3 || want.Size.Y < 3) return;
        _region = want;
        DisplayServer.WindowSetMousePassthrough(new[] { want.Position, new Vector2(want.End.X, want.Position.Y), want.End, new Vector2(want.Position.X, want.End.Y) }, GetWindowId());
    }

    sealed partial class Painter : Node2D
    {
        public MeteorSky Of = null!;

        void Put(Texture2D? picture, Vector2 middle, Color tint)
        {
            if (picture == null) return;
            var size = picture.GetSize() * Art;
            DrawTextureRect(picture, new Rect2((middle - Of.Position - size / 2).Round(), size), false, tint);
        }

        public override void _Draw()
        {
            foreach (var b in Of._bits.Where(b => b.Puff)) Put(Of._puff[Math.Min(4, (int)(b.Age / b.Life * 5))], b.At, Colors.White);
            if (Of.State == "sign")
            {
                // it twinkles as it grows, and flares up just before it falls
                var t = Of._clock / SignSeconds;
                var size = t * 5.4f + 0.7f * Mathf.Sin(Of._clock * 9) * Mathf.Sin(Of._clock * 3.7f + 1);
                if (Of._kind != "junk" || Of._clock % 0.5f < 0.34f)      // (what somebody built blinks)
                Put(Of._sign[Math.Clamp((int)size, 0, 5)], Of._from, Tone(Of._kind, t > 0.9f ? 0 : 1) with { A = Math.Min(1, 0.35f + t * 3) });
            }
            if (Of.State == "fall" && Of._fall[Of._angle] is { } rock)
            {
                var left = Of._foot.X < Of._from.X;
                DrawSetTransform((Of.At - Of.Position).Round(), 0, new Vector2(left ? -Art : Art, Art));
                DrawTextureRectRegion(rock, new Rect2(-Heart, Vector2.One * FallCell), new Rect2((int)(Of._clock * 18) % 4 * FallCell, 0, FallCell, FallCell));
                DrawSetTransform(Vector2.Zero);
                if (Of._tumble is { } junk)                                      // head over heels in the middle of the fire
                {
                    const int cell = JunkArt.FallCell;
                    var turn = (int)(Of._clock * 18) % JunkArt.Falls;
                    DrawTextureRectRegion(junk, new Rect2((Of.At - Of.Position - Vector2.One * cell * Art / 2).Round(), Vector2.One * cell * Art), new Rect2((left ? JunkArt.Falls - 1 - turn : turn) * cell, 0, cell, cell));
                }
            }
            var step = Of.State == "blast" ? (int)(Of._clock / StepSeconds) : -1;
            if (step is >= 0 and < Steps && Of._blast[step] is { } blast)
                Put(blast, Of._foot - new Vector2(0, blast.GetHeight() * Art / 2), Colors.White with { A = step < Steps - 3 ? 1 : 1 - 0.25f * (step - Steps + 4) });
            foreach (var b in Of._bits)
            {
                if (b.Puff) continue;
                if (b.Picture != null) { Put(b.Picture, b.At, Colors.White); continue; }
                var at = ((b.At - Of.Position) / Art).Round() * Art;
                DrawRect(new Rect2(at, Vector2.One * Art), b.Colour);
                if (b.Age > b.Life * 0.4f) continue;
                foreach (var d in new[] { Vector2.Left, Vector2.Right, Vector2.Up, Vector2.Down }) DrawRect(new Rect2(at + d * Art, Vector2.One * Art), b.Colour.Darkened(0.12f));
            }
        }
    }
}
