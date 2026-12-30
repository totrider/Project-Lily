using System;
using System.Collections.Generic;
using Godot;
using Lily.Body;
using Lily.Platform;

namespace Lily.Behavior;

/// <summary>
/// The arrow in flight: a click-through window with the arrow's picture (the same one that sat on her string; some kinds have
/// a few frames that twinkle), turned toward where it is going, its tip at the window's middle. It flies at a target that is
/// asked for on every frame (so it follows a moving pointer), and says whether it arrived or fell short.
/// What kind of arrow it is (<see cref="Use"/>) decides the picture and the extras: sparkles shed in flight, a burst where it
/// hits (<see cref="Burst"/>), sparkles that stay on the pointer afterwards (<see cref="Linger"/>), bouncing off the edges of
/// the monitors, weaving from side to side. The sparkles are drawn in this same window, which is therefore a good deal bigger
/// than the arrow; a sparkle that drifts to its edge has faded out by then.
/// Frame callback only while it flies or sparkles are alive.
/// </summary>
public partial class ArrowWindow : OverlayWindow
{
    static float Scale => Body.BodySprite.ArtScale;       // the body's pixel size: the arrow leaves the string without changing size
    const float FrameFps = 10f;
    const int FxBox = 560;                  // the window's side: sparkles live within half of it of the arrow's tip
    const float WobbleRate = Mathf.Tau * 2.4f;
    readonly IReadOnlyDictionary<string, BowRig.ArrowArt> _art;
    BowRig.ArrowArt? _now;
    readonly Vector2 _centre;
    readonly int _box;                      // the window's side
    Vector2 _shift;                         // how far the window had to be slid back onto the desktop: what it draws moves the other way
    Vector2 _picBase;
    bool _awake, _ready;                    // an arrow or sparkles are showing / the window has grown to its size and drawn itself empty
    int _wakeGen;
    double _age;
    int _frame;
    readonly TextureRect _pic;
    Func<Vector2> _target = () => Vector2.Zero;
    Action<Vector2>? _arrived;      // gets the direction of flight
    Vector2 _pos;
    float _speed;
    Tween? _fade;
    bool _straight;
    Vector2 _dir;
    Rect2 _bounds;
    float _commit, _hitRadius, _turn;      // within _commit of the target the arrow stops steering; _hitRadius is the forgiving hit zone
    bool _locked;
    Action<Vector2>? _missed;
    int _bouncesLeft;
    float _phase;

    /// <summary>The pictures point right (the bow rig's arrows, by kind).</summary>
    public ArrowWindow(IReadOnlyDictionary<string, BowRig.ArrowArt> art)
    {
        _art = art;
        var longest = 1;
        foreach (var a in art.Values) foreach (var f in a.Frames) longest = Math.Max(longest, f.GetWidth());
        var box = Math.Max(FxBox, (int)Math.Ceiling(longest * Scale * 2.1f));        // the tip is in the middle and the shaft may point any way from it
        _box = box;
        _centre = new Vector2(box, box) / 2;
        _pic = new TextureRect
        {
            ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
            StretchMode = TextureRect.StretchModeEnum.Scale,
            TextureFilter = CanvasItem.TextureFilterEnum.Nearest,
            MouseFilter = Control.MouseFilterEnum.Ignore,
        };
        _fx.Draw += DrawFx;
        _fx.Visible = false;
        _pic.Visible = false;
        AddChild(_fx);                                               // under the arrow
        AddChild(_pic);
        _rng.Randomize();
        Show(art.GetValueOrDefault("plain"));
        SetProcess(false);
    }

    /// <summary>
    /// Call once, after adding it to the tree. The window is shown for good (tiny and held, like the other effect windows), then grows to
    /// its full size and draws itself empty; it is never hidden again. It used to be hidden and shown for every arrow, and each showing
    /// flashed a white box the size of the whole window until the first picture arrived.
    /// </summary>
    public async void Prepare(Vector2I at)
    {
        Open(at);
        var generation = Restart();
        var want = new Rect2I(Keep(new Rect2I(at, new Vector2I(_box, _box))), new Vector2I(_box, _box));
        Position = want.Position;
        Size = want.Size;
        if (!await Settle(generation)) return;
        _ready = true;
        if (_awake) ApplyRegion();
    }

