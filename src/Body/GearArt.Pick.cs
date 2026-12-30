using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Body;

// The four parts of her pickaxe (drawn by Art/Pipeline/lily_pick_gear.py): a shaft, a core, and a pick on either side of it. All of
// them are placed from the middle of the core. The left pick is the one that strikes: it brings the marked tip the swing is fitted to.
public static partial class GearArt
{
    /// <summary>The pickaxe's slots, which are also the beginnings of the ids (shaft_teal, core_bronze, pickl_moon, pickr_moon).</summary>
    public const string ShaftSlot = "shaft", CoreSlot = "core", LeftSlot = "pickl", RightSlot = "pickr";
    public static readonly string[] PickSlots = { ShaftSlot, CoreSlot, LeftSlot, RightSlot };
    public static bool IsPick(string slot) => PickSlots.Contains(slot);

    /// <summary>What the parts that move go by. The default is rest: the still picture.</summary>
    public struct Moment
    {
        /// <summary>Frame of the loop.</summary>
        public int Frame;
        /// <summary>1 as the tip bites, then fading; how far a wing is folded; how far a mouth is open; how far a drill has turned (5 = once round).</summary>
        public float Hit, Fold, Jaw, Spin;
        /// <summary>She is digging: a heart beats faster.</summary>
        public bool Quick;

        /// <summary>A swing made up for the wardrobe's preview: a lift and a strike in the middle of the loop, while she only stands there.</summary>
        public static Moment Pretend(int frame) => new()
        {
            Frame = frame,
            Hit = frame >= 12 ? Math.Max(0f, 1f - (frame - 12) / 8f) : 0f,
            Fold = frame < 11 ? Mathf.Clamp((frame - 3) / 4f, 0f, 1f) : 0f,
            Jaw = frame switch { 9 => 0.5f, 10 or 11 => 1f, _ => 0f },
            Spin = 1.25f * Math.Clamp(frame - 7, 0, 12),
        };
    }

    /// <summary>A sheet: a column per frame of the loop, a row per step of the swing; <paramref name="At"/> = the core's middle in one picture.</summary>
    public sealed record Layer(Texture2D Sheet, Vector2I Size, Vector2 At);

    /// <summary>One part. <paramref name="Under"/> = light behind the whole pickaxe. Grip (a shaft's: her near hand) and Tip (a left pick's) are from the core's middle.</summary>
    public sealed record Part(string Id, Layer Face, Layer? Under, int Frames, int Steps, string Goes, Vector2 Grip, Vector2 Tip)
    {
        public bool Moves => Frames > 1 || Steps > 1;

        public Rect2 Region(Layer layer, in Moment m)
        {
            var step = Goes switch
            {
                "fold" => Mathf.RoundToInt(m.Fold * (Steps - 1)),
                "jaw" => Mathf.RoundToInt(m.Jaw * (Steps - 1)),
                "hit" => Mathf.CeilToInt(m.Hit * (Steps - 1)),
                "spin" => Mathf.PosMod(Mathf.FloorToInt(m.Spin / 1.25f), Steps),
                "beat" => m.Quick ? 1 : 0,
                _ => 0,
            };
            return new Rect2(m.Frame % Frames * layer.Size.X, Math.Clamp(step, 0, Steps - 1) * layer.Size.Y, layer.Size.X, layer.Size.Y);
        }
    }

    /// <summary>Four parts put together, in the order they are laid over each other.</summary>
    public sealed record Pickaxe(Part Shaft, Part Core, Part Left, Part Right)
    {
        public bool Moves => Shaft.Moves || Core.Moves || Left.Moves || Right.Moves;
        /// <summary>From her near hand to the tip that strikes.</summary>
        public Vector2 ToTip => Left.Tip - Shaft.Grip;

        public IEnumerable<(Part Part, Layer Layer)> Layers()
        {
            var parts = new[] { Shaft, Right, Left, Core };
            foreach (var p in parts) if (p.Under is { } light) yield return (p, light);
            foreach (var p in parts) yield return (p, p.Face);
        }

        /// <summary>The corners of everything that is ever drawn of it, from her near hand.</summary>
        public IEnumerable<Vector2> Corners()
        {
            foreach (var (_, l) in Layers())
                foreach (var c in new[] { Vector2.Zero, new Vector2(l.Size.X, 0), (Vector2)l.Size, new Vector2(0, l.Size.Y) })
                    yield return c - l.At - Shaft.Grip;
        }

        /// <summary>Lays it on a picture, her near hand at a point.</summary>
        public void Stamp(Canvas on, in Moment m, Vector2 hand, float angle)
        {
            foreach (var (part, l) in Layers()) on.Stamp(l.Sheet, part.Region(l, m), l.At + Shaft.Grip, hand, angle);
        }
    }

    /// <summary>What flies from a strike, besides the earth: some bits of one kind (art px and seconds; see lily_pick_gear.HITS).</summary>
    public sealed record Spray(int Count, Color[] Colours, string Shape, float Side, Vector2 Up, Vector2 Life, float Fall, float Late, float Sway, float Size, bool Arc);

    static readonly Dictionary<string, Part> _parts = new();
    static readonly Dictionary<string, Spray[]> _sprays = new();
    static readonly Dictionary<string, Vector2I[]> _shapes = new();

