using System;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Platform;

namespace Lily.App;

/// <summary>
/// Puts the presents that are waiting on the desktop and passes clicks on them to the Brain. Nothing shows while there is none,
/// while <see cref="Blocked"/> says so (she is hidden, the intro runs) or with a full-screen window in front. Looked at again when
/// something changes and once every few seconds (so a new day brings its present).
/// </summary>
public partial class PresentPile : Node
{
    readonly Brain _brain;
    readonly BodyController _body;
    readonly IDesktopSensor _sensor;
    int? _x;

    public PresentWindow Window { get; } = new();
    public Func<bool> Blocked { get; set; } = () => false;
    public Action<long>? Raise { get; set; }
    /// <summary>What the last click did (<see cref="Brain.ClickPresent"/>), for the self-test.</summary>
    public string LastClick { get; private set; } = "";

    public PresentPile(Brain brain, BodyController body, IDesktopSensor sensor)
    {
        (_brain, _body, _sensor) = (brain, body, sensor);
    }

    public override void _Ready()
    {
        AddChild(Window);
        Window.Open(_body.UsableRect().Position);
        Window.Clicked += Click;
        var timer = new Timer { WaitTime = 2, Autostart = true };
        timer.Timeout += Sync;
        AddChild(timer);
        _brain.Changed += Sync;
        _sensor.ForegroundChanged += OnForeground;
        Sync();
    }

    public override void _ExitTree()
    {
        _brain.Changed -= Sync;
        _sensor.ForegroundChanged -= OnForeground;
    }

    void OnForeground(WindowId id) => Sync();

    public void Click()
    {
        LastClick = _brain.ClickPresent(Window.SpotX, Window.Shake);
    }

    public void Sync()
    {
        var owed = _brain.PresentsOwed;
        // while she holds one, it is not in the pile
        var count = owed.Count - (_brain.Unwrapping ? 1 : 0);
        if (count <= 0 || Blocked() || _sensor.IsFullscreen(_sensor.GetForeground())) { Window.Clear(); return; }
        var front = owed[_brain.Unwrapping ? 1 : 0];
        var picture = BodySprite.FindPicture($"present_{_brain.Presents.WrapFor(front)}");
        if (picture == null) return;
        var behind = count > 1 ? BodySprite.FindPicture($"present_{_brain.Presents.WrapFor(owed[owed.Count - count + 1])}") : null;
        var room = _body.UsableRect();
        // it stays where it was set down, unless she is now on another screen
        if (_x is not { } x || x < room.Position.X || x > room.End.X) _x = x = room.Position.X + (int)(room.Size.X * 0.82);
        var fresh = !Window.Active;
        Window.Put(x, room.End.Y, picture, behind, count);
        if (fresh) Raise?.Invoke(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, Window.GetWindowId()));
    }
}
