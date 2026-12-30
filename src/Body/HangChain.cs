using System;
using Godot;

namespace Lily.Body;

/// <summary>
/// Something that hangs from a thing and swings: a key sword's chain with its charm, a cord with a tassel, a strip of cloth.
/// A string of points pinned at the fastening point, with gravity, damping and fixed lengths between them (a rope, stepped at
/// a fixed rate). It is moved only by how the fastening point moves (<see cref="Follow"/>) or by a push (<see cref="Kick"/>),
/// and it runs per frame only until it has come to rest: then nothing runs until it is moved again.
/// Drawn as pixel art: the links are single art pixels along the curve, never turned; the charm hangs upright from the last
/// link; cloth is its own picture drawn row by row along the curve. All in the parent's pixels (her window).
/// </summary>
public partial class HangChain : Node2D
{
    /// <summary>Screen pixels per art pixel.</summary>
    public float Pixel { get; set; } = 2;
    /// <summary>Pull, px/s² of the window; how much speed is left after a second; the fixed step.</summary>
    public float Gravity { get; set; } = 1500f;
    public float KeptPerSecond { get; set; } = 0.22f;
    const float Step = 1f / 120f;
    /// <summary>The points are kept inside this box (her window), so nothing swings out of sight.</summary>
    public Rect2 Bounds { get; set; }

    /// <summary>The ground, window px: the thing at the end comes to rest on it instead of going through (no ground = infinity).</summary>
    public float Floor { get; set; } = float.PositiveInfinity;
    /// <summary>Where the bottom of the thing at the end is, window px.</summary>
    public Vector2 Bottom => _charm == null || _cloth ? Tip : Tip + new Vector2(0, _charm.GetSize().Y / 2f * Pixel * _scale);

    Texture2D? _charm;
    Image? _cells;                                // the cloth's pixels (read once per thing)
    int _links;
    bool _cloth, _cord;
    Color[] _tones = { Colors.White, Colors.White, Colors.Gray, Colors.Black };
    Vector2 _top;
    Vector2[] _p = Array.Empty<Vector2>(), _old = Array.Empty<Vector2>();
    float[] _len = Array.Empty<float>();          // art px from the point before
    Vector2 _anchor;
    float _scale = 1f, _carry, _still;

    public bool Hanging => _charm != null;
    /// <summary>True while it is being stepped (it moves, or has not been still for long enough).</summary>
    public bool Swinging => Hanging && IsProcessing();
    /// <summary>How far it reaches from the fastening point at most, window px (at full size).</summary>
    public float Reach => _charm == null ? 0 : (_links * 2 + _charm.GetSize().Y) * Pixel;
    /// <summary>The fastening point and the far end, window px.</summary>
    public Vector2 Anchor => _anchor;
    public Vector2 Tip => _p.Length == 0 ? _anchor : _p[^1];
    /// <summary>How far the string is from its full length, as a share of it (0 = taut; for the self-test).</summary>
    public float Slack
    {
        get
        {
            float full = 0, now = 0;
            for (var i = 1; i < _p.Length; i++) { full += _len[i] * Pixel * _scale; now += _p[i].DistanceTo(_p[i - 1]); }
            return full <= 0 ? 0 : Math.Abs(full - now) / full;
        }
    }

    public override void _Ready()
    {
        TextureFilter = TextureFilterEnum.Nearest;
        SetProcess(false);
    }