    /// <summary>Every part, by its id.</summary>
    public static IReadOnlyDictionary<string, Part> Parts { get { Load(); return _parts; } }
    /// <summary>What a left pick throws up where it bites.</summary>
    public static IReadOnlyDictionary<string, Spray[]> Sprays { get { Load(); return _sprays; } }
    /// <summary>The pixels of a flying bit.</summary>
    public static IReadOnlyDictionary<string, Vector2I[]> BitShapes { get { Load(); return _shapes; } }

    static void LoadPick(Godot.Collections.Dictionary root)
    {
        static Vector2 V(Variant v) { var a = v.AsGodotArray(); return new Vector2((float)a[0].AsDouble(), (float)a[1].AsDouble()); }
        static Layer L(Godot.Collections.Dictionary d, string file) => new(GD.Load<Texture2D>($"{Dir}/{file}.png"), (Vector2I)V(d["size"]), V(d["at"]));
        foreach (var (slot, list) in root["parts"].AsGodotDictionary())
            foreach (var (k, v) in list.AsGodotDictionary())
            {
                var (id, d) = ($"{slot}_{k}", v.AsGodotDictionary());
                _parts[id] = new Part(id, L(d, id), d.ContainsKey("under") ? L(d["under"].AsGodotDictionary(), id + "_under") : null,
                    (int)d["frames"].AsDouble(), (int)d["steps"].AsDouble(), d.ContainsKey("goes") ? d["goes"].AsString() : "",
                    d.ContainsKey("grip") ? V(d["grip"]) : default, d.ContainsKey("tip") ? V(d["tip"]) : default);
            }
        foreach (var (k, v) in root["shapes"].AsGodotDictionary())
            _shapes[k.AsString()] = v.AsGodotArray().Select(p => (Vector2I)V(p)).ToArray();
        foreach (var (k, v) in root["hits"].AsGodotDictionary())
            _sprays[$"{LeftSlot}_{k}"] = v.AsGodotArray().Select(e =>
            {
                var d = e.AsGodotDictionary();
                float N(string key, float or = 0f) => d.ContainsKey(key) ? (float)d[key].AsDouble() : or;
                return d.ContainsKey("arc") ? new Spray(1, Array.Empty<Color>(), "", 0, default, default, 0, 0, 0, 0, true)
                    : new Spray((int)N("n"), d["colours"].AsGodotArray().Select(c => new Color(c.AsString())).ToArray(), d["shape"].AsString(), N("side"),
                        V(d["up"]), V(d["life"]), N("fall"), N("late"), N("sway"), N("size", 3f), false);
            }).ToArray();
    }

    /// <summary>A pickaxe of these parts (an unknown id: her own part).</summary>
    public static Pickaxe PutTogether(string shaft, string core, string left, string right)
    {
        Part P(string id, string slot) => Parts.TryGetValue(id, out var p) && id.StartsWith(slot + "_") ? p : _parts[Own(slot)];
        return new Pickaxe(P(shaft, ShaftSlot), P(core, CoreSlot), P(left, LeftSlot), P(right, RightSlot));
    }

    /// <summary>The still picture of a pickaxe, as it comes out of her pouch, and where her near hand holds it.</summary>
    public static (Texture2D Picture, Vector2 Grip) Still(Pickaxe pick)
    {
        var corners = pick.Layers().Where(l => l.Layer != l.Part.Under).SelectMany(l => new[] { -l.Layer.At, l.Layer.Size - l.Layer.At }).ToList();
        var min = new Vector2(corners.Min(c => c.X), corners.Min(c => c.Y));
        var max = new Vector2(corners.Max(c => c.X), corners.Max(c => c.Y));
        var grip = pick.Shaft.Grip - min;
        var key = $"{pick.Shaft.Id}+{pick.Core.Id}+{pick.Left.Id}+{pick.Right.Id}";
        if (_made.TryGetValue(key, out var made)) return (made, grip);
        var c = new Canvas((int)(max.X - min.X), (int)(max.Y - min.Y));
        pick.Stamp(c, default, grip, 0f);
        return (_made[key] = c.Texture(), grip);
    }

    /// <summary>A part by itself: a shaft lies aslant; the picks point to their own side.</summary>
    static Texture2D PartIcon(Part part)
    {
        var l = part.Face;
        if (!part.Id.StartsWith(ShaftSlot)) return Fitted(One(part), 28);
        var c = new Canvas(46, 46);
        c.Stamp(l.Sheet, part.Region(l, default), (Vector2)l.Size / 2f, new Vector2(23, 23), -Mathf.Pi / 4f);
        return Fitted(c.Texture(), 28);
    }

    static Texture2D One(Part part)
    {
        var c = new Canvas(part.Face.Size.X, part.Face.Size.Y);
        c.Stamp(part.Face.Sheet, part.Region(part.Face, default), Vector2.Zero, Vector2.Zero);
        // the parts are drawn on a lying pickaxe: what has an up and a down, or a left and a right, is shown as on a standing one
        if (!part.Id.StartsWith("pick") && part.Id != "core_heart") return c.Texture();
        var img = c.Image();
        img.Rotate90(ClockDirection.Clockwise);
        return ImageTexture.CreateFromImage(img);
    }
}
