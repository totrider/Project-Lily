using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Behavior;
using Lily.Body;

namespace Lily.App;

// The Cosmetics page: everything she can earn, the ones she does not have greyed out, and a panel about the one picked with
// what it takes, 'Make it', 'Save up for this' and 'Wear'. The button under a weapon to make, on the inventory page, saves too.
public partial class CharacterWindow
{
    static readonly Color Locked = new(0.42f, 0.4f, 0.5f, 0.75f);

    /// <summary>The cosmetic picked (its id).</summary>
    public string Cosmetic { get; private set; } = "";
    public Dictionary<string, Button> CosmeticSlots { get; } = new();
    public Button SaveButton { get; private set; } = null!;
    public Button MakeButton { get; private set; } = null!;
    public Button CosmeticSave { get; private set; } = null!;
    public Button CosmeticWear { get; private set; } = null!;
    public string CosmeticText => _built ? _cosAbout.GetParsedText() : "";

    Label _cosName = null!, _cosKind = null!, _cosSays = null!;
    RichTextLabel _cosAbout = null!;
    TextureRect _cosBig = null!;
    string _cosState = "", _cosRefusal = "";

    string SaveWords(string id) => _have.IsSaved(id) ? "Stop saving up" : "Save up for this";

    void ToggleSaved()
    {
        _have.SetSaved(Selected, !_have.IsSaved(Selected));
        Refresh();
        ShowRoll();
    }

    void BuildCosmetics(VBoxContainer page)
    {
        var heading = Text("Things to earn. Saving up for one keeps her from using what it needs.", 13, Faint);
        heading.AutowrapMode = TextServer.AutowrapMode.WordSmart;
        page.AddChild(heading);
        var grid = new GridContainer { Columns = 6 };
        grid.AddThemeConstantOverride("h_separation", U(6));
        grid.AddThemeConstantOverride("v_separation", U(6));
        page.AddChild(grid);
        foreach (var item in _finds.Cosmetics)
        {
            var id = item.Id;
            var slot = new Button { CustomMinimumSize = new Vector2(U(92), U(92)), TooltipText = item.Name };
            var icon = Picture(Brain.CosmeticArt(id));
            icon.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect, Control.LayoutPresetMode.Minsize, U(6));
            slot.AddChild(icon);
            slot.Pressed += () => PickCosmetic(id);
            grid.AddChild(slot);
            CosmeticSlots[id] = slot;
        }

