using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

// What her own cooking does to her body (Brain.Buffs.cs): a quicker pace after a fruit drink, and the odd flame after spicy stew.
public partial class BodyController
{
    /// <summary>A factor on the speed of all her walking; null = her own pace.</summary>
    public Func<float>? Pace { get; set; }

    Tween? _hiccupTween;

    /// <summary>True while a small flame is coming out of her mouth.</summary>
    public bool Hiccuping => _hiccupTween != null;

    /// <summary>A small flame out of her mouth where she stands. False if she is not simply standing there, facing the front.</summary>
    public bool Hiccup(IReadOnlyList<Texture2D> flames)
    {
        bool Standing() => CanAct && !_walking && !_turning && _sit == null && _sprite.Current == "idle";
        if (flames.Count == 0 || Hiccuping || !Standing()) return false;
        // (over her chest and head, so inside her own outline: the window's region needs nothing for it)
        var foot = new Vector2(BodySprite.WindowSize.X / 2f, BodySprite.FeetY - EyeHeight + 34f * K);
        var frame = 0;
        LandSquash(0.3f);
        _hiccupTween = CreateTween().SetLoops(9);
        _hiccupTween.TweenCallback(Callable.From(() =>
        {
            if (!Standing()) { EndHiccup(); return; }
            _sprite.ShowFire(flames[frame++ % flames.Count], foot, 0.6f);
        }));
        _hiccupTween.TweenInterval(0.12);
        _hiccupTween.Finished += EndHiccup;
        return true;
    }

    void EndHiccup()
    {
        if (_hiccupTween == null) return;
        _hiccupTween.Kill();
        _hiccupTween = null;
        _sprite.ShowFire(null);
    }
}
