using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;

namespace Lily.App;

/// <summary>
/// The travelling shop from the inside: a wooden market stall, opened by a click on the shop's sign. The ordinary things stand on
/// pedestals, the finer ones in a glass case, the special one on a pillar, each with its price tag. Pointing at one shows its name; a
/// click shows it on the parchment on the counter, with the buttons to buy it or have it kept for the next visit. Her purse is top
/// right. It only shows and asks; the rules are <see cref="Shop"/>'s, the buying is hers (<see cref="Brain.BuyOffer"/>).
/// The shop never leaves by itself while it is open: the cross (or Escape) asks first, and yes ends the visit.
/// The art and where everything is on it: Art/Pipeline/lily_shop_stall.py (assets/ui/shop_*.png, shop_stall.json). What moves is in
/// ShopWindow.Life.cs.
/// </summary>
public partial class ShopWindow : Window
{
    const string Art = "res://assets/ui/shop_";
    static readonly Color Ink = TickBox.Ink, Cream = new("fff0cf"), Good = new("3f6b22"), Bad = new("a3261f"), Kept = new("2c5f86"), OffTag = new("b3262c");

    /// <summary>Where a thing stands: its picture, its tag, and what is said about it.</summary>
    sealed class Slot
    {
        public string Basket = "";
        public Vector2 Foot;                            // where it stands (art px)
        public Rect2 Tag;
        public int Offer = -1;
        public string Shown = "";                       // the id of the picture that is up
        public Vector2 Home;                            // where the picture belongs (screen px)
        public Button Button = null!;
        public TextureRect Icon = null!, Halo = null!;
        public HBoxContainer Price = null!;
        public Panel Edge = null!;
        public Label Count = null!, Mark = null!;
        public Tween? Hop;
    }

    readonly Brain _her;
    readonly int _s;                                    // art pixel -> screen pixels
    readonly Godot.Collections.Dictionary _layout;
    readonly Vector2I _art;
    readonly List<Slot> _slots = new();
    Control _root = null!, _dim = null!, _board = null!;
    HBoxContainer _purse = null!, _price = null!;
    Label _name = null!, _kind = null!, _about = null!, _says = null!, _plate = null!, _askMore = null!;
    TextureRect _big = null!, _bag = null!, _category = null!;
    bool _built, _closing;
    Tween? _fade;
    string _state = "";
    Vector2 _purseRoom;

    /// <summary>Raises the window above her other always-on-top windows (set by the app; the platform layer does it).</summary>
    public Action<long>? Raise { get; set; }
    public bool Showing => Visible && !_closing;
    /// <summary>The place in <see cref="Shop.Offers"/> of the card picked.</summary>
    public int Selected { get; private set; }
    /// <summary>For the self-test.</summary>
    public List<Button> Cards => _slots.Where(s => s.Offer >= 0).OrderBy(s => s.Offer).Select(s => s.Button).ToList();
    public Button BuyButton { get; private set; } = null!;
    public Button BuyAllButton { get; private set; } = null!;
    public Button KeepButton { get; private set; } = null!;
    public string DetailName => _built ? _name.Text : "";
    public string DetailText => _built ? $"{_kind.Text}\n{_about.Text}" : "";
    public string NameShown => _built && _plate.Visible ? _plate.Text : "";
    public string CategoryShown { get; private set; } = "";
    /// <summary>The question whether to leave is up.</summary>
    public bool Asking => _built && _dim.Visible;
    public Button YesButton { get; private set; } = null!;
    public Button NoButton { get; private set; } = null!;
    public string Says => _built ? _says.Text : "";
    public string PurseShown { get; private set; } = "";

    public ShopWindow(Brain her, int screenHeight = 1080)
    {
        _her = her;
        _s = screenHeight >= 900 ? 3 : 2;
        _layout = Json.ParseString(FileAccess.GetFileAsString(Art + "stall.json")).AsGodotDictionary();
        var size = _layout["size"].AsGodotArray();
        _art = new Vector2I((int)size[0], (int)size[1]);
        Visible = false;
        Borderless = true;
        Transparent = true;
        TransparentBg = true;
        AlwaysOnTop = true;
        Unresizable = true;
        Title = "The Travelling Shop";
        Size = _art * _s;
        CloseRequested += AskLeave;
    }

