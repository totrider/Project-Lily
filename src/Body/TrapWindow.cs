using System;
using System.Collections.Generic;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// Her trap on a window's top edge, and what happens when it springs: the bucket tips off and throws its water, or the popper
/// throws confetti. A click-through effect window under the rules of <see cref="OverlayWindow"/>. It only runs a frame callback
/// while something is flying.
/// </summary>
public partial class TrapWindow : OverlayWindow
{
    public const string Bucket = "bucket";
    const float SpringSeconds = 1.8f;

    readonly Painter _painter = new() { TextureFilter = CanvasItem.TextureFilterEnum.Nearest };
    Vector2I _foot;                             // where it stands (desktop px)
    Texture2D? _picture;
    float _age;

    /// <summary>True from <see cref="Arm"/> until it is put away or has finished springing.</summary>
    public bool Active { get; private set; }
    public bool Springing { get; private set; }
    public Vector2I Foot => _foot;
    public string Kind { get; private set; } = "";
    /// <summary>How fast the springing plays (the self-test speeds it up).</summary>
    public float Speed { get; set; } = 1f;

    static float Art => BodySprite.ArtScale;

    public TrapWindow()
    {
        AddChild(_painter);
        SetProcess(false);
    }

    /// <summary>Sets the trap down with its bottom middle at <paramref name="foot"/> (desktop px).</summary>
    public void Arm(string kind, Vector2I foot)
    {
        var picture = BodySprite.TrapPicture(kind);
        if (picture == null) return;
        var generation = Restart();
        (Kind, _foot, _picture) = (kind, foot, picture);
        Active = true;
        Springing = false;
        SetProcess(false);
        var size = (Vector2I)(new Vector2(30, 28) * Art).Ceil();
        Move(new Rect2I(foot - new Vector2I(size.X / 2, size.Y), size));
        _painter.Things.Add(new Thing { Picture = _picture, At = (Vector2)(_foot - Position), Zoom = Art, FromFoot = true });
        Reveal(generation);
    }

    /// <summary>
    /// It goes off from where it now stands (<paramref name="foot"/>). The bucket flies at <paramref name="target"/> (her head when
    /// she is caught, else a spot below); what it throws falls to <paramref name="groundY"/>.
    /// </summary>
    public void Spring(Vector2I foot, Vector2 target, float groundY)
    {
        if (!Active || Springing || _picture == null) return;
        var generation = Restart();
        _foot = foot;
        Springing = true;
        var reach = (int)(110 * Art);
        var bottom = (int)Math.Min(groundY, Math.Max(foot.Y, target.Y) + reach * 2);
        var left = (int)Math.Min(foot.X, target.X) - reach;
        var box = new Rect2I(left, foot.Y - reach, (int)Math.Max(foot.X, target.X) + reach - left, Math.Max(reach + 20, bottom - (foot.Y - reach)));
        Move(box);
        var origin = (Vector2)Position;
        var from = (Vector2)foot - origin - new Vector2(0, 12 * Art);
        var rng = new RandomNumberGenerator();
        rng.Randomize();
        if (Kind == Bucket)
        {
            // the pail arcs onto the target, turning over, with its water after it
            var flight = 0.55f;
            var to = target - origin;
            var velocity = new Vector2((to.X - from.X) / flight, (to.Y - from.Y) / flight - 900f * flight);
            _painter.Things.Add(new Thing { Picture = _picture, At = from, Velocity = velocity, Gravity = 1800f, Spin = (to.X >= from.X ? 1 : -1) * 6f, Zoom = Art });
            for (var i = 0; i < 46; i++)
                _painter.Things.Add(new Thing
                {
                    At = from + new Vector2(rng.RandfRange(-8, 8), rng.RandfRange(-8, 8)), Gravity = 1800f,
                    Velocity = velocity * rng.RandfRange(0.7f, 1.15f) + new Vector2(rng.RandfRange(-90, 90), rng.RandfRange(-90, 60)),
                    Colour = new Color(i % 3 == 0 ? "cdeeff" : "62b8f0"), Zoom = Art * rng.RandfRange(1f, 2f),
                });
        }
        else
        {
            var colours = new[] { "d8303c", "f5c832", "62b8f0", "6cc24a", "d060f4" };
            _painter.Things.Add(new Thing { Picture = _picture, At = (Vector2)foot - origin, Zoom = Art, FromFoot = true, Fades = true });
            for (var i = 0; i < 70; i++)
                _painter.Things.Add(new Thing
                {
                    At = from, Gravity = 500f, Drag = 2.2f, Spin = rng.RandfRange(-12, 12),
                    Velocity = new Vector2(rng.RandfRange(-420, 420), rng.RandfRange(-620, -60)),
                    Colour = new Color(colours[i % colours.Length]), Zoom = Art * rng.RandfRange(1f, 1.8f),
                });
        }
        _age = 0;
        SetProcess(true);                       // the flight runs from now; it is seen once the window has settled
        Reveal(generation);
    }

