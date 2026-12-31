using System;
using Godot;

namespace Lily.Body;

// One of her shields held in the way of something that comes at her or at what she has (why and when: Brain.ShieldExtras.cs). Over her head
// she really holds it, with both hands, the way she holds up a find; beside her it is on her arm on that side, whatever pose she is in.
public partial class BodyController
{
    bool _covering;
    Tween? _coverTween;

    /// <summary>A shield is up now.</summary>
    public bool Covering => _coverTween != null;
    /// <summary>How often something has landed on it.</summary>
    public int CoverHits { get; private set; }

    static Texture2D? ShieldFlat(string id) => BodySprite.Part($"wieldpart_flat{id[1..]}_00.png");
    static Vector2 Pocket => new(BodySprite.WindowSize.X / 2f - 22f * K, BodySprite.FeetY - 76f * K);

    /// <summary>The top of a shield held over her head (desktop px): what falls on her lands there.</summary>
    public Vector2 CoverPoint => (Vector2)_win.Position + new Vector2(BodySprite.WindowSize.X / 2f, _sprite.CoverShowing ? _sprite.CoverBox.Position.Y + 4 : BodySprite.FeetY - BodySprite.Headroom);

    /// <summary>
    /// A shield over her head for so long. On her feet she stops what she is doing and holds it up; already falling, it is only over her.
    /// </summary>
    public bool CoverOver(string shield, double seconds)
    {
        if (ShieldFlat(shield) is not { } flat || Asleep || State == BodyState.Carried || _tumbleActive || InScene) return false;
        var half = flat.GetHeight() * BodySprite.ArtScale / 2f;
        var at = new Vector2(BodySprite.WindowSize.X / 2f, BodySprite.FeetY - BodySprite.Headroom - half);
        if (State is BodyState.Ground or BodyState.Perched)
        {
            StopTween();
            _wander.Stop();
            if (_sprite.HasAnimation("present_start") && _sprite.TryGetHold("present", out var hands))
            {
                _covering = true;
                _sprite.Play("present_start");                          // (runs on into the "present" loop)
                _sprite.SetPlaybackScale(2.5f);
                at = new Vector2(hands.X, hands.Y - half + 4 * BodySprite.ArtScale);
            }
        }
        ShowShield(flat, at, seconds, false, true);
        return true;
    }

    /// <summary>
    /// A shield on her arm on one side (-1 left, +1 right) for so long, its middle at <paramref name="y"/> (window px) as far as the window lets it.
    /// </summary>
    public bool CoverBeside(string shield, int side, float y, double seconds)
    {
        if (_sprite.Wielder is not { } arms || !arms.Shields.TryGetValue(shield, out var held) || BodySprite.Part(held.File) is not { } picture) return false;
        if (Asleep || State == BodyState.Carried || _tumbleActive) return false;
        var half = picture.GetSize() * BodySprite.ArtScale / 2f;
        var at = new Vector2(BodySprite.WindowSize.X / 2f + side * 19 * BodySprite.ArtScale, Mathf.Clamp(y, half.Y + 2, Math.Max(half.Y + 2, BodySprite.FeetY - half.Y)));
        ShowShield(picture, at, seconds, side > 0, false);
        return true;
    }

    void ShowShield(Texture2D picture, Vector2 at, double seconds, bool flipX, bool flipY)
    {
        _coverTween?.Kill();
        _sprite.ShowCover(picture, at, flipX, flipY);
        _sprite.MoveCover(Pocket, 0.3f);
        _coverTween = CreateTween();
        _coverTween.TweenMethod(Callable.From<float>(f => _sprite.MoveCover(Pocket.Lerp(at, f), 0.3f + 0.7f * f)), 0f, 1f, 0.12);
        _coverTween.TweenInterval(Math.Max(0.1, seconds));
        _coverTween.TweenMethod(Callable.From<float>(f => _sprite.MoveCover(at.Lerp(Pocket, f), 1f - 0.7f * f)), 0f, 1f, 0.22);
        _coverTween.TweenCallback(Callable.From(() =>
        {
            var held = _covering;
            EndCover();
            if (!held) return;
            _sprite.SetPlaybackScale(1f);
            UpdateAnimation();
            if (WanderEnabled) ScheduleWander();
        }));
    }

    /// <summary>Something has landed on the shield, going <paramref name="way"/>: it gives a little, and so does she.</summary>
    public void CoverHit(Vector2 way)
    {
        if (!Covering) return;
        CoverHits++;
        var push = way.Normalized() * 4 * BodySprite.ArtScale;
        var t = CreateTween();
        t.TweenMethod(Callable.From<float>(f => { if (Covering) _sprite.KnockCover(push * (1f - f)); }), 0f, 1f, 0.22);
        if (State is BodyState.Ground or BodyState.Perched) LandSquash(0.5f);
    }

    void EndCover()
    {
        _covering = false;
        if (_coverTween == null) return;
        _coverTween.Kill();
        _coverTween = null;
        _sprite.HideCover();
    }
}
