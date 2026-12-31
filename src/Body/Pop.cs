using System;
using Godot;

namespace Lily.Body;

/// <summary>Things that come and go with a spring in them instead of being there at once: a run through a few keys.</summary>
public static class Pop
{
    /// <summary>A look at a moment (seconds): two sizes (mostly width and height) and how solid it is.</summary>
    public readonly record struct Key(float At, float X, float Y, float Alpha);

    /// <summary>
    /// Runs through the keys, every frame, then <paramref name="then"/>. <paramref name="now"/> = how it looks at the moment, if it need not be
    /// the first key (it may still be coming when it has to go).
    /// </summary>
    public static Tween Run(Node owner, Key[] keys, (float X, float Y, float Alpha)? now, float speed, Action<float, float, float> look, Action then)
    {
        void Look(float t)
        {
            var i = 1;
            while (i < keys.Length - 1 && t > keys[i].At) i++;
            var (a, b) = (keys[i - 1], keys[i]);
            if (i == 1 && now is { } n) a = new Key(a.At, n.X, n.Y, n.Alpha);
            var f = Mathf.SmoothStep(0f, 1f, Mathf.Clamp((t - a.At) / (b.At - a.At), 0f, 1f));
            look(Mathf.Lerp(a.X, b.X, f), Mathf.Lerp(a.Y, b.Y, f), Mathf.Lerp(a.Alpha, b.Alpha, f));
        }
        Look(0f);
        var end = keys[^1].At;
        var tween = owner.CreateTween();
        tween.TweenMethod(Callable.From<float>(Look), 0f, end, end / speed);
        tween.TweenCallback(Callable.From(then));
        return tween;
    }
}
