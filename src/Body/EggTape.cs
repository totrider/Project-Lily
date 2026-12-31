using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Body;

/// <summary>
/// The scene of the leathery egg, frame by frame, as it was drawn (assets/data/egg.json, written by Art/Pipeline/lily_egg_export.py): which
/// state the egg is in, where the creature is, and how she stands. <see cref="MeteorWindow"/> plays it, <see cref="LeaperWindow"/> shows the
/// creature, and she follows it as long as she is there (BodyController.Egg.cs). In art px from the egg's foot, with her on its left.
/// </summary>
public sealed class EggTape
{
    public const string Path = "res://assets/data/egg.json";
    /// <summary>One state of the egg in its sheet, and how many of them are in a row; its foot is at (<see cref="Cell"/>.X / 2, <see cref="Ground"/>).</summary>
    public static readonly Vector2I Cell = new(72, 74);
    public const int Row = 14, Ground = 72;

    /// <summary><see cref="Pose"/>: "to" (the egg), "away" (from it), "front"; <see cref="Lean"/> in degrees, to the left.</summary>
    public readonly record struct Her(string Pose, int Frame, float X, float Lean);
    public readonly record struct Piece(int Id, Vector2 At);
    /// <summary><see cref="Guest"/>: which of the pieces is the creature (-1 = none), and a fixed point of it.</summary>
    public sealed record Shot(float Seconds, int Shell, Her Her, Piece[] Pieces, int Guest, Vector2 GuestAt);

    public List<Shot> Shots { get; } = new();
    /// <summary>Where each piece is in the guests' picture.</summary>
    public Rect2[] Cuts { get; private set; } = System.Array.Empty<Rect2>();
    public Dictionary<string, int> Beats { get; } = new();

    static EggTape? _loaded;
    public static EggTape Load() => _loaded ??= Read();

    static EggTape Read()
    {
        var tape = new EggTape();
        var parsed = Json.ParseString(FileAccess.GetFileAsString(Path));
        if (parsed.VariantType != Variant.Type.Dictionary) { GD.PushError($"Lily: cannot read {Path}"); return tape; }
        var d = parsed.AsGodotDictionary();
        foreach (var (name, at) in d["beats"].AsGodotDictionary()) tape.Beats[name.AsString()] = at.AsInt32();
        tape.Cuts = d["pieces"].AsGodotArray().Select(v => { var a = v.AsGodotArray(); return new Rect2(a[0].AsSingle(), a[1].AsSingle(), a[2].AsSingle(), a[3].AsSingle()); }).ToArray();
        foreach (var v in d["frames"].AsGodotArray())
        {
            var f = v.AsGodotArray();
            var her = f[2].AsGodotArray();
            var guest = f[4].VariantType == Variant.Type.Nil ? null : f[4].AsGodotArray();
            tape.Shots.Add(new Shot(f[0].AsInt32() / 1000f, f[1].AsInt32(), new Her(her[0].AsString(), her[1].AsInt32(), her[2].AsSingle(), her[3].AsSingle()),
                f[3].AsGodotArray().Select(p => { var a = p.AsGodotArray(); return new Piece(a[0].AsInt32(), new Vector2(a[1].AsSingle(), a[2].AsSingle())); }).ToArray(),
                guest?[0].AsInt32() ?? -1, guest == null ? default : new Vector2(guest[1].AsSingle(), guest[2].AsSingle())));
        }
        return tape;
    }
}
