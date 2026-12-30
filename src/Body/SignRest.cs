using System;
using Godot;

namespace Lily.Body;

/// <summary>What a sign on the ground does once it has stood a while (on the settings sheet; both on at first): shrink, and how far,
/// and fade. Each sign has its own.</summary>
public sealed class SignRest
{
    const string File = "user://settings.cfg";

    /// <summary>The one she leaves when she goes on an expedition, and the travelling shop's.</summary>
    public static readonly SignRest Expedition = new("expedition"), Shop = new("shop");

    readonly string _section;
    SignRest(string section) => _section = section;

    public bool Shrink { get; private set; } = true;
    public bool Fade { get; private set; } = true;
    /// <summary>How big it is once it has shrunk, in percent of its full size.</summary>
    public int Percent { get; private set; } = 50;
    public const int MinPercent = 40, MaxPercent = 90;
    public bool Any => Shrink || Fade;

    /// <summary>The user changed something: a sign that is standing follows at once.</summary>
    public event Action? Changed;

    /// <summary>Reads the user's choice (when she starts).</summary>
    public static void LoadAll()
    {
        Expedition.Load();
        Shop.Load();
    }

    public void Load()
    {
        var cfg = new ConfigFile();
        var read = cfg.Load(File) == Error.Ok;
        Shrink = !read || (bool)cfg.GetValue(_section, "sign_shrink", true);
        Fade = !read || (bool)cfg.GetValue(_section, "sign_fade", true);
        Percent = read ? Math.Clamp((int)cfg.GetValue(_section, "sign_percent", 50), MinPercent, MaxPercent) : 50;
    }

    /// <summary>Takes effect at once and is remembered.</summary>
    public void Set(bool shrink, bool fade, int? percent = null)
    {
        (Shrink, Fade) = (shrink, fade);
        if (percent is { } p) Percent = Math.Clamp(p, MinPercent, MaxPercent);
        var cfg = new ConfigFile();
        cfg.Load(File);
        cfg.SetValue(_section, "sign_shrink", shrink);
        cfg.SetValue(_section, "sign_fade", fade);
        cfg.SetValue(_section, "sign_percent", Percent);
        cfg.Save(File);
        Changed?.Invoke();
    }
}
