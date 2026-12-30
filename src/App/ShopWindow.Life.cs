using System;
using System.Collections.Generic;
using Godot;
using Lily.Body;

namespace Lily.App;

/// <summary>
/// What moves in the shop: the awning in the wind, the light turning behind the special thing, a glint over the glass, twinkles, the
/// things setting themselves down, hopping when pointed at and flying into her bag when bought. Drawn only while the shop is open.
/// In performance mode (<see cref="Effects"/>) the awning and the light keep still, the things are simply there, and what is left
/// is rarer and made of fewer bits.
/// </summary>
public partial class ShopWindow
{
    const float AwningFps = 5, GlowFps = 7, GlintSeconds = 0.7f;

    /// <summary>A pixel or a small star that flies, falls and goes out (art px).</summary>
    struct Bit { public Vector2 At, Speed; public float Life, Age, Fall; public Color Tone; public bool Star; }

    /// <summary>Draws the twinkles and sparks, and is the clock of everything that moves by itself.</summary>
    partial class Sparks : Control
    {
        public readonly List<Bit> Bits = new();
        public Action<float>? Step;
        public int Pixel = 3;

        public override void _Process(double delta)
        {
            if (!IsVisibleInTree()) return;
            var dt = Math.Min((float)delta, 0.1f);
            Step?.Invoke(dt);
            var had = Bits.Count > 0;
            for (var i = Bits.Count - 1; i >= 0; i--)
            {
                var b = Bits[i];
                b.Age += dt;
                b.Speed.Y += b.Fall * dt;
                b.At += b.Speed * dt;
                if (b.Age >= b.Life) Bits.RemoveAt(i); else Bits[i] = b;
            }
            if (had || Bits.Count > 0) QueueRedraw();
        }

        public override void _Draw()
        {
            void Dot(int x, int y, Color c) => DrawRect(new Rect2(x * Pixel, y * Pixel, Pixel, Pixel), c);
            foreach (var b in Bits)
            {
                int x = Mathf.FloorToInt(b.At.X), y = Mathf.FloorToInt(b.At.Y);
                var share = b.Age / b.Life;
                Dot(x, y, b.Star || share < 0.7f ? b.Tone : new Color(b.Tone, 0.5f));
                if (!b.Star || share is < 0.2f or > 0.8f) continue;
                foreach (var (i, j) in new[] { (1, 0), (-1, 0), (0, 1), (0, -1) }) Dot(x + i, y + j, new Color(b.Tone, 0.75f));
                if (share is > 0.4f and < 0.6f) foreach (var (i, j) in new[] { (2, 0), (-2, 0), (0, 2), (0, -2) }) Dot(x + i, y + j, new Color(b.Tone, 0.4f));
            }
        }
    }

    /// <summary>The slanting light that passes over the glass, in steps of whole art pixels.</summary>
    partial class Glint : Control
    {
        public float Share = -1;
        public int Pixel = 3;

        public override void _Draw()
        {
            if (Share is < 0 or > 1) return;
            int rows = (int)Size.Y / Pixel, across = (int)Size.X / Pixel, at = (int)Mathf.Lerp(-rows / 2 - 14, across + 2, Share);
            for (var y = 0; y < rows; y++)
            {
                var x = at + (rows - y) / 2;
                DrawRect(new Rect2(x * Pixel, y * Pixel, 8 * Pixel, Pixel), new Color(1, 1, 1, 0.3f));
                DrawRect(new Rect2((x + 11) * Pixel, y * Pixel, 2 * Pixel, Pixel), new Color(1, 1, 1, 0.22f));
            }
        }
    }

    readonly RandomNumberGenerator _dice = new();
    AtlasTexture _awning = null!, _glow = null!;
    Sparks _sparks = null!;
    Glint _glint = null!;
    Control _flights = null!;
    Tween? _bagHop, _drop;
    float _moved, _nextGlint = 2, _nextTwinkle = 1;

