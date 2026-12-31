using System;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// The beanstalk and the cloud it ends in (pictures: Art/Pipeline/lily_beanstalk.py). The stalk is in a window behind hers, from the ground
/// to the top of the screen; the cloud in one in front of hers, so that she climbs up into it. It shoots up, sways when it is
/// shaken and goes back into the ground, each on a tween of its own: nothing runs while it just stands there. Click-through.
/// </summary>
public partial class Beanstalk : Node
{
    const int Turn = 96, Middle = 32, Strip = 3;        // art px: one turn of the stalk (it repeats), its middle column, rows drawn at one offset
    /// <summary>How tall the coiled plant is that it shoots up from, art px.</summary>
    public const int Coil = 80;
    const int CloudAbove = 6;                           // art px of the cloud that are over the top of the screen

    readonly Texture2D? _trunk = BodySprite.Part("beanstalk_00.png"), _tip = BodySprite.Part("beanstalk_01.png"), _foot = BodySprite.Part("beanstalk_02.png"), _cloud = BodySprite.Part("beanstalk_03.png");
    readonly Pane _back, _front;
    Tween? _grow, _shake, _puff;
    float _top;                                         // the screen's top edge, desktop px
    float _rise, _bend, _gather, _bump, _wilt;          // art px out of the ground; sideways at its middle; the cloud 0..1 there; its bump; 0..1 withered

    static float Art => BodySprite.ArtScale;

    /// <summary>1 = as designed; the self-test speeds it up.</summary>
    public float Speed { get; set; } = 1;
    /// <summary>The middle of its foot, on the ground (desktop px).</summary>
    public Vector2 Foot { get; private set; }
    public bool InUse { get; private set; }
    public bool Leaving { get; private set; }
    /// <summary>It reaches into the cloud.</summary>
    public bool Up => InUse && !Leaving && _rise >= Full;
    public bool Loaded => _trunk != null && _tip != null && _foot != null && _cloud != null;
    /// <summary>What is above this line (desktop px) is in the cloud or over it, out of sight.</summary>
    public float CloudLine => _top + 24 * Art;
    /// <summary>The cloud's lower edge.</summary>
    public float CloudFoot => _top + ((_cloud?.GetHeight() ?? 66) - CloudAbove) * Art;
    /// <summary>How far it is bent right now (art px, for the self-test).</summary>
    public float Bend => _bend;
    public float Rise => _rise;
    public int BackId => _back.GetWindowId();
    public int FrontId => _front.GetWindowId();

    float Tall => (Foot.Y - _top) / Art;                // art px from the ground to the top of the screen
    float Full => Tall + Turn;                          // so that its tip is out of sight

    public Beanstalk()
    {
        _back = new Pane(DrawStalk);
        _front = new Pane(DrawCloud);
        AddChild(_back);
        AddChild(_front);
    }

    /// <summary>Where it will stand, before it is begun: she walks there.</summary>
    public void StandAt(Vector2 foot) { if (!InUse) Foot = foot; }

    public void Open(Vector2I at) { _back.Open(at); _front.Open(at); }

    /// <summary>It stands at <paramref name="foot"/>, as high as the coiled plant, on a screen whose top is <paramref name="top"/>; <paramref name="shown"/>: it can be seen now.</summary>
    public void Begin(Vector2 foot, float top, Action shown)
    {
        Stop();
        (Foot, _top) = (foot, top);
        (InUse, Leaving, _rise, _bend, _gather, _bump, _wilt) = (true, false, Coil, 0, 0, 0, 0);
        var half = 44 * Art;
        _back.Begin(new Rect2I((int)(foot.X - half), (int)top, (int)(half * 2), (int)(foot.Y - top)), shown);
        var wide = _cloud?.GetWidth() * Art / 2 + 8 * Art ?? half;
        _front.Begin(new Rect2I((int)(foot.X - wide), (int)top, (int)(wide * 2), (int)(CloudFoot - top + 8 * Art)), () => { });
    }

    /// <summary>Up it goes, and the clouds gather where it ends.</summary>
    public void Shoot(double seconds, Action there)
    {
        if (!InUse) return;
        _grow?.Kill();
        _grow = CreateTween();
        _grow.TweenMethod(Callable.From<float>(f =>
        {
            _rise = Mathf.Lerp(Coil, Full, f * f * (3 - 2 * f));
            _gather = Math.Clamp(f * 1.6f - 0.3f, 0, 1);
            Redraw();
        }), 0f, 1f, seconds / Math.Max(0.1f, Speed));
        _grow.TweenCallback(Callable.From(() => { Shake(5); there(); }));
    }

    /// <summary>It sways, by up to so many art px at its middle, and comes to rest.</summary>
    public void Shake(float by)
    {
        if (!InUse || Leaving) return;
        _shake?.Kill();
        const float seconds = 2.2f;
        var from = _bend;
        _shake = CreateTween();
        _shake.TweenMethod(Callable.From<float>(f =>
        {
            var left = (1 - f) * (1 - f);
            _bend = (by * Mathf.Sin(f * seconds * 8f) + from * Mathf.Cos(f * seconds * 8f)) * left;
            _back.Redraw();
        }), 0f, 1f, seconds / Math.Max(0.1f, Speed));
    }

    /// <summary>Something goes on in the cloud.</summary>
    public void Rumble()
    {
        if (!InUse || Leaving) return;
        _puff?.Kill();
        _puff = CreateTween();
        _puff.TweenMethod(Callable.From<float>(f => { _bump = Mathf.Sin(f * Mathf.Pi * 3) * (1 - f); _front.Redraw(); }), 0f, 1f, 0.6 / Math.Max(0.1f, Speed));
    }

