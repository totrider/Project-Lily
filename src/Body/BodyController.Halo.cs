namespace Lily.Body;

// The halo and the wings from a wish (BodySprite.Halo.cs and BodySprite.Wings.cs draw them).
public partial class BodyController
{
    public void WearHalo(bool on) => _sprite.SetHalo(on);
    public void WearWings(string? set) => _sprite.SetWings(set);
}
