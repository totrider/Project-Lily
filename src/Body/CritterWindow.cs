using System;
using System.Collections.Generic;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// A small animal about on her screen: it flies in, lands, pecks, runs along the ground with something in its beak and flies off.
/// Only how it moves and looks; why is the caller's (the hoard thief, Brain.Thief.cs; a seagull later: other pictures,
/// critter_&lt;kind&gt;_&lt;stand|peck|fly1|fly2|fly3&gt;_00.png, facing left). One wide window along the ground under the rules of
/// <see cref="OverlayWindow"/>, of which only a box around the animal is let through, so only that catches clicks. The box is a good
/// deal bigger than the animal (<see cref="CatchBox"/>): it is quick and small, and a near miss must not land on what is behind it. It moves from
/// the moment it is called; it is seen once the window has settled.
/// </summary>
public partial class CritterWindow : OverlayWindow
{
    protected override bool CatchesClicks => true;
    public enum Doing { Away, Arriving, Pecking, Waiting, Running, Leaving, Swooping, Hopping }

    readonly Painter _painter = new() { TextureFilter = CanvasItem.TextureFilterEnum.Nearest, Visible = false };
    static readonly string[] Poses = { "stand", "peck", "fly1", "fly2", "fly3" };
    static readonly string[] Flap = { "fly1", "fly2", "fly3", "fly2" };      // up, level, down, level
    const float FlapSteps = 16;                 // a second
    static Godot.Collections.Dictionary? _beaks;
    readonly Dictionary<string, Texture2D> _pictures = new();
    string _kind = "", _pose = "stand";
    Vector2 _pos, _from, _to;                   // the feet, desktop px
    float _t, _seconds, _ground, _runSpeed;
    Vector2 _lootAt, _lootVel;
    float _lootAge = -1;
    Func<Vector2>? _aim;                        // where a swoop is heading, asked afresh: she may be walking
    bool _onFoot;                               // it does not fly: it comes, leaps and goes along the ground
    bool _hovers;                                // it stays on the wing where it was sent instead of landing

    public Doing Now { get; private set; } = Doing.Away;
    public Vector2 Feet => _pos;

    /// <summary>How far beside the animal a click still counts as one on it, in art pixels.</summary>
    const float CatchMargin = 24;
    /// <summary>How far under its feet: less, on the ground the taskbar is there.</summary>
    const float CatchBelow = 10, CatchBelowInAir = 26;
    /// <summary>Where it was this long ago still counts: the hand is aimed at where the eye saw it.</summary>
    const float CatchTrail = 0.25f;
    /// <summary>Where it was hit stays covered this long, for the second click of a flurry.</summary>
    const float CatchAfterHit = 0.6f;

    readonly Queue<(float Age, Rect2 Box)> _trail = new();
    float _clock, _hitAt = -10;
    Rect2 _hitBox;

    /// <summary>What catches clicks for the animal now (desktop px).</summary>
    public Rect2 CatchBox { get; private set; }
    public bool Carrying => _painter.Loot != null && _lootAge < 0;
    public event Action? Swooped, Landed, Reached, Gone, Clicked;

    static float Art => BodySprite.ArtScale;

    public CritterWindow()
    {
        _painter.Over = DrawSparks;
        AddChild(_painter);
        SetProcess(false);
    }

    /// <summary>The tip of its bill in a pose: art px from its feet, x forward (assets/data/critters.json, written with the pictures).</summary>
    public static Vector2 BeakOf(string kind, string pose)
    {
        _beaks ??= Json.ParseString(FileAccess.GetFileAsString("res://assets/data/critters.json")) is { VariantType: Variant.Type.Dictionary } all
            ? all.AsGodotDictionary()["beak"].AsGodotDictionary() : new();
        if (!_beaks.TryGetValue(kind, out var poses) || !poses.AsGodotDictionary().TryGetValue(pose, out var at)) return new Vector2(12, -12);
        var p = at.AsGodotArray();
        return new Vector2(-(float)p[0].AsDouble(), (float)p[1].AsDouble());
    }

