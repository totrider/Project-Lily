using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

/// <summary>What a flying bit is made of: each has a shape and colours of its own.</summary>
public enum BitKind { Water, Cream, Crust, Rubber, Cherry }

/// <summary>
/// The wet and crumbly bits her traps throw about: drops of water that trail a tail the way they fly, dollops of cream, broken
/// crust, scraps of a popped balloon. All of it is pixel art on her own pixel grid, never turned: a drop that changes its way
/// gets another picture. One dark outline goes round everything that touches, so a splash holds together as one body of water and
/// comes apart into drops as it spreads. Water and cream that reach the ground lie there as flat dabs.
/// </summary>
public sealed class SplashBits
{
    sealed class Bit
    {
        public BitKind Kind;
        public Vector2 At, Speed;
        public float Gravity, Drag;
        public int Size, Seed;
        public bool Landed;
    }

    const int Ways = 16, Stretches = 4;
    /// <summary>The radius of each size of bit, in art pixels.</summary>
    static readonly float[] Radii = { 0.6f, 1.1f, 1.6f, 2.3f, 3.2f };

    // the colours of each kind: outline, dark, middle, light
    static readonly Dictionary<BitKind, Color[]> Tones = new()
    {
        [BitKind.Water] = new[] { new Color("1c4a7c"), new Color("3a8cd0"), new Color("62b8f0"), new Color("e4f6ff") },
        [BitKind.Cream] = new[] { new Color("7a5a34"), new Color("e6c48e"), new Color("fdeecb"), new Color("ffffff") },
        [BitKind.Crust] = new[] { new Color("4a2808"), new Color("9a6028"), new Color("cc8a3a"), new Color("e6b068") },
        [BitKind.Rubber] = new[] { new Color("143a10"), new Color("357a28"), new Color("5cb840"), new Color("a8e878") },
        [BitKind.Cherry] = new[] { new Color("4c0712"), new Color("98182a"), new Color("d8303c"), new Color("ff9098") },
    };

    readonly List<Bit> _bits = new();
    readonly Random _rng = new();

    /// <summary>How many screen pixels one art pixel is, and the height of the ground (in the window; bits below it lie down).</summary>
    public float Art { get; set; } = 2f;
    public float Ground { get; set; } = float.MaxValue;
    public int Count => _bits.Count;
    public int CountOf(BitKind kind) => _bits.FindAll(b => b.Kind == kind).Count;

    public void Clear() => _bits.Clear();

    float Between(float a, float b) => a + (b - a) * _rng.NextSingle();

    void Add(BitKind kind, Vector2 at, Vector2 speed, int size, float gravity, float drag) => _bits.Add(new Bit
    {
        Kind = kind, At = at, Speed = speed, Size = size, Gravity = gravity, Drag = drag, Seed = _rng.Next(4),
    });

    /// <summary>Mostly small ones, a few big.</summary>
    int AnySize(int biggest) => (int)(biggest * MathF.Pow(_rng.NextSingle(), 1.5f) + 0.5f);

    /// <summary>A pailful on its way: a thick front with a thinning tail of drops after it.</summary>
    public void Pailful(Vector2 from, Vector2 speed, float gravity)
    {
        var count = Effects.Few(44);
        for (var i = count - 1; i >= 0; i--)                         // the small ones first, so the big ones lie over them
        {
            var behind = i / (float)count;                          // 0 = with the pail, 1 = the last of it
            var stray = 25 + 70 * behind;
            Add(BitKind.Water, from + new Vector2(Between(-5, 5), Between(-4, 4)) * Art,
                speed * (1.05f - 0.35f * behind) + new Vector2(Between(-stray, stray), Between(-stray, stray * 0.6f)),
                Math.Clamp((int)MathF.Round(4 - 4 * behind + Between(-0.8f, 0.8f)), 0, 4), gravity, 0);
        }
    }

    /// <summary>What was flying as water near here has hit something: it is gone, and sprays out as a splash.</summary>
    public void PailHits(Vector2 at)
    {
        _bits.RemoveAll(b => b.Kind == BitKind.Water && (b.At - at).Length() < 16 * Art);
        Water(at, 34);
    }

    /// <summary>Water sprays up and to the sides, the small drops farthest.</summary>
    public void Water(Vector2 at, int count)
    {
        for (var i = 0; i < Effects.Few(count); i++)
        {
            var size = AnySize(4);
            var way = Vector2.FromAngle(-MathF.PI / 2 + Between(-2.1f, 2.1f));
            Add(BitKind.Water, at + way * Between(0, 5) * Art, way * Between(130, 520 - 65 * size), size, 1080, 0.8f);
        }
    }

