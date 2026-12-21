using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Body;

// Weapons in her hands: on the ground she turns to the side, takes a weapon she forged from behind her back, carries it in
// the weapon's own carrying stance while she talks, shifts to its ready stance, does a few of the attacks it can do (each
// starts from the ready stance and returns to it), goes back to carrying it and puts it away again. The arms are the swing
// rig's (as for the pickaxe), the poses are data (WieldRig, animations.json "wield_rig"), and the weapon itself is drawn in
// its own window in front of her (WeaponWindow): her own window is far too small for a great sword's arc. She stands still
// all the while. Which weapon, which swings and what she says is the caller's (the Brain). Every interruption ends it at
// once through StopTween.
public partial class BodyController
{
    /// <summary>
    /// One go with a weapon: its find id and picture, the attacks to do in order (names from the weapon's own list), how long
    /// she holds it before the first; Asleep = its sleeping picture if it has one (it comes out asleep, wakes in her hands,
    /// <see cref="Woke"/>, and goes dark again before it is put away); <see cref="Shown"/> when she has it in her hands, <see cref="Struck"/> on every strike (its
    /// number), <see cref="Ended"/> when it is put away (true) or she was cut short (false).
    /// </summary>
    public sealed record WieldPlan(string Weapon, Texture2D Picture, IReadOnlyList<string> Swings, double HoldSeconds,
        Action? Shown = null, Action<int>? Struck = null, Action<bool>? Ended = null, Texture2D? Asleep = null, Action? Woke = null,
        Func<Vector2I>? Toward = null, Action<WeaponWindow.Blade, WeaponWindow.Blade>? Swept = null, Action<WeaponWindow.Shot>? Shot = null,
        Func<Vector2>? DartTarget = null, float DartRadius = 0f, Action<Vector2, Vector2>? DartHit = null);
    // Toward = a place on the desktop she turns to face (else a random side); a gun is also aimed at it, up or down; Swept = told every frame the blade
    // is swung fast: where it is now and where it was a frame before (for a hit on something in its way); Shot = told when a gun fires: where the dart
    // leaves it and the way it flies. The dart flies on until it meets something and bounces off it and fades; DartTarget (a place on the desktop,
    // with DartRadius) is something it can hit, DartHit = told where it hit it and the way it was flying.

    bool _wielding;
    WieldPlan? _wield;
    WeaponWindow? _weaponWin;
    double _lastWield = -1e9;

    /// <summary>True from the turn to the side until the weapon is away and she faces the front again.</summary>
    public bool Wielding => _wielding;
    /// <summary>True while the weapon is in her hands at full size (between coming out and going back).</summary>
    public bool WieldHeld { get; private set; }
    /// <summary>How often the weapon has struck in the go going on (or the last one), and the swing being done ("" = none).</summary>
    public int WieldStrikes { get; private set; }
    public string WieldSwing { get; private set; } = "";
    /// <summary>Counts the attacks she has begun, ever (a hit is told once per attack).</summary>
    public int WieldSwingNo { get; private set; }
    /// <summary>Where her near shoulder is on the desktop (px), for aiming a swing.</summary>
    public Vector2 WieldShoulder => _sprite.Swinger is { } r ? (Vector2)_win.Position + r.Front.Position + r.Front.Scale * r.Shoulder(0) : new Vector2(CentreX, _win.Position.Y);
    /// <summary>How far a weapon reaches from her shoulder (desktop px): its length and her arm.</summary>
    public float WieldReachOf(string weapon) =>
        _sprite.Wielder != null && _sprite.Wielder.Weapons.TryGetValue(weapon, out var w) ? (w.Grip.X + WieldArmReach) * BodySprite.ArtScale : 0f;
    /// <summary>How heavy a weapon lands (0 light, 1 great).</summary>
    public float WieldWeight(string weapon) =>
        _sprite.Wielder != null && _sprite.Wielder.Weapons.TryGetValue(weapon, out var w) ? w.Weight : 0f;
    /// <summary>The weapon's window (null until she first takes one out), for the self-test.</summary>
    public WeaponWindow? WeaponLine => _weaponWin;
    /// <summary>Playback speed of it all (1 = as designed; the self-test speeds it up).</summary>
    public float WieldSpeed { get; set; } = 1f;

