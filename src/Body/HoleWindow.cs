using System;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// One hole of the hole gun: a tall oval standing on a surface (the ground, a window's top edge), drawn in code as art pixels in a small
/// click-through window of its own. It opens from nothing in a quarter of a second, glows orange or blue round a dark middle with sparks
/// running round the rim, and closes again when it is told to. Shown once, tiny, and never hidden (see OverlayWindow); two of them serve a trip.
/// </summary>
public partial class HoleWindow : OverlayWindow
{
    public static readonly Vector2I Box = new(260, 480);
    const float OpenSeconds = 0.28f, CloseSeconds = 0.3f, Lift = 30f;

    readonly Node2D _art = new();
    Vector2 _foot, _shift;
    float _height, _width, _age, _closeAge;
    bool _awake, _prepared, _closing, _blue;
    int _wake;

    public HoleWindow()
    {
        AddChild(_art);
        _art.Visible = false;
        _art.Draw += Draw;
        SetProcess(false);
    }

    /// <summary>True from <see cref="Show"/> until it has closed.</summary>
    public bool Busy => _awake;
    public bool Prepared => _prepared;
    /// <summary>True once it has opened all the way and is not closing.</summary>
    public bool IsOpen => _awake && !_closing && _age >= OpenSeconds;
    public bool Closing => _closing;
    /// <summary>Where its foot is (desktop px).</summary>
    public Vector2 Foot => _foot;

    /// <summary>Call once, after adding it to the tree.</summary>
    public async void Prepare(Vector2I at)
    {
        Open(at);
        var generation = Restart();
        var want = new Rect2I(Keep(new Rect2I(at, Box)), Box);
        Position = want.Position;
        Size = want.Size;
        if (DisplayServer.GetName() == "headless") { _prepared = true; return; }
        if (!await Settle(generation)) return;
        _prepared = true;
    }

    /// <summary>A hole opens with its foot at <paramref name="foot"/> (desktop px), <paramref name="height"/> tall; blue or orange.</summary>
    public bool Show(Vector2 foot, float height, bool blue)
    {
        if (!_prepared) return false;
        (_foot, _height, _width, _blue) = (foot, Math.Min(height, Box.Y - Lift - 20f), Math.Min(height, Box.Y - Lift - 20f) * 0.42f, blue);
        (_age, _closeAge, _closing) = (0f, 0f, false);
        _awake = true;
        Put();
        _art.Visible = true;
        _art.QueueRedraw();
        SetProcess(true);
        Region(++_wake);
        return true;
    }

    /// <summary>It closes (and is gone a third of a second later).</summary>
    public void Close()
    {
        if (!_awake || _closing) return;
        _closing = true;
        _closeAge = 0f;
    }

    async void Region(int wake)
    {
        await ToSignal(RenderingServer.Singleton, RenderingServer.SignalName.FramePostDraw);
        if (wake != _wake || !_awake || !IsInsideTree()) return;
        var s = (Vector2)Size;
        DisplayServer.WindowSetMousePassthrough(new[] { new Vector2(0, 0), new Vector2(s.X, 0), s, new Vector2(0, s.Y) }, GetWindowId());
    }

    void Put()
    {
        var want = new Vector2I(Mathf.RoundToInt(_foot.X - Box.X / 2f), Mathf.RoundToInt(_foot.Y - (Box.Y - Lift)));
        var actual = Keep(new Rect2I(want, Box));
        _shift = want - actual;
        Position = actual;
        _art.Position = new Vector2(Box.X / 2f, Box.Y - Lift) + _shift;
    }

    void Park()
    {
        _awake = false;
        _wake++;
        SetProcess(false);
        _art.Visible = false;
        _art.QueueRedraw();
        Hold();
    }

    public override void _Process(double delta)
    {
        if (!_awake) return;
        _age += (float)delta;
        if (_closing)
        {
            _closeAge += (float)delta;
            if (_closeAge >= CloseSeconds) { Park(); return; }
        }
        _art.QueueRedraw();
    }

