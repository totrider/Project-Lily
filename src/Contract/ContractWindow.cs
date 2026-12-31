using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Contract;

/// <summary>
/// The contract: a parchment scroll in a window of its own. The clauses come from assets/data/contract.json; the tick boxes, the
/// mischief choice and the drawn signature are saved in her user data folder. A quill fades in and follows the pointer while it is
/// over the scroll.
/// </summary>
public partial class ContractWindow : Window
{
    const int ArtW = 224, ArtH = 280;                 // the scroll's art size (make_scroll.py); drawn at an integer scale
    const string Dir = "res://assets/ui/";
    const int QuillW = 20, QuillH = 42;                // the quill's art size (make_scroll.py)

    readonly ContractText _text;
    readonly string? _statePath;
    readonly int _s;                                  // art pixel -> screen pixels

    public ContractState State { get; private set; }

    /// <summary>What she calls the user and other people, as chosen on this scroll (see <see cref="Contract.Names"/>).</summary>
    public Names Names { get; }

    /// <summary>The signature line (built when the scroll is first opened).</summary>
    public SignaturePad Pad => _pad;

    /// <summary>A clause's box or choice was changed (clause id).</summary>
    public event Action<string>? ClauseChanged;
    public event Action? SignedEvent;
    /// <summary>A written-on line (the town) was finished: enter pressed or the line lost focus. Not raised per key.</summary>
    public event Action<string>? FieldChanged;
    /// <summary>A signed contract was torn up to be signed again.</summary>
    public event Action? RevisedEvent;
    /// <summary>The scroll was closed without signing.</summary>
    public event Action? ClosedEarly;

    Control _root = null!, _stage = null!;
    VScrollBar _bar = null!;
    float _barAlpha;
    bool _barForce;                                    // (demo) keep the scrollbar showing
    ScrollContainer _scroll = null!;
    SignaturePad _pad = null!;
    Control _stamps = null!;                           // the column beside the signature line where the seal and claw print go
    Button _reviseButton = null!;
    Button _sealButton = null!, _clearButton = null!, _closeButton = null!;
    QuillWindow _quillWin = null!;
    bool _quillOn;
    Vector2 _quillPos;

    /// <summary>Raises one of her windows above the other always-on-top ones (set by the app; the platform layer does it).</summary>
    public Action<long>? Raise { get; set; }
    Control _adultLayer = null!;
    string _pendingAdult = "";
    bool _built, _over, _ready;
    readonly Dictionary<string, TickBox> _ticks = new();
    readonly Dictionary<string, (string Id, LineEdit Edit)> _fields = new();   // by clause id
    readonly Dictionary<string, Dictionary<string, TickBox>> _choices = new();
    readonly Dictionary<string, (ContractClause Clause, Button Button, Control List)> _selects = new();   // by select id
    readonly List<(Label Label, string Raw)> _worded = new();                  // text that holds name tokens: rewritten when the names change
    static ImageTexture? _noCursor;

    public ContractWindow(ContractText text, string? statePath = null, int screenHeight = 1080)
    {
        _text = text;
        _statePath = statePath;
        State = ContractState.LoadOrNew(text, statePath);
        Names = new Names(text, () => State);
        _s = screenHeight >= ArtH * 3 + 40 ? 3 : 2;
        Visible = false;
        Borderless = true;
        Transparent = true;
        TransparentBg = true;
        AlwaysOnTop = true;
        Unresizable = true;
        Title = "Lily's contract";
        Size = new Vector2I(ArtW * _s, ArtH * _s);
        SetProcess(false);
        CloseRequested += Dismiss;
        MouseEntered += () => { _over = true; HideCursor(true); RaiseQuill(); };
        MouseExited += () => { _over = false; HideCursor(false); };
        FocusEntered += RaiseQuill;
    }

    /// <summary>The words of one font size at this scale (sizes are written for scale 3).</summary>
    int F(int size) => Mathf.RoundToInt(size * _s / 3f);

    /// <summary>For looking at the scroll without touching the real contract: some boxes ticked, and (with <paramref name="signed"/>) a signature, scrolled to the end.</summary>
    public async void Demo(Rect2I screen, bool signed)
    {
        Open(screen);
        SetTick("windows", true);
        SetTick("games", true);
        SetTick("weather", true);
        SetChoice("mischief", "gremlin");
        _barForce = true;
        if (!signed) return;
        await ToSignal(GetTree().CreateTimer(0.3), SceneTreeTimer.SignalName.Timeout);
        _pad.SetStrokes(new[]
        {
            new List<Vector2> { new(0.08f, 0.62f), new(0.14f, 0.3f), new(0.22f, 0.6f), new(0.3f, 0.28f), new(0.38f, 0.58f), new(0.5f, 0.42f), new(0.62f, 0.5f) },
            new List<Vector2> { new(0.12f, 0.8f), new(0.4f, 0.74f), new(0.66f, 0.8f) },
        });
        Sign();
        await ToSignal(GetTree().CreateTimer(0.2), SceneTreeTimer.SignalName.Timeout);
        _scroll.ScrollVertical = int.MaxValue / 2;
    }

    // ---- opening and closing -------------------------------------------------------------------

