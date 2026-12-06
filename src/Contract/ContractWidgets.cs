using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Contract;

/// <summary>A hand-inked square (or circle, for a choice) that fills with a check mark when ticked.</summary>
public partial class TickBox : Control
{
    public static readonly Color Ink = new(0.16f, 0.12f, 0.17f);

    public bool Checked { get; private set; }
    public bool Radio { get; init; }
    public event Action<bool>? Toggled;

    bool _hover;

    public TickBox(int size)
    {
        CustomMinimumSize = new Vector2(size, size);
        MouseDefaultCursorShape = CursorShape.PointingHand;
        MouseEntered += () => { _hover = true; QueueRedraw(); };
        MouseExited += () => { _hover = false; QueueRedraw(); };
    }

    /// <summary>Sets the box without raising <see cref="Toggled"/>.</summary>
    public void Set(bool on)
    {
        Checked = on;
        QueueRedraw();
    }

    public override void _GuiInput(InputEvent e)
    {
        if (e is InputEventMouseButton { ButtonIndex: MouseButton.Left, Pressed: true })
        {
            AcceptEvent();
            Press();
        }
    }

    /// <summary>What a click does (also used by the self-test).</summary>
    public void Press()
    {
        if (Radio && Checked) return;                    // a choice stays chosen until another one is picked
        Checked = !Checked;
        QueueRedraw();
        Toggled?.Invoke(Checked);
    }

    public override void _Draw()
    {
        var s = Size.X;
        var fill = new Color(1f, 0.97f, 0.85f, _hover ? 0.75f : 0.45f);
        var w = Mathf.Max(2f, s / 13f);
        if (Radio)
        {
            DrawCircle(Size / 2, s / 2 - w, fill);
            DrawArc(Size / 2, s / 2 - w, 0, Mathf.Tau, 28, Ink, w, true);
            if (Checked)
            {
                DrawCircle(Size / 2 + new Vector2(0.5f, 0), s / 5f, Ink);
                DrawCircle(Size / 2 + new Vector2(-s * 0.1f, s * 0.07f), s / 7f, Ink);
                DrawCircle(Size / 2 + new Vector2(s * 0.11f, -s * 0.06f), s / 8f, Ink);
            }
            return;
        }
        var m = w;
        // a slightly wobbly square, as if drawn with a quill
        var pts = new[]
        {
            new Vector2(m, m + 1), new Vector2(s * 0.5f, m - 0.8f), new Vector2(s - m, m), new Vector2(s - m + 0.8f, s * 0.5f),
            new Vector2(s - m, s - m), new Vector2(s * 0.5f, s - m + 0.8f), new Vector2(m, s - m - 1), new Vector2(m - 0.8f, s * 0.5f), new Vector2(m, m + 1),
        };
        DrawColoredPolygon(pts, fill);
        DrawPolyline(pts, Ink, w, true);
        if (Checked) InkCheck(s, w);
    }

    /// <summary>
    /// A check mark as if written with a quill: a short thin downstroke, then a long upstroke that swells in the middle, thins out
    /// and overshoots the box, with a pooled blob where the pen first touched. Each box has its own small variation.
    /// </summary>
    void InkCheck(float s, float w)
    {
        var rng = new RandomNumberGenerator { Seed = (ulong)(GetInstanceId() * 2654435761UL) };
        float J(float a) => rng.RandfRange(-a, a) * s;
        var p0 = new Vector2(s * 0.16f + J(0.03f), s * 0.50f + J(0.03f));
        var p1 = new Vector2(s * 0.40f + J(0.03f), s * 0.86f + J(0.02f));
        var p2 = new Vector2(s * 1.02f + J(0.03f), s * -0.06f + J(0.03f));
        var bend = new Vector2(s * 0.62f + J(0.04f), s * 0.52f + J(0.04f));
        var pen = Mathf.Max(2.2f, s / 9f);
        // stroke 1: down to the bottom of the check, thin to start with, pressing harder at the end
        Stroke(i => p0.Lerp(p1, i), 14, t => pen * (0.55f + 0.5f * t));
        // stroke 2: a curve up and out; swells, then flicks thin at the end
        Stroke(i => QuadBezier(p1, bend, p2, i), 32, t => pen * (0.8f + 0.75f * Mathf.Sin(Mathf.Pi * Mathf.Pow(t, 0.8f)) * (1f - 0.55f * t)));
        DrawCircle(p0, pen * 0.95f, Ink);                        // ink pooled where the pen touched down
        DrawCircle(p1 + new Vector2(0, pen * 0.2f), pen * 0.9f, Ink);
        DrawCircle(p2 + new Vector2(s * 0.05f, -s * 0.08f), pen * 0.28f, Ink);   // a tiny fleck flung off the flick
    }