    /// <summary>
    /// Hangs a thing at <paramref name="anchor"/>, straight down and at rest: <paramref name="links"/> links of two art pixels
    /// (kind "chain" or "cord") with <paramref name="charm"/> on the last one by its point <paramref name="top"/>, or with
    /// kind "cloth" the picture itself as a strip that bends.
    /// </summary>
    public void Hang(Texture2D charm, int links, string kind, Color[] tones, Vector2 top, Vector2 anchor, float scale = 1f)
    {
        _charm = charm;
        _cells = null;
        _cloth = kind == "cloth";
        _cord = kind == "cord";
        _links = _cloth ? 0 : Math.Max(0, links);
        if (tones.Length >= 4) _tones = tones;
        _top = top;
        _anchor = anchor;
        _scale = Math.Max(0.05f, scale);
        var height = charm.GetSize().Y;
        if (_cloth)
        {
            var n = Math.Max(2, Mathf.CeilToInt(height / 3f));              // a point every three rows or so
            _len = new float[n + 1];
            for (var i = 1; i <= n; i++) _len[i] = height / n;
        }
        else
        {
            _len = new float[_links + 2];                                   // the links, then the charm's own weight at its middle
            for (var i = 1; i <= _links; i++) _len[i] = 2f;
            _len[_links + 1] = Math.Max(2f, height / 2f);
        }
        _p = new Vector2[_len.Length];
        _old = new Vector2[_len.Length];
        var y = 0f;
        for (var i = 0; i < _p.Length; i++)
        {
            y += _len[i] * Pixel * _scale;
            _p[i] = _old[i] = anchor + new Vector2(0, y);
        }
        Visible = true;
        _still = 0;
        SetProcess(false);
        QueueRedraw();
    }

    /// <summary>Moves all of it, at rest, to hang straight down from <paramref name="anchor"/> (its first place).</summary>
    public void Hang2(Vector2 anchor)
    {
        _anchor = anchor;
        var y = 0f;
        for (var i = 0; i < _p.Length; i++)
        {
            y += _len[i] * Pixel * _scale;
            _p[i] = _old[i] = anchor + new Vector2(0, y);
        }
        QueueRedraw();
    }

    /// <summary>The fastening point is now here (and the thing this big, this see-through): what hangs follows and swings.</summary>
    public void Follow(Vector2 anchor, float scale = 1f, float alpha = 1f)
    {
        if (_charm == null) return;
        Modulate = new Color(1, 1, 1, alpha);
        scale = Math.Max(0.05f, scale);
        if (anchor == _anchor && Mathf.IsEqualApprox(scale, _scale)) return;
        _anchor = anchor;
        _scale = scale;
        Wake();
    }

    /// <summary>A push: the far end gets this speed (px/s), the points before it less and less.</summary>
    public void Kick(Vector2 speed)
    {
        if (_p.Length < 2) return;
        for (var i = 1; i < _p.Length; i++) _old[i] -= speed * Step * i / (_p.Length - 1);
        Wake();
    }

    void Wake()
    {
        _still = 0;
        SetProcess(true);
    }

    public void Clear()
    {
        _charm = null;
        _p = _old = Array.Empty<Vector2>();
        _len = Array.Empty<float>();
        Visible = false;
        SetProcess(false);
        QueueRedraw();
    }

    public override void _Process(double delta)
    {
        if (_charm == null) { SetProcess(false); return; }
        _carry += (float)delta;
        var steps = Math.Min(12, (int)(_carry / Step));
        _carry -= steps * Step;
        if (_carry > Step) _carry = 0;                       // a long hitch: do not try to catch up
        var moved = 0f;
        for (var s = 0; s < steps; s++) moved = Math.Max(moved, StepOnce());
        // at rest (nothing moves and it hangs down): stop until it is moved again
        _still = steps > 0 && moved < 0.02f ? _still + steps * Step : steps > 0 ? 0 : _still;
        if (_still > 0.4f) SetProcess(false);
        QueueRedraw();
    }

