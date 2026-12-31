using System;
using System.Collections.Generic;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// Her trap on a window's top edge, and what happens when it springs: the pail tips off and throws its water, the popper turns on its
/// twig to whoever sprang it and fires confetti and streamers at them (<see cref="Shot"/>), the jester bounces out of its box, the pie or the water balloon is flung and bursts. A click-through effect window under the rules of <see cref="OverlayWindow"/>. It only runs a frame callback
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
    /// <summary>What it has splashed about, for the self-test.</summary>
    public SplashBits Splash => _painter.Splash;
    public string Kind { get; private set; } = "";
    /// <summary>Where the party popper's shot is drawn (without it the popper only turns and shows its empty mouth).</summary>
    public PopperWindow? Shot { get; set; }
    /// <summary>How fast the springing plays (the self-test speeds it up).</summary>
    public float Speed { get; set; } = 1f;

    /// <summary>How long the last throw is in the air, seconds as the self-test's speed makes them.</summary>
    public float FlightSeconds => _flight / Math.Max(0.1f, Speed);

    static float Art => BodySprite.ArtScale;

    // the party popper: its cone turns about the fork of the twig; as drawn it points up and to the right (picture spots, art px)
    static readonly Vector2 Fork = new(15f, 18.5f), Mouth = new(23f, 10.5f);
    static readonly float ConeWay = (Mouth - Fork).Angle();
    const float SwivelSeconds = 0.3f, PopperSeconds = 2.4f;
    Thing? _cone;
    Vector2 _pivot;
    float _coneTurn;
    bool _shot;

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
        Move(kind == "popper" ? PopperBox(foot) : Box(foot, 36, 34, 0));
        _painter.Things.Add(new Thing { Picture = _picture, At = (Vector2)(_foot - Position), Zoom = Art, FromFoot = true });
        Reveal(generation);
    }

    static Rect2I Box(Vector2I foot, float width, float height, float below)
    {
        var size = (Vector2I)(new Vector2(width, height + below) * Art).Ceil();
        return new Rect2I(foot - new Vector2I(size.X / 2, (int)(height * Art)), size);
    }

    /// <summary>Room for the cone to point any way.</summary>
    static Rect2I PopperBox(Vector2I foot) => Box(foot, 48, 40, 12);

    /// <summary>The popper goes off: the cone swings round to <paramref name="target"/> and then fires at it.</summary>
    void SpringPopper(Vector2I foot, Vector2 target, float groundY)
    {
        var box = Fit(PopperBox(foot));
        var stays = box.Position == Position && box.Size == Size;            // (it is in view already: no need to blank it)
        if (!stays) { var generation = Restart(); Move(box); Reveal(generation); }
        _painter.Things.Clear();
        _painter.Splash.Clear();
        var stand = (Vector2)(foot - Position);
        _pivot = stand + (Fork - new Vector2(PictureSize / 2, PictureSize)) * Art;
        var from = _pivot + Position;
        var way = target - from;
        // touched: whoever it is, is right on top of it, so it goes up past them and never down into the window
        if (way.Length() < PictureSize * 0.75f * Art) way = target - (foot + new Vector2(0, 4 * Art));
        if (way.Length() < 1) way = Vector2.Up;
        var at = PopperWindow.Reach(from, from + way);
        _coneTurn = Mathf.AngleDifference(ConeWay, way.Angle());
        _painter.Things.Add(new Thing { Picture = BodySprite.TrapPicture(Kind, 1), At = stand, Zoom = Art, FromFoot = true });
        _cone = new Thing { Picture = BodySprite.TrapPicture(Kind, 2), Zoom = Art };
        _painter.Things.Add(_cone);
        PlaceCone(0f, 0f);
        _shot = false;
        (_age, _life) = (0f, SwivelSeconds + PopperSeconds);

        // where the bits may fly: her screen, and round the target if that is on another one
        var room = (int)(200 * BodySprite.UiFactor);
        var area = new Rect2I(foot.X - room, foot.Y - room, room * 2, Math.Max(room, (int)groundY - foot.Y + room));
        area = area.Merge(new Rect2I((Vector2I)at - new Vector2I(room, room), new Vector2I(room * 2, room * 2)));
        if (area.End.Y > groundY && at.Y < groundY) area.Size = new Vector2I(area.Size.X, Math.Max(room, (int)groundY - area.Position.Y));
        Shot?.Load(from + way.Normalized() * (Mouth - Fork).Length() * Art, at, area, 150 * BodySprite.UiFactor);
        SetProcess(true);
        Draw();
    }

    /// <summary>The cone this far (0 to 1) round to its target, and kicked back by so much (art px).</summary>
    void PlaceCone(float share, float kick)
    {
        if (_cone == null) return;
        _cone.Turn = _coneTurn * share;
        _cone.At = _pivot + (new Vector2(PictureSize, PictureSize) / 2 - Fork).Rotated(_cone.Turn) * Art
            - Vector2.Right.Rotated(ConeWay + _cone.Turn) * kick * Art;
    }

    void StepPopper()
    {
        var turned = Math.Clamp(_age / SwivelSeconds, 0f, 1f);
        if (turned >= 1f && !_shot)
        {
            _shot = true;
            _cone!.Picture = BodySprite.TrapPicture(Kind, 3);
            if (Shot != null)
            {
                Shot.Speed = Speed;
                Shot.Fire(_pivot + Position + Vector2.Right.Rotated(ConeWay + _coneTurn) * (Mouth - Fork).Length() * Art);
            }
        }
        PlaceCone(1f - (1f - turned) * (1f - turned), _shot ? 5f * Mathf.Exp(-(_age - SwivelSeconds) * 9f) : 0f);
    }

    /// <summary>
    /// It goes off from where it now stands (<paramref name="foot"/>). What it throws flies at <paramref name="target"/> (her head
    /// when she is caught, the pointer when it was poked, else a spot below) and falls to <paramref name="groundY"/>.
    /// </summary>
    public void Spring(Vector2I foot, Vector2 target, float groundY)
    {
        if (!Active || Springing || _picture == null) return;
        _foot = foot;
        Springing = true;
        if (Kind == "popper") { SpringPopper(foot, target, groundY); return; }
        var generation = Restart();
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
        (_painter.Splash.Art, _painter.Splash.Ground) = (Art, groundY - origin.Y);
        switch (Kind)
        {
            case Bucket:
            {
                // the pail arcs onto the target, turning over, with its water after it
                Behind();
                var from = Spot(16, 16);
                var velocity = Lob(from, to);
                _painter.Things.Add(new Thing { Picture = moving, At = from, Velocity = velocity, Gravity = Fall, Spin = (to.X >= from.X ? 1 : -1) * 6f, Zoom = Art });
                _painter.Splash.Pailful(from, velocity, Fall);
                _painter.Things.Add(new Thing { At = from, Velocity = velocity, Gravity = Fall, Life = _flight, Burst = _painter.Splash.PailHits });
                break;
            }
            case "pie":
            case "balloon":
            {
                // thrown whole, it bursts where it lands
                Behind();
                var from = Kind == "pie" ? Spot(9, 10) : Spot(16, 16);
                _painter.Things.Add(new Thing
                {
                    Picture = moving, At = from, Velocity = Lob(from, to), Gravity = Fall, Zoom = Art, Life = _flight,
                    Spin = Kind == "pie" ? (to.X >= from.X ? 1 : -1) * 5f : (to.X >= from.X ? 1 : -1) * 11f,
                    Wobble = Kind == "balloon" ? 0.13f : 0f, Burst = Kind == "pie" ? _painter.Splash.Pie : _painter.Splash.Balloon,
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
                Confetti(rng, mouth, 32);
                _life = SpringSeconds + 0.8f;
                break;
            }
        }
        _age = 0;
        SetProcess(true);                       // the flight runs from now; it is seen once the window has settled
        Reveal(generation);
    }

    /// <summary>The speed that carries a thrown thing from one point to the other in the time of this throw.</summary>
    Vector2 Lob(Vector2 from, Vector2 to) => new((to.X - from.X) / _flight, (to.Y - from.Y) / _flight - Fall / 2 * _flight);

    void Confetti(RandomNumberGenerator rng, Vector2 from, int bits)
    {
        var colours = new[] { "d8303c", "f5c832", "62b8f0", "6cc24a", "d060f4" };
        for (var i = 0; i < Effects.Few(bits); i++)
            _painter.Things.Add(new Thing
            {
                At = from, Gravity = 500f, Drag = 2.6f, Spin = rng.RandfRange(-4, 4), Turn = rng.Randf() * Mathf.Tau,
                Paper = PaperBits.Kind(i), Age = rng.Randf() * 2f, Pace = rng.RandfRange(5, 11),
                Velocity = new Vector2(rng.RandfRange(-420, 420), rng.RandfRange(-620, -60)),
                Colour = new Color(colours[i % colours.Length]), Zoom = Art,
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
            t.Age += dt;
            if (t.Paper < 0) continue;
            t.At.X += Mathf.Sin(t.Age * t.Pace * 0.5f) * 28f * BodySprite.UiFactor * dt;        // it sways as it sinks
            if (t.At.Y < _painter.Splash.Ground - Art) continue;
            (t.At.Y, t.Velocity, t.Gravity, t.Spin, t.Turn, t.Pace, t.Age) = (_painter.Splash.Ground - Art, Vector2.Zero, 0, 0, Mathf.Pi / 2, 0, 0);
        }
        foreach (var t in _painter.Things.FindAll(t => t.Life > 0 && _age >= t.Life))
        {
            _painter.Things.Remove(t);
            t.Burst?.Invoke(t.At);
        }
        _painter.Splash.Step(dt);
        if (_cone != null) StepPopper();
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
        _cone = null;
        SetProcess(false);
        Hold();
        _painter.Things.Clear();
        _painter.Splash.Clear();
        _painter.QueueRedraw();
        Size = IdleSize;
    }

    /// <summary>The window goes where it is wanted, held and with nothing to see until <see cref="Reveal"/>.</summary>
    void Move(Rect2I box)
    {
        Hold();
        _painter.Things.Clear();
        _painter.Splash.Clear();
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
        public Texture2D? Picture;              // null = paper or a coil, or with a Burst nothing to see
        public Color Colour;
        public Vector2 At, Velocity;
        public float Gravity, Drag, Spin, Turn, Zoom = 1f;
        public bool FromFoot, Fades;
        public int Paper = -1;                  // a bit of confetti of this kind (PaperBits), tipping over at this Pace
        public float Pace;
        public float Wobble, Age;               // Wobble: it sloshes, longer and thinner by this share and back
        public Vector2 Rest;                    // with a Stiffness it swings about this spot, like a head on a spring
        public float Stiffness, Life;           // Life > 0: at that age it is gone, and Burst is told where
        public Action<Vector2>? Burst;
        public Thing? CoilTo;                   // drawn as a coiled wire from here to that thing
    }

    sealed partial class Painter : Node2D
    {
        public readonly List<Thing> Things = new();
        public readonly SplashBits Splash = new();
        public float Alpha = 1f;

        public override void _Draw()
        {
            Splash.Each((shape, kind, outline, at) =>
            {
                DrawSetTransform(at, 0, new Vector2(Splash.Art, Splash.Art));
                DrawTexture(shape.Picture(kind, outline), new Vector2(-shape.Ox, -shape.Oy), new Color(1, 1, 1, Alpha));
            });
            foreach (var t in Things)
            {
                if (t.Picture == null && t.Burst != null) continue;
                var alpha = t.Fades ? Alpha * Alpha : Alpha;
                if (t.Paper >= 0)
                {
                    DrawSetTransform(Vector2.Zero);
                    PaperBits.Draw(this, t.At, t.Zoom, t.Paper, t.Turn, t.Pace > 0 ? t.Age * t.Pace : 1.2f, t.Colour, alpha);
                    continue;
                }
                if (t.CoilTo is { } end)
                {
                    DrawSetTransform(Vector2.Zero);
                    var points = new Vector2[10];
                    for (var i = 0; i < points.Length; i++)
                        points[i] = t.At.Lerp(end.At, i / (points.Length - 1f)) + new Vector2(i == 0 || i == points.Length - 1 ? 0 : (i % 2 == 0 ? -3 : 3) * t.Zoom, 0);
                    DrawPolyline(points, new Color("14181c", alpha), t.Zoom * 3);         // the same dark line as the pictures have
                    DrawPolyline(points, new Color(t.Colour, alpha), t.Zoom);
                    continue;
                }
                var slosh = t.Wobble * Mathf.Sin(t.Age * 26f);
                DrawSetTransform(t.At.Round(), t.Turn, new Vector2(t.Zoom * (1 - slosh), t.Zoom * (1 + slosh)));
                if (t.Picture == null) continue;
                var size = t.Picture.GetSize();
                DrawTexture(t.Picture, t.FromFoot ? new Vector2(-size.X / 2f, -size.Y).Round() : (-size / 2f).Round(), new Color(1, 1, 1, alpha));
            }
        }
    }
}
