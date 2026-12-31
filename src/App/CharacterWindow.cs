using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Behavior;
using Lily.Body;

namespace Lily.App;

/// <summary>
/// Her character window, opened from the tray ('Character...'), with four pages: her status, her inventory, her skills
/// (CharacterWindow.Skills.cs) and her wardrobe (CharacterWindow.Wardrobe.cs).
/// The inventory is laid out like a game's: a tab per category of finds, a grid of slots, and a panel about the slot picked.
/// A thing she does not have shows as a shadow without a name; a weapon still to be
/// forged shows its recipe and how much of it she has. It only reads her collection; while open it follows it. It can ask her to
/// roll a die she has (<see cref="Her"/>). Escape or the cross closes it; its edge, top bar and any free space drag it.
/// </summary>
public partial class CharacterWindow : Window
{
    static readonly Color Back = new("1f1a2e"), Panel = new("2b2440"), Slot = new("453b62"), Empty = new("322b48"),
        Gold = new("d8b365"), Ink = new("f2ecff"), Faint = new("a79fc2"), Lacking = new("e58b8b"), Enough = new("8fd18a");
    /// <summary>The icon of a thing she knows but has none of: faded, between the stocked ones and the shadows.</summary>
    public static readonly Color Spent = new(0.8f, 0.78f, 0.9f, 0.38f);
    const int Columns = 7, Wide = 640, Tall = 780;

    readonly Finds _finds;
    readonly Collection _have;
    readonly float _u;                              // design units -> screen pixels
    Label _buff = null!;                  // what is working in her now, under the food tab's heading
    Label _summary = null!, _heading = null!, _name = null!, _kind = null!;
    RichTextLabel _about = null!;
    TextureRect _big = null!;
    GridContainer _grid = null!;
    ScrollContainer _scroll = null!;
    bool _built;
    Timer _follow = null!;                          // runs while the window is open: it follows her things
    string _state = "";
    HBoxContainer _rollRow = null!;
    Label _rollSays = null!;
    string _asked = "", _refusedDie = "", _refusal = "";
    int _rollsBefore;

    const string FoodTab = "food", CookTab = "ingredients", FishTab = "fish", ToolTab = "tool", CubeSlot = "cube";

    /// <summary>What she cooks with (null: no Ingredients tab). Set before the window is first opened.</summary>
    public CookingData? Cooking { get; set; }
    /// <summary>The fish there are (null: no Fish tab). Her catches are counted in <see cref="Pantry"/>.</summary>
    public FishingData? Fishing { get; set; }

    /// <summary>The food there is and her stash (null: no Food tab). Set before the window is first opened.</summary>
    public FoodData? Food { get; set; }
    public Pantry? Pantry { get; set; }

    /// <summary>Gives the window its picture on the taskbar, each time it is shown (set by the app).</summary>
    public Action<long>? Dress { get; set; }
    /// <summary>Her: rolls a die, has the skills and the wardrobe (null: the inventory alone).</summary>
    public Brain? Her { get; set; }
    /// <summary>The button and what stands beside it, for the self-test.</summary>
    public Button RollButton { get; private set; } = null!;
    public bool RollShown => _built && _rollRow.Visible;
    public string RollText => _built ? _rollSays.Text : "";

    /// <summary>How often it was taken hold of to be dragged (for the self-test).</summary>
    public int Drags { get; private set; }
    /// <summary>The category showing (its id).</summary>
    public string Tab { get; private set; } = "";
    /// <summary>The find picked in the grid (its id; "" = none).</summary>
    public string Selected { get; private set; } = "";
    /// <summary>The tabs by category id, and the slots of the tab showing with how many she has of each (for the self-test).</summary>
    public Dictionary<string, Button> Tabs { get; } = new();
    public Dictionary<string, TextureRect> TabIcons { get; } = new();
    public List<(string Id, int Count, Button Button)> Slots { get; } = new();
    public string DetailName => _built ? _name.Text : "";
    public string DetailText => _built ? _about.GetParsedText() : "";

    public CharacterWindow(Finds finds, Collection have, int screenHeight = 1080)
    {
        _finds = finds;
        _have = have;
        _u = Math.Clamp(screenHeight / 1080f, 0.7f, 2f);
        Visible = false;
        Borderless = true;
        Unresizable = true;
        AlwaysOnTop = false;            // (an ordinary window, unlike her: whatever is clicked covers it)
        Title = "Lily";
        Size = new Vector2I(U(Wide), U(Tall));
        CloseRequested += Close;
    }

    int U(float design) => Mathf.RoundToInt(design * _u);

