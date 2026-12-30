using System;
using Godot;

namespace Lily.Body;

// Eating: while she sits she takes something out of her stash, lifts it to her mouth and finishes it in three bites. Getting
// up, or anything that ends the sit, puts an end to it (and the food is not eaten).
public partial class BodyController
{
    Tween? _eatTween;

    /// <summary>True while she is eating.</summary>
    public bool Eating { get; private set; }
    /// <summary>Playback speed of a snack (1 = as designed; the self-test speeds it up).</summary>
    public float EatSpeed { get; set; } = 1f;

    /// <summary>She eats <paramref name="food"/> where she sits; <paramref name="done"/> when it is gone. False if she is not seated.</summary>
    public bool Nibble(Texture2D food, Action done, Texture2D? empty = null)
    {
        if (Eating || _sit == null || _sprite.Current != $"sit{_sit}") return false;
        Eating = true;
        BowlEmptied = false;
        var speed = Math.Max(0.1f, EatSpeed);
        var lap = BodySprite.FrameToWindow(new Vector2(55.5f, 101f));       // (frame px of the sitting frames)
        var mouth = BodySprite.FrameToWindow(new Vector2(55.5f, 77f));
        if (_sitTimer.TimeLeft < 7 / speed) _sitTimer.Start(7 / speed);       // she stays until she has finished
        _sprite.SetFindFx(Colors.White, 0);
        _sprite.ShowFind(food, lap);
        _sprite.FindRegion(lap, mouth);
        _eatTween = CreateTween();
        _eatTween.TweenInterval(0.6 / speed);
        for (var bite = 1; bite <= 3; bite++)
        {
            var (number, size, before) = (bite, empty != null ? 1f : 1f - 0.22f * bite, empty != null ? 1f : 1.22f - 0.22f * bite);
            _eatTween.TweenMethod(Callable.From<float>(f => _sprite.MoveFind(lap.Lerp(mouth, f), before)), 0f, 1f, 0.3 / speed);
            _eatTween.TweenCallback(Callable.From(() => { _sprite.MoveFind(mouth, size); if (number == 3 && empty != null) { _sprite.TurnFind(empty, mouth); BowlEmptied = true; } _sprite.Chips(mouth, 3); }));
            _eatTween.TweenInterval(0.25 / speed);
            _eatTween.TweenMethod(Callable.From<float>(f => _sprite.MoveFind(mouth.Lerp(lap, f), size)), 0f, 1f, 0.3 / speed);
            _eatTween.TweenInterval(0.35 / speed);
        }
        _eatTween.TweenCallback(Callable.From(() => { EndNibble(); done(); }));
        return true;
    }

    /// <summary>What she eats came in a bowl, and that is empty now (for the self-test).</summary>
    public bool BowlEmptied { get; private set; }

    void EndNibble()
    {
        if (!Eating) return;
        Eating = false;
        _eatTween?.Kill();
        _eatTween = null;
        _sprite.HideFind();
    }
}
