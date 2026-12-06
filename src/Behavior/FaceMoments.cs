using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Behavior;

/// <summary>
/// Which face she makes at which moment, from assets/data/faces.json: a moment lists faces (one is picked at random) and how
/// long it stays. A moment can have a variant per mischief choice ("carried.cheeky"), used instead of the plain one.
/// </summary>
public sealed class FaceMoments
{
    public const string Path = "res://assets/data/faces.json";

    readonly Dictionary<string, (string[] Faces, float Seconds)> _moments = new();

    /// <summary>The moments without their variants, in the file's order.</summary>
    public IReadOnlyList<string> Names { get; private set; } = Array.Empty<string>();

    public static FaceMoments Load(string path = Path)
    {
        var m = new FaceMoments();
        if (!FileAccess.FileExists(path)) return m;
        var d = Json.ParseString(FileAccess.GetFileAsString(path)).AsGodotDictionary();
        foreach (var (k, v) in d)
        {
            if (v.VariantType != Variant.Type.Dictionary) continue;        // "_about"
            var e = v.AsGodotDictionary();
            var faces = e.ContainsKey("faces") ? e["faces"].AsGodotArray().Select(x => x.AsString()).ToArray() : Array.Empty<string>();
            m._moments[k.AsString()] = (faces, e.ContainsKey("seconds") ? (float)e["seconds"].AsDouble() : 0f);
        }
        m.Names = m._moments.Keys.Where(k => !IsVariant(k, m._moments)).ToArray();
        return m;
    }

    static bool IsVariant(string key, Dictionary<string, (string[], float)> all)
    {
        var dot = key.LastIndexOf('.');
        return dot > 0 && all.ContainsKey(key[..dot]);
    }

    /// <summary>The faces a moment can show for this mischief choice (empty when the file does not know the moment).</summary>
    public string[] FacesFor(string moment, string mischief) =>
        _moments.TryGetValue($"{moment}.{mischief}", out var v) || _moments.TryGetValue(moment, out v) ? v.Faces : Array.Empty<string>();

    /// <summary>One face for the moment, and how long it stays; null when the file does not know the moment.</summary>
    public (string Face, float Seconds)? Pick(string moment, string mischief, RandomNumberGenerator rng)
    {
        if (!_moments.TryGetValue($"{moment}.{mischief}", out var v) && !_moments.TryGetValue(moment, out v)) return null;
        if (v.Faces.Length == 0) return null;
        return (v.Faces[rng.RandiRange(0, v.Faces.Length - 1)], v.Seconds);
    }
}
