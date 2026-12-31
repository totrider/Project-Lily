using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// The dust her shield throws up while she slides on it: a low window along the stretch of ground she will slide over, so the dust stays
/// where it was thrown up. Under the rules of <see cref="OverlayWindow"/>; only the box around the dust is let through.
/// </summary>
public partial class SledTrail : OverlayWindow
{
    readonly DustPuffs _dust = new() { Pixel = 2 };
    bool _ready;

    public int Puffs => _dust.Count;

    public SledTrail()
    {
        AddChild(_dust);
        _dust.Moved = Region;
    }

    public async void Begin(Rect2I box)
    {
        var generation = Restart();
        _ready = false;
        Hold();
        _dust.Clear();
        _dust.Pixel = BodySprite.ArtScale;
        box = Fit(box);
        Position = box.Position;
        Size = box.Size;
        if (await Settle(generation)) { _ready = true; Region(); }
    }

    /// <summary>A puff at a spot on the ground (desktop px), thrown mostly toward <paramref name="way"/>.</summary>
    public void Puff(Vector2 at, float strength, int way)
    {
        var spot = at - Position;
        if (new Rect2(Vector2.Zero, Size).Grow(-4).HasPoint(spot)) _dust.Burst(spot, strength, way);
    }

    void Region()
    {
        if (!_ready || !_dust.Alive) { Hold(); return; }
        var b = _dust.Box.Grow(6 * BodySprite.ArtScale).Intersection(new Rect2(Vector2.Zero, Size));
        if (b.Size.X < 1 || b.Size.Y < 1) { Hold(); return; }
        DisplayServer.WindowSetMousePassthrough(new[] { b.Position, new Vector2(b.End.X, b.Position.Y), b.End, new Vector2(b.Position.X, b.End.Y) }, GetWindowId());
    }
}