    // ---- the parts it is made of ----

    int F(float size) => Mathf.RoundToInt(size * _s / 3f);

    static readonly SystemFont Plain = Face(false, false), Bold = Face(true, false), Italic = Face(false, true);

    static SystemFont Face(bool bold, bool italic) => new()
    {
        FontNames = new[] { "Palatino Linotype", "Book Antiqua", "Georgia", "Times New Roman" }, FontWeight = bold ? 700 : 400, FontItalic = italic,
    };

    Label Text(string text, float size, Font? font = null, Color? colour = null, bool wrap = false)
    {
        var label = new Label
        {
            Text = text, VerticalAlignment = VerticalAlignment.Center, MouseFilter = Control.MouseFilterEnum.Ignore,
            AutowrapMode = wrap ? TextServer.AutowrapMode.WordSmart : TextServer.AutowrapMode.Off,
        };
        label.AddThemeFontOverride("font", font ?? Plain);
        label.AddThemeFontSizeOverride("font_size", F(size));
        label.AddThemeColorOverride("font_color", colour ?? Ink);
        label.AddThemeConstantOverride("line_spacing", 0);
        return label;
    }

    static TextureRect Picture(Texture2D? picture) => new()
    {
        Texture = picture, ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize, StretchMode = TextureRect.StretchModeEnum.KeepAspectCentered,
        TextureFilter = CanvasItem.TextureFilterEnum.Nearest, MouseFilter = Control.MouseFilterEnum.Ignore,
    };

    static Texture2D Layer(string name) => GD.Load<Texture2D>($"{Art}{name}.png");

    /// <summary>A box of the layout, in screen pixels.</summary>
    Rect2 Place(Variant box)
    {
        var b = box.AsGodotArray();
        return new Rect2((float)b[0] * _s, (float)b[1] * _s, (float)b[2] * _s, (float)b[3] * _s);
    }

    Vector2 At(Variant point) { var p = point.AsGodotArray(); return new Vector2((float)p[0], (float)p[1]); }

    /// <summary>A layer of the stall at its own size.</summary>
    TextureRect Lay(Texture2D picture, Control parent, Vector2 at = default)
    {
        var rect = new TextureRect
        {
            Texture = picture, ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize, StretchMode = TextureRect.StretchModeEnum.Scale, Position = at,
            Size = picture.GetSize() * _s, TextureFilter = CanvasItem.TextureFilterEnum.Nearest, MouseFilter = Control.MouseFilterEnum.Ignore,
        };
        parent.AddChild(rect);
        return rect;
    }

    StyleBoxFlat Plate(Color fill, float side = 5)
    {
        var box = new StyleBoxFlat { BgColor = fill, BorderColor = new Color("241009") };
        box.SetBorderWidthAll(Math.Max(1, F(2)));
        box.ContentMarginLeft = box.ContentMarginRight = F(side);
        return box;
    }

    /// <summary>A button that is only a place on the picture.</summary>
    static Button Spot(Rect2 at, Action then)
    {
        var button = new Button { Position = at.Position, Size = at.Size, Flat = true, FocusMode = Control.FocusModeEnum.None, MouseDefaultCursorShape = Control.CursorShape.PointingHand };
        foreach (var name in new[] { "normal", "hover", "pressed", "focus", "hover_pressed", "disabled" }) button.AddThemeStyleboxOverride(name, new StyleBoxEmpty());
        button.Pressed += then;
        return button;
    }

