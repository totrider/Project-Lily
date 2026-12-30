using Godot;

namespace Lily.Body;

// Cooking: the little fire on the ground under her pan. The pan is in her hand (the swing rig), the pancake is the find
// sprite (so the window shows the whole of its flight), and what goes in is the feed sprite.
public partial class BodySprite
{
    Sprite2D _fire = null!, _potBack = null!, _soup = null!, _soupNext = null!, _potFront = null!;

    void LoadCook()
    {
        _fire = new Sprite2D { Centered = true, TextureFilter = TextureFilterEnum.Nearest, Visible = false };
        AddChild(_fire);
        Sprite2D Layer(int z, int cells = 1)
        {
            var s = new Sprite2D { Centered = true, TextureFilter = TextureFilterEnum.Nearest, Visible = false, ZIndex = z, Hframes = cells, Scale = Vector2.One * PixelScale };
            AddChild(s);
            return s;
        }
        _potBack = Layer(-2);                                                // behind her and the spoon, in this order
        _soup = Layer(-2, 4);
        _soupNext = Layer(-2, 4);
        _potFront = Layer(1);                                                // the pot's near side: the spoon stands in it
    }

    /// <summary>The pot over its fire, or the oven, one frame of it (all its pictures are the same box; its bottom edge at <paramref name="foot"/>).
    /// <paramref name="before"/> = what is in front of what she holds, null = nothing; <paramref name="flip"/> = drawn mirrored.</summary>
    public void ShowPot(Texture2D behind, Texture2D? before, Vector2 foot, int frame, bool flip = false)
    {
        (_potBack.Texture, _potFront.Texture) = (behind, before);
        var size = behind.GetSize() * PixelScale;
        var at = new Vector2(Mathf.Round(foot.X - size.X / 2f), foot.Y - size.Y) + size / 2f;
        foreach (var s in new[] { _potBack, _soup, _soupNext, _potFront }) { s.Position = at; s.Visible = s.Texture != null; s.FlipH = flip; }
        _soup.Frame = _soupNext.Frame = frame / 2 % 4;                       // the bubbles, slower than the flames
    }

    /// <summary>What is in the pot (null = nothing); <paramref name="next"/> = what it is turning into, <paramref name="turned"/> 0..1.</summary>
    public void SetSoup(Texture2D? now, Texture2D? next = null, float turned = 0f)
    {
        (_soup.Texture, _soupNext.Texture) = (now, next);
        _soup.Visible = now != null && _potBack.Visible;
        _soupNext.Visible = next != null && _potBack.Visible;
        _soupNext.Modulate = new Color(1, 1, 1, turned);
    }

    public void HidePot()
    {
        foreach (var s in new[] { _potBack, _soup, _soupNext, _potFront }) { s.Visible = false; s.Texture = null; }
    }

    public bool PotShowing => _potBack.Visible;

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
