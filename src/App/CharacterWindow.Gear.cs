using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Behavior;
using Lily.Body;

namespace Lily.App;

// The two halves of the Wardrobe, and its Gear half: her bow, its string, the four parts of her pickaxe and her wings. On the bow
// and the pickaxe the side view is her holding it with the picked parts; it moves if they do.
public partial class CharacterWindow
{
    public const string OutfitSection = "outfit", GearSection = "gear";
    readonly Dictionary<string, string> _lastPart = new() { [OutfitSection] = "head", [GearSection] = GearArt.BowSlot };

    /// <summary>The two tabs at the top of the Wardrobe, and the one showing.</summary>
    public Dictionary<string, Button> SectionTabs { get; } = new();
    public string Section => SectionOf(Part);

    /// <summary>Which half a slot belongs to. (Another thing she uses = its slot here.)</summary>
    static string SectionOf(string slot) => GearArt.IsSlot(slot) || slot == "wings" ? GearSection : OutfitSection;

    /// <summary>True for a piece of an outfit (an item or a cosmetic) that belongs to the half showing.</summary>
    bool InSection(string id) => SectionOf(_finds.CosmeticById(id) is { } c && c.Slot != Finds.ClothesSlot ? c.Slot : "") == Section;

    bool GearPart => GearArt.IsSlot(Part);

    /// <summary>Shows a half of the Wardrobe, on the part it was last on.</summary>
    public void ShowSection(string id) => ShowPart(_lastPart[id]);

    void AddSection(Container row, string id, string name)
    {
        var tab = SmallButton(name, () => ShowSection(id), 16);
        tab.CustomMinimumSize = new Vector2(U(96), U(30));
        row.AddChild(tab);
        SectionTabs[id] = tab;
    }

    Func<int, Texture2D>? _aim;
    readonly Dictionary<int, Texture2D> _aimShots = new();
    int _aimFrame, _aimFrames;
    Timer _aimClock = null!;

    /// <summary>The preview of her aiming is moving (for the self-test).</summary>
    public bool AimMoves { get; private set; }        // (not the timer's IsStopped: that is also true after a slow frame)

    void BuildAim()
    {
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
        _aimShots.Clear();
        if (GearArt.IsPick(Part))
        {
            string Of(string slot) => Shown(slot) ?? GearArt.Own(slot);
            var pick = GearArt.PutTogether(Of(GearArt.ShaftSlot), Of(GearArt.CoreSlot), Of(GearArt.LeftSlot), Of(GearArt.RightSlot));
            _aim = Wearer!.PickPreview(items, wings, halo, pick);
            Start(pick.Moves ? 24 : 1);
            return;
        }
        string bow = Shown(GearArt.BowSlot) ?? GearArt.OwnBow, strip = Shown(GearArt.StringSlot) ?? GearArt.OwnString;
        _aim = Wearer!.AimPreview(items, wings, halo, bow, strip);
        // (a string's six frames fit into a bow's twenty-four)
        Start(Math.Max(GearArt.Bows.GetValueOrDefault(bow)?.Frames ?? 1, GearArt.Strings.GetValueOrDefault(strip)?.Frames ?? 1));
    }

    void Start(int frames)
    {
        _aimFrames = frames;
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
