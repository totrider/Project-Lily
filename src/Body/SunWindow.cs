using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// The little suns of the smiling sunflower (rules of <see cref="OverlayWindow"/>): each comes out of its face in a high arc, lies on the
/// taskbar with its rays turning, and when it is taken rises, swells and bursts into sparkles. It shows what its owner
/// (Brain.Sunflower.cs) says is there and beats time for the flower itself (<see cref="Beat"/>), which stands in the plant window.
/// Only a sun takes a click, in the air too. Drawn ten times a second, on every frame only while something flies.
/// </summary>
public partial class SunWindow : OverlayWindow
{
    protected override bool CatchesClicks => true;
    public sealed class Sun
    {
        public float X;                          // where it lies, or will (desktop px)
        public bool Big;
        public Vector2 From;
        public float Fly;                        // 0 = just out of the flower, 1 = it lies there
        public bool Out = true;                  // false while something else has its place
        public double Taken;                     // seconds its place has been taken
        public float Gone = -1;                  // below 0 = still to be had, else how far it has burst (0..1)
        public bool Lies => Fly >= 1 && Gone < 0;
        public int Half => Big ? 14 : 9;         // to the tips of its rays, art px
    }

    sealed class Spark { public Vector2 At, Vel; public float Age, Life; public int Tone; }

    const int Side = 128, High = 104;            // art px of room beside and above
    const float FlySeconds = 1.05f, BurstSeconds = 0.5f;
    static readonly bool Headless = DisplayServer.GetName() == "headless";
    static readonly Color[] Tones = { new("fff6b0"), new("ffd848"), new("f4a81c") };

    readonly Painter _painter;
    readonly Timer _tick = new();
    readonly RandomNumberGenerator _dice = new();
    readonly List<Spark> _sparks = new();
    readonly Texture2D?[][] _pictures = { new Texture2D?[4], new Texture2D?[4] };
    int[] _skyline = Array.Empty<int>();
    Vector2 _foot;
    float _clock;
    bool _inUse, _awake;

    public List<Sun> Suns { get; } = new();
    public bool InUse => _inUse;
    /// <summary>1 = as designed; the self-test speeds it up.</summary>
    public float Speed { get; set; } = 1;
    public event Action<Sun>? Clicked;
    /// <summary>Seconds since the last beat, about ten a second while the flower shows.</summary>
    public event Action<float>? Beat;

    static float Art => BodySprite.ArtScale;

    public SunWindow()
    {
        _painter = new Painter { Of = this, TextureFilter = CanvasItem.TextureFilterEnum.Nearest, Visible = false };
        AddChild(_painter);
        AddChild(_tick);
        _tick.Timeout += Tick;
        SetProcess(false);
        for (var i = 0; i < 4; i++) (_pictures[0][i], _pictures[1][i]) = (BodySprite.Part($"sunny_sun_{i:00}.png"), BodySprite.Part($"sunny_big_{i:00}.png"));
    }

    /// <summary>The flower at <paramref name="foot"/> begins to shine, or has moved there (its owner moves the suns).</summary>
    public void Begin(Vector2 foot)
    {
        var generation = Restart();
        (_foot, _inUse) = (foot, true);
        Hold();
        MousePassthrough = true;
        _painter.Visible = false;
        var (side, high) = ((int)(Side * Art), (int)(High * Art));
        var box = Fit(new Rect2I((int)foot.X - side, (int)foot.Y - high, side * 2, high));
        Position = box.Position;
        Size = box.Size;
        Reveal(generation);
    }

    async void Reveal(int generation)
    {
        if (!Headless && !await Settle(generation)) return;
        _painter.Visible = true;
        Refresh();
    }

    public void PutAway()
    {
        if (!_inUse) return;
        _inUse = _awake = false;
        Cancel();
        Suns.Clear();
        _sparks.Clear();
        _tick.Stop();
        SetProcess(false);
        Hold();
        MousePassthrough = true;
        _painter.Visible = false;
        Size = IdleSize;
    }

    /// <summary>Is the flower to be seen? Otherwise it keeps still.</summary>
    public bool Awake { set { _awake = value; Refresh(); } }

    public Sun Throw(Vector2 from, float x, bool big)
    {
        var sun = new Sun { From = from, X = x, Big = big };
        Suns.Add(sun);
        Refresh();
        return sun;
    }

    /// <summary>It is taken: up it goes, and bursts.</summary>
    public void Burst(Sun sun)
    {
        if (sun.Gone >= 0) return;
        sun.Gone = 0;
        if (sun.Out && _painter.Visible)
            for (var i = 0; i < Effects.Few(sun.Big ? 26 : 12); i++)
                _sparks.Add(new Spark { At = Place(sun), Vel = Vector2.FromAngle(_dice.Randf() * Mathf.Tau) * _dice.RandfRange(14, sun.Big ? 62 : 44) * Art, Life = _dice.RandfRange(0.4f, 0.9f), Tone = _dice.RandiRange(0, 2) });
        Refresh();
    }