    StyleBoxFlat Box(Color fill, Color border, float width = 2, float margin = 6, float radius = 6)
    {
        var style = new StyleBoxFlat { BgColor = fill, BorderColor = border };
        style.SetBorderWidthAll(width <= 0 ? 0 : Math.Max(1, U(width)));
        style.SetCornerRadiusAll(U(radius));
        style.SetContentMarginAll(U(margin));
        return style;
    }

    Label Text(string text, int size, Color colour, HorizontalAlignment align = HorizontalAlignment.Left)
    {
        var label = new Label { Text = text, HorizontalAlignment = align, VerticalAlignment = VerticalAlignment.Center, MouseFilter = Control.MouseFilterEnum.Ignore };
        label.AddThemeFontSizeOverride("font_size", U(size));
        label.AddThemeColorOverride("font_color", colour);
        return label;
    }

    static TextureRect Picture(Texture2D? picture) => new()
    {
        Texture = picture, ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize, StretchMode = TextureRect.StretchModeEnum.KeepAspectCentered,
        TextureFilter = CanvasItem.TextureFilterEnum.Nearest, MouseFilter = Control.MouseFilterEnum.Ignore,
    };

    static void Plain(Button button, StyleBox normal, StyleBox hover)
    {
        button.FocusMode = Control.FocusModeEnum.None;
        button.MouseDefaultCursorShape = Control.CursorShape.PointingHand;
        button.AddThemeStyleboxOverride("normal", normal);
        foreach (var name in new[] { "hover", "pressed", "hover_pressed", "focus" }) button.AddThemeStyleboxOverride(name, hover);
    }

    void Build()
    {
        _built = true;
        var frame = new PanelContainer();
        frame.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        frame.AddThemeStyleboxOverride("panel", Box(Back, Gold, 3, 14, 0));
        // the edge and whatever free space the things on it leave (they pass the click on) drag the window
        frame.GuiInput += e => { if (e is InputEventMouseButton { ButtonIndex: MouseButton.Left, Pressed: true }) { Drags++; StartDrag(); } };
        AddChild(frame);
        var page = new VBoxContainer();
        page.AddThemeConstantOverride("separation", U(8));
        frame.AddChild(page);

        // the top bar: title, purse and cross
        var top = new HBoxContainer();
        var title = Text("Lily", 24, Gold);
        title.SizeFlagsHorizontal = Control.SizeFlags.ExpandFill;
        top.AddChild(title);
        if (Her != null) top.AddChild(BuildPurse());
        var close = new Button { Text = "X", CustomMinimumSize = new Vector2(U(34), U(30)) };
        close.AddThemeFontSizeOverride("font_size", U(16));
        Plain(close, Box(Panel, Gold, 1, 2), Box(Slot, Gold, 2, 2));
        close.Pressed += Close;
        top.AddChild(close);
        page.AddChild(top);
        page = BuildPages(page);             // (what follows is the inventory's page)
        _summary = Text("", 14, Faint);
        page.AddChild(_summary);

        var tabs = new HBoxContainer();
        tabs.AddThemeConstantOverride("separation", U(4));
        page.AddChild(tabs);
        foreach (var category in _finds.Categories)
            if (InCategory(category.Id).Count > 0) AddTab(tabs, category.Id, category.Name);
        if (Food is { All.Count: > 0 } && Pantry != null)
            AddTab(tabs, FoodTab, "food");
        if (Cooking is { Ingredients.Count: > 0 } && Pantry != null)
            AddTab(tabs, CookTab, "ingredients");
        if (Fishing is { Kinds.Count: > 0 } && Pantry != null)
            AddTab(tabs, FishTab, "fish");
        _heading = Text("", 16, Ink);
        page.AddChild(_heading);
        _buff = Text("", 15, Gold);
        _buff.AutowrapMode = TextServer.AutowrapMode.WordSmart;
        _buff.Visible = false;
        page.AddChild(_buff);

        _scroll = new ScrollContainer { SizeFlagsVertical = Control.SizeFlags.ExpandFill, HorizontalScrollMode = ScrollContainer.ScrollMode.Disabled };
        page.AddChild(_scroll);
        _grid = new GridContainer { Columns = Columns, SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        _grid.AddThemeConstantOverride("h_separation", U(6));
        _grid.AddThemeConstantOverride("v_separation", U(6));
        _shelves = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, Visible = false };
        _shelves.AddThemeConstantOverride("separation", U(8));
        var both = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        both.AddChild(_grid);
        both.AddChild(_shelves);                     // (the weapons tab's, in place of the grid)
        _scroll.AddChild(both);

        var detail = new PanelContainer { CustomMinimumSize = new Vector2(0, U(200)) };
        detail.AddThemeStyleboxOverride("panel", Box(Panel, Gold, 1, 10));
        page.AddChild(detail);
        var row = new HBoxContainer();
        row.AddThemeConstantOverride("separation", U(12));
        detail.AddChild(row);
        _big = Picture(null);
        _big.CustomMinimumSize = new Vector2(U(120), U(120));
        row.AddChild(_big);
        var words = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        words.AddThemeConstantOverride("separation", U(2));
        row.AddChild(words);
        _name = Text("", 20, Ink);
        words.AddChild(_name);
        _kind = Text("", 13, Faint);
        words.AddChild(_kind);
        _about = new RichTextLabel { BbcodeEnabled = true, SizeFlagsVertical = Control.SizeFlags.ExpandFill, ScrollActive = true };
        _about.AddThemeFontSizeOverride("normal_font_size", U(14));
        _about.AddThemeColorOverride("default_color", Ink);
        words.AddChild(_about);
        _rollRow = new HBoxContainer { Visible = false };
        _rollRow.AddThemeConstantOverride("separation", U(10));
        words.AddChild(_rollRow);
        RollButton = new Button { Text = "Roll it", CustomMinimumSize = new Vector2(U(90), U(30)) };
        RollButton.AddThemeFontSizeOverride("font_size", U(15));
        Plain(RollButton, Box(Slot, Gold, 1, 4), Box(Slot.Lightened(0.1f), Gold, 2, 4));
        RollButton.Pressed += Roll;
        _rollRow.AddChild(RollButton);
        _rollSays = Text("", 15, Gold);
        _rollRow.AddChild(_rollSays);
        SaveButton = SmallButton("", ToggleSaved);
        SaveButton.Visible = false;
        words.AddChild(SaveButton);
        SaveButton.SizeFlagsHorizontal = Control.SizeFlags.ShrinkBegin;

        _follow = new Timer { WaitTime = 0.25 };
        _follow.Timeout += () => { if (Visible) { Refresh(); ShowBuff(); ShowRoll(); RefreshStatus(); RefreshSkills(); FollowCosmetics(); ShowPurse(); } };
        AddChild(_follow);
    }