        var detail = new PanelContainer { SizeFlagsVertical = Control.SizeFlags.ExpandFill };
        detail.AddThemeStyleboxOverride("panel", Box(Panel, Gold, 1, 10));
        page.AddChild(detail);
        var words = new VBoxContainer();
        words.AddThemeConstantOverride("separation", U(4));
        detail.AddChild(words);
        _cosBig = Picture(null);
        _cosBig.CustomMinimumSize = new Vector2(0, U(210));
        words.AddChild(_cosBig);
        _cosName = Text("", 20, Ink, HorizontalAlignment.Center);
        words.AddChild(_cosName);
        _cosKind = Text("", 13, Faint, HorizontalAlignment.Center);
        words.AddChild(_cosKind);
        _cosAbout = new RichTextLabel { BbcodeEnabled = true, SizeFlagsVertical = Control.SizeFlags.ExpandFill };
        _cosAbout.AddThemeFontSizeOverride("normal_font_size", U(14));
        _cosAbout.AddThemeColorOverride("default_color", Ink);
        words.AddChild(_cosAbout);
        _cosSays = Text("", 14, Gold, HorizontalAlignment.Center);
        words.AddChild(_cosSays);
        var buttons = new HBoxContainer { Alignment = BoxContainer.AlignmentMode.Center };
        buttons.AddThemeConstantOverride("separation", U(8));
        words.AddChild(buttons);
        MakeButton = SmallButton("Make it", () =>
        {
            _cosRefusal = Her!.AskMake(Cosmetic) ?? "";
            _cosState = "";
            FillCosmetics();
        });
        buttons.AddChild(MakeButton);
        CosmeticSave = SmallButton("", () => { _have.SetSaved(Cosmetic, !_have.IsSaved(Cosmetic)); _cosState = ""; FillCosmetics(); });
        buttons.AddChild(CosmeticSave);
        CosmeticWear = SmallButton("", () => { Her!.SetCosmetic(Cosmetic, !_have.PerkOn(Cosmetic)); _cosState = ""; FillCosmetics(); });
        buttons.AddChild(CosmeticWear);
        Cosmetic = _finds.Cosmetics.FirstOrDefault()?.Id ?? "";
    }

    public void PickCosmetic(string id)
    {
        if (!_built || !CosmeticSlots.ContainsKey(id)) return;
        Cosmetic = id;
        _cosRefusal = "";
        _cosState = "";
        FillCosmetics();
    }

    /// <summary>Brings the Cosmetics page up to date (only redrawn when something it shows has changed).</summary>
    public void FillCosmetics()
    {
        if (!_built || Her == null || Page != CosmeticsPage || _finds.CosmeticById(Cosmetic) is not { } item) return;
        var state = string.Join(",", _finds.Cosmetics.Select(c => $"{_have.HasPerk(c.Id)}{_have.PerkOn(c.Id)}{_have.IsSaved(c.Id)}"))
            + Cosmetic + _cosRefusal + string.Join(",", item.Recipe?.Keys.Select(_have.Count) ?? Enumerable.Empty<int>());
        if (state == _cosState) return;
        _cosState = state;
        foreach (var (id, slot) in CosmeticSlots)
        {
            var has = _have.HasPerk(id);
            var picked = id == Cosmetic;
            var edge = picked ? Ink : _have.PerkOn(id) ? Enough : _have.IsSaved(id) ? Gold : has ? Slot : Empty.Lightened(0.15f);
            Plain(slot, Box(has ? Slot : Empty, edge, picked ? 3 : 2, 4), Box(Slot.Lightened(0.1f), picked ? Ink : Gold, picked ? 3 : 2, 4));
            slot.GetChild<CanvasItem>(0).Modulate = has ? Colors.White : Locked;
        }
        var owned = _have.HasPerk(item.Id);
        var rarity = _finds.Rarities[Math.Min(item.Rarity, _finds.Rarities.Count - 1)];
        _cosBig.Texture = Brain.CosmeticArt(item.Id);
        _cosBig.Modulate = owned ? Colors.White : Locked;
        _cosName.Text = item.Name;
        _cosName.AddThemeColorOverride("font_color", rarity.Colour);
        _cosKind.Text = $"{rarity.Id}   " + (owned ? _have.PerkOn(item.Id) ? "she is wearing it" : "hers"
            : item.Recipe == null ? item.How : _have.IsSaved(item.Id) ? "saving up" : "to be made");
        var lines = new List<string> { item.About };
        if (!owned && item.Recipe is { } recipe)
            lines.Add("to make it: " + string.Join(",  ", recipe.Select(r =>
            {
                var got = Math.Min(_have.Count(r.Key), r.Value + 1);
                return $"[color={Hex(got > r.Value ? Enough : Lacking)}]{_finds.ById(r.Key)?.Name ?? r.Key} {got}/{r.Value + 1}[/color]";
            })) + $"\n[color={Hex(Faint)}](she keeps one of each)[/color]");
        _cosAbout.Text = string.Join("\n\n", lines);
        _cosSays.Text = _cosRefusal;
        var craft = !owned && item.Recipe != null;
        MakeButton.Visible = CosmeticSave.Visible = craft;
        MakeButton.Disabled = craft && _finds.CraftMissing(item, _have).Count > 0;
        CosmeticSave.Text = SaveWords(item.Id);
        CosmeticWear.Visible = owned;
        CosmeticWear.Text = _have.PerkOn(item.Id) ? "Take it off" : "Wear it";
    }
}
