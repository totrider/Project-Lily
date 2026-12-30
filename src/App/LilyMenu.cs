using System;
using System.Collections.Generic;
using Godot;
using Lily.Body;
using Lily.Platform;

namespace Lily.App;

/// <summary>
/// The small menu a right-click on her opens: the things that are about her (talk, her character window). Everything about the
/// program (settings, debug mode, quit) stays on the tray icon. An entry is one call of <see cref="Add"/>.
/// She stands still while it is open. No submenus: beside the engine's popup they showed as a white box.
/// </summary>
public partial class LilyMenu : Node
{
    sealed record Entry(string Label, Action Chosen, Func<string?>? WhyNot);

    readonly List<Entry> _entries = new();
    readonly IDesktopSensor _sensor;
    readonly BodyController _body;
    ulong _shownAt, _closedAt;

    public PopupMenu Menu { get; } = new() { PreferNativeMenu = false, AlwaysOnTop = true };      // (the engine's own popup, like the tray's: the system's freezes her)

    public LilyMenu(IDesktopSensor sensor, BodyController body)
    {
        _sensor = sensor;
        _body = body;
        AddChild(Menu);
        Menu.IdPressed += id => { if (_entries[(int)id] is var e && e.WhyNot?.Invoke() == null) e.Chosen(); };
        Menu.PopupHide += OnClosed;
        Menu.FocusExited += Close;
    }

    public override void _EnterTree()
    {
        _body.AskedForMenu += Open;
        _body.Grabbed += Close;
        _sensor.ForegroundChanged += OnForeground;
        _sensor.EscapePressed += Close;
    }

    public override void _ExitTree()
    {
        _body.AskedForMenu -= Open;
        _body.Grabbed -= Close;
        _sensor.ForegroundChanged -= OnForeground;
        _sensor.EscapePressed -= Close;
        _sensor.SetEscapeWatch(false);
        _body.HoldStill(false);
    }

    /// <summary>One more entry. <paramref name="whyNot"/>, asked each time the menu opens: a few words why it cannot be used now (it is greyed), or null.</summary>
    public void Add(string label, Action chosen, Func<string?>? whyNot = null)
    {
        Menu.AddItem(label, _entries.Count);
        _entries.Add(new Entry(label, chosen, whyNot));
    }

    /// <summary>Opens it at a place on the desktop; a second right-click puts it away again.</summary>
    public void Open(Vector2I at)
    {
        if (Menu.Visible) { Close(); return; }
        if (Time.GetTicksMsec() - _closedAt < 250) return;      // that very click has just closed it (the engine closes a popup on any click beside it)
        for (var i = 0; i < _entries.Count; i++)
        {
            var why = _entries[i].WhyNot?.Invoke();
            Menu.SetItemText(i, why == null ? _entries[i].Label : $"{_entries[i].Label} ({why})");
            Menu.SetItemDisabled(i, why != null);
        }
        Menu.ResetSize();
        _shownAt = Time.GetTicksMsec();
        _body.HoldStill(true);
        _sensor.SetEscapeWatch(true);
        PopupPlace.Open(Menu, at);
    }

    public void Close()
    {
        if (Menu.Visible) Menu.Hide();
    }

    void OnClosed()
    {
        _closedAt = Time.GetTicksMsec();
        _sensor.SetEscapeWatch(false);
        _body.HoldStill(false);
    }

    // a click in another program's window (the popup itself never has the focus); opening it may shift the foreground for a moment
    void OnForeground(WindowId id)
    {
        if (Time.GetTicksMsec() - _shownAt > 400) Close();
    }
}
