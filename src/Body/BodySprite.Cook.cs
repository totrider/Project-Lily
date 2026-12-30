using Godot;

namespace Lily.Body;

// Cooking: the little fire on the ground under her pan. The pan is in her hand (the swing rig), the pancake is the find
// sprite (so the window shows the whole of its flight), and what goes in is the feed sprite.
public partial class BodySprite
{
    Sprite2D _fire = null!;

    void LoadCook()
    {
        _fire = new Sprite2D { Centered = true, TextureFilter = TextureFilterEnum.Nearest, Visible = false };
        AddChild(_fire);
    }

    /// <summary>The fire with its bottom edge at <paramref name="foot"/> (window px, inside the find's region); null = out.
    /// <paramref name="behind"/> = behind her and what she holds.</summary>
    public void ShowFire(Texture2D? picture, Vector2 foot = default, float scale = 1f, bool behind = false)
    {
        _fire.Visible = picture != null;
        _fire.Texture = picture;
        if (picture == null) return;
        _fire.ZIndex = behind ? -2 : 0;                                      // -1 = a find put behind her (the roll on the stump)
        _fire.Scale = Vector2.One * (PixelScale * scale);
        _fire.Position = (foot - new Vector2(0, picture.GetSize().Y * PixelScale * scale / 2f)).Round();
    }

    public bool FireShowing => _fire.Visible;
}
