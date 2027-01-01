using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Body;

/// <summary>
/// How she holds and swings the weapons she forges (art and numbers by Art/Pipeline/lily_wield.py, animations.json "wield_rig").
/// Data only, in three separate lists: stances (how she stands with a weapon), attacks (key poses, usable from any stance) and
/// weapons (each names its stance, the attacks it can do, how long the way back to the stance takes and how heavy it lands).
/// The arms are the swing rig's (<see cref="SwingRig"/>, the same as for the pickaxe); the weapon itself is drawn in its own
/// window (<see cref="WeaponWindow"/>), because a great sword's arc is far bigger than her window.
/// </summary>
public sealed class WieldRig
{
    /// <summary>
    /// A key pose: the body still, the gripping hand from the near shoulder of that still (frame px, facing left), the weapon's
    /// angle in degrees (0 = pointing ahead of her, 90 = straight up, 180 = back), or <see cref="Of"/> = "slam" / "trail" (the
    /// weapon's own angle of that name) plus <see cref="Plus"/> degrees; the seconds the move to it takes, how it eases, whether
    /// the weapon strikes on arriving, and whether the far hand is off the grip (then at <see cref="FreeAt"/> from the far shoulder).
    /// </summary>
    public sealed record Key(int Frame, Vector2 At, float Angle, string? Of, float Plus, float Seconds, string Ease, bool Hit, bool Free, Vector2 FreeAt, bool Flip, bool Arc,
        float Up = 0f, float Fwd = 0f, float Roll = 0f, bool Stuck = false, int Wave = 0);
    // Stuck = the weapon stands in the ground by itself where she let go of it, only her hand moves. Wave = its banner blows (1 a gust, 2 a
    // breeze, 0 still; a hit with it drives the foot of the pole into the ground).
    /// <summary>
    /// A weapon: its class ("one", "two", "great": how many hands and how big), the stance she carries it in and the one she
    /// is ready in (attacks start from and return to that one), its attacks by name, the seconds back to the ready stance
    /// after an attack, how hard it lands (0 = no thump), where her fist closes round it (its picture's pixels), its own
    /// angles by name ("slam" = its lowest pixel on the ground in front of her, "trail" = just off the ground behind her,
    /// "rest" = hanging at her side), and, for a weapon that sleeps, the find id of its sleeping picture and the grip in that picture.
    /// </summary>
    public sealed record Weapon(string Class, string Carry, string Stance, string[] Attacks, float Recover, float Weight, Vector2 Grip,
        IReadOnlyDictionary<string, float> Angles, string? Asleep, Vector2 AsleepGrip, Vector2? Muzzle = null, float Beside = 0f, bool Bare = false,
        bool Pair = false, string? Other = null, int Stretch = 0, bool Glows = false,
        Vector2? Planted = null, string? Held = null, Vector2 HeldGrip = default, bool TakesShield = false, bool Flail = false,
        (string File, int Frames, float Fps)? Wave = null, (string File, int Frames, float Fps)? Burn = null,
        (string File, Vector2 At, Vector2 Cell)? Eye = null, (string File, Vector2 Cell, Vector2 At, float Fps, string[] Arts, bool Whole, bool Lit)? Light = null,
        (string File, int Frames, float Fps)? Act = null, bool Worn = false, string? Start = null);
    // Start = the moves by which she wakes it (a saw's starter): it wakes on the one that hits. No attack.
    // Worn = on her arm, not in her hand (a saw): it always points where her forearm points, her arm goes into it, and it goes on over her hand (stance "worn_on").
    // Light = it folds open round a beam of light and its ring shows the signs of its arts: the sheet, a cell and where its corner lies from her fist (LightBlade). No arts = only its light runs; Lit = it is never asleep.
    // Eye = it is alive: the sheet of its eye, and where a cell of it lies on the weapon's picture (WeaponEye).
    // Wave = its picture with the banner in the wind: a sheet, one wave from left to right, a row per strength.
    // Burn = its picture with its rockets lit, the same way: the first row while it is swung fast, the second as they die down.
    // Act = a gun's moving part (a drum that turns, a pump that slides): a sheet of one row, played once with each shot.
    // Flail = what hangs from it does the hitting, not the weapon itself.
    // TakesShield = her far hand is free for a shield while she holds it (one-handed weapons and wands).
    // Planted = a set-down instrument: its picture stays there (from the near shoulder of the ready stance) while her hand moves.
    // Held = the picture that hand holds meanwhile (the triangle's beater).
    // Pair = her far hand holds one too. Other = the same weapon in its other shape (two blades joined into one): she picks which. Stretch = the
    // length (art px) of its capped end, which can shoot out and poke. Glows = its sleeping picture is shown unless the pointer is near.
    // Bare = worn over her hand (a saw): her fist is not drawn on top of it.
    // Muzzle = a gun's (class "gun") bore end in its picture: where a shot leaves it (the picture's pixels, like Grip).
    /// <summary>What the rig is asked to show: a key made whole for one weapon (angle in degrees), and blendable.</summary>
    /// <summary>Step = how far she has stepped forward of where she stood (art px; from the body still: a lunge is a step).
    /// Up = how high her feet are off the ground, Fwd = how far she has travelled since the move began (art px), Roll = how
    /// far her whole body has rolled forward (degrees): moves that leave the ground.</summary>
    public readonly record struct Hold(int Frame, Vector2 At, float Angle, bool Free, Vector2 FreeAt, bool Flip = false, float Step = 0f,
        float Up = 0f, float Fwd = 0f, float Roll = 0f, float Beside = 0f);       // Beside: a long shaft's own (0 = the rig's)