    /// <summary>True while an arrow, its sparkles or its note are showing. (The window itself is shown for good and never hidden, so
    /// the engine's own <c>Visible</c> would always say yes.)</summary>
    public new bool Visible => _awake;

    /// <summary>An arrow or sparkles are about to show: the picture is let back in, and the window's region opens one drawn frame later.</summary>
    async void Wake()
    {
        if (_awake) return;
        _awake = true;
        _pic.Visible = true;
        _fx.Visible = true;
        var generation = ++_wakeGen;
        await ToSignal(RenderingServer.Singleton, RenderingServer.SignalName.FramePostDraw);
        if (generation != _wakeGen || !_awake || !_ready || !IsInsideTree()) return;
        ApplyRegion();
    }

    /// <summary>Nothing shows any more: the window stays where it is, held (a tiny region) and drawn empty.</summary>
    void Park()
    {
        _awake = false;
        _wakeGen++;
        if (_ready) Hold();
        _pic.Visible = false;
        _fx.Visible = false;
        _fx.QueueRedraw();
    }

    void ApplyRegion()
    {
        var s = (Vector2)Size;
        DisplayServer.WindowSetMousePassthrough(new[] { new Vector2(0, 0), new Vector2(s.X, 0), s, new Vector2(0, s.Y) }, GetWindowId());
    }

    /// <summary>The window over the tip at <paramref name="at"/> (desktop pixels), slid back onto the desktop where it would hang over the edge.</summary>
    void Put(Vector2 at)
    {
        var want = new Vector2I(Mathf.RoundToInt(at.X - _box / 2f), Mathf.RoundToInt(at.Y - _box / 2f));
        var actual = Keep(new Rect2I(want, new Vector2I(_box, _box)));
        _shift = want - actual;
        Position = actual;
        _pic.Position = _picBase + _shift;
    }

    void Show(BowRig.ArrowArt? art)
    {
        _now = art;
        if (art == null || art.Frames.Length == 0) return;
        var tex = art.Frames[0];
        _pic.Texture = tex;
        _pic.Size = new Vector2(tex.GetWidth() * Scale, tex.GetHeight() * Scale);
        var pivot = Spin != 0 ? new Vector2(tex.GetWidth(), tex.GetHeight()) / 2 : art.Tip;      // a spinning arrow turns about its middle
        _pic.PivotOffset = pivot * Scale;
        _picBase = _centre - pivot * Scale;
        _pic.Position = _picBase + _shift;
    }

    /// <summary>The flying arrow changes its picture (the bundle that came apart).</summary>
    public void SwapArt(string id) { if (_art.TryGetValue(id, out var a)) Show(a); }

    /// <summary>The next shot is this kind of arrow: its picture and its extras.</summary>
    public void Use(ArrowKind kind)
    {
        Kind = kind.Id;
        Trail = kind.Trail; BurstFx = kind.Burst;
        Bounces = kind.Flight == "bounce" ? kind.Bounces : 0;
        Wobble = kind.Flight == "corkscrew" ? kind.Wobble : 0f;
        Spin = kind.Flight == "boomerang" ? 16f : 0f;
        MarkAfter = 0; Marked = null;
    }

    /// <summary>It turns over and over as it flies (radians a second) instead of pointing where it goes.</summary>
    public float Spin { get; set; }
    /// <summary>Once it has flown this far (px), <see cref="Marked"/> is told where it is and which way it flies: once per flight.</summary>
    public float MarkAfter { get; set; }
    public Action<Vector2, Vector2>? Marked { get; set; }
    float _flown, _spun;
    bool _boomerang, _returning;
    float _returnAge;

    public string Kind { get; set; } = "plain";
    /// <summary>Sparkles shed in flight and thrown out by <see cref="Burst"/> (null = none).</summary>
    public ArrowFx? Trail { get; set; }
    public ArrowFx? BurstFx { get; set; }
    /// <summary>How often it comes back off the edge of the monitors before it is spent (it loses a little speed each time).</summary>
    public int Bounces { get; set; }
    /// <summary>It weaves this many pixels to either side of its line.</summary>
    public float Wobble { get; set; }
    /// <summary>How many edges it has come back off in this flight.</summary>
    public int Bounced { get; private set; }

