using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Behavior;
using Lily.Body;

namespace Lily.App;

// The things she earns, in the Wardrobe: a tab per kind (halo beside the body parts, wings and the rest on Gear), the ones she does not have greyed
// out, and under them what the picked one takes, 'Make it' and 'Save up for this'. Clicking one she has puts it in the outfit
// being changed, a slot of its own like any other piece. The button
// under a weapon to make, on the inventory page, saves too.
public partial class CharacterWindow
{
    static readonly Color Locked = new(0.42f, 0.4f, 0.5f, 0.75f);

    readonly List<string> _trying = new();

    /// <summary>
    /// The things she does not have that are shown on her to see: one to a place, kept while tabs and outfits are changed.
    /// </summary>
    public IReadOnlyList<string> Trying => _trying;

    /// <summary>The cosmetic picked on the tab showing ("" = none).</summary>
    public string Cosmetic { get; private set; } = "";
    /// <summary>The slots of the cosmetic tab showing (for the self-test).</summary>
    public Dictionary<string, Button> CosmeticSlots { get; } = new();
    public Button SaveButton { get; private set; } = null!;
    public Button MakeButton { get; private set; } = null!;
    public Button CosmeticSave { get; private set; } = null!;
    public string CosmeticText => _built && _cosDetail.Visible ? _cosAbout.GetParsedText() : "";

    VBoxContainer _cosDetail = null!;
    ScrollContainer _things = null!;
    RichTextLabel _cosAbout = null!;
    Label _cosSays = null!;
    string _cosState = "", _cosRefusal = "";

    bool CosmeticPart => _finds.Cosmetics.Any(c => c.Slot == Part);

    /// <summary>The piece of clothing picked that she has still to craft (null: none).</summary>
    string? TryingOn => !CosmeticPart && Cosmetic.Length > 0 && Her!.Locked(Cosmetic) && Clothes.Find(Cosmetic)?.Slots.Contains(Part) == true
        ? Cosmetic : null;

    static bool Overlaps(string worn, string other) =>
        Clothes.Find(worn) is { } a && Clothes.Find(other) is { } b && a.Slots.Any(b.Slots.Contains);

    /// <summary>True if the two cannot be on together: clothes in the same place, or two of a kind of cosmetic.</summary>
    bool Clashes(string one, string other) => Overlaps(one, other)
        || _finds.CosmeticById(one) is { } a && a.Slot != Finds.ClothesSlot && _finds.CosmeticById(other)?.Slot == a.Slot;

    /// <summary>True if this belongs on the tab showing.</summary>
    bool InPart(string id) => CosmeticPart ? _finds.CosmeticById(id)?.Slot == Part : Clothes.Find(id)?.Slots.Contains(Part) == true;

    /// <summary>Tries a thing on, or takes it off again if it is already tried.</summary>
    void ToggleTried(string id)
    {
        if (_trying.Remove(id)) { Cosmetic = ""; return; }
        _trying.RemoveAll(t => Clashes(t, id));
        _trying.Add(id);
        Cosmetic = id;
    }

    string SaveWords(string id) => _have.IsSaved(id) ? "Stop saving up" : "Save up for this";

    /// <summary>
    /// Marks a slot as something she is saving up for: a ribbon with a star over its top edge, on the left (a coin for 'seen
    /// in the shop' has the right corner). Drawn by lily_saving_mark.py; whole-number scale, so the pixels stay even.
    /// </summary>
    void MarkSaving(Button slot)
    {
        var ribbon = Picture(GD.Load<Texture2D>("res://assets/ui/saving_mark.png"));
        ribbon.Name = SavingMark;
        ribbon.Size = ribbon.Texture.GetSize() * Mathf.Max(1, Mathf.RoundToInt(2 * _u));
        ribbon.Position = new Vector2(U(5), 0);
        slot.AddChild(ribbon);
    }

    const string SavingMark = "SavingMark";
    /// <summary>True if a slot carries the ribbon (for the self-test).</summary>
    public static bool MarkedSaving(Button slot) => slot.HasNode(SavingMark);

