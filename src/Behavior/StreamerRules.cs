using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Behavior;

/// <summary>Streamer mode's data (assets/data/streamer.json): which programs switch it on, what it hides, what she says about it.</summary>
public sealed class StreamerRules
{
    public const string Path = "res://assets/data/streamer.json";

    /// <summary>Recording and streaming programs (file names without folder or ".exe").</summary>
    public string[] Programs = Array.Empty<string>();
    /// <summary>Contract clauses that count as unticked while the mode is on.</summary>
    public HashSet<string> HideClauses = new() { "windows" };
    public string[] OnSay = Array.Empty<string>(), OffSay = Array.Empty<string>();

    public static StreamerRules Load(string path = Path)
    {
        var r = new StreamerRules();
        if (!FileAccess.FileExists(path) || Json.ParseString(FileAccess.GetFileAsString(path)).Obj is not Godot.Collections.Dictionary d) return r;
        string[] L(string k) => d.ContainsKey(k) ? d[k].AsGodotArray().Select(x => x.AsString()).ToArray() : Array.Empty<string>();
        r.Programs = L("programs");
        if (d.ContainsKey("hide_clauses")) r.HideClauses = new HashSet<string>(L("hide_clauses"));
        r.OnSay = L("on_say");
        r.OffSay = L("off_say");
        return r;
    }
}
