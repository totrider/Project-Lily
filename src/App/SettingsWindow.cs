using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;
using Lily.Contract;

namespace Lily.App;

/// <summary>
/// The settings sheet: a loose sheet of the contract's parchment in a window of its own, opened from the tray ('Settings...').
/// It holds what would make the contract too long: extra choices and opt-outs (her size, looking things up). What she wears is
/// in her character window's wardrobe. Every change takes effect and is saved at once;
/// there is nothing to sign. Escape or the little cross puts it away; the sheet's free paper drags it.
/// Art and layout: assets/ui/sheet.png and sheet.json (Art/Pipeline/make_scroll.py); words: assets/data/settings.json.
/// </summary>
public partial class SettingsWindow : Window
{
    const string Art = "res://assets/ui/sheet.png", Layout = "res://assets/ui/sheet.json", WordsPath = "res://assets/data/settings.json";

    readonly int _s;                                   // art pixel -> screen pixels
    Rect2I _body = new(16, 14, 170, 208), _closeBox = new(181, 6, 11, 11);
    Vector2I _art = new(200, 236);
    int _margin = 3;
    Godot.Collections.Dictionary _words = new();
    Control _root = null!;
    ScrollContainer _scroll = null!;
    bool _built, _closing;
    Tween? _fade;

    /// <summary>Raises the window above her other always-on-top windows (set by the app; the platform layer does it).</summary>
    public Action<long>? Raise { get; set; }

    public bool Showing => Visible && !_closing;

    /// <summary>Talking with her: whether she may look things up, and the switch for it (set by the app; null = the group is left out).</summary>
    public Func<bool>? LookupOn { get; set; }
    public Action<bool>? SetLookup { get; set; }
    /// <summary>The tick "she may look things up" (for the quiet test; null until the sheet is built with the group).</summary>
    public TickBox? LookupTick { get; private set; }

    /// <summary>Opens the setup wizard for the language model (null = no button).</summary>
    public Action? SetUpChat { get; set; }

    /// <summary>Her own remarks about windows, written by the model, and the switch for it (null = the row is left out).</summary>
    public Func<bool>? RemarksOn { get; set; }
    public Action<bool>? SetRemarks { get; set; }
    public TickBox? RemarksTick { get; private set; }

    /// <summary>The games: whether she may look up a game's Steam tags (once per game; only its app id leaves), and the switch for it (null = the group is left out).</summary>
    public Func<bool>? GameLookupOn { get; set; }
    public Action<bool>? SetGameLookup { get; set; }
    public TickBox? GameLookupTick { get; private set; }

    public SettingsWindow(int screenHeight = 1080)
    {
        _s = screenHeight >= 900 ? 3 : 2;
        if (FileAccess.FileExists(Layout))
        {
            var d = Json.ParseString(FileAccess.GetFileAsString(Layout)).AsGodotDictionary();
            Rect2I Box(string key, Rect2I or)
            {
                if (!d.ContainsKey(key)) return or;
                var a = d[key].AsGodotArray();
                return a.Count == 4 ? new Rect2I(a[0].AsInt32(), a[1].AsInt32(), a[2].AsInt32() - a[0].AsInt32(), a[3].AsInt32() - a[1].AsInt32()) : or;
            }
            if (d.ContainsKey("size") && d["size"].AsGodotArray() is { Count: 2 } size) _art = new Vector2I(size[0].AsInt32(), size[1].AsInt32());
            _body = Box("body", _body);
            _closeBox = Box("close", _closeBox);
            if (d.ContainsKey("margin")) _margin = d["margin"].AsInt32();
        }
        if (FileAccess.FileExists(WordsPath)) _words = Json.ParseString(FileAccess.GetFileAsString(WordsPath)).AsGodotDictionary();
        Visible = false;
        Borderless = true;
        Transparent = true;
        TransparentBg = true;
        AlwaysOnTop = true;
        Unresizable = true;
        Title = Word(_words, "title", "Lily's Settings");
        Size = _art * _s;
        CloseRequested += Close;
    }

    static string Word(Godot.Collections.Dictionary from, string key, string or) => from.ContainsKey(key) ? from[key].AsString() : or;

    /// <summary>A font size at this scale (sizes are written for scale 3, like the contract's).</summary>
    int F(int size) => Mathf.RoundToInt(size * _s / 3f);

