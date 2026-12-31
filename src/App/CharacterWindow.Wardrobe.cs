using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Behavior;
using Lily.Body;

namespace Lily.App;

// The Wardrobe page: on the left her own three outfits and the seasonal and event ones, on the right the one being changed as
// she would stand in it, and under them a tab per body part with a picture of each thing that goes there. Two tabs at the top
// keep what she puts on (Outfit) apart from what she uses (Gear: her bow, its string, her wings); both belong to the outfit.
public partial class CharacterWindow
{
    Collection Have => Her!.Collection;

    /// <summary>Her sprite: draws the previews. Set before the window is first opened (null: no wardrobe page).</summary>
    public BodySprite? Wearer { get; set; }

    /// <summary>The outfit being changed ("main1"... or an outfit of the rules) and the body part showing.</summary>
    public string Editing { get; private set; } = "";
    public string Part { get; private set; } = "head";

    // for the self-test
    public Dictionary<string, Button> OutfitButtons { get; } = new();
    public Dictionary<string, Button> PartTabs { get; } = new();
    public List<(string Value, Button Button)> Pieces { get; } = new();
    public CheckBox AutoTick { get; private set; } = null!;
    public CheckBox MayTick { get; private set; } = null!;
    public Button WearButton { get; private set; } = null!;
    public Button ResetButton { get; private set; } = null!;
    public Texture2D? PreviewPicture => _preview?.Texture;
    public Texture2D? SidePreviewPicture => _sidePreview?.Texture;
    public Button ClearTryButton { get; private set; } = null!;

    TextureRect _preview = null!, _sidePreview = null!;
    Label _outfitName = null!, _outfitWhen = null!, _pieceName = null!;
    GridContainer _pieces = null!;
    readonly Dictionary<string, Texture2D?> _itemPictures = new();

    Button SmallButton(string text, Action pressed, int size = 15)
    {
        var button = new Button { Text = text, CustomMinimumSize = new Vector2(0, U(30)) };
        button.AddThemeFontSizeOverride("font_size", U(size));
        Plain(button, Box(Slot, Gold, 1, 4), Box(Slot.Lightened(0.1f), Gold, 2, 4));
        button.Pressed += pressed;
        return button;
    }

    CheckBox Tick(string text, Action<bool> toggled)
    {
        var tick = new CheckBox { Text = text, FocusMode = Control.FocusModeEnum.None };
        tick.AddThemeFontSizeOverride("font_size", U(14));
        tick.AddThemeColorOverride("font_color", Ink);
        tick.Toggled += on => toggled(on);
        return tick;
    }

