using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Lily.Contract;

namespace Lily.Chat;

/// <summary>
/// The setup wizard: a loose sheet of parchment that says what will be downloaded and where to, asks the user to accept the
/// model's terms, and then fetches it (<see cref="ChatSetup"/>). Nothing is fetched before the button is pressed. Closing the
/// sheet leaves a running download going; "Stop" keeps what has arrived, and the next go continues there. The same sheet in
/// every build. Art: assets/ui/sheet.png (Art/Pipeline/make_scroll.py); words and the list of downloads: assets/data/chat.json.
/// </summary>
public partial class SetupWindow : Window
{
    const string Art = "res://assets/ui/sheet.png", Layout = "res://assets/ui/sheet.json";
    const string HelperFolderName = "Lily chat";

    readonly ChatConfig _config;
    readonly ChatSettings _settings;
    readonly IModelHelper _helper;
    readonly IFileFetcher _fetcher;
    readonly string _settingsFile;
    readonly int _s;
    Rect2I _body = new(16, 14, 170, 208), _closeBox = new(181, 6, 11, 11);
    Vector2I _art = new(200, 236);
    int _margin = 3;

    Control _root = null!;
    Label _list = null!, _status = null!, _where = null!;
    VBoxContainer _page = null!, _picker = null!, _entries = null!;
    Button _up = null!, _pick = null!;
    ScrollContainer _scroll = null!;
    LineEdit _folder = null!;
    TickBox _accept = null!;
    Button _go = null!, _choose = null!;
    ProgressBar _bar = null!;
    bool _built, _closing;
    Tween? _fade;
    CancellationTokenSource? _cancel;

    public Action<long>? Raise { get; set; }
    /// <summary>A rehearsal: the pretend download goes into this folder, whatever the sheet says; at the end a chosen folder
    /// that already holds the files is taken into use (null = the real thing).</summary>
    public string? PracticeFolder { get; init; }
    public bool Showing => Visible && !_closing;
    public bool Busy => _cancel != null;
    /// <summary>A setup ended well: she can think now.</summary>
    public event Action? Installed;
    /// <summary>What stands in the status line (for tests).</summary>
    public string Status => _built ? _status.Text : "";

    /// <summary>The terms tick and the folder line, as the user sets them (also how the self-test does).</summary>
    public bool Accepted { get => _built && _accept.Checked; set { if (!_built) return; _accept.Set(value); Refresh(); } }
    public string Folder { get => _built ? _folder.Text : _settings.Folder; set { if (!_built) return; _folder.Text = value; Refresh(); } }
    public bool CanStart => _built && !_go.Disabled;

    public SetupWindow(ChatConfig config, ChatSettings settings, IModelHelper helper, int screenHeight = 1080,
        IFileFetcher? fetcher = null, string settingsFile = ChatSettings.DefaultFile)
    {
        _config = config;
        _settings = settings;
        _helper = helper;
        _fetcher = fetcher ?? new HttpFileFetcher();
        _settingsFile = settingsFile;
        _s = screenHeight >= 900 ? 3 : 2;
        ReadLayout();
        Visible = false;
        Borderless = true;
        Transparent = true;
        TransparentBg = true;
        AlwaysOnTop = true;
        Unresizable = true;
        Title = Word("title", "Her thinking cap");
        Size = _art * _s;
        CloseRequested += Close;
    }

    public override void _ExitTree() => _cancel?.Cancel();     // what has arrived stays for next time

    string Word(string key, string or) => _config.SetupWords.GetValueOrDefault(key, or);

