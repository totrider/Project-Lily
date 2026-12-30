using Godot;

namespace Lily.App;

/// <summary>Opens one of her popup menus at a place on the desktop: above it, inside the screen that place is on.</summary>
public static class PopupPlace
{
    public static void Open(PopupMenu menu, Vector2I at)
    {
        // the screen of the click, not the one Lily (the menu's parent window) is on: a popup is kept on its parent's screen
        // unless it is told which screen it belongs to
        var index = DisplayServer.GetScreenFromRect(new Rect2(at, Vector2.One));
        if (index < 0) index = DisplayServer.GetPrimaryScreen();
        var size = (Vector2I)menu.GetContentsMinimumSize();
        var place = For(at, size, DisplayServer.ScreenGetUsableRect(index));
        menu.Popup(new Rect2I(place, size));
        // Popup() clamps the rectangle to its parent window's screen (Lily's), so set the real position afterwards.
        menu.Position = place;
        menu.GrabFocus();
    }

    public static Vector2I For(Vector2I at, Vector2I size, Rect2I screen) => new(
        Mathf.Max(screen.Position.X, Mathf.Min(at.X, screen.End.X - size.X)),
        Mathf.Max(screen.Position.Y, Mathf.Min(at.Y - size.Y, screen.End.Y - size.Y)));
}
