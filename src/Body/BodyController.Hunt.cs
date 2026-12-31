using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Body;

// The hunting trap: she props her crate up on a stick with some bait under it, hurries off with the end of the string, and a bush
// pops up for her to hide behind. A shadow comes for the bait. She pulls, the crate comes down and shakes and shuffles about until
// she sits on it; under it is only ever something for the larder, never an animal. Who comes, what it leaves and what she says is
// the caller's (Brain.Hunt.cs): this file is the moves. Until the crate is down she can be picked up as ever; the trap then stands
// and waits for her. From there on it is a scene.
public partial class BodyController
{
    /// <summary>
    /// How a shadow goes about: <see cref="Speed"/> art px a second, <see cref="Stops"/> on the way in, each <see cref="Pause"/>
    /// seconds; <see cref="Hop"/> = how high it bounces, <see cref="Step"/> = art px per step; <see cref="Heavy"/> = the ground
    /// shakes; <see cref="LooksBack"/> at its stops; <see cref="Sniff"/> seconds before it goes in; <see cref="Jolt"/> = how hard it fights.
    /// </summary>
    public sealed record HuntShadow(string Id, IReadOnlyList<Texture2D> Steps, float Speed, (int Min, int Max) Stops, (double Min, double Max) Pause,
        float Hop, float Step, bool Heavy, bool LooksBack, double Sniff, float Jolt);

    public enum HuntEnd { Caught, Stolen, Boot }

    /// <summary>
    /// One go with the trap. <see cref="Moment"/>: "set", "hide", "wait", "seen", "sniff", "shut", "sit", "ride", "open", "stolen", "done" as they
    /// come. <see cref="Taken"/> = the bait is gone; <see cref="Locked"/> = the crate is down (what is under it is hers from now on);
    /// <see cref="Helped"/> = the user held the crate (the how-many-eth time); <see cref="Loot"/> = the pictures of what is under it, asked for when
    /// it opens; <see cref="Shown"/>(n) as she holds one up: returns how long.
    /// </summary>
    public sealed record HuntPlan(Texture2D Bait, HuntShadow Shadow, HuntEnd End, double Wait, double Fight, bool Ride, Action<string> Moment, Action Taken,
        Action Locked, Action<int> Helped, Func<IReadOnlyList<Texture2D>> Loot, Func<int, double> Shown, Action<bool>? Ended = null);

    enum HuntPhase { None, Setting, Set, Shut }

    HuntPlan? _hunt;
    HuntPhase _huntPhase;
    bool _hunting, _huntPose;
    Tween? _crateTween, _shadowTween;
    Vector2 _huntFoot;                          // the middle of the crate on the ground (desktop px)
    int _huntDir;                               // the bush is on this side of it
    double _fightLeft, _lastHunt = -1e9;
    int _huntHelp;
    Action? _huntResume;
    double _huntLeftAt;

    public HuntWindow? Snare { get; private set; }
    public bool Hunting => _hunting;
    /// <summary>The trap stands somewhere without her: she was called away and comes back to it.</summary>
    public bool TrapWaits => !_hunting && _huntResume != null && Snare is { InUse: true };
    /// <summary>The crate is down and something is in it.</summary>
    public bool CrateShut => _huntPhase == HuntPhase.Shut;
    public bool HiddenInBush => _hunting && _sprite.Sunk > 0;
    /// <summary>How far down she is behind it (px).</summary>
    public float DuckedBy => _sprite.Sunk;
    public bool SittingOnCrate { get; private set; }
    public double HuntChance { get; set; } = 0.03;
    public double HuntCooldown { get; set; } = 1500;
    public Func<bool>? HuntOnWander { get; set; }
    /// <summary>Playback speed (1 = as designed; the self-test speeds it up).</summary>
    public float HuntSpeed { get; set; } = 1f;
    /// <summary>A trap she does not come back to is packed up after this many seconds.</summary>
    public const double TrapWaitsFor = 240;

    public void UseSnare(HuntWindow snare)
    {
        Snare = snare;
        snare.Clicked += () => HoldCrate();
        snare.Revealed += RaiseSnare;
    }

