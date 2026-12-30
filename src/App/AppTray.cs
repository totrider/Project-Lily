using Godot;
using Lily.Body;
using Lily.Platform;

namespace Lily.App;

/// <summary>
/// Lily's off switch: an icon in the system tray with a small menu.
///   Hide Lily / Show Lily: she disappears and does nothing at all until shown again.
///   Stay put: she stops wandering, but still perches and follows her window.
///   Quit.
/// The menu actions are public methods, so the quiet self-test can use them without a tray.
/// </summary>
public partial class AppTray : Node
{
    public const int HideItem = 1, StayItem = 2, QuitItem = 3, ContractItem = 4, DebugItem = 5, FollowItem = 6, TalkItem = 7, SettingsItem = 8, StreamerItem = 9, InventoryItem = 10;

    /// <summary>The user asked for the note to talk with her (the same as right-clicking her).</summary>
    public event System.Action? TalkRequested;

    /// <summary>She is out on an expedition: nobody to talk to, and the menu says so.</summary>
    public bool Out { get; private set; }

    public void SetOut(bool on)
    {
        Out = on;
        ShowTalk();
    }

    void ShowTalk()
    {
        var item = Menu.GetItemIndex(TalkItem);
        Menu.SetItemText(item, Out ? "Talk to Lily (out on an expedition)" : "Talk to Lily");
        Menu.SetItemDisabled(item, Hidden || Out);
    }

    /// <summary>The user asked to see her inventory.</summary>
    public event System.Action? InventoryRequested;

    /// <summary>She was hidden or shown again.</summary>
    public event System.Action<bool>? HiddenChanged;

    /// <summary>"Visit the window in front" was switched on or off (so the app can remember it).</summary>
    public event System.Action<bool>? FollowToggled;

    /// <summary>The user asked to see the contract again.</summary>
    public event System.Action? ContractRequested;

    /// <summary>The user asked for the settings sheet (the extra choices that are not on the contract).</summary>
    public event System.Action? SettingsRequested;

    /// <summary>The user ticked or unticked "Streamer mode" (the app switches it and answers with <see cref="ShowStreamer"/>).</summary>
    public event System.Action<bool>? StreamerRequested;

    /// <summary>Debug mode was switched on or off.</summary>
    public event System.Action<bool>? DebugToggled;

    /// <summary>
    /// Quit asks this first, if set: she is sucked into the crystal and the callback quits. Null (the quiet test): the program quits at once.
    /// Asking twice while it runs quits at once.
    /// </summary>
    public System.Action<System.Action>? QuitVia { get; set; }

    /// <summary>The crystal she comes out of when she is shown again (null: she just appears, as in the quiet test).</summary>
    public Lily.Intro.CrystalTransit? Transit { get; set; }

    IDesktopSensor _sensor = null!;
    long _handle;
    BodyController _body = null!;
    BodySprite _sprite = null!;

    /// <summary>Whether she wanders when "Stay put" is off (the app's own setting).</summary>
    public bool WanderWhenFree { get; set; } = true;

    public PopupMenu Menu { get; private set; } = null!;
    public bool Hidden { get; private set; }
    public bool StayPut { get; private set; }

    public void Setup(IDesktopSensor sensor, long nativeHandle, BodyController body, BodySprite sprite)
    {
        _sensor = sensor; _handle = nativeHandle; _body = body; _sprite = sprite;
        WanderWhenFree = body.WanderEnabled;

        // The menu is the engine's own popup window, not the system's native tray menu: the native one blocks the whole
        // program while it is open, so she froze. (Needs embed_subwindows=false, or it would open inside her tiny window.)
        Menu = new PopupMenu { PreferNativeMenu = false, AlwaysOnTop = true };
        Menu.AddItem("Talk to Lily", TalkItem);
        Menu.AddItem("Hide Lily", HideItem);
        Menu.AddItem("Character...", InventoryItem);
        Menu.AddCheckItem("Visit the window in front", FollowItem);
        Menu.AddCheckItem("Stay put", StayItem);
        Menu.AddCheckItem("Streamer mode", StreamerItem);
        Menu.AddItem("Contract...", ContractItem);
        Menu.AddItem("Settings...", SettingsItem);
        Menu.SetItemChecked(Menu.GetItemIndex(FollowItem), body.FollowActiveWindows);
        Menu.AddCheckItem("Debug mode", DebugItem);
        Menu.AddSeparator();
        Menu.AddItem("Quit", QuitItem);
        Menu.IdPressed += OnMenu;
        Menu.FocusExited += () => Menu.Hide();         // clicking the desktop or Lily closes it
        // The popup never gets real focus, so clicking another program's window does not reach it: that shows up as the
        // foreground window changing. (Ignore the first moment, in case opening the menu itself shifts the foreground.)
        _sensor.ForegroundChanged += _ => { if (Menu.Visible && Time.GetTicksMsec() - _shownAt > 400) Menu.Hide(); };
        AddChild(Menu);

        if (!DisplayServer.HasFeature(DisplayServer.Feature.StatusIndicator)) return;   // no tray here (headless test)
        _plainIcon = GD.Load<Texture2D>("res://assets/ui/tray_icon.png");
        var icon = new StatusIndicator
        {
            Icon = _plainIcon,
            Tooltip = "Lily",
        };
        AddChild(icon);
        _icon = icon;
        ShowStreamer(Streamer);
        icon.Pressed += (_, at) => ShowMenu(at);   // left or right click
    }