    public IReadOnlyDictionary<string, Key> Stances { get; }
    public IReadOnlyDictionary<string, Key[]> Attacks { get; }
    public IReadOnlyDictionary<string, Weapon> Weapons { get; }
    /// <summary>The shields by find id: the picture of each as she carries it, and where her far hand is behind it.</summary>
    public IReadOnlyDictionary<string, (string File, Vector2 Grip)> Shields { get; }
    /// <summary>How a shield is held ("carry", "guard", "block", "windup", "bash"): her far hand from the far shoulder, and its tilt (degrees).</summary>
    public IReadOnlyDictionary<string, (Vector2 At, float Tilt)> ShieldPoses { get; }
    /// <summary>Where a weapon comes from and goes back to: behind her back.</summary>
    public Key Sheath { get; }
    /// <summary>The free far hand, from the far shoulder; and how far behind the near hand the far one holds the grip.</summary>
    public Vector2 FreeHand { get; }
    public float Beside { get; }
    /// <summary>How far forward of her standing place each body still is (art px): the lunge still is a step ahead.</summary>
    public float[] Steps { get; } = Array.Empty<float>();
    /// <summary>Her fist as its own small picture (file in the sprite folder, its middle): laid over the grip, turned with the weapon.</summary>
    public string? FistFile { get; }
    public Vector2 FistPivot { get; }