    /// <summary>The middle of the stalk at a height (desktop px): she hangs on to it there.</summary>
    public float XAt(float y) => Foot.X + Mathf.Round(BendAt((Foot.Y - y) / Art)) * Art;

    float BendAt(float up) => _bend * Mathf.Sin(Mathf.Pi * Math.Clamp(up / Math.Max(1, Tall), 0, 1));

    /// <summary>It withers and slips back into the ground; the cloud drifts apart.</summary>
    public void Leave()
    {
        if (!InUse || Leaving) return;
        Stop();
        Leaving = true;
        var (rise, bend, gather) = (_rise, _bend, _gather);
        _grow = CreateTween();
        _grow.TweenMethod(Callable.From<float>(f => { _wilt = f; _bend = bend * (1 - f); _back.Redraw(); }), 0f, 1f, 0.6 / Math.Max(0.1f, Speed));
        _grow.TweenMethod(Callable.From<float>(f => { _rise = Mathf.Lerp(rise, 0, f * f); _gather = gather * Math.Max(0, 1 - 1.6f * f); Redraw(); }), 0f, 1f, 1.3 / Math.Max(0.1f, Speed));
        _grow.TweenCallback(Callable.From(PutAway));
    }

    public void PutAway()
    {
        if (!InUse) return;
        Stop();
        (InUse, Leaving) = (false, false);
        _back.PutAway();
        _front.PutAway();
    }

    void Stop() { _grow?.Kill(); _shake?.Kill(); _puff?.Kill(); }

    void Redraw() { _back.Redraw(); _front.Redraw(); }

    void DrawStalk(Node2D on, Vector2 window)
    {
        if (!InUse || !Loaded || _rise <= 0) return;
        var tint = Colors.White.Lerp(new Color(0.78f, 0.66f, 0.42f), _wilt);
        // the picture is one long stalk that comes up out of the ground: row 0 = its very tip
        for (var up = 0; up < Math.Min(_rise, Tall); up += Strip)
        {
            var row = (int)_rise - up - Strip;                                        // the picture's row that is this high above the ground
            var (picture, from) = row < Turn ? (_tip!, row) : (_trunk!, row % Turn);
            var (skip, high) = (Math.Max(0, -from), Math.Min(Strip, Turn - from));
            if (high <= skip) continue;
            var at = new Vector2(Foot.X + (Mathf.Round(BendAt(up)) - Middle) * Art, Foot.Y - (up + Strip - skip) * Art) - window;
            on.DrawTextureRectRegion(picture, new Rect2(at.Round(), new Vector2(picture.GetWidth(), high - skip) * Art), new Rect2(0, from + skip, picture.GetWidth(), high - skip), tint);
            if (from + Strip > Turn)                                                  // the strip runs over into the next turn
            {
                var over = from + Strip - Turn;
                on.DrawTextureRectRegion(_trunk!, new Rect2((at + new Vector2(0, (high - skip) * Art)).Round(), new Vector2(picture.GetWidth(), over) * Art), new Rect2(0, 0, picture.GetWidth(), over), tint);
            }
        }
        var size = _foot!.GetSize() * Art;
        var shown = Math.Clamp(_rise / 40, 0, 1);                                     // (its roots go down last)
        on.DrawTextureRect(_foot, new Rect2((new Vector2(Foot.X - size.X / 2, Foot.Y - size.Y * shown) - window).Round(), new Vector2(size.X, size.Y * shown)), false, tint);
    }

    void DrawCloud(Node2D on, Vector2 window)
    {
        if (!InUse || !Loaded || _gather <= 0) return;
        var size = _cloud!.GetSize() * Art;
        var wide = new Vector2(size.X * (1 + 0.04f * _bump), size.Y * (1 + 0.07f * _bump));
        var y = _top - CloudAbove * Art - (1 - _gather) * size.Y;                     // it comes down from above
        on.DrawTextureRect(_cloud, new Rect2((new Vector2(Foot.X - wide.X / 2, y) - window).Round(), wide.Round()), false, new Color(1, 1, 1, Math.Min(1, _gather * 1.5f)));
    }

    /// <summary>A click-through window that draws one part of it.</summary>
    sealed partial class Pane : OverlayWindow
    {
        static readonly bool Headless = DisplayServer.GetName() == "headless";
        readonly Canvas _canvas;
        bool _on;

        public Pane(Action<Node2D, Vector2> draw)
        {
            _canvas = new Canvas { Paint = n => { if (_on) draw(n, Position); }, TextureFilter = CanvasItem.TextureFilterEnum.Nearest };
            AddChild(_canvas);
        }

        public async void Begin(Rect2I box, Action shown)
        {
            var generation = Restart();
            _on = false;
            Hold();
            Redraw();
            var cut = Fit(box);
            Position = cut.Position;
            Size = cut.Size;
            if (!Headless && !await Settle(generation)) return;
            _on = true;
            Redraw();
            DisplayServer.WindowSetMousePassthrough(new[] { Vector2.Zero, new Vector2(cut.Size.X, 0), cut.Size, new Vector2(0, cut.Size.Y) }, GetWindowId());
            shown();
        }

        public void PutAway()
        {
            Cancel();
            _on = false;
            Hold();
            Redraw();
            Size = IdleSize;
        }

        public void Redraw() => _canvas.QueueRedraw();
    }

    sealed partial class Canvas : Node2D
    {
        public Action<Node2D> Paint = _ => { };
        public override void _Draw() => Paint(this);
    }
}