    public async void Open(Rect2I screen)
    {
        if (!_built) Build();
        Position = screen.Position + (screen.Size - Size) / 2;
        _ready = false;
        _closing = false;
        _fade?.Kill();
        _root.Modulate = new Color(1, 1, 1, 0);
        Visible = true;
        SetProcess(true);
        GrabFocus();
        _quillWin.Park();
        _quillWin.Visible = true;
        // as with Lily's own window: give the window outline only after it has drawn a few frames, or it flashes white first
        await ToSignal(RenderingServer.Singleton, RenderingServer.SignalName.FramePostDraw);
        await ToSignal(RenderingServer.Singleton, RenderingServer.SignalName.FramePostDraw);
        var w = Size.X;
        var h = Size.Y;
        var roll = 14 * _s;
        var inset = 6 * _s;
        MousePassthroughPolygon = new[]
        {
            new Vector2(0, 0), new Vector2(w, 0), new Vector2(w, roll), new Vector2(w - inset, roll), new Vector2(w - inset, h - roll),
            new Vector2(w, h - roll), new Vector2(w, h), new Vector2(0, h), new Vector2(0, h - roll), new Vector2(inset, h - roll),
            new Vector2(inset, roll), new Vector2(0, roll),
        };
        _ready = true;
        _fade = CreateTween();
        _fade.TweenProperty(_root, "modulate:a", 1f, 0.25);
    }

    bool _closing;
    Tween? _fade;

    /// <summary>Closes the scroll by fading it (and the quill) out first.</summary>
    /// <summary>Closes the scroll (Later / Done / Escape do the same).</summary>
    public void Close() => Dismiss();

    void Dismiss()
    {
        if (!Visible || _closing) return;
        _closing = true;
        HideCursor(false);
        _quillOn = false;
        _quillWin.FadeTo(0f);
        _fade?.Kill();
        _fade = CreateTween();
        _fade.TweenProperty(_root, "modulate:a", 0f, 0.3);
        _fade.TweenCallback(Callable.From(FinishClose));
    }

    void FinishClose()
    {
        _closing = false;
        if (_built) { _quillWin.Park(); _quillWin.Visible = false; }
        Visible = false;
        SetProcess(false);
        if (!State.Signed)
        {
            _pad.SetStrokes(new List<List<Vector2>>());
            ResetChoices();                     // closed without signing: nothing was agreed, so the scroll starts blank next time
            ClosedEarly?.Invoke();
        }
    }

    public override void _Input(InputEvent e)
    {
        if (Visible && e is InputEventKey { Pressed: true, Keycode: Key.Escape } && !_adultLayer.Visible) Dismiss();
    }

    // ---- building the scroll ---------------------------------------------------------------------

    static SystemFont Face(bool bold = false, bool italic = false) => new()
    {
        FontNames = new[] { "Palatino Linotype", "Book Antiqua", "Georgia", "Times New Roman" },
        FontWeight = bold ? 700 : 400,
        FontItalic = italic,
    };

    Label Text(string text, int size, bool bold = false, bool italic = false, HorizontalAlignment align = HorizontalAlignment.Left, bool wrap = true)
    {
        var l = new Label
        {
            Text = text,
            HorizontalAlignment = align,
            AutowrapMode = wrap ? TextServer.AutowrapMode.WordSmart : TextServer.AutowrapMode.Off,
            SizeFlagsHorizontal = wrap ? Control.SizeFlags.ExpandFill : Control.SizeFlags.ShrinkBegin,
            MouseFilter = Control.MouseFilterEnum.Ignore,
        };
        l.AddThemeFontOverride("font", Face(bold, italic));
        l.AddThemeFontSizeOverride("font_size", F(size));
        l.AddThemeColorOverride("font_color", TickBox.Ink);
        l.AddThemeConstantOverride("line_spacing", F(2));
        return l;
    }

    /// <summary>Text from the contract's words: name tokens are filled in, and filled in again when the names change.</summary>
    Label Words(string raw, int size, bool bold = false, bool italic = false, HorizontalAlignment align = HorizontalAlignment.Left)
    {
        var l = Text(Names.Fill(raw), size, bold, italic, align);
        if (raw.Contains('{')) _worded.Add((l, raw));
        return l;
    }

    void RefreshWords()
    {
        foreach (var (label, raw) in _worded) label.Text = Names.Fill(raw);
    }

    Button Btn(string text, Action onPress, bool small = false)
    {
        var b = new Button { Text = text, FocusMode = Control.FocusModeEnum.None, MouseDefaultCursorShape = Control.CursorShape.PointingHand };
        b.AddThemeFontOverride("font", Face(!small));
        b.AddThemeFontSizeOverride("font_size", F(small ? 15 : 17));
        foreach (var c in new[] { "font_color", "font_hover_color", "font_pressed_color" }) b.AddThemeColorOverride(c, TickBox.Ink);
        b.AddThemeColorOverride("font_disabled_color", new Color(TickBox.Ink, 0.4f));
        StyleBoxFlat Box(Color fill) => new()
        {
            BgColor = fill, BorderColor = TickBox.Ink, BorderWidthBottom = small ? 1 : 2, BorderWidthLeft = small ? 1 : 2, BorderWidthRight = small ? 1 : 2, BorderWidthTop = small ? 1 : 2,
            ContentMarginLeft = F(small ? 8 : 16), ContentMarginRight = F(small ? 8 : 16), ContentMarginTop = F(small ? 2 : 7), ContentMarginBottom = F(small ? 2 : 7),
            CornerRadiusBottomLeft = 3, CornerRadiusBottomRight = 3, CornerRadiusTopLeft = 3, CornerRadiusTopRight = 3,
        };
        b.AddThemeStyleboxOverride("normal", Box(new Color(0.86f, 0.72f, 0.5f, 0.9f)));
        b.AddThemeStyleboxOverride("hover", Box(new Color(0.95f, 0.83f, 0.6f, 0.95f)));
        b.AddThemeStyleboxOverride("pressed", Box(new Color(0.78f, 0.62f, 0.42f, 1f)));
        b.AddThemeStyleboxOverride("disabled", Box(new Color(0.86f, 0.72f, 0.5f, 0.35f)));
        b.Pressed += onPress;
        return b;
    }