    /// <summary>The balloon bursts: its water, and scraps of its skin.</summary>
    public void Balloon(Vector2 at)
    {
        Water(at, 44);
        for (var i = 0; i < Effects.Few(8); i++)
            Add(BitKind.Rubber, at, Vector2.FromAngle(i * MathF.Tau / 8 + Between(-0.3f, 0.3f)) * Between(180, 400), 2 + _rng.Next(2), 700, 2f);
    }

    /// <summary>The pie bursts: dollops of cream, crumbs of crust and the one cherry.</summary>
    public void Pie(Vector2 at)
    {
        for (var i = 0; i < Effects.Few(14); i++)
            Add(BitKind.Crust, at, new Vector2(Between(-330, 330), Between(-360, 120)), _rng.Next(1, 4), 1080, 1.2f);
        for (var i = 0; i < Effects.Few(30); i++)
        {
            var size = 1 + AnySize(3);
            var way = Vector2.FromAngle(-MathF.PI / 2 + Between(-2.3f, 2.3f));
            Add(BitKind.Cream, at + way * Between(0, 5) * Art, way * Between(90, 430 - 55 * size), size, 950, 2f);
        }
        Add(BitKind.Cherry, at, new Vector2(Between(-90, 90), -430), 3, 1080, 0.6f);
    }

    public void Step(float delta)
    {
        foreach (var b in _bits)
        {
            if (b.Landed) continue;
            b.Speed.Y += b.Gravity * delta;
            b.Speed *= Math.Max(0, 1 - b.Drag * delta);
            b.At += b.Speed * delta;
            if (b.At.Y < Ground || b.Speed.Y < 0) continue;
            b.Landed = true;
            b.At.Y = Ground;
        }
    }

    /// <summary>
    /// Every picture to draw, back to front: its shape, the colour table and which part of it (true = the outline, which goes under
    /// all the bits; false = the bit itself), and where its middle is.
    /// </summary>
    public void Each(Action<Shape, BitKind, bool, Vector2> draw)
    {
        foreach (var outline in new[] { true, false })
            foreach (var b in _bits)
                draw(ShapeOf(b), b.Kind, outline, (b.At / Art).Round() * Art);
    }

    // ---- the shapes ------------------------------------------------------------------------------------------------------------

    /// <summary>A little picture: per pixel 0 = nothing, 1 = outline, 2 dark, 3 middle, 4 light. (Ox, Oy) is its middle.</summary>
    public sealed record Shape(byte[,] Px, int Ox, int Oy)
    {
        public int Width => Px.GetLength(0);
        public int Height => Px.GetLength(1);
        ImageTexture? _edge, _body;
        BitKind _kind;

        /// <summary>It as a texture (made once).</summary>
        public Texture2D Picture(BitKind kind, bool outline)
        {
            if (_edge == null || _kind != kind) (_edge, _body, _kind) = (Paint(kind, true), Paint(kind, false), kind);
            return outline ? _edge : _body!;
        }

        ImageTexture Paint(BitKind kind, bool outline)
        {
            var image = Image.CreateEmpty(Width, Height, false, Image.Format.Rgba8);
            for (var x = 0; x < Width; x++)
                for (var y = 0; y < Height; y++)
                    if (Px[x, y] != 0 && Px[x, y] == 1 == outline) image.SetPixel(x, y, ToneOf(kind, Px[x, y]));
            return ImageTexture.CreateFromImage(image);
        }
    }

    public static Color ToneOf(BitKind kind, int tone) => Tones[kind][tone - 1];

    static readonly Dictionary<(BitKind, int, int, int, bool), Shape> Shapes = new();

    static Shape ShapeOf(Bit b)
    {
        var speed = b.Speed.Length();
        var way = (int)MathF.Round(b.Speed.Angle() / MathF.Tau * Ways) & (Ways - 1);
        var stretch = Math.Min(Stretches - 1, (int)(speed / 120f));
        var seed = b.Seed;
        // only water shows which way it goes; the others tumble, a step at a time
        if (b.Kind == BitKind.Water) seed = 0;
        else if (b.Kind == BitKind.Cream || b.Landed) (way, stretch) = (0, 0);
        else (way, stretch) = ((int)MathF.Floor((b.At.X + b.At.Y) / 22f) & 3, 0);
        if (b.Landed) way = stretch = 0;
        var key = (b.Kind, b.Size, way, stretch * 4 + seed, b.Landed);
        if (!Shapes.TryGetValue(key, out var shape)) Shapes[key] = shape = Make(b.Kind, b.Size, way, stretch, seed, b.Landed);
        return shape;
    }