    /// <summary>A wooden board to press.</summary>
    Button Wooden(string text, Rect2 at, Control parent, Action then)
    {
        var button = new Button
        {
            Text = text, Position = at.Position, FocusMode = Control.FocusModeEnum.None, MouseDefaultCursorShape = Control.CursorShape.PointingHand,
            TextureFilter = CanvasItem.TextureFilterEnum.Nearest,
        };
        button.AddThemeFontOverride("font", Bold);
        button.AddThemeFontSizeOverride("font_size", F(18));
        foreach (var colour in new[] { "font_color", "font_hover_color", "font_pressed_color", "font_hover_pressed_color", "font_focus_color" })
            button.AddThemeColorOverride(colour, Ink);
        button.AddThemeColorOverride("font_disabled_color", new Color(Ink, 0.4f));
        foreach (var (name, look) in new[] { ("normal", "button"), ("disabled", "button"), ("focus", ""), ("hover", "button_over"), ("pressed", "button_down"), ("hover_pressed", "button_down") })
            button.AddThemeStyleboxOverride(name, look.Length == 0 ? new StyleBoxEmpty() : new StyleBoxTexture { Texture = Layer(look) });
        button.Pressed += then;
        parent.AddChild(button);
        button.Size = at.Size;
        return button;
    }

    /// <summary>An amount as numbers with their coins, the empty ones left out.</summary>
    void Coins(HBoxContainer row, long copper, float size, Color colour)
    {
        foreach (var child in row.GetChildren()) { row.RemoveChild(child); child.QueueFree(); }
        row.AddThemeConstantOverride("separation", F(3));
        var (g, s, c) = Drack.Split(copper);
        foreach (var (amount, metal) in new[] { (g, "gold"), (s, "silver"), (c, "copper") })
        {
            if (amount == 0 && !(metal == "copper" && copper == 0)) continue;
            row.AddChild(Text(amount.ToString(), size, Bold, colour));
            var coin = Picture(GD.Load<Texture2D>($"res://assets/ui/drackpop_{metal}_0.png"));
            coin.CustomMinimumSize = Vector2.One * F(size);
            coin.SizeFlagsVertical = Control.SizeFlags.ShrinkCenter;
            row.AddChild(coin);
        }
    }

    HBoxContainer Row(float gap, Control? parent = null, bool middle = false)
    {
        var row = new HBoxContainer { MouseFilter = Control.MouseFilterEnum.Ignore, Alignment = middle ? BoxContainer.AlignmentMode.Center : BoxContainer.AlignmentMode.Begin };
        row.AddThemeConstantOverride("separation", F(gap));
        parent?.AddChild(row);
        return row;
    }

    static Control Space() => new() { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, MouseFilter = Control.MouseFilterEnum.Ignore };

    // ---- building it ----

    void Build()
    {
        _built = true;
        _root = new Control { MouseFilter = Control.MouseFilterEnum.Stop };
        _root.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        _root.GuiInput += e => { if (e is InputEventMouseButton { ButtonIndex: MouseButton.Left, Pressed: true }) StartDrag(); };
        AddChild(_root);
        Lay(Layer("wall"), _root);
        BuildGlow();
        Lay(Layer("stall"), _root);
        var tags = _layout["tags"].AsGodotArray();
        foreach (var (basket, key) in new[] { ("ordinary", "ordinary"), ("fine", "fine"), (ShopData.Special, "special") })
            foreach (var foot in _layout[key].AsGodotArray())
                _slots.Add(new Slot { Basket = basket, Foot = At(foot), Tag = Place(tags[_slots.Count]) });
        foreach (var slot in _slots)
        {
            slot.Halo = Lay(Layer("halo"), _root);
            slot.Halo.Position = (slot.Foot + new Vector2(-19, -31)) * _s;
        }
        foreach (var slot in _slots) _root.AddChild(slot.Icon = Picture(null));
        Lay(Layer("glass"), _root);
        BuildLife();
        foreach (var slot in _slots) BuildSlot(slot);
        BuildAwning();
        Lay(Layer("front"), _root);
        BuildTop();
        BuildCounter();
        foreach (var slot in _slots)
        {
            // from above the thing down to its tag; pointing at it shows its name
            var top = (slot.Foot.Y - 25) * _s;
            slot.Button = Spot(new Rect2(slot.Tag.Position.X, top, slot.Tag.Size.X, slot.Tag.End.Y - top), () => Select(slot.Offer));
            slot.Button.MouseEntered += () => Point(slot);
            slot.Button.MouseExited += () => _plate.Visible = false;
            _root.AddChild(slot.Button);
        }
        _plate = Text("", 16, Bold, Cream);
        _plate.AddThemeStyleboxOverride("normal", Plate(new Color("3a2114"), 8));
        _plate.Visible = false;
        _root.AddChild(_plate);
        BuildFlight();
        BuildAsk();

        var timer = new Timer { WaitTime = 1, Autostart = true };          // (her purse may fill while it is open)
        timer.Timeout += () => { if (Showing) Refresh(); };
        AddChild(timer);
    }