    float Scale()
    {
        var open = Mathf.Clamp(_age / OpenSeconds, 0f, 1f);
        open = 1f - (1f - open) * (1f - open);
        var close = _closing ? 1f - Mathf.Clamp(_closeAge / CloseSeconds, 0f, 1f) : 1f;
        return open * close;
    }

    static Vector2[] Ring(Vector2 c, float rx, float ry, float grow, float wobble, float age, int n)
    {
        var pts = new Vector2[n + 1];
        for (var i = 0; i < n; i++)
        {
            var a = Mathf.Tau * i / n;
            var w = 1f + wobble * (Mathf.Sin(a * 3f + age * 3.1f) * 0.6f + Mathf.Sin(a * 5f - age * 2.3f) * 0.4f);   // the edge breathes a little
            pts[i] = c + new Vector2(Mathf.Cos(a) * rx, Mathf.Sin(a) * ry) * grow * w;
        }
        pts[n] = pts[0];
        return pts;
    }

    void Draw()
    {
        if (!_awake) return;
        var s = Scale();
        if (s < 0.02f) return;
        var px = BodySprite.ArtScale;
        var (rx, ry) = (_width / 2f * s, _height / 2f * s);
        var c = new Vector2(0f, -_height / 2f);
        var (main, other) = _blue ? (new Color(0.25f, 0.62f, 1f), new Color(1f, 0.55f, 0.12f)) : (new Color(1f, 0.55f, 0.12f), new Color(0.25f, 0.62f, 1f));
        const int N = 64;
        var wob = 0.025f;
        // the glow: wide soft rings, fainter the further out
        for (var k = 7; k >= 1; k--)
            _art.DrawPolyline(Ring(c, rx, ry, 1f + k * 0.055f, wob, _age, N), new Color(main, 0.05f + 0.012f * (8 - k)), (2.4f + k * 2.2f) * px, true);
        // the inside: darkness at the heart, the other colour showing through toward the rim, turning slowly
        for (var k = 0; k < 6; k++)
        {
            var f = 1f - k * 0.15f;
            var tint = k == 0 ? new Color(other, 0.34f) : k < 3 ? new Color(main.Lerp(other, 0.5f), 0.2f) : new Color(0.03f, 0.02f, 0.07f, 0.55f + 0.08f * k);
            _art.DrawColoredPolygon(Ring(c, rx, ry, f, wob, _age, N)[..N], tint);
        }
        for (var k = 0; k < 3; k++)                                                        // a slow swirl on the inside
        {
            var a0 = _age * (1.6f + k * 0.5f) + k * 2.1f;
            var arc = new Vector2[18];
            for (var i = 0; i < arc.Length; i++)
            {
                var t = i / (arc.Length - 1f);
                var a = a0 + t * 2.4f;
                var r = (0.78f - 0.5f * t) * (0.55f + 0.45f * Mathf.Sin(_age * 0.9f + k));
                arc[i] = c + new Vector2(Mathf.Cos(a) * rx, Mathf.Sin(a) * ry) * r;
            }
            _art.DrawPolyline(arc, new Color(main.Lightened(0.35f), 0.22f), 1.6f * px, true);
        }
        var rim = Ring(c, rx, ry, 1f, wob, _age, N);
        _art.DrawPolyline(rim, new Color(main, 0.55f), 4.2f * px, true);                    // the rim itself
        _art.DrawPolyline(rim, new Color(main.Lightened(0.55f), 0.95f), 2.0f * px, true);
        _art.DrawPolyline(Ring(c, rx, ry, 0.985f, wob, _age, N), new Color(1f, 1f, 1f, 0.8f), 0.9f * px, true);
        for (var k = 0; k < 14; k++)                                                        // sparks drift in from the rim and fade
        {
            var life = (_age * 0.7f + k / 14f) % 1f;
            var a = k * 2.399f + _age * 0.6f;
            var r = 1.02f - life * 0.55f;
            var at = c + new Vector2(Mathf.Cos(a) * rx, Mathf.Sin(a) * ry) * r;
            _art.DrawCircle(at, px * (1.3f - life * 0.8f), new Color(main.Lightened(0.6f), 0.9f * (1f - life)));
        }
    }
}