    /// <summary>Chance per pause on the ground that she takes a weapon out, the seconds between, and who picks it (the Brain).</summary>
    public double WieldChance { get; set; } = 0.05;
    public double WieldCooldown { get; set; } = 360;
    public Func<bool>? WieldOnWander { get; set; }

    bool WieldOnPause() => WieldOnWander != null && Time.GetTicksMsec() / 1000.0 - _lastWield >= WieldCooldown && GD.Randf() < WieldChance && WieldOnWander();

    /// <summary>The class a weapon is held as ("one", "two", "great"), or null if she cannot hold it (no rig data: the guns).</summary>
    public string? WieldClass(string weapon) => _sprite.Wielder != null && _sprite.Wielder.Weapons.TryGetValue(weapon, out var w) ? w.Class : null;
    /// <summary>The attacks a weapon can do, by name, the stance she carries it in and the one she is ready in (null = she cannot hold it).</summary>
    public IReadOnlyList<string> WieldAttacks(string weapon) =>
        _sprite.Wielder != null && _sprite.Wielder.Weapons.TryGetValue(weapon, out var w) ? w.Attacks : Array.Empty<string>();
    public string? WieldCarry(string weapon) => _sprite.Wielder != null && _sprite.Wielder.Weapons.TryGetValue(weapon, out var w) ? w.Carry : null;
    /// <summary>True while she stands ready with it (between carrying it before and after): attacks happen here.</summary>
    public bool WieldReady { get; private set; }
    public string? WieldStance(string weapon) => _sprite.Wielder != null && _sprite.Wielder.Weapons.TryGetValue(weapon, out var w) ? w.Stance : null;
    /// <summary>The find id of a weapon's sleeping picture (null = it does not sleep).</summary>
    public string? WieldAsleep(string weapon) => _sprite.Wielder != null && _sprite.Wielder.Weapons.TryGetValue(weapon, out var w) ? w.Asleep : null;
    /// <summary>How long a heavy weapon's landing presses her down.</summary>
    public double ThumpSeconds { get; set; } = 0.22;
    /// <summary>True while a weapon that sleeps is awake in her hands (always true for the others while held).</summary>
    public bool WieldAwake { get; private set; }

    WeaponWindow WeaponWin()
    {
        if (_weaponWin != null) return _weaponWin;
        _weaponWin = new WeaponWindow(BodySprite.ArtScale);
        AddChild(_weaponWin);
        if (_sprite.Wielder?.FistFile is { } fist && BodySprite.Part(fist) is { } picture) _weaponWin.SetFist(picture, _sprite.Wielder.FistPivot);
        _weaponWin.Open(_win.Position);                                   // shown once, tiny and held; never hidden again
        return _weaponWin;
    }