    void BuildSlot(Slot slot)
    {
        slot.Edge = new Panel { Position = slot.Tag.Position - Vector2.One * _s, Size = slot.Tag.Size + Vector2.One * 2 * _s, MouseFilter = Control.MouseFilterEnum.Ignore, Visible = false };
        var edge = new StyleBoxFlat { DrawCenter = false, BorderColor = new Color("ffdf6b") };
        edge.SetBorderWidthAll(2 * _s);
        slot.Edge.AddThemeStyleboxOverride("panel", edge);
        _root.AddChild(slot.Edge);
        slot.Price = Row(3, _root, middle: true);
        slot.Price.Position = slot.Tag.Position;
        slot.Price.Size = slot.Tag.Size;
        slot.Count = Text("", 18, Bold, Cream);
        slot.Count.AddThemeColorOverride("font_outline_color", new Color("2a120c"));
        slot.Count.AddThemeConstantOverride("outline_size", F(6));
        _root.AddChild(slot.Count);
        slot.Mark = Text("", 13, Bold, Cream);
        slot.Mark.Position = (slot.Foot + new Vector2(-16, -28)) * _s;
        _root.AddChild(slot.Mark);
    }

    void BuildTop()
    {
        var title = Text("The Travelling Shop", 28, Bold);
        title.HorizontalAlignment = HorizontalAlignment.Center;
        var at = Place(_layout["title"]);
        title.Position = at.Position;
        title.Size = at.Size;
        _root.AddChild(title);
        // her purse, top right as in her inventory: her own bag tells whose it is
        at = Place(_layout["purse"]);
        var bag = At(_layout["bag"]) * _s;
        var picture = GD.Load<Texture2D>("res://assets/ui/purse.png");
        _purse = Row(3, _root);
        _purse.Alignment = BoxContainer.AlignmentMode.End;
        _purse.Position = new Vector2(bag.X + picture.GetSize().X * _s, at.Position.Y);
        _purseRoom = new Vector2(at.End.X - _purse.Position.X - 5 * _s, at.Size.Y);
        _bag = Lay(picture, _root, bag);
        _bag.PivotOffset = new Vector2(_bag.Size.X / 2, _bag.Size.Y);
        _root.AddChild(Spot(Place(_layout["close"]), AskLeave));
    }

    /// <summary>
    /// Her money, against the right-hand end of its board. A fortune is written smaller until it fits; if that is not enough the
    /// copper is left out, then the silver (rounded down: it never says she has more than she has).
    /// </summary>
    public void ShowPurse(long copper)
    {
        PurseShown = Drack.Words(copper);
        foreach (var unit in new[] { 1L, 100L, 10000L })
            for (var size = 18; size >= 14; size--)
            {
                Coins(_purse, copper / unit * unit, size, Cream);
                PurseWidth = _purse.GetCombinedMinimumSize().X;
                PurseSize = size;
                if (PurseWidth > _purseRoom.X) continue;
                _purse.Size = _purseRoom;
                return;
            }
    }

    /// <summary>For the self-test: how wide her money is written, the room for it, and the size of the figures.</summary>
    public float PurseWidth { get; private set; }
    public float PurseRoom => _purseRoom.X;
    public int PurseSize { get; private set; }
    public Rect2 PurseLast => ((Control)_purse.GetChild(-1)).GetGlobalRect();
    public Rect2 PurseBox => _purse.GetGlobalRect();

