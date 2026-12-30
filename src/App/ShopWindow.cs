using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;

namespace Lily.App;

/// <summary>
/// The travelling shop's sheet: a loose sheet of parchment, opened by a click on the shop's sign. What is on offer lies on it as
/// cards, a shelf to a basket; a click on one shows it below, with what it costs and the buttons to buy it or have it kept for the
/// next visit. Her purse is at the top. It only shows and asks; the rules are <see cref="Shop"/>'s, the buying is hers
/// (<see cref="Brain.BuyOffer"/>). Escape or the little cross puts it away; the sheet's free paper drags it.
/// The paper is the settings sheet's (assets/ui/sheet.png, laid out for that size).
/// </summary>
public partial class ShopWindow : Window
{
    const string Art = "res://assets/ui/sheet.png";
    static readonly Vector2I ArtSize = new(200, 236);
    static readonly Rect2I Body = new(15, 12, 170, 208), Cross = new(179, 4, 15, 15);
    const int Margin = 3;
    static readonly Color Ink = TickBox.Ink, Card = new(1f, 0.96f, 0.84f, 0.42f), Picked = new(1f, 0.97f, 0.86f, 0.95f),
        Bad = new("a3261f"), Good = new("3f6b22"), Kept = new("2c5f86");

    readonly Brain _her;
    readonly int _s;                                    // art pixel -> screen pixels
    Control _root = null!;
    VBoxContainer _shelves = null!;
    HBoxContainer _purse = null!, _price = null!;
    Label _until = null!, _name = null!, _kind = null!, _about = null!, _says = null!;
    TextureRect _big = null!;
    bool _built, _closing;
    Tween? _fade;
    string _state = "";

    /// <summary>Raises the window above her other always-on-top windows (set by the app; the platform layer does it).</summary>
    public Action<long>? Raise { get; set; }
    public bool Showing => Visible && !_closing;
    /// <summary>The place in <see cref="Shop.Offers"/> of the card picked.</summary>
    public int Selected { get; private set; }
    /// <summary>For the self-test.</summary>
    public List<Button> Cards { get; } = new();
    public Button BuyButton { get; private set; } = null!;
    public Button BuyAllButton { get; private set; } = null!;
    public Button KeepButton { get; private set; } = null!;
    public string DetailName => _built ? _name.Text : "";
    public string DetailText => _built ? $"{_kind.Text}\n{_about.Text}" : "";
    public string Says => _built ? _says.Text : "";
    public string PurseShown { get; private set; } = "";

    public ShopWindow(Brain her, int screenHeight = 1080)
    {
        _her = her;
        _s = screenHeight >= 900 ? 3 : 2;
        Visible = false;
        Borderless = true;
        Transparent = true;
        TransparentBg = true;
        AlwaysOnTop = true;
        Unresizable = true;
        Title = "The Travelling Shop";
        Size = ArtSize * _s;
        CloseRequested += Close;
    }

    // ---- the parts it is made of ----

    int F(float size) => Mathf.RoundToInt(size * _s / 3f);

    static readonly SystemFont Plain = Face(false, false), Bold = Face(true, false), Italic = Face(false, true);

    static SystemFont Face(bool bold, bool italic) => new()
    {
        FontNames = new[] { "Palatino Linotype", "Book Antiqua", "Georgia", "Times New Roman" }, FontWeight = bold ? 700 : 400, FontItalic = italic,
    };

    Label Text(string text, int size, Font? font = null, Color? colour = null, bool wrap = false)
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

    StyleBoxFlat Box(Color fill, Color border, float width, float margin)
    {
        var box = new StyleBoxFlat { BgColor = fill, BorderColor = border };
        box.SetBorderWidthAll(Math.Max(1, F(width)));
        box.SetCornerRadiusAll(F(4));
        box.SetContentMarginAll(F(margin));
        return box;
    }

    static void Dress(Button button, StyleBox normal, StyleBox hover)
    {
        button.FocusMode = Control.FocusModeEnum.None;
        button.MouseDefaultCursorShape = Control.CursorShape.PointingHand;
        foreach (var name in new[] { "normal", "disabled" }) button.AddThemeStyleboxOverride(name, normal);
        foreach (var name in new[] { "hover", "pressed", "hover_pressed", "focus" }) button.AddThemeStyleboxOverride(name, hover);
    }

