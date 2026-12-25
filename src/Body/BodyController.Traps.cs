using System;
using Godot;
using Lily.Platform;

namespace Lily.Body;

// Rigging a trap (Brain.Traps.cs): she crouches over it and fiddles for a moment where she stands on her window.
public partial class BodyController
{
    Tween? _tinker;

    /// <summary>A window she does not go to of her own accord (one with her armed trap on it).</summary>
    public Func<WindowId, bool> OffLimits { get; set; } = _ => false;

    /// <summary>True while she is busy rigging something (anything that stops her moves ends it).</summary>
    public bool Tinkering => _tinker != null && _tween == _tinker && _tinker.IsValid() && _tinker.IsRunning();

    /// <summary>A few busy dips on the spot, only while perched and free; <paramref name="done"/> is not called if she is interrupted.</summary>
    public bool Tinker(double seconds, Action done)
    {
        if (!CanAct || State != BodyState.Perched || _sit != null || _digging) return false;
        StopTween();
        _wander.Stop();
        UpdateAnimation();
        const int dips = 5;
        _tween = _tinker = CreateTween();
        for (var i = 0; i < dips; i++)
        {
            _tween.TweenCallback(Callable.From(() => LandSquash(0.55f)));
            _tween.TweenInterval(seconds / dips);
        }
        _tween.Finished += () => { _tinker = null; ScheduleWander(); done(); };
        return true;
    }
}
