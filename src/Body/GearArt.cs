using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Body;

/// <summary>
/// The looks of her bow and its string, of her pickaxe (GearArt.Pick.cs) of her claw line (GearArt.Claw.cs) and of her fishing rod (GearArt.Rod.cs) (assets/sprites/gear, drawn by Art/Pipeline/lily_gear.py, written by lily_gear_export.py).
/// A bow brings its own size, where her hand holds it and where its string is tied; some move by themselves or follow the draw.
/// A string is a strip that repeats along its length, so any string fits any bow. Looks only: nothing here changes how she shoots.
/// </summary>
public static partial class GearArt
{
    const string Dir = "res://assets/sprites/gear";

    /// <summary>The slots of the wardrobe's Gear tab, which are also the beginnings of the cosmetics' ids (bow_moon, string_vine).</summary>
    public const string BowSlot = "bow", StringSlot = "string";
    public static readonly string[] Slots = { BowSlot, StringSlot, ShaftSlot, CoreSlot, LeftSlot, RightSlot, HandleSlot, BarrelSlot, HookSlot, CordSlot, RodSlot, LineSlot, BobberSlot };

    /// <summary>What she has from the start.</summary>
    public const string OwnBow = "bow_horn", OwnString = "string_linen";
    public static string Own(string slot) => slot switch
    {
        StringSlot => OwnString, ShaftSlot => "shaft_teal", CoreSlot => "core_bronze", LeftSlot or RightSlot => slot + "_crystal",
        HandleSlot => "handle_horn", BarrelSlot => "barrel_scale", HookSlot => "hook_shard", CordSlot => "cord_braid",
        RodSlot => "rod_nail", LineSlot => "line_twine", BobberSlot => "bobber_classic", _ => OwnBow,
    };
    public static bool IsSlot(string slot) => Slots.Contains(slot);

    /// <summary>A bow, pointing left: <see cref="Grip"/> in its picture; the string's ends as (behind the grip, up from it), art px.
    /// The sheet has a column per frame and a row per step of the draw.</summary>
    public sealed record Bow(string Id, Texture2D Sheet, Vector2I Size, Vector2 Grip, Vector2 Up, Vector2 Low, int Frames, int Steps)
    {
        /// <summary>How far behind the grip the string is at rest.</summary>
        public float Rest => Up.X;
        public Rect2 Region(int frame, float drawn) =>
            new(frame % Frames * Size.X, Steps > 1 ? Mathf.RoundToInt(Mathf.Clamp(drawn, 0f, 1f) * (Steps - 1)) * Size.Y : 0, Size.X, Size.Y);
    }

    /// <summary>A string: one <see cref="Period"/> of it, 2 x <see cref="Half"/> + 1 rows a frame, the frames under each other.</summary>
    public sealed record Strip(string Id, Texture2D Sheet, int Period, int Half, int Frames)
    {
        public int Rows => 2 * Half + 1;
    }

    static readonly Dictionary<string, Bow> _bows = new();
    static readonly Dictionary<string, Strip> _strings = new();
    static readonly Dictionary<Texture2D, (byte[] Px, int W, int H)> _pixels = new();
    static readonly Dictionary<string, Texture2D> _made = new();
    static bool _loaded;

    public static IReadOnlyDictionary<string, Bow> Bows { get { Load(); return _bows; } }
    public static IReadOnlyDictionary<string, Strip> Strings { get { Load(); return _strings; } }
    /// <summary>How long one frame of a moving bow or string shows.</summary>
    public static float FrameSeconds { get; private set; } = 0.11f;

    static void Load()
    {
        if (_loaded) return;
        _loaded = true;
        var root = Json.ParseString(FileAccess.GetFileAsString($"{Dir}/gear.json")).AsGodotDictionary();
        static Vector2 V(Variant v) { var a = v.AsGodotArray(); return new Vector2((float)a[0].AsDouble(), (float)a[1].AsDouble()); }
        static int N(Godot.Collections.Dictionary d, string k) => (int)d[k].AsDouble();
        FrameSeconds = (float)root["frame_seconds"].AsDouble();
        foreach (var (k, v) in root["bows"].AsGodotDictionary())
        {
            var (id, d) = ($"bow_{k}", v.AsGodotDictionary());
            _bows[id] = new Bow(id, GD.Load<Texture2D>($"{Dir}/{id}.png"), (Vector2I)V(d["size"]), V(d["grip"]), V(d["up"]), V(d["low"]), N(d, "frames"), N(d, "steps"));
        }
        LoadStrips(StringSlot, root["strings"].AsGodotDictionary(), _strings);
        LoadPick(root["pickaxe"].AsGodotDictionary());
        LoadClaw(root["claw"].AsGodotDictionary());
        LoadRod(root["fishing"].AsGodotDictionary());
    }