    Button Action(string text, Action then)
    {
        var button = new Button { Text = text };
        button.AddThemeFontOverride("font", Bold);
        button.AddThemeFontSizeOverride("font_size", F(16));
        foreach (var colour in new[] { "font_color", "font_hover_color", "font_pressed_color", "font_hover_pressed_color", "font_focus_color" })
            button.AddThemeColorOverride(colour, Ink);
        button.AddThemeColorOverride("font_disabled_color", new Color(Ink, 0.4f));
        Dress(button, Box(Card, new Color(Ink, 0.6f), 1.5f, 5), Box(Picked, Ink, 1.5f, 5));
        button.Pressed += then;
        return button;
    }

    /// <summary>An amount as numbers with their coins, the empty ones left out.</summary>
    void Coins(HBoxContainer row, long copper, int size, Color colour)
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

    HBoxContainer Row(float gap, Control? parent = null)
    {
        var row = new HBoxContainer { MouseFilter = Control.MouseFilterEnum.Ignore };
        row.AddThemeConstantOverride("separation", F(gap));
        parent?.AddChild(row);
        return row;
    }

    static Control Space() => new() { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, MouseFilter = Control.MouseFilterEnum.Ignore };

    // ---- building it ----

    void Build()
    {
        _built = true;
        _root = new Control { MouseFilter = Control.MouseFilterEnum.Pass };
        _root.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        AddChild(_root);
        var sheet = new TextureRect
        {
            Texture = GD.Load<Texture2D>(Art), ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize, StretchMode = TextureRect.StretchModeEnum.Scale,
            Size = Size, MouseFilter = Control.MouseFilterEnum.Stop, TextureFilter = CanvasItem.TextureFilterEnum.Nearest,
        };
        sheet.GuiInput += e => { if (e is InputEventMouseButton { ButtonIndex: MouseButton.Left, Pressed: true }) StartDrag(); };
        _root.AddChild(sheet);
        var page = new VBoxContainer { Position = Body.Position * _s, Size = Body.Size * _s, MouseFilter = Control.MouseFilterEnum.Ignore };
        page.AddThemeConstantOverride("separation", F(3));
        _root.AddChild(page);

        page.AddChild(Text("The Travelling Shop", 27, Bold));
        var line = Row(6, page);
        _until = Text("", 14, Italic, new Color(Ink, 0.75f));
        line.AddChild(_until);
        line.AddChild(Space());
        line.AddChild(Text("her purse:", 15));
        _purse = Row(3, line);

        _shelves = new VBoxContainer { MouseFilter = Control.MouseFilterEnum.Ignore };
        _shelves.AddThemeConstantOverride("separation", F(3));
        page.AddChild(_shelves);

        page.AddChild(new ColorRect { Color = new Color(Ink, 0.45f), CustomMinimumSize = new Vector2(0, F(2)), MouseFilter = Control.MouseFilterEnum.Ignore });
        var detail = Row(10, page);
        _big = Picture(null);
        _big.CustomMinimumSize = Vector2.One * F(84);
        _big.SizeFlagsVertical = Control.SizeFlags.ShrinkBegin;
        detail.AddChild(_big);
        var words = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, MouseFilter = Control.MouseFilterEnum.Ignore };
        words.AddThemeConstantOverride("separation", 0);
        detail.AddChild(words);
        var top = Row(8, words);
        _name = Text("", 20, Bold);
        top.AddChild(_name);
        top.AddChild(Space());
        _price = Row(3, top);
        _kind = Text("", 14, Italic);
        words.AddChild(_kind);
        _about = Text("", 14, Plain, null, wrap: true);
        _about.CustomMinimumSize = new Vector2(0, F(20));
        words.AddChild(_about);
        var buttons = Row(6, page);
        BuyButton = Action("Buy one", () => Buy(1));
        BuyAllButton = Action("Buy all", () => Buy(Offer?.Left ?? 0));
        KeepButton = Action("Keep it for next time", Keep);
        buttons.AddChild(BuyButton);
        buttons.AddChild(BuyAllButton);
        buttons.AddChild(KeepButton);
        _says = Text("", 14, Italic, Bad);
        buttons.AddChild(_says);

        var close = new Button { Position = Cross.Position * _s, Size = Cross.Size * _s, Flat = true, FocusMode = Control.FocusModeEnum.None, MouseDefaultCursorShape = Control.CursorShape.PointingHand };
        foreach (var name in new[] { "normal", "hover", "pressed", "focus" }) close.AddThemeStyleboxOverride(name, new StyleBoxEmpty());
        close.Pressed += Close;
        _root.AddChild(close);

