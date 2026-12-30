using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Behavior;
using Lily.Body;

namespace Lily.App;

// The Gear tab of the Wardrobe: one tab for what she uses, with a button per part of it (her bow, its string) in front of the
// picked thing's name. While it shows, the side view is her aiming with the picked parts; it moves if they do.
public partial class CharacterWindow
{
    public const string GearTab = "gear";
    string _gearPart = GearArt.BowSlot;

    /// <summary>The buttons for the parts of her gear, by slot (seen only on the Gear tab).</summary>
    public Dictionary<string, Button> GearTabs { get; } = new();
    bool GearPart => GearArt.IsSlot(Part);

    Func<int, Texture2D>? _aim;
    readonly Dictionary<int, Texture2D> _aimShots = new();
    int _aimFrame, _aimFrames;
    Timer _aimClock = null!;

    /// <summary>The preview of her aiming is moving (for the self-test).</summary>
    public bool AimMoves { get; private set; }        // (not the timer's IsStopped: that is also true after a slow frame)

    void AddGearTab(Container tabs)
    {
        if (!_finds.Cosmetics.Any(c => GearArt.IsSlot(c.Slot))) return;
        var tab = SmallButton("Gear", () => ShowPart(GearTab), 14);
        tabs.AddChild(tab);
        PartTabs[GearTab] = tab;
    }

    void BuildGearRow(Container named)
    {
        foreach (var (slot, name) in new[] { (GearArt.BowSlot, "Bow"), (GearArt.StringSlot, "String") })
        {
            if (!_finds.Cosmetics.Any(c => c.Slot == slot)) continue;
            var tab = SmallButton(name, () => ShowPart(slot), 14);
            tab.Visible = false;
            named.AddChild(tab);
            GearTabs[slot] = tab;
        }
        _aimClock = new Timer { WaitTime = GearArt.FrameSeconds };
        AddChild(_aimClock);
        _aimClock.Timeout += () =>
        {
            if (!Visible || Page != WardrobePage || Effects.Light) { RunAim(false); return; }
            _aimFrame = (_aimFrame + 1) % _aimFrames;
            ShowAimFrame();
        };
    }

    void MarkTab(Button tab, bool on) => Plain(tab, Box(on ? Slot : Panel, on ? Gold : Panel, 2, 4), Box(Slot, Gold, 2, 4));

    void ShowAim(IEnumerable<string> items, string? wings, bool halo)
    {
        string bow = Shown(GearArt.BowSlot) ?? GearArt.OwnBow, strip = Shown(GearArt.StringSlot) ?? GearArt.OwnString;
        _aim = Wearer!.AimPreview(items, wings, halo, bow, strip);
        _aimShots.Clear();
        // (a string's six frames fit into a bow's twenty-four)
        _aimFrames = Math.Max(GearArt.Bows.GetValueOrDefault(bow)?.Frames ?? 1, GearArt.Strings.GetValueOrDefault(strip)?.Frames ?? 1);
        _aimFrame = Effects.Light ? 0 : _aimFrame % _aimFrames;
        ShowAimFrame();
        RunAim(_aimFrames > 1 && !Effects.Light && Visible);
    }

    void RunAim(bool on)
    {
        if (AimMoves == on) return;
        AimMoves = on;
        if (on) _aimClock.Start(); else _aimClock.Stop();
    }

    void ShowAimFrame()
    {
        if (_aim == null) return;
        if (!_aimShots.TryGetValue(_aimFrame, out var shot)) _aimShots[_aimFrame] = shot = _aim(_aimFrame);
        _sidePreview.Texture = shot;
    }

    void StopAim()
    {
        RunAim(false);
        _aim = null;
        _aimShots.Clear();
    }
}
