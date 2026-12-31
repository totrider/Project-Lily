using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Body;

// The three parts of her fishing rod (drawn by Art/Pipeline/lily_rod_gear.py): a rod, a line and a bobber. A rod says where her fist
// holds it and where the line leaves it; a line is a strip like a bowstring; a bobber says where it is tied. So any mix fits.
public static partial class GearArt
{
    public const string RodSlot = "rod", LineSlot = "line", BobberSlot = "bobber";
    public static readonly string[] RodSlots = { RodSlot, LineSlot, BobberSlot };
    public static bool IsRod(string slot) => RodSlots.Contains(slot);

    /// <summary>A rod, pointing left; <see cref="Grip"/> and <see cref="Tip"/> in its picture, a column of the sheet per frame.</summary>
    public sealed record Rod(string Id, Texture2D Sheet, Vector2I Size, Vector2 Grip, Vector2 Tip, int Frames)
    {
        public Rect2 Region(int frame) => new(frame % Frames * Size.X, 0, Size.X, Size.Y);
        /// <summary>How far a column of it is bent down when its tip is bent by <paramref name="bend"/> (art px; whole ones, so it stays pixel art).</summary>
        public float Sag(float column, float bend)
        {
            var along = Math.Max(0f, (Grip.X - column) / (Grip.X - Tip.X));
            return Mathf.Round(bend * along * along);
        }
    }

    /// <summary>In the air (whole), sitting on the water, pulled under by a bite (both cut off at the water).</summary>
    public enum BobLook { Air, Sit, Bite }

    /// <summary>A bobber: <see cref="Water"/> = its point on the water's surface, <see cref="Ties"/> = where the line is tied in each look.</summary>
    public sealed record Bobber(string Id, Texture2D Sheet, Vector2I Size, Vector2 Water, Vector2[] Ties, int Frames)
    {
        public Rect2 Region(BobLook look, int frame) => new(frame % Frames * Size.X, (int)look * Size.Y, Size.X, Size.Y);
        /// <summary>The knot, seen from the point on the water.</summary>
        public Vector2 Knot(BobLook look) => Ties[(int)look] - Water;
    }

    /// <summary>A rod with its line and bobber.</summary>
    public sealed record Tackle(Rod Rod, Strip Line, Bobber Bobber)
    {
        public bool Moves => Rod.Frames > 1 || Line.Frames > 1 || Bobber.Frames > 1;
        /// <summary>Where the line leaves the rod, for a fist at <paramref name="hand"/> (art px).</summary>
        public Vector2 TipFrom(Vector2 hand, float tilt, float bend = 0f) => hand + (Rod.Tip - Rod.Grip + new Vector2(0, bend)).Rotated(tilt);
    }

    static readonly Dictionary<string, Rod> _rods = new();
    static readonly Dictionary<string, Strip> _lines = new();
    static readonly Dictionary<string, Bobber> _bobbers = new();

    public static IReadOnlyDictionary<string, Rod> Rods { get { Load(); return _rods; } }
    public static IReadOnlyDictionary<string, Strip> Lines { get { Load(); return _lines; } }
    public static IReadOnlyDictionary<string, Bobber> Bobbers { get { Load(); return _bobbers; } }

    static void LoadRod(Godot.Collections.Dictionary root)
    {
        static Vector2 V(Variant v) { var a = v.AsGodotArray(); return new Vector2((float)a[0].AsDouble(), (float)a[1].AsDouble()); }
        foreach (var (k, v) in root[RodSlot].AsGodotDictionary())
        {
            var (id, d) = ($"{RodSlot}_{k}", v.AsGodotDictionary());
            _rods[id] = new Rod(id, GD.Load<Texture2D>($"{Dir}/{id}.png"), (Vector2I)V(d["size"]), V(d["grip"]), V(d["tip"]), (int)d["frames"].AsDouble());
        }
        foreach (var (k, v) in root[BobberSlot].AsGodotDictionary())
        {
            var (id, d) = ($"{BobberSlot}_{k}", v.AsGodotDictionary());
            _bobbers[id] = new Bobber(id, GD.Load<Texture2D>($"{Dir}/{id}.png"), (Vector2I)V(d["size"]), V(d["water"]), d["ties"].AsGodotArray().Select(V).ToArray(), (int)d["frames"].AsDouble());
        }
        LoadStrips(LineSlot, root[LineSlot].AsGodotDictionary(), _lines);
    }

    /// <summary>A fishing rod of these parts (an unknown id: her own part).</summary>
    public static Tackle Tackled(string rod, string line, string bobber) =>
        new(Rods.GetValueOrDefault(rod) ?? _rods[Own(RodSlot)], Lines.GetValueOrDefault(line) ?? _lines[Own(LineSlot)], Bobbers.GetValueOrDefault(bobber) ?? _bobbers[Own(BobberSlot)]);

    /// <summary>A rod or a bobber by itself (null: it is neither).</summary>
    static Texture2D? OneOfRod(string id)
    {
        var (sheet, region) = Rods.TryGetValue(id, out var rod) ? (rod.Sheet, rod.Region(0)) : Bobbers.TryGetValue(id, out var bob) ? (bob.Sheet, bob.Region(BobLook.Air, 0)) : (null, default);
        if (sheet == null) return null;
        var c = new Canvas((int)region.Size.X, (int)region.Size.Y);
        c.Stamp(sheet, region, Vector2.Zero, Vector2.Zero);
        return c.Texture();
    }
}