    void RaiseSnare()
    {
        if (Snare is { } w) _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, w.GetWindowId()));
    }

    // art px from the middle of the crate, away from the side the shadow comes from
    const float BushAt = 75, BushHalf = 31, BesideCrate = 48, CrateTop = 25, SignAt = -33, SignHalf = 10, ShadowFrom = -170, ShadowLeast = -88;
    static readonly Vector2 CratePivot = new(21, 60);
    const int CrateSet = 3;                     // the tilt it stands at on its stick (hunt_crate_NN)

    bool HuntOnPause() => HuntOnWander != null && State == BodyState.Ground && Time.GetTicksMsec() / 1000.0 - _lastHunt >= HuntCooldown
        && GD.Randf() < HuntChance && HuntOnWander();

    /// <summary>Where the trap can stand on her screen, nearest to her: room for it all, and out of the front window's middle.</summary>
    (float X, int Dir)? HuntSpot()
    {
        var room = UsableRect();
        var art = BodySprite.ArtScale;
        var clear = HuntKeepOut();
        (float X, int Dir)? best = null;
        for (var x = room.Position.X + 40 * art; x < room.End.X - 40 * art; x += 16)
            foreach (var dir in new[] { -1, 1 })
            {
                float a = x + dir * (SignAt - SignHalf) * art, b = x + dir * (BushAt + BushHalf + 2) * art;
                var (from, to) = (Math.Min(a, b), Math.Max(a, b));
                var her = x + dir * BushAt * art;
                var inlet = x + dir * ShadowLeast * art;
                if (from < room.Position.X || to > room.End.X || inlet < room.Position.X || inlet > room.End.X
                    || her - _win.Size.X / 2f < room.Position.X || her + _win.Size.X / 2f > room.End.X
                    || clear is { } span && to > span.From && from < span.To) continue;
                if (best is not { } was || Math.Abs(x - CentreX) < Math.Abs(was.X - CentreX)) best = (x, dir);
            }
        return best;
    }

    /// <summary>The middle of the front window, where the user types (without the room she herself keeps from it: the trap stands still).</summary>
    (int From, int To)? HuntKeepOut() => KeepClearSpan() is { } span ? (span.From + 40, span.To - 40) : null;

    /// <summary>Where the shadow comes out of nothing: from further off when nobody types there.</summary>
    float ShadowStart()
    {
        var room = UsableRect();
        var art = BodySprite.ArtScale;
        var far = _huntFoot.X + _huntDir * ShadowFrom * art;
        var near = _huntFoot.X + _huntDir * ShadowLeast * art;
        if (HuntKeepOut() is { } span && Math.Max(far, near) > span.From && Math.Min(far, near) < span.To) far = near;
        return Math.Clamp(far, room.Position.X, room.End.X);
    }

    static Texture2D? HuntPart(string name) => BodySprite.Part($"hunt_{name}.png");

    /// <summary>She sets her trap. False if she cannot now, there is no room, or it stands already.</summary>
    public bool Hunt(HuntPlan plan)
    {
        if (!IdleOnGround || _digging || _chaseActive || _leapActive || _tumbleActive || _walking || _turning || _sit != null || Snare is not { InUse: false } snare
            || Plot is { InUse: true } || FullscreenInFront() || _sprite.Swinger is not { Loaded: true } swinger || !_sprite.HasAnimation("swingbody_side")
            || Enumerable.Range(0, 6).Any(i => HuntPart($"crate_{i:00}") == null) || HuntPart("set_00") == null || HuntPart("bush_00") == null || HuntPart("sign_00") == null
            || plan.Shadow.Steps.Count < 2 || HuntSpot() is not { } spot) return false;
        var art = BodySprite.ArtScale;
        StopTween();
        _wander.Stop();
        _hunting = true;
        _hunt = plan;
        _huntPhase = HuntPhase.Setting;
        _huntResume = null;
        _lastHunt = Time.GetTicksMsec() / 1000.0;
        _huntHelp = 0;
        _huntDir = spot.Dir;
        _huntFoot = new Vector2(spot.X, GroundY() + BodySprite.FeetY);
        var toward = _huntDir < 0;                      // which way she faces to look at the trap: right, if the bush is on its left
        var room = UsableRect();
        bool Live() => _hunting && _hunt == plan;

        HuntWalk(spot.X + _huntDir * BesideCrate * art, 1.2f, () => Turn(toward, false, Put));

        void Put()
        {
            if (!Live()) return;
            _huntPose = true;
            FacingRight = toward;
            _sprite.Face(toward);
            _sprite.Play(SwingBody(toward));
            swinger.HoldNothing();
            SwingRig.Pose Arm(int frame, Vector2 from) => new(frame, swinger.Shoulder(frame) + from, 0f, -5f);
            var (up, down) = (Arm(0, ArmDown), Arm(2, new Vector2(-17, 12)));
            _sprite.ShowSwing(up);
            var far = Math.Clamp(_huntFoot.X + _huntDir * ShadowFrom * art, room.Position.X, room.End.X);
            var near = _huntFoot.X + _huntDir * (BushAt + 60) * art;
            var (left, right) = ((int)(Math.Min(far, near) - 34 * art), (int)(Math.Max(far, near) + 34 * art));
            var top = (int)_huntFoot.Y - PullHeight;
            snare.Begin(new Rect2I(left, top, right - left, (int)_huntFoot.Y + (int)(4 * art) - top));
            var speed = Math.Max(0.1f, HuntSpeed);
            void Bend(SwingRig.Pose a, SwingRig.Pose b, double s) => _tween!.TweenMethod(Callable.From<float>(f => { if (Live()) _sprite.ShowSwing(SwingRig.Blend(a, b, f)); }), 0f, 1f, s / speed);
            void Then(Action act) => _tween!.TweenCallback(Callable.From(() => { if (Live()) act(); }));
            void Grow(HuntWindow.Thing t, double s) => _tween!.TweenMethod(Callable.From<float>(f =>
            {
                if (!Live()) return;
                t.Scale = Vector2.One * Math.Max(0.05f, f + 0.25f * Mathf.Sin(f * Mathf.Pi));
                snare.Redraw();
            }), 0f, 1f, s / speed);
            var hand = (Vector2)_win.Position + new Vector2(_win.Size.X / 2f - _huntDir * 20 * art, BodySprite.FeetY - 26 * art);
            var under = _huntFoot + new Vector2(-_huntDir * 12, -1) * art;

            _tween = CreateTween();
            _tween.TweenInterval(0.35 / speed);
            Bend(up, down, 0.3);
            Then(() => { Show(snare.Crate, HuntPart("crate_00"), _huntFoot, CratePivot); snare.Puff(_huntFoot, "dust", 8); });
            Grow(snare.Crate, 0.3);
            _tween.TweenInterval(0.35 / speed);
            for (var tilt = 1; tilt <= CrateSet; tilt++)
            {
                var n = tilt;
                Then(() => { snare.Crate.Picture = HuntPart($"crate_{n:00}"); snare.Redraw(); });
                _tween.TweenInterval(0.09 / speed);
            }
            Then(() => { snare.Crate.Picture = HuntPart("set_00"); snare.Redraw(); });
            _tween.TweenInterval(0.4 / speed);
            Then(() => Show(snare.Bait, plan.Bait, hand));
            _tween.TweenMethod(Callable.From<float>(f =>
            {
                if (!Live()) return;
                snare.Bait.Foot = hand.Lerp(under, f) - new Vector2(0, 12 * art * Mathf.Sin(f * Mathf.Pi));
                snare.Bait.Scale = Vector2.One * (0.4f + 0.3f * f);
                snare.Redraw();
            }), 0f, 1f, 0.35 / speed);
            Bend(down, up, 0.3);
            Then(() => { Show(snare.Sign, HuntPart("sign_00"), _huntFoot + new Vector2(_huntDir * SignAt * art, 0)); snare.Sign.Mirrored = false; });
            Grow(snare.Sign, 0.25);
            Then(() => plan.Moment("set"));
            _tween.TweenInterval(1.6 / speed);
            Then(() =>
            {
                _huntPhase = HuntPhase.Set;
                _huntPose = false;
                Turn(toward, true, () => { if (Live()) Hide(plan); });
            });
        }
        return true;
    }

    void Show(HuntWindow.Thing thing, Texture2D? picture, Vector2 foot, Vector2? pivot = null)
    {
        (thing.Picture, thing.Foot, thing.Pivot, thing.Scale, thing.Alpha, thing.Mirrored) = (picture, foot, pivot, Vector2.One, 1f, _huntDir < 0);
        Snare?.Redraw();
    }

    void HuntWalk(float centre, float pace, Action then)
    {
        var plan = _hunt;
        var room = UsableRect();
        var most = Math.Max(room.Position.X, room.End.X - _win.Size.X);
        var to = Math.Clamp((int)centre - _win.Size.X / 2, room.Position.X, most);
        void There(int waits)
        {
            if (!_hunting || _hunt != plan || State != BodyState.Ground) return;
            _wander.Stop();
            if (_turning && waits > 0) { GetTree().CreateTimer(0.1).Timeout += () => There(waits - 1); return; }
            then();
        }
        if (Math.Abs(to - _win.Position.X) < 8) { There(20); return; }
        WalkWithTurn(to > _win.Position.X, _win.Position.X, to, room.Position.X, most, x =>
        {
            if (State != BodyState.Ground) return;
            _win.Position = new Vector2I(x, _win.Position.Y);
            if (_huntPhase == HuntPhase.Set) HoldCord(new Vector2(CentreX, _huntFoot.Y - 30 * BodySprite.ArtScale));
        }, () => There(20), speed: pace);
    }

    void HoldCord(Vector2 end)
    {
        if (Snare is not { InUse: true } snare) return;
        snare.Cord = (_huntFoot + new Vector2(_huntDir * 32, -0.5f) * BodySprite.ArtScale, end);
        snare.Redraw();
    }

    // ---- behind the bush --------------------------------------------------------------------------

    static float DuckBy => BodySprite.Headroom - 38 * BodySprite.ArtScale;       // the top of her head is then under the bush's
    static float PeekBy => DuckBy - 27 * BodySprite.ArtScale;                    // and here her eyes are over it

    void Hide(HuntPlan plan)
    {
        var art = BodySprite.ArtScale;
        var snare = Snare!;
        var speed = Math.Max(0.1f, HuntSpeed);
        var toward = _huntDir < 0;
        bool Live() => _hunting && _hunt == plan;
        plan.Moment("hide");
        HuntWalk(_huntFoot.X + _huntDir * BushAt * art, 2.2f, () =>
        {
            RaiseSnare();
            var foot = new Vector2(_huntFoot.X + _huntDir * BushAt * art, _huntFoot.Y);
            Show(snare.Bush, HuntPart("bush_00"), foot);
            HoldCord(foot + new Vector2(-_huntDir * 24 * art, -4 * art));
            snare.Puff(foot - new Vector2(0, 20 * art), "leaves", 16, 26);
            _tween?.Kill();
            _tween = CreateTween();
            _tween.TweenMethod(Callable.From<float>(f =>
            {
                if (!Live()) return;
                snare.Bush.Scale = new Vector2(0.7f + 0.3f * f, Math.Max(0.05f, f + 0.35f * Mathf.Sin(f * Mathf.Pi)));
                snare.Redraw();
            }), 0f, 1f, 0.35 / speed);
            _tween.TweenInterval(0.5 / speed);
            _tween.TweenCallback(Callable.From(() => Turn(toward, false, Duck)));
        });

        void Duck()
        {
            if (!Live()) return;
            _huntPose = true;
            FacingRight = toward;
            _sprite.Face(toward);
            _sprite.Play(SwingBody(toward));
            var swinger = _sprite.Swinger!;
            swinger.HoldNothing();
            _sprite.ShowSwing(new SwingRig.Pose(0, swinger.Shoulder(0) + ArmDown, 0f, -5f));
            var bob = plan.Wait / 3;
            _tween = CreateTween();
            Sink(0, DuckBy, 0.35);
            // she cannot help looking
            for (var peek = 0; peek < 2; peek++)
            {
                _tween.TweenInterval(bob * 0.6 / speed);
                var first = peek == 0;
                _tween.TweenCallback(Callable.From(() => { if (Live() && first) plan.Moment("wait"); Rustle(); }));
                Sink(DuckBy, PeekBy, 0.3);
                _tween.TweenInterval(bob * 0.4 / speed);
                Sink(PeekBy, DuckBy, 0.2);
            }
            _tween.TweenInterval(bob * 0.4 / speed);
            _tween.TweenCallback(Callable.From(() => { if (Live()) Come(plan); }));
        }

        void Sink(float from, float to, double seconds) => _tween!.TweenMethod(Callable.From<float>(f => { if (Live()) _sprite.SinkBehind(Mathf.Lerp(from, to, f)); }), 0f, 1f, seconds / speed);
    }

    void Rustle()
    {
        if (!_hunting || Snare is not { InUse: true } snare) return;
        snare.Bush.Picture = HuntPart(snare.Bush.Picture == HuntPart("bush_00") ? "bush_01" : "bush_00");
        snare.Puff(snare.Bush.Foot - new Vector2(0, 34 * BodySprite.ArtScale), "leaves", 3, 16);
        snare.Redraw();
    }

    // ---- the shadow -------------------------------------------------------------------------------

    void Come(HuntPlan plan)
    {
        var art = BodySprite.ArtScale;
        var snare = Snare!;
        var speed = Math.Max(0.1f, HuntSpeed);
        var who = plan.Shadow;
        var size = who.Steps[0].GetSize();
        var start = ShadowStart();
        var rim = _huntFoot.X - _huntDir * (size.X / 2f + 12) * art;                // its nose at the bait
        var inside = _huntFoot.X - _huntDir * 2 * art;
        bool Live() => _hunting && _hunt == plan;
        Show(snare.Shadow, who.Steps[0], new Vector2(start, _huntFoot.Y));
        snare.Shadow.Alpha = 0;
        plan.Moment("seen");
        _tween?.Kill();
        _tween = CreateTween();
        _tween.TweenMethod(Callable.From<float>(f => { if (Live()) _sprite.SinkBehind(Mathf.Lerp(DuckBy, PeekBy, f)); }), 0f, 1f, 0.4 / speed);

        var loot = false;                               // it has the bait in its mouth

        void Leg(float from, float to, float pace)
        {
            var steps = Math.Max(1, Math.Abs(to - from) / art / who.Step);
            var last = -1;
            _shadowTween!.TweenMethod(Callable.From<float>(f =>
            {
                if (!Live()) return;
                var at = f * steps;
                if ((int)at != last)
                {
                    last = (int)at;
                    snare.Shadow.Picture = who.Steps[last % who.Steps.Count];
                    if (who.Heavy) { snare.Puff(new Vector2(Mathf.Lerp(from, to, f), _huntFoot.Y), "dust", 3, 14); if (snare.Bush.Picture != null) Rustle(); }
                }
                snare.Shadow.Mirrored = to < from;
                snare.Shadow.Foot = new Vector2(Mathf.Lerp(from, to, f), _huntFoot.Y - Mathf.Abs(Mathf.Sin(at * Mathf.Pi)) * who.Hop * art);
                var seen = Math.Abs(snare.Shadow.Foot.X - start) / (34 * art);
                snare.Shadow.Alpha = Math.Min(0.94f, seen);
                if (loot)
                {
                    snare.Bait.Foot = snare.Shadow.Foot + new Vector2(-_huntDir * size.X / 2f, -size.Y * 0.35f) * art;
                    snare.Bait.Alpha = snare.Shadow.Alpha;
                }
                snare.Redraw();
            }), 0f, 1f, Math.Max(0.05, Math.Abs(to - from) / art / (who.Speed * pace)) / speed);
        }
        void Then(Action act) => _shadowTween!.TweenCallback(Callable.From(() => { if (Live()) act(); }));

        _shadowTween?.Kill();
        _shadowTween = CreateTween();
        var stops = GD.RandRange(who.Stops.Min, who.Stops.Max);
        var x = start;
        for (var i = 1; i <= stops; i++)
        {
            var to = Mathf.Lerp(start, rim, (i - 0.2f + (float)GD.RandRange(-0.15, 0.15)) / (stops + 1));
            Leg(x, to, 1f);
            x = to;
            var wait = GD.RandRange(who.Pause.Min, who.Pause.Max);
            if (who.LooksBack)
            {
                _shadowTween.TweenInterval(wait / 3 / speed);
                Then(() => { snare.Shadow.Mirrored = !snare.Shadow.Mirrored; snare.Redraw(); });
                _shadowTween.TweenInterval(wait / 3 / speed);
                Then(() => { snare.Shadow.Mirrored = !snare.Shadow.Mirrored; snare.Redraw(); });
                _shadowTween.TweenInterval(wait / 3 / speed);
            }
            else _shadowTween.TweenInterval(wait / speed);
        }
        Leg(x, rim, 1f);
        Then(() => plan.Moment("sniff"));
        // it sniffs: down and up
        for (var i = 0; i < 2; i++)
        {
            _shadowTween.TweenMethod(Callable.From<float>(f => { if (Live()) { snare.Shadow.Scale = new Vector2(1 + 0.05f * Mathf.Sin(f * Mathf.Pi), 1 - 0.09f * Mathf.Sin(f * Mathf.Pi)); snare.Redraw(); } }), 0f, 1f, who.Sniff / 2 / speed);
        }
        if (plan.End == HuntEnd.Stolen)
        {
            // too quick for her: the bait goes along with it, and the crate comes down on nothing
            Then(() =>
            {
                plan.Taken();
                (loot, _huntPhase, snare.Bait.Scale) = (true, HuntPhase.Setting, Vector2.One * 0.6f);      // (nothing left to come back to)
                Drop(plan, false);
            });
            Leg(rim, start, 3.2f);
            Then(() =>
            {
                (snare.Shadow.Picture, snare.Bait.Picture) = (null, null);
                snare.Redraw();
                plan.Moment("stolen");
                ComeOut(plan, () => Pause(1.8 / speed, () => PackTrap(plan)));
            });
            return;
        }
        var small = Math.Min(1f, 32f / size.X);
        _shadowTween.TweenMethod(Callable.From<float>(f =>
        {
            if (!Live()) return;
            snare.Shadow.Foot = new Vector2(Mathf.Lerp(rim, inside, f), _huntFoot.Y);
            snare.Shadow.Scale = Vector2.One * Mathf.Lerp(1f, small, f);
            snare.Shadow.Picture = who.Steps[(int)(f * 5) % who.Steps.Count];
            snare.Redraw();
        }), 0f, 1f, 0.6 / speed);
        Then(() => { plan.Taken(); snare.Bait.Picture = null; snare.Redraw(); });
        _shadowTween.TweenInterval(0.5 / speed);
        Then(() => Drop(plan, true));

        void Pause(double seconds, Action then) => GetTree().CreateTimer(seconds).Timeout += () => { if (Live()) then(); };
    }

    /// <summary>She pulls the string and down comes the crate, on the shadow or on nothing.</summary>
    void Drop(HuntPlan plan, bool on)
    {
        var art = BodySprite.ArtScale;
        var snare = Snare!;
        var speed = Math.Max(0.1f, HuntSpeed);
        bool Live() => _hunting && _hunt == plan;
        snare.Taut = true;
        Rustle();
        var fall = CreateTween();
        fall.TweenInterval(0.12 / speed);
        for (var tilt = CrateSet; tilt >= 0; tilt--)
        {
            var n = tilt;
            fall.TweenCallback(Callable.From(() => { if (Live()) { snare.Crate.Picture = HuntPart($"crate_{n:00}"); snare.Redraw(); } }));
            fall.TweenInterval(0.035 / speed);
        }
        fall.TweenCallback(Callable.From(() =>
        {
            if (!Live()) return;
            snare.Cord = null;
            snare.Puff(_huntFoot, "dust", 22, 26);
            if (!on) return;
            snare.Shadow.Picture = null;
            _huntPhase = HuntPhase.Shut;
            if (!BeginScene(new Scene("hunt", 75, Cut: () => EndHunt()))) { StopTween(); return; }
            plan.Locked();
            plan.Moment("shut");
            if (plan.End == HuntEnd.Boot) snare.Puff(_huntFoot - new Vector2(_huntDir * 24 * art, 0), "gloom", 14, 12);      // it slipped out
            if (plan.End == HuntEnd.Boot) { ComeOut(plan, () => GetTree().CreateTimer(1.2 / speed).Timeout += () => { if (Live()) OpenCrate(plan); }); return; }
            _fightLeft = plan.Fight;
            Fight(plan);
            GetTree().CreateTimer(1.6 / speed).Timeout += () => { if (Live()) ComeOut(plan, () => Mount(plan)); };
        }));
    }

    /// <summary>The user keeps the crate down for her (a click on it).</summary>
    public bool HoldCrate()
    {
        if (!_hunting || _hunt is not { } plan || _huntPhase != HuntPhase.Shut || _fightLeft <= 0) return false;
        _huntHelp++;
        _fightLeft -= 1.0;
        Snare?.Puff(_huntFoot - new Vector2(0, CrateTop * BodySprite.ArtScale), "dust", 5, 16);
        plan.Helped(_huntHelp);
        return true;
    }

    /// <summary>It jumps and shuffles about; with her on top of it she goes along.</summary>
    void Fight(HuntPlan plan)
    {
        var art = BodySprite.ArtScale;
        var snare = Snare!;
        var speed = Math.Max(0.1f, HuntSpeed);
        var home = _huntFoot.X;
        var beat = 0;
        var rode = false;
        bool Live() => _hunting && _hunt == plan && _huntPhase == HuntPhase.Shut;

        void Jolt()
        {
            if (!Live()) return;
            // (it goes on until she is up there: only then is it really hers)
            if (_fightLeft <= 0 && SittingOnCrate) { LastThump(); return; }
            beat++;
            var power = plan.Shadow.Jolt * (float)GD.RandRange(0.6, 1.2);
            var ride = plan.Ride && SittingOnCrate;
            if (ride && !rode) { rode = true; plan.Moment("ride"); }
            var from = _huntFoot.X;
            // riding it walks away from where the bush was; otherwise it stays about where it stood
            var to = ride ? from - _huntDir * (float)GD.RandRange(5, 11) * art : home + (float)GD.RandRange(-7.0, 7.0) * art * plan.Shadow.Jolt;
            if (ride && Math.Abs(to - home) > 80 * art) to = from;
            var room = UsableRect();
            to = Math.Clamp(to, room.Position.X + _win.Size.X / 2f, Math.Max(room.Position.X + _win.Size.X / 2f, room.End.X - _win.Size.X / 2f));
            var length = GD.RandRange(0.16, 0.26);
            var rest = GD.RandRange(0.08, SittingOnCrate ? 0.5 : 0.3);
            _fightLeft -= length + rest;
            var tilted = beat % 2 == 0;
            _crateTween = CreateTween();
            _crateTween.TweenMethod(Callable.From<float>(f =>
            {
                if (!Live()) return;
                _huntFoot.X = Mathf.Lerp(from, to, f);
                var up = Mathf.Sin(f * Mathf.Pi) * 7 * power * art;
                snare.Crate.Picture = HuntPart(f is > 0.1f and < 0.9f && tilted ? "eyes_01" : "eyes_00");
                snare.Crate.Foot = _huntFoot - new Vector2(0, up);
                snare.Redraw();
                if (SittingOnCrate) _win.Position = OnCrate(up);
            }), 0f, 1f, length / speed);
            _crateTween.TweenCallback(Callable.From(() => { if (Live() && power > 0.7f) snare.Puff(_huntFoot, "dust", 5, 20); }));
            _crateTween.TweenInterval(rest / speed);
            _crateTween.TweenCallback(Callable.From(Jolt));
        }

        void LastThump()
        {
            _crateTween = CreateTween();
            _crateTween.TweenInterval(0.7 / speed);
            _crateTween.TweenMethod(Callable.From<float>(f =>
            {
                if (!Live()) return;
                var up = Mathf.Sin(f * Mathf.Pi) * 13 * art;
                snare.Crate.Foot = _huntFoot - new Vector2(0, up);
                snare.Redraw();
                _win.Position = OnCrate(up);
            }), 0f, 1f, 0.32 / speed);
            _crateTween.TweenCallback(Callable.From(() =>
            {
                if (!Live()) return;
                snare.Crate.Picture = HuntPart("crate_00");
                snare.Puff(_huntFoot, "gloom", 14, 24);
                snare.Puff(_huntFoot, "dust", 14, 26);
                LandSquash(1f);
            }));
            _crateTween.TweenInterval(1.1 / speed);
            _crateTween.TweenCallback(Callable.From(() => { if (Live()) Dismount(plan); }));
        }
        Jolt();
    }

    Vector2I OnCrate(float up) => new((int)_huntFoot.X - _win.Size.X / 2, (int)(_huntFoot.Y - BodySprite.FeetY - CrateTop * BodySprite.ArtScale - up));

    /// <summary>Up from behind the bush, which is gone as it came, and over to the crate.</summary>
    void ComeOut(HuntPlan plan, Action then)
    {
        var art = BodySprite.ArtScale;
        var snare = Snare!;
        var speed = Math.Max(0.1f, HuntSpeed);
        var toward = _huntDir < 0;
        var from = _sprite.Sunk;
        bool Live() => _hunting && _hunt == plan;
        snare.Puff(snare.Bush.Foot - new Vector2(0, 20 * art), "leaves", 16, 26);
        _tween?.Kill();
        _tween = CreateTween();
        _tween.TweenMethod(Callable.From<float>(f =>
        {
            if (!Live()) return;
            _sprite.SinkBehind(Mathf.Lerp(from, 0, f));
            snare.Bush.Scale = new Vector2(1, Math.Max(0.05f, 1 - f));
            snare.Redraw();
        }), 0f, 1f, 0.3 / speed);
        _tween.TweenCallback(Callable.From(() =>
        {
            if (!Live()) return;
            _sprite.SinkBehind(0);
            snare.Bush.Picture = null;
            snare.Redraw();
            RaiseSelf();
            _huntPose = false;
            Turn(toward, true, () => { if (Live()) HuntWalk(_huntFoot.X + _huntDir * BesideCrate * art, 2.4f, then); });
        }));
    }

    void Mount(HuntPlan plan)
    {
        var art = BodySprite.ArtScale;
        var speed = Math.Max(0.1f, HuntSpeed);
        bool Live() => _hunting && _hunt == plan;
        var sit = GD.Randf() < 0.5f ? "sitA" : "sitB";
        if (!_sprite.HasAnimation(sit) || !_sprite.HasAnimation(sit + "_down")) sit = "idle";
        var from = _win.Position;
        _huntPose = true;
        _sprite.Play("fall");
        _tween?.Kill();
        _tween = CreateTween();
        _tween.TweenMethod(Callable.From<float>(f =>
        {
            if (!Live()) return;
            var at = ((Vector2)from).Lerp(OnCrate(0), f) - new Vector2(0, 30 * art * Mathf.Sin(f * Mathf.Pi));
            _win.Position = (Vector2I)at.Round();
        }), 0f, 1f, 0.4 / speed);
        _tween.TweenCallback(Callable.From(() =>
        {
            if (!Live()) return;
            SittingOnCrate = true;
            _win.Position = OnCrate(0);
            _sprite.Play(sit);
            LandSquash(0.8f);
            Snare?.Puff(_huntFoot, "dust", 10, 24);
            plan.Moment("sit");
        }));
    }

    void Dismount(HuntPlan plan)
    {
        var art = BodySprite.ArtScale;
        var speed = Math.Max(0.1f, HuntSpeed);
        bool Live() => _hunting && _hunt == plan;
        SittingOnCrate = false;
        var room = UsableRect();
        // on the side where the bush was, unless there is no room left there
        var x = _huntFoot.X + _huntDir * BesideCrate * art - _win.Size.X / 2f;
        if (x < room.Position.X || x + _win.Size.X > room.End.X) { _huntDir = -_huntDir; x = _huntFoot.X + _huntDir * BesideCrate * art - _win.Size.X / 2f; Snare!.Crate.Pivot = CratePivot; }
        var (from, to) = ((Vector2)_win.Position, new Vector2(x, GroundY()));
        _sprite.Play("fall");
        _tween?.Kill();
        _tween = CreateTween();
        _tween.TweenMethod(Callable.From<float>(f => { if (Live()) _win.Position = (Vector2I)(from.Lerp(to, f) - new Vector2(0, 16 * art * Mathf.Sin(f * Mathf.Pi))).Round(); }), 0f, 1f, 0.35 / speed);
        _tween.TweenCallback(Callable.From(() =>
        {
            if (!Live()) return;
            _win.Position = new Vector2I((int)x, GroundY());
            _sprite.Play("idle");
            LandSquash(0.7f);
            OpenCrate(plan);
        }));
    }

    // ---- what is under it -------------------------------------------------------------------------

    void OpenCrate(HuntPlan plan)
    {
        var art = BodySprite.ArtScale;
        var snare = Snare!;
        var speed = Math.Max(0.1f, HuntSpeed);
        bool Live() => _hunting && _hunt == plan;
        _huntPose = true;
        plan.Moment("open");
        RaiseSnare();
        snare.Crate.Mirrored = _huntDir < 0;
        var loot = plan.Loot();
        var hands = Vector2.Zero;
        var arms = _sprite.HasAnimation("present_start") && _sprite.TryGetHold("present", out hands);
        if (!arms) hands = new Vector2(BodySprite.WindowSize.X / 2f, BodySprite.FeetY - BodySprite.Headroom);
        void Then(Action act) => _tween!.TweenCallback(Callable.From(() => { if (Live()) act(); }));
        void Over(double seconds, Action<float> step) => _tween!.TweenMethod(Callable.From<float>(f => { if (Live()) { step(f); snare.Redraw(); } }), 0f, 1f, seconds / speed);

        _tween?.Kill();
        _tween = CreateTween();
        _tween.TweenInterval(0.8 / speed);
        for (var tilt = 1; tilt < 6; tilt++)
        {
            var n = tilt;
            Then(() => { snare.Crate.Picture = HuntPart($"crate_{n:00}"); snare.Redraw(); });
            _tween.TweenInterval(0.06 / speed);
        }
        Then(() => { snare.Puff(_huntFoot, "dust", 16, 20); if (arms) _sprite.Play("present_start"); });
        Next(0);

        void Next(int n)
        {
            if (n >= loot.Count) { Then(Close); return; }
            var picture = loot[n];
            var from = _huntFoot - new Vector2(0, 2 * art);
            var to = Vector2.Zero;
            Then(() =>
            {
                to = (Vector2)_win.Position + hands - new Vector2(0, 2 * art);
                Show(snare.Loot, picture, from);
                snare.Loot.Mirrored = false;
            });
            Over(0.45, f => { snare.Loot.Foot = from.Lerp(to, f) - new Vector2(0, 18 * art * Mathf.Sin(f * Mathf.Pi)); snare.Loot.Scale = Vector2.One * (0.5f + 0.5f * f); });
            Then(() =>
            {
                var size = picture.GetSize() * art;
                _pullShown = new Rect2I((Vector2I)(to - new Vector2(size.X / 2, size.Y)), (Vector2I)size);
                LandSquash(0.5f);
                var seconds = plan.Shown(n);
                // (how long depends on what she says, so the rest is laid out only now)
                _tween = CreateTween();
                _tween.TweenInterval(Math.Max(0.6, seconds) / speed);
                var pocket = (Vector2)_win.Position + new Vector2(BodySprite.WindowSize.X / 2f - 12 * art, BodySprite.FeetY - 36 * art);
                Over(0.35, f => { snare.Loot.Foot = to.Lerp(pocket, f); snare.Loot.Scale = Vector2.One * (1 - 0.7f * f); });
                Then(() => { (snare.Loot.Picture, _pullShown) = (null, null); snare.Redraw(); });
                _tween.TweenInterval(0.25 / speed);
                Next(n + 1);
            });
        }

        void Close()
        {
            if (arms) _sprite.PlayOnce("present_start", true, () => { if (Live()) _sprite.Play("idle"); }, speed);
            EndScene();                                            // it is all in her pouch
            GetTree().CreateTimer(0.6 / speed).Timeout += () => { if (Live()) PackTrap(plan); };
        }
    }

    /// <summary>The trap goes back into her pouch: the sign is pulled up first, then, after a beat, the crate.</summary>
    void PackTrap(HuntPlan plan)
    {
        var art = BodySprite.ArtScale;
        var speed = Math.Max(0.1f, HuntSpeed);
        var snare = Snare!;
        bool Live() => _hunting && _hunt == plan;
        var pocket = (Vector2)_win.Position + new Vector2(BodySprite.WindowSize.X / 2f, BodySprite.FeetY - 34 * art);
        snare.Cord = null;
        _tween?.Kill();
        _tween = CreateTween();

        // a tug that lifts it a little, then an arc into the pouch, where it is gone
        void Pocket(HuntWindow.Thing thing, float tug, double tugging, float arc, double flying)
        {
            var from = thing.Foot;
            var lifted = from - new Vector2(0, tug * art);
            _tween!.TweenMethod(Callable.From<float>(f =>
            {
                if (!Live()) return;
                thing.Foot = from.Lerp(lifted, f);
                snare.Redraw();
            }), 0f, 1f, tugging / speed).SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.Out);
            _tween.TweenCallback(Callable.From(() => { if (Live()) snare.Puff(from, "dust", 4, thing == snare.Crate ? 20f : 6f); }));
            _tween.TweenMethod(Callable.From<float>(f =>
            {
                if (!Live()) return;
                thing.Foot = lifted.Lerp(pocket, f) - new Vector2(0, arc * art * Mathf.Sin(f * Mathf.Pi));
                thing.Scale = Vector2.One * (1 - 0.92f * f);
                snare.Redraw();
            }), 0f, 1f, flying / speed);
            _tween.TweenCallback(Callable.From(() => { if (Live()) { thing.Picture = null; snare.Redraw(); } }));
        }

        Pocket(snare.Sign, 4, 0.12, 14, 0.36);
        _tween.TweenInterval(0.25 / speed);
        Pocket(snare.Crate, 3, 0.2, 22, 0.5);
        _tween.TweenCallback(Callable.From(() =>
        {
            if (!Live()) return;
            ClearHunt();
            snare.PutAway();
            UpdateAnimation();
            ScheduleWander();
            plan.Moment("done");
            plan.Ended?.Invoke(true);
        }));
    }

    void ClearHunt()
    {
        _crateTween?.Kill();
        _shadowTween?.Kill();
        (_crateTween, _shadowTween) = (null, null);
        _hunting = _huntPose = SittingOnCrate = false;
        (_hunt, _huntPhase, _pullShown, _huntResume) = (null, HuntPhase.None, null, null);
        _sprite.SinkBehind(0);
    }

    // ---- called away ------------------------------------------------------------------------------

    /// <summary>Part of StopTween. With the trap set and nothing in it yet it stands and waits for her.</summary>
    void EndHunt()
    {
        if (!_hunting || _hunt is not { } plan) return;
        var stands = _huntPhase == HuntPhase.Set && Snare is { InUse: true, Bait.Picture: not null, Crate.Picture: not null };
        var offCrate = SittingOnCrate;
        ClearHunt();
        if (stands)
        {
            var snare = Snare!;
            (snare.Shadow.Picture, snare.Bush.Picture) = (null, null);
            HoldCord(_huntFoot + new Vector2(_huntDir * 52, 0) * BodySprite.ArtScale);         // the string lies where she let go of it
            _huntLeftAt = Time.GetTicksMsec() / 1000.0;
            Action resume = () => { };
            resume = () =>
            {
                _hunting = true;
                (_hunt, _huntPhase, _huntResume) = (plan, HuntPhase.Set, null);
                StopWalkOnly();
                Hide(plan);
            };
            _huntResume = resume;
            GetTree().CreateTimer(TrapWaitsFor + 1).Timeout += () => { if (_huntResume == resume) LeaveTrap(); };
            _huntOver = plan.Ended;
            return;
        }
        Snare?.PutAway();
        if (offCrate && State == BodyState.Ground && _win.Position.Y != GroundY()) _groundMoved = true;
        plan.Ended?.Invoke(false);
    }

    Action<bool>? _huntOver;

    void StopWalkOnly()
    {
        _tween?.Kill();
        _tween = null;
        _wander.Stop();
    }

    /// <summary>On a pause on the ground: back to the trap she had to leave. False if there is none here.</summary>
    bool HuntResumes()
    {
        if (!TrapWaits) return false;
        var room = UsableRect();
        if (_huntFoot.X < room.Position.X || _huntFoot.X >= room.End.X || Math.Abs(_huntFoot.Y - (GroundY() + BodySprite.FeetY)) > 2 || !HuntClear())
        {
            LeaveTrap();
            return false;
        }
        _huntResume!();
        return true;
    }

    bool HuntClear()
    {
        if (FullscreenInFront()) return false;
        if (HuntKeepOut() is not { } span) return true;
        float a = _huntFoot.X + _huntDir * SignAt * BodySprite.ArtScale, b = _huntFoot.X + _huntDir * BushAt * BodySprite.ArtScale;
        return Math.Max(a, b) <= span.From || Math.Min(a, b) >= span.To;
    }

    /// <summary>The trap that stands without her is packed up (she is hidden, or it is in the way).</summary>
    public void LeaveTrap()
    {
        if (_hunting || _huntResume == null) return;
        _huntResume = null;
        Snare?.PutAway();
        var over = _huntOver;
        _huntOver = null;
        over?.Invoke(false);
    }

    /// <summary>Another window is in front: the trap must not stand where the user types or watches.</summary>
    public void HuntForeground()
    {
        if (TrapWaits) { if (!HuntClear()) LeaveTrap(); return; }
        if (!_hunting || _huntPhase == HuntPhase.Shut && !FullscreenInFront() || HuntClear()) return;
        StopTween();
        LeaveTrap();
        UpdateAnimation();
        if (State == BodyState.Ground) { if (_win.Position.Y != GroundY()) HopToGround(); else ScheduleWander(); }
    }

    /// <summary>Debug: she sets her trap now.</summary>
    public string DebugHunt(HuntPlan plan)
    {
        if (!DebugReady(out var why)) return why;
        if (State != BodyState.Ground) { Fall(); return "she is on a window: she climbs down first, press again"; }
        LeaveTrap();
        return Hunt(plan) ? "off to set her trap (once the crate is down, click it to help her hold it)" : "she cannot set it here: no room beside the middle of the front window, a plant is in the way, or something is full screen";
    }
}
