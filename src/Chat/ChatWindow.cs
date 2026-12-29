using System;
using System.Collections.Generic;
using System.Text;
using Godot;
using Lily.Contract;

namespace Lily.Chat;

/// <summary>
/// The note for talking with her: a sheet of the contract's parchment in a window of its own, with the conversation above and
/// a line to write on below. Enter sends, Escape (or the little cross) puts the note away. It is the one window of hers that
/// takes the keyboard, and only because the user opened it. The sheet can be dragged by its edge. The conversation itself is
/// the <see cref="ChatDirector"/>'s; the note only shows it, and it is kept (in memory) while the note is put away.
/// Art and layout: assets/ui/note.png and note.json (Art/Pipeline/make_scroll.py).
/// </summary>
public partial class ChatWindow : Window
{
    const string Art = "res://assets/ui/note.png", Layout = "res://assets/ui/note.json";
    const int MaxEntries = 40;

    readonly ChatDirector _director;
    readonly ChatConfig _config;
    readonly int _s;                                   // art pixel -> screen pixels
    Rect2I _textBox = new(8, 8, 174, 117), _inputBox = new(8, 130, 168, 14), _closeBox = new(183, 5, 11, 11);
    Vector2I _art = new(200, 150);
    int _margin = 3;

    enum Kind { You, Her, Hint, Source }
    readonly List<(Kind Kind, string Text)> _entries = new();
    int _pending = -1;                                 // her line that is still being written
    Control _root = null!;
    RichTextLabel _text = null!;
    LineEdit _input = null!;
    bool _built, _closing;
    string _greeting = "";

    /// <summary>The greeting an empty note shows now.</summary>
    public string Greeting => _greeting;
    Tween? _fade;

    /// <summary>Raises the window above her other always-on-top windows (set by the app; the platform layer does it).</summary>
    public Action<long>? Raise { get; set; }

    /// <summary>The model is not there (null or false = it is), and what opens the setup wizard: a link stands on the note then.</summary>
    public Func<bool>? NeedsSetup { get; set; }
    public Action? SetUp { get; set; }

    /// <summary>The note was opened / has been put away.</summary>
    public event Action? Opened;
    public event Action? Closed;

    public bool Showing => Visible && !_closing;

    /// <summary>What stands on the note, as plain text (for tests).</summary>
    public string Transcript => _built ? _text.GetParsedText() : "";

    /// <summary>What is on the writing line.</summary>
    public string Written { get => _built ? _input.Text : ""; set { if (_built) _input.Text = value; } }

    public ChatWindow(ChatDirector director, ChatConfig config, int screenHeight = 1080)
    {
        _director = director;
        _config = config;
        _s = screenHeight >= 900 ? 3 : 2;
        ReadLayout();
        Visible = false;
        Borderless = true;
        Transparent = true;
        TransparentBg = true;
        AlwaysOnTop = true;
        Unresizable = true;
        Title = config.WindowTitle;
        Size = _art * _s;
        CloseRequested += Close;
        _director.Asked += OnAsked;
        _director.LookingUp += OnLookingUp;
        _director.Writing += OnWriting;
        _director.Answered += OnAnswered;
    }

    void ReadLayout()
    {
        if (!FileAccess.FileExists(Layout)) return;
        var d = Json.ParseString(FileAccess.GetFileAsString(Layout)).AsGodotDictionary();
        Rect2I Box(string key, Rect2I or)
        {
            if (!d.ContainsKey(key)) return or;
            var a = d[key].AsGodotArray();
            return a.Count == 4 ? new Rect2I(a[0].AsInt32(), a[1].AsInt32(), a[2].AsInt32() - a[0].AsInt32(), a[3].AsInt32() - a[1].AsInt32()) : or;
        }
        if (d.ContainsKey("size") && d["size"].AsGodotArray() is { Count: 2 } size) _art = new Vector2I(size[0].AsInt32(), size[1].AsInt32());
        _textBox = Box("text", _textBox);
        _inputBox = Box("input", _inputBox);
        _closeBox = Box("close", _closeBox);
        if (d.ContainsKey("margin")) _margin = d["margin"].AsInt32();
    }

    /// <summary>A font size at this scale (sizes are written for scale 3, like the contract's).</summary>
    int F(int size) => Mathf.RoundToInt(size * _s / 3f);