    TextureRect Picture(string file, float scale)
    {
        var tex = GD.Load<Texture2D>(Dir + file);
        return new TextureRect
        {
            Texture = tex,
            ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
            StretchMode = TextureRect.StretchModeEnum.Scale,
            CustomMinimumSize = tex.GetSize() * scale,
            Size = tex.GetSize() * scale,
            MouseFilter = Control.MouseFilterEnum.Ignore,
            TextureFilter = CanvasItem.TextureFilterEnum.Nearest,
        };
    }

    void Build()
    {
        _built = true;
        _root = new Control { MouseFilter = Control.MouseFilterEnum.Pass, TextureFilter = CanvasItem.TextureFilterEnum.Nearest };
        _root.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        AddChild(_root);
        _stage = new Control { Position = Vector2.Zero, Size = new Vector2(ArtW * _s, ArtH * _s), MouseFilter = Control.MouseFilterEnum.Pass };
        _root.AddChild(_stage);
        var bg = Picture("scroll.png", _s);
        bg.Size = new Vector2(ArtW * _s, ArtH * _s);
        _stage.AddChild(bg);

        _scroll = new ScrollContainer
        {
            Position = new Vector2(24 * _s, 22 * _s),
            Size = new Vector2((ArtW - 48) * _s, (ArtH - 44) * _s),
            HorizontalScrollMode = ScrollContainer.ScrollMode.Disabled,
        };
        var bar = _scroll.GetVScrollBar();
        bar.CustomMinimumSize = new Vector2(F(16), 0);
        bar.AddThemeStyleboxOverride("scroll", new StyleBoxFlat { BgColor = new Color(TickBox.Ink, 0.14f), CornerRadiusTopLeft = 4, CornerRadiusTopRight = 4, CornerRadiusBottomLeft = 4, CornerRadiusBottomRight = 4 });
        foreach (var name in new[] { "grabber", "grabber_highlight", "grabber_pressed" })
            bar.AddThemeStyleboxOverride(name, new StyleBoxFlat { BgColor = new Color(TickBox.Ink, 0.55f), CornerRadiusTopLeft = 3, CornerRadiusTopRight = 3, CornerRadiusBottomLeft = 3, CornerRadiusBottomRight = 3, ContentMarginLeft = F(5), ContentMarginRight = F(5) });
        _stage.AddChild(_scroll);
        _bar = bar;
        _bar.Modulate = new Color(1, 1, 1, 0);

        var margin = new MarginContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        margin.AddThemeConstantOverride("margin_right", F(24));
        margin.AddThemeConstantOverride("margin_top", F(4));
        margin.AddThemeConstantOverride("margin_bottom", F(10));
        _scroll.AddChild(margin);
        var list = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        list.AddThemeConstantOverride("separation", F(16));
        margin.AddChild(list);

        var head = new VBoxContainer();
        head.AddThemeConstantOverride("separation", F(4));
        head.AddChild(Words(_text.Title, 26, true, false, HorizontalAlignment.Center));
        head.AddChild(Words(_text.WitnessNote, 17, false, true, HorizontalAlignment.Center));
        list.AddChild(head);
        list.AddChild(Words(_text.Preamble, 19));
        foreach (var clause in _text.Clauses) list.AddChild(BuildClause(clause));
        list.AddChild(BuildSignature());

        _quillWin = new QuillWindow(GD.Load<Texture2D>(Dir + "quill.png"), _s);
        AddChild(_quillWin);
        BuildAdultLayer();
        UpdateButtons();
    }