    /// <summary>Opens the menu at the tray icon: above the pointer and inside the screen.</summary>
    void ShowMenu(Vector2I at)
    {
        if (Menu.Visible) { Menu.Hide(); return; }
        var size = (Vector2I)Menu.GetContentsMinimumSize();
        // the screen of the tray icon, not the one Lily (the menu's parent window) is on: a popup is kept on its parent's screen
        // unless it is told which screen it belongs to
        var index = DisplayServer.GetScreenFromRect(new Rect2(at, Vector2.One));
        if (index < 0) index = DisplayServer.GetPrimaryScreen();
        var screen = DisplayServer.ScreenGetUsableRect(index);
        var x = Mathf.Clamp(at.X, screen.Position.X, screen.End.X - size.X);
        var y = Mathf.Clamp(at.Y - size.Y, screen.Position.Y, screen.End.Y - size.Y);
        _shownAt = Time.GetTicksMsec();
        Menu.Popup(new Rect2I(x, y, size.X, size.Y));
        // Popup() clamps the rectangle to its parent window's screen (Lily's), so set the real position afterwards.
        Menu.Position = new Vector2I(x, y);
        Menu.GrabFocus();
    }

    ulong _shownAt;

    StatusIndicator? _icon;
    Texture2D? _plainIcon, _markedIcon;

    /// <summary>Whether the menu shows streamer mode as on.</summary>
    public bool Streamer { get; private set; }

    /// <summary>
    /// Streamer mode went on or off (by itself or by hand): the menu's tick follows, and the tray icon gets a red dot and says so
    /// in its tooltip, so it can be seen at a glance.
    /// </summary>
    public void ShowStreamer(bool on)
    {
        Streamer = on;
        Menu.SetItemChecked(Menu.GetItemIndex(StreamerItem), on);
        if (_icon == null) return;
        _icon.Tooltip = on ? "Lily (streamer mode)" : "Lily";
        if (on) _markedIcon ??= Marked(_plainIcon);
        _icon.Icon = on && _markedIcon != null ? _markedIcon : _plainIcon;
    }

    /// <summary>The tray picture with a red dot in its lower right corner (null if the picture cannot be read).</summary>
    static Texture2D? Marked(Texture2D? plain)
    {
        var image = plain?.GetImage();
        if (image == null || image.IsEmpty()) return null;
        if (image.IsCompressed() && image.Decompress() != Error.Ok) return null;
        image.Convert(Image.Format.Rgba8);
        int w = image.GetWidth(), h = image.GetHeight();
        var r = Mathf.Max(2f, Mathf.Min(w, h) * 0.24f);
        var c = new Vector2(w - r - 0.5f, h - r - 0.5f);
        for (var y = 0; y < h; y++)
            for (var x = 0; x < w; x++)
            {
                var d = new Vector2(x, y).DistanceTo(c);
                if (d <= r) image.SetPixel(x, y, d > r - Mathf.Max(1f, r * 0.28f) ? Colors.White : new Color("e02828"));
            }
        return ImageTexture.CreateFromImage(image);
    }

    void OnMenu(long id)
    {
        switch (id)
        {
            case HideItem: SetHidden(!Hidden); break;
            case InventoryItem: InventoryRequested?.Invoke(); break;
            case StayItem: SetStayPut(!StayPut); break;
            case StreamerItem: StreamerRequested?.Invoke(!Streamer); break;
            case FollowItem: SetFollowActive(!_body.FollowActiveWindows); break;
            case ContractItem: ContractRequested?.Invoke(); break;
            case SettingsItem: SettingsRequested?.Invoke(); break;
            case TalkItem: if (!Hidden && !Out) TalkRequested?.Invoke(); break;
            case DebugItem: SetDebug(!Debug); break;
            case QuitItem: RequestQuit(); break;
        }
    }

    bool _quitting;

    /// <summary>The Quit item: through the crystal when there is one, otherwise (or on a second press) at once.</summary>
    public void RequestQuit()
    {
        if (QuitVia == null || _quitting || Hidden) { GetTree().Quit(); return; }
        _quitting = true;
        QuitVia(() => GetTree().Quit());
    }

    /// <summary>Hidden, she is off: no window, no movement, no blinking, and desktop events are ignored.</summary>
    public void SetHidden(bool hidden)
    {
        if (hidden == Hidden) return;
        Hidden = hidden;
        Menu.SetItemText(Menu.GetItemIndex(HideItem), hidden ? "Show Lily" : "Hide Lily");
        ShowTalk();
        HiddenChanged?.Invoke(hidden);
        if (hidden)
        {
            _body.Sleep();
            _sprite.Pause();
            _sensor.SetOverlayVisible(_handle, false);
        }
        else if (Transit != null) Transit.PopOut();                 // she comes out of the crystal
        else
        {
            _sensor.SetOverlayVisible(_handle, true);
            _sprite.Resume();
            _body.Wake();
        }
    }

    public bool Debug { get; private set; }

    public void SetDebug(bool on)
    {
        if (Debug == on) return;
        Debug = on;
        Menu.SetItemChecked(Menu.GetItemIndex(DebugItem), on);
        DebugToggled?.Invoke(on);
    }

    public void SetFollowActive(bool follow)
    {
        Menu.SetItemChecked(Menu.GetItemIndex(FollowItem), follow);
        _body.FollowActiveWindows = follow;
        FollowToggled?.Invoke(follow);
    }

    public void SetStayPut(bool stay)
    {
        StayPut = stay;
        Menu.SetItemChecked(Menu.GetItemIndex(StayItem), stay);
        _body.SetWandering(WanderWhenFree && !stay);
    }
}