    /// <summary>Once an arrow has gone past what it was shot at, it drops (px/s²) and turns its nose down along the way.</summary>
    public float Gravity { get; set; } = 2500f;
    bool _falling;
    Vector2 _vel;
    float _passAfter;      // a straight shot: how far it flies before it has missed

    /// <summary>One step of flight: straight while it still has a chance, a falling arc once it has missed.</summary>
    void Advance(float dt)
    {
        if (Wobble > 0) _phase += WobbleRate * dt;
        if (!_falling) { _pos += _dir * _speed * dt; return; }
        _vel.Y += Gravity * dt;
        _pos += _vel * dt;
        if (_vel.LengthSquared() > 1f) _dir = _vel.Normalized();
    }

    void StartFalling() { if (_falling || _bouncesLeft > 0) return; _falling = true; _vel = _dir * _speed; }

    /// <summary>It has left the monitors: true if it comes back in (turned round, a little slower), false if it is spent.</summary>
    bool BounceBack()
    {
        if (_bouncesLeft <= 0) return false;
        if (_pos.X < _bounds.Position.X || _pos.X >= _bounds.End.X) _dir.X = -_dir.X;
        if (_pos.Y < _bounds.Position.Y || _pos.Y >= _bounds.End.Y) _dir.Y = -_dir.Y;
        _pos = new Vector2(Mathf.Clamp(_pos.X, _bounds.Position.X, _bounds.End.X - 1), Mathf.Clamp(_pos.Y, _bounds.Position.Y, _bounds.End.Y - 1));
        _speed *= 0.85f;
        _falling = false;
        _bouncesLeft--;
        Bounced++;
        if (_bouncesLeft == 0) StartFalling();                       // the last one: from here it drops like any spent arrow
        return true;
    }

    public bool Flying { get; private set; }
    /// <summary>Where the arrow's tip is (desktop pixels).</summary>
    public Vector2 Position2 => Tip(out _);

    /// <summary>The arrow's other end (desktop pixels): where a cord tied to it leaves it.</summary>
    public Vector2 Tail => _pos - _dir * (_now?.Length ?? 0f) * Scale;

    Func<Vector2>? _heldAt, _heldFrom;

    /// <summary>True while the arrow sits on something (<see cref="Hold"/>).</summary>
    public bool Held => _heldAt != null;

    /// <summary>
    /// The arrow has landed and stays on what it hit: its tip is kept at <paramref name="at"/> (asked every frame), and with
    /// <paramref name="from"/> it is turned to point away from there (a cord pulls its tail that way). Until <see cref="Stop"/>,
    /// <see cref="Burst"/>, <see cref="FadeOut"/> or the next shot.
    /// </summary>
    public void Hold(Func<Vector2> at, Func<Vector2>? from = null)
    {
        _fade?.Kill();
        Flying = false;
        _arrived = null;
        _heldAt = at; _heldFrom = from;
        _pic.Modulate = Colors.White;
        Wake();
        StepHeld();
        SetProcess(true);
    }

    void StepHeld()
    {
        if (_heldAt == null) return;
        _pos = _heldAt();
        if (_heldFrom != null && (_pos - _heldFrom()) is var d && d.LengthSquared() > 4f) _dir = d.Normalized();
        Place(_dir);
    }

    /// <summary>The tip as shown: on its line, or woven to the side of it; and how far the picture is turned from the line for that.</summary>
    Vector2 Tip(out float tilt)
    {
        tilt = 0;
        if (Wobble <= 0 || !Flying) return _pos;
        tilt = Mathf.Atan2(Wobble * WobbleRate * Mathf.Cos(_phase), Math.Max(_speed, 1f));
        return _pos + new Vector2(-_dir.Y, _dir.X) * Wobble * Mathf.Sin(_phase);
    }

    // ---- Sparkles: the trail an arrow sheds, the burst where it hits, what stays on the pointer ------------------------------

    struct Spark { public Vector2 At, Vel; public float Age, Life, Drag; public int Size; public ArrowFx Fx; }
    readonly List<Spark> _sparks = new();
    readonly Node2D _fx = new();
    readonly RandomNumberGenerator _rng = new();
    float _shed;                            // distance flown since the last sparkle
    bool _bursting;
    Vector2 _burstAt;
    float _burstAge;
    ArrowFx? _burstFx;
    const float BurstSeconds = 0.45f;
    float _lingerLeft, _lingerDrip;