    Control BuildClause(ContractClause clause)
    {
        var row = new HBoxContainer();
        row.AddThemeConstantOverride("separation", F(14));
        var markSize = F(40);
        Control mark;
        switch (clause.Kind)
        {
            case "required":          // sealed: not something to tick
                var seal = Picture("seal.png", _s * 0.75f);
                mark = new Control { CustomMinimumSize = new Vector2(markSize, markSize) };
                seal.Position = new Vector2(0, 0);
                mark.AddChild(seal);
                break;
            case "info":
                mark = new Control { CustomMinimumSize = new Vector2(markSize, markSize) };
                var dash = Text("~", 30, true, false, HorizontalAlignment.Center);
                dash.Position = new Vector2(0, -F(6));
                dash.Size = new Vector2(markSize, markSize);
                mark.AddChild(dash);
                break;
            case "choice":
                mark = new Control { CustomMinimumSize = new Vector2(markSize, markSize) };
                break;
            default:
                var box = new TickBox(markSize) { Radio = false };
                box.Set(State.Allows(clause.Id));
                var id = clause.Id;
                box.Toggled += on => OnTick(clause, box, on);
                _ticks[clause.Id] = box;
                mark = box;
                break;
        }
        mark.SizeFlagsVertical = Control.SizeFlags.ShrinkBegin;
        row.AddChild(mark);

        var body = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        body.AddThemeConstantOverride("separation", F(4));
        body.AddChild(Words(clause.Title, 20, true));
        body.AddChild(Words(clause.Text, 18));
        if (clause.FieldId != "") body.AddChild(BuildField(clause));
        if (clause.SelectId != "") body.AddChild(BuildSelect(clause));
        if (clause.Kind == "choice")
        {
            var options = new HBoxContainer();
            options.AddThemeConstantOverride("separation", F(22));
            var group = new Dictionary<string, TickBox>();
            foreach (var (optId, label) in clause.Options)
            {
                var pair = new HBoxContainer();
                pair.AddThemeConstantOverride("separation", F(8));
                var radio = new TickBox(F(30)) { Radio = true };
                radio.Set(State.Choices.GetValueOrDefault(clause.Id) == optId);
                var oid = optId;
                radio.Toggled += _ => OnChoice(clause, oid);
                group[optId] = radio;
                pair.AddChild(radio);
                pair.AddChild(Text(label, 19, true, false, HorizontalAlignment.Left, false));
                options.AddChild(pair);
            }
            _choices[clause.Id] = group;
            body.AddChild(options);
        }
        row.AddChild(body);
        return row;
    }

    /// <summary>A clause without a box of its own (the naming clause) can always be written on; a tick clause only while ticked.</summary>
    bool FieldOpen(ContractClause clause) => clause.Kind != "tick" || State.Allows(clause.Id);

    /// <summary>What a clause's line shows: what was written, or the line's own default (the naming clause starts at "big one").</summary>
    string FieldShown(ContractClause clause) => State.Field(clause.FieldId) is { Length: > 0 } t ? t : clause.FieldDefault;

    /// <summary>
    /// A line to write on under a clause (the town, her word for the user). A tick clause's line can only be written on while its box
    /// is ticked. Words offered with the line sit under it; a click writes one.
    /// </summary>
    Control BuildField(ContractClause clause)
    {
        var line = BuildLine(clause);
        if (clause.FieldAutoId == "") return line;
        // a box above the line: ticked, the computer finds the town and the line greys out
        var box = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        box.AddThemeConstantOverride("separation", F(6));
        var pair = new HBoxContainer();
        pair.AddThemeConstantOverride("separation", F(8));
        var tick = new TickBox(F(30));
        tick.Set(State.Allows(clause.FieldAutoId));
        var cid = clause.Id;
        tick.Toggled += on => SetFieldAuto(cid, on);
        _fieldAuto[clause.Id] = tick;
        var text = Text(clause.FieldAutoLabel, 18, true, false, HorizontalAlignment.Left, false);
        text.SizeFlagsVertical = Control.SizeFlags.ShrinkCenter;
        pair.AddChild(tick);
        pair.AddChild(text);
        box.AddChild(pair);
        // which town the lookup came up with: it guesses from the network address and can be a long way off, so it is shown to be checked
        var found = Text("", 16, false, true, HorizontalAlignment.Left);
        _foundLabels[clause.Id] = found;
        box.AddChild(found);
        box.AddChild(line);
        SyncFieldEditable(clause);
        return box;
    }

    readonly Dictionary<string, TickBox> _fieldAuto = new();     // by clause id

    readonly Dictionary<string, Label> _foundLabels = new();     // by clause id
    readonly Dictionary<string, Lily.Weather.PlaceStatus> _found = new();     // by clause id: how the look for its place went

    /// <summary>How the look for a clause's place went, written under its line.</summary>
    public void ShowPlace(string clauseId, Lily.Weather.PlaceStatus status)
    {
        _found[clauseId] = status;
        if (_text.Clauses.Find(c => c.Id == clauseId) is { } clause) SyncFound(clause);
    }

    void SyncFound(ContractClause clause)
    {
        if (!_foundLabels.TryGetValue(clause.Id, out var label)) return;
        var status = _found.GetValueOrDefault(clause.Id);
        var auto = State.Allows(clause.FieldAutoId);
        var text = status.State switch
        {
            Lily.Weather.PlaceState.Checking => "Looking...",
            Lily.Weather.PlaceState.Found when auto => $"Found: {status.Where}. Not right? Untick the box and write yours.",
            Lily.Weather.PlaceState.Found when status.Country => $"Found: {status.Where}. A whole country is one spot in its middle: a town is closer.",
            Lily.Weather.PlaceState.Found => $"Found: {status.Where}.",
            Lily.Weather.PlaceState.Unknown => "I cannot find that place. Write a town or a country.",
            Lily.Weather.PlaceState.Offline => "I could not look just now. I will try again.",
            _ => "",
        };
        // nothing is asked before the scroll is sealed, so say when the name will be checked
        if (!State.Signed) text = auto ? "I will look for your town once the scroll is sealed."
            : State.Field(clause.FieldId).Length > 0 ? "I will check the name once the scroll is sealed." : "";
        label.Text = text;
        label.Visible = FieldOpen(clause) && text.Length > 0;
    }