    void BuildWardrobe(VBoxContainer page)
    {
        var her = Her!;
        AutoTick = Tick("She dresses for holidays and the weather by herself", on =>
        {
            her.SetOutfitChoice(on ? Outfits.Auto : Outfits.Own);
        });
        var head = new HBoxContainer();
        head.AddThemeConstantOverride("separation", U(8));
        page.AddChild(head);
        AddSection(head, OutfitSection, "Outfit");
        AddSection(head, GearSection, "Gear");
        head.AddChild(AutoTick);

        var top = new HBoxContainer { CustomMinimumSize = new Vector2(0, U(270)) };
        top.AddThemeConstantOverride("separation", U(8));
        page.AddChild(top);

        var scroll = new ScrollContainer { CustomMinimumSize = new Vector2(U(190), 0), HorizontalScrollMode = ScrollContainer.ScrollMode.Disabled };
        top.AddChild(scroll);
        var list = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        list.AddThemeConstantOverride("separation", U(3));
        scroll.AddChild(list);
        void Entry(string id)
        {
            var button = new Button { CustomMinimumSize = new Vector2(0, U(28)), Alignment = HorizontalAlignment.Left, ClipText = true };
            button.AddThemeFontSizeOverride("font_size", U(14));
            button.Pressed += () => Edit(id);
            list.AddChild(button);
            OutfitButtons[id] = button;
        }
        list.AddChild(Text("Her outfits", 14, Faint));
        for (var i = 0; i < Brain.MainSets; i++) Entry(Brain.MainId(i));
        list.AddChild(Text("Seasons and events", 14, Faint));
        foreach (var outfit in her.Wardrobe!.All) Entry(outfit.Id);

        var shown = new PanelContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        shown.AddThemeStyleboxOverride("panel", Box(Panel, Gold, 1, 8));
        top.AddChild(shown);
        var right = new VBoxContainer();
        right.AddThemeConstantOverride("separation", U(4));
        shown.AddChild(right);
        _outfitName = Text("", 19, Gold, HorizontalAlignment.Center);
        right.AddChild(_outfitName);
        _outfitWhen = Text("", 13, Faint, HorizontalAlignment.Center);
        right.AddChild(_outfitWhen);
        var views = new HBoxContainer { SizeFlagsVertical = Control.SizeFlags.ExpandFill };
        right.AddChild(views);
        _preview = Picture(null);
        _sidePreview = Picture(null);
        foreach (var view in new[] { _preview, _sidePreview })
        {
            view.SizeFlagsHorizontal = Control.SizeFlags.ExpandFill;
            view.SizeFlagsVertical = Control.SizeFlags.ExpandFill;
            views.AddChild(view);
        }
        MayTick = Tick("she may wear it by herself", on => her.SetOutfitAllowed(Editing, on));
        MayTick.SizeFlagsHorizontal = Control.SizeFlags.ShrinkCenter;
        right.AddChild(MayTick);
        var buttons = new HBoxContainer { Alignment = BoxContainer.AlignmentMode.Center };
        buttons.AddThemeConstantOverride("separation", U(8));
        right.AddChild(buttons);
        WearButton = SmallButton("", Wear);
        buttons.AddChild(WearButton);
        ResetButton = SmallButton("", () => Change(() => her.ResetOutfit(Editing, InSection)));
        buttons.AddChild(ResetButton);
        ClearTryButton = SmallButton("", () => Change(() => { _trying.Clear(); Cosmetic = ""; _cosRefusal = ""; }));
        buttons.AddChild(ClearTryButton);
        UndoButton = SmallButton("Undo", Undo);
        buttons.AddChild(UndoButton);

        var tabs = new HFlowContainer();
        tabs.AddThemeConstantOverride("h_separation", U(3));
        tabs.AddThemeConstantOverride("v_separation", U(3));
        page.AddChild(tabs);
        foreach (var slot in Clothes.Slots)
        {
            if (!Clothes.Items.Any(i => i.Slots.Contains(slot.Id) && !Clothes.IsOwn(i.Id) && Clothes.Installed(i.Id))) continue;
            AddPartTab(tabs, slot.Id, slot.Name);
        }
        if (_finds.Cosmetics.Any(c => c.Slot == "halo")) AddPartTab(tabs, "halo", "Halo");
        var parts = new HBoxContainer();
        parts.AddThemeConstantOverride("separation", U(3));
        page.AddChild(parts);
        AddThings(tabs, parts);
        // the name and the crafting buttons share a row, so the panel below leaves the things their room
        var named = new HBoxContainer { CustomMinimumSize = new Vector2(0, U(30)) };
        named.AddThemeConstantOverride("separation", U(8));
        page.AddChild(named);
        BuildAim();
        _pieceName = Text("", 15, Ink);
        _pieceName.SizeFlagsHorizontal = Control.SizeFlags.ExpandFill;
        _pieceName.ClipText = true;
        named.AddChild(_pieceName);
        var things = new ScrollContainer { SizeFlagsVertical = Control.SizeFlags.ExpandFill, HorizontalScrollMode = ScrollContainer.ScrollMode.Disabled };
        page.AddChild(things);
        _pieces = new GridContainer { Columns = Columns, SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        _pieces.AddThemeConstantOverride("h_separation", U(6));
        _pieces.AddThemeConstantOverride("v_separation", U(6));
        things.AddChild(_pieces);
        _things = things;
        BuildDyes(page);
        BuildCosmeticDetail(page, named);

        Editing = Brain.MainId(her.MainOutfit);
        her.OutfitChoiceChanged += FillWardrobe;
        TreeExiting += () => her.OutfitChoiceChanged -= FillWardrobe;
    }

    static bool IsMainId(string id) => id.StartsWith("main");

    string OutfitTitle(string id) => IsMainId(id) ? $"Outfit {id[4..]}" : Her!.Wardrobe!.Find(id)?.Name ?? id;

    /// <summary>Shows an outfit to change.</summary>
    public void Edit(string id)
    {
        if (!_built || !OutfitButtons.ContainsKey(id)) return;
        Editing = id;
        FillWardrobe();
    }

    public void ShowPart(string id)
    {
        if (!_built || !PartTabs.ContainsKey(id)) return;
        Part = id;
        _lastPart[Section] = id;
        if (Thing.Length > 0) _lastOfThing[Thing] = id;
        Cosmetic = _trying.FirstOrDefault(InPart) ?? "";
        _cosRefusal = "";
        FillWardrobe();
    }

    /// <summary>The button under the preview: makes one of her own the main outfit, or puts an event's on (and off again).</summary>
    void Wear()
    {
        var her = Her!;
        if (IsMainId(Editing)) her.SetMainOutfit(int.Parse(Editing[4..]) - 1);
        else her.SetOutfitChoice(her.OutfitChoice == Editing ? Outfits.Auto : Editing);
        FillWardrobe();
    }

    void FillWardrobe()
    {
        if (!_built || Her?.Wardrobe is not { } wardrobe || Wearer == null || Page != WardrobePage) return;
        var her = Her;
        var main = Brain.MainId(her.MainOutfit);
        AutoTick.SetPressedNoSignal(her.OutfitChoice != Outfits.Own);
        foreach (var (id, button) in OutfitButtons)
        {
            var mark = id == main ? "  (main)" : her.OutfitChoice == id ? "  (on)" : her.OutfitEdited(id) ? "  *" : "";
            button.Text = OutfitTitle(id) + mark;
            var allowed = IsMainId(id) || her.OutfitAllowed(id);
            button.Modulate = allowed ? Colors.White : new Color(1, 1, 1, 0.5f);
            Plain(button, Box(id == Editing ? Slot : Panel, id == Editing ? Gold : Panel, 2, 4), Box(Slot, Gold, 2, 4));
        }

        var items = her.OutfitItems(Editing);
        var mine = IsMainId(Editing);
        _outfitName.Text = OutfitTitle(Editing);
        _outfitWhen.Text = mine ? (Editing == main ? "what she wears when nothing else calls" : "one of her own") : wardrobe.Find(Editing)!.When + (her.OutfitSeasonOff(Editing) ? " (switched off in the settings)" : "");
        _trying.RemoveAll(_have.HasPerk);       // made or earned since: the outfit says whether she wears it
        var clothes = _trying.Where(t => Clothes.Find(t) != null).ToList();
        var seen = items.Where(i => !clothes.Any(t => Overlaps(i, t))).Concat(clothes).ToList();
        var wings = Shown("wings");
        var halo = Shown("halo") != null;
        _preview.Texture = Wearer.Preview(seen, wings, halo);
        if (GearPart) ShowAim(seen, wings, halo);
        else
        {
            StopAim();
            _sidePreview.Texture = Wearer.SidePreview(seen, wings, halo);
        }
        ClearTryButton.Visible = _trying.Count > 0;
        ClearTryButton.Text = $"Stop trying on ({_trying.Count})";
        var trying = TryingOn;
        _cosState = CosmeticState();
        MayTick.Visible = !mine;
        if (!mine) MayTick.SetPressedNoSignal(her.OutfitAllowed(Editing));
        WearButton.Text = mine ? "Make main" : her.OutfitChoice == Editing ? "Take it off" : "Wear now";
        WearButton.Disabled = mine && Editing == main && her.OutfitChoice is Outfits.Auto or Outfits.Own;
        ResetButton.Text = mine ? "Empty it" : "Reset";
        ResetButton.Disabled = !her.CanResetOutfit(Editing, InSection);
        ResetButton.TooltipText = $"{(mine ? "takes everything out of" : "puts back")} this outfit's {(Section == GearSection ? "gear" : "clothes")}";
        ShowUndo();

        MarkTabs();
        foreach (var child in _pieces.GetChildren()) { _pieces.RemoveChild(child); child.QueueFree(); }
        Pieces.Clear();
        CosmeticSlots.Clear();
        var detail = CosmeticPart || trying != null;
        _cosDetail.Visible = detail;
        _dyeBox.Visible = false;
        MakeButton.Visible = CosmeticSave.Visible = false;                 // (FillCraft shows them for a thing to be made)
        if (CosmeticPart) { FillCosmetics(); return; }
        var on = items.FirstOrDefault(i => Clothes.Find(i)?.Slots.Contains(Part) == true);
        var own = Clothes.Items.FirstOrDefault(i => Clothes.IsOwn(i.Id) && i.Slots.Contains(Part));
        var covered = _trying.Where(InPart).ToList();          // what is tried on here stands in for the outfit's
        var hers = on == null || own != null && Clothes.BaseId(on) == own.Id;        // (dyed, her own thing is listed too)
        AddPiece(Outfits.Nothing, own == null ? null : her.InItsColours(Editing, own.Id), own?.Name ?? "Nothing", hers && covered.Count == 0);
        foreach (var item in Clothes.Items.Where(i => i.Slots.Contains(Part) && !Clothes.IsOwn(i.Id) && Clothes.Installed(i.Id)))
            AddPiece(item.Id, her.InItsColours(Editing, item.Id), item.Name, on != null && Clothes.BaseId(on) == item.Id && !covered.Any(t => Overlaps(item.Id, t)));
        _pieceName.Text = $"{Clothes.Slots.First(s => s.Id == Part).Name}: {(on != null ? Clothes.Find(on)!.Name : own?.Name ?? "nothing")}";
        FillDyes();
        if (trying != null && _finds.CosmeticById(trying) is { } wanted) FillCraft(wanted, false, wanted.Recipe == null ? $"({wanted.How})" : "(to be made)");
    }

    /// <summary>A piece's small picture, made once.</summary>
    Texture2D? PieceIcon(string piece)
    {
        if (!_itemPictures.TryGetValue(piece, out var texture)) _itemPictures[piece] = texture = Wearer!.ItemPicture(piece);
        return texture;
    }

    /// <summary>One thing to choose: <paramref name="value"/> is what is set, <paramref name="picture"/> the item drawn on it.</summary>
    void AddPiece(string value, string? picture, string name, bool picked)
    {
        var button = new Button { CustomMinimumSize = new Vector2(U(78), U(78)), TooltipText = name };
        Plain(button, Box(picked ? Slot : Empty, picked ? Ink : Empty.Lightened(0.15f), picked ? 3 : 2, 4),
            Box(Slot.Lightened(0.1f), picked ? Ink : Gold, picked ? 3 : 2, 4));
        var texture = picture == null ? null : PieceIcon(picture);
        if (texture != null)
        {
            var icon = Picture(texture);
            icon.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect, Control.LayoutPresetMode.Minsize, U(8));
            button.AddChild(icon);
        }
        else
        {
            var words = Text(name, 11, Faint, HorizontalAlignment.Center);
            words.AutowrapMode = TextServer.AutowrapMode.WordSmart;
            words.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect, Control.LayoutPresetMode.Minsize, U(4));
            button.AddChild(words);
        }
        var locked = Her!.Locked(value);
        if (locked)
        {
            foreach (var child in button.GetChildren().OfType<Control>()) child.Modulate = Locked;
            if (_trying.Contains(value)) Plain(button, Box(Empty, Ink, 3, 4), Box(Slot.Lightened(0.1f), Ink, 3, 4));
            if (_have.IsSaved(value)) MarkSaving(button);
        }
        button.Pressed += () => Change(() =>
        {
            _cosRefusal = "";
            if (locked) ToggleTried(value);
            else
            {
                _trying.RemoveAll(t => value == Outfits.Nothing ? InPart(t) : Clashes(t, value));
                Cosmetic = "";
                Her!.SetOutfitPiece(Editing, Part, value);
            }
        });
        _pieces.AddChild(button);
        Pieces.Add((value, button));
    }
}
