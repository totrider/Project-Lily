using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

/// <summary>
/// How she holds and swings the weapons she forges (art and numbers by Art/Pipeline/lily_wield.py, animations.json "wield_rig").
/// Data only: a weapon belongs to a class (one hand / two hands / great), and a class has the pose she holds it in and its
/// swings as key poses. The arms are the swing rig's (<see cref="SwingRig"/>, the same as for the pickaxe); the weapon itself
/// is drawn in its own window (<see cref="WeaponWindow"/>), because a great sword's arc is far bigger than her window.
/// </summary>
public sealed class WieldRig
{
    /// <summary>
    /// A key pose: the body still, the gripping hand from the near shoulder of that still (frame px, facing left), the weapon's
    /// angle in degrees (0 = pointing ahead of her, 90 = straight up; null = the weapon's own <see cref="Weapon.Slam"/>), the
    /// seconds the move to it takes, how it eases, whether the weapon strikes on arriving, and whether the far hand hangs free.
    /// </summary>
    public sealed record Key(int Frame, Vector2 At, float? Angle, float Seconds, string Ease, bool Hit, bool Free);
    public sealed record Class(Key Hold, IReadOnlyDictionary<string, Key[]> Swings);
    /// <summary>A weapon: its class, where her fist closes round it (its picture's pixels), and the angle that puts its
    /// lowest pixel on the ground when it is slammed down.</summary>
    public sealed record Weapon(string Class, Vector2 Grip, float Slam);

    public IReadOnlyDictionary<string, Class> Classes { get; }
    public IReadOnlyDictionary<string, Weapon> Weapons { get; }
    /// <summary>Where a weapon comes from and goes back to: behind her back.</summary>
    public Key Sheath { get; }
    /// <summary>The free far hand, from the far shoulder; and how far behind the near hand the far one holds the grip.</summary>
    public Vector2 FreeHand { get; }
    public float Beside { get; }

    public WieldRig(Godot.Collections.Dictionary cfg)
    {
        static Vector2 V(Variant v) { var a = v.AsGodotArray(); return new Vector2((float)a[0].AsDouble(), (float)a[1].AsDouble()); }
        static Key K(Variant v)
        {
            var d = v.AsGodotDictionary();
            return new Key((int)d["frame"].AsDouble(), V(d["at"]), d["angle"].VariantType == Variant.Type.Nil ? null : (float)d["angle"].AsDouble(),
                (float)d["seconds"].AsDouble(), d["ease"].AsString(), d["hit"].AsBool(), d["free"].AsBool());
        }
        FreeHand = V(cfg["free"]);
        Beside = (float)cfg["beside"].AsDouble();
        Sheath = K(cfg["sheath"]);
        var classes = new Dictionary<string, Class>();
        foreach (var (name, v) in cfg["classes"].AsGodotDictionary())
        {
            var c = v.AsGodotDictionary();
            var swings = new Dictionary<string, Key[]>();
            foreach (var (swing, keys) in c["swings"].AsGodotDictionary())
            {
                var list = new List<Key>();
                foreach (var k in keys.AsGodotArray()) list.Add(K(k));
                swings[swing.AsString()] = list.ToArray();
            }
            classes[name.AsString()] = new Class(K(c["hold"]), swings);
        }
        Classes = classes;
        var weapons = new Dictionary<string, Weapon>();
        foreach (var (name, v) in cfg["weapons"].AsGodotDictionary())
        {
            var w = v.AsGodotDictionary();
            if (classes.ContainsKey(w["class"].AsString())) weapons[name.AsString()] = new Weapon(w["class"].AsString(), V(w["grip"]), (float)w["slam"].AsDouble());
        }
        Weapons = weapons;
    }

    /// <summary>A key as a pose of the swing rig, for this weapon.</summary>
    public SwingRig.Pose PoseOf(SwingRig rig, Weapon weapon, Key key) =>
        new(key.Frame, rig.Shoulder(key.Frame) + key.At, Mathf.DegToRad(key.Angle ?? weapon.Slam), -Beside, key.Free);
}
