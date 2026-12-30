using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

/// <summary>
/// A bird of precious metal (one with a critter_&lt;kind&gt;_&lt;pose&gt;-sheen_00.png beside each picture: a strip of the same picture with
/// a band of light further along in each cell): the light runs over it every few seconds, and small sparkles twinkle on it and
/// stay behind where it has flown.
/// </summary>
public partial class CritterWindow
{
    const float SheenEvery = 2.9f, SheenSeconds = 0.8f;
    const float TrailApart = 26, TwinkleEvery = 0.55f;          // art px flown between two sparkles, seconds between two on the bird
    const float SparkLife = 0.4f;

    readonly Dictionary<string, Texture2D> _sheens = new();
    readonly List<Spark> _sparks = new();
    readonly RandomNumberGenerator _glitter = new();
    float _shineFrom, _twinkleIn;
    Vector2 _sparkAt;

    struct Spark { public Vector2 At, Vel; public float Age; }   // desktop px

    /// <summary>It is one that shines.</summary>
    public bool Shines => _sheens.Count > 0;
    /// <summary>Which cell of the sheen shows now; -1 = none.</summary>
    public int SheenCell { get; private set; } = -1;
    public int Sparkles => _sparks.Count;

    void BeginShine(string kind)
    {
        _sheens.Clear();
        _sparks.Clear();
        SheenCell = -1;
        foreach (var pose in Poses)
            if (BodySprite.CritterPicture(kind, $"{pose}-sheen") is { } strip) _sheens[pose] = strip;
        (_shineFrom, _twinkleIn, _sparkAt) = (_clock + 0.4f, TwinkleEvery, _pos);
    }

    /// <summary>A shower of sparkles off it, all ways.</summary>
    public void Glitter(int count)
    {
        for (var i = Effects.Few(count); i > 0; i--)
            _sparks.Add(new Spark
            {
                At = Middle, Vel = Vector2.Right.Rotated(_glitter.RandfRange(0, Mathf.Tau)) * _glitter.RandfRange(40, 110) * Art,
                Age = -_glitter.RandfRange(0, 0.15f),
            });
    }

    /// <summary>The middle of the animal, desktop px.</summary>
    public Vector2 Middle => _pos - new Vector2(0, 20 * Art);

    void ShineStep(float dt)
    {
        _painter.Sheen = null;
        SheenCell = -1;
        if (!Shines) return;
        var since = _clock - _shineFrom;
        if (since >= SheenEvery) (_shineFrom, since) = (_clock, 0);
        if (since >= 0 && since < SheenSeconds && _sheens.TryGetValue(_pose, out var strip))
        {
            var cells = strip.GetWidth() / _pictures[_pose].GetWidth();
            SheenCell = Math.Min(cells - 1, (int)(since / SheenSeconds * cells));
            _painter.Sheen = strip;
        }
        _painter.SheenCell = SheenCell;

        if (_sparkAt.DistanceTo(_pos) > Effects.Every(TrailApart) * Art)
        {
            _sparkAt = _pos;
            _sparks.Add(new Spark { At = Middle + new Vector2(_glitter.RandfRange(-8, 8), _glitter.RandfRange(-9, 9)) * Art, Vel = new Vector2(0, 14 * Art) });
        }
        if ((_twinkleIn -= dt) <= 0)
        {
            _twinkleIn = TwinkleEvery * _glitter.RandfRange(0.6f, 1.5f) * (Effects.Light ? 2.5f : 1);
            _sparks.Add(new Spark { At = Middle + new Vector2(_glitter.RandfRange(-15, 15), _glitter.RandfRange(-11, 11)) * Art });
        }
        for (var i = _sparks.Count - 1; i >= 0; i--)
        {
            var spark = _sparks[i];
            spark.Age += dt;
            if (spark.Age > 0) spark.At += spark.Vel * dt;
            if (spark.Age >= SparkLife) _sparks.RemoveAt(i);
            else _sparks[i] = spark;
        }
    }

    /// <summary>The sparkles, with the art's own pixel size: a dot, a plus, a star, and back.</summary>
    void DrawSparks(CanvasItem on)
    {
        var s = Art;
        foreach (var spark in _sparks)
        {
            if (spark.Age < 0) continue;
            var step = Math.Min(5, (int)(spark.Age / SparkLife * 6));
            var arm = step is 0 or 5 ? 0 : step is 1 or 4 ? 1 : 2;
            var at = ((spark.At - Position) / s).Round() * s;
            void Dot(int x, int y, Color colour) => on.DrawRect(new Rect2(at + new Vector2(x, y) * s, new Vector2(s, s)), colour);
            for (var d = arm; d > 0; d--)
                foreach (var (x, y) in new[] { (d, 0), (-d, 0), (0, d), (0, -d) })
                    Dot(x, y, d == 2 ? SparkTip : SparkGold);
            Dot(0, 0, arm > 0 ? Colors.White : SparkGold);
        }
    }

    // gold round a white middle, so they show on a light window too
    static readonly Color SparkGold = new("ffd64a"), SparkTip = new("e29618");
}
