using System;
using Godot;

namespace Lily.Body;

// Fishing: the bucket she sits on, behind her body. The pond, rod and line are a window of their own (FishingWindow.cs).
public partial class BodySprite
{
    // it springs up under her, and once she has stood up it hops, falls flat and is gone (seconds, width, height, how solid)
    static readonly Pop.Key[] SeatComes = { new(0f, 0.5f, 0.05f, 0f), new(0.09f, 1.25f, 0.45f, 1f), new(0.2f, 0.88f, 1.15f, 1f), new(0.3f, 1f, 1f, 1f) };
    /// <summary>How the bucket goes (the pond's window plays it too, for a bucket she was carried off from).</summary>
    public static readonly Pop.Key[] SeatGoes = { new(0f, 1f, 1f, 1f), new(0.08f, 0.88f, 1.15f, 1f), new(0.2f, 1.25f, 0.4f, 1f), new(0.3f, 0.5f, 0.05f, 0f) };

    Sprite2D _seat = null!;
    Tween? _seatTween;
    Vector2[] _seatRegion = Array.Empty<Vector2>();
    Vector2 _seatFoot;

    void LoadFish()
    {
        _seat = new Sprite2D { Centered = true, TextureFilter = TextureFilterEnum.Nearest, Visible = false, ZIndex = -1 };
        AddChild(_seat);
    }

    /// <summary>A seat springs up with its bottom edge at <paramref name="foot"/> (window px).</summary>
    public void ShowSeat(Texture2D picture, Vector2 foot, bool mirrored, float speed)
    {
        (_seat.Visible, _seat.Texture, _seat.FlipH, _seatFoot) = (true, picture, mirrored, foot);
        // room for all it stretches
        var size = picture.GetSize() * PixelScale * new Vector2(1.25f, 1.15f);
        Vector2 min = foot - new Vector2(size.X / 2f + 6, size.Y + 6), max = foot + new Vector2(size.X / 2f + 6, 6);
        _seatRegion = new[] { min, new Vector2(max.X, min.Y), max, new Vector2(min.X, max.Y) };
        ApplyHitboxAfterDraw();
        MoveSeat(SeatComes, null, speed, () => { });
    }

    /// <summary>It sinks away where it stands.</summary>
    public void SeatAway(float speed)
    {
        if (!_seat.Visible) return;
        var scale = _seat.Scale / PixelScale;
        MoveSeat(SeatGoes, (scale.X, scale.Y, _seat.Modulate.A), speed, HideSeat);
    }

    /// <summary>It is gone at once.</summary>
    public void HideSeat()
    {
        _seatTween?.Kill();
        _seatTween = null;
        if (!_seat.Visible) return;
        _seat.Visible = false;
        _seatRegion = Array.Empty<Vector2>();
        if (!_regionDeferred) ApplyHitbox();
    }

    void MoveSeat(Pop.Key[] keys, (float, float, float)? now, float speed, Action then)
    {
        _seatTween?.Kill();
        _seatTween = Pop.Run(this, keys, now, speed, (x, y, alpha) =>
        {
            _seat.Scale = new Vector2(x, y) * PixelScale;
            _seat.Position = _seatFoot - new Vector2(0, _seat.Texture.GetHeight() * y * PixelScale / 2f);
            _seat.Modulate = new Color(1, 1, 1, alpha);
        }, () => { _seatTween = null; then(); });
    }

    public bool SeatShowing => _seat.Visible;
    /// <summary>True while it springs up or sinks away.</summary>
    public bool SeatMoves => _seatTween != null;
    /// <summary>The middle of its bottom edge, window px.</summary>
    public Vector2 SeatFoot => _seatFoot;
    public Vector2 SeatScale => _seat.Scale / PixelScale;
}
