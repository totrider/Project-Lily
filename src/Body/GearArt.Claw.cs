using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Body;

// The four parts of her claw line (drawn by Art/Pipeline/lily_gear.py): a handle, a barrel, a hook and a cord. They sit on one line,
// front to back: the hook's tip, the barrel's muzzle, the handle, her hand. Each part says how long it is, so any mix fits.
public static partial class GearArt
{
    public const string HandleSlot = "handle", BarrelSlot = "barrel", HookSlot = "hook", CordSlot = "cord";
    public static readonly string[] ClawSlots = { HandleSlot, BarrelSlot, HookSlot, CordSlot };
    public static bool IsClaw(string slot) => ClawSlots.Contains(slot);

    /// <summary>What the claw line is doing, for the parts that move. Seconds: <paramref name="Time"/> since she took it out, <paramref name="Flown"/> since the shot and
    /// <paramref name="Bitten"/> since the hook bit (less than 0: not yet). <paramref name="Aim"/> = how far she is with taking aim, 0 to 1. <paramref name="Wound"/> = the cord that has
    /// gone by, art px, slowed down so that a wheel is seen to turn. <paramref name="Still"/> = performance mode: one picture for each of these.</summary>
    public readonly record struct ClawMoment(float Time = 0f, float Aim = -1f, float Flown = -1f, float Bitten = -1f, float Wound = 0f, bool Still = false)
    {
        /// <summary>In the barrel. (Without this, "new()" would be all zeros, which reads as "has just bitten"; so never use "default".)</summary>
        public ClawMoment() : this(0f) { }
    }

    /// <summary>Follows a claw line from the pouch to the end of the trip and says what moment it is.</summary>
    public sealed class ClawClock
    {
        const float WindSpeed = 100f;                                        // art px/s: about 30 pictures a second for the quickest wheel
        float _out;

        public ClawMoment Now { get; private set; } = new();

        public void Restart() { Now = new ClawMoment(Still: Effects.Light); _out = 0f; }

        /// <summary>One step on: she aims (<paramref name="aim"/> 0 to 1), or the hook is <paramref name="far"/> art px out, and has it bitten?</summary>
        public ClawMoment Step(float dt, float aim, float far = -1f, bool bitten = false)
        {
            var m = Now;
            var flown = far < 0f ? -1f : m.Flown < 0f ? 0f : m.Flown + dt;
            var wound = m.Wound;
            if (far >= 0f) { wound += Mathf.Clamp(far - _out, -WindSpeed * dt, WindSpeed * dt); _out = far; }
            return Now = new ClawMoment(m.Time + dt, far < 0f ? aim : -1f, flown, !bitten ? -1f : m.Bitten < 0f ? 0f : m.Bitten + dt, wound, Effects.Light);
        }
    }

    /// <summary>Pictures (numbers in the sheet) one after another; at the end it goes on from number <paramref name="Back"/>.</summary>
    public sealed record ClawClip(int[] Shots, int Back)
    {
        public int At(int k) => Shots[k < Shots.Length ? Math.Max(0, k) : Back + (k - Back) % (Shots.Length - Back)];
    }

    /// <summary>A part, pointing left. <paramref name="At"/> = its front joint in the picture (a hook: the tip); <paramref name="Length"/> = from there back to the
    /// next joint (a handle: to her hand). <paramref name="Clips"/>: "wait", "aim", "fly", "held" (a missing one: the one before it).
    /// <paramref name="Wind"/> = the cord that goes by per picture of "fly" (0: it runs by itself). <paramref name="Cords"/> = a barrel that shows the cord: a row for each of these.</summary>
    public sealed record ClawPart(string Id, Texture2D Sheet, Vector2I Size, Vector2 At, float Length, IReadOnlyDictionary<string, ClawClip> Clips, float Wind, string[] Cords)
    {
        /// <summary>Which picture of the sheet it shows.</summary>
        public int Shot(in ClawMoment m)
        {
            var names = m.Bitten >= 0f ? _held : m.Flown >= 0f ? _fly : m.Aim >= 0f ? _aim : _wait;
            foreach (var name in names)
            {
                if (!Clips.TryGetValue(name, out var clip)) continue;
                if (m.Still) return clip.At(name is "wait" || Wind > 0f ? 0 : name is "aim" ? clip.Shots.Length - 1 : clip.Back);
                if (name == "aim") return clip.At((int)(Mathf.Clamp(m.Aim, 0f, 1f) * (clip.Shots.Length - 1)));
                if (name == "fly" && Wind > 0f) return clip.At(Mathf.PosMod(Mathf.FloorToInt(m.Wound / Wind), clip.Shots.Length));
                return clip.At((int)((name == "held" ? m.Bitten : name == "fly" ? m.Flown : m.Time) / ClawFrameSeconds + 0.001f));
            }
            return 0;
        }