    /// <summary>It flies in from <paramref name="from"/> and lands at (<paramref name="x"/>, <paramref name="ground"/>); the room is <paramref name="room"/>.</summary>
    public bool Enter(string kind, Rect2I room, Vector2 from, float x, float ground, bool hovers = false, bool onFoot = false)
    {
        _hovers = hovers;
        _onFoot = onFoot;
        _pictures.Clear();
        foreach (var pose in Poses)
        {
            if (BodySprite.CritterPicture(kind, pose) is not { } picture) return false;
            _pictures[pose] = picture;
        }
        (_kind, _pose) = (kind, Flap[0]);
        var generation = Restart();
        Hold();
        _painter.Visible = false;
        _painter.Loot = null;
        _lootAge = -1;
        var high = (int)(130 * Art);
        var box = Fit(new Rect2I(room.Position.X, (int)ground - high, room.Size.X, high + (int)((hovers ? CatchBelowInAir : CatchBelow) * Art)));
        Position = box.Position;
        Size = box.Size;
        _ground = ground;
        _pos = from;
        _trail.Clear();
        _hitAt = -10;
        BeginShine(kind);
        Go(Doing.Arriving, new Vector2(x, ground), 1.6f);
        SetProcess(true);
        Reveal(generation);
        return true;
    }

    /// <summary>
    /// As <see cref="Enter"/>, but it does not come down: it flies at where <paramref name="aim"/> says (desktop px, its feet),
    /// following it, and says <see cref="Swooped"/> there; the caller sends it on.
    /// </summary>
    public bool Swoop(string kind, Rect2I room, Vector2 from, Func<Vector2> aim, float ground, bool onFoot = false)
    {
        if (!Enter(kind, room, from, aim().X, ground, onFoot: onFoot)) return false;
        _aim = aim;
        Go(Doing.Swooping, aim(), 1.7f);
        return true;
    }

    /// <summary>A short flight over an arc, to land on the ground at <paramref name="x"/> (<see cref="Landed"/>).</summary>
    public void Hop(float x)
    {
        if (Now != Doing.Away) Go(Doing.Hopping, new Vector2(x, _ground), _onFoot ? 0.6f : 0.9f);
    }

    public void Peck() { if (Now != Doing.Away) Now = Doing.Pecking; }
    public void Carry(Texture2D loot) { _painter.Loot = loot; _lootAge = -1; }

    /// <summary>Hops along the ground to <paramref name="x"/> at <paramref name="speed"/> px/s.</summary>
    public void Run(float x, float speed)
    {
        if (Now == Doing.Away) return;
        (_to, _runSpeed, Now) = (new Vector2(x, _ground), speed, Doing.Running);
    }

    /// <summary>It lets go of what it carries, which falls to the ground and fades.</summary>
    public void Drop()
    {
        if (!Carrying) return;
        _lootAt = Beak();
        _lootVel = new Vector2(0, -220);
        _lootAge = 0;
    }

    /// <summary>Away over the edge it is facing, climbing.</summary>
    public void FlyOff()
    {
        if (Now is Doing.Away or Doing.Leaving) return;
        var side = _painter.FacingRight ? 1 : -1;
        if (_onFoot)                                                    // off the edge it is facing, as fast as it can
        {
            var edge = side > 0 ? Position.X + Size.X + 40 * Art : Position.X - 40 * Art;
            Go(Doing.Leaving, new Vector2(edge, _ground), Math.Max(0.3f, Math.Abs(edge - _pos.X) / 1000));
            return;
        }
        Go(Doing.Leaving, _pos + new Vector2(side * 320, -120 * Art), 1.1f);
    }

    /// <summary>It has flown into something: back the way it came.</summary>
    public void Recoil()
    {
        if (Now is Doing.Away or Doing.Leaving) return;
        _painter.FacingRight = !_painter.FacingRight;
        FlyOff();
    }