    /// <summary>Sparkles alive right now, whether the burst is playing, and whether sparkles are staying on the pointer.</summary>
    public int Sparkles => _sparks.Count;
    public bool Bursting => _bursting;
    public bool Lingering => _lingerLeft > 0;

    /// <summary>The arrow is gone and bursts where its tip is: a flash and sparkles thrown outward, a little more along
    /// <paramref name="dir"/> (and a widening ring, if the kind has one). The window hides itself when the last one has faded.
    /// A kind without a burst just vanishes.</summary>
    public void Burst(Vector2 dir)
    {
        if (BurstFx is not { } fx) { if (!Lingering) Stop(); return; }
        _heldAt = null;
        _fade?.Kill();
        _pos = Tip(out _);
        Flying = false;
        _arrived = null;
        _pic.Modulate = new Color(1, 1, 1, 0);
        _bursting = true; _burstAt = _pos; _burstAge = 0; _burstFx = fx;
        for (var i = 0; i < Effects.Few(fx.Count); i++)
        {
            var a = i * Mathf.Tau / Effects.Few(fx.Count) + _rng.RandfRange(-0.15f, 0.15f);
            var v = new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * _rng.RandfRange(160f, 460f) + dir * 140f;
            _sparks.Add(new Spark { At = _pos, Vel = v, Life = _rng.RandfRange(0.35f, 0.65f), Drag = 4f, Size = _rng.RandiRange(1, 2), Fx = fx });
        }
        Wake();
        SetProcess(true);
    }

    /// <summary>A burst of these sparkles at <paramref name="at"/> (desktop pixels), with no arrow: the far end of a portal, the
    /// further bangs of a firework.</summary>
    public void BurstAt(Vector2 at, Vector2 dir, ArrowFx fx)
    {
        _heldAt = null;
        Flying = false;
        _arrived = null;
        HideNote();
        _pos = at;
        Wake();
        Put(at);
        BurstFx = fx;
        Burst(dir);
    }

    PanelContainer? _note;
    Label? _noteText;

    /// <summary>What the slip of paper says while it shows ("" = none).</summary>
    public string Note => _note is { Visible: true } ? _noteText!.Text : "";

    /// <summary>The arrow has landed and stays where it is: the slip of paper tied to it unrolls beside its tail and can be read
    /// for <paramref name="seconds"/>, then arrow and paper fade.</summary>
    public void ShowNote(string text, double seconds)
    {
        if (_note == null)
        {
            var paper = new StyleBoxFlat { BgColor = new Color("fff6dc"), BorderColor = new Color("8a6a3a"), ContentMarginLeft = 10, ContentMarginRight = 10, ContentMarginTop = 6, ContentMarginBottom = 6 };
            paper.SetBorderWidthAll(2);
            _note = new PanelContainer { MouseFilter = Control.MouseFilterEnum.Ignore };
            _note.AddThemeStyleboxOverride("panel", paper);
            _noteText = new Label { HorizontalAlignment = HorizontalAlignment.Center, AutowrapMode = TextServer.AutowrapMode.WordSmart, CustomMinimumSize = new Vector2(40, 0), MouseFilter = Control.MouseFilterEnum.Ignore };
            _noteText.AddThemeColorOverride("font_color", new Color("3a2a16"));
            _noteText.AddThemeFontSizeOverride("font_size", 15);
            _note.AddChild(_noteText);
            AddChild(_note);
        }
        _noteText!.Text = text;
        var width = Mathf.Clamp(text.Length * 9f + 24f, 60f, 190f);
        _note.Size = Vector2.Zero;
        _note.CustomMinimumSize = new Vector2(width, 0);
        _note.ResetSize();
        var size = _note.GetCombinedMinimumSize();
        var tail = _centre + _shift - _dir * (_now?.Length ?? 0f) * Scale;       // it hangs from the tail, above the shaft where there is room
        var at = tail + new Vector2(-size.X / 2f, _dir.Y > 0.3f ? 8f : -size.Y - 8f);
        _note.Position = new Vector2(Mathf.Clamp(at.X, 4f, _box - size.X - 4f), Mathf.Clamp(at.Y, 4f, _box - size.Y - 4f));
        _note.Modulate = Colors.White;
        _note.Visible = true;
        _pic.Modulate = Colors.White;
        Wake();
        _fade?.Kill();
        _fade = CreateTween();
        _fade.TweenInterval(seconds);
        _fade.TweenProperty(_pic, "modulate:a", 0f, 0.3);
        _fade.Parallel().TweenProperty(_note, "modulate:a", 0f, 0.3);
        _fade.TweenCallback(Callable.From(() => { HideNote(); Park(); }));
    }