        static readonly string[] _wait = { "wait" }, _aim = { "aim", "wait" }, _fly = { "fly", "wait" }, _held = { "held", "fly", "wait" };

        public Rect2 Region(in ClawMoment m, string cord = "") => new(Shot(m) * Size.X, Math.Max(0, Array.IndexOf(Cords, cord)) * Size.Y, Size.X, Size.Y);
    }

    /// <summary>How long a picture of a moving part stays.</summary>
    public static float ClawFrameSeconds { get; private set; } = 0.08f;

    /// <summary>A claw line put together. All lengths are art px along the line, forward from the middle of her hand.</summary>
    public sealed record ClawLine(ClawPart Handle, ClawPart Barrel, ClawPart Hook, Strip Cord)
    {
        /// <summary>To where handle and barrel meet, to the muzzle, and to the tip of the hook sitting in it (1 px deep).</summary>
        public float ToBarrel => Handle.Length + 0.5f;
        public float ToMuzzle => ToBarrel + Barrel.Length;
        public float ToTip => ToMuzzle + Hook.Length - 1f;

        /// <summary>The device on a picture, her hand at a point, aimed along <paramref name="aim"/> (radians, up is positive; it points left). <paramref name="fired"/> = how far
        /// the hook is out on its cord (less than 0: it sits in the barrel; null: it is not there).</summary>
        public void Stamp(Canvas on, Vector2 hand, float aim, float? fired, in ClawMoment m, int frame = 0)
        {
            var u = new Vector2(-Mathf.Cos(aim), -Mathf.Sin(aim));
            on.Stamp(Handle.Sheet, Handle.Region(m), Handle.At, hand + u * ToBarrel, aim);
            if (fired is >= 0f and var far) on.Lay(Cord, frame, hand + u * (ToMuzzle + far + 1f), hand + u * (ToMuzzle - 1f));
            on.Stamp(Barrel.Sheet, Barrel.Region(m, Cord.Id), Barrel.At, hand + u * ToMuzzle, aim);
            if (fired is { } f) on.Stamp(Hook.Sheet, Hook.Region(m), Hook.At, hand + u * (ToTip + (f >= 0f ? f + 1f : 0f)), aim);
        }

        /// <summary>The same in a node's _Draw: her hand at the origin of the transform that is set, the device pointing left.</summary>
        public void Draw(CanvasItem on, bool hook, in ClawMoment m)
        {
            on.DrawTextureRectRegion(Handle.Sheet, new Rect2(new Vector2(-ToBarrel, 0) - Handle.At, Handle.Size), Handle.Region(m));
            on.DrawTextureRectRegion(Barrel.Sheet, new Rect2(new Vector2(-ToMuzzle, 0) - Barrel.At, Barrel.Size), Barrel.Region(m, Cord.Id));
            if (hook) on.DrawTextureRectRegion(Hook.Sheet, new Rect2(new Vector2(-ToTip, 0) - Hook.At, Hook.Size), Hook.Region(m));
        }