    public override void _Process(double delta)
    {
        if (!Springing) { SetProcess(false); return; }
        var dt = (float)Math.Clamp(delta, 0.001, 0.05) * Speed;
        _age += dt;
        foreach (var t in _painter.Things)
        {
            t.Velocity.Y += t.Gravity * dt;
            t.Velocity *= Math.Max(0, 1 - t.Drag * dt);
            t.At += t.Velocity * dt;
            t.Turn += t.Spin * dt;
        }
        _painter.Alpha = Math.Clamp((SpringSeconds - _age) / 0.5f, 0f, 1f);
        if (_age >= SpringSeconds) { PutAway(); return; }
        Draw();
    }

    /// <summary>It is gone (sprung and done, taken down, or she is hidden).</summary>
    public void PutAway()
    {
        Cancel();
        Active = false;
        Springing = false;
        SetProcess(false);
        Hold();
        _painter.Things.Clear();
        _painter.QueueRedraw();
        Size = IdleSize;
    }

    /// <summary>The window goes where it is wanted, held and with nothing to see until <see cref="Reveal"/>.</summary>
    void Move(Rect2I box)
    {
        Hold();
        _painter.Things.Clear();
        _painter.Alpha = 1f;
        _painter.Visible = false;
        _painter.QueueRedraw();
        box = Fit(box);
        Position = box.Position;
        Size = box.Size;
    }

    async void Reveal(int generation)
    {
        if (!await Settle(generation)) return;
        _painter.Visible = true;
        Draw();
    }

    void Draw()
    {
        _painter.QueueRedraw();
        if (!_painter.Visible) return;
        var s = (Vector2)Size;
        DisplayServer.WindowSetMousePassthrough(new[] { Vector2.Zero, new Vector2(s.X, 0), s, new Vector2(0, s.Y) }, GetWindowId());
    }

    sealed class Thing
    {
        public Texture2D? Picture;              // null = a square of Colour
        public Color Colour;
        public Vector2 At, Velocity;
        public float Gravity, Drag, Spin, Turn, Zoom = 1f;
        public bool FromFoot, Fades;
    }

    sealed partial class Painter : Node2D
    {
        public readonly List<Thing> Things = new();
        public float Alpha = 1f;

        public override void _Draw()
        {
            foreach (var t in Things)
            {
                var alpha = t.Fades ? Alpha * Alpha : Alpha;
                DrawSetTransform(t.At.Round(), t.Turn, new Vector2(t.Zoom, t.Zoom));
                if (t.Picture == null) { DrawRect(new Rect2(-1, -1, 2, 2), new Color(t.Colour, alpha)); continue; }
                var size = t.Picture.GetSize();
                DrawTexture(t.Picture, t.FromFoot ? new Vector2(-size.X / 2f, -size.Y).Round() : (-size / 2f).Round(), new Color(1, 1, 1, alpha));
            }
        }
    }
}