    void HideNote() { if (_note != null) _note.Visible = false; }

    /// <summary>The arrow is gone but its sparkles stay on <paramref name="at"/> (the pointer) for a while, shed as it moves and
    /// dripping off it while it rests.</summary>
    public void Linger(double seconds, Func<Vector2> at)
    {
        if (Trail == null || seconds <= 0) return;
        _fade?.Kill();
        Flying = false;
        _arrived = null;
        _pic.Modulate = new Color(1, 1, 1, 0);
        _target = at;
        _lingerLeft = (float)seconds; _lingerDrip = 0;
        Wake();
        SetProcess(true);
    }

    /// <summary>Ages the sparkles; true while anything is still to be seen.</summary>
    bool StepFx(float dt)
    {
        for (var i = _sparks.Count - 1; i >= 0; i--)
        {
            var p = _sparks[i];
            p.Age += dt;
            if (p.Age >= p.Life) { _sparks.RemoveAt(i); continue; }
            p.Vel *= Mathf.Exp(-p.Drag * dt);
            p.Vel.Y += 90f * dt;                                     // they sink a little
            p.At += p.Vel * dt;
            _sparks[i] = p;
        }
        if (_bursting && (_burstAge += dt) >= BurstSeconds && _sparks.Count == 0) _bursting = false;
        if (_lingerLeft > 0 && Trail is { } fx)
        {
            _lingerLeft -= dt;
            var to = _target();
            var moved = to.DistanceTo(_pos);
            _pos = to;
            Put(_pos);
            _lingerDrip += dt * Effects.Few(9) + moved / Effects.Every(fx.Every);               // a few a second at rest, more when the pointer moves
            while (_lingerDrip >= 1f)
            {
                _lingerDrip -= 1f;
                var a = _rng.RandfRange(0f, Mathf.Tau);
                _sparks.Add(new Spark { At = _pos + new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * _rng.RandfRange(2f, 16f), Vel = new Vector2(_rng.RandfRange(-25f, 25f), _rng.RandfRange(0f, 40f)),
                    Life = _rng.RandfRange(0.4f, 0.8f), Drag = 1.5f, Size = _rng.RandiRange(0, 2), Fx = fx });
            }
        }
        _fx.QueueRedraw();
        return _bursting || _lingerLeft > 0 || _sparks.Count > 0;
    }

    /// <summary>The flying arrow leaves a sparkle every few pixels, beside its shaft.</summary>
    void Shed(float flown)
    {
        if (Trail is not { } fx) return;
        _shed += flown;
        var tip = Tip(out _);
        var every = Effects.Every(fx.Every);
        while (_shed >= every)
        {
            _shed -= every;
            var side = new Vector2(-_dir.Y, _dir.X);
            var at = tip - _dir * _rng.RandfRange(10f, 80f) + side * _rng.RandfRange(-12f, 12f);
            var vel = side * _rng.RandfRange(-40f, 40f) - _dir * _rng.RandfRange(0f, 60f);
            _sparks.Add(new Spark { At = at, Vel = vel, Life = _rng.RandfRange(0.25f, 0.5f), Drag = 2f, Size = _rng.RandiRange(0, 2), Fx = fx });
        }
    }

    static readonly string[] Heart1 = { "101", "111", "010" }, Heart2 = { "01010", "11111", "11111", "01110", "00100" },
        Flake2 = { "10101", "01110", "11111", "01110", "10101" }, Dot2 = { "11", "11" };

