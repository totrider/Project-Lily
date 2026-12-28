using Godot;

namespace Lily.Body;

// Fishing: the bucket she sits on, behind her body. The pond, rod and line are a window of their own (FishingWindow.cs).
public partial class BodySprite
{
    Sprite2D _seat = null!;

    void LoadFish()
    {
        _seat = new Sprite2D { Centered = true, TextureFilter = TextureFilterEnum.Nearest, Visible = false, ZIndex = -1 };
        AddChild(_seat);
    }

    /// <summary>A seat with its bottom edge at <paramref name="foot"/> (window px, inside the find's region); null = gone.</summary>
    public void ShowSeat(Texture2D? picture, Vector2 foot = default)
    {
        _seat.Visible = picture != null;
        _seat.Texture = picture;
        if (picture == null) return;
        _seat.Scale = Vector2.One * PixelScale;
        _seat.Position = (foot - new Vector2(0, picture.GetSize().Y * PixelScale / 2f)).Round();
    }

    public bool SeatShowing => _seat.Visible;
}
