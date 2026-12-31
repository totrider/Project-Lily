using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// A whole row of ordinary crops on the taskbar, grown under the harvest moon (rules of <see cref="OverlayWindow"/>). One window along the
/// ground; only what stands there is let through. The higher the moon, the further they are (<see cref="Shine"/>); ripe, each takes a click;
/// picked, what it bore flies to her pouch and bare earth stays. On every frame only while something moves. Its owner: Brain.HarvestMoon.cs.
/// </summary>
public partial class CropRowWindow : OverlayWindow
{
    protected override bool CatchesClicks => true;

    public sealed class Plant
    {
        public string Id = "";
        public int Count = 1;                    // how many it bears
        public float X;                          // desktop px
        public int Stage;                        // 0 = seeds, 3 = ripe, 4 = picked
        public float Late;                       // it follows the moon this much later (0..1)
        public bool Out = true;                  // false while something else has its place
        public double Taken;                     // for how long (s)
        internal float Pop = 1;                  // a new stage: 0 = just there, 1 = settled
        internal readonly Texture2D?[] Pictures = new Texture2D?[5];
        public bool Ripe => Stage == 3;
    }

    sealed class Flight { public Texture2D Picture = null!; public Vector2 From; public Func<Vector2> To = null!; public float Age; }
    sealed class Bit { public Vector2 At, Vel; public float Age, Life, Fall; public Color Colour; }

    const float High = 130, Tall = 26, FlySeconds = 0.6f;          // art px of room above the ground; a plant with its bounce
    static readonly bool Headless = DisplayServer.GetName() == "headless";
    static readonly Color[] Soil = { new("8e6442"), new("5c3a24"), new("744c30") };
    static readonly Color[] Gold = { new("fffbe0"), new("ffe48c"), new("f8c050") };

    readonly Painter _painter;
    readonly Timer _tick = new();
    readonly RandomNumberGenerator _dice = new();
    readonly List<Flight> _flights = new();
    readonly List<Bit> _bits = new();
    float _ground, _shine;
    bool _inUse, _shown, _leaving;
    int[] _skyline = Array.Empty<int>();

    public List<Plant> Plants { get; } = new();
    public bool InUse => _inUse;
    public float Speed { get; set; } = 1;
    /// <summary>Is the moon up? (Then motes of its light sink onto them.)</summary>
    public bool Moonlit { get; set; }
    public int Flying => _flights.Count;
    public event Action<Plant>? Clicked;

    static float Art => BodySprite.ArtScale;

    public CropRowWindow()
    {
        _painter = new Painter { Of = this, TextureFilter = CanvasItem.TextureFilterEnum.Nearest, Visible = false };
        AddChild(_painter);
        AddChild(_tick);
        _tick.Timeout += Motes;
        SetProcess(false);
        _dice.Randomize();
    }

    /// <summary>The row lies in the ground (desktop px).</summary>
    public void Begin(IEnumerable<Plant> plants, float ground)
    {
        var generation = Restart();
        Clear();
        Plants.AddRange(plants);
        if (Plants.Count == 0) return;
        foreach (var plant in Plants)
            for (var i = 0; i < 5; i++) plant.Pictures[i] = BodySprite.Part($"plant_{plant.Id}_{i:00}.png");
        _inUse = true;
        Hold();
        MousePassthrough = true;
        _painter.Visible = _shown = false;
        var side = (int)(70 * Art);                                 // (she stands beside the last one, and what is picked flies to her)
        var (left, right) = ((int)Plants.Min(p => p.X) - side, (int)Plants.Max(p => p.X) + side);
        var box = Fit(new Rect2I(left, (int)(ground - High * Art), right - left, (int)(High * Art)));
        _ground = box.End.Y;
        Position = box.Position;
        Size = box.Size;
        Reveal(generation);
    }

    async void Reveal(int generation)
    {
        if (!Headless && !await Settle(generation)) return;
        _painter.Visible = _shown = true;
        _tick.Start(Effects.Light ? 0.9 : 0.35);
        Refresh();
    }