    void DrawFx()
    {
        var origin = (Vector2)Position;
        var reach = _box / 2f - 2 * Scale;
        var middle = _centre + _shift;                               // the tip's own place in the window (the window may have been slid)
        void Dot(Vector2 at, Color c, int w = 1, int h = 1)          // whole art pixels, on the art's grid
        {
            var q = (at / Scale).Floor() * Scale;
            _fx.DrawRect(new Rect2(q.X - (w / 2) * Scale, q.Y - (h / 2) * Scale, w * Scale, h * Scale), c);
        }
        void Bitmap(Vector2 at, string[] rows, Color c)
        {
            for (var y = 0; y < rows.Length; y++)
                for (var x = 0; x < rows[y].Length; x++)
                    if (rows[y][x] == '1') Dot(at + new Vector2(x - rows[y].Length / 2, y - rows.Length / 2) * Scale, c);
        }
        void Shape(string shape, Vector2 at, int size, Color arm, Color core)
        {
            if (size <= 0) { Dot(at, arm); return; }
            switch (shape)
            {
                case "heart": Bitmap(at, size == 1 ? Heart1 : Heart2, arm); if (size > 1) Dot(at + new Vector2(-1, -1) * Scale, core); return;
                case "dot": if (size == 1) Dot(at, arm); else Bitmap(at, Dot2, arm); return;
                case "flake" when size > 1: Bitmap(at, Flake2, arm); Dot(at, core); return;
            }
            var n = size * 2 + 1;                                    // a star: a plus with a bright middle
            Dot(at, arm, n, 1); Dot(at, arm, 1, n);
            Dot(at, core);
        }
        Color Tone(ArrowFx fx, int i) => fx.Tones[Math.Min(i, fx.Tones.Length - 1)];
        if (_bursting && _burstAge < BurstSeconds && _burstFx is { } b)
        {
            var c = _burstAt - origin;
            var t = _burstAge / BurstSeconds;
            if (t < 0.25f) Shape("star", c, 5 - (int)(t * 12f), Tone(b, 1), Tone(b, 0));         // the flash
            if (b.Ring)
            {
                var radius = Mathf.Lerp(12f, 84f, 1f - (1f - t) * (1f - t));
                var spin = _burstAge * 5f;
                for (var k = 0; k < 24; k++)                                                    // a ring of dashes, turning
                {
                    if (k % 3 == 2) continue;
                    var a = k * Mathf.Tau / 24f + spin;
                    Dot(c + new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * radius, new Color(Tone(b, k % 3 == 0 ? 1 : 2), 1f - t));
                }
            }
        }
        foreach (var p in _sparks)
        {
            var at = p.At - origin;
            var far = (at - middle).Length() / reach;
            if (far >= 1f) continue;
            var t = p.Age / p.Life;
            var alpha = Mathf.Min(1f, (1f - t) * 2.5f) * Mathf.Min(1f, (1f - far) * 3f);
            var size = t > 0.7f ? Math.Max(0, p.Size - 1) : p.Size;                             // it shrinks as it dies
            Shape(p.Fx.Shape, at, size, new Color(Tone(p.Fx, t < 0.3f ? 1 : (t < 0.7f ? 2 : 3)), alpha), new Color(Tone(p.Fx, 0), alpha));
        }
    }

    // ---- Flight ---------------------------------------------------------------------------------------------------------

    /// <summary>Shoots from <paramref name="from"/> (desktop pixels) at <paramref name="speed"/> px/s toward the target.</summary>
    public void Fire(Vector2 from, Func<Vector2> target, float speed, Action<Vector2> arrived,
        float commitRange = 0, float hitRadius = 0, Rect2 bounds = default, Action<Vector2>? missed = null, float turnRate = 0.8f, Vector2? heading = null)
    {
        _boomerang = false; _returning = false; _returnAge = 0; _flown = 0; _spun = 0;
        _fade?.Kill();
        _heldAt = null;
        HideNote();
        _straight = false; _falling = false;
        _sparks.Clear(); _bursting = false; _shed = 0; _lingerLeft = 0;
        _bouncesLeft = Bounces; Bounced = 0; _phase = 0;
        _commit = commitRange; _hitRadius = hitRadius; _bounds = bounds; _missed = missed; _locked = false; _turn = turnRate;
        if (commitRange > 0) { var d0 = heading ?? target() - from; _dir = d0.Length() > 0.5f ? d0.Normalized() : Vector2.Right; }
        _pos = from; _target = target; _speed = speed; _arrived = arrived;
        Flying = true;
        _age = 0; _frame = 0;
        Wake();
        Show(_art.GetValueOrDefault(Kind) ?? _art.GetValueOrDefault("plain"));
        _pic.Modulate = Colors.White;
        Place(Vector2.Right);
        SetProcess(true);
    }

