using System;
using Godot;

namespace Lily.Body;

/// <summary>What her expedition sign does once it has stood a while (on the settings sheet; both on at first): shrink, and how far, and fade.</summary>
public static class SignRest
{
    const string File = "user://settings.cfg", Section = "expedition";

    public static bool Shrink { get; private set; } = true;
    public static bool Fade { get; private set; } = true;
    /// <summary>How big it is once it has shrunk, in percent of its full size.</summary>
    public static int Percent { get; private set; } = 50;
    public const int MinPercent = 40, MaxPercent = 90;
    public static bool Any => Shrink || Fade;

    /// <summary>The user changed something: a sign that is standing follows at once.</summary>
    public static event Action? Changed;

    /// <summary>Reads the user's choice (when she starts).</summary>
    public static void Load()
    {
        var cfg = new ConfigFile();
        var read = cfg.Load(File) == Error.Ok;
        Shrink = !read || (bool)cfg.GetValue(Section, "sign_shrink", true);
        Fade = !read || (bool)cfg.GetValue(Section, "sign_fade", true);
        Percent = read ? Math.Clamp((int)cfg.GetValue(Section, "sign_percent", 50), MinPercent, MaxPercent) : 50;
    }

    /// <summary>Takes effect at once and is remembered.</summary>
    public static void Set(bool shrink, bool fade, int? percent = null)
    {
        (Shrink, Fade) = (shrink, fade);
        if (percent is { } p) Percent = Math.Clamp(p, MinPercent, MaxPercent);
        var cfg = new ConfigFile();
        cfg.Load(File);
        cfg.SetValue(Section, "sign_shrink", shrink);
        cfg.SetValue(Section, "sign_fade", fade);
        cfg.SetValue(Section, "sign_percent", Percent);
        cfg.Save(File);
        Changed?.Invoke();
    }
}