    void BuildCounter()
    {
        var lip = Place(_layout["lip"]);
        _says = Text("", 17, Italic, Cream);
        _says.Position = lip.Position;
        _says.Size = lip.Size;
        _root.AddChild(_says);
        var paper = Place(_layout["paper"]);
        _big = Picture(null);
        _big.Position = paper.Position + new Vector2(4, 4) * _s;
        _big.Size = new Vector2(38 * _s, paper.Size.Y - 8 * _s);
        _root.AddChild(_big);
        var words = new VBoxContainer { Position = paper.Position + new Vector2(46, 3) * _s, MouseFilter = Control.MouseFilterEnum.Ignore };
        words.AddThemeConstantOverride("separation", 0);
        _root.AddChild(words);
        words.Size = new Vector2(paper.Size.X - 51 * _s, paper.Size.Y - 6 * _s);
        var top = Row(8, words);
        // what kind of thing it is: the same little picture as on its page of the inventory
        _category = Picture(null);
        _category.MouseFilter = Control.MouseFilterEnum.Pass;
        _category.SizeFlagsVertical = Control.SizeFlags.ShrinkCenter;
        _category.MouseEntered += () => ShowPlate(CategoryShown, _category.GetGlobalRect().GetCenter().X, _category.GetGlobalRect().End.Y + _s);
        _category.MouseExited += () => _plate.Visible = false;
        top.AddChild(_category);
        _name = Text("", 23, Bold);
        top.AddChild(_name);
        top.AddChild(Space());
        _price = Row(3, top);
        _kind = Text("", 17, Italic);
        words.AddChild(_kind);
        _about = Text("", 16, Plain, null, wrap: true);
        words.AddChild(_about);
        var places = _layout["buttons"].AsGodotArray();
        BuyButton = Wooden("Buy one", Place(places[0]), _root, () => Buy(1));
        BuyAllButton = Wooden("Buy all", Place(places[1]), _root, () => Buy(Offer?.Left ?? 0));
        KeepButton = Wooden("Keep for next time", Place(places[2]), _root, Keep);
    }

    void BuildAsk()
    {
        _dim = new ColorRect { Color = new Color(0.06f, 0.02f, 0.03f, 0.6f), Visible = false };        // (nothing behind it can be pressed)
        _dim.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        _root.AddChild(_dim);
        var picture = Layer("ask");
        _board = Lay(picture, _dim, new Vector2((_art.X - picture.GetSize().X) / 2, (_art.Y - picture.GetSize().Y) / 2 - 20).Floor() * _s);
        var words = new VBoxContainer { Position = new Vector2(8, 8) * _s, Alignment = BoxContainer.AlignmentMode.Center, MouseFilter = Control.MouseFilterEnum.Ignore };
        _board.AddChild(words);
        words.Size = new Vector2(_board.Size.X - 16 * _s, 42 * _s);
        _askMore = Text("", 17, Plain, null, wrap: true);
        foreach (var label in new[] { Text("Leave the shop?", 27, Bold), _askMore })
        {
            label.HorizontalAlignment = HorizontalAlignment.Center;
            words.AddChild(label);
        }
        var places = _layout["ask_buttons"].AsGodotArray();
        YesButton = Wooden("Yes, leave", Place(places[0]), _board, () => _her.LeaveShop());
        NoButton = Wooden("No, stay", Place(places[1]), _board, () => _dim.Visible = false);
    }

    // ---- pointing ----

    /// <summary>The pointer is on a thing: its name shows, and it gives a little hop.</summary>
    void Point(Slot slot)
    {
        if (slot.Offer < 0 || slot.Offer >= _her.Shop.Offers.Count) return;
        var offer = _her.Shop.Offers[slot.Offer];
        if (_her.Finds.ById(offer.Id) is not { } find) return;
        ShowPlate(find.Name, slot.Tag.GetCenter().X, slot.Tag.End.Y + _s);
        if (offer.Left > 0) Hop(slot);
    }

    /// <summary>For the self-test: the pointer on a card.</summary>
    public void Point(int offer) { if (_slots.Find(s => s.Offer == offer) is { } slot) Point(slot); }

    void ShowPlate(string text, float middle, float top)
    {
        _plate.Text = text;
        _plate.Size = Vector2.Zero;
        var size = _plate.GetMinimumSize();
        _plate.Size = size;
        _plate.Position = new Vector2(Mathf.Clamp(middle - size.X / 2, 3 * _s, Size.X - size.X - 3 * _s), top).Round();
        _plate.Visible = text.Length > 0;
    }