    void ReadLayout()
    {
        if (!Godot.FileAccess.FileExists(Layout)) return;
        var d = Json.ParseString(Godot.FileAccess.GetFileAsString(Layout)).AsGodotDictionary();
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

    int F(int size) => Mathf.RoundToInt(size * _s / 3f);

    static SystemFont Face(bool bold = false, bool italic = false) => new()
    {
        FontNames = new[] { "Palatino Linotype", "Book Antiqua", "Georgia", "Times New Roman" },
        FontWeight = bold ? 700 : 400,
        FontItalic = italic,
    };

    Label Text(string text, int size, bool bold = false, bool italic = false, HorizontalAlignment align = HorizontalAlignment.Left, float alpha = 1f)
    {
        var label = new Label
        {
            Text = text, HorizontalAlignment = align, AutowrapMode = TextServer.AutowrapMode.WordSmart,
            SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, MouseFilter = Control.MouseFilterEnum.Ignore,
        };
        label.AddThemeFontOverride("font", Face(bold, italic));
        label.AddThemeFontSizeOverride("font_size", F(size));
        label.AddThemeColorOverride("font_color", new Color(TickBox.Ink, alpha));
        label.AddThemeConstantOverride("line_spacing", 0);
        return label;
    }

    Button Inked(string text, int size, bool framed)
    {
        var button = new Button { Text = text, FocusMode = Control.FocusModeEnum.None, MouseDefaultCursorShape = Control.CursorShape.PointingHand, Flat = !framed };
        button.AddThemeFontOverride("font", Face(true));
        button.AddThemeFontSizeOverride("font_size", F(size));
        foreach (var color in new[] { "font_color", "font_hover_color", "font_pressed_color", "font_focus_color" }) button.AddThemeColorOverride(color, TickBox.Ink);
        button.AddThemeColorOverride("font_disabled_color", new Color(TickBox.Ink, 0.35f));
        foreach (var (name, fill) in new[] { ("normal", 0.08f), ("hover", 0.16f), ("pressed", 0.24f), ("disabled", 0.03f), ("focus", 0f) })
        {
            var style = new StyleBoxFlat { BgColor = new Color(TickBox.Ink, framed ? fill : 0f), BorderColor = new Color(TickBox.Ink, name == "disabled" ? 0.25f : 0.8f) };
            style.SetBorderWidthAll(framed ? Math.Max(1, F(2)) : 0);
            style.SetCornerRadiusAll(3);
            style.ContentMarginLeft = style.ContentMarginRight = F(8);
            style.ContentMarginTop = style.ContentMarginBottom = F(2);
            button.AddThemeStyleboxOverride(name, style);
        }
        return button;
    }

    static string SizeText(long bytes) => bytes >= 1_000_000_000 ? $"{bytes / 1e9:0.0} GB" : $"{Math.Max(1, bytes / 1_000_000)} MB";

    void Build()
    {
        _built = true;
        _root = new Control { MouseFilter = Control.MouseFilterEnum.Pass, TextureFilter = CanvasItem.TextureFilterEnum.Nearest };
        _root.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        AddChild(_root);
        var sheet = new TextureRect
        {
            Texture = GD.Load<Texture2D>(Art), ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize, StretchMode = TextureRect.StretchModeEnum.Scale,
            Size = Size, MouseFilter = Control.MouseFilterEnum.Stop, TextureFilter = CanvasItem.TextureFilterEnum.Nearest,
        };
        sheet.GuiInput += e => { if (e is InputEventMouseButton { ButtonIndex: MouseButton.Left, Pressed: true }) StartDrag(); };
        _root.AddChild(sheet);

        var page = new VBoxContainer { Position = _body.Position * _s, Size = _body.Size * _s - new Vector2(0, 5 * _s), MouseFilter = Control.MouseFilterEnum.Ignore };
        page.AddThemeConstantOverride("separation", F(6));
        _root.AddChild(page);
        page.AddChild(Text(Word("title", "Her thinking cap"), 30, true, false, HorizontalAlignment.Center));
        var scroll = new ScrollContainer { SizeFlagsVertical = Control.SizeFlags.ExpandFill, HorizontalScrollMode = ScrollContainer.ScrollMode.Disabled, MouseFilter = Control.MouseFilterEnum.Pass };
        page.AddChild(scroll);
        _scroll = scroll;
        // the sheet's free paper moves it, under the text too
        scroll.GuiInput += e => { if (e is InputEventMouseButton { ButtonIndex: MouseButton.Left, Pressed: true }) StartDrag(); };
        var inset = new MarginContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, MouseFilter = Control.MouseFilterEnum.Pass };
        inset.AddThemeConstantOverride("margin_right", F(14));
        scroll.AddChild(inset);
        var list = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, MouseFilter = Control.MouseFilterEnum.Pass };
        list.AddThemeConstantOverride("separation", F(8));
        inset.AddChild(list);
        _page = list;

