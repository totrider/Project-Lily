using System;
using Godot;

namespace Lily.Body;

/// <summary>
/// Performance mode (the settings sheet's tick; off unless the user turns it on): the effects made of many small bits (confetti,
/// splashes, sparkles, dust) are made of fewer. Only the look is thinned: what she does, hits and finds stays the same, and so
/// do things that are counted, like coins. An effect asks <see cref="Few"/> how many bits to make, or <see cref="Every"/> how far
/// apart to leave them.
/// </summary>
public static class Effects
{
    const string File = "user://settings.cfg", Section = "display", Key = "performance";
    const float Share = 0.4f;

    /// <summary>True in performance mode.</summary>
    public static bool Light { get; set; }

    public static int Few(int count) => Light && count > 0 ? Math.Max(1, Mathf.CeilToInt(count * Share)) : count;
    public static float Every(float distance) => Light ? distance / Share : distance;

    /// <summary>Reads the user's choice (when she starts).</summary>
    public static void Load()
    {
        var cfg = new ConfigFile();
        Light = cfg.Load(File) == Error.Ok && (bool)cfg.GetValue(Section, Key, false);
    }

    /// <summary>Turns it on or off, from the next effect on, and remembers it.</summary>
    public static void Set(bool on)
    {
        Light = on;
        var cfg = new ConfigFile();
        cfg.Load(File);
        cfg.SetValue(Section, Key, on);
        cfg.Save(File);
    }
}