    static Shape Make(BitKind kind, int size, int way, int stretch, int seed, bool landed)
    {
        const int half = 16;
        var inside = new bool[half * 2, half * 2];
        void Disc(float cx, float cy, float rx, float ry)
        {
            for (var x = 0; x < half * 2; x++)
                for (var y = 0; y < half * 2; y++)
                {
                    var (dx, dy) = ((x - half - cx) / rx, (y - half - cy) / ry);
                    if (dx * dx + dy * dy <= 1f) inside[x, y] = true;
                }
        }
        var r = Radii[size];
        inside[half, half] = true;
        if (landed && kind is (BitKind.Water or BitKind.Cream))
        {
            // flat on the ground, cream a little higher than water
            Disc(0, 0, r * 1.9f + 0.5f, kind == BitKind.Cream ? Math.Max(1f, r * 0.7f) : Math.Max(0.6f, r * 0.4f));
            for (var x = 0; x < half * 2; x++)
                for (var y = half + 1; y < half * 2; y++) inside[x, y] = false;
        }
        else if (kind == BitKind.Water)
        {
            // a round head, and a tail behind it that thins to a point
            Disc(0, 0, r, r);
            var back = -Vector2.FromAngle(way * MathF.Tau / Ways);
            var tail = stretch * (0.7f + r * 0.75f);
            for (var s = 0f; s < tail; s += 0.25f)
            {
                var thin = Math.Max(0.55f, r * (1f - s / tail));
                Disc(back.X * s, back.Y * s, thin, thin);
            }
        }
        else if (kind == BitKind.Cream)
        {
            // two or three soft lumps
            Disc(0, 0, r, r * 0.85f);
            var a = seed * 1.7f;
            Disc(MathF.Cos(a) * r * 0.8f, MathF.Sin(a) * r * 0.6f, r * 0.7f, r * 0.65f);
            Disc(MathF.Cos(a + 2.4f) * r * 0.8f, MathF.Sin(a + 2.4f) * r * 0.5f, r * 0.55f, r * 0.5f);
        }
        else if (kind == BitKind.Cherry) Disc(0, 0, r, r);
        else
        {
            // drawn by hand, then turned by quarters as they tumble: broken crust is chunky, torn rubber thin and curled
            var rows = (kind == BitKind.Crust
                ? new[] { new[] { "##.", "###" }, new[] { ".##", "###", "##." }, new[] { "##..", "####", ".###" }, new[] { ".#", "##" } }
                : new[] { new[] { "###..", ".####", "...##" }, new[] { ".##", "##.", "##.", ".##" }, new[] { "##...", "#####", ".##.." }, new[] { "..##", "###.", "##..", "#..." } })[seed];
            var (h, w) = (rows.Length, rows[0].Length);
            for (var y = 0; y < h; y++)
                for (var x = 0; x < w; x++)
                {
                    if (rows[y][x] != '#') continue;
                    var (px, py) = (x - w / 2, y - h / 2);
                    for (var q = 0; q < way; q++) (px, py) = (-py, px);
                    if (landed) py -= 1;
                    inside[half + px, half + py] = true;
                }
        }

        // light from the upper left, shade along the lower right, and one dark line round the whole
        bool In(int x, int y) => x >= 0 && y >= 0 && x < half * 2 && y < half * 2 && inside[x, y];
        var px2 = new byte[half * 2, half * 2];
        for (var x = 0; x < half * 2; x++)
            for (var y = 0; y < half * 2; y++)
            {
                if (!inside[x, y])
                {
                    if (In(x - 1, y) || In(x + 1, y) || In(x, y - 1) || In(x, y + 1)) px2[x, y] = 1;
                    continue;
                }
                var lit = !In(x, y - 1) || !In(x - 1, y);
                var shaded = !In(x, y + 1) || !In(x + 1, y);
                px2[x, y] = (byte)(lit && !shaded ? 4 : shaded && !lit ? 2 : 3);
            }
        if (kind == BitKind.Water && !landed)
        {
            // water only has a glint on the head, not a lit rim: a rim would make it look like a bead
            for (var x = 0; x < half * 2; x++)
                for (var y = 0; y < half * 2; y++)
                    if (px2[x, y] == 4) px2[x, y] = 3;
            var g = r < 1.5f ? 0 : (int)MathF.Round(r * 0.5f);
            if (r > 1f) px2[half - g, half - g] = 4;                // (on the smallest it would be a hole)
            if (r > 2f) px2[half - g + 1, half - g] = 4;
            if (r > 3f) px2[half - g, half - g + 1] = 4;
        }
        return new Shape(px2, half, half);
    }
}