    void Clear()
    {
        Plants.Clear();
        _flights.Clear();
        _bits.Clear();
        _tick.Stop();
        (_shine, _leaving, Moonlit) = (0, false, false);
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

    /// <summary>The light of the moon, 0 to 1: under it they grow, each in its turn.</summary>
    public void Shine(float light)
    {
        _shine = Math.Max(_shine, light);
        foreach (var plant in Plants)
        {
            var own = (_shine - plant.Late * 0.3f) / 0.7f;
            var stage = own >= 0.98f ? 3 : own >= 0.6f ? 2 : own >= 0.25f ? 1 : 0;
            if (plant.Stage >= stage) continue;
            (plant.Stage, plant.Pop) = (stage, 0);
            Spray(plant.X, stage == 1 ? 5 : 2, Soil, 40, 90, 300);
            if (stage == 3) Spray(plant.X, 7, Gold, 14, 46, 0, 14);
            SetProcess(true);
        }
        Refresh();
    }

    /// <summary>It is picked: what it bore flies <paramref name="to"/> her (desktop px, asked all the way).</summary>
    public void Pick(Plant plant, Texture2D? crop, Func<Vector2> to)
    {
        if (!plant.Ripe) return;
        (plant.Stage, plant.Pop) = (4, 0);
        Spray(plant.X, 6, Soil, 40, 100, 300);
        for (var i = 0; crop != null && i < plant.Count; i++)
            _flights.Add(new Flight { Picture = crop, From = new Vector2(plant.X, _ground - 12 * Art), To = to, Age = -0.16f * i });
        SetProcess(true);
        Refresh();
    }

    /// <summary>The bare earth goes down into the ground.</summary>
    public void Leave() { _leaving = true; foreach (var plant in Plants) plant.Pop = 0; SetProcess(true); }

    void Spray(float x, int count, Color[] tones, float least, float most, float fall, float up = 3)
    {
        for (var i = 0; i < Effects.Few(count); i++)
            _bits.Add(new Bit { At = new Vector2(x + _dice.RandfRange(-5, 5) * Art, _ground - up * Art), Vel = Vector2.FromAngle(-_dice.RandfRange(0.15f, 0.85f) * Mathf.Pi) * _dice.RandfRange(least, most) * Art,
                Life = fall > 0 ? 1 : _dice.RandfRange(0.4f, 0.9f), Fall = fall, Colour = tones[_dice.RandiRange(0, tones.Length - 1)] });
    }

    /// <summary>Now and then a mote of moonlight sinks onto one of them.</summary>
    void Motes()
    {
        if (!Moonlit) return;
        var seen = Plants.Where(p => p.Out && p.Stage < 4).ToList();
        if (seen.Count == 0) return;
        var plant = seen[_dice.RandiRange(0, seen.Count - 1)];
        _bits.Add(new Bit { At = new Vector2(plant.X + _dice.RandfRange(-9, 9) * Art, _ground - _dice.RandfRange(34, 46) * Art), Vel = new Vector2(_dice.RandfRange(-3, 3), 15) * Art, Life = _dice.RandfRange(1.2f, 2f), Colour = Gold[_dice.RandiRange(0, 2)] });
        SetProcess(true);
    }

    public override void _Process(double delta)
    {
        var dt = (float)Math.Clamp(delta, 0.001, 0.05) * Speed;
        var busy = false;
        foreach (var plant in Plants) if (plant.Pop < 1) { plant.Pop = Math.Min(1, plant.Pop + dt / 0.32f); busy = true; }
        foreach (var f in _flights) f.Age += dt;
        foreach (var f in _flights.Where(f => f.Age >= FlySeconds))
            for (var i = 0; i < Effects.Few(4); i++)
                _bits.Add(new Bit { At = f.To(), Vel = Vector2.FromAngle(_dice.Randf() * Mathf.Tau) * _dice.RandfRange(10, 34) * Art, Life = 0.35f, Colour = Gold[i % 3] });
        _flights.RemoveAll(f => f.Age >= FlySeconds);
        foreach (var b in _bits)
        {
            b.Age += dt;
            b.Vel.Y += b.Fall * Art * dt;
            b.At += b.Vel * dt;
        }
        _bits.RemoveAll(b => b.Age >= b.Life || b.At.Y > _ground);
        if (!busy && _flights.Count == 0 && _bits.Count == 0) SetProcess(false);
        Refresh();
    }

    Vector2 Place(Flight f)
    {
        var t = Math.Clamp(f.Age / FlySeconds, 0, 1);
        return f.From.Lerp(f.To(), t) - new Vector2(0, 38 * Art * 4 * t * (1 - t));
    }

    public void Refresh()
    {
        if (!_inUse || !_shown) return;
        MousePassthrough = !Plants.Any(p => p.Ripe && p.Out);
        _painter.QueueRedraw();
        Region();
    }

    /// <summary>Steps along the ground: columns where something stands or flies, nothing between.</summary>
    void Region()
    {
        const int step = 6;                                                   // art px a column
        var line = new int[Mathf.CeilToInt(Size.X / (step * Art))];
        void Raise(float x, float half, float high)
        {
            var (a, b) = ((int)Mathf.Floor((x - half * Art - Position.X) / (step * Art)), (int)Mathf.Floor((x + half * Art - Position.X) / (step * Art)));
            var up = (Mathf.CeilToInt(high) / 8 + 1) * 8;
            for (var i = Math.Max(0, a); i <= Math.Min(line.Length - 1, b); i++) line[i] = Math.Max(line[i], up);
        }
        foreach (var p in Plants) if (p.Out) Raise(p.X, 11, Tall);
        foreach (var f in _flights) if (f.Age >= 0 && Place(f) is var at) Raise(at.X, 13, (_ground - at.Y) / Art + 14);
        foreach (var b in _bits) Raise(b.At.X, 4, (_ground - b.At.Y) / Art + 6);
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

    /// <summary>A click at a place in desktop pixels (the mouse, or a test).</summary>
    public void Click(Vector2 place)
    {
        if (!_inUse || place.Y < _ground - (Tall + 4) * Art) return;
        if (Plants.Where(p => p.Ripe && p.Out && Math.Abs(p.X - place.X) <= 13 * Art).OrderBy(p => Math.Abs(p.X - place.X)).FirstOrDefault() is { } plant) Clicked?.Invoke(plant);
    }

    sealed partial class Painter : Node2D
    {
        public CropRowWindow Of = null!;

        public override void _Draw()
        {
            foreach (var p in Of.Plants)
            {
                if (!p.Out || p.Pictures[p.Stage] is not { } picture) continue;
                var s = Mathf.Sin(p.Pop * Mathf.Pi) * (1 - p.Pop * 0.4f);
                var scale = Of._leaving ? new Vector2(1, 1 - p.Pop) : new Vector2(1 - 0.12f * s, 1 + 0.2f * s);
                var size = picture.GetSize() * Art * scale;
                DrawTextureRect(picture, new Rect2((new Vector2(p.X - size.X / 2, Of._ground - size.Y) - Of.Position).Round(), size), false);
            }
            foreach (var f in Of._flights)
            {
                if (f.Age < 0) continue;
                var size = f.Picture.GetSize() * Art * Mathf.Lerp(1, 0.4f, Mathf.SmoothStep(0.55f, 1, f.Age / FlySeconds));
                DrawTextureRect(f.Picture, new Rect2((Of.Place(f) - Of.Position - size / 2).Round(), size), false);
            }
            foreach (var b in Of._bits) DrawRect(new Rect2(((b.At - Of.Position) / Art).Round() * Art, Vector2.One * Art), b.Fall > 0 ? b.Colour : new Color(b.Colour, Math.Min(1, 2.5f * (1 - b.Age / b.Life))));
        }
    }
}
