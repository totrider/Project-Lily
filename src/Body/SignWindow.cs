using System;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// The signpost she leaves on the ground while she is out on an expedition (Brain.Expedition.cs), one small window under the
/// rules of <see cref="OverlayWindow"/>. A click on it calls her back.
/// </summary>
public partial class SignWindow : OverlayWindow
{
    readonly Sprite2D _picture = new() { TextureFilter = CanvasItem.TextureFilterEnum.Nearest, Centered = false, Visible = false };

    public bool Standing { get; private set; }
    public event Action? Clicked;

    public SignWindow() => AddChild(_picture);

    /// <summary>Stands it with its foot at <paramref name="foot"/> (desktop px).</summary>
    public async void Stand(Vector2I foot)
    {
        if (BodySprite.ExpeditionPicture("sign") is not { } picture) return;
        var generation = Restart();
        Hold();
        Standing = true;
        _picture.Visible = false;
        _picture.Texture = picture;
        _picture.Scale = Vector2.One * BodySprite.ArtScale;
        var size = (Vector2I)(picture.GetSize() * BodySprite.ArtScale);
        var box = Fit(new Rect2I(foot - new Vector2I(size.X / 2, size.Y), size));
        Position = box.Position;
        Size = box.Size;
        if (!await Settle(generation)) return;
        _picture.Visible = true;
        var s = (Vector2)Size;
        DisplayServer.WindowSetMousePassthrough(new[] { Vector2.Zero, new Vector2(s.X, 0), s, new Vector2(0, s.Y) }, GetWindowId());
        MousePassthrough = false;
    }

    public void PutAway()
    {
        Cancel();
        Standing = false;
        Hold();
        _picture.Visible = false;
        Size = IdleSize;
    }

    public override void _Input(InputEvent e)
    {
        if (e is InputEventMouseButton { ButtonIndex: MouseButton.Left, Pressed: true }) Click();
    }

    /// <summary>One click on it (the mouse, or a test).</summary>
    public void Click()
    {
        if (Standing) Clicked?.Invoke();
    }
}