    /// <summary>For the self-test: how many bits are in the air, which picture of the awning is up, and what is on its way to her bag.</summary>
    public int SparkCount => _built ? _sparks.Bits.Count : 0;
    public int AwningFrame => _built ? (int)(_awning.Region.Position.Y / _awning.Region.Size.Y) : 0;
    public int Flying => _built ? _flights.GetChildCount() : 0;
    public bool Hopping => _slots.Exists(s => s.Hop?.IsRunning() == true);

    int Frames => (int)_layout["frames"];

    AtlasTexture Moving(string name, float height) => new() { Atlas = Layer(name), Region = new Rect2(0, 0, Layer(name).GetSize().X, height) };

    void BuildGlow()
    {
        var at = Place(_layout["glow"]);
        Lay(_glow = Moving("glow", at.Size.Y / _s), _root, at.Position);
    }

    void BuildAwning() => Lay(_awning = Moving("awning", (float)_layout["awning"]), _root);

    void BuildLife()
    {
        var at = Place(_layout["case"]);
        _glint = new Glint { Position = at.Position, Size = at.Size, ClipContents = true, Pixel = _s, MouseFilter = Control.MouseFilterEnum.Ignore };
        _root.AddChild(_glint);
    }

    /// <summary>On top of the stall: what flies to her bag, and the sparks.</summary>
    void BuildFlight()
    {
        _flights = new Control { MouseFilter = Control.MouseFilterEnum.Ignore };
        _root.AddChild(_flights);
        _sparks = new Sparks { Pixel = _s, MouseFilter = Control.MouseFilterEnum.Ignore, Step = Live };
        _root.AddChild(_sparks);
    }

    void Live(float dt)
    {
        _moved += dt;
        var still = Effects.Light;
        void Turn(AtlasTexture strip, float fps)
        {
            var size = strip.Region.Size;
            var y = still ? 0 : (int)(_moved * fps) % Frames * size.Y;
            if (strip.Region.Position.Y != y) strip.Region = new Rect2(0, y, size);
        }
        Turn(_awning, AwningFps);
        Turn(_glow, GlowFps);

        if (_glint.Share >= 0)
        {
            _glint.Share += dt / GlintSeconds;
            if (_glint.Share > 1) _glint.Share = -1;
            _glint.QueueRedraw();
        }
        else if ((_nextGlint -= dt) <= 0)
        {
            _nextGlint = Effects.Every(_dice.RandfRange(4, 9));
            _glint.Share = 0;
        }
        if ((_nextTwinkle -= dt) > 0) return;
        _nextTwinkle = Effects.Every(_dice.RandfRange(0.35f, 0.9f));
        // round the special thing, now and then on something in the glass
        var on = _slots.FindAll(s => s.Icon.Visible && s.Basket != "ordinary");
        if (on.Count == 0) return;
        var slot = on[_dice.Randf() < 0.6f ? on.Count - 1 : _dice.RandiRange(0, on.Count - 1)];
        _sparks.Bits.Add(new Bit { At = slot.Foot + new Vector2(_dice.RandfRange(-13, 13), _dice.RandfRange(-23, -2)), Life = 0.6f, Star = true, Tone = new Color("fff3b8") });
    }

    // ---- the things ----

    /// <summary>As the shop opens, its things come down onto their places one after the other.</summary>
    void SetOut()
    {
        if (Effects.Light) return;
        var n = 0;
        foreach (var slot in _slots)
        {
            if (!slot.Icon.Visible) continue;
            slot.Hop?.Kill();
            slot.Icon.Position = slot.Home - new Vector2(0, 9 * _s);
            slot.Icon.Modulate = new Color(1, 1, 1, 0);
            slot.Hop = slot.Icon.CreateTween();
            slot.Hop.TweenInterval(0.1 + 0.05 * n++);
            slot.Hop.TweenProperty(slot.Icon, "modulate:a", 1f, 0.08);
            slot.Hop.Parallel().TweenProperty(slot.Icon, "position:y", slot.Home.Y, 0.35).SetTrans(Tween.TransitionType.Bounce).SetEase(Tween.EaseType.Out);
        }
    }