    public void PutAway()
    {
        Cancel();
        Now = Doing.Away;
        SetProcess(false);
        Hold();
        _painter.Visible = false;
        _painter.Loot = null;
        Size = IdleSize;
    }

    void Go(Doing what, Vector2 to, float seconds)
    {
        (Now, _from, _to, _t, _seconds) = (what, _pos, to, 0, seconds);
        _painter.FacingRight = to.X > _pos.X;
    }

    /// <summary>Where the middle of what it carries is: held at the tip of its bill, hanging a little.</summary>
    Vector2 Beak()
    {
        var tip = BeakOf(_kind, _pose) + new Vector2(5, 4);
        tip.Y = Math.Min(tip.Y, -8);                       // head down, it rests on the ground
        return _pos + new Vector2((_painter.FacingRight ? 1 : -1) * tip.X, tip.Y) * Art;
    }

    async void Reveal(int generation)
    {
        if (!await Settle(generation)) return;
        _painter.Visible = true;
        MousePassthrough = false;
    }

    public override void _Process(double delta)
    {
        if (Now == Doing.Away) { SetProcess(false); return; }
        var dt = (float)Math.Clamp(delta, 0.001, 0.1);
        _t += dt;
        _clock += dt;
        var flap = Flap[(int)(_t * FlapSteps) % Flap.Length];
        var pose = Now == Doing.Pecking && (int)(_t * 4) % 2 == 0 ? "peck" : "stand";
        var lift = 0f;
        if (_hovers && Now == Doing.Waiting)
        {
            pose = flap;
            lift = Mathf.Sin(_t * 6) * 3 * Art;
        }
        switch (Now)
        {
            case Doing.Arriving or Doing.Leaving:
            {
                var f = Math.Min(1, _t / _seconds);
                _pos = _from.Lerp(_to, Now == Doing.Arriving ? Mathf.Sin(f * Mathf.Pi / 2) : _onFoot ? f : f * f);
                if (_onFoot) lift = Bound();
                pose = flap;
                if (f >= 1)
                {
                    if (Now == Doing.Leaving) { PutAway(); Gone?.Invoke(); return; }
                    Now = Doing.Waiting;
                    _t = 0;
                    Landed?.Invoke();
                }
                break;
            }
            case Doing.Swooping:
            {
                var f = Math.Min(1, _t / _seconds);
                _to = _aim?.Invoke() ?? _to;
                _painter.FacingRight = _to.X > _from.X;
                // it dips to what it is after without braking: it snatches in passing
                _pos = new Vector2(Mathf.Lerp(_from.X, _to.X, f), Mathf.Lerp(_from.Y, _to.Y, _onFoot ? Mathf.SmoothStep(0.75f, 1f, f) : Mathf.Sin(f * Mathf.Pi / 2)));
                if (_onFoot && f < 0.75f) lift = Bound();                       // bounding along, then one leap at what it wants
                pose = flap;
                if (f >= 1) { Now = Doing.Waiting; Swooped?.Invoke(); }
                break;
            }
            case Doing.Hopping:
            {
                var f = Math.Min(1, _t / _seconds);
                _pos = _from.Lerp(_to, f) - new Vector2(0, Mathf.Sin(f * Mathf.Pi) * (_onFoot ? 22 : 45) * Art);
                pose = flap;
                if (f >= 1) { _pos = _to; Now = Doing.Waiting; Landed?.Invoke(); }
                break;
            }
            case Doing.Running:
            {
                var dx = _to.X - _pos.X;
                _painter.FacingRight = dx > 0;
                _pos.X += Math.Sign(dx) * Math.Min(Math.Abs(dx), _runSpeed * dt);
                lift = Bound();
                if (_onFoot || lift > 3 * Art) pose = flap;
                if (Math.Abs(_to.X - _pos.X) < 1) { Now = Doing.Waiting; Reached?.Invoke(); }
                break;
            }
        }
        if (Now == Doing.Away) return;
        if (_lootAge >= 0)
        {
            _lootAge += dt;
            _lootVel.Y += 1400 * dt;
            _lootAt += _lootVel * dt;
            _lootAt.Y = Math.Min(_lootAt.Y, _ground - 8 * Art);
            if (_lootAge > 0.9f) { _painter.Loot = null; _lootAge = -1; }
        }
        var origin = (Vector2)Position;
        _pose = pose;
        _painter.Critter = _pictures[pose];
        ShineStep(dt);
        _painter.At = _pos - new Vector2(0, lift) - origin;
        _painter.LootAt = (_lootAge >= 0 ? _lootAt : Beak() - new Vector2(0, lift)) - origin;
        _painter.QueueRedraw();
        Region();
    }