    static SystemFont Face(bool bold = false, bool italic = false) => new()
    {
        FontNames = new[] { "Palatino Linotype", "Book Antiqua", "Georgia", "Times New Roman" },
        FontWeight = bold ? 700 : 400,
        FontItalic = italic,
    };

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
            ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
            StretchMode = TextureRect.StretchModeEnum.Scale,
            Size = Size,
            MouseFilter = Control.MouseFilterEnum.Stop,
            TextureFilter = CanvasItem.TextureFilterEnum.Nearest,
        };
        // the sheet's free paper (its edge, the gap above the writing line) moves the note
        sheet.GuiInput += e => { if (e is InputEventMouseButton { ButtonIndex: MouseButton.Left, Pressed: true }) StartDrag(); };
        _root.AddChild(sheet);

        var area = Scaled(_textBox);
        _text = new RichTextLabel
        {
            Position = area.Position, Size = area.Size,
            BbcodeEnabled = true, ScrollActive = true, ScrollFollowing = true, SelectionEnabled = true,
            FocusMode = Control.FocusModeEnum.None, ContextMenuEnabled = false,
        };
        _text.AddThemeFontOverride("normal_font", Face());
        _text.AddThemeFontOverride("bold_font", Face(true));
        _text.AddThemeFontOverride("italics_font", Face(false, true));
        _text.AddThemeFontOverride("bold_italics_font", Face(true, true));
        foreach (var name in new[] { "normal_font_size", "bold_font_size", "italics_font_size", "bold_italics_font_size" }) _text.AddThemeFontSizeOverride(name, F(18));
        _text.AddThemeColorOverride("default_color", TickBox.Ink);
        _text.AddThemeColorOverride("selection_color", new Color(TickBox.Ink, 0.22f));
        _text.AddThemeConstantOverride("line_separation", F(2));
        _text.AddThemeStyleboxOverride("normal", new StyleBoxEmpty());
        _text.AddThemeStyleboxOverride("focus", new StyleBoxEmpty());
        var bar = _text.GetVScrollBar();
        bar.CustomMinimumSize = new Vector2(F(12), 0);
        bar.AddThemeStyleboxOverride("scroll", new StyleBoxFlat { BgColor = new Color(TickBox.Ink, 0.10f), CornerRadiusTopLeft = 3, CornerRadiusTopRight = 3, CornerRadiusBottomLeft = 3, CornerRadiusBottomRight = 3 });
        foreach (var name in new[] { "grabber", "grabber_highlight", "grabber_pressed" })
            bar.AddThemeStyleboxOverride(name, new StyleBoxFlat { BgColor = new Color(TickBox.Ink, 0.5f), CornerRadiusTopLeft = 3, CornerRadiusTopRight = 3, CornerRadiusBottomLeft = 3, CornerRadiusBottomRight = 3 });
        _text.MetaClicked += meta => { if (meta.AsString() == "setup") SetUp?.Invoke(); };
        _root.AddChild(_text);

        var line = Scaled(_inputBox);
        _input = new LineEdit
        {
            Position = line.Position, Size = line.Size,
            PlaceholderText = _config.Placeholder, MaxLength = _director.MaxQuestion,
            ContextMenuEnabled = false, CaretBlink = true, Flat = true,
            KeepEditingOnTextSubmit = true,            // Enter sends and the line stays ready for the next question
        };
        _input.AddThemeFontOverride("font", Face());
        _input.AddThemeFontSizeOverride("font_size", F(18));
        _input.AddThemeColorOverride("font_color", TickBox.Ink);
        _input.AddThemeColorOverride("font_placeholder_color", new Color(TickBox.Ink, 0.72f));
        _input.AddThemeColorOverride("caret_color", TickBox.Ink);
        _input.AddThemeColorOverride("selection_color", new Color(TickBox.Ink, 0.22f));
        foreach (var name in new[] { "normal", "focus", "read_only" }) _input.AddThemeStyleboxOverride(name, new StyleBoxEmpty());
        _input.TextSubmitted += Submit;
        _root.AddChild(_input);

        var cross = Scaled(_closeBox.Grow(2));
        var close = new Button { Position = cross.Position, Size = cross.Size, Flat = true, FocusMode = Control.FocusModeEnum.None, MouseDefaultCursorShape = Control.CursorShape.PointingHand };
        foreach (var name in new[] { "normal", "hover", "pressed", "focus" }) close.AddThemeStyleboxOverride(name, new StyleBoxEmpty());
        close.Pressed += Close;
        _root.AddChild(close);
        _greeting = _config.PickGreeting();
        Render();
    }

    // ---- opening and closing -------------------------------------------------------------------

    /// <summary>Where the note goes: beside her head, on the side with more room, inside the screen.</summary>
    public Vector2I PlaceFor(Vector2I head, Rect2I screen)
    {
        const int gap = 70;
        var x = head.X < screen.Position.X + screen.Size.X / 2 ? head.X + gap : head.X - gap - Size.X;
        var y = head.Y - Size.Y / 2;
        return new Vector2I(Mathf.Clamp(x, screen.Position.X, Math.Max(screen.Position.X, screen.End.X - Size.X)),
            Mathf.Clamp(y, screen.Position.Y, Math.Max(screen.Position.Y, screen.End.Y - Size.Y)));
    }

    /// <summary>Opens the note beside her (<paramref name="head"/> = the top of her head on the desktop) and takes the keyboard.</summary>
    public async void Open(Vector2I head, Rect2I screen)
    {
        if (!_built) Build();
        if (Showing)
        {
            GrabFocus();
            _input.GrabFocus();
            return;
        }
        Position = PlaceFor(head, screen);
        if (_entries.Count == 0) _greeting = _config.PickGreeting();      // an empty note greets with a new line each time
        Render();
        _closing = false;
        _fade?.Kill();
        _root.Modulate = new Color(1, 1, 1, 0);
        Visible = true;
        GrabFocus();
        _input.GrabFocus();
        Opened?.Invoke();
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

    /// <summary>Puts the note away. A question still in the air is dropped; the conversation so far is kept.</summary>
    public void Close()
    {
        if (!Visible || _closing) return;
        _closing = true;
        if (_director.Busy)
        {
            _director.Cancel();
            if (_pending >= 0 && _pending < _entries.Count)
            {
                _entries.RemoveAt(_pending);
                if (_pending > 0 && _entries[_pending - 1].Kind == Kind.You) _entries.RemoveAt(_pending - 1);   // and the question nobody answered
            }
            _pending = -1;
            Render();
        }
        _fade?.Kill();
        _fade = CreateTween();
        _fade.TweenProperty(_root, "modulate:a", 0f, 0.2);
        _fade.TweenCallback(Callable.From(() =>
        {
            _closing = false;
            Visible = false;
            Closed?.Invoke();
        }));
    }

    public override void _Input(InputEvent e)
    {
        if (Visible && e is InputEventKey { Pressed: true, Keycode: Key.Escape }) Close();
    }

    // ---- the conversation ----------------------------------------------------------------------

    /// <summary>Sends what is written (Enter does this). Nothing happens while she is still answering: the line stays as it is.</summary>
    public void Submit(string text)
    {
        if (!_built || _director.Busy || string.IsNullOrWhiteSpace(text)) return;
        _input.Clear();
        if (Visible && !_input.HasFocus()) _input.GrabFocus();
        _ = _director.Ask(text);
    }

    void OnAsked(string question)
    {
        _entries.Add((Kind.You, question));
        _entries.Add((Kind.Her, _config.Thinking));
        _pending = _entries.Count - 1;
        Render();
    }

    void OnLookingUp(string words)
    {
        if (_pending < 0) return;
        _entries[_pending] = (Kind.Her, _config.LookingUp);
        Render();
    }

    void OnWriting(string soFar)
    {
        if (_pending < 0 || soFar.Length == 0) return;
        _entries[_pending] = (Kind.Her, soFar);
        Render();
    }

    void OnAnswered(ChatTurn turn)
    {
        if (_pending >= 0) _entries[_pending] = (Kind.Her, turn.Answer);
        else _entries.Add((Kind.Her, turn.Answer));
        _pending = -1;
        if (turn.Hint.Length > 0) _entries.Add((Kind.Hint, turn.Hint));
        if (turn.Source.Length > 0) _entries.Add((Kind.Source, _config.LookedUp.Replace("{source}", turn.Source)));
        Render();
    }

    /// <summary>What stands on the note may have changed (the setup ended).</summary>
    public void Redraw() => Render();

    /// <summary>Wipes the note (her memory of the conversation is the director's to forget).</summary>
    public void Clear()
    {
        _entries.Clear();
        _pending = -1;
        _greeting = _config.PickGreeting();
        Render();
    }

    void Render()
    {
        if (!_built) return;
        while (_entries.Count > MaxEntries && _pending != 0) { _entries.RemoveAt(0); if (_pending > 0) _pending--; }
        var b = new StringBuilder();
        if (_entries.Count == 0 && _greeting.Length > 0)
            b.Append("[color=#5c4631][i]").Append(Plain(_greeting)).Append("[/i][/color]");
        foreach (var (kind, text) in _entries)
        {
            // a thin tan line sets each new question apart from the answer before it
            if (b.Length > 0) b.Append(kind == Kind.You ? $"\n[hr height={Math.Max(1, _s - 1)} width=96% color=#b8956a]\n" : "\n");
            switch (kind)
            {
                case Kind.You:
                    b.Append("[color=#5c4631][i]").Append(Plain(_config.YouLabel)).Append(": ").Append(Plain(text)).Append("[/i][/color]");
                    break;
                case Kind.Her:
                    b.Append("[b]").Append(Plain(_config.HerLabel)).Append(":[/b] ").Append(Plain(text));
                    break;
                case Kind.Source:      // small and faint: where the facts of the answer above came from
                    b.Append("[font_size=").Append(F(13)).Append("][color=#8a7355][i]").Append(Plain(text)).Append("[/i][/color][/font_size]");
                    break;
                default:
                    b.Append("[font_size=").Append(F(14)).Append("][color=#8a2f2f][i]").Append(Plain(text)).Append("[/i][/color][/font_size]");
                    break;
            }
        }
        if (NeedsSetup?.Invoke() == true)
            b.Append(b.Length > 0 ? "\n" : "").Append("[url=setup][b]").Append(Plain(_config.SetupLink)).Append("[/b][/url]");
        _text.Text = b.ToString();
    }

    /// <summary>Text shown as it is: nothing in it is read as formatting.</summary>
    static string Plain(string text) => text.Replace("[", "[lb]");
}
