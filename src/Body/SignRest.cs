using System;
using Godot;

namespace Lily.Body;

/// <summary>What her expedition sign does once it has stood a while (two ticks on the settings sheet, both on at first): shrink, fade, both or neither.</summary>
public static class SignRest
{
    const string File = "user://settings.cfg", Section = "expedition";

    public static bool Shrink { get; private set; } = true;
    public static bool Fade { get; private set; } = true;
    public static bool Any => Shrink || Fade;

    /// <summary>The user changed a tick: a sign that is standing follows at once.</summary>
    public static event Action? Changed;

    /// <summary>Reads the user's choice (when she starts).</summary>
    public static void Load()
    {
        var cfg = new ConfigFile();
        var read = cfg.Load(File) == Error.Ok;
        Shrink = !read || (bool)cfg.GetValue(Section, "sign_shrink", true);
        Fade = !read || (bool)cfg.GetValue(Section, "sign_fade", true);
    }

    /// <summary>Takes effect at once and is remembered.</summary>
    public static void Set(bool shrink, bool fade)
    {
        (Shrink, Fade) = (shrink, fade);
        var cfg = new ConfigFile();
        cfg.Load(File);
        cfg.SetValue(Section, "sign_shrink", shrink);
        cfg.SetValue(Section, "sign_fade", fade);
        cfg.Save(File);
        Changed?.Invoke();
    }
}
