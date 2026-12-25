using System;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// The signpost she leaves on the ground while she is out on an expedition (Brain.Expedition.cs), with a square over it for each
/// thing her sack takes, lit for each she has found. One small window under the rules of <see cref="OverlayWindow"/>. A click on it
/// calls her back.
/// </summary>
public partial class SignWindow : OverlayWindow
{
    readonly Sprite2D _picture = new() { TextureFilter = CanvasItem.TextureFilterEnum.Nearest, Centered = false, Visible = false };

    readonly Pips _pips = new() { Visible = false };

    public bool Standing { get; private set; }
    /// <summary>What it shows: so many of so many.</summary>
    public (int Found, int Room) Shows => (_pips.Found, _pips.Room);
    public event Action? Clicked;

    public SignWindow()
    {
        AddChild(_picture);
        AddChild(_pips);
    }

    public void Show(int found, int room)
    {
        if ((found, room) == Shows) return;
        (_pips.Found, _pips.Room) = (found, room);
        _pips.QueueRedraw();
    }

    /// <summary>Stands it with its foot at <paramref name="foot"/> (desktop px).</summary>
    public async void Stand(Vector2I foot, int found, int room)
    {
        if (BodySprite.ExpeditionPicture("sign") is not { } picture) return;
        var generation = Restart();
        Hold();
        Standing = true;
        _picture.Visible = _pips.Visible = false;
        Show(found, room);
        _picture.Texture = picture;
        _picture.Scale = Vector2.One * BodySprite.ArtScale;
        var art = BodySprite.ArtScale;
        var above = Pips.Height(room) + 2;                                        // art px over the sign
        _pips.Scale = _picture.Scale;
        _picture.Position = new Vector2(0, above * art).Round();
        var size = (Vector2I)((picture.GetSize() + new Vector2(0, above)) * art).Ceil();
        var box = Fit(new Rect2I(foot - new Vector2I(size.X / 2, size.Y), size));
        Position = box.Position;
        Size = box.Size;
        if (!await Settle(generation)) return;
        _picture.Visible = _pips.Visible = true;
        var s = (Vector2)Size;
        DisplayServer.WindowSetMousePassthrough(new[] { Vector2.Zero, new Vector2(s.X, 0), s, new Vector2(0, s.Y) }, GetWindowId());
        MousePassthrough = false;
    }

    public void PutAway()
    {
        Cancel();
        Standing = false;
        Hold();
        _picture.Visible = _pips.Visible = false;
        Size = IdleSize;
    }

    /// <summary>Six to a row, 5 x 5 art px each with their outlines shared: 25 wide, as the sign is.</summary>
    sealed partial class Pips : Node2D
    {
        const int Columns = 6;
        public int Found, Room;

        public static int Height(int room) => (room + Columns - 1) / Columns * 4 + 1;

        public override void _Draw()
        {
            for (var i = 0; i < Room; i++)
            {
                var at = new Vector2(i % Columns * 4, i / Columns * 4);
                DrawRect(new Rect2(at, new Vector2(5, 5)), new Color("3a2210"));
                DrawRect(new Rect2(at + Vector2.One, new Vector2(3, 3)), i < Found ? new Color("f5c832") : new Color("7e6a55"));
            }
        }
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