    static SystemFont Face(bool bold = false, bool italic = false) => new()
    {
        FontNames = new[] { "Palatino Linotype", "Book Antiqua", "Georgia", "Times New Roman" },
        FontWeight = bold ? 700 : 400,
        FontItalic = italic,
    };

    Label Text(string text, int size, bool bold = false, bool italic = false, HorizontalAlignment align = HorizontalAlignment.Left, bool wrap = true, float alpha = 1f)
    {
        var label = new Label
        {
            Text = text, HorizontalAlignment = align, VerticalAlignment = VerticalAlignment.Center,
            AutowrapMode = wrap ? TextServer.AutowrapMode.WordSmart : TextServer.AutowrapMode.Off,
            SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, MouseFilter = Control.MouseFilterEnum.Ignore,
        };
        label.AddThemeFontOverride("font", Face(bold, italic));
        label.AddThemeFontSizeOverride("font_size", F(size));
        label.AddThemeColorOverride("font_color", new Color(TickBox.Ink, alpha));
        label.AddThemeConstantOverride("line_spacing", 0);
        return label;
    }

    Rect2 Scaled(Rect2I box) => new(box.Position * _s, box.Size * _s);

    void Build()
    {
        _built = true;
        _root = new Control { MouseFilter = Control.MouseFilterEnum.Pass, TextureFilter = CanvasItem.TextureFilterEnum.Nearest };
        _root.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        AddChild(_root);

        var sheet = new TextureRect
        {
            Texture = GD.Load<Texture2D>(Art),
            ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize, StretchMode = TextureRect.StretchModeEnum.Scale,
            Size = Size, MouseFilter = Control.MouseFilterEnum.Stop, TextureFilter = CanvasItem.TextureFilterEnum.Nearest,
        };
        sheet.GuiInput += e => { if (e is InputEventMouseButton { ButtonIndex: MouseButton.Left, Pressed: true }) StartDrag(); };
        _root.AddChild(sheet);

        // the title stays put at the top; only the settings under it scroll (so the bar starts below the little cross)
        var area = Scaled(_body);
        area.Size -= new Vector2(0, 5 * _s);            // ends above the sheet's curled corner
        var page = new VBoxContainer { Position = area.Position, Size = area.Size, MouseFilter = Control.MouseFilterEnum.Ignore };
        page.AddThemeConstantOverride("separation", F(6));
        _root.AddChild(page);
        page.AddChild(Text(Word(_words, "title", "Lily's Settings"), 30, true, false, HorizontalAlignment.Center));
        page.AddChild(Text(Word(_words, "subtitle", ""), 15, false, true, HorizontalAlignment.Center, true, 0.75f));
        var tabStrip = new HBoxContainer { MouseFilter = Control.MouseFilterEnum.Pass };
        tabStrip.AddThemeConstantOverride("separation", F(6));
        page.AddChild(tabStrip);
        var scroll = new ScrollContainer { SizeFlagsVertical = Control.SizeFlags.ExpandFill, HorizontalScrollMode = ScrollContainer.ScrollMode.Disabled, MouseFilter = Control.MouseFilterEnum.Pass };
        var bar = scroll.GetVScrollBar();
        bar.CustomMinimumSize = new Vector2(F(12), 0);
        bar.AddThemeStyleboxOverride("scroll", new StyleBoxFlat { BgColor = new Color(TickBox.Ink, 0.10f), CornerRadiusTopLeft = 3, CornerRadiusTopRight = 3, CornerRadiusBottomLeft = 3, CornerRadiusBottomRight = 3 });
        foreach (var name in new[] { "grabber", "grabber_highlight", "grabber_pressed" })
            bar.AddThemeStyleboxOverride(name, new StyleBoxFlat { BgColor = new Color(TickBox.Ink, 0.5f), CornerRadiusTopLeft = 3, CornerRadiusTopRight = 3, CornerRadiusBottomLeft = 3, CornerRadiusBottomRight = 3 });
        page.AddChild(scroll);
        _scroll = scroll;
        // room on the right: a tick's stroke reaches past its box, and the bar must not lie on it
        var inset = new MarginContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, MouseFilter = Control.MouseFilterEnum.Pass };
        inset.AddThemeConstantOverride("margin_right", F(16));
        scroll.AddChild(inset);
        var pages = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, MouseFilter = Control.MouseFilterEnum.Pass };
        inset.AddChild(pages);
        VBoxContainer NewPage()
        {
            var p = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, MouseFilter = Control.MouseFilterEnum.Pass };
            p.AddThemeConstantOverride("separation", F(6));
            pages.AddChild(p);
            return p;
        }
        var general = NewPage();
        BuildSize(general);
        BuildEffects(general);
        BuildScenes(general);
        BuildGames(general);
        BuildGarden(general);
        ExpeditionSign = BuildSign(general, "sign", "Her signpost", SignRest.Expedition);
        ShopSign = BuildSign(general, "shop_sign", "The shop's sign", SignRest.Shop);
        _tabs.Clear();
        _tabs[GeneralTab] = (general, null!);
        if (Seasons != null)
        {
            var seasons = NewPage();
            BuildSeasons(seasons);
            _tabs[SeasonsTab] = (seasons, null!);
        }
        var chat = NewPage();
        BuildTalking(chat);
        if (chat.GetChildCount() > 0) _tabs[ChatTab] = (chat, null!);
        else chat.QueueFree();
        // one tab needs no strip; with two the strip says which page is showing
        if (_tabs.Count > 1)
        {
            var words = _words.ContainsKey("tabs") ? _words["tabs"].AsGodotDictionary() : new Godot.Collections.Dictionary();
            foreach (var key in _tabs.Keys.ToList())
            {
                var id = key;
                var button = new Button
                {
                    Text = Word(words, id, id == ChatTab ? "Chat" : id == SeasonsTab ? "Seasons" : "General"), Flat = true, ToggleMode = false,
                    FocusMode = Control.FocusModeEnum.None, MouseDefaultCursorShape = Control.CursorShape.PointingHand,
                    SizeFlagsHorizontal = Control.SizeFlags.ExpandFill,
                };
                button.AddThemeFontOverride("font", Face(true));
                button.AddThemeFontSizeOverride("font_size", F(20));
                foreach (var color in new[] { "font_color", "font_hover_color", "font_pressed_color", "font_focus_color" })
                    button.AddThemeColorOverride(color, TickBox.Ink);
                button.Pressed += () => ShowTab(id);
                tabStrip.AddChild(button);
                _tabs[id] = (_tabs[id].Page, button);
            }
        }
        else tabStrip.Visible = false;
        ShowTab(GeneralTab);

        var cross = Scaled(_closeBox.Grow(2));
        var close = new Button { Position = cross.Position, Size = cross.Size, Flat = true, FocusMode = Control.FocusModeEnum.None, MouseDefaultCursorShape = Control.CursorShape.PointingHand };
        foreach (var name in new[] { "normal", "hover", "pressed", "focus" }) close.AddThemeStyleboxOverride(name, new StyleBoxEmpty());
        close.Pressed += Close;
        _root.AddChild(close);
        Mark();
    }

    public const string GeneralTab = "general", SeasonsTab = "seasons", ChatTab = "chat";
    readonly Dictionary<string, (Control Page, Button Button)> _tabs = new();

    /// <summary>The tab showing now ("general", "seasons" or "chat").</summary>
    public string Tab { get; private set; } = GeneralTab;

    /// <summary>Whether the sheet has this tab (the seasons and chat tabs only when the app gave them something to hold).</summary>
    public bool HasTab(string id) => _tabs.ContainsKey(id);

    /// <summary>Shows one page of the sheet. An unknown tab leaves things as they are.</summary>
    public void ShowTab(string id)
    {
        if (!_built || !_tabs.ContainsKey(id)) return;
        Tab = id;
        foreach (var (key, (page, button)) in _tabs)
        {
            page.Visible = key == id;
            if (button == null) continue;
            var on = key == id;
            var style = new StyleBoxFlat
            {
                BgColor = new Color(TickBox.Ink, on ? 0.12f : 0f), BorderColor = new Color(TickBox.Ink, on ? 0.9f : 0.25f),
                BorderWidthBottom = Math.Max(1, F(on ? 3 : 1)),
                ContentMarginTop = F(2), ContentMarginBottom = F(2),
            };
            foreach (var name in new[] { "normal", "hover", "pressed", "focus" }) button.AddThemeStyleboxOverride(name, style);
            button.Modulate = new Color(1, 1, 1, on ? 1f : 0.65f);
        }
        _scroll.ScrollVertical = 0;
    }

    /// <summary>A heading with a thin ink rule under it: the start of a group of settings.</summary>
    void Heading(Container list, string text)
    {
        list.AddChild(new Control { CustomMinimumSize = new Vector2(0, F(8)), MouseFilter = Control.MouseFilterEnum.Ignore });
        list.AddChild(Text(text, 23, true));
        list.AddChild(new ColorRect { Color = new Color(TickBox.Ink, 0.45f), CustomMinimumSize = new Vector2(0, Math.Max(1, F(2))), MouseFilter = Control.MouseFilterEnum.Ignore });
    }

    // ---- her size ----

    /// <summary>The group "How big she is": a tick for fitting her to the screen, else a slider. Saved at once; read when she starts.</summary>
    void BuildSize(Container list)
    {
        var words = _words.ContainsKey("size") ? _words["size"].AsGodotDictionary() : new Godot.Collections.Dictionary();
        Heading(list, Word(words, "heading", "How big she is"));
        var saved = Lily.Body.BodySprite.SavedSize;
        var row = new HBoxContainer { MouseFilter = Control.MouseFilterEnum.Pass };
        row.AddThemeConstantOverride("separation", F(10));
        list.AddChild(row);
        var auto = new TickBox(F(26)) { SizeFlagsVertical = Control.SizeFlags.ShrinkCenter };
        var cell = new CenterContainer { CustomMinimumSize = new Vector2(F(46), 0), MouseFilter = Control.MouseFilterEnum.Pass };
        cell.AddChild(auto);
        row.AddChild(cell);
        row.AddChild(Text(Word(words, "auto", "Fit her to my screen"), 19, true, false, HorizontalAlignment.Left, false));
        var value = Text("", 17, false, true, HorizontalAlignment.Center, false, 0.8f);
        var slider = new HSlider
        {
            MinValue = (int)(Lily.Body.BodySprite.MinSize * 100), MaxValue = (int)(Lily.Body.BodySprite.MaxSize * 100), Step = 5,
            Value = Math.Round((saved ?? Lily.Body.BodySprite.UiFactor) * 100 / 5) * 5,
            CustomMinimumSize = new Vector2(0, F(24)), SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, FocusMode = Control.FocusModeEnum.None,
            Editable = saved != null,
        };
        void Show() => value.Text = auto.Checked ? Word(words, "auto_value", "fitted to the screen") : $"{slider.Value:0}%";
        slider.ValueChanged += _ => { Show(); if (!auto.Checked) Lily.Body.BodySprite.SaveSize((float)slider.Value / 100f); };
        auto.Toggled += on =>
        {
            slider.Editable = !on;
            Lily.Body.BodySprite.SaveSize(on ? null : (float)slider.Value / 100f);
            Show();
        };
        auto.Set(saved == null);
        Show();
        list.AddChild(slider);
        list.AddChild(value);
        list.AddChild(Text(Word(words, "note", "Takes effect the next time she starts."), 13, false, true, HorizontalAlignment.Left, true, 0.7f));
    }

    // ---- performance mode ----

    /// <summary>The tick for performance mode (for the quiet test; null until the sheet is built).</summary>
    public TickBox? EffectsTick { get; private set; }
    /// <summary>The tick for saving memory.</summary>
    public TickBox? MemoryTick { get; private set; }

    void BuildEffects(Container list)
    {
        var words = _words.ContainsKey("effects") ? _words["effects"].AsGodotDictionary() : new Godot.Collections.Dictionary();
        Heading(list, Word(words, "heading", "Confetti and splashes"));
        EffectsTick = NotedTick(list, Word(words, "performance", "Performance mode"), Word(words, "performance_note", ""), Lily.Body.Effects.Set);
        MemoryTick = NotedTick(list, Word(words, "memory", "Save memory"), Word(words, "memory_note", ""), Lily.Body.Ahead.Set);
    }

    /// <summary>A tick with its name and, under it, what it does.</summary>
    TickBox NotedTick(Container list, string name, string note, Action<bool> toggled)
    {
        var row = new HBoxContainer { MouseFilter = Control.MouseFilterEnum.Pass };
        row.AddThemeConstantOverride("separation", F(10));
        list.AddChild(row);
        var tick = new TickBox(F(26)) { SizeFlagsVertical = Control.SizeFlags.ShrinkBegin };
        tick.Toggled += toggled;
        var cell = new CenterContainer { CustomMinimumSize = new Vector2(F(46), 0), MouseFilter = Control.MouseFilterEnum.Pass };
        cell.AddChild(tick);
        row.AddChild(cell);
        var names = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, MouseFilter = Control.MouseFilterEnum.Ignore };
        names.AddThemeConstantOverride("separation", -F(2));
        names.AddChild(Text(name, 19, true));
        names.AddChild(Text(note, 13, false, true, HorizontalAlignment.Left, true, 0.7f));
        row.AddChild(names);
        return tick;
    }

    // ---- picking her up ----

    public Func<bool>? GrabInScenes { get; set; }
    public Action<bool>? SetGrabInScenes { get; set; }
    public TickBox? ScenesTick { get; private set; }

    void BuildScenes(Container list)
    {
        if (GrabInScenes == null || SetGrabInScenes == null) return;
        var words = _words.ContainsKey("scenes") ? _words["scenes"].AsGodotDictionary() : new Godot.Collections.Dictionary();
        Heading(list, Word(words, "heading", "Picking her up"));
        var row = new HBoxContainer { MouseFilter = Control.MouseFilterEnum.Pass };
        row.AddThemeConstantOverride("separation", F(10));
        list.AddChild(row);
        var tick = new TickBox(F(26)) { SizeFlagsVertical = Control.SizeFlags.ShrinkBegin };
        tick.Toggled += on => SetGrabInScenes?.Invoke(on);
        ScenesTick = tick;
        var cell = new CenterContainer { CustomMinimumSize = new Vector2(F(46), 0), MouseFilter = Control.MouseFilterEnum.Pass };
        cell.AddChild(tick);
        row.AddChild(cell);
        var names = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, MouseFilter = Control.MouseFilterEnum.Ignore };
        names.AddThemeConstantOverride("separation", -F(2));
        names.AddChild(Text(Word(words, "grab", "Let me pick her up during scenes"), 19, true));
        names.AddChild(Text(Word(words, "grab_note", ""), 13, false, true, HorizontalAlignment.Left, true, 0.7f));
        row.AddChild(names);
        list.AddChild(new Control { CustomMinimumSize = new Vector2(0, F(10)), MouseFilter = Control.MouseFilterEnum.Ignore });
    }

    // ---- the signs: the one she leaves when she goes on an expedition, and the travelling shop's ----

    /// <summary>One sign's settings: whether it shrinks, how far, and whether it fades.</summary>
    public sealed class SignGroup
    {
        public TickBox ShrinkTick = null!, FadeTick = null!;
        public HSlider Size = null!;
        internal Label Says = null!;
        internal string Words = "";
        internal SignRest How = null!;

        internal void Show()
        {
            ShrinkTick.Set(How.Shrink);
            FadeTick.Set(How.Fade);
            Size.SetValueNoSignal(How.Percent);
            Size.Editable = How.Shrink;
            Size.Modulate = Says.Modulate = new Color(1, 1, 1, How.Shrink ? 1f : 0.4f);
            Says.Text = Words.Replace("{n}", $"{How.Percent}");
        }
    }

    public SignGroup? ExpeditionSign { get; private set; }
    public SignGroup? ShopSign { get; private set; }
    public TickBox? SignShrinkTick => ExpeditionSign?.ShrinkTick;
    public TickBox? SignFadeTick => ExpeditionSign?.FadeTick;
    public HSlider? SignSizeSlider => ExpeditionSign?.Size;

    SignGroup BuildSign(Container list, string wordsKey, string heading, SignRest how)
    {
        var words = _words.ContainsKey(wordsKey) ? _words[wordsKey].AsGodotDictionary() : new Godot.Collections.Dictionary();
        Heading(list, Word(words, "heading", heading));
        var group = new SignGroup { How = how, Words = Word(words, "percent_value", "down to {n}% of its size") };
        TickBox Row(string key, string or, Action<bool> set)
        {
            var row = new HBoxContainer { MouseFilter = Control.MouseFilterEnum.Pass };
            row.AddThemeConstantOverride("separation", F(10));
            list.AddChild(row);
            var tick = new TickBox(F(26)) { SizeFlagsVertical = Control.SizeFlags.ShrinkBegin };
            tick.Toggled += on => { set(on); group.Show(); };
            var cell = new CenterContainer { CustomMinimumSize = new Vector2(F(46), 0), MouseFilter = Control.MouseFilterEnum.Pass };
            cell.AddChild(tick);
            row.AddChild(cell);
            var names = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, MouseFilter = Control.MouseFilterEnum.Ignore };
            names.AddThemeConstantOverride("separation", -F(2));
            names.AddChild(Text(Word(words, key, or), 19, true));
            names.AddChild(Text(Word(words, key + "_note", ""), 13, false, true, HorizontalAlignment.Left, true, 0.7f));
            row.AddChild(names);
            return tick;
        }
        group.ShrinkTick = Row("shrink", "It shrinks after a while", on => how.Set(on, how.Fade));
        group.Says = Text("", 17, false, true, HorizontalAlignment.Center, false, 0.8f);
        group.Size = new HSlider
        {
            MinValue = SignRest.MinPercent, MaxValue = SignRest.MaxPercent, Step = 5, Value = how.Percent,
            CustomMinimumSize = new Vector2(0, F(24)), SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, FocusMode = Control.FocusModeEnum.None,
        };
        group.Size.ValueChanged += v =>
        {
            if ((int)v != how.Percent) how.Set(how.Shrink, how.Fade, (int)v);
            group.Show();
        };
        list.AddChild(group.Size);
        list.AddChild(group.Says);
        group.FadeTick = Row("fade", "It fades after a while", on => how.Set(how.Shrink, on));
        group.Show();
        list.AddChild(new Control { CustomMinimumSize = new Vector2(0, F(10)), MouseFilter = Control.MouseFilterEnum.Ignore });
        return group;
    }

    // ---- talking with her ----

    void BuildTalking(Container list)
    {
        if (LookupOn == null || SetLookup == null) return;
        var words = _words.ContainsKey("talking") ? _words["talking"].AsGodotDictionary() : new Godot.Collections.Dictionary();
        Heading(list, Word(words, "heading", "Talking with her"));
        if (SetUpChat != null)
        {
            var set = new Button { Text = Word(words, "setup", "Her thinking cap (setup)..."), Flat = true, FocusMode = Control.FocusModeEnum.None,
                MouseDefaultCursorShape = Control.CursorShape.PointingHand, Alignment = HorizontalAlignment.Left };
            set.AddThemeFontOverride("font", Face(true));
            set.AddThemeFontSizeOverride("font_size", F(19));
            foreach (var color in new[] { "font_color", "font_hover_color", "font_pressed_color", "font_focus_color" }) set.AddThemeColorOverride(color, TickBox.Ink);
            set.Pressed += () => SetUpChat?.Invoke();
            list.AddChild(set);
        }
        var row = new HBoxContainer { MouseFilter = Control.MouseFilterEnum.Pass };
        row.AddThemeConstantOverride("separation", F(10));
        list.AddChild(row);
        var tick = new TickBox(F(26)) { SizeFlagsVertical = Control.SizeFlags.ShrinkBegin };
        tick.Toggled += on => SetLookup?.Invoke(on);
        LookupTick = tick;
        var cell = new CenterContainer { CustomMinimumSize = new Vector2(F(46), 0), MouseFilter = Control.MouseFilterEnum.Pass };
        cell.AddChild(tick);
        row.AddChild(cell);
        var names = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, MouseFilter = Control.MouseFilterEnum.Ignore };
        names.AddThemeConstantOverride("separation", -F(2));
        names.AddChild(Text(Word(words, "lookup", "She may look things up"), 19, true));
        names.AddChild(Text(Word(words, "lookup_note", ""), 13, false, true, HorizontalAlignment.Left, true, 0.7f));
        row.AddChild(names);
        if (RemarksOn == null || SetRemarks == null) return;
        list.AddChild(new Control { CustomMinimumSize = new Vector2(0, F(10)), MouseFilter = Control.MouseFilterEnum.Ignore });
        var second = new HBoxContainer { MouseFilter = Control.MouseFilterEnum.Pass };
        second.AddThemeConstantOverride("separation", F(10));
        list.AddChild(second);
        var own = new TickBox(F(26)) { SizeFlagsVertical = Control.SizeFlags.ShrinkBegin };
        own.Toggled += on => SetRemarks?.Invoke(on);
        RemarksTick = own;
        var box = new CenterContainer { CustomMinimumSize = new Vector2(F(46), 0), MouseFilter = Control.MouseFilterEnum.Pass };
        box.AddChild(own);
        second.AddChild(box);
        var label = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, MouseFilter = Control.MouseFilterEnum.Ignore };
        label.AddThemeConstantOverride("separation", -F(2));
        label.AddChild(Text(Word(words, "remarks", "She thinks up her own remarks"), 19, true));
        label.AddChild(Text(Word(words, "remarks_note", ""), 13, false, true, HorizontalAlignment.Left, true, 0.7f));
        second.AddChild(label);
    }

    // ---- the games she sees ----

    public Func<bool>? PlantsOn { get; set; }
    public Action<bool>? SetPlants { get; set; }
    public TickBox? PlantsTick { get; private set; }
    public Func<bool>? MeteorsOn { get; set; }
    public Action<bool>? SetMeteors { get; set; }
    public TickBox? MeteorsTick { get; private set; }
    public Func<bool>? WalkersOn { get; set; }
    public Action<bool>? SetWalkers { get; set; }
    public TickBox? WalkersTick { get; private set; }

    void BuildGarden(Container list)
    {
        if (PlantsOn == null || SetPlants == null) return;
        var words = _words.ContainsKey("garden") ? _words["garden"].AsGodotDictionary() : new Godot.Collections.Dictionary();
        Heading(list, Word(words, "heading", "The garden"));
        var row = new HBoxContainer { MouseFilter = Control.MouseFilterEnum.Pass };
        row.AddThemeConstantOverride("separation", F(10));
        list.AddChild(row);
        var tick = new TickBox(F(26)) { SizeFlagsVertical = Control.SizeFlags.ShrinkBegin };
        tick.Toggled += on => SetPlants?.Invoke(on);
        PlantsTick = tick;
        var cell = new CenterContainer { CustomMinimumSize = new Vector2(F(46), 0), MouseFilter = Control.MouseFilterEnum.Pass };
        cell.AddChild(tick);
        row.AddChild(cell);
        var names = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, MouseFilter = Control.MouseFilterEnum.Ignore };
        names.AddThemeConstantOverride("separation", -F(2));
        names.AddChild(Text(Word(words, "plants", "Plants may sprout on the taskbar"), 19, true));
        names.AddChild(Text(Word(words, "plants_note", ""), 13, false, true, HorizontalAlignment.Left, true, 0.7f));
        row.AddChild(names);
        if (MeteorsOn != null && SetMeteors != null)
        {
            row = new HBoxContainer { MouseFilter = Control.MouseFilterEnum.Pass };
            row.AddThemeConstantOverride("separation", F(10));
            list.AddChild(row);
            tick = new TickBox(F(26)) { SizeFlagsVertical = Control.SizeFlags.ShrinkBegin };
            tick.Toggled += on => SetMeteors?.Invoke(on);
            MeteorsTick = tick;
            cell = new CenterContainer { CustomMinimumSize = new Vector2(F(46), 0), MouseFilter = Control.MouseFilterEnum.Pass };
            cell.AddChild(tick);
            row.AddChild(cell);
            names = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, MouseFilter = Control.MouseFilterEnum.Ignore };
            names.AddThemeConstantOverride("separation", -F(2));
            names.AddChild(Text(Word(words, "meteors", "Meteors may come down"), 19, true));
            names.AddChild(Text(Word(words, "meteors_note", ""), 13, false, true, HorizontalAlignment.Left, true, 0.7f));
            row.AddChild(names);
        }
        if (WalkersOn != null && SetWalkers != null)
        {
            row = new HBoxContainer { MouseFilter = Control.MouseFilterEnum.Pass };
            row.AddThemeConstantOverride("separation", F(10));
            list.AddChild(row);
            tick = new TickBox(F(26)) { SizeFlagsVertical = Control.SizeFlags.ShrinkBegin };
            tick.Toggled += on => SetWalkers?.Invoke(on);
            WalkersTick = tick;
            cell = new CenterContainer { CustomMinimumSize = new Vector2(F(46), 0), MouseFilter = Control.MouseFilterEnum.Pass };
            cell.AddChild(tick);
            row.AddChild(cell);
            names = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, MouseFilter = Control.MouseFilterEnum.Ignore };
            names.AddThemeConstantOverride("separation", -F(2));
            names.AddChild(Text(Word(words, "walkers", "A walking treasure chest may visit"), 19, true));
            names.AddChild(Text(Word(words, "walkers_note", ""), 13, false, true, HorizontalAlignment.Left, true, 0.7f));
            row.AddChild(names);
        }
        list.AddChild(new Control { CustomMinimumSize = new Vector2(0, F(10)), MouseFilter = Control.MouseFilterEnum.Ignore });
    }

    void BuildGames(Container list)
    {
        if (GameLookupOn == null || SetGameLookup == null) return;
        var words = _words.ContainsKey("games") ? _words["games"].AsGodotDictionary() : new Godot.Collections.Dictionary();
        Heading(list, Word(words, "heading", "The games you play"));
        var row = new HBoxContainer { MouseFilter = Control.MouseFilterEnum.Pass };
        row.AddThemeConstantOverride("separation", F(10));
        list.AddChild(row);
        var tick = new TickBox(F(26)) { SizeFlagsVertical = Control.SizeFlags.ShrinkBegin };
        tick.Toggled += on => SetGameLookup?.Invoke(on);
        GameLookupTick = tick;
        var cell = new CenterContainer { CustomMinimumSize = new Vector2(F(46), 0), MouseFilter = Control.MouseFilterEnum.Pass };
        cell.AddChild(tick);
        row.AddChild(cell);
        var names = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, MouseFilter = Control.MouseFilterEnum.Ignore };
        names.AddThemeConstantOverride("separation", -F(2));
        names.AddChild(Text(Word(words, "lookup", "She may look up a game's tags"), 19, true));
        names.AddChild(Text(Word(words, "lookup_note", ""), 13, false, true, HorizontalAlignment.Left, true, 0.7f));
        row.AddChild(names);
        list.AddChild(new Control { CustomMinimumSize = new Vector2(0, F(10)), MouseFilter = Control.MouseFilterEnum.Ignore });
    }

    /// <summary>The marks follow what is saved.</summary>
    void Mark()
    {
        EffectsTick?.Set(Lily.Body.Effects.Light);
        MemoryTick?.Set(Lily.Body.Ahead.Save);
        MarkSeasons();
        ExpeditionSign?.Show();
        ShopSign?.Show();
        if (LookupOn != null) LookupTick?.Set(LookupOn());
        if (RemarksOn != null) RemarksTick?.Set(RemarksOn());
        if (GameLookupOn != null) GameLookupTick?.Set(GameLookupOn());
        if (GrabInScenes != null) ScenesTick?.Set(GrabInScenes());
        if (PlantsOn != null) PlantsTick?.Set(PlantsOn());
        if (MeteorsOn != null) MeteorsTick?.Set(MeteorsOn());
        if (WalkersOn != null) WalkersTick?.Set(WalkersOn());
    }

    // ---- opening and closing ----

    /// <summary>Opens the sheet in the middle of <paramref name="screen"/> (or brings it to the front if it is open).</summary>
    public async void Open(Rect2I screen)
    {
        if (!_built) Build();
        if (Showing) { GrabFocus(); return; }
        Mark();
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
        var m = _margin * _s - 1;
        MousePassthroughPolygon = new[] { new Vector2(m, m), new Vector2(Size.X - m, m), new Vector2(Size.X - m, Size.Y - m), new Vector2(m, Size.Y - m) };
        if (Raise != null) Raise(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, GetWindowId()));
        _fade = CreateTween();
        _fade.TweenProperty(_root, "modulate:a", 1f, 0.2);
    }

    /// <summary>For looking at the sheet without the mouse: the list scrolled to its end (or back to its start).</summary>
    public void ScrollToEnd(bool end = true)
    {
        if (_built) _scroll.ScrollVertical = end ? (int)_scroll.GetVScrollBar().MaxValue : 0;
    }

    public void Close()
    {
        if (!Visible || _closing) return;
        _closing = true;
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