    /// <summary>
    /// A tab with its own icon (assets/ui/tabs, drawn by lily_tab_icons.py): a label, never one of the finds, so it gives
    /// nothing away and does not change when finds are added. Whole-number scale, so the pixels stay even.
    /// </summary>
    void AddTab(HBoxContainer tabs, string id, string name)
    {
        var tab = new Button { TooltipText = name, CustomMinimumSize = new Vector2(0, U(52)), SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        var file = $"res://assets/ui/tabs/tab_{id}.png";
        var picture = ResourceLoader.Exists(file) ? GD.Load<Texture2D>(file) : null;
        var icon = Picture(picture);
        if (picture != null) icon.CustomMinimumSize = picture.GetSize() * Mathf.Max(1, Mathf.RoundToInt(2 * _u));
        var middle = new CenterContainer { MouseFilter = Control.MouseFilterEnum.Ignore };
        middle.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);
        middle.AddChild(icon);
        tab.AddChild(middle);
        tab.Pressed += () => ShowTab(id);
        tabs.AddChild(tab);
        Tabs[id] = tab;
        TabIcons[id] = icon;
    }

    /// <summary>A tab's finds, the everyday ones first; the dice stand together at the end, fewest sides first.</summary>
    /// <summary>A joke day's joke is no gap in her hoard: it is only there once she has seen or had it.</summary>
    bool Shown(Finds.Find f) => !f.Joke || _have.Known(f.Id) || _have.Seen(f.Id);

    List<Finds.Find> InCategory(string id) => _finds.All.Where(f => f.Tab == id && Shown(f) && BodySprite.HasFindPicture(f.Id))
        .OrderBy(f => f.Sides).ThenBy(f => f.Rarity).ToList();

    void Roll()
    {
        if (Her == null) return;
        _rollsBefore = Her.Rolls;
        _refusal = Her.AskRoll(Selected) ?? "";
        _refusedDie = Selected;
        _asked = _refusal.Length == 0 ? Selected : "";
        ShowRoll();
    }

    /// <summary>The 'Roll it' row, for a die she has: that she is at it, why she cannot, or the last number it showed.</summary>
    void ShowRoll()
    {
        if (!_built) return;
        SaveButton.Visible = Tab != FoodTab && Tab != CookTab && Tab != FishTab && _finds.ById(Selected) is { Recipe.Count: > 0 } && _have.Count(Selected) == 0;
        if (SaveButton.Visible) SaveButton.Text = SaveWords(Selected);
        _rollRow.Visible = Her != null && _finds.ById(Selected) is { Sides: > 0 } && _have.Count(Selected) > 0;
        if (!_rollRow.Visible) return;
        if (_asked == Selected && Her!.Rolls == _rollsBefore && Her.Rolling) _rollSays.Text = "she is rolling it...";
        else if (_refusedDie == Selected && _refusal.Length > 0) _rollSays.Text = _refusal;
        else _rollSays.Text = Her!.LastDie?.Id == Selected ? $"last roll: {Her.LastRoll}" : "";
    }