    /// <summary>A line can be written on while its clause allows it and the computer is not filling it in.</summary>
    void SyncFieldEditable(ContractClause clause)
    {
        SyncFound(clause);
        if (!_fields.TryGetValue(clause.Id, out var f)) return;
        var auto = clause.FieldAutoId != "" && State.Allows(clause.FieldAutoId);
        f.Edit.Editable = FieldOpen(clause) && !auto;
        f.Edit.MouseFilter = f.Edit.Editable ? Control.MouseFilterEnum.Stop : Control.MouseFilterEnum.Ignore;
        f.Edit.Modulate = auto ? new Color(1, 1, 1, 0.5f) : Colors.White;
        if (auto && f.Edit.HasFocus()) f.Edit.ReleaseFocus();
    }

    /// <summary>Ticks or unticks a line's "by itself" box as the user would (tests, demo): saved and announced as a clause change.</summary>
    public void SetFieldAuto(string clauseId, bool on)
    {
        var clause = _text.Clauses.Find(c => c.Id == clauseId);
        if (clause == null || clause.FieldAutoId == "") return;
        State.Ticks[clause.FieldAutoId] = on;
        if (_fieldAuto.TryGetValue(clauseId, out var box)) box.Set(on);
        SyncFieldEditable(clause);
        State.Save(_statePath);
        ClauseChanged?.Invoke(clause.FieldAutoId);
    }

    Control BuildLine(ContractClause clause)
    {
        var row = new HBoxContainer();
        row.AddThemeConstantOverride("separation", F(10));
        var label = Text(clause.FieldLabel, 18, true, false, HorizontalAlignment.Left, false);
        label.SizeFlagsVertical = Control.SizeFlags.ShrinkCenter;
        row.AddChild(label);
        var edit = new LineEdit
        {
            Text = FieldShown(clause), PlaceholderText = clause.FieldHint, MaxLength = clause.FieldMax,
            Editable = FieldOpen(clause), SizeFlagsHorizontal = Control.SizeFlags.ExpandFill,
            CustomMinimumSize = new Vector2(F(120), 0),
        };
        edit.AddThemeFontOverride("font", Face());
        edit.AddThemeFontSizeOverride("font_size", F(18));
        edit.AddThemeColorOverride("font_color", TickBox.Ink);
        edit.AddThemeColorOverride("font_uneditable_color", new Color(TickBox.Ink, 0.4f));
        edit.AddThemeColorOverride("font_placeholder_color", new Color(TickBox.Ink, 0.45f));
        edit.AddThemeColorOverride("caret_color", TickBox.Ink);
        StyleBoxFlat Line(float alpha) => new()
        {
            BgColor = new Color(1f, 0.97f, 0.88f, alpha), BorderColor = new Color(TickBox.Ink, 0.7f), BorderWidthBottom = 2,
            ContentMarginLeft = F(8), ContentMarginRight = F(8), ContentMarginTop = F(4), ContentMarginBottom = F(4),
        };
        edit.AddThemeStyleboxOverride("normal", Line(0.35f));
        edit.AddThemeStyleboxOverride("focus", Line(0.6f));
        edit.AddThemeStyleboxOverride("read_only", Line(0.12f));
        var id = clause.FieldId;
        edit.TextChanged += t => { State.Fields[id] = t; State.Save(_statePath); _found.Remove(clause.Id); SyncFound(clause); };
        void Finished()
        {
            if (edit.Text.Trim().Length == 0 && clause.FieldDefault != "") edit.Text = clause.FieldDefault;      // an emptied line goes back to its default
            RefreshWords();
            FieldChanged?.Invoke(id);
        }
        edit.TextSubmitted += _ => { if (edit.HasFocus()) edit.ReleaseFocus(); else Finished(); };
        edit.FocusExited += Finished;
        _fields[clause.Id] = (id, edit);
        row.AddChild(edit);
        if (clause.FieldSuggestions.Count == 0) return row;
        var box = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        box.AddThemeConstantOverride("separation", F(6));
        box.AddChild(row);
        var offers = new HFlowContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        offers.AddThemeConstantOverride("h_separation", F(6));
        offers.AddThemeConstantOverride("v_separation", F(6));
        foreach (var (word, _) in clause.FieldSuggestions)
        {
            var w = word;
            offers.AddChild(Btn(w, () => SetField(id, w), small: true));
        }
        box.AddChild(offers);
        return box;
    }

    /// <summary>
    /// A drop-down under a clause (her word for other people): a button showing the choice, and the list unfolding under it inside
    /// the scroll. Not a popup: that would be one more window to raise above the scroll and the quill.
    /// </summary>
    Control BuildSelect(ContractClause clause)
    {
        var box = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        box.AddThemeConstantOverride("separation", F(4));
        var row = new HBoxContainer();
        row.AddThemeConstantOverride("separation", F(10));
        var label = Text(clause.SelectLabel, 18, true, false, HorizontalAlignment.Left, false);
        label.SizeFlagsVertical = Control.SizeFlags.ShrinkCenter;
        row.AddChild(label);
        var list = new VBoxContainer { Visible = false };
        list.AddThemeConstantOverride("separation", F(3));
        var button = Btn("", () => list.Visible = !list.Visible, small: true);
        button.AddThemeFontSizeOverride("font_size", F(18));
        row.AddChild(button);
        box.AddChild(row);
        var id = clause.SelectId;
        foreach (var (optId, _, many) in clause.SelectOptions)
        {
            var oid = optId;
            var pick = Btn(many, () => SetSelect(id, oid), small: true);
            pick.Alignment = HorizontalAlignment.Left;
            pick.AddThemeFontSizeOverride("font_size", F(17));
            list.AddChild(pick);
        }
        var indent = new MarginContainer();
        indent.AddThemeConstantOverride("margin_left", F(24));
        indent.AddChild(list);
        box.AddChild(indent);
        _selects[id] = (clause, button, list);
        ShowSelect(id);
        return box;
    }