    /// <summary>
    /// Shoots from <paramref name="from"/> along <paramref name="dir"/> and keeps flying, whatever is in the way, until it reaches the edge of
    /// <paramref name="bounds"/> (the monitors together): there it sticks. <paramref name="ended"/> gets the direction.
    /// <paramref name="dir"/>'s length is how far away the thing it misses is: past that it starts to drop.
    /// </summary>
    public void FireStraight(Vector2 from, Vector2 dir, float speed, Rect2 bounds, Action<Vector2> ended)
    {
        Fire(from, () => from, speed, ended);
        _straight = true;
        _dir = dir.Normalized();
        _passAfter = dir.Length();
        _bounds = bounds;
        Place(_dir);
    }

    /// <summary>
    /// The boomerang: it flies along <paramref name="dir"/> for <paramref name="outward"/> px (past what she aimed beside), then
    /// comes round in a curve toward <paramref name="home"/> (asked every frame) and arrives when it is within
    /// <paramref name="hitRadius"/> of it. If it has not found it after a few seconds it drops and sticks: <paramref name="missed"/>.
    /// </summary>
    public void FireBoomerang(Vector2 from, Vector2 dir, float outward, float speed, Func<Vector2> home, float hitRadius, Rect2 bounds,
        Action<Vector2> arrived, Action<Vector2> missed, float turnRate = 4.2f)
    {
        Fire(from, home, speed, arrived, commitRange: 1e6f, hitRadius: hitRadius, bounds: bounds, missed: missed, turnRate: turnRate, heading: dir);
        _boomerang = true;
        _passAfter = outward;
    }

    /// <summary>True once the boomerang has turned for home.</summary>
    public bool Returning => _returning;

    void Place(Vector2 dir)
    {
        var at = Tip(out var tilt);
        _pic.Rotation = Spin != 0 ? _spun : dir.Angle() + tilt;
        Put(at);
    }

    public override void _Process(double delta)
    {
        var alive = StepFx((float)Math.Clamp(delta, 0.001, 0.05));
        if (!Flying)
        {
            if (Held) { StepHeld(); return; }
            if (alive) return;
            SetProcess(false);
            if (_pic.Modulate.A <= 0f) Park();                       // only sparkles were left
            return;
        }
        var was = _pos;
        try { Fly(delta); }
        finally { if (Flying) Shed(_pos.DistanceTo(was)); }
    }