        /// <summary>The device as a still picture, with or without its hook, and where her hand holds it.</summary>
        public (Texture2D Picture, Vector2 Grip) Still(bool hook)
        {
            var parts = new[] { (Part: Handle, Front: ToBarrel), (Part: Barrel, Front: ToMuzzle), (Part: Hook, Front: ToTip) }.Take(hook ? 3 : 2).ToList();
            var front = Mathf.Ceil(parts.Max(p => p.Front + p.Part.At.X)) + 0.5f;
            var back = Mathf.Ceil(parts.Max(p => p.Part.Size.X - p.Part.At.X - p.Front));
            var up = parts.Max(p => p.Part.At.Y);
            var down = parts.Max(p => p.Part.Size.Y - p.Part.At.Y);
            var grip = new Vector2(front, up);
            var key = $"{Handle.Id}+{Barrel.Id}+{(hook ? Hook.Id : "")}+{(Barrel.Cords.Length > 0 ? Cord.Id : "")}";
            if (_made.TryGetValue(key, out var made)) return (made, grip);
            var c = new Canvas((int)(front + back + 1f), (int)(up + down));
            Stamp(c, grip, 0f, hook ? -1f : null, StillMoment);
            return (_made[key] = c.Texture(), grip);
        }
    }

    static readonly ClawMoment StillMoment = new(Still: true);
    static readonly Dictionary<string, ClawPart> _claw = new();
    static readonly Dictionary<string, Strip> _cords = new();

    /// <summary>Every handle, barrel and hook, and every cord, by its id.</summary>
    public static IReadOnlyDictionary<string, ClawPart> ClawParts { get { Load(); return _claw; } }
    public static IReadOnlyDictionary<string, Strip> Cords { get { Load(); return _cords; } }

    /// <summary>From her hand to the tip of the longest claw line there can be.</summary>
    public static float LongestClaw =>
        new[] { HandleSlot, BarrelSlot, HookSlot }.Sum(s => ClawParts.Values.Where(p => p.Id.StartsWith(s + "_")).Max(p => p.Length));

    static void LoadClaw(Godot.Collections.Dictionary root)
    {
        static Vector2 V(Variant v) { var a = v.AsGodotArray(); return new Vector2((float)a[0].AsDouble(), (float)a[1].AsDouble()); }
        ClawFrameSeconds = (float)root["frame_seconds"].AsDouble();
        foreach (var slot in new[] { HandleSlot, BarrelSlot, HookSlot })
            foreach (var (k, v) in root[slot].AsGodotDictionary())
            {
                var (id, d) = ($"{slot}_{k}", v.AsGodotDictionary());
                _claw[id] = new ClawPart(id, GD.Load<Texture2D>($"{Dir}/{id}.png"), (Vector2I)V(d["size"]), V(d["at"]), (float)d["length"].AsDouble(),
                    d["clips"].AsGodotDictionary().ToDictionary(c => c.Key.AsString(), c => new ClawClip(c.Value.AsGodotArray()[0].AsGodotArray().Select(n => (int)n.AsDouble()).ToArray(), (int)c.Value.AsGodotArray()[1].AsDouble())),
                    d.ContainsKey("wind") ? (float)d["wind"].AsDouble() : 0f,
                    d.ContainsKey("cords") ? d["cords"].AsGodotArray().Select(c => $"{CordSlot}_{c}").ToArray() : Array.Empty<string>());
            }
        LoadStrips(CordSlot, root[CordSlot].AsGodotDictionary(), _cords);
    }

    /// <summary>A claw line of these parts (an unknown id: her own part).</summary>
    public static ClawLine Rigged(string handle, string barrel, string hook, string cord)
    {
        ClawPart P(string id, string slot) => ClawParts.TryGetValue(id, out var p) && id.StartsWith(slot + "_") ? p : _claw[Own(slot)];
        return new ClawLine(P(handle, HandleSlot), P(barrel, BarrelSlot), P(hook, HookSlot), Cords.GetValueOrDefault(cord) ?? _cords[Own(CordSlot)]);
    }

    /// <summary>A part by itself: a hook as it bites, the spool with her own cord.</summary>
    static Texture2D One(ClawPart part)
    {
        var c = new Canvas(part.Size.X, part.Size.Y);
        c.Stamp(part.Sheet, part.Region(new ClawMoment(Flown: part.Id.StartsWith(HookSlot) ? 0f : -1f, Bitten: part.Id.StartsWith(HookSlot) ? 0f : -1f, Still: true), Own(CordSlot)), Vector2.Zero, Vector2.Zero);
        return c.Texture();
    }

    static Texture2D Piece(Strip strip)
    {
        var c = new Canvas(24, 24);
        c.Lay(strip, 1, new Vector2(2, 22), new Vector2(22, 2));
        return c.Texture();
    }
}