    float StepOnce()
    {
        var keep = Mathf.Pow(KeptPerSecond, Step);
        var moved = 0f;
        _p[0] = _old[0] = _anchor;
        for (var i = 1; i < _p.Length; i++)
        {
            var v = (_p[i] - _old[i]) * keep;
            _old[i] = _p[i];
            _p[i] += v + new Vector2(0, Gravity * (Pixel / 2f) * Step * Step);
        }
        for (var round = 0; round < 8; round++)
        {
            for (var i = 1; i < _p.Length; i++)
            {
                var want = _len[i] * Pixel * _scale;
                var d = _p[i] - _p[i - 1];
                var dist = d.Length();
                if (dist < 0.0001f) { d = Vector2.Down; dist = 1f; }
                var fix = d * ((dist - want) / dist);
                if (i == 1) _p[i] -= fix;                                    // the first hangs on the fixed point
                else { _p[i - 1] += fix * 0.5f; _p[i] -= fix * 0.5f; }
            }
            if (Bounds.Size.X > 0)
                for (var i = 1; i < _p.Length; i++)
                    _p[i] = new Vector2(Mathf.Clamp(_p[i].X, Bounds.Position.X + 6, Bounds.End.X - 6), Mathf.Clamp(_p[i].Y, Bounds.Position.Y + 2, Bounds.End.Y - 2));
            if (!float.IsPositiveInfinity(Floor))
            {
                var most = Floor - (Bottom.Y - Tip.Y);
                if (_cloth)                                                  // a long limp thing lies down along the ground
                    for (var i = 1; i < _p.Length - 1; i++)
                        if (_p[i].Y > Floor) _p[i] = new Vector2(Mathf.Lerp(_p[i].X, _old[i].X, 0.3f), Floor);
                if (_p[^1].Y > most) _p[^1] = new Vector2(Mathf.Lerp(_p[^1].X, _old[^1].X, 0.3f), most);      // (it drags where it lies)
            }
        }
        for (var i = 1; i < _p.Length; i++) moved = Math.Max(moved, (_p[i] - _old[i]).Length());
        return moved;
    }

    /// <summary>The point this far along the string from the fastening point (window px), and the direction there.</summary>
    Vector2 Along(float distance, out Vector2 direction)
    {
        direction = Vector2.Down;
        for (var i = 1; i < _p.Length; i++)
        {
            var d = _p[i] - _p[i - 1];
            var length = d.Length();
            if (length > 0.0001f) direction = d / length;
            if (distance <= length || i == _p.Length - 1) return _p[i - 1] + direction * distance;
            distance -= length;
        }
        return _anchor;
    }

    Vector2 Snap(Vector2 at) => (at / Pixel).Floor() * Pixel;

    public override void _Draw()
    {
        if (_charm == null || _p.Length < 2) return;
        var px = Pixel * _scale;
        var dot = new Vector2(Math.Max(1f, px), Math.Max(1f, px));
        var size = _charm.GetSize();
        if (_cloth)
        {
            // its own picture, pixel by pixel along the curve: each row lies across the string where the string is there
            // (two passes per row, so a bend leaves no holes)
            _cells ??= _charm.GetImage();
            for (var half = 0; half < (int)size.Y * 2; half++)
            {
                var row = half / 2;
                var at = Along((row + 0.25f + 0.5f * (half % 2)) * px, out var dir);
                var across = new Vector2(dir.Y, -dir.X);
                for (var x = 0; x < (int)size.X; x++)
                {
                    var c = _cells.GetPixel(x, row);
                    if (c.A > 0.01f) DrawRect(new Rect2(Snap(at + across * ((x - _top.X) * px)), dot), c);
                }
            }
            return;
        }
        for (var i = 0; i < _links * 2; i++)
        {
            var at = Snap(Along((i + 0.5f) * px, out var dir));
            if (_cord) { DrawRect(new Rect2(at, dot), _tones[i % 3 == 0 ? 2 : 1]); continue; }
            DrawRect(new Rect2(at, dot), _tones[i % 2 == 0 ? 0 : 3]);                // a link, a gap between links
            if (i % 4 != 0) continue;
            var side = Math.Abs(dir.Y) >= Math.Abs(dir.X) ? new Vector2(px, 0) : new Vector2(0, px);
            DrawRect(new Rect2(at - side, dot), _tones[2]);
            DrawRect(new Rect2(at + side, dot), _tones[2]);
        }
        var end = Snap(Along(_links * 2 * px, out _));
        DrawTextureRect(_charm, new Rect2(end - _top * px, size * px), false);
    }
}
