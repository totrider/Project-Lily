using System;
using Godot;

namespace Lily.Body;

/// <summary>
/// The travelling shop's sign (Brain.Shop.cs): an inn sign with a big coin, which stands on the ground for as long as the shop is
/// here and rests like her expedition sign (<see cref="RestingSign"/>, with settings of its own). A left click opens the shop, a
/// right click sends it away, at any size.
/// </summary>
public sealed partial class ShopSignWindow : RestingSign
{
    // the middle of the post's foot in the picture (Art/Pipeline/lily_shop_sign.py, for_game)
    protected override Vector2 FootDrawn => new(9, 68);
    /// <summary>How wide it is (art px), and how high it drops from (desktop px).</summary>
    public const int Wide = 50;
    const float DropHeight = 50;

    public event Action? Dismissed;

    public ShopSignWindow() : base(SignRest.Shop) { }

    /// <summary>It was put up the wrong way round, on its head (a joke day).</summary>
    public bool UpsideDown { get; private set; }

    static Texture2D? _onItsHead;

    static Texture2D OnItsHead(Texture2D picture)
    {
        if (_onItsHead != null) return _onItsHead;
        var image = (Image)picture.GetImage().Duplicate();
        if (image.IsCompressed()) image.Decompress();
        image.FlipY();
        return _onItsHead = ImageTexture.CreateFromImage(image);
    }

    /// <summary>It drops onto the ground at <paramref name="foot"/> (desktop px). False without its picture.</summary>
    public bool Appear(Vector2I foot, bool upsideDown = false)
    {
        if (BodySprite.Part("shop_sign_00.png") is not { } picture) return false;
        UpsideDown = upsideDown;
        if (upsideDown) picture = OnItsHead(picture);
        Prepare(picture, foot, false, DropHeight);
        Plant();
        Leave();
        return true;
    }

    public override void RightClick()
    {
        if (Standing) Dismissed?.Invoke();
    }
}