    void Hop(Slot slot)
    {
        if (slot.Hop?.IsRunning() == true) return;
        slot.Icon.Position = slot.Home;
        slot.Icon.Modulate = Colors.White;
        slot.Hop = slot.Icon.CreateTween();
        slot.Hop.TweenProperty(slot.Icon, "position:y", slot.Home.Y - 4 * _s, 0.1).SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.Out);
        slot.Hop.TweenProperty(slot.Icon, "position:y", slot.Home.Y, 0.22).SetTrans(Tween.TransitionType.Bounce).SetEase(Tween.EaseType.Out);
    }

    /// <summary>Bought: it flies in an arc into her bag, which hops, and sparks fly where it stood.</summary>
    void Sold(Slot slot)
    {
        Burst(slot.Foot + new Vector2(0, -10), 16);
        if (slot.Icon.Texture == null) return;
        var thing = Lay(slot.Icon.Texture, _flights, slot.Home);
        thing.PivotOffset = thing.Size / 2;
        var goal = _bag.Position + new Vector2(_bag.Size.X / 2, 6 * _s) - thing.Size / 2;
        var from = slot.Home;
        var over = new Vector2((from.X + goal.X) / 2, Math.Min(from.Y, goal.Y) - 14 * _s);
        var fly = thing.CreateTween();
        fly.TweenMethod(Callable.From((float t) =>
        {
            thing.Position = from.Lerp(over, t).Lerp(over.Lerp(goal, t), t);
            thing.Scale = Vector2.One * Mathf.Lerp(1f, 0.35f, t * t);
        }), 0f, 1f, 0.5).SetTrans(Tween.TransitionType.Sine).SetEase(Tween.EaseType.In);
        fly.TweenCallback(Callable.From(() =>
        {
            thing.QueueFree();
            Burst((_bag.Position + new Vector2(_bag.Size.X / 2, 4 * _s)) / _s, 8);
            _bagHop?.Kill();
            _bagHop = _bag.CreateTween();
            _bag.Rotation = 0;
            _bag.Scale = new Vector2(1.18f, 0.8f);
            _bagHop.TweenProperty(_bag, "scale", Vector2.One, 0.4).SetTrans(Tween.TransitionType.Elastic).SetEase(Tween.EaseType.Out);
        }));
    }

    /// <summary>Not enough in it: her bag shakes its head.</summary>
    void ShakeBag()
    {
        _bagHop?.Kill();
        _bag.Scale = Vector2.One;
        _bagHop = _bag.CreateTween();
        foreach (var turn in new[] { 0.16f, -0.16f, 0.1f, -0.1f, 0f }) _bagHop.TweenProperty(_bag, "rotation", turn, 0.06);
    }

    void Burst(Vector2 at, int count)
    {
        var tones = new[] { new Color("fff3b8"), new Color("ffd75e"), new Color("f2a93b") };
        for (var i = Effects.Few(count); i > 0; i--)
            _sparks.Bits.Add(new Bit
            {
                At = at, Speed = Vector2.FromAngle(_dice.RandfRange(0, Mathf.Tau)) * _dice.RandfRange(18, 60) + new Vector2(0, -25), Fall = 130,
                Life = _dice.RandfRange(0.35f, 0.75f), Tone = tones[_dice.RandiRange(0, 2)], Star = i % 4 == 0,
            });
    }

    /// <summary>The board with the question drops down into place.</summary>
    void DropBoard()
    {
        _drop?.Kill();
        var y = Mathf.Floor((_art.Y - _board.Size.Y / _s) / 2 - 20) * _s;
        if (Effects.Light) { _board.Position = new Vector2(_board.Position.X, y); return; }
        _board.Position = new Vector2(_board.Position.X, y - 40 * _s);
        _drop = _board.CreateTween();
        _drop.TweenProperty(_board, "position:y", y, 0.4).SetTrans(Tween.TransitionType.Bounce).SetEase(Tween.EaseType.Out);
    }
}