    void ToggleSaved()
    {
        _have.SetSaved(Selected, !_have.IsSaved(Selected));
        Refresh();
        ShowRoll();
    }

    /// <summary>How tall the grid of things is, and how tall that many rows of it are (for the self-test).</summary>
    public float GridHeight => _things.Size.Y;
    public float GridRows(int rows) => rows * U(78) + (rows - 1) * U(6);

    /// <summary>The panel under the grid on a cosmetic tab, as tall as its words; its buttons sit on the name's row.</summary>
    void BuildCosmeticDetail(VBoxContainer page, HBoxContainer named)
    {
        _cosDetail = new VBoxContainer { Visible = false };
        _cosDetail.AddThemeConstantOverride("separation", U(4));
        page.AddChild(_cosDetail);
        _cosAbout = new RichTextLabel { BbcodeEnabled = true, FitContent = true };
        _cosAbout.AddThemeFontSizeOverride("normal_font_size", U(14));
        _cosAbout.AddThemeColorOverride("default_color", Ink);
        _cosDetail.AddChild(_cosAbout);
        _cosSays = Text("", 14, Gold);
        _cosDetail.AddChild(_cosSays);
        MakeButton = SmallButton("Make it", () =>
        {
            _cosRefusal = Her!.AskMake(Cosmetic) ?? "";
            FillWardrobe();
        });
        named.AddChild(MakeButton);
        CosmeticSave = SmallButton("", () => { _have.SetSaved(Cosmetic, !_have.IsSaved(Cosmetic)); FillWardrobe(); });
        named.AddChild(CosmeticSave);
    }

    /// <summary>Picks a cosmetic on the tab showing: one she has goes on, one she does not is shown on her to see.</summary>
    public void PickCosmetic(string id)
    {
        if (!_built || _finds.CosmeticById(id) is not { } item || item.Slot != Part) return;
        Change(() =>
        {
            _cosRefusal = "";
            if (_have.HasPerk(id))
            {
                _trying.RemoveAll(InPart);
                Cosmetic = id;
                Her!.SetOutfitPiece(Editing, Part, id);
            }
            else ToggleTried(id);
        });
    }

    /// <summary>What a slot's cosmetic is shown as in the preview: the one picked (hers or not), else the outfit's.</summary>
    string? Shown(string slot) => _trying.FirstOrDefault(t => _finds.CosmeticById(t)?.Slot == slot)
        ?? (Part == slot && Cosmetic.Length > 0 ? Cosmetic : GearArt.IsSlot(slot) ? Her!.OutfitGear(Editing, slot) : Her!.OutfitCosmetic(Editing, slot));

    string CosmeticState() => string.Join(",", _finds.Cosmetics.Select(c =>
        $"{_have.HasPerk(c.Id)}{_have.PerkOn(c.Id)}{_have.IsSaved(c.Id)}{string.Join("/", c.Recipe?.Keys.Select(_have.Count) ?? Enumerable.Empty<int>())}"));

    /// <summary>Redraws the wardrobe when something about the cosmetics has changed by itself (she made one, she found a thing).</summary>
    void FollowCosmetics()
    {
        if (_built && Page == WardrobePage && CosmeticState() != _cosState) FillWardrobe();
    }

