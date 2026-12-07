using System;
using System.Collections.Generic;
using System.Text.RegularExpressions;
using Godot;

namespace Lily.Body;

// Outfits. The art pipeline draws every frame of every outfit and installs, per outfit, only the pictures that differ from her own
// (assets/sprites/lily_outfits/<outfit>/, same file names) plus a faces.json (a hat or a hood hides part of the face, so the face
// layers are laid out differently). Wearing an outfit = each frame, lid overlay and face strip is taken from the outfit's folder
// when it is there and from her own set otherwise; then everything that depends on the pictures is measured again.
public partial class BodySprite
{
    public const string OutfitRoot = "res://assets/sprites/lily_outfits";

    readonly Dictionary<string, SortedDictionary<int, (string File, Texture2D Tex)>> _ownFrames = new();
    readonly Dictionary<(string Animation, string State), SortedDictionary<int, (string File, Texture2D Tex)>> _ownEyes = new();
    HashSet<string> _outfitFiles = new();

    /// <summary>What she wears ("" = her own clothes).</summary>
    public string Outfit { get; private set; } = "";

    /// <summary>How often she has changed clothes (for the self-test).</summary>
    public int OutfitChanges { get; private set; }

    /// <summary>True if the art for this outfit is installed ("" = her own clothes, always).</summary>
    public static bool HasOutfit(string id) => id == "" || FileAccess.FileExists($"{OutfitRoot}/{id}/faces.json");

    /// <summary>The outfits whose art is installed, by folder name.</summary>
    public static string[] InstalledOutfits()
    {
        var found = new List<string>();
        if (DirAccess.DirExistsAbsolute(OutfitRoot))
            foreach (var dir in DirAccess.GetDirectoriesAt(OutfitRoot)) if (HasOutfit(dir)) found.Add(dir);
        found.Sort(StringComparer.Ordinal);
        return found.ToArray();
    }

    /// <summary>Where a frame's picture comes from (for the self-test).</summary>
    public string FramePath(string animation, int frame) => _frames.GetFrameTexture(animation, frame).ResourcePath;

    /// <summary>The picture file to use now: the outfit's own when it has one, hers otherwise.</summary>
    string Worn(string file) => _outfitFiles.Contains(file) ? $"{OutfitRoot}/{Outfit}/{file}" : $"{SpriteDir}/{file}";

    /// <summary>
    /// Changes what she wears (an outfit's folder name; null, "" or "own" = her own clothes). The animation playing carries on in
    /// the new clothes; a face that is set stays. The window's region follows after the usual wait for the picture. False when there
    /// is no such outfit.
    /// </summary>
    public bool SetOutfit(string? id)
    {
        id = string.IsNullOrEmpty(id) || id == "own" ? "" : id;
        if (id == Outfit) return true;
        if (!HasOutfit(id)) return false;
        Outfit = id;
        OutfitChanges++;
        _outfitFiles = new HashSet<string>();
        if (id != "")
            foreach (var file in DirAccess.GetFilesAt($"{OutfitRoot}/{id}"))
                if (file.EndsWith(".png")) _outfitFiles.Add(file);

        foreach (var (anim, list) in _ownFrames)
        {
            var i = 0;
            foreach (var (file, tex) in list.Values)
            {
                _frames.SetFrame(anim, i, _outfitFiles.Contains(file) ? GD.Load<Texture2D>(Worn(file)) : tex, _frames.GetFrameDuration(anim, i));
                i++;
            }
        }

        _eyeFrames.Clear();
        foreach (var (key, list) in _ownEyes)
        {
            var lids = _eyeFrames[key] = new SortedDictionary<int, Texture2D>();
            foreach (var (n, (file, tex)) in list) lids[n] = _outfitFiles.Contains(file) ? GD.Load<Texture2D>(Worn(file)) : tex;
        }
        var eyePattern = new Regex(@"^eye-(?<anim>[A-Za-z0-9_]+)-(?<state>[a-z]+)_(?<n>\d+)\.png$");
        foreach (var file in _outfitFiles)                       // lids only this outfit has
        {
            var e = eyePattern.Match(file);
            if (!e.Success) continue;
            var key = (e.Groups["anim"].Value, e.Groups["state"].Value);
            var n = int.Parse(e.Groups["n"].Value);
            if (!_eyeFrames.TryGetValue(key, out var lids)) _eyeFrames[key] = lids = new SortedDictionary<int, Texture2D>();
            if (!lids.ContainsKey(n)) lids[n] = GD.Load<Texture2D>(Worn(file));
        }
        _eyeCentres = null;
        DressHang();

        Godot.Collections.Dictionary? faces = null;
        if (id != "") faces = Json.ParseString(FileAccess.GetFileAsString($"{OutfitRoot}/{id}/faces.json")).AsGodotDictionary();
        else if (_config.ContainsKey("faces")) faces = _config["faces"].AsGodotDictionary();
        if (faces != null) ReadFaces(faces);

        Measure();
        if (IsInsideTree())
        {
            RestartEyes();                  // (shows the lids and the face of the new clothes)
            ApplyHitboxAfterDraw();         // a hat or a cloak reaches past her own outline: the region grows once it has been drawn
        }
        return true;
    }
}