    Shop.Offer? Offer => Selected >= 0 && Selected < _her.Shop.Offers.Count ? _her.Shop.Offers[Selected] : null;

    /// <summary>Which thing stands where: each in its own part of the stall, whatever is left over where there is room.</summary>
    void Fill()
    {
        foreach (var slot in _slots) slot.Offer = -1;
        var offers = _her.Shop.Offers;
        for (var pass = 0; pass < 2; pass++)
            for (var i = 0; i < offers.Count; i++)
                if (_her.Finds.ById(offers[i].Id) != null && _slots.All(s => s.Offer != i) && _slots.Find(s => s.Offer < 0 && (pass == 1 || s.Basket == offers[i].Basket)) is { } free)
                    free.Offer = i;
        foreach (var slot in _slots) Show(slot, slot.Offer < 0 ? null : offers[slot.Offer]);
    }

    /// <summary>A rarity's colour, dark enough to read on parchment.</summary>
    static Color OnPaper(Color colour) => Color.FromHsv(colour.H, Math.Min(1, colour.S * 1.25f), Math.Min(colour.V, colour.S < 0.15f ? 0.28f : 0.5f));

    void Show(Slot slot, Shop.Offer? offer)
    {
        slot.Button.Visible = offer != null;
        slot.Edge.Visible = offer != null && slot.Offer == Selected;
        slot.Halo.Visible = slot.Edge.Visible && offer!.Left > 0;
        slot.Icon.Visible = offer is { Left: > 0 };
        slot.Count.Visible = offer is { Left: > 1 };
        slot.Mark.Visible = false;
        foreach (var child in slot.Price.GetChildren()) { slot.Price.RemoveChild(child); child.QueueFree(); }
        if (offer == null) return;
        if (slot.Shown != offer.Id)
        {
            slot.Shown = offer.Id;
            slot.Icon.Texture = Trimmed(BodySprite.FindPicture(offer.Id));
            var size = slot.Icon.Texture?.GetSize() ?? Vector2.Zero;
            slot.Hop?.Kill();
            slot.Icon.Size = size * _s;
            slot.Icon.Position = slot.Home = (slot.Foot + new Vector2(-Mathf.Floor(size.X / 2), 2 - size.Y)) * _s;
        }
        if (offer.Left == 0) { slot.Price.AddChild(Text("sold out", 15, Italic, new Color(Ink, 0.6f))); return; }
        Coins(slot.Price, offer.Cost, 16, offer.Cost > _her.Drack.Purse ? Bad : offer.Off > 0 ? Good : Ink);
        slot.Count.Text = $"x{offer.Left}";
        slot.Count.Size = Vector2.Zero;
        slot.Count.Position = new Vector2(Math.Min(slot.Home.X + slot.Icon.Size.X + 3 * _s, (slot.Foot.X + 16) * _s), (slot.Foot.Y + 3) * _s) - slot.Count.GetMinimumSize();
        // why this one: kept back, wanted for something she saves for, or cheap today
        var (mark, colour) = offer.Aside ? ("kept", Kept) : offer.Off > 0 ? ($"-{offer.Off}%", OffTag) : offer.Goal.Length > 0 ? ("needed", Good) : ("", Ink);
        slot.Mark.Visible = mark.Length > 0;
        slot.Mark.Text = mark;
        slot.Mark.AddThemeStyleboxOverride("normal", Plate(colour));
        slot.Mark.Size = Vector2.Zero;
    }

    /// <summary>A find's picture without the empty edge, so that it stands on its foot.</summary>
    static Texture2D? Trimmed(Texture2D? picture)
    {
        if (picture?.GetImage() is not { } image) return picture;
        var used = image.GetUsedRect();
        return used.Size == Vector2I.Zero ? picture : new AtlasTexture { Atlas = picture, Region = used };
    }