    public WieldRig(Godot.Collections.Dictionary cfg)
    {
        static Vector2 V(Variant v) { var a = v.AsGodotArray(); return new Vector2((float)a[0].AsDouble(), (float)a[1].AsDouble()); }
        // a sheet of pictures of the whole weapon: its file, how many side by side, how fast
        static (string, int, float)? Sheet(Godot.Collections.Dictionary d, string k)
        {
            if (Nil(d, k)) return null;
            var s = d[k].AsGodotDictionary();
            return (s["file"].AsString(), (int)s["frames"].AsDouble(), (float)s["fps"].AsDouble());
        }
        static (string, Vector2, Vector2, float, string[], bool, bool)? LightOf(Godot.Collections.Dictionary w)
        {
            if (Nil(w, "light")) return null;
            var l = w["light"].AsGodotDictionary();
            return (l["file"].AsString(), V(l["cell"]), V(l["at"]), (float)l["fps"].AsDouble(), l["arts"].AsGodotArray().Select(a => a.AsString()).ToArray(), !Nil(l, "whole"), !Nil(l, "lit"));
        }
        static bool Nil(Godot.Collections.Dictionary d, string k) => !d.ContainsKey(k) || d[k].VariantType == Variant.Type.Nil;
        FreeHand = V(cfg["free"]);
        Beside = (float)cfg["beside"].AsDouble();
        Key K(Variant v)
        {
            var d = v.AsGodotDictionary();
            return new Key((int)d["frame"].AsDouble(), V(d["at"]), Nil(d, "angle") ? 0f : (float)d["angle"].AsDouble(), Nil(d, "of") ? null : d["of"].AsString(),
                Nil(d, "plus") ? 0f : (float)d["plus"].AsDouble(), (float)d["seconds"].AsDouble(), d["ease"].AsString(), d["hit"].AsBool(), d["free"].AsBool(),
                Nil(d, "free_at") ? FreeHand : V(d["free_at"]), !Nil(d, "flip") && d["flip"].AsBool(), !Nil(d, "arc") && d["arc"].AsBool(),
                Nil(d, "up") ? 0f : (float)d["up"].AsDouble(), Nil(d, "fwd") ? 0f : (float)d["fwd"].AsDouble(), Nil(d, "roll") ? 0f : (float)d["roll"].AsDouble(),
                !Nil(d, "stuck") && d["stuck"].AsBool(), Nil(d, "wave") ? 0 : (int)d["wave"].AsDouble());
        }
        if (cfg.ContainsKey("steps")) Steps = cfg["steps"].AsGodotArray().Select(v => (float)v.AsDouble()).ToArray();
        Sheath = K(cfg["sheath"]);
        if (cfg.ContainsKey("fist"))
        {
            var f = cfg["fist"].AsGodotDictionary();
            FistFile = f["file"].AsString();
            FistPivot = V(f["pivot"]);
        }
        var stances = new Dictionary<string, Key>();
        foreach (var (name, v) in cfg["stances"].AsGodotDictionary()) stances[name.AsString()] = K(v);
        Stances = stances;
        var attacks = new Dictionary<string, Key[]>();
        foreach (var (name, keys) in cfg["attacks"].AsGodotDictionary()) attacks[name.AsString()] = keys.AsGodotArray().Select(K).ToArray();
        Attacks = attacks;
        var weapons = new Dictionary<string, Weapon>();
        foreach (var (name, v) in cfg["weapons"].AsGodotDictionary())
        {
            var w = v.AsGodotDictionary();
            var stance = w["stance"].AsString();
            var list = w["attacks"].AsGodotArray().Select(a => a.AsString()).Where(attacks.ContainsKey).ToArray();
            var carry = Nil(w, "carry") ? stance : w["carry"].AsString();
            if (!stances.ContainsKey(stance) || !stances.ContainsKey(carry) || list.Length == 0) continue;
            var angles = new Dictionary<string, float>();
            foreach (var (a, deg) in w["angles"].AsGodotDictionary()) angles[a.AsString()] = (float)deg.AsDouble();
            var asleep = Nil(w, "asleep") ? null : w["asleep"].AsGodotDictionary();
            weapons[name.AsString()] = new Weapon(w["class"].AsString(), carry, stance, list, (float)w["recover"].AsDouble(), (float)w["weight"].AsDouble(),
                V(w["grip"]), angles,
                asleep?["id"].AsString(), asleep != null ? V(asleep["grip"]) : Vector2.Zero, Nil(w, "muzzle") ? null : V(w["muzzle"]), Nil(w, "beside") ? 0f : (float)w["beside"].AsDouble(), !Nil(w, "bare") && w["bare"].AsBool(),
                !Nil(w, "pair") && w["pair"].AsBool(), Nil(w, "other") ? null : w["other"].AsString(), Nil(w, "stretch") ? 0 : (int)w["stretch"].AsDouble(), !Nil(w, "glows") && w["glows"].AsBool(),
                Nil(w, "planted") ? null : V(w["planted"]), Nil(w, "held") ? null : w["held"].AsGodotDictionary()["id"].AsString(),
                Nil(w, "held") ? Vector2.Zero : V(w["held"].AsGodotDictionary()["grip"]), !Nil(w, "shield") && w["shield"].AsBool(), !Nil(w, "flail") && w["flail"].AsBool(),
                Sheet(w, "wave"), Sheet(w, "burn"),
                Nil(w, "eye") ? null : (w["eye"].AsGodotDictionary()["file"].AsString(), V(w["eye"].AsGodotDictionary()["at"]), V(w["eye"].AsGodotDictionary()["cell"])),
                LightOf(w), Sheet(w, "act"), !Nil(w, "worn") && w["worn"].AsBool(),
                Nil(w, "start") ? null : w["start"].AsString());
        }
        Weapons = weapons;
        var shields = new Dictionary<string, (string, Vector2)>();
        if (cfg.ContainsKey("shields"))
            foreach (var (name, v) in cfg["shields"].AsGodotDictionary())
                shields[name.AsString()] = (v.AsGodotDictionary()["file"].AsString(), V(v.AsGodotDictionary()["grip"]));
        Shields = shields;
        var poses = new Dictionary<string, (Vector2, float)>();
        if (cfg.ContainsKey("shield"))
            foreach (var (name, v) in cfg["shield"].AsGodotDictionary()) poses[name.AsString()] = (V(v), (float)v.AsGodotArray()[2].AsDouble());
        ShieldPoses = poses;
    }