    /// <summary>She takes the weapon out where she stands (on the ground only) and does the plan. False if she cannot right now.</summary>
    public bool Wield(WieldPlan plan)
    {
        if (!IdleOnGround || _wielding || _chaseActive || _leapActive || _tumbleActive
            || _sprite.Swinger is not { Loaded: true } rig || _sprite.Wielder is not { } data
            || !data.Weapons.TryGetValue(plan.Weapon, out var weapon) || !_sprite.HasAnimation("swingbody_side")) return false;
        StopTween();
        _wander.Stop();
        _wielding = true;
        _wield = plan;
        WieldHeld = false;
        WieldAwake = false;
        WieldStrikes = 0;
        WieldSwing = "";
        _lastWield = Time.GetTicksMsec() / 1000.0;
        var speed = Math.Max(0.1f, WieldSpeed);
        var right = plan.Toward is { } toward ? toward().X >= CentreX : GD.Randf() < 0.5f;
        // A move in which she rolls with the blade out needs the blade to clear the ground: with a long weapon the whole
        // leap is that much higher (and takes longer). 1 = as the keys have it.
        float Lift(WieldRig.Key[] ks)
        {
            if (!ks.Any(k => k.Roll > 0)) return 1f;
            var top = ks.Max(k => k.Up);
            var needs = WieldArmReach + weapon.Grip.X - WieldMiddleHeight + 6f;       // her middle must be this high for the point to pass under her
            return top > 0 ? Math.Max(1f, needs / top) : 1f;
        }
        // moves that travel (a leap) need room ahead: she faces the way that has it
        var travel = 0f;
        var rise = 0f;
        foreach (var name in plan.Swings)
            if (data.Attacks.TryGetValue(name, out var ks) && ks.Length > 0)
            {
                travel += ks[^1].Fwd;
                rise = Math.Max(rise, ks.Max(k => k.Up) * Lift(ks));
            }
        var need = Mathf.CeilToInt((travel + 12f) * BodySprite.ArtScale);
        var area = UsableRect();
        var (roomLeft, roomRight) = (_win.Position.X - area.Position.X, area.End.X - (_win.Position.X + _win.Size.X));
        if (travel > 0 && (right ? roomRight : roomLeft) < need && (right ? roomLeft : roomRight) > (right ? roomRight : roomLeft)) right = !right;
        var window = WeaponWin();
        if (weapon.Class == "gun") EnsureDarts(3);
        var sleeps = plan.Asleep != null && weapon.Asleep != null;
        double thumpAt = -1e9;
        var thump = 0f;                                                  // how hard the last landing was (0-1)
        // A gun is aimed: while she is ready with it, it is turned up or down toward the place she faces (<see cref="WieldPlan.Toward"/>), eased in
        // when she comes ready and out again when she lowers it. Elsewhere (practice) it points straight ahead.
        var gun = weapon.Class == "gun";
        double readyAt = -1e9, loweredAt = -1e9;
        var aim = 0f;                                                    // how far it is turned now (degrees, up is more)
        float AimNow()
        {
            if (!gun) return 0f;
            var now = Time.GetTicksMsec() / 1000.0;
            var mix = WieldReady ? Math.Clamp((now - readyAt) / 0.3, 0.0, 1.0) : Math.Clamp(1.0 - (now - loweredAt) / 0.25, 0.0, 1.0);
            var want = 0f;
            if (plan.Toward is { } at && _sprite.Swinger != null)
            {
                var (target, shoulder) = ((Vector2)at(), WieldShoulder);
                want = Mathf.Clamp(Mathf.RadToDeg(DartWindow.LaunchAngle(shoulder, target)), -45f, 80f);        // up or down, with the drop of the dart allowed for
            }
            aim = Mathf.Lerp(aim, want, 0.2f);
            return aim * (float)mix;
        }
        var home = _win.Position;                                        // where she stands; a lunge steps forward of it and comes back
        _wieldHome = home;
        bool Live() => _wielding && _wield == plan;

        // A gun follows what she aims at: if that is now on the other side of her (it moved, or she came to a stop past it), she turns round (at once,
        // and not more than a few times a second, so a pointer right above her does not make her flicker).
        double lastTurn = -1e9;
        void TurnToAim()
        {
            if (!gun || plan.Toward is not { } where) return;
            var now = Time.GetTicksMsec() / 1000.0;
            var x = where().X;
            if (now - lastTurn < 0.3 || Math.Abs(x - CentreX) <= 24 || (x >= CentreX) == right) return;
            lastTurn = now;
            right = !right;
            FacingRight = right;
            _sprite.Face(right);
            _sprite.Play(SwingBody(right));
        }

        // One pose: her body and arms in her own window, the weapon on her hand in its window. Her near arm is drawn by the
        // weapon's window once that shows (over the grip), and then not by her own: one arm, in one place.
        void Show(WieldRig.Hold hold, float alpha = 1f, float size = 1f)
        {
            var k = thump * (float)Math.Clamp(1.0 - (Time.GetTicksMsec() / 1000.0 - thumpAt) / ThumpSeconds, 0.0, 1.0);
            _sprite.SetSquash(1f + 0.1f * k, 1f - 0.12f * k);            // a heavy weapon landing presses her down for a moment
            // where she is: a lunge's step and a leap's travel ahead of where she stands, and a leap's height
            _win.Position = home + new Vector2I(Mathf.RoundToInt((hold.Step + hold.Fwd) * BodySprite.ArtScale) * (right ? 1 : -1),
                -Mathf.RoundToInt(hold.Up * BodySprite.ArtScale));
            WieldUp = hold.Up;
            WieldStep = hold.Step;
            if (gun && WieldReady) TurnToAim();
            if (gun) hold = hold with { Angle = hold.Angle + AimNow() };
            _sprite.ShowSwing(data.PoseOf(rig, hold));
            _sprite.SetRoll(Mathf.DegToRad(hold.Roll % 360f) * (right ? 1f : -1f));     // a forward roll: her head goes the way she faces
            rig.NearArmShown = !window.Ready;
            window.Set((Vector2)_win.Position + rig.Front.Position, rig.Front.Scale, rig, alpha, size, rig.Front.Rotation);
            if (window.TrailOn && alpha > 0.99f) plan.Swept?.Invoke(window.Edge, window.Before);
        }

        void Begin()
        {
            if (!Live()) return;
            FacingRight = right;
            _sprite.Face(right);
            home = _win.Position;
            _wieldHome = home;
            _sprite.Play(SwingBody(right));
            rig.HoldNothing();
            var sheath = data.HoldOf(weapon, data.Sheath);
            var stance = data.HoldOf(weapon, data.Stances[weapon.Stance]);
            var carry = data.HoldOf(weapon, data.Stances[weapon.Carry]);
            _sprite.ShowSwing(data.PoseOf(rig, sheath));
            // the window: a square about her shoulder, big enough for the weapon at arm's length in any direction and what hangs from it
            var size = plan.Picture.GetSize();
            var hang = _sprite.HangOf(plan.Weapon);
            var reach = (Math.Max(weapon.Grip.X, size.X - weapon.Grip.X) + size.Y / 2f + 28f) * BodySprite.ArtScale
                + (hang is { } h ? (h.Links * 2 + h.Charm.GetSize().Y) * BodySprite.ArtScale : 0);
            var shoulder = (Vector2)_win.Position + rig.Front.Position + rig.Front.Scale * rig.Shoulder(0);
            var half = Mathf.CeilToInt(reach + (data.Steps.Length > 0 ? data.Steps.Max(Math.Abs) : 0f) * BodySprite.ArtScale);
            var (ahead, above) = (Mathf.CeilToInt(travel * BodySprite.ArtScale), Mathf.CeilToInt(rise * BodySprite.ArtScale));   // room for a leap
            window.Begin(new Rect2I((Vector2I)(shoulder.Round()) - new Vector2I(half + (right ? 0 : ahead), half + above), new Vector2I(half * 2 + ahead, half * 2 + above)),
                sleeps ? plan.Asleep! : plan.Picture, sleeps ? weapon.AsleepGrip : weapon.Grip, hang);
            // in front of her own window, whatever has raised that since (being picked up, hiding): her near arm is drawn here
            _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, window.GetWindowId()));
            Show(sheath, 0f, 0.4f);

