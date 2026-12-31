using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Body;

/// <summary>
/// The colours of the clothes that can be dyed (assets/data/swatches.json). Such a piece is drawn in two marker colours, one for
/// its main dye and one for its trim; a swatch's four tones (highlight, base, shade, line) take the marker's place.
/// </summary>
public static class Dyes
{
    public const string Path = "res://assets/data/swatches.json";

    static readonly Dictionary<string, Color[]> _swatches = new();
    static readonly List<Color[]> _markers = new();
    static bool _loaded;

    static void Load()
    {
        if (_loaded) return;
        _loaded = true;
        if (!FileAccess.FileExists(Path)) return;
        var root = Json.ParseString(FileAccess.GetFileAsString(Path)).AsGodotDictionary();
        static Color[] Tones(Variant v) => v.AsGodotArray().Select(t => new Color(t.AsString())).ToArray();
        foreach (var marker in root["markers"].AsGodotArray()) _markers.Add(Tones(marker));
        foreach (var (name, tones) in root["swatches"].AsGodotDictionary()) _swatches[name.AsString()] = Tones(tones);
    }

    /// <summary>The names of the swatches, in the order of the file.</summary>
    public static IReadOnlyCollection<string> Names { get { Load(); return _swatches.Keys; } }

    public static bool Has(string name) { Load(); return _swatches.ContainsKey(name); }

    /// <summary>A swatch's four tones: highlight, base, shade, line.</summary>
    public static IReadOnlyList<Color> Tones(string name) { Load(); return _swatches[name]; }

    /// <summary>Puts these swatches (main, trim) in place of the marker colours; pixels are RGBA bytes, changed in place.</summary>
    public static void Apply(byte[] pixels, IReadOnlyList<string> dye)
    {
        Load();
        var to = new Dictionary<int, Color>();
        for (var i = 0; i < dye.Count && i < _markers.Count; i++)
            if (_swatches.TryGetValue(dye[i], out var tones))
                for (var t = 0; t < tones.Length; t++) to[Rgb((byte)_markers[i][t].R8, (byte)_markers[i][t].G8, (byte)_markers[i][t].B8)] = tones[t];
        for (var at = 0; at + 3 < pixels.Length; at += 4)
        {
            if (pixels[at + 3] <= 1 || !to.TryGetValue(Rgb(pixels[at], pixels[at + 1], pixels[at + 2]), out var c)) continue;     // (alpha 1 = a pixel taken away)
            pixels[at] = (byte)c.R8;
            pixels[at + 1] = (byte)c.G8;
            pixels[at + 2] = (byte)c.B8;
        }
    }

    /// <summary>How many pixels are still in a marker colour (for the self-test).</summary>
    public static int Undyed(byte[] pixels)
    {
        Load();
        var marks = _markers.SelectMany(m => m).Select(c => Rgb((byte)c.R8, (byte)c.G8, (byte)c.B8)).ToHashSet();
        return Enumerable.Range(0, pixels.Length / 4).Count(i => pixels[i * 4 + 3] > 1 && marks.Contains(Rgb(pixels[i * 4], pixels[i * 4 + 1], pixels[i * 4 + 2])));
    }

    static int Rgb(byte r, byte g, byte b) => r << 16 | g << 8 | b;
}