    void ShowSelect(string selectId)
    {
        if (!_selects.TryGetValue(selectId, out var s)) return;
        var chosen = State.Choices.GetValueOrDefault(selectId);
        var i = s.Clause.SelectOptions.FindIndex(o => o.Id == chosen);
        s.Button.Text = (i >= 0 ? s.Clause.SelectOptions[i].Many : "?") + "  \u25be";
        s.List.Visible = false;
    }

    /// <summary>Picks from a drop-down as the user would (tests, demo): saved, the scroll's words follow, announced as a clause change.</summary>
    public void SetSelect(string selectId, string option)
    {
        State.Choices[selectId] = option;
        ShowSelect(selectId);
        State.Save(_statePath);
        RefreshWords();
        ClauseChanged?.Invoke(selectId);
    }

    /// <summary>Types into a field as the user would (tests, demo): saved, and announced like a finished edit.</summary>
    public void SetField(string fieldId, string text)
    {
        State.Fields[fieldId] = text;
        foreach (var (_, (id, edit)) in _fields) if (id == fieldId) edit.Text = text;
        State.Save(_statePath);
        RefreshWords();
        FieldChanged?.Invoke(fieldId);
    }

    Control BuildSignature()
    {
        var box = new VBoxContainer();
        box.AddThemeConstantOverride("separation", F(8));
        box.AddChild(Words(_text.SignatureTitle, 21, true, false, HorizontalAlignment.Center));
        box.AddChild(Words(_text.SignatureText, 18, false, true, HorizontalAlignment.Center));
        _pad = new SignaturePad { CustomMinimumSize = new Vector2(0, F(150)), SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        _pad.Changed += UpdateButtons;
        var padRow = new HBoxContainer();
        padRow.AddThemeConstantOverride("separation", F(8));
        padRow.AddChild(_pad);
        _stamps = new Control { CustomMinimumSize = new Vector2(F(96), 0), MouseFilter = Control.MouseFilterEnum.Ignore };
        padRow.AddChild(_stamps);
        box.AddChild(padRow);
        box.AddChild(Words(_text.Witness, 16, false, true, HorizontalAlignment.Center));
        var buttons = new HBoxContainer { Alignment = BoxContainer.AlignmentMode.Center };
        buttons.AddThemeConstantOverride("separation", F(14));
        _clearButton = Btn("Scratch out", () => _pad.Clear());
        _sealButton = Btn("Seal it", Sign);
        _closeButton = Btn("Later", Dismiss);
        _reviseButton = Btn("Tear it up and start over", Revise);
        buttons.AddChild(_reviseButton);
        buttons.AddChild(_clearButton);
        buttons.AddChild(_sealButton);
        buttons.AddChild(_closeButton);
        box.AddChild(buttons);
        if (State.Signed)
        {
            _pad.SetStrokes(State.Strokes);
            _pad.Locked = true;
            _stamps.Resized += ShowStamps;
        }
        return box;
    }

    void BuildAdultLayer()
    {
        _adultLayer = new ColorRect { Color = new Color(0.1f, 0.06f, 0.04f, 0.45f), Visible = false, MouseFilter = Control.MouseFilterEnum.Stop };
        _adultLayer.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        var panel = new PanelContainer();
        panel.AddThemeStyleboxOverride("panel", new StyleBoxFlat
        {
            BgColor = new Color(0.93f, 0.84f, 0.64f), BorderColor = TickBox.Ink, BorderWidthBottom = 3, BorderWidthLeft = 3, BorderWidthRight = 3, BorderWidthTop = 3,
            ContentMarginLeft = F(26), ContentMarginRight = F(26), ContentMarginTop = F(22), ContentMarginBottom = F(22),
        });
        var v = new VBoxContainer();
        v.AddThemeConstantOverride("separation", F(16));
        var q = Text(_text.AdultConfirm, 21, true, false, HorizontalAlignment.Center);
        q.CustomMinimumSize = new Vector2(F(320), 0);
        v.AddChild(q);
        var row = new HBoxContainer { Alignment = BoxContainer.AlignmentMode.Center };
        row.AddThemeConstantOverride("separation", F(14));
        row.AddChild(Btn("I am a grown-up", () => ConfirmAdult(true)));
        row.AddChild(Btn("Never mind", () => ConfirmAdult(false)));
        v.AddChild(row);
        panel.AddChild(v);
        var center = new CenterContainer();
        center.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        center.AddChild(panel);
        _adultLayer.AddChild(center);
        _stage.AddChild(_adultLayer);
    }

    // ---- choices ----------------------------------------------------------------------------------

    void OnTick(ContractClause clause, TickBox box, bool on)
    {
        if (on && clause.Confirm == "adult")
        {
            _pendingAdult = clause.Id;
            _adultLayer.Visible = true;                  // asks first; the box is set when it is answered
            return;
        }
        SetTick(clause.Id, on);
    }

    void ConfirmAdult(bool yes)
    {
        _adultLayer.Visible = false;
        var id = _pendingAdult;
        _pendingAdult = "";
        if (yes) SetTick(id, true);
        else if (_ticks.TryGetValue(id, out var box)) box.Set(false);
    }

    void OnChoice(ContractClause clause, string option) => SetChoice(clause.Id, option);

    public void SetTick(string clauseId, bool on)
    {
        State.Ticks[clauseId] = on;
        if (_ticks.TryGetValue(clauseId, out var box)) box.Set(on);
        if (_text.Clauses.Find(c => c.Id == clauseId) is { FieldId: not "" } fc) SyncFieldEditable(fc);
        State.Save(_statePath);
        ClauseChanged?.Invoke(clauseId);
    }

    public void SetChoice(string clauseId, string option)
    {
        State.Choices[clauseId] = option;
        if (_choices.TryGetValue(clauseId, out var group))
            foreach (var (id, radio) in group) radio.Set(id == option);
        State.Save(_statePath);
        ClauseChanged?.Invoke(clauseId);
    }

    // ---- signing ----------------------------------------------------------------------------------

    void UpdateButtons()
    {
        if (!_built) return;
        var signed = State.Signed;
        _sealButton.Visible = !signed;
        _clearButton.Visible = !signed;
        _reviseButton.Visible = signed;
        _sealButton.Disabled = _pad.Strokes.Count == 0;
        _clearButton.Disabled = _pad.Strokes.Count == 0;
        _closeButton.Text = signed ? "Done" : "Later";
    }

    /// <summary>Seals the contract with what is on the signature pad.</summary>
    public void Sign()
    {
        if (State.Signed || _pad.Strokes.Count == 0) return;
        State.Strokes = new List<List<Vector2>>();
        foreach (var s in _pad.Strokes) State.Strokes.Add(new List<Vector2>(s));
        State.PadAspect = _pad.Size.X / Mathf.Max(1f, _pad.Size.Y);
        State.Signed = true;
        State.SignedAt = Time.GetDatetimeStringFromSystem(false, true);
        State.Save(_statePath);
        _pad.Locked = true;
        UpdateButtons();
        ShowStamps();
        foreach (var c in _text.Clauses) SyncFound(c);
        SignedEvent?.Invoke();
    }

    /// <summary>The wax seal with the claw print under it, in their own column beside the signature line (never over the signature).</summary>
    void ShowStamps()
    {
        if (_stamps.GetNodeOrNull("seal") != null || _stamps.Size.X < 10) return;
        var seal = Picture("seal.png", _s * 1.5f);
        seal.Name = "seal";
        seal.Position = new Vector2((_stamps.Size.X - seal.Size.X) / 2, F(8));
        var claw = Picture("claw.png", _s * 1.2f);
        claw.Name = "claw";
        claw.Position = new Vector2((_stamps.Size.X - claw.Size.X) / 2, seal.Position.Y + seal.Size.Y + F(10));
        claw.Modulate = new Color(1, 1, 1, 0.85f);
        _stamps.AddChild(seal);
        _stamps.AddChild(claw);
    }

    /// <summary>Every tick box and choice goes back to its default (saved).</summary>
    void ResetChoices()
    {
        foreach (var c in _text.Clauses)            // back to a blank scroll: every choice returns to its default
        {
            if (c.Kind == "tick") { State.Ticks[c.Id] = c.Default; if (_ticks.TryGetValue(c.Id, out var t)) t.Set(c.Default); }
            if (c.FieldId != "")
            {
                State.Fields.Remove(c.FieldId);
                if (c.FieldAutoId != "") { State.Ticks[c.FieldAutoId] = c.FieldAutoDefault; if (_fieldAuto.TryGetValue(c.Id, out var at)) at.Set(c.FieldAutoDefault); }
                if (_fields.TryGetValue(c.Id, out var f)) { f.Edit.Text = c.FieldDefault; SyncFieldEditable(c); }
            }
            if (c.SelectId != "") { State.Choices[c.SelectId] = c.SelectDefault; ShowSelect(c.SelectId); }
            if (c.Kind == "choice") { State.Choices[c.Id] = c.DefaultOption; if (_choices.TryGetValue(c.Id, out var g)) foreach (var (id, r) in g) r.Set(id == c.DefaultOption); }
        }
        State.Save(_statePath);
        RefreshWords();
    }

    /// <summary>Tears the signed contract up: the signature and the choices go, and it can be signed again.</summary>
    public void Revise()
    {
        if (!State.Signed) return;
        State.Signed = false;
        State.SignedAt = "";
        State.Strokes = new List<List<Vector2>>();
        ResetChoices();
        State.Save(_statePath);
        _pad.Locked = false;
        _pad.SetStrokes(new List<List<Vector2>>());
        foreach (var child in _stamps.GetChildren()) child.QueueFree();
        UpdateButtons();
        foreach (var c in _text.Clauses) SyncFound(c);
        RevisedEvent?.Invoke();
    }

    /// <summary>The contract was wiped completely by <see cref="ClearAll"/>.</summary>
    public event Action? Cleared;

    /// <summary>
    /// Wipes the contract completely, signed or not: the scroll closes at once (no "closed early" reaction), every box, choice, the
    /// town and the signature go back to blank, and the saved file is deleted, so the next start is a first start again. For the debug menu.
    /// </summary>
    public void ClearAll()
    {
        _fade?.Kill();
        _closing = false;
        if (_built)
        {
            HideCursor(false);
            _quillOn = false;
            _quillWin.Park();
            _quillWin.Visible = false;
            _pad.Locked = false;
            _pad.SetStrokes(new List<List<Vector2>>());
            foreach (var child in _stamps.GetChildren()) child.QueueFree();
        }
        Visible = false;
        SetProcess(false);
        State.Signed = false;
        State.SignedAt = "";
        State.Strokes = new List<List<Vector2>>();
        ResetChoices();
        DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(_statePath ?? ContractState.DefaultPath));
        if (_built) UpdateButtons();
        Cleared?.Invoke();
    }