    /// <summary>The grid and the panel of a cosmetic tab.</summary>
    void FillCosmetics()
    {
        // she always has a bow and a string: the main outfit has at least her first ones, and the others go along with it
        var ofMain = GearPart && Editing == Brain.MainId(Her!.MainOutfit);
        var worn = (ofMain ? Her!.OutfitGear(Editing, Part) : Her!.OutfitCosmetic(Editing, Part)) is { } on ? _finds.CosmeticById(on) : null;
        var none = GearPart ? "Same as main outfit" : "Nothing";
        if (!ofMain) CosmeticSlot("", none, null, Cosmetic.Length == 0 && worn == null && !_trying.Any(InPart), worn == null, true, false).Pressed += () => Change(() =>
        {
            Her!.SetOutfitPiece(Editing, Part, Outfits.Nothing);
            _trying.RemoveAll(InPart);
            Cosmetic = "";
            _cosRefusal = "";
        });
        foreach (var item in _finds.Cosmetics.Where(c => c.Slot == Part))
        {
            var id = item.Id;
            var button = CosmeticSlot(id, item.Name, Brain.CosmeticArt(id), Cosmetic == id || _trying.Contains(id), worn?.Id == id, _have.HasPerk(id), _have.IsSaved(id));
            button.Pressed += () => PickCosmetic(id);
        }
        var picked = _finds.CosmeticById(Cosmetic) ?? worn;
        _pieceName.Text = picked == null ? none : $"{picked.Name}   " + (_have.HasPerk(picked.Id) ? (picked == worn ? "(in this outfit)" : "(hers)")
            : picked.Recipe == null ? $"({picked.How})" : _have.IsSaved(picked.Id) ? "(saving up)" : "(to be made)");
        FillCraft(picked, picked != null && _have.HasPerk(picked.Id), null);
    }

    /// <summary>The panel under the grid: what the picked thing is, what it takes, and its buttons.</summary>
    void FillCraft(Finds.Cosmetic? picked, bool owned, string? heading)
    {
        if (heading != null) _pieceName.Text = $"{picked!.Name}   {(_have.IsSaved(picked.Id) ? "(saving up)" : heading)}";
        var lines = new List<string>();
        if (picked != null) lines.Add(picked.About);
        if (picked is { Recipe: { } recipe } && !owned)
            lines.Add("to make it: " + string.Join(",  ", recipe.Select(r =>
            {
                var got = Math.Min(_have.Count(r.Key), r.Value + 1);
                return $"[color={Hex(got > r.Value ? Enough : Lacking)}]{_finds.ById(r.Key)?.Name ?? r.Key} {got}/{r.Value + 1}[/color]";
            })) + $"   [color={Hex(Faint)}](she keeps one of each)[/color]");
        _cosAbout.Text = string.Join("\n", lines);
        _cosSays.Text = _cosRefusal;
        _cosSays.Visible = _cosRefusal.Length > 0;
        var craft = picked is { Recipe: not null } && !owned;
        MakeButton.Visible = CosmeticSave.Visible = craft;
        if (!craft) return;
        MakeButton.Disabled = _finds.CraftMissing(picked!, _have).Count > 0;
        CosmeticSave.Text = SaveWords(picked!.Id);
    }

    Button CosmeticSlot(string id, string name, Texture2D? picture, bool picked, bool worn, bool owned, bool saving)
    {
        var button = new Button { CustomMinimumSize = new Vector2(U(78), U(78)), TooltipText = name };
        var edge = picked ? Ink : worn ? Enough : saving ? Gold : owned ? Empty.Lightened(0.15f) : Empty;
        Plain(button, Box(owned ? Slot : Empty, edge, picked ? 3 : 2, 4), Box(Slot.Lightened(0.1f), picked ? Ink : Gold, picked ? 3 : 2, 4));
        if (picture != null)
        {
            var icon = Picture(picture);
            icon.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect, Control.LayoutPresetMode.Minsize, U(6));
            if (picture.GetWidth() > U(66)) icon.TextureFilter = CanvasItem.TextureFilterEnum.Linear;      // (a long bow is made smaller: no lost pixels)
            if (!owned) icon.Modulate = Locked;
            button.AddChild(icon);
        }
        else
        {
            var words = Text(name, 11, Faint, HorizontalAlignment.Center);
            words.AutowrapMode = TextServer.AutowrapMode.WordSmart;
            words.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect, Control.LayoutPresetMode.Minsize, U(4));
            button.AddChild(words);
        }
        if (saving && !owned) MarkSaving(button);
        _pieces.AddChild(button);
        if (id.Length > 0) CosmeticSlots[id] = button;
        return button;
    }
}
