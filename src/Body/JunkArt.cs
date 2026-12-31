using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Body;

/// <summary>Where things are on the pictures of the space junk (assets/data/junk.json, written by Art/Pipeline/lily_junk_export.py, which explains it). Art px from the place on the ground.</summary>
public sealed class JunkArt
{
    public const string Path = "res://assets/data/junk.json";
    public const int Wide = 128, High = 90, Row = 5, FallCell = 90, Falls = 12, Turns = 8;

    /// <summary>What one blow knocks off. <see cref="At"/>: its middle on the piece. <see cref="Rest"/>: how far that is over the ground when it lies there, for each turn.</summary>
    public sealed record Part(Vector2 At, Vector2I Cell, int Row, int[] Rest);

    /// <summary><see cref="Parts"/>: one for each blow, null = nothing comes off. <see cref="Left"/> / <see cref="Right"/> / <see cref="Tall"/>: what it takes up.</summary>
    public sealed record Piece(int Blows, int Left, int Right, int Tall, Part?[] Parts, Vector2? Lamp);

    public Dictionary<string, Piece> Pieces { get; } = new();

    static JunkArt? _loaded;

    public static JunkArt Load()
    {
        if (_loaded != null) return _loaded;
        var art = _loaded = new JunkArt();
        var parsed = Json.ParseString(FileAccess.GetFileAsString(Path));
        if (parsed.VariantType != Variant.Type.Dictionary) { GD.PushError($"Lily: cannot read {Path}"); return art; }
        static Vector2 Two(Variant v) { var a = v.AsGodotArray(); return new Vector2(a[0].AsSingle(), a[1].AsSingle()); }
        foreach (var (id, v) in parsed.AsGodotDictionary()["pieces"].AsGodotDictionary())
        {
            var d = v.AsGodotDictionary();
            var box = d["box"].AsGodotArray();
            var parts = d["parts"].AsGodotArray().Select(p => p.AsGodotDictionary()).Select(p => p.ContainsKey("at")
                ? new Part(Two(p["at"]), (Vector2I)Two(p["cell"]), p["row"].AsInt32(), p["rest"].AsGodotArray().Select(r => r.AsInt32()).ToArray()) : null).ToArray();
            art.Pieces[id.AsString()] = new Piece(d["blows"].AsInt32(), box[0].AsInt32(), box[1].AsInt32(), box[2].AsInt32(), parts, d.ContainsKey("lamp") ? Two(d["lamp"]) : null);
        }
        return art;
    }
}