    /// <summary>A key made whole for one weapon.</summary>
    /// <summary>Where it comes from and goes back to: behind her back, or for one she wears, over her hanging hand.</summary>
    public Key SheathOf(Weapon weapon) => weapon.Worn && Stances.TryGetValue("worn_on", out var on) ? on : Sheath;

    public Hold HoldOf(Weapon weapon, Key key) =>
        new(key.Frame, key.At, key.Of != null && weapon.Angles.TryGetValue(key.Of, out var own) ? own + key.Plus : key.Angle, key.Free, key.FreeAt, key.Flip,
            key.Frame >= 0 && key.Frame < Steps.Length ? Steps[key.Frame] : 0f, key.Up, key.Fwd, key.Roll, weapon.Beside);

    /// <summary>
    /// The hold between two: <paramref name="f"/> 0..1, eased "in" (starts slowly), "out" (ends slowly) or evenly. The hand is
    /// blended as an offset from her shoulder, never as a place in the frame: when the body still changes half-way (she
    /// crouches), the hand goes down with her shoulder instead of sliding along her arm. arc = the hand goes round the
    /// shoulder (a swing) instead of straight across (which would fold her elbow in the middle of a cut).
    /// </summary>
    public static Hold Blend(Hold a, Hold b, float f, string ease = "linear", bool arc = false)
    {
        f = Mathf.Clamp(f, 0f, 1f);
        var e = ease == "in" ? f * f : ease == "out" ? 1f - (1f - f) * (1f - f) : f;
        var half = f >= 0.5f;
        var at = a.At.Lerp(b.At, e);
        if (arc && a.At.Length() > 4f && b.At.Length() > 4f)             // a swing: round the shoulder, the arm staying as long as the keys have it
            at = Vector2.FromAngle(Mathf.LerpAngle(a.At.Angle(), b.At.Angle(), e)) * Mathf.Lerp(a.At.Length(), b.At.Length(), e);
        return new Hold(half ? b.Frame : a.Frame, at, Mathf.Lerp(a.Angle, b.Angle, e), half ? b.Free : a.Free,
            a.Free && b.Free ? a.FreeAt.Lerp(b.FreeAt, e) : half ? b.FreeAt : a.FreeAt, half ? b.Flip : a.Flip, Mathf.Lerp(a.Step, b.Step, e),
            Mathf.Lerp(a.Up, b.Up, e), Mathf.Lerp(a.Fwd, b.Fwd, e), Mathf.Lerp(a.Roll, b.Roll, e), a.Beside != 0f ? a.Beside : b.Beside);
    }

    /// <summary>A hold as a pose of the swing rig.</summary>
    public SwingRig.Pose PoseOf(SwingRig rig, Hold h) =>
        new(h.Frame, rig.Shoulder(h.Frame) + h.At, Mathf.DegToRad(h.Angle), -(h.Beside != 0f ? h.Beside : Beside), h.Free, h.FreeAt, h.Flip);
}