    static void LoadStrips(string slot, Godot.Collections.Dictionary from, Dictionary<string, Strip> to)
    {
        foreach (var (k, v) in from)
        {
            var (id, d) = ($"{slot}_{k}", v.AsGodotDictionary());
            to[id] = new Strip(id, GD.Load<Texture2D>($"{Dir}/{id}.png"), (int)d["period"].AsDouble(), (int)d["half"].AsDouble(), (int)d["frames"].AsDouble());
        }
    }

    // ---- pictures put together here: the bow as it comes out of the pouch, the wardrobe's slots, the preview ----

    /// <summary>A picture being put together from others, laid on with their see-through pixels.</summary>
    public sealed class Canvas
    {
        public readonly int W, H;
        readonly byte[] _px;

        public Canvas(int w, int h) { W = w; H = h; _px = new byte[w * h * 4]; }
        Canvas(Canvas from) { W = from.W; H = from.H; _px = (byte[])from._px.Clone(); }
        public Canvas Copy() => new(this);
        public Texture2D Texture() => ImageTexture.CreateFromImage(Image());
        public Image Image() => Godot.Image.CreateFromData(W, H, false, Godot.Image.Format.Rgba8, _px);

        void Blend(int x, int y, byte[] src, int at)
        {
            int a = src[at + 3];
            if (a == 0) return;
            var to = (y * W + x) * 4;
            if (a == 255 || _px[to + 3] == 0) { Array.Copy(src, at, _px, to, 4); return; }
            float over = a / 255f, under = _px[to + 3] / 255f * (1 - over), sum = over + under;
            for (var c = 0; c < 3; c++) _px[to + c] = (byte)Mathf.RoundToInt((src[at + c] * over + _px[to + c] * under) / sum);
            _px[to + 3] = (byte)Mathf.RoundToInt(sum * 255f);
        }

        /// <summary>Lays <paramref name="region"/> of a picture with its <paramref name="pivot"/> at a point, turned about it.</summary>
        public void Stamp(Texture2D picture, Rect2 region, Vector2 pivot, Vector2 at, float angle = 0f)
        {
            var (src, sw, _) = Pixels(picture);
            float c = Mathf.Cos(angle), s = Mathf.Sin(angle);
            int w = (int)region.Size.X, h = (int)region.Size.Y, ox = (int)region.Position.X, oy = (int)region.Position.Y;
            var r = new Vector2(Math.Max(pivot.X, w - pivot.X), Math.Max(pivot.Y, h - pivot.Y)).Length() + 1;
            for (var y = Math.Max(0, (int)(at.Y - r)); y < Math.Min(H, (int)(at.Y + r) + 1); y++)
                for (var x = Math.Max(0, (int)(at.X - r)); x < Math.Min(W, (int)(at.X + r) + 1); x++)
                {
                    float dx = x + 0.5f - at.X, dy = y + 0.5f - at.Y;
                    int u = Mathf.FloorToInt(dx * c + dy * s + pivot.X), v = Mathf.FloorToInt(-dx * s + dy * c + pivot.Y);
                    if (u >= 0 && v >= 0 && u < w && v < h) Blend(x, y, src, ((oy + v) * sw + ox + u) * 4);
                }
        }

        public void Stamp(Texture2D picture, Vector2 pivot, Vector2 at, float angle = 0f) => Stamp(picture, new Rect2(Vector2.Zero, picture.GetSize()), pivot, at, angle);

