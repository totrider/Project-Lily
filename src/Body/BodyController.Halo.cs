namespace Lily.Body;

// The halo from a wish (BodySprite.Halo.cs draws it).
public partial class BodyController
{
    public void WearHalo(bool on) => _sprite.SetHalo(on);
}