    void Fly(double delta)
    {
        if (_now is { Frames.Length: > 1 } art)
        {
            _age += delta;
            var f = (int)(_age * FrameFps) % art.Frames.Length;
            if (f != _frame) { _frame = f; _pic.Texture = art.Frames[f]; }
        }
        _spun += Spin * (float)Math.Clamp(delta, 0.001, 0.05);
        if (_boomerang)
        {
            var dt = (float)Math.Clamp(delta, 0.001, 0.05);
            var home = _target();
            if (!_returning && (_flown += _speed * dt) >= _passAfter) _returning = true;
            if (_returning && !_falling)
            {
                var diff = Mathf.AngleDifference(_dir.Angle(), (home - _pos).Angle());
                _dir = _dir.Rotated(Mathf.Clamp(diff, -_turn * dt, _turn * dt));
                if ((_returnAge += dt) > 3.5f) StartFalling();          // it never found its way: spent
            }
            Advance(dt);
            if (_returning && _pos.DistanceTo(home) <= _hitRadius) { Place(_dir); Land(_dir); return; }
            if (_falling && !_bounds.HasPoint(_pos))                    // (while it still flies it may swing out past the edge and back)
            {
                _pos = new Vector2(Mathf.Clamp(_pos.X, _bounds.Position.X, _bounds.End.X), Mathf.Clamp(_pos.Y, _bounds.Position.Y, _bounds.End.Y));
                Place(_dir);
                Flying = false; SetProcess(_sparks.Count > 0);
                var m = _missed; _missed = null; _arrived = null;
                m?.Invoke(_dir);
                return;
            }
            Place(_dir);
            return;
        }
        if (_straight)
        {
            var dt = (float)Math.Clamp(delta, 0.001, 0.05);
            Advance(dt);
            if (!_falling && (_passAfter -= _speed * dt) <= 0) StartFalling();
            if (!_bounds.HasPoint(_pos))
            {
                if (BounceBack()) { Place(_dir); return; }
                _pos = new Vector2(Mathf.Clamp(_pos.X, _bounds.Position.X, _bounds.End.X), Mathf.Clamp(_pos.Y, _bounds.Position.Y, _bounds.End.Y));
                Place(_dir);
                Land(_dir);
                return;
            }
            Place(_dir);
            return;
        }
        if (_commit > 0)
        {
            // It flies along the heading it was fired with and can only nudge it (a limited turn rate), so a pointer that moves much
            // is simply missed. Close to the target it stops steering altogether. It hits anything inside the hit zone and otherwise
            // flies on (also when it overshoots) to the edge of the monitors: there it sticks, or comes back in if it bounces.
            var t = _target();
            var d = t - _pos;
            if (!_locked && d.Length() <= _commit) _locked = true;
            if (!_locked && !_falling && d.Length() > 0.5f)
            {
                var want = d.Angle();
                var diff = Mathf.AngleDifference(_dir.Angle(), want);
                var turn = Mathf.Clamp(diff, -_turn * (float)Math.Clamp(delta, 0.001, 0.05), _turn * (float)Math.Clamp(delta, 0.001, 0.05));
                _dir = _dir.Rotated(turn);
            }
            var before = _pos;
            Advance((float)Math.Clamp(delta, 0.001, 0.05));
            if (MarkAfter > 0 && (_flown += _pos.DistanceTo(before)) >= MarkAfter)
            {
                MarkAfter = 0;
                var mark = Marked; Marked = null;
                mark?.Invoke(_pos, _dir);
            }
            if ((t - _pos).Dot(_dir) < 0) StartFalling();              // it is past the pointer: a miss, unless this very step hit
            bool hit;
            if (Wobble > 0) hit = Tip(out _).DistanceTo(t) <= _hitRadius;      // a weaving arrow hits where its tip really is
            else
            {
                var seg = _pos - before;
                var u = seg.LengthSquared() > 0 ? Mathf.Clamp((t - before).Dot(seg) / seg.LengthSquared(), 0f, 1f) : 0f;
                hit = (before + seg * u).DistanceTo(t) <= _hitRadius;
            }
            if (hit) { Place(_dir); Land(_dir); return; }
            if (_bounds.Size != Vector2.Zero && !_bounds.HasPoint(_pos))
            {
                if (BounceBack()) { Place(_dir); return; }
                _pos = new Vector2(Mathf.Clamp(_pos.X, _bounds.Position.X, _bounds.End.X), Mathf.Clamp(_pos.Y, _bounds.Position.Y, _bounds.End.Y));
                Place(_dir);
                Flying = false; SetProcess(_sparks.Count > 0);
                var m = _missed; _missed = null; _arrived = null;
                m?.Invoke(_dir);
                return;
            }
            Place(_dir);
            return;
        }
        var to = _target() - _pos;
        var step = _speed * (float)Math.Clamp(delta, 0.001, 0.05);
        var dir = to.Length() > 0.5f ? to.Normalized() : Vector2.Right;
        _dir = dir;
        if (to.Length() <= step) { _pos = _target(); Place(dir); Land(dir); return; }
        _pos += dir * step;
        Place(dir);
    }

    void Land(Vector2 dir)
    {
        _pos = Tip(out _);
        Flying = false;
        SetProcess(_sparks.Count > 0);                               // the trail still fades; Burst and Linger switch it on again
        var cb = _arrived;
        _arrived = null;
        cb?.Invoke(dir);
    }

    /// <summary>The arrow stays where it is for a moment, then fades.</summary>
    public void FadeOut(double after = 0.5)
    {
        _heldAt = null;
        _fade?.Kill();
        _fade = CreateTween();
        _fade.TweenInterval(after);
        _fade.TweenProperty(_pic, "modulate:a", 0f, 0.25);
        _fade.TweenCallback(Callable.From(Park));
    }

    /// <summary>Gone at once (she was interrupted).</summary>
    public void Stop()
    {
        _fade?.Kill();
        _heldAt = null;
        HideNote();
        Flying = false;
        _arrived = null;
        _sparks.Clear(); _bursting = false; _lingerLeft = 0;
        _fx.QueueRedraw();
        SetProcess(false);
        Park();
    }
}