        /// <summary>Lays a string from one point to another; <paramref name="from"/> = how much of it has gone before (px).</summary>
        public void Lay(Strip strip, int frame, Vector2 a, Vector2 b, float from = 0f)
        {
            var (src, sw, _) = Pixels(strip.Sheet);
            var length = (b - a).Length();
            if (length < 0.01f) return;
            var u = (b - a) / length;
            var top = frame % strip.Frames * strip.Rows;
            var r = strip.Half + 1;
            for (var y = Math.Max(0, (int)Math.Min(a.Y, b.Y) - r); y < Math.Min(H, (int)Math.Max(a.Y, b.Y) + r + 1); y++)
                for (var x = Math.Max(0, (int)Math.Min(a.X, b.X) - r); x < Math.Min(W, (int)Math.Max(a.X, b.X) + r + 1); x++)
                {
                    var d = new Vector2(x + 0.5f, y + 0.5f) - a;
                    float s = d.Dot(u), n = d.Y * u.X - d.X * u.Y;
                    var row = Mathf.FloorToInt(n + 0.5f) + strip.Half;
                    if (s >= 0 && s < length && row >= 0 && row < strip.Rows) Blend(x, y, src, ((top + row) * sw + (int)(from + s) % strip.Period) * 4);
                }
        }
    }

    static (byte[] Px, int W, int H) Pixels(Texture2D texture)
    {
        if (_pixels.TryGetValue(texture, out var known)) return known;
        var img = texture.GetImage();
        if (img.IsCompressed()) img.Decompress();
        if (img.GetFormat() != Image.Format.Rgba8) { img = (Image)img.Duplicate(); img.Convert(Image.Format.Rgba8); }
        var now = (img.GetData(), img.GetWidth(), img.GetHeight());
        if (texture.ResourcePath.StartsWith(Dir)) _pixels[texture] = now;          // (hers change with her clothes: not kept)
        return now;
    }

    const int StrungPad = 6;       // room beside the bow for a thick string

    /// <summary>Where her hand holds the picture <see cref="Strung"/> gives.</summary>
    public static Vector2 StrungGrip(Bow bow) => bow.Grip + new Vector2(2, 2);

    /// <summary>The bow with its string on, at rest: a still picture, as it comes out of her pouch.</summary>
    public static Texture2D Strung(Bow bow, Strip strip)
    {
        var key = $"{bow.Id}+{strip.Id}";
        if (_made.TryGetValue(key, out var made)) return made;
        var c = new Canvas(bow.Size.X + 2 + (int)bow.Rest + StrungPad, bow.Size.Y + 4);
        var grip = StrungGrip(bow);
        c.Lay(strip, 0, grip + new Vector2(bow.Up.X, -bow.Up.Y), grip + new Vector2(bow.Low.X, -bow.Low.Y));
        c.Stamp(bow.Sheet, bow.Region(0, 0f), bow.Grip, grip);
        return _made[key] = c.Texture();
    }

    /// <summary>What a thing of the Gear tab is shown as: a bow with a plain string, or a piece of a string. Null: no such thing.</summary>
    public static Texture2D? Icon(string id)
    {
        if (_made.TryGetValue(id, out var made)) return made;
        if (Bows.TryGetValue(id, out var bow)) return _made[id] = Fitted(Strung(bow, Strings[OwnString]), 24);
        if (Parts.TryGetValue(id, out var part)) return _made[id] = PartIcon(part);
        if (ClawParts.TryGetValue(id, out var claw)) return _made[id] = Fitted(One(claw), 26);
        if (OneOfRod(id) is { } fishing) return _made[id] = Fitted(fishing, 24);
        return Strings.TryGetValue(id, out var strip) || Cords.TryGetValue(id, out strip) || Lines.TryGetValue(id, out strip) ? _made[id] = Piece(strip) : null;
    }

    /// <summary>The thing held up over her head when it comes out of the cube: a bow lying across her hands.</summary>
    public static Texture2D? Held(string id)
    {
        if (Parts.TryGetValue(id, out var part)) return One(part);
        if (ClawParts.TryGetValue(id, out var claw)) return One(claw);
        if (OneOfRod(id) is { } fishing) return fishing;
        if (!Bows.TryGetValue(id, out var bow)) return Icon(id);
        var img = (Image)Strung(bow, Strings[OwnString]).GetImage().Duplicate();
        img.Rotate90(ClockDirection.Clockwise);
        return ImageTexture.CreateFromImage(img);
    }

    /// <summary>The picture cut to what is on it, on a square of at least <paramref name="least"/> px, so a little thing is not blown up.</summary>
    static Texture2D Fitted(Texture2D picture, int least)
    {
        var img = picture.GetImage();
        var used = img.GetUsedRect();
        var side = Math.Max(least, Math.Max(used.Size.X, used.Size.Y));
        var square = Image.CreateEmpty(side, side, false, Image.Format.Rgba8);
        square.BlitRect(img, used, (new Vector2I(side, side) - used.Size) / 2);
        return ImageTexture.CreateFromImage(square);
    }
}