    /// <summary>Shows a category. An unknown one leaves things as they are.</summary>
    public void ShowTab(string id)
    {
        if (!_built || !Tabs.ContainsKey(id)) return;
        var changed = Tab != id;
        Tab = id;
        ShowBuff();
        _shelves.Visible = id == WeaponTab;
        _grid.Visible = !_shelves.Visible;
        foreach (var (key, icon) in TabIcons) icon.Modulate = new Color(1, 1, 1, key == id ? 1f : 0.72f);
        foreach (var (key, tab) in Tabs) Plain(tab, Box(key == id ? Slot : Panel, key == id ? Gold : Panel, 2, 2), Box(Slot, Gold, 2, 2));
        if (id == FoodTab)
        {
            if (changed || Food!.ById(Selected) == null) Selected = (Food!.All.FirstOrDefault(f => Pantry!.Count(f.Id) > 0) ?? Food.All[0]).Id;
            FillFood();
            if (changed) _scroll.ScrollVertical = 0;
            return;
        }
        if (id == CookTab)
        {
            var ids = CookIds();
            if (changed || !ids.Contains(Selected)) Selected = ids[0];
            FillCooking();
            if (changed) _scroll.ScrollVertical = 0;
            return;
        }
        if (id == FishTab)
        {
            if (changed || Fishing!.ById(Selected) == null) Selected = (Fishing!.Kinds.FirstOrDefault(f => Pantry!.Caught(f.Id) > 0) ?? Fishing.Kinds[0]).Id;
            FillFish();
            if (changed) _scroll.ScrollVertical = 0;
            return;
        }
        var finds = InCategory(id);
        if (changed || finds.All(f => f.Id != Selected) && !(id == ToolTab && Selected == CubeSlot)) Selected = (finds.FirstOrDefault(f => _have.Count(f.Id) > 0) ?? finds[0]).Id;
        Fill(finds);
        if (changed) _scroll.ScrollVertical = 0;
    }

    void Fill(List<Finds.Find> finds)
    {
        if (Ahead.Save) Ahead.Ask(finds.Select(f => BodySprite.FindFile(f.Id)));       // (all at once: much sooner than one after another)
        foreach (var child in _grid.GetChildren()) { _grid.RemoveChild(child); child.QueueFree(); }
        Slots.Clear();
        var category = _finds.Categories.First(c => c.Id == Tab);
        var found = finds.Count(f => _have.Known(f.Id));
        var word = finds.All(f => f.Made) ? " made" : finds.Any(f => f.Made && !f.Joke) ? "" : " found";      // (the tools are both)
        _heading.Text = $"{char.ToUpper(category.Name[0])}{category.Name[1..]}   {found} of {finds.Count}{word}";
        if (Tab == ToolTab) AddCubeSlot();
        if (Tab == WeaponTab) FillWeapons(finds);
        else foreach (var find in finds) AddSlot(_grid, find);
        ShowDetail();
    }

    void AddSlot(GridContainer grid, Finds.Find find)
    {
        var slot = MakeSlot(find);
        grid.AddChild(slot);
        Slots.Add((find.Id, _have.Count(find.Id), slot));
    }