    static Vector2 QuadBezier(Vector2 a, Vector2 b, Vector2 c, float t) => a.Lerp(b, t).Lerp(b.Lerp(c, t), t);

    void Stroke(Func<float, Vector2> path, int steps, Func<float, float> width)
    {
        // many overlapping round dabs along the path make a smooth stroke whose width can change
        var n = steps * 3;
        for (var i = 0; i <= n; i++)
        {
            var t = i / (float)n;
            DrawCircle(path(t), width(t) * 0.5f, Ink);
        }
    }
}

/// <summary>The signature line: draw with the mouse. Strokes are kept as points relative to the pad, so they can be saved and redrawn.</summary>
public partial class SignaturePad : Control
{
    public List<List<Vector2>> Strokes { get; } = new();
    public bool Locked { get; set; }
    public event Action? Changed;

    /// <summary>True while the button is down on the pad (the quill follows the pointer exactly then).</summary>
    public bool Drawing => _drawing;

    List<Vector2>? _current;
    bool _drawing;

    public SignaturePad() => MouseDefaultCursorShape = CursorShape.Arrow;

    public void SetStrokes(IEnumerable<List<Vector2>> strokes)
    {
        Strokes.Clear();
        foreach (var s in strokes) Strokes.Add(new List<Vector2>(s));
        QueueRedraw();
    }

    public void Clear()
    {
        if (Locked) return;
        Strokes.Clear();
        QueueRedraw();
        Changed?.Invoke();
    }

    Vector2 Rel(Vector2 p) => new(p.X / Mathf.Max(1f, Size.X), p.Y / Mathf.Max(1f, Size.Y));

    public override void _GuiInput(InputEvent e)
    {
        if (Locked) return;
        switch (e)
        {
            case InputEventMouseButton { ButtonIndex: MouseButton.Left } b:
                AcceptEvent();
                if (b.Pressed)
                {
                    _drawing = true;
                    _current = new List<Vector2> { Rel(b.Position) };
                    Strokes.Add(_current);
                }
                else
                {
                    _drawing = false;
                    _current = null;
                    Changed?.Invoke();
                }
                QueueRedraw();
                break;
            case InputEventMouseMotion m when _drawing && _current != null:
                AcceptEvent();
                var p = Rel(m.Position);
                if (_current.Count == 0 || (p - _current[^1]).Length() * Size.X > 1.5f) { _current.Add(p); QueueRedraw(); }
                break;
        }
    }

    public override void _Notification(int what)
    {
        if (what == NotificationMouseExit && _drawing)    // the pointer left while the button was down: the stroke ends
        {
            _drawing = false;
            _current = null;
            Changed?.Invoke();
        }
    }

    public override void _Draw()
    {
        var ink = TickBox.Ink;
        var baseY = Size.Y * 0.78f;
        // the signature line, with a small x at its start
        DrawLine(new Vector2(8, baseY), new Vector2(Size.X - 8, baseY), new Color(ink, 0.55f), 2f, true);
        var f = ThemeDB.FallbackFont;
        DrawString(f, new Vector2(10, baseY - 6), "x", HorizontalAlignment.Left, -1, 22, new Color(ink, 0.6f));
        var width = Mathf.Max(2.4f, Size.Y / 38f);
        foreach (var stroke in Strokes)
        {
            if (stroke.Count == 0) continue;
            var pts = new Vector2[stroke.Count];
            for (var i = 0; i < pts.Length; i++) pts[i] = new Vector2(stroke[i].X * Size.X, stroke[i].Y * Size.Y);
            if (pts.Length == 1) DrawCircle(pts[0], width * 0.6f, ink);
            else
            {
                DrawPolyline(pts, ink, width, true);
                DrawCircle(pts[0], width / 2, ink);
                DrawCircle(pts[^1], width / 2, ink);
            }
        }
    }
}
