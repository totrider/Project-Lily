using System;
using Godot;

namespace Lily.Body;

/// <summary>
/// The signpost she leaves on the ground while she is out on an expedition (Brain.Expedition.cs), with a square let into it for each
/// thing her sack takes, lit for each she has found. She sets it up herself: the window is made ready while she holds the sign in her
/// hand (<see cref="Stand"/>), and it drops from there into the ground. Once she is gone it goes to rest like any
/// <see cref="RestingSign"/>; a new find brings it back for a moment. A click on it calls her back, but only at full size.
/// </summary>
public sealed partial class SignWindow : RestingSign
{
    // art px in the picture (Art/Pipeline/lily_shop_sign.py, small_one): the first square's corner and the middle of the post's foot
    public static readonly Vector2I Squares = new(7, 8);
    protected override Vector2 FootDrawn => new(22, 31);
    /// <summary>Where she holds the post (art px in the picture as she carries it, the arrow pointing left: ahead of her as the rig is drawn).</summary>
    public static readonly Vector2 HeldGrip = new(28, 26);
    /// <summary>From that grip down to the post's foot (art px).</summary>
    public const int GripHeight = 5;
    public const int Columns = 6, Holes = 12, Step = 4;

    readonly Sprite2D _lit = Layer();

    public SignWindow() : base(SignRest.Expedition)
    {
        AddChild(_lit);
        _onTop = _lit;
    }

    /// <summary>The arrow points left: the way she went.</summary>
    public bool PointsLeft => _left;
    /// <summary>What it shows: so many of so many.</summary>
    public (int Found, int Room) Shows { get; private set; }

    public void Show(int found, int room)
    {
        if ((found, room) == Shows) return;
        var news = found > Shows.Found && _shown;
        Shows = (found, room);
        DrawLit();
        if (news) Rouse(NewsSeconds);
    }

    /// <summary>Makes it ready with its foot at <paramref name="foot"/> (desktop px), its arrow pointing left or right.</summary>
    public void Stand(Vector2I foot, int found, int room, bool left = false, float lift = 0)
    {
        if (BodySprite.ExpeditionPicture("sign") is not { } picture) return;
        Prepare(picture, foot, left, lift);
        Shows = (found, room);
        DrawLit();
    }

    /// <summary>The lit squares, as a picture that lies on the sign's (the empty ones are in that). A sack of another size than there are squares lights its share.</summary>
    void DrawLit()
    {
        var (found, room) = Shows;
        var lit = room == Holes || room <= 0 ? Math.Min(found, Holes) : Math.Min(Holes, found * Holes / room);
        var size = _picture.Texture is { } sign ? (Vector2I)sign.GetSize() : new Vector2I(50, 31);
        var image = Image.CreateEmpty(size.X, size.Y, false, Image.Format.Rgba8);
        for (var i = 0; i < lit; i++)
        {
            var column = _left ? Columns - 1 - i % Columns : i % Columns;      // (the picture is flipped then: they still fill from the left)
            var at = Squares + new Vector2I(column * Step + 1, i / Columns * Step + 1);
            image.FillRect(new Rect2I(at, new Vector2I(3, 3)), new Color("f2c53a"));
            image.SetPixelv(at, new Color("fff3a6"));
        }
        _lit.Texture = ImageTexture.CreateFromImage(image);
    }
}