    void ShowDetail()
    {
        var offer = Offer;
        var find = offer == null ? null : _her.Finds.ById(offer.Id);
        _big.Texture = find == null ? null : Trimmed(BodySprite.FindPicture(find.Id));
        _category.Visible = find != null;
        BuyButton.Visible = BuyAllButton.Visible = KeepButton.Visible = find != null;
        if (offer == null || find == null) { _name.Text = _kind.Text = _about.Text = ""; return; }
        var rarity = _her.Finds.RarityOf(find);
        var has = _her.Collection.Count(find.Id);
        _name.Text = find.Name;
        _name.AddThemeColorOverride("font_color", OnPaper(rarity.Colour));
        var icon = $"res://assets/ui/tabs/tab_{find.Tab}.png";
        _category.Texture = ResourceLoader.Exists(icon) ? GD.Load<Texture2D>(icon) : null;
        _category.CustomMinimumSize = (_category.Texture?.GetSize() ?? Vector2.Zero) * Math.Max(1, _s - 1);
        CategoryShown = _her.Finds.Categories.FirstOrDefault(c => c.Id == find.Tab)?.Name ?? find.Tab;
        _kind.Text = $"{rarity.Id}.  {(has > 0 ? $"She has {has}." : _her.Collection.Known(find.Id) ? "She has none left." : "She has never had one.")}";
        var lines = new List<string>();
        if (offer.Goal.Length > 0) lines.Add($"For the {_her.Finds.ById(offer.Goal)?.Name ?? _her.Finds.CosmeticById(offer.Goal)?.Name ?? offer.Goal} she is saving up for.");
        if (offer.Off > 0) lines.Add($"{offer.Off}% off: it was {Drack.Words(offer.Price)}{(offer.Left > 1 ? " each" : "")}.");
        if (offer.Aside) lines.Add("Kept: it is still here at the next visit.");
        _about.Text = string.Join(" ", lines);
        Coins(_price, offer.Cost, 21, offer.Cost > _her.Drack.Purse ? Bad : Ink);
        if (offer.Left > 1) _price.AddChild(Text("each", 15, Italic));
        BuyButton.Text = offer.Left > 1 ? "Buy one" : "Buy it";
        BuyButton.Disabled = offer.Left == 0 || offer.Cost > _her.Drack.Purse;
        BuyAllButton.Visible = offer.Left > 1;
        BuyAllButton.Text = $"All {offer.Left} for {Drack.Words((long)offer.Cost * offer.Left)}";
        BuyAllButton.Disabled = (long)offer.Cost * offer.Left > _her.Drack.Purse;
        KeepButton.Text = offer.Aside ? "Do not keep it" : "Keep for next time";
        KeepButton.Disabled = offer.Left == 0;
        if (_says.Text.Length == 0 || _says.Text == TooDear) _says.Text = offer.Left > 0 && BuyButton.Disabled ? TooDear : "";
    }

    const string TooDear = "Not enough Drack.";

    // ---- using it ----

    public void Select(int index)
    {
        if (!_built || index < 0 || index >= _her.Shop.Offers.Count) return;
        Selected = index;
        _says.Text = "";
        _state = "";
        Refresh();
    }

    void Buy(int n)
    {
        if (Offer == null) return;
        var slot = _slots.Find(s => s.Offer == Selected);
        var sale = _her.BuyOffer(Selected, n);
        if (sale == Shop.Sale.Sold && slot != null) Sold(slot);
        else if (sale == Shop.Sale.TooDear) ShakeBag();
        _says.Text = sale switch { Shop.Sale.TooDear => TooDear, Shop.Sale.SoldOut => "Sold out.", Shop.Sale.Closed => "The shop has just left.", _ => "" };
        _state = "";
        Refresh();
    }

    void Keep()
    {
        if (Offer is not { } offer) return;
        _her.Shop.SetAside(Selected, !offer.Aside);
        _state = "";
        Refresh();
    }

    /// <summary>Brings the sheet up to date if anything on it has changed.</summary>
    public void Refresh()
    {
        if (!_built) return;
        var state = $"{Selected}|{_her.Drack.Purse}|{_her.Collection.Version}|{string.Join(",", _her.Shop.Offers)}";
        if (state == _state) return;
        _state = state;
        ShowPurse(_her.Drack.Purse);
        Fill();
        ShowDetail();
    }