    /// <summary>How high a hop along the ground has it now.</summary>
    float Bound() => Math.Abs(Mathf.Sin(_t * 11)) * 7 * Art;

    /// <summary>Only the animal, what it drops and the room around them that counts as a hit are let through.</summary>
    void Region()
    {
        var below = _hovers ? CatchBelowInAir : CatchBelow;
        var box = new Rect2(_painter.At - new Vector2(18 + CatchMargin, 30 + CatchMargin) * Art,
            new Vector2(36 + 2 * CatchMargin, 30 + CatchMargin + below) * Art);
        _trail.Enqueue((_clock, box));
        while (_trail.Peek().Age < _clock - CatchTrail) _trail.Dequeue();
        foreach (var (_, was) in _trail) box = box.Merge(was);
        if (_clock - _hitAt < CatchAfterHit) box = box.Merge(_hitBox);
        if (_painter.Loot != null) box = box.Merge(new Rect2(_painter.LootAt - new Vector2(16, 16) * Art, new Vector2(32, 32) * Art));
        foreach (var spark in _sparks) box = box.Merge(new Rect2(spark.At - Position - new Vector2(4, 4) * Art, new Vector2(8, 8) * Art));
        CatchBox = new Rect2(box.Position + Position, box.Size);
        if (_painter.Visible) DisplayServer.WindowSetMousePassthrough(new[] { box.Position, new Vector2(box.End.X, box.Position.Y), box.End, new Vector2(box.Position.X, box.End.Y) }, GetWindowId());
    }

    public override void _Input(InputEvent e)
    {
        if (e is InputEventMouseButton { ButtonIndex: MouseButton.Left, Pressed: true }) Click();
    }

    /// <summary>One click on it (the mouse, or a test).</summary>
    public void Click()
    {
        if (Now is Doing.Away or Doing.Leaving) return;
        (_hitAt, _hitBox) = (_clock, new Rect2(CatchBox.Position - Position, CatchBox.Size));
        Clicked?.Invoke();
    }

    sealed partial class Painter : Node2D
    {
        public Texture2D? Critter, Loot, Sheen;
        public int SheenCell;
        public Action<CanvasItem>? Over;
        public Vector2 At, LootAt;
        public bool FacingRight;

        public override void _Draw()
        {
            if (Critter == null) return;
            var s = Art;
            DrawSetTransform(At.Round(), 0, new Vector2(FacingRight ? -s : s, s));
            var corner = new Vector2(-Critter.GetWidth() / 2f, -Critter.GetHeight()).Round();
            var size = Critter.GetSize();
            if (Sheen != null) DrawTextureRectRegion(Sheen, new Rect2(corner, size), new Rect2(new Vector2(SheenCell * size.X, 0), size));
            else DrawTexture(Critter, corner);
            DrawLoot(s);
            DrawSetTransform(Vector2.Zero);
            Over?.Invoke(this);
        }

        void DrawLoot(float s)
        {
            if (Loot == null) return;
            // what it carries is shown small, whatever its own size
            var fit = Math.Min(1f, 16f / Math.Max(Loot.GetWidth(), Loot.GetHeight())) * s;
            DrawSetTransform(LootAt.Round(), 0, new Vector2(fit, fit));
            DrawTexture(Loot, -Loot.GetSize() / 2f);
        }
    }
}