            _tween = CreateTween();
            var from = sheath;
            void Move(WieldRig.Hold to, double seconds, string ease, float alphaFrom = 1f, float alphaTo = 1f, float sizeFrom = 1f, float sizeTo = 1f, bool arc = false)
            {
                var a = from;
                _tween!.TweenMethod(Callable.From<float>(f =>
                {
                    if (!Live()) return;
                    Show(WieldRig.Blend(a, to, f, ease, arc), Mathf.Lerp(alphaFrom, alphaTo, Mathf.Clamp(f * 2f, 0f, 1f)), Mathf.Lerp(sizeFrom, sizeTo, f));
                }), 0f, 1f, Math.Max(0.01, seconds) / speed);
                from = to;
            }
            void Rest(double seconds) => Move(from, seconds, "linear");  // standing in a pose: still shown every frame (the squash, the arm)
            _tween.TweenInterval(0.15);                                  // (real time: the weapon's window draws itself empty first)
            Move(carry, 0.36 + 0.25 * weapon.Weight, "out", 0f, 1f, 0.4f, 1f);   // out from behind her back, growing as it comes round: carried
            _tween.TweenCallback(Callable.From(() =>
            {
                if (!Live()) return;
                WieldHeld = true;
                WieldAwake = !sleeps;
                window.Chain.Kick(new Vector2(right ? 260f : -260f, -120f));
                plan.Shown?.Invoke();
            }));
            if (sleeps)
            {
                Rest(0.5);
                _tween.TweenCallback(Callable.From(() =>                 // in her hands it wakes
                {
                    if (!Live()) return;
                    window.Swap(plan.Picture, weapon.Grip);
                    WieldAwake = true;
                    plan.Woke?.Invoke();
                }));
            }
            Rest(Math.Max(0.1, plan.HoldSeconds));
            var shift = 0.26 + 0.3 * weapon.Weight;                      // from carrying it to ready, and back afterwards
            _tween.TweenCallback(Callable.From(() => { if (Live()) { WieldReady = true; readyAt = Time.GetTicksMsec() / 1000.0; } }));
            Move(stance, shift, "out");
            Rest(0.2 + 0.2 * weapon.Weight);
            var strikes = 0;
            foreach (var name in plan.Swings)
            {
                if (!data.Attacks.TryGetValue(name, out var keys)) continue;
                var swing = name;
                _tween.TweenCallback(Callable.From(() =>
                {
                    if (!Live()) return;
                    TurnToAim();
                    WieldSwing = swing;
                    WieldSwingNo++;
                }));
                var air = 0f;
                var lift = Lift(keys);
                foreach (var key in keys)
                {
                    var fast = key.Arc || key.Hit;
                    _tween.TweenCallback(Callable.From(() => { if (Live()) window.TrailOn = fast && !gun; }));        // (a gun leaves no smear)
                    var hold = data.HoldOf(weapon, key);
                    var longer = key.Up > 0 || air > 0 ? Mathf.Sqrt(lift) : 1f;      // a higher leap takes longer
                    Move(hold with { Up = hold.Up * lift }, key.Seconds * longer, key.Ease, arc: key.Arc);
                    // it comes down on the ground: the weapon's point (a heavy one), or she herself out of a leap
                    var hard = Math.Max(key.Hit && key.Of == "slam" ? weapon.Weight : 0f, air > 8f && key.Up <= 0f ? Math.Max(weapon.Weight, 0.45f) : 0f);
                    air = key.Up;
                    var number = key.Hit ? ++strikes : 0;
                    if (number == 0 && hard <= 0) continue;
                    _tween.TweenCallback(Callable.From(() =>
                    {
                        if (!Live()) return;
                        if (hard > 0)
                        {
                            thump = hard;
                            thumpAt = Time.GetTicksMsec() / 1000.0;
                            window.Thump(hard);
                            window.Chain.Kick(new Vector2(0, -200f * hard));
                        }
                        if (number == 0) return;
                        WieldStrikes = number;
                        if (gun && weapon.Muzzle is { } muzzle)
                        {
                            var shot = window.Fire(muzzle, BodySprite.ArtScale);
                            LaunchDart(shot, plan);
                            window.Chain.Kick(new Vector2(right ? 140f : -140f, -60f));
                            plan.Shot?.Invoke(shot);
                        }
                        plan.Struck?.Invoke(number);
                    }));
                }
                // where a leap ended is where she stands now (she does not slide back), upright
                var moved = keys.Length > 0 ? keys[^1].Fwd : 0f;
                @from = @from with { Fwd = 0f, Roll = 0f };
                _tween.TweenCallback(Callable.From(() =>
                {
                    if (!Live()) return;
                    window.TrailOn = false;
                    home += new Vector2I(Mathf.RoundToInt(moved * BodySprite.ArtScale) * (right ? 1 : -1), 0);
                    _wieldHome = home;
                }));
                Move(stance, weapon.Recover, "out");                     // back to how she stands with it
                _tween.TweenCallback(Callable.From(() => { if (Live()) WieldSwing = ""; }));
                Rest(GD.RandRange(0.25, 0.5) + 0.3 * weapon.Weight);
            }
            _tween.TweenCallback(Callable.From(() => { if (Live()) { WieldReady = false; loweredAt = Time.GetTicksMsec() / 1000.0; } }));
            Move(carry, shift, "out");
            Rest(0.3);
            if (sleeps)
            {
                _tween.TweenCallback(Callable.From(() =>                 // and goes dark again before it is put away
                {
                    if (!Live()) return;
                    window.Swap(plan.Asleep!, weapon.AsleepGrip);
                    WieldAwake = false;
                }));
                Rest(0.35);
            }
            _tween.TweenCallback(Callable.From(() => { if (Live()) WieldHeld = false; }));
            Move(sheath, 0.3 + 0.2 * weapon.Weight, "in", 1f, 1f, 1f, 0.4f);   // back behind her
            _tween.TweenCallback(Callable.From(() => { if (Live()) { window.End(); rig.NearArmShown = true; } }));
            _tween.Finished += () => { if (Live()) Turn(right, true, () => FinishWield(plan)); };
        }

        Turn(right, false, Begin);
        return true;
    }

    // The darts: each flies in a small window of its own (DartWindow); a few are made when she takes a gun out and are used in turn.
    readonly List<DartWindow> _darts = new();
    /// <summary>How many darts are in the air or fading (for the self-test).</summary>
    public int DartsInFlight => _darts.Count(d => d.Busy);
    /// <summary>How many darts have hit something (floor, wall or pointer) since she began (for the self-test).</summary>
    public int DartsLanded { get; private set; }

    /// <summary>Makes ready the windows the darts fly in (they take a moment to be ready): call it before a gun comes out.</summary>
    public void EnsureDarts(int count = 3)
    {
        while (_darts.Count < count)
        {
            var d = new DartWindow();
            AddChild(d);
            d.Prepare(_win.Position);
            _darts.Add(d);
        }
    }

    void LaunchDart(WeaponWindow.Shot shot, WieldPlan plan)
    {
        var dart = _darts.FirstOrDefault(d => !d.Busy && d.Prepared);
        if (dart == null) { EnsureDarts(_darts.Count + 1); return; }                  // (one more for the next shot)
        var area = UsableRect();
        var dir = shot.Dir;
        if (plan.DartTarget is { } where)                                              // aimed: not the way the barrel kicks, but the way that lands on it
        {
            var target = where();
            var angle = DartWindow.LaunchAngle(shot.At, target);
            dir = new Vector2((target.X >= shot.At.X ? 1f : -1f) * Mathf.Cos(angle), -Mathf.Sin(angle));
        }
        dart.Launch(shot.At, dir, new Rect2(area.Position, area.Size), plan.DartTarget, plan.DartRadius, (at, dir) =>
        {
            DartsLanded++;
            plan.DartHit?.Invoke(at, dir);
        });
    }

    Vector2I? _wieldHome;
    /// <summary>How far forward of her standing place she is right now (art px; a lunge), for the self-test.</summary>
    public float WieldStep { get; private set; }
    /// <summary>Her arm's reach and how high her middle is above her soles (art px): what a rolling blade must clear.</summary>
    public float WieldArmReach { get; set; } = 22f;
    public float WieldMiddleHeight { get; set; } = 47f;
    /// <summary>How high off the ground she is right now (art px; a leap).</summary>
    public float WieldUp { get; private set; }

    void WieldOver()
    {
        if (_wieldHome is { } home) _win.Position = home;                // back from a step, down from a leap (whatever cut her short places her next)
        _sprite.EndRoll();
        WieldUp = 0;
        _wieldHome = null;
        WieldStep = 0;
        WieldHeld = false;
        WieldAwake = false;
        WieldReady = false;
        WieldSwing = "";
        _weaponWin?.End();
        if (_sprite.Swinger != null) _sprite.Swinger.NearArmShown = true;
        _sprite.SetSquash(1f, 1f);
    }

    void FinishWield(WieldPlan plan)
    {
        if (!_wielding || _wield != plan) return;
        _wielding = false;
        _wield = null;
        WieldOver();
        UpdateAnimation();
        ScheduleWander();
        plan.Ended?.Invoke(true);
    }

    /// <summary>Ends it at once (called for every interruption, through StopTween): the weapon is gone.</summary>
    void EndWield()
    {
        if (!_wielding) return;
        _wielding = false;
        var plan = _wield;
        _wield = null;
        WieldOver();
        plan?.Ended?.Invoke(false);
    }

    /// <summary>Debug: she takes the weapon out now, whatever the dice and the cooldown say.</summary>
    public string DebugWield(WieldPlan plan)
    {
        if (!DebugReady(out var why)) return why;
        if (State != BodyState.Ground) { Fall(); return "she is on a window: she climbs down first, press again"; }
        return Wield(plan) ? "she takes it out" : "she cannot hold that right now (or it has no rig data)";
    }
}