        var timer = new Timer { WaitTime = 1, Autostart = true };          // (her purse may fill while it is open, and the time runs)
        timer.Timeout += () => { if (Showing) Refresh(); };
        AddChild(timer);
    }

    Shop.Offer? Offer => Selected >= 0 && Selected < _her.Shop.Offers.Count ? _her.Shop.Offers[Selected] : null;

    static readonly (string Basket, string Title, int Columns)[] Shelves =
        { ("ordinary", "On the table", 3), ("fine", "Under the glass", 3), (ShopData.Special, "Something special", 1) };

    void Fill()
    {
        foreach (var child in _shelves.GetChildren()) { _shelves.RemoveChild(child); child.QueueFree(); }
        Cards.Clear();
        var offers = _her.Shop.Offers;
        var cards = new Button[offers.Count];
        foreach (var (basket, title, columns) in Shelves)
        {
            var here = Enumerable.Range(0, offers.Count).Where(i => offers[i].Basket == basket && _her.Finds.ById(offers[i].Id) != null).ToList();
            if (here.Count == 0) continue;
            _shelves.AddChild(Text(title, 17, Bold));
            var grid = new GridContainer { Columns = columns, MouseFilter = Control.MouseFilterEnum.Ignore };
            foreach (var gap in new[] { "h_separation", "v_separation" }) grid.AddThemeConstantOverride(gap, F(5));
            _shelves.AddChild(grid);
            var wide = (Body.Size.X * _s - (columns - 1) * F(5)) / columns;
            foreach (var i in here) grid.AddChild(cards[i] = MakeCard(i, offers[i], wide));
        }
        Cards.AddRange(cards.Where(c => c != null));
    }

    /// <summary>A rarity's colour, dark enough to read on parchment.</summary>
    static Color OnPaper(Color colour) => Color.FromHsv(colour.H, Math.Min(1, colour.S * 1.25f), Math.Min(colour.V, colour.S < 0.15f ? 0.28f : 0.5f));

    Button MakeCard(int index, Shop.Offer offer, int wide)
    {
        var find = _her.Finds.ById(offer.Id)!;
        var rarity = OnPaper(_her.Finds.RarityOf(find).Colour);
        var card = new Button { CustomMinimumSize = new Vector2(wide, F(84)) };
        var picked = index == Selected;
        Dress(card, Box(picked ? Picked : Card, picked ? Ink : new Color(rarity, 0.8f), picked ? 2.5f : 1.5f, 0), Box(Picked, picked ? Ink : rarity, picked ? 2.5f : 1.5f, 0));
        card.Pressed += () => Select(index);
        var row = Row(5);
        row.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect, Control.LayoutPresetMode.Minsize, F(5));
        card.AddChild(row);
        var icon = Picture(BodySprite.FindPicture(offer.Id));
        icon.CustomMinimumSize = new Vector2(F(60), F(60));
        row.AddChild(icon);
        if (offer.Left > 1)
        {
            var count = Text($"x{offer.Left}", 15, Bold);
            count.AddThemeColorOverride("font_outline_color", new Color("f6e7bf"));
            count.AddThemeConstantOverride("outline_size", F(6));
            count.HorizontalAlignment = HorizontalAlignment.Right;
            count.VerticalAlignment = VerticalAlignment.Bottom;
            count.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);
            icon.AddChild(count);
        }
        var words = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, Alignment = BoxContainer.AlignmentMode.Center, MouseFilter = Control.MouseFilterEnum.Ignore };
        words.AddThemeConstantOverride("separation", 0);
        row.AddChild(words);
        var name = Text(find.Name, 15, Bold, rarity, wrap: true);
        name.MaxLinesVisible = 2;
        words.AddChild(name);
        var price = Row(3, words);
        if (offer.Left == 0) price.AddChild(Text("sold out", 14, Italic));
        else
        {
            Coins(price, offer.Cost, 14, offer.Cost > _her.Drack.Purse ? Bad : Ink);
            if (offer.Off > 0) price.AddChild(Text($" -{offer.Off}%", 14, Bold, Good));
        }
        // why this one: wanted for something she saves for, or kept back
        var note = offer.Aside ? Text("kept for you", 12, Italic, Kept) : offer.Goal.Length > 0 ? Text("she needs this", 12, Italic, Good)
            : offer.Basket == ShopData.Special && !_her.Collection.Known(offer.Id) ? Text("she has never had one", 12, Italic, Good) : null;
        if (note != null) words.AddChild(note);
        if (offer.Left == 0) row.Modulate = new Color(1, 1, 1, 0.4f);
        return card;
    }

    void ShowDetail()
    {
        var offer = Offer;
        var find = offer == null ? null : _her.Finds.ById(offer.Id);
        _big.Texture = find == null ? null : BodySprite.FindPicture(find.Id);
        BuyButton.Visible = BuyAllButton.Visible = KeepButton.Visible = find != null;
        if (offer == null || find == null) { _name.Text = _kind.Text = _about.Text = ""; return; }
        var rarity = _her.Finds.RarityOf(find);
        var has = _her.Collection.Count(find.Id);
        _name.Text = find.Name;
        _name.AddThemeColorOverride("font_color", OnPaper(rarity.Colour));
        var category = _her.Finds.Categories.FirstOrDefault(c => c.Id == find.Category)?.Name ?? find.Category;
        _kind.Text = $"{rarity.Id}, {category}.  {(has > 0 ? $"She has {has}." : _her.Collection.Known(find.Id) ? "She has none left." : "She has never had one.")}";
        var lines = new List<string>();
        if (offer.Goal.Length > 0) lines.Add($"For the {_her.Finds.ById(offer.Goal)?.Name ?? _her.Finds.CosmeticById(offer.Goal)?.Name ?? offer.Goal} she is saving up for.");
        if (offer.Off > 0) lines.Add($"{offer.Off}% off: it was {Drack.Words(offer.Price)}{(offer.Left > 1 ? " each" : "")}.");
        if (offer.Aside) lines.Add("Kept: it is still here at the next visit.");
        _about.Text = string.Join(" ", lines);
        Coins(_price, offer.Cost, 18, offer.Cost > _her.Drack.Purse ? Bad : Ink);
        if (offer.Left > 1) _price.AddChild(Text("each", 14, Italic));
        BuyButton.Text = offer.Left > 1 ? "Buy one" : "Buy it";
        BuyButton.Disabled = offer.Left == 0 || offer.Cost > _her.Drack.Purse;
        BuyAllButton.Visible = offer.Left > 1;
        BuyAllButton.Text = $"All {offer.Left} for {Drack.Words((long)offer.Cost * offer.Left)}";
        BuyAllButton.Disabled = (long)offer.Cost * offer.Left > _her.Drack.Purse;
        KeepButton.Text = offer.Aside ? "Do not keep it" : "Keep it for next time";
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
        var sale = _her.BuyOffer(Selected, n);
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
        var minutes = Math.Max(1, (int)Math.Ceiling((_her.Shop.Until - _her.Shop.Now()) / 60));
        _until.Text = minutes == 1 ? "here for about a minute more" : $"here for about {minutes} more minutes";
        var state = $"{Selected}|{_her.Drack.Purse}|{_her.Collection.Version}|{string.Join(",", _her.Shop.Offers)}";
        if (state == _state) return;
        _state = state;
        Coins(_purse, _her.Drack.Purse, 17, Ink);
        PurseShown = Drack.Words(_her.Drack.Purse);
        Fill();
        ShowDetail();
    }

    /// <summary>Opens the sheet in the middle of <paramref name="screen"/> (or brings it to the front if it is open).</summary>
    public async void Open(Rect2I screen)
    {
        if (!_her.Shop.IsOpen) return;
        if (!_built) Build();
        if (Showing) { GrabFocus(); return; }
        _her.ShopSheetOpened();
        Selected = 0;
        _says.Text = "";
        _state = "";
        Refresh();
        Position = new Vector2I(screen.Position.X + Math.Max(0, (screen.Size.X - Size.X) / 2), screen.Position.Y + Math.Max(0, (screen.Size.Y - Size.Y) / 2));
        _closing = false;
        _fade?.Kill();
        _root.Modulate = new Color(1, 1, 1, 0);
        Visible = true;
        GrabFocus();
        // as with her other windows: the outline only after the window has drawn a few frames, or it flashes white first
        await ToSignal(RenderingServer.Singleton, RenderingServer.SignalName.FramePostDraw);
        await ToSignal(RenderingServer.Singleton, RenderingServer.SignalName.FramePostDraw);
        if (!Visible || _closing) return;
        var m = Margin * _s - 1;
        MousePassthroughPolygon = new[] { new Vector2(m, m), new Vector2(Size.X - m, m), new Vector2(Size.X - m, Size.Y - m), new Vector2(m, Size.Y - m) };
        Raise?.Invoke(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, GetWindowId()));
        _fade = CreateTween();
        _fade.TweenProperty(_root, "modulate:a", 1f, 0.2);
    }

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
        if (Visible && e is InputEventKey { Pressed: true, Keycode: Key.Escape }) Close();
    }
}