    /// <summary>Opens the stall in the middle of <paramref name="screen"/> (or brings it to the front if it is open).</summary>
    public async void Open(Rect2I screen)
    {
        if (!_her.Shop.IsOpen) return;
        if (!_built) Build();
        if (Showing) { GrabFocus(); return; }
        _her.ShopSheetOpened();
        Selected = 0;
        _says.Text = "";
        _state = "";
        _dim.Visible = _plate.Visible = false;
        Refresh();
        Position = new Vector2I(screen.Position.X + Math.Max(0, (screen.Size.X - Size.X) / 2), screen.Position.Y + Math.Max(0, (screen.Size.Y - Size.Y) / 2));
        _closing = false;
        _fade?.Kill();
        _root.Modulate = new Color(1, 1, 1, 0);
        StandUp();
        if (_her.TurnShopOver()) { TurnOver(); StandUpLater(); }
        Visible = true;
        GrabFocus();
        // as with her other windows: the outline only after the window has drawn a few frames, or it flashes white first
        await ToSignal(RenderingServer.Singleton, RenderingServer.SignalName.FramePostDraw);
        await ToSignal(RenderingServer.Singleton, RenderingServer.SignalName.FramePostDraw);
        if (!Visible || _closing) return;
        if (!TurnedOver) TakeOutline();
        Raise?.Invoke(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, GetWindowId()));
        _fade = CreateTween();
        _fade.TweenProperty(_root, "modulate:a", 1f, 0.2);
        SetOut();
    }

    void TakeOutline() => MousePassthroughPolygon = _layout["outline"].AsGodotArray().Select(p => At(p) * _s).ToArray();

    // ---- on its head (a joke day: the first look at each visit) ----

    const double OnItsHeadSeconds = 3, StandUpSeconds = 0.5;
    Tween? _turn;

    /// <summary>The whole stall is upside down just now.</summary>
    public bool TurnedOver { get; private set; }

    /// <summary>For the self-test: neither turned nor squeezed.</summary>
    public bool Upright => _built && Mathf.IsZeroApprox(_root.Rotation) && _root.Scale.IsEqualApprox(Vector2.One);

    void TurnOver()
    {
        TurnedOver = true;
        MousePassthroughPolygon = Array.Empty<Vector2>();                  // (its outline is for the right way up)
        _root.PivotOffset = (Vector2)Size / 2;
        _root.Rotation = Mathf.Pi;
    }

    void StandUpLater()
    {
        // it flaps over: flat, and up again the right way
        _turn = CreateTween();
        _turn.TweenInterval(OnItsHeadSeconds);
        _turn.TweenProperty(_root, "scale:y", 0f, StandUpSeconds / 2).SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.In);
        _turn.TweenCallback(Callable.From(() => _root.Rotation = 0));
        _turn.TweenProperty(_root, "scale:y", 1f, StandUpSeconds / 2).SetTrans(Tween.TransitionType.Back).SetEase(Tween.EaseType.Out);
        _turn.TweenCallback(Callable.From(() => { StandUp(); TakeOutline(); }));
    }

    void StandUp()
    {
        _turn?.Kill();
        TurnedOver = false;
        (_root.Rotation, _root.Scale) = (0, Vector2.One);
    }

    /// <summary>The cross: she asks whether to leave. Yes ends the visit (<see cref="Brain.LeaveShop"/>), no goes on shopping.</summary>
    public void AskLeave()
    {
        if (!Showing || Asking) return;
        _plate.Visible = false;
        _askMore.Text = _her.Shop.Offers.Any(o => o.Aside) ? "It packs up and travels on. What is kept comes along next time." : "It packs up and travels on until next time.";
        _dim.Visible = true;
        DropBoard();
    }

    /// <summary>Puts it away without a question (the visit is over, or she says so).</summary>
    public void Close()
    {
        if (!Visible || _closing) return;
        _closing = true;
        _her.ShopSheetClosed();
        _fade?.Kill();
        _fade = CreateTween();
        _fade.TweenProperty(_root, "modulate:a", 0f, 0.2);
        _fade.TweenCallback(Callable.From(() => { _closing = false; Visible = false; }));
    }

    public override void _Input(InputEvent e)
    {
        if (Visible && e is InputEventKey { Pressed: true, Keycode: Key.Escape, Echo: false })
        {
            if (Asking) _dim.Visible = false; else AskLeave();
        }
    }
}