    /// <summary>The middle of a sun (desktop px).</summary>
    public Vector2 Place(Sun sun)
    {
        var rest = new Vector2(sun.X, _foot.Y - sun.Half * Art);
        if (sun.Fly >= 1) return rest - new Vector2(0, sun.Gone > 0 ? 16 * Art * Mathf.Sin(sun.Gone * Mathf.Pi / 2) : 0);
        const float down = 0.82f;                                             // then one little bounce
        if (sun.Fly > down) return rest - new Vector2(0, 4 * Art * Mathf.Sin((sun.Fly - down) / (1 - down) * Mathf.Pi));
        var t = sun.Fly / down;
        return new Vector2(Mathf.Lerp(sun.From.X, rest.X, t), Mathf.Lerp(sun.From.Y, rest.Y, t * t) - 26 * Art * Mathf.Sin(t * Mathf.Pi));
    }

    public void Refresh()
    {
        if (!_inUse || !_painter.Visible) return;
        if (_awake || Suns.Any(s => s.Out)) { if (_tick.IsStopped()) _tick.Start(Effects.Light ? 0.16 : 0.1); }
        else _tick.Stop();
        if (_sparks.Count > 0 || Suns.Any(s => s.Fly < 1 || s.Gone >= 0)) SetProcess(true);
        MousePassthrough = !Suns.Any(s => s.Out && s.Gone < 0);
        _painter.QueueRedraw();
        Region();
    }

    void Tick()
    {
        var dt = (float)_tick.WaitTime * Speed;
        _clock += dt;
        if (_awake) Beat?.Invoke(dt);
        if (!IsProcessing()) { _painter.QueueRedraw(); Region(); }
    }

    public override void _Process(double delta)
    {
        var dt = (float)Math.Min(delta, 0.1) * Speed;
        foreach (var s in Suns)
        {
            if (s.Gone >= 0) s.Gone += dt / BurstSeconds;
            else s.Fly = Math.Min(1, s.Fly + dt / FlySeconds);
        }
        Suns.RemoveAll(s => s.Gone >= 1);
        foreach (var p in _sparks)
        {
            p.Age += dt;
            p.Vel *= Mathf.Pow(0.12f, dt);
            p.At += p.Vel * dt;
        }
        _sparks.RemoveAll(p => p.Age >= p.Life);
        if (_sparks.Count == 0 && Suns.All(s => s.Lies)) SetProcess(false);
        Refresh();
    }

    // ---- what is let through, and clicks --------------------------------------------------------

    /// <summary>Steps along the ground: a column where a sun is, nothing between.</summary>
    void Region()
    {
        const int step = 4;                                                   // art px a column
        var line = new int[Mathf.CeilToInt(Size.X / (step * Art))];
        void Raise(Vector2 at, float half)
        {
            var (a, b) = ((int)Mathf.Floor((at.X - half * Art - Position.X) / (step * Art)), (int)Mathf.Floor((at.X + half * Art - Position.X) / (step * Art)));
            var high = (Mathf.CeilToInt((_foot.Y - at.Y) / Art + half) / 6 + 1) * 6;
            for (var i = Math.Max(0, a); i <= Math.Min(line.Length - 1, b); i++) line[i] = Math.Max(line[i], high);
        }
        foreach (var s in Suns.Where(s => s.Out)) Raise(Place(s), s.Half + (s.Lies ? 6 : 10) + (s.Gone >= 0 ? 8 : 0));      // (room for a frame of movement)
        foreach (var p in _sparks) Raise(p.At, 5);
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

    /// <summary>A click at a place in desktop pixels (the mouse, or a test): the nearest sun under it.</summary>
    public void Click(Vector2 place)
    {
        if (!_inUse) return;
        var hit = Suns.Where(s => s.Out && s.Gone < 0 && Place(s).DistanceTo(place) <= (s.Half + (s.Lies ? 5 : 9)) * Art).OrderBy(s => Place(s).DistanceTo(place)).FirstOrDefault();
        if (hit != null) Clicked?.Invoke(hit);
    }

    sealed partial class Painter : Node2D
    {
        public SunWindow Of = null!;

        public override void _Draw()
        {
            foreach (var s in Of.Suns)
            {
                if (!s.Out || Of._pictures[s.Big ? 1 : 0][(int)(Of._clock * 3 + s.X) & 3] is not { } picture) continue;
                var scale = Art * (s.Gone >= 0 ? 1 + 0.35f * s.Gone : Math.Min(1, 0.35f + s.Fly * 3));
                var size = picture.GetSize() * scale;
                DrawTextureRect(picture, new Rect2((Of.Place(s) - Of.Position - size / 2).Round(), size), false, new Color(1, 1, 1, s.Gone >= 0 ? 1 - s.Gone : 1));
            }
            foreach (var p in Of._sparks)
            {
                var at = ((p.At - Of.Position) / Art).Round() * Art;
                DrawRect(new Rect2(at, Vector2.One * Art), Tones[p.Tone]);
                if (p.Age > p.Life * 0.5f) continue;                          // young ones are little crosses
                foreach (var d in new[] { Vector2.Left, Vector2.Right, Vector2.Up, Vector2.Down }) DrawRect(new Rect2(at + d * Art, Vector2.One * Art), Tones[2]);
            }
        }
    }
}