    Button MakeSlot(Finds.Find find)
    {
        var id = find.Id;
        var count = _have.Count(id);
        var known = _have.Known(id);
        var colour = _finds.RarityOf(find).Colour;
        var slot = new Button { CustomMinimumSize = new Vector2(U(72), U(72)) };
        var picked = id == Selected;
        Plain(slot, Box(count > 0 ? Slot : Empty, picked ? Ink : count > 0 ? colour : Empty.Lightened(0.15f), picked ? 3 : 2, 4),
            Box(Slot.Lightened(0.1f), picked ? Ink : Gold, picked ? 3 : 2, 4));
        var icon = Picture(BodySprite.FindPicture(id));
        icon.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect, Control.LayoutPresetMode.Minsize, U(8));
        var seen = _have.Seen(id);
        if (count == 0) icon.Modulate = known || seen ? Spent : new Color(0, 0, 0, 0.55f);
        slot.AddChild(icon);
        if (seen)
        {
            // seen in the shop, never had: a coin in the corner tells it from what she has run out of
            var coin = Picture(GD.Load<Texture2D>("res://assets/ui/drackpop_gold_0.png"));
            coin.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.TopRight, Control.LayoutPresetMode.Minsize, U(5));
            coin.OffsetLeft = coin.OffsetRight - U(18);
            coin.OffsetBottom = coin.OffsetTop + U(18);
            slot.AddChild(coin);
        }
        if (count == 0 && _have.IsSaved(id)) MarkSaving(slot);
        if (count > 1)
        {
            var number = Text(count.ToString(), 14, Ink, HorizontalAlignment.Right);
            number.VerticalAlignment = VerticalAlignment.Bottom;
            number.AddThemeColorOverride("font_outline_color", Back);
            number.AddThemeConstantOverride("outline_size", U(5));
            number.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect, Control.LayoutPresetMode.Minsize, U(4));
            slot.AddChild(number);
        }
        slot.Pressed += () => Select(id);
        return slot;
    }

    /// <summary>The crafting cube, first among her tools.</summary>
    void AddCubeSlot()
    {
        var picked = Selected == CubeSlot;
        var slot = new Button { CustomMinimumSize = new Vector2(U(72), U(72)) };
        Plain(slot, Box(Slot, picked ? Ink : Gold, picked ? 3 : 2, 4), Box(Slot.Lightened(0.1f), picked ? Ink : Gold, picked ? 3 : 2, 4));
        var icon = Picture(BodySprite.FindPicture(CubeSlot));
        icon.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect, Control.LayoutPresetMode.Minsize, U(8));
        slot.AddChild(icon);
        slot.Pressed += () => Select(CubeSlot);
        _grid.AddChild(slot);
        Slots.Add((CubeSlot, 1, slot));
    }

    /// <summary>Her stash: a slot per food with how many she has; one she has never had is a shadow (one she has eaten
    /// the last of keeps its picture, faded).</summary>
    void FillFood()
    {
        foreach (var child in _grid.GetChildren()) { _grid.RemoveChild(child); child.QueueFree(); }
        Slots.Clear();
        _heading.Text = $"Food   {Pantry!.Total} stashed";
        foreach (var food in Food!.All)
        {
            var id = food.Id;
            var count = Pantry.Count(id);
            var picked = id == Selected;
            var slot = new Button { CustomMinimumSize = new Vector2(U(72), U(72)) };
            Plain(slot, Box(count > 0 ? Slot : Empty, picked ? Ink : count > 0 ? Gold : Empty.Lightened(0.15f), picked ? 3 : 2, 4),
                Box(Slot.Lightened(0.1f), picked ? Ink : Gold, picked ? 3 : 2, 4));
            var icon = Picture(Brain.StashPicture(id, _have));
            icon.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect, Control.LayoutPresetMode.Minsize, U(8));
            if (count == 0) icon.Modulate = Pantry.Eaten(id) > 0 ? Spent : new Color(0, 0, 0, 0.55f);
            slot.AddChild(icon);
            if (count > 1)
            {
                var number = Text(count.ToString(), 14, Ink, HorizontalAlignment.Right);
                number.VerticalAlignment = VerticalAlignment.Bottom;
                number.AddThemeColorOverride("font_outline_color", Back);
                number.AddThemeConstantOverride("outline_size", U(5));
                number.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect, Control.LayoutPresetMode.Minsize, U(4));
                slot.AddChild(number);
            }
            slot.Pressed += () => Select(id);
            _grid.AddChild(slot);
            Slots.Add((id, count, slot));
        }
        ShowFoodDetail();
    }

    /// <summary>What she has caught: a slot per fish with how many; one never caught is a shadow.</summary>
    void FillFish()
    {
        foreach (var child in _grid.GetChildren()) { _grid.RemoveChild(child); child.QueueFree(); }
        Slots.Clear();
        _heading.Text = $"Fish   {Fishing!.Kinds.Count(f => Pantry!.Caught(f.Id) > 0)} of {Fishing.Kinds.Count} caught";
        foreach (var fish in Fishing.Kinds)
        {
            var id = fish.Id;
            var count = Pantry!.Caught(id);
            var picked = id == Selected;
            var colour = _finds.Rarities.FirstOrDefault(r => r.Id == fish.Rarity)?.Colour ?? Gold;
            var slot = new Button { CustomMinimumSize = new Vector2(U(72), U(72)) };
            Plain(slot, Box(count > 0 ? Slot : Empty, picked ? Ink : count > 0 ? colour : Empty.Lightened(0.15f), picked ? 3 : 2, 4),
                Box(Slot.Lightened(0.1f), picked ? Ink : Gold, picked ? 3 : 2, 4));
            var icon = Picture(BodySprite.Part($"fish_{id}_00.png"));
            icon.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect, Control.LayoutPresetMode.Minsize, U(8));
            if (count == 0) icon.Modulate = new Color(0, 0, 0, 0.55f);
            slot.AddChild(icon);
            slot.Pressed += () => Select(id);
            _grid.AddChild(slot);
            Slots.Add((id, count, slot));
        }
        ShowFishDetail();
    }

    void ShowFishDetail()
    {
        ShowRoll();
        if (Fishing!.ById(Selected) is not { } fish) return;
        var count = Pantry!.Caught(fish.Id);
        _big.Texture = BodySprite.Part($"fish_{fish.Id}_00.png");
        _big.Modulate = count > 0 ? Colors.White : new Color(0, 0, 0, 0.55f);
        _name.Text = count > 0 ? fish.Name : "???";
        _name.AddThemeColorOverride("font_color", _finds.Rarities.FirstOrDefault(r => r.Id == fish.Rarity)?.Colour ?? Gold);
        _kind.Text = $"{fish.Water}   {fish.Rarity}   {(count > 0 ? $"caught {count}" : "never caught")}";
        _about.Text = count == 0 ? "" : fish.Meat == 0 ? "she always lets this one go." : $"{fish.Water} fillets in the larder: {Pantry.Stock(FishingData.Fillet(fish.Water))}";
    }

    /// <summary>The slots of the Ingredients tab.</summary>
    List<string> CookIds() => Cooking!.Ingredients.Select(i => i.Id).ToList();

    void FillCooking()
    {
        foreach (var child in _grid.GetChildren()) { _grid.RemoveChild(child); child.QueueFree(); }
        Slots.Clear();
        _heading.Text = $"Ingredients   {Pantry!.Stocked} in the larder";
        foreach (var id in CookIds())
        {
            var count = Pantry.Stock(id);
            var picked = id == Selected;
            var slot = new Button { CustomMinimumSize = new Vector2(U(72), U(72)) };
            Plain(slot, Box(count > 0 ? Slot : Empty, picked ? Ink : count > 0 ? Gold : Empty.Lightened(0.15f), picked ? 3 : 2, 4),
                Box(Slot.Lightened(0.1f), picked ? Ink : Gold, picked ? 3 : 2, 4));
            var icon = Picture(BodySprite.Part($"ingredient_{id}_00.png"));
            icon.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect, Control.LayoutPresetMode.Minsize, U(8));
            if (count == 0) icon.Modulate = new Color(0, 0, 0, 0.55f);
            slot.AddChild(icon);
            if (count > 1)
            {
                var number = Text(count.ToString(), 14, Ink, HorizontalAlignment.Right);
                number.VerticalAlignment = VerticalAlignment.Bottom;
                number.AddThemeColorOverride("font_outline_color", Back);
                number.AddThemeConstantOverride("outline_size", U(5));
                number.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect, Control.LayoutPresetMode.Minsize, U(4));
                slot.AddChild(number);
            }
            slot.Pressed += () => Select(id);
            _grid.AddChild(slot);
            Slots.Add((id, count, slot));
        }
        ShowCookingDetail();
    }

    void ShowCookingDetail()
    {
        ShowRoll();
        _big.Modulate = Colors.White;
        _name.AddThemeColorOverride("font_color", Gold);
        if (Cooking!.ById(Selected) is not { } thing) return;
        var count = Pantry!.Stock(thing.Id);
        _big.Texture = BodySprite.Part($"ingredient_{thing.Id}_00.png");
        if (count == 0) _big.Modulate = new Color(0, 0, 0, 0.55f);
        _name.Text = thing.Name;
        _kind.Text = count > 0 ? $"she has {count}" : thing.Haul ? "none: she finds it in dumpsters" : thing.Id.StartsWith("fillet_") ? "none: she catches it" : thing.Id is "steak" or "mince" or "bacon" or "sausage" or "drumstick" ? "none: it takes a trap and some bait" : "none: she grows it";
        var uses = Cooking.Recipes.Where(r => Cooking.Uses(r, thing.Id)).Select(r => Food?.ById(r.Makes)?.Name ?? r.Makes);
        _about.Text = thing.About + (uses.Any() ? $"\n\n[color={Hex(Faint)}]goes into: {string.Join(", ", uses)}[/color]" : "");
    }

    void ShowFoodDetail()
    {
        ShowRoll();
        if (Food!.ById(Selected) is not { } food) return;
        var count = Pantry!.Count(food.Id);
        var known = count > 0 || Pantry.Eaten(food.Id) > 0;
        _big.Texture = Brain.StashPicture(food.Id, _have);
        _big.Modulate = known ? Colors.White : new Color(0, 0, 0, 0.55f);
        _name.Text = known ? food.Name : "???";
        _name.AddThemeColorOverride("font_color", Gold);
        _kind.Text = $"{food.Size}   {(count > 0 ? $"she has {count}" : "none stashed")}   eaten: {Pantry.Eaten(food.Id)}";
        _about.Text = known ? food.About : "";
        if (known && Food.BuffOf(food.Id) is { } buff)
            _about.Text += $"\n\n[color=#{Gold.ToHtml(false)}]{buff.Name}[/color]: {buff.Does} (+{buff.Count(Food.UsesFrom(food))})";
    }

    /// <summary>What the food tab says is working in her now ("" = nothing).</summary>
    public string BuffText => _buff.Visible ? _buff.Text : "";

    void ShowBuff()
    {
        var text = Tab == FoodTab && Her != null ? Capital(string.Join("   ·   ", Her.Buffs.Select(b => $"{b.Buff.Name}: {b.Buff.Left(b.Uses)}"))) : "";
        if (_buff.Text == text) return;
        _buff.Text = text;
        _buff.Visible = text.Length > 0;
    }

    /// <summary>Picks a slot of the tab showing.</summary>
    public void Select(string id)
    {
        if (!_built || Slots.All(s => s.Id != id)) return;
        Selected = id;
        _refusal = "";
        var scrolled = _scroll.ScrollVertical;
        if (Tab == FoodTab) FillFood(); else if (Tab == CookTab) FillCooking(); else if (Tab == FishTab) FillFish(); else Fill(InCategory(Tab));
        _scroll.ScrollVertical = scrolled;
    }

    static string Hex(Color c) => "#" + c.ToHtml(false);

    void ShowDetail()
    {
        ShowRoll();
        if (Selected == CubeSlot)
        {
            _big.Texture = BodySprite.FindPicture(CubeSlot);
            _big.Modulate = Colors.White;
            _name.Text = "crafting cube";
            _name.AddThemeColorOverride("font_color", Gold);
            _kind.Text = "she has it";
            _about.Text = "three of the same go in, one better comes out. it also forges whatever she has the recipe's things for.";
            return;
        }
        if (_finds.ById(Selected) is not { } find) return;
        var count = _have.Count(find.Id);
        var known = _have.Known(find.Id);
        var rarity = _finds.RarityOf(find);
        var made = _finds.Categories.First(c => c.Id == find.Category).Made && !find.Joke;
        _big.Texture = BodySprite.FindPicture(find.Id);
        var seen = _have.Seen(find.Id);
        _big.Modulate = known ? Colors.White : seen ? Spent : new Color(0, 0, 0, 0.55f);
        // a weapon to make is named (it is something to aim for); anything else she has not got is a mystery
        _name.Text = known || made || seen ? find.Name : "???";
        _name.AddThemeColorOverride("font_color", rarity.Colour);
        _kind.Text = $"{rarity.Id}   {(count > 0 ? $"she has {count}" : known ? "none left" : made ? "not made yet" : seen ? "seen in the shop, never had one" : "not found yet")}{(count > 0 ? "" : _have.IsSaved(find.Id) ? "   saving up" : _finds.GoalOf(find.Id, _have) is { } bigger ? $"   for the {bigger.Name}" : "")}";
        var lines = new List<string>();
        if (known && find.Trivia.Concat(find.Say).FirstOrDefault() is { } fact) lines.Add(fact.Replace("[", "[lb]"));
        if (find.Sky) lines.Add($"[color={Hex(Faint)}]it is not dug up: a meteor brings it, and now and then the shop has one[/color]");
        if (find.Recipe is { Count: > 0 } recipe && count == 0)
        {
            var parts = recipe.Select(r =>
            {
                var thing = _finds.ById(r.Key);
                var need = thing == null ? r.Value : _finds.ForgeNeeds(find.Id, thing, r.Value, _have);
                var got = Math.Min(_have.Count(r.Key), need);
                return $"[color={Hex(got >= need ? Enough : Lacking)}]{thing?.Name ?? r.Key} {got}/{need}[/color]";
            });
            lines.Add("to forge it: " + string.Join(",  ", parts));
            if (_finds.Goals(_have).FirstOrDefault(g => g.Id == find.Id) is { First.Count: > 0 } goal)
            {
                var lacks = _finds.StillToFind(goal, _have);
                lines.Add($"she makes first: {string.Join(", ", goal.First.Select(f => f.Name))}"
                    + (lacks.Count == 0 ? "" : $"\nstill to find for all of it: {string.Join(", ", lacks.Select(m => $"{m.More} {m.Thing.Name}"))}"));
            }
        }
        var uses = _finds.All.Where(w => w.Recipe != null && w.Recipe.ContainsKey(find.Id)).Select(w => w.Name).ToList();
        if (known && uses.Count > 0) lines.Add($"[color={Hex(Faint)}]goes into: {string.Join(", ", uses)}[/color]");
        // what she cooks with it, and how much of each she has
        if (Cooking != null && Pantry != null)
            foreach (var dish in Cooking.Recipes.Where(r => r.MadeWith(find.Id) || Cooking.Borrow.GetValueOrDefault(r.With)?.Any(b => b.Id == find.Id) == true))
                lines.Add($"{Food?.ById(dish.Makes)?.Name ?? dish.Makes}: " + string.Join(",  ", dish.Needs.Select(n =>
                    $"[color={Hex(Cooking.Have(n.Key, Pantry.Stock) >= n.Value ? Enough : Lacking)}]{Cooking.NameOf(n.Key)} {Math.Min(Cooking.Have(n.Key, Pantry.Stock), n.Value)}/{n.Value}[/color]")));
        _about.Text = string.Join("\n\n", lines);
    }

    /// <summary>Brings the window up to date if her collection has changed since it was last drawn.</summary>
    public void Refresh()
    {
        if (!_built) return;
        var state = string.Join(",", _finds.All.Where(f => _have.Count(f.Id) > 0).Select(f => $"{f.Id}:{_have.Count(f.Id)}")) + (Food == null || Pantry == null ? "" : string.Join(",", Food.All.Select(f => $"{Pantry.Count(f.Id)}/{Pantry.Eaten(f.Id)}"))) + (Cooking == null || Pantry == null ? "" : string.Join(",", Cooking.Ingredients.Select(i => Pantry.Stock(i.Id)))) + "|" + string.Join(",", _have.Saved) + (Fishing == null || Pantry == null ? "" : "|" + string.Join(",", Fishing.Kinds.Select(f => Pantry.Caught(f.Id))));
        state += $"|{_finds.All.Count(f => _have.Seen(f.Id))}";
        if (state == _state) return;
        _state = state;
        _summary.Text = $"{_have.Total} things   ·   {_finds.All.Count(f => _have.Known(f.Id))} of {_finds.All.Count(Shown)} kinds";
        var scrolled = _scroll.ScrollVertical;
        ShowTab(Tab.Length > 0 ? Tab : Tabs.Keys.First());
        _scroll.ScrollVertical = scrolled;
    }

    /// <summary>
    /// Puts it together before it is first opened, with every picture its pages show, so nothing waits for them later. Not with
    /// "Save memory": then each part is made when it is first looked at.
    /// </summary>
    public void Prepare()
    {
        if (_built || Ahead.Save) return;
        Build();
        foreach (var find in _finds.All) BodySprite.FindPicture(find.Id);
        if (Tabs.ContainsKey(WeaponTab)) FillWeapons(InCategory(WeaponTab));
        Slots.Clear();
        if (Her?.Wardrobe == null || Wearer == null) return;
        foreach (var item in Clothes.Items.Where(i => Clothes.Installed(i.Id))) PieceIcon(Her.InItsColours(Editing, item.Id));
    }

    /// <summary>Opens it in the middle of <paramref name="screen"/> (or brings it to the front).</summary>
    public void Open(Rect2I screen)
    {
        if (!_built) Build();
        if (Visible)
        {
            if (Mode == ModeEnum.Minimized) Mode = ModeEnum.Windowed;
            Refresh();
            ShowPage(Page);
            GrabFocus();                 // (in front again, if other windows covered it)
            return;
        }
        Size = new Vector2I(Math.Min(Size.X, screen.Size.X), Math.Min(U(Tall), screen.Size.Y));
        Position = new Vector2I(screen.Position.X + Math.Max(0, (screen.Size.X - Size.X) / 2), screen.Position.Y + Math.Max(0, (screen.Size.Y - Size.Y) / 2));
        _state = "";
        Visible = true;
        _follow.Start();
        Dress?.Invoke(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, GetWindowId()));
        Refresh();
        ShowPage(Page);
        GrabFocus();
    }

    public void Close()
    {
        Visible = false;
        if (_built) _follow.Stop();
    }

    public override void _Input(InputEvent e)
    {
        if (Visible && e is InputEventKey { Pressed: true, Keycode: Key.Escape }) Close();
        if (Visible && e is InputEventKey { Pressed: true, Keycode: Key.Z, CtrlPressed: true }) Undo();
    }
}