        _picker = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, MouseFilter = Control.MouseFilterEnum.Pass, Visible = false };
        _picker.AddThemeConstantOverride("separation", F(8));
        inset.AddChild(_picker);
        _where = Text("", 16, true);
        _where.AutowrapMode = TextServer.AutowrapMode.Arbitrary;
        _picker.AddChild(_where);
        var moves = new HBoxContainer { MouseFilter = Control.MouseFilterEnum.Pass };
        moves.AddThemeConstantOverride("separation", F(8));
        _picker.AddChild(moves);
        _up = Inked(Word("up", "Up"), 16, true);
        _up.Pressed += Up;
        moves.AddChild(_up);
        _pick = Inked(Word("pick", "Pick this folder"), 16, true);
        _pick.Pressed += PickHere;
        moves.AddChild(_pick);
        var back = Inked(Word("back", "Cancel"), 16, false);
        back.Pressed += LeaveList;
        moves.AddChild(back);
        _entries = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, MouseFilter = Control.MouseFilterEnum.Pass };
        _picker.AddChild(_entries);

        if (PracticeFolder != null) list.AddChild(Text(Word("practice", "PRACTICE RUN: nothing is downloaded and your setup is not touched."), 17, true, true));
        list.AddChild(Text(Word("intro", ""), 16));
        _list = Text("", 16, true);
        list.AddChild(_list);

        list.AddChild(Text(Word("folder", "Where to keep it"), 19, true));
        var where = new HBoxContainer { MouseFilter = Control.MouseFilterEnum.Pass };
        list.AddChild(where);
        _folder = new LineEdit { Text = _settings.Folder, SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, ContextMenuEnabled = false };
        _folder.AddThemeFontOverride("font", Face());
        _folder.AddThemeFontSizeOverride("font_size", F(15));
        foreach (var name in new[] { "font_color", "font_uneditable_color", "caret_color" }) _folder.AddThemeColorOverride(name, TickBox.Ink);
        foreach (var name in new[] { "normal", "focus", "read_only" })
            _folder.AddThemeStyleboxOverride(name, new StyleBoxFlat { BgColor = new Color(TickBox.Ink, 0.06f), BorderColor = new Color(TickBox.Ink, 0.4f), BorderWidthBottom = Math.Max(1, F(2)) });
        _folder.TextChanged += _ => Refresh();
        where.AddChild(_folder);
        _choose = Inked(Word("choose", "Choose..."), 15, true);
        _choose.Pressed += ChooseFolder;
        where.AddChild(_choose);

        var terms = new HBoxContainer { MouseFilter = Control.MouseFilterEnum.Pass };
        terms.AddThemeConstantOverride("separation", F(12));
        list.AddChild(terms);
        _accept = new TickBox(F(26)) { SizeFlagsVertical = Control.SizeFlags.ShrinkBegin };
        _accept.Toggled += _ => Refresh();
        terms.AddChild(_accept);
        terms.AddChild(Text(Word("accept", "I have read and accept the terms"), 16, true));
        foreach (var (label, url) in _config.SetupTerms)
        {
            var link = Inked(label, 15, false);
            link.Alignment = HorizontalAlignment.Left;
            link.TooltipText = url;
            link.Pressed += () => OS.ShellOpen(url);
            list.AddChild(link);
        }

        _go = Inked("", 20, true);
        _go.SizeFlagsHorizontal = Control.SizeFlags.ShrinkCenter;
        _go.Pressed += () => { if (Busy) _cancel!.Cancel(); else _ = Run(); };
        list.AddChild(_go);
        _bar = new ProgressBar { MinValue = 0, MaxValue = 1, ShowPercentage = false, CustomMinimumSize = new Vector2(0, F(14)), Visible = false, MouseFilter = Control.MouseFilterEnum.Ignore };
        _bar.AddThemeStyleboxOverride("background", new StyleBoxFlat { BgColor = new Color(TickBox.Ink, 0.12f) });
        _bar.AddThemeStyleboxOverride("fill", new StyleBoxFlat { BgColor = new Color(TickBox.Ink, 0.65f) });
        list.AddChild(_bar);
        _status = Text("", 15, false, true);
        list.AddChild(_status);

        var cross = new Rect2(_closeBox.Grow(2).Position * _s, _closeBox.Grow(2).Size * _s);
        var close = new Button { Position = cross.Position, Size = cross.Size, Flat = true, FocusMode = Control.FocusModeEnum.None, MouseDefaultCursorShape = Control.CursorShape.PointingHand };
        foreach (var name in new[] { "normal", "hover", "pressed", "focus" }) close.AddThemeStyleboxOverride(name, new StyleBoxEmpty());
        close.Pressed += Close;
        _root.AddChild(close);
        Refresh();
    }

    /// <summary>The model to use in a folder that already holds the program and one: the listed file, else a Gemma 3 4B, else any; null = not usable.</summary>
    string? ModelIn(string folder)
    {
        try
        {
            var models = Path.Combine(folder, "models");
            var program = new[] { "vulkan", "cpu" }.Any(kind => File.Exists(Path.Combine(folder, kind, "llama-server.exe")));
            if (!program || !Directory.Exists(models)) return null;
            var files = Directory.EnumerateFiles(models, "*.gguf").Select(f => Path.GetFileName(f)!).OrderBy(f => f, StringComparer.OrdinalIgnoreCase).ToList();
            var listed = _config.SetupItems.FirstOrDefault(i => !i.IsHelper)?.File;
            return files.FirstOrDefault(f => f == listed) ?? files.FirstOrDefault(f => f.Contains("gemma-3-4b", StringComparison.OrdinalIgnoreCase)) ?? files.FirstOrDefault();
        }
        catch (Exception) { return null; }
    }

    /// <summary>What is not yet in the folder on the line.</summary>
    List<SetupItem> Missing()
    {
        try { return _folder.Text.Trim().Length == 0 ? _config.SetupItems.ToList() : ChatSetup.Missing(PracticeFolder ?? _folder.Text.Trim(), _config.SetupItems); }
        catch (Exception) { return _config.SetupItems.ToList(); }                  // a path that is no path (yet)
    }

    void Refresh()
    {
        if (!_built) return;
        var missing = Missing();
        _list.Text = string.Join("\n", _config.SetupItems.Select(i =>
            $"{i.Name}: {(missing.Contains(i) ? SizeText(i.Size) : Word("there", "already there"))}"));
        _folder.Editable = !Busy;
        _choose.Disabled = Busy;
        var usable = Path.IsPathFullyQualified(_folder.Text.Trim());
        _go.Text = Busy ? Word("stop", "Stop") : missing.Count > 0 ? Word("download", "Download") : Word("use", "Use this folder");
        _go.Disabled = !Busy && (_config.SetupItems.Length == 0 || !usable || (missing.Count > 0 && !_accept.Checked));
    }

    // ---- choosing the folder: a list on the sheet itself (the system's folder dialog froze the sheet) ----

    /// <summary>The folder list is showing instead of the sheet's text.</summary>
    public bool Browsing => _built && _picker.Visible;
    /// <summary>The folder the list is in ("" = the drives).</summary>
    public string BrowsePath { get; private set; } = "";
    public List<string> BrowseEntries { get; } = new();

    public void ChooseFolderForTest() => ChooseFolder();

    void ChooseFolder()
    {
        var start = _folder.Text.Trim();
        while (start.Length > 0 && !Directory.Exists(start)) start = Path.GetDirectoryName(start) ?? "";
        _page.Visible = false;
        _picker.Visible = true;
        Browse(start);
    }

    /// <summary>Shows the folders inside <paramref name="path"/> ("" = the drives).</summary>
    public void Browse(string path)
    {
        if (!Browsing) return;
        BrowsePath = path.Length == 0 ? "" : Path.GetFullPath(path);
        BrowseEntries.Clear();
        try
        {
            if (BrowsePath.Length == 0) BrowseEntries.AddRange(DriveInfo.GetDrives().Where(d => d.IsReady).Select(d => d.Name));
            else BrowseEntries.AddRange(Directory.EnumerateDirectories(BrowsePath, "*", new EnumerationOptions { IgnoreInaccessible = true, AttributesToSkip = FileAttributes.Hidden | FileAttributes.System })
                .Select(d => Path.GetFileName(d)!).OrderBy(n => n, StringComparer.OrdinalIgnoreCase).Take(300));
        }
        catch (Exception) { }                                      // a folder that cannot be read shows empty
        _where.Text = BrowsePath.Length == 0 ? Word("drives", "This computer") : BrowsePath;
        _up.Disabled = BrowsePath.Length == 0;
        _pick.Disabled = BrowsePath.Length == 0;
        foreach (var child in _entries.GetChildren()) { _entries.RemoveChild(child); child.QueueFree(); }
        foreach (var name in BrowseEntries)
        {
            var into = BrowsePath.Length == 0 ? name : Path.Combine(BrowsePath, name);
            var entry = Inked("> " + name, 16, false);
            entry.Alignment = HorizontalAlignment.Left;
            entry.ClipText = true;
            entry.Pressed += () => Callable.From(() => Browse(into)).CallDeferred();     // (not while this button is still pressed)
            _entries.AddChild(entry);
        }
        _scroll.ScrollVertical = 0;
    }

    void Up() => Browse(Path.GetDirectoryName(BrowsePath) ?? "");

    /// <summary>Takes the folder the list is in (or one of her own inside it) and goes back to the sheet.</summary>
    public void PickHere()
    {
        if (!Browsing || BrowsePath.Length == 0) return;
        var picked = FolderFor(BrowsePath);
        LeaveList();
        Folder = picked;
    }

    void LeaveList()
    {
        _picker.Visible = false;
        _page.Visible = true;
        _scroll.ScrollVertical = 0;
    }

    /// <summary>The folder to use for a picked one: itself if it is empty or already hers, else a folder of her own inside it.</summary>
    public static string FolderFor(string picked)
    {
        picked = Path.GetFullPath(picked);
        try
        {
            if (!Directory.Exists(picked) || !Directory.EnumerateFileSystemEntries(picked).Any()) return picked;
            if (Directory.Exists(Path.Combine(picked, "models")) || Directory.Exists(Path.Combine(picked, "vulkan"))) return picked;
        }
        catch (Exception) { }
        return Path.Combine(picked, HelperFolderName);
    }

    /// <summary>Fetches what is missing, in the background, and remembers the folder.</summary>
    public async Task Run()
    {
        if (!CanStart || Busy) return;
        var folder = _folder.Text.Trim();
        var into = PracticeFolder ?? folder;
        var missing = Missing();
        var cancel = _cancel = new CancellationTokenSource();
        _helper.Stop();                                           // a running program cannot be replaced
        if (PracticeFolder == null)
        {
            _settings.Folder = folder;                            // saved at once: a stopped download is found again
            _settings.Save(_settingsFile);
        }
        _bar.Value = 0;
        _bar.Visible = missing.Count > 0;
        _status.Text = "";
        Refresh();
        ulong shown = 0;
        void Report(SetupProgress p)                              // on the download's thread
        {
            var now = Time.GetTicksMsec();
            if (p.Stage == "download" && p.Bytes < p.Total && now - shown < 200) return;
            shown = now;
            Callable.From(() => Progress(p, cancel)).CallDeferred();
            if (PracticeFolder != null && p.Stage != "download") Thread.Sleep(1200);       // long enough to be read (this is not the main thread)
        }
        SetupResult result;
        Func<string, long>? room = PracticeFolder == null ? null : _ => long.MaxValue;      // (practice needs no room)
        try { result = await Task.Run(() => ChatSetup.RunAsync(into, missing, _fetcher, Report, cancel.Token, room)); }
        catch (Exception e) { result = new SetupResult(false, SetupProblem.Write, e.Message); }
        if (!IsInstanceValid(this)) return;
        _cancel = null;
        cancel.Dispose();
        _bar.Visible = false;
        if (result.Ok)
        {
            if (PracticeFolder == null)
            {
                var model = _config.SetupItems.FirstOrDefault(i => !i.IsHelper);
                if (model != null) _settings.Model = model.File;
                _settings.Save(_settingsFile);
                _status.Text = Word("done", "Done.");
            }
            else if (ModelIn(folder) is { } found)                // the rehearsal ends well: the files that are really there are taken into use
            {
                _settings.Remember(folder, found);
                _settings.Save(_settingsFile);
                _status.Text = Word("practice_done", "Rehearsal done. She now uses {model}.").Replace("{model}", found);
            }
            else _status.Text = Word("practice_empty", "Rehearsal done, but that folder has no program and model, so she still has none.");
            _helper.Stop();                                       // (also forgets an earlier failed start)
            Installed?.Invoke();
        }
        else _status.Text = Trouble(result);
        Refresh();
    }

    void Progress(SetupProgress p, CancellationTokenSource run)
    {
        if (_cancel != run) return;
        _bar.Value = p.Total > 0 ? (double)p.Bytes / p.Total : 0;
        var stage = p.Stage == "download" ? Word("stage_download", "Downloading") : p.Stage == "check" ? Word("stage_check", "Checking") : Word("stage_place", "Unpacking");
        _status.Text = $"{p.Number}/{p.Count}  {stage} {p.Name}" + (p.Stage == "download" ? $"  {SizeText(p.Bytes)} / {SizeText(p.Total)}" : "");
    }

    string Trouble(SetupResult result)
    {
        var key = result.Problem == SetupProblem.Download ? "problem_download" : result.Problem;     // ("download" is the button)
        var text = Word(key, result.Problem);
        if (result.Problem == SetupProblem.NoSpace && result.Detail.Split('|') is { Length: 2 } n && long.TryParse(n[0], out var need) && long.TryParse(n[1], out var free))
            return text.Replace("{need}", SizeText(need)).Replace("{free}", SizeText(free));
        return text.Replace("{detail}", result.Detail);
    }

    public async void Open(Rect2I screen)
    {
        if (!_built) Build();
        if (Showing) { GrabFocus(); return; }
        LeaveList();
        if (!Busy) { _folder.Text = _settings.Folder; _status.Text = ""; Refresh(); }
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
        Raise?.Invoke(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, GetWindowId()));
        _fade = CreateTween();
        _fade.TweenProperty(_root, "modulate:a", 1f, 0.2);
    }

    /// <summary>Puts the sheet away. A running download goes on.</summary>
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
        if (!Visible || e is not InputEventKey { Pressed: true, Keycode: Key.Escape }) return;
        if (Browsing) LeaveList(); else Close();
    }
}
