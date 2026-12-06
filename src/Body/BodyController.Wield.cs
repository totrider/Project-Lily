using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

// Weapons in her hands: on the ground she turns to the side, takes a weapon she forged from behind her back, holds it the
// way its class is held (one hand / two hands / great), swings it a few times and puts it away again. The arms are the swing
// rig's (as for the pickaxe), the poses are data (WieldRig, animations.json "wield_rig"), and the weapon itself is drawn in
// its own window in front of her (WeaponWindow): her own window is far too small for a great sword's arc. She stands still
// all the while. Which weapon, which swings and what she says is the caller's (the Brain). Every interruption ends it at
// once through StopTween.
public partial class BodyController
{
    /// <summary>
    /// One go with a weapon: its find id and picture, the swings to do in order (names of its class's swings), how long she
    /// holds it before the first; <see cref="Shown"/> when she has it in her hands, <see cref="Struck"/> on every strike (its
    /// number), <see cref="Ended"/> when it is put away (true) or she was cut short (false).
    /// </summary>
    public sealed record WieldPlan(string Weapon, Texture2D Picture, IReadOnlyList<string> Swings, double HoldSeconds,
        Action? Shown = null, Action<int>? Struck = null, Action<bool>? Ended = null);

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
    /// <summary>The swings of a class, by name.</summary>
    public IEnumerable<string> WieldSwings(string cls) =>
        _sprite.Wielder != null && _sprite.Wielder.Classes.TryGetValue(cls, out var c) ? c.Swings.Keys : Array.Empty<string>();

    WeaponWindow WeaponWin()
    {
        if (_weaponWin != null) return _weaponWin;
        _weaponWin = new WeaponWindow(BodySprite.ArtScale);
        AddChild(_weaponWin);
        _weaponWin.Open(_win.Position);                                   // shown once, tiny and held; never hidden again
        return _weaponWin;
    }

    /// <summary>She takes the weapon out where she stands (on the ground only) and does the plan. False if she cannot right now.</summary>
    public bool Wield(WieldPlan plan)
    {
        if (!IdleOnGround || _wielding || _chaseActive || _leapActive || _tumbleActive
            || _sprite.Swinger is not { Loaded: true } rig || _sprite.Wielder is not { } data
            || !data.Weapons.TryGetValue(plan.Weapon, out var weapon) || !data.Classes.TryGetValue(weapon.Class, out var cls)
            || !_sprite.HasAnimation("swingbody_side")) return false;
        StopTween();
        _wander.Stop();
        _wielding = true;
        _wield = plan;
        WieldHeld = false;
        WieldStrikes = 0;
        WieldSwing = "";
        _lastWield = Time.GetTicksMsec() / 1000.0;
        var speed = Math.Max(0.1f, WieldSpeed);
        var right = GD.Randf() < 0.5f;
        var window = WeaponWin();
        bool Live() => _wielding && _wield == plan;

        // the rig's pixels on the desktop, and the weapon as the rig holds it now
        void Show(SwingRig.Pose pose, float alpha = 1f, float size = 1f)
        {
            _sprite.ShowSwing(pose);
            window.Set((Vector2)_win.Position + rig.Front.Position, rig.Front.Scale, rig, alpha, size);
        }

        void Begin()
        {
            if (!Live()) return;
            FacingRight = right;
            _sprite.Face(right);
            _sprite.Play(SwingBody(right));
            rig.HoldNothing();
            var sheath = data.PoseOf(rig, weapon, data.Sheath);
            var hold = data.PoseOf(rig, weapon, cls.Hold);
            _sprite.ShowSwing(sheath);
            // the window: a square about her shoulder, big enough for the weapon at arm's length in any direction and what hangs from it
            var size = plan.Picture.GetSize();
            var hang = _sprite.HangOf(plan.Weapon);
            var reach = (Math.Max(weapon.Grip.X, size.X - weapon.Grip.X) + size.Y / 2f + 28f) * BodySprite.ArtScale
                + (hang is { } h ? (h.Links * 2 + h.Charm.GetSize().Y) * BodySprite.ArtScale : 0);
            var shoulder = (Vector2)_win.Position + rig.Front.Position + rig.Front.Scale * rig.Shoulder(0);
            var half = Mathf.CeilToInt(reach);
            window.Begin(new Rect2I((Vector2I)(shoulder.Round()) - new Vector2I(half, half), new Vector2I(half * 2, half * 2)), plan.Picture, weapon.Grip, hang);
            Show(sheath, 0f, 0.4f);

            _tween = CreateTween();
            var from = sheath;
            void Move(SwingRig.Pose to, double seconds, string ease, float alphaFrom = 1f, float alphaTo = 1f, float sizeFrom = 1f, float sizeTo = 1f)
            {
                var a = from;
                _tween!.TweenMethod(Callable.From<float>(f =>
                {
                    if (!Live()) return;
                    Show(SwingRig.Blend(a, to, f, ease), Mathf.Lerp(alphaFrom, alphaTo, Mathf.Clamp(f * 2f, 0f, 1f)), Mathf.Lerp(sizeFrom, sizeTo, f));
                }), 0f, 1f, Math.Max(0.01, seconds) / speed);
                from = to;
            }
            _tween.TweenInterval(0.15);                                  // (real time: the weapon's window draws itself empty first)
            Move(hold, 0.36, "out", 0f, 1f, 0.4f, 1f);                   // out from behind her back, growing as it comes round
            _tween.TweenCallback(Callable.From(() =>
            {
                if (!Live()) return;
                WieldHeld = true;
                window.Chain.Kick(new Vector2(right ? 260f : -260f, -120f));
                plan.Shown?.Invoke();
            }));
            _tween.TweenInterval(Math.Max(0.1, plan.HoldSeconds) / speed);
            var strikes = 0;
            foreach (var name in plan.Swings)
            {
                if (!cls.Swings.TryGetValue(name, out var keys)) continue;
                var swing = name;
                _tween.TweenCallback(Callable.From(() => { if (Live()) WieldSwing = swing; }));
                foreach (var key in keys)
                {
                    Move(data.PoseOf(rig, weapon, key), key.Seconds, key.Ease);
                    if (!key.Hit) continue;
                    var number = ++strikes;
                    _tween.TweenCallback(Callable.From(() =>
                    {
                        if (!Live()) return;
                        WieldStrikes = number;
                        plan.Struck?.Invoke(number);
                    }));
                }
                Move(hold, 0.12, "out");                                 // (already there after most swings)
                _tween.TweenCallback(Callable.From(() => { if (Live()) WieldSwing = ""; }));
                _tween.TweenInterval(GD.RandRange(0.25, 0.5) / speed);
            }
            _tween.TweenCallback(Callable.From(() => { if (Live()) WieldHeld = false; }));
            Move(sheath, 0.3, "in", 1f, 1f, 1f, 0.4f);                   // back behind her
            _tween.TweenCallback(Callable.From(() => { if (Live()) window.End(); }));
            _tween.Finished += () => { if (Live()) Turn(right, true, () => FinishWield(plan)); };
        }

        Turn(right, false, Begin);
        return true;
    }

    void FinishWield(WieldPlan plan)
    {
        if (!_wielding || _wield != plan) return;
        _wielding = false;
        _wield = null;
        WieldHeld = false;
        WieldSwing = "";
        _weaponWin?.End();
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
        WieldHeld = false;
        WieldSwing = "";
        _weaponWin?.End();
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
