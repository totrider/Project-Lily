using System;
using System.Collections.Generic;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// Her trap on a window's top edge, and what happens when it springs: the pail tips off and throws its water, the popper throws
/// confetti, the jester bounces out of its box, the pie or the water balloon is flung and bursts. A click-through effect window under the rules of <see cref="OverlayWindow"/>. It only runs a frame callback
/// while something is flying.
/// </summary>
public partial class TrapWindow : OverlayWindow
{
    public const string Bucket = "bucket";
    const float SpringSeconds = 1.8f;
    /// <summary>The trap picture's side, in art pixels.</summary>
    public const float PictureSize = 32f;
    const float Flight = 0.55f, FlightMax = 1.1f, FlightPace = 1100f, Fall = 1800f;
    float _flight = Flight;                     // how long this throw is in the air: longer for a longer one

    readonly Painter _painter = new() { TextureFilter = CanvasItem.TextureFilterEnum.Nearest };
    Vector2I _foot;                             // where it stands (desktop px)
    Texture2D? _picture;
    float _age, _life;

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
        var size = (Vector2I)(new Vector2(36, 34) * Art).Ceil();
        Move(new Rect2I(foot - new Vector2I(size.X / 2, size.Y), size));
        _painter.Things.Add(new Thing { Picture = _picture, At = (Vector2)(_foot - Position), Zoom = Art, FromFoot = true });
        Reveal(generation);
    }

    /// <summary>
    /// It goes off from where it now stands (<paramref name="foot"/>). What it throws flies at <paramref name="target"/> (her head
    /// when she is caught, the pointer when it was poked, else a spot below) and falls to <paramref name="groundY"/>.
    /// </summary>
    public void Spring(Vector2I foot, Vector2 target, float groundY)
    {
        if (!Active || Springing || _picture == null) return;
        var generation = Restart();
        _foot = foot;
        Springing = true;
        var reach = (int)(110 * Art);
        _flight = Math.Clamp(((Vector2)foot - target).Length() / FlightPace, Flight, FlightMax);
        var arc = (int)(Fall * _flight * _flight / 8);             // how far a throw rises above the straight line
        var bottom = (int)Math.Min(groundY, Math.Max(foot.Y, target.Y) + reach * 2);
        var left = (int)Math.Min(foot.X, target.X) - reach;
        var top = (int)Math.Min(foot.Y, target.Y) - reach - arc;     // a splash on her head flies well above the edge
        var box = new Rect2I(left, top, (int)Math.Max(foot.X, target.X) + reach - left, Math.Max(reach + 20, bottom - top));
        Move(box);
        var origin = (Vector2)Position;
        var stand = (Vector2)foot - origin;
        // a spot in the 32 x 32 picture as it stands
        Vector2 Spot(float x, float y) => stand + new Vector2(x - PictureSize / 2, y - PictureSize) * Art;
        var left0 = BodySprite.TrapPicture(Kind, 1);
        var moving = BodySprite.TrapPicture(Kind, 2);
        void Behind()
        {
            if (left0 != null) _painter.Things.Add(new Thing { Picture = left0, At = stand, Zoom = Art, FromFoot = true, Fades = true });
        }
        var rng = new RandomNumberGenerator();
        rng.Randomize();
        _life = SpringSeconds + _flight - Flight;
        var to = target - origin;
        switch (Kind)
        {
            case Bucket:
            {
                // the pail arcs onto the target, turning over, with its water after it
                Behind();
                var from = Spot(16, 16);
                var velocity = Lob(from, to);
                _painter.Things.Add(new Thing { Picture = moving, At = from, Velocity = velocity, Gravity = Fall, Spin = (to.X >= from.X ? 1 : -1) * 6f, Zoom = Art });
                for (var i = 0; i < 46; i++)
                    _painter.Things.Add(new Thing
                    {
                        At = from + new Vector2(rng.RandfRange(-8, 8), rng.RandfRange(-8, 8)), Gravity = Fall,
                        Velocity = velocity * rng.RandfRange(0.7f, 1.15f) + new Vector2(rng.RandfRange(-90, 90), rng.RandfRange(-90, 60)),
                        Colour = new Color(i % 3 == 0 ? "cdeeff" : "62b8f0"), Zoom = Art * rng.RandfRange(1f, 2f),
                    });
                break;
            }
            case "pie":
            case "balloon":
            {
                // thrown whole, it bursts where it lands
                Behind();
                var from = Kind == "pie" ? Spot(9, 10) : Spot(16, 16);
                var colours = Kind == "pie" ? new[] { "fdeecb", "ffffff", "fdeecb", "cc8a3a", "d8303c" } : new[] { "62b8f0", "cdeeff", "62b8f0", "5cb840" };
                _painter.Things.Add(new Thing
                {
                    Picture = moving, At = from, Velocity = Lob(from, to), Gravity = Fall, Zoom = Art, Life = _flight,
                    Spin = Kind == "pie" ? (to.X >= from.X ? 1 : -1) * 5f : 0f, Burst = colours,
                });
                break;
            }
            case "jack":
            {
                // the lid flies back and the jester bounces up on its spring, leaning toward the target
                var mouth = Spot(16, 18);
                var lean = Math.Clamp((to.X - mouth.X) * 0.15f, -8 * Art, 8 * Art);
                var head = new Thing { Picture = moving, At = mouth + new Vector2(0, 8 * Art), Zoom = Art, FromFoot = true, Fades = true, Rest = mouth + new Vector2(lean, -13 * Art), Stiffness = 260f, Drag = 5f };
                _painter.Things.Add(new Thing { At = mouth, Zoom = Art, CoilTo = head, Colour = new Color("9aa4ac"), Fades = true });
                _painter.Things.Add(head);
                Behind();
                Confetti(rng, mouth, 24);
                _life = SpringSeconds + 0.8f;
                break;
            }
            default:
                Behind();
                Confetti(rng, Spot(22, 11), 70);
                break;
        }
        _age = 0;
        SetProcess(true);                       // the flight runs from now; it is seen once the window has settled
        Reveal(generation);
    }

    /// <summary>Confetti alone, out of <paramref name="mouth"/> (desktop px): the popper in her hand, not one rigged on a window.</summary>
    public void Pop(Vector2I mouth, float groundY)
    {
        var generation = Restart();
        (Kind, _foot, _picture) = ("handpopper", mouth, null);
        Active = true;
        Springing = true;
        var reach = (int)(110 * Art);
        var top = mouth.Y - reach;
        Move(new Rect2I(mouth.X - reach, top, reach * 2, Math.Max(reach + 20, (int)Math.Min(groundY, mouth.Y + reach * 2) - top)));
        var rng = new RandomNumberGenerator();
        rng.Randomize();
        Confetti(rng, (Vector2)(mouth - Position), 60);
        (_age, _life) = (0, SpringSeconds);
        SetProcess(true);
        Reveal(generation);
    }

    /// <summary>The speed that carries a thrown thing from one point to the other in the time of this throw.</summary>
    Vector2 Lob(Vector2 from, Vector2 to) => new((to.X - from.X) / _flight, (to.Y - from.Y) / _flight - Fall / 2 * _flight);

    void Confetti(RandomNumberGenerator rng, Vector2 from, int bits)
    {
        var colours = new[] { "d8303c", "f5c832", "62b8f0", "6cc24a", "d060f4" };
        for (var i = 0; i < bits; i++)
            _painter.Things.Add(new Thing
            {
                At = from, Gravity = 500f, Drag = 2.2f, Spin = rng.RandfRange(-12, 12),
                Velocity = new Vector2(rng.RandfRange(-420, 420), rng.RandfRange(-620, -60)),
                Colour = new Color(colours[i % colours.Length]), Zoom = Art * rng.RandfRange(1f, 1.8f),
            });
    }

    /// <summary>A thrown pie or balloon arrives: it is gone, and bits of it spray from where it was.</summary>
    void BurstAt(Thing thing)
    {
        var rng = new RandomNumberGenerator();
        rng.Randomize();
        for (var i = 0; i < 44; i++)
            _painter.Things.Add(new Thing
            {
                At = thing.At + new Vector2(rng.RandfRange(-6, 6), rng.RandfRange(-6, 6)), Gravity = Fall * 0.6f, Drag = 1.5f,
                Velocity = new Vector2(rng.RandfRange(-330, 330), rng.RandfRange(-430, 120)),
                Colour = new Color(thing.Burst![i % thing.Burst.Length]), Zoom = Art * rng.RandfRange(1f, 2.4f),
            });
    }

    public override void _Process(double delta)
    {
        if (!Springing) { SetProcess(false); return; }
        var dt = (float)Math.Clamp(delta, 0.001, 0.05) * Speed;
        _age += dt;
        foreach (var t in _painter.Things)
        {
            if (t.Stiffness > 0) t.Velocity += (t.Rest - t.At) * t.Stiffness * dt;
            t.Velocity.Y += t.Gravity * dt;
            t.Velocity *= Math.Max(0, 1 - t.Drag * dt);
            t.At += t.Velocity * dt;
            t.Turn += t.Spin * dt;
        }
        foreach (var t in _painter.Things.FindAll(t => t.Life > 0 && _age >= t.Life))
        {
            _painter.Things.Remove(t);
            BurstAt(t);
        }
        _painter.Alpha = Math.Clamp((_life - _age) / 0.5f, 0f, 1f);
        if (_age >= _life) { PutAway(); return; }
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
        public Vector2 Rest;                    // with a Stiffness it swings about this spot, like a head on a spring
        public float Stiffness, Life;           // Life > 0: at that age it bursts into bits of the Burst colours
        public string[]? Burst;
        public Thing? CoilTo;                   // drawn as a coiled wire from here to that thing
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
                if (t.CoilTo is { } end)
                {
                    DrawSetTransform(Vector2.Zero);
                    var points = new Vector2[10];
                    for (var i = 0; i < points.Length; i++)
                        points[i] = t.At.Lerp(end.At, i / (points.Length - 1f)) + new Vector2(i == 0 || i == points.Length - 1 ? 0 : (i % 2 == 0 ? -3 : 3) * t.Zoom, 0);
                    DrawPolyline(points, new Color(t.Colour, alpha), t.Zoom);
                    continue;
                }
                DrawSetTransform(t.At.Round(), t.Turn, new Vector2(t.Zoom, t.Zoom));
                if (t.Picture == null) { DrawRect(new Rect2(-1, -1, 2, 2), new Color(t.Colour, alpha)); continue; }
                var size = t.Picture.GetSize();
                DrawTexture(t.Picture, t.FromFoot ? new Vector2(-size.X / 2f, -size.Y).Round() : (-size / 2f).Round(), new Color(1, 1, 1, alpha));
            }
        }
    }
}