    // ---- the quill --------------------------------------------------------------------------------

    /// <summary>The system cursor is hidden while it is over the scroll (the quill takes its place).</summary>
    void HideCursor(bool hide)
    {
        if (hide)
        {
            _noCursor ??= ImageTexture.CreateFromImage(Image.CreateEmpty(8, 8, false, Image.Format.Rgba8));
            Input.SetCustomMouseCursor(_noCursor, Input.CursorShape.Arrow, new Vector2(4, 4));
            Input.SetCustomMouseCursor(_noCursor, Input.CursorShape.PointingHand, new Vector2(4, 4));
        }
        else
        {
            Input.SetCustomMouseCursor(null, Input.CursorShape.Arrow);
            Input.SetCustomMouseCursor(null, Input.CursorShape.PointingHand);
        }
    }

    void RaiseQuill()
    {
        if (_built && _quillWin.Visible) Raise?.Invoke(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, _quillWin.GetWindowId()));
    }

    /// <summary>Where the quill's window goes for a pointer at <paramref name="pointer"/> (desktop pixels): the nib is the art's bottom left.</summary>
    Vector2 QuillPosition(Vector2 pointer) => pointer - new Vector2(1 * _s, 40 * _s);

    public override void _Process(double delta)
    {
        if (!_built || !Visible || _closing) return;
        var m = GetMousePosition();
        // the scrollbar fades in when the pointer moves out toward the right edge of the text, and out again when it goes away
        var barX = _stage.Position.X + _scroll.Position.X + _scroll.Size.X - 6 * _s;
        var near = _over && m.Y > _scroll.Position.Y - 20 * _s && m.Y < _scroll.Position.Y + _scroll.Size.Y + 20 * _s;
        var want = near ? Mathf.Clamp(1f - (Mathf.Abs(m.X - barX) - 30 * _s) / (90 * _s), 0f, 1f) : 0f;
        if (Input.IsMouseButtonPressed(MouseButton.Left) && _barAlpha > 0.5f) want = 1f;     // dragging the bar keeps it
        if (_barForce) want = 1f;
        _barAlpha = Mathf.Lerp(_barAlpha, want, 1f - Mathf.Exp(-(float)delta * 10f));
        _bar.Modulate = new Color(1, 1, 1, _barAlpha);

        // The quill is a window of its own that follows the pointer over the desktop (so it is never cut off at the scroll's edge)
        // while the pointer is on or close to the scroll. It lags a little, but the nib sits exactly on the pointer while writing.
        var pointer = (Vector2)DisplayServer.MouseGetPosition();
        var scroll = new Rect2(Position, Size).Grow(60);
        var on = scroll.HasPoint(pointer);
        if (on != _quillOn)
        {
            _quillOn = on;
            _quillWin.FadeTo(on ? 1f : 0f);
            if (on) { _quillPos = QuillPosition(pointer); RaiseQuill(); }
        }
        if (_quillOn)
        {
            var target = QuillPosition(pointer);
            _quillPos = _pad.Drawing ? target : _quillPos.Lerp(target, 1f - Mathf.Exp(-(float)delta * 28f));
            _quillWin.Position = new Vector2I(Mathf.RoundToInt(_quillPos.X), Mathf.RoundToInt(_quillPos.Y));
        }
    }
}

