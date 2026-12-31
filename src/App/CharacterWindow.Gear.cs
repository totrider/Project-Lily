using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Behavior;
using Lily.Body;

namespace Lily.App;

// The two halves of the Wardrobe, and its Gear half: her bow, its string, the parts of her pickaxe, her claw line and her fishing rod, and her
// wings. On all but the wings the side view is her holding it with the picked parts; it moves if they do.
public partial class CharacterWindow
{
    public const string OutfitSection = "outfit", GearSection = "gear";
    readonly Dictionary<string, string> _lastPart = new() { [OutfitSection] = "head", [GearSection] = GearArt.BowSlot };

    /// <summary>Her gear: the things she uses, each with the parts it is made of. A tab per thing; only the parts of the one picked show under it.</summary>
    sealed record GearThing(string Id, string Name, (string Slot, string Name)[] Parts);
    static readonly GearThing[] GearThings =
    {
        new("bow", "Bow", new[] { (GearArt.BowSlot, "Frame"), (GearArt.StringSlot, "String") }),
        new("pickaxe", "Pickaxe", new[] { (GearArt.ShaftSlot, "Shaft"), (GearArt.CoreSlot, "Core"), (GearArt.LeftSlot, "Left pick"), (GearArt.RightSlot, "Right pick") }),
        new("claw", "Claw line", new[] { (GearArt.HandleSlot, "Handle"), (GearArt.BarrelSlot, "Barrel"), (GearArt.HookSlot, "Hook"), (GearArt.CordSlot, "Cord") }),
        new("rod", "Fishing rod", new[] { (GearArt.RodSlot, "Rod"), (GearArt.LineSlot, "Line"), (GearArt.BobberSlot, "Bobber") }),
        new("wings", "Wings", new[] { ("wings", "Wings") }),
    };
    readonly Dictionary<string, string> _lastOfThing = new();
    Control _partRow = null!;

    /// <summary>The tabs of the Gear half, by the thing's id, and the thing showing ("" among the clothes).</summary>
    public Dictionary<string, Button> ThingTabs { get; } = new();
    public string Thing => ThingOf(Part)?.Id ?? "";
    static GearThing? ThingOf(string slot) => GearThings.FirstOrDefault(t => t.Parts.Any(p => p.Slot == slot));

    /// <summary>Shows a thing of her gear, on the part it was last on.</summary>
    public void ShowThing(string id) => ShowPart(_lastOfThing.GetValueOrDefault(id) ?? GearThings.First(t => t.Id == id).Parts[0].Slot);

    void AddThings(Container things, Container parts)
    {
        _partRow = parts;
        foreach (var thing in GearThings)
        {
            var made = thing.Parts.Where(p => _finds.Cosmetics.Any(c => c.Slot == p.Slot)).ToList();
            if (made.Count == 0) continue;
            var tab = SmallButton(thing.Name, () => ShowThing(thing.Id));
            things.AddChild(tab);
            ThingTabs[thing.Id] = tab;
            foreach (var (slot, name) in made) AddPartTab(parts, slot, name);
        }
    }

    void AddPartTab(Container row, string slot, string name)
    {
        var tab = SmallButton(name, () => ShowPart(slot), 14);
        row.AddChild(tab);
        PartTabs[slot] = tab;
    }

    /// <summary>Which tabs show, and which are lit. A thing of one part (her wings) needs no row of parts.</summary>
    void MarkTabs()
    {
        var thing = ThingOf(Part);
        foreach (var (id, tab) in SectionTabs) MarkTab(tab, id == Section);
        foreach (var (id, tab) in ThingTabs) { MarkTab(tab, id == thing?.Id); tab.Visible = thing != null; }
        foreach (var (id, tab) in PartTabs) { MarkTab(tab, id == Part); tab.Visible = ThingOf(id) == thing; }
        _partRow.Visible = thing is { Parts.Length: > 1 };
    }

    /// <summary>The two tabs at the top of the Wardrobe, and the one showing.</summary>
    public Dictionary<string, Button> SectionTabs { get; } = new();
    public string Section => SectionOf(Part);

    /// <summary>Which half a slot belongs to. (Another thing she uses = a row in GearThings.)</summary>
    static string SectionOf(string slot) => ThingOf(slot) != null ? GearSection : OutfitSection;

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
        string Of(string slot) => Shown(slot) ?? GearArt.Own(slot);
        if (GearArt.IsClaw(Part))
        {
            _aim = Wearer!.ClawPreview(items, wings, halo, GearArt.Rigged(Of(GearArt.HandleSlot), Of(GearArt.BarrelSlot), Of(GearArt.HookSlot), Of(GearArt.CordSlot)));
            Start(BowRig.PreviewFrames);
            return;
        }
        if (GearArt.IsRod(Part))
        {
            var tackle = GearArt.Tackled(Of(GearArt.RodSlot), Of(GearArt.LineSlot), Of(GearArt.BobberSlot));
            _aim = Wearer!.RodPreview(items, wings, halo, tackle);
            Start(24);
            return;
        }
        if (GearArt.IsPick(Part))
        {
            var pick = GearArt.PutTogether(Of(GearArt.ShaftSlot), Of(GearArt.CoreSlot), Of(GearArt.LeftSlot), Of(GearArt.RightSlot));
            _aim = Wearer!.PickPreview(items, wings, halo, pick);
            Start(pick.Moves ? 24 : 1);
            return;
        }
        string bow = Of(GearArt.BowSlot), strip = Of(GearArt.StringSlot);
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