/// <summary>The quill: a small transparent, click-through window that is moved over the desktop; it never takes the pointer or focus.</summary>
public partial class QuillWindow : Window
{
    readonly TextureRect _pic;
    Tween? _tween;

    public QuillWindow(Texture2D tex, int scale)
    {
        Visible = false;
        Borderless = true;
        Transparent = true;
        TransparentBg = true;
        AlwaysOnTop = true;
        Unfocusable = true;
        MousePassthrough = true;
        Lily.Platform.OverlayWindow.NeverCatchClicks(this);
        Size = new Vector2I(tex.GetWidth() * scale, tex.GetHeight() * scale);
        _pic = new TextureRect
        {
            Texture = tex,
            ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
            StretchMode = TextureRect.StretchModeEnum.Scale,
            TextureFilter = CanvasItem.TextureFilterEnum.Nearest,
            MouseFilter = Control.MouseFilterEnum.Ignore,
            Modulate = new Color(1, 1, 1, 0),
        };
        _pic.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        AddChild(_pic);
    }

    /// <summary>Out of sight (off the desktop, transparent) while waiting.</summary>
    public void Park()
    {
        _tween?.Kill();
        _pic.Modulate = new Color(1, 1, 1, 0);
        Position = new Vector2I(-4000, -4000);
    }

    public void FadeTo(float alpha)
    {
        _tween?.Kill();
        _tween = CreateTween();
        _tween.TweenProperty(_pic, "modulate:a", alpha, 0.18);
        if (alpha <= 0f) _tween.TweenCallback(Callable.From(() => Position = new Vector2I(-4000, -4000)));
    }
}
