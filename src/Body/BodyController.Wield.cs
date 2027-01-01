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
        Func<Vector2>? DartTarget = null, float DartRadius = 0f, Action<Vector2, Vector2>? DartHit = null, DuelPlan? Duel = null, Func<Rect2>? ShotBounds = null, bool DartFixed = false, Func<bool>? ShotBlue = null, bool DartStray = false, bool Rain = false)
    {
        /// <summary>The shield on her far arm (a find id), only with a weapon that leaves that hand free. <see cref="ShieldShow"/> = the shield moves
        /// ("block", "bash") she shows before the attacks; Blocked = told when it stopped a pointer that rushed at her, Bashed = when a bash met it
        /// (the way it should go). See BodyController.Shield.cs.</summary>
        public string? Shield { get; init; }
        public IReadOnlyList<string> ShieldShow { get; init; } = Array.Empty<string>();
        public Action<Vector2>? Blocked { get; init; }
        public Action<Vector2>? Bashed { get; init; }
        /// <summary>A folding sword of light: the art whose sign lights up before the last swing of practice (null = none), and for how long before it.</summary>
        public string? LastArt { get; init; }
        public double ArtPause { get; init; } = 0.45;
    }
    /// <summary>
    /// A fight instead of the practice swings: for as many attacks (or seconds) as given she chases the place <see cref="WieldPlan.Toward"/> gives,
    /// live (<see cref="Lily.Body.Duel"/>): she runs, lunges, turns round, leaps and cuts, thrusts or spins at it, and aims every one at where it is now.
    /// </summary>
    /// <remarks>Arts = the sword's arts, OnlyArt = the one she uses whatever the pointer does (debug), Repelled = told when a pointer that rushed at her is thrown back (the way it should go).</remarks>
    public sealed record DuelPlan(int Attacks, double Seconds, SwordArts? Arts = null, string OnlyArt = "", Action<Vector2>? Repelled = null);
    // Toward = a place on the desktop she turns to face (else a random side); a gun is also aimed at it, up or down; Swept = told every frame the blade
    // is swung fast: where it is now and where it was a frame before (for a hit on something in its way); Shot = told when a gun fires: where the dart
    // leaves it and the way it flies. The dart flies on until it meets something and bounces off it and fades; DartTarget (a place on the desktop,
    // with DartRadius) is something it can hit, DartHit = told where it hit it and the way it was flying. DartStray = it is only something that may
    // be in the way: the dart is not aimed at it.

    /// <summary>A showy move begins: "leap", "spin", "rising" or "slam" with a weapon, "hook" (claw line swing), "pounce" (she may call it out).</summary>
    public event Action<string>? SpecialMove;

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
    /// <summary>Told every frame a weapon is swung fast enough to hit (for the self-test).</summary>
    public Action<WeaponWindow>? WieldSwung { get; set; }
    /// <summary>Counts the attacks she has begun, ever (a hit is told once per attack).</summary>
    public int WieldSwingNo { get; private set; }
    /// <summary>Where her near shoulder is on the desktop (px), for aiming a swing.</summary>
    public Vector2 WieldShoulder => _sprite.Swinger is { } r ? (Vector2)_win.Position + r.Front.Position + r.Front.Scale * r.Shoulder(0) : new Vector2(CentreX, _win.Position.Y);
    /// <summary>How far a weapon reaches from her shoulder (desktop px): its length and her arm.</summary>
    public float WieldReachOf(string weapon) =>
        _sprite.Wielder != null && _sprite.Wielder.Weapons.TryGetValue(weapon, out var w) ? (w.Grip.X + WieldArmReach + (w.Flail ? 12f : 0f)) * BodySprite.ArtScale : 0f;      // (a flail's beads fly out past its end)
    /// <summary>How high she can leap to fight (art px), at most; the screen's top is another limit.</summary>
    public float DuelMaxUp { get; set; } = 110f;
    /// <summary>How hard gravity pulls her in a fight's leaps (px/s²).</summary>
    public float DuelGravity { get; set; } = 2600f;
    /// <summary>How high (desktop px) she can get her feet off the ground right now: the leap's height, and not through the top of her screen.</summary>
    public float DuelLiftPx => Math.Max(0f, Math.Min(DuelMaxUp * BodySprite.ArtScale, _win.Position.Y - UsableRect().Position.Y - 2f));
    /// <summary>True if a fight with this weapon can get at <paramref name="pointer"/> from where she stands: along the ground, or by leaping up to it.</summary>
    public bool DuelReaches(string weapon, Vector2 pointer)
    {
        if (WieldReachOf(weapon) <= 0f) return false;
        var field = UsableRect();                                       // she gets about all of her screen: the air walk and the walls, ceiling and windows to kick off from
        return pointer.X >= field.Position.X && pointer.X <= field.End.X && pointer.Y >= field.Position.Y && pointer.Y <= field.End.Y;
    }
    /// <summary>
    /// The highest the pointer may be knocked to (a desktop y; smaller = higher): a little under what she can reach by leaping, so that a hit
    /// never sends it where the next attack cannot follow. A pointer that was higher already stays where it was.
    /// </summary>
    public float DuelCeiling(string weapon, float pointerY)
    {
        return pointerY;                                                          // (nothing is out of her reach any more: she follows it up the walls and across the windows)
    }
    /// <summary>The fight going on: the kind of attack she is doing now ("" = between them), how many she has begun, and whether she is in the air (for the self-test).</summary>
    public string DuelMove { get; private set; } = "";
    /// <summary>The art of a sword of light she is using in the fight (null = none), and those she has used in it, in order.</summary>
    public SwordArts.Art? DuelArt => _duel?.Art;
    public List<string> DuelArts { get; } = new();
    /// <summary>The blade has met the pointer (told by whoever tests it).</summary>
    public void DuelHit() => _duel?.Hit();
    Duel? _duel;
    /// <summary>True for a sword of light that folds open and has arts.</summary>
    public bool WieldFolds(string weapon) => _sprite.Wielder != null && _sprite.Wielder.Weapons.TryGetValue(weapon, out var w) && w.Light is { Arts.Length: > 0 };
    public int DuelSwings { get; private set; }
    public int DuelLeaps { get; private set; }
    public int DuelSpins { get; private set; }
    public int DuelTurns { get; private set; }
    public float DuelPeakUp { get; private set; }
    /// <summary>The air walk: how often she has pushed off the air itself in this fight, and how often she has come down.</summary>
    public int DuelAirSteps { get; private set; }
    public int DuelLandings { get; private set; }
    /// <summary>The surfaces: how often she kicked off one, how often she lay against one, and how many windows' sides and tops she had to use.</summary>
    public int DuelKicks { get; private set; }
    public int DuelClings { get; private set; }
    public int DuelSurfaces { get; private set; }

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
    /// <summary>The weapon's other shape (two blades joined into one), or null.</summary>
    public string? WieldOther(string weapon) => _sprite.Wielder != null && _sprite.Wielder.Weapons.TryGetValue(weapon, out var w) ? w.Other : null;
    /// <summary>The find id of a weapon's sleeping picture (null = it does not sleep).</summary>
    public string? WieldAsleep(string weapon) => _sprite.Wielder != null && _sprite.Wielder.Weapons.TryGetValue(weapon, out var w) ? w.Asleep : null;
    /// <summary>How long a heavy weapon's landing presses her down.</summary>
    public double ThumpSeconds { get; set; } = 0.22;
    /// <summary>True while a weapon that sleeps is awake in her hands (always true for the others while held).</summary>
    public bool WieldAwake { get; private set; }

    /// <summary>A living weapon looks about, and at the pointer.</summary>
    void GiveEye(WeaponWindow window, WieldRig.Weapon? weapon, bool hunting = false)
    {
        window.Eye.Pointer = () => Pointer();
        if (weapon?.Eye is { } eye) window.SetEye(BodySprite.Part(eye.File), eye.At, eye.Cell, hunting);
        else window.SetEye(null);
    }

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
        WieldStretched = 0f;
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
        foreach (var name in plan.Duel != null ? Array.Empty<string>() : plan.Swings)         // (a fight is not played from keys: it goes where the pointer is)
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
        if (Aimed(weapon.Class)) EnsureDarts(3);
        if (weapon.Class == "play") EnsureDarts(6);                        // (notes linger)
        window.CapLength = weapon.Stretch;
        window.FlashColour = DartWindow.Spells.TryGetValue(plan.Weapon, out var spell) ? spell.Glow : new Color(1f, 0.86f, 0.4f);
        var offAngle = float.NaN;                                        // (a pair's second blade follows the first a moment behind)
        var sleeps = plan.Asleep != null && weapon.Asleep != null;
        var foldSheet = sleeps && weapon.Light is { } parts ? BodySprite.Part(parts.File) : null;        // a sword of light that folds open
        var folds = foldSheet != null;
        var litSheet = !sleeps && weapon.Light is { Lit: true } glow ? BodySprite.Part(glow.File) : null;     // one whose light always runs
        double thumpAt = -1e9;
        var thump = 0f;                                                  // how hard the last landing was (0-1)
        // A gun is aimed: while she is ready with it, it is turned up or down toward the place she faces (<see cref="WieldPlan.Toward"/>), eased in
        // when she comes ready and out again when she lowers it. Elsewhere (practice) it points straight ahead.
        var gun = Aimed(weapon.Class);
        var play = weapon.Class == "play";                                 // an instrument: not aimed, its notes leave on each hit
        var played = false;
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
                want = Mathf.Clamp(Mathf.RadToDeg(DartWindow.LaunchAngle(shoulder, target, DartWindow.AmmoOf(plan.Weapon))), -45f, 80f);        // up or down, with the drop of a dart allowed for (an orb or a beam flies straight)
            }
            aim = Mathf.Lerp(aim, want, 0.2f);
            return aim * (float)mix;
        }
        var home = _win.Position;                                        // where she stands; a lunge steps forward of it and comes back
        _wieldHome = home;
        var duelArena = new Rect2I();                                    // (a fight: the stretch of her screen the weapon's window covers)
        Vector2I? duelAt = null;                                         // (a fight: where her window is, anywhere on her screen; null = by the keys)
        var duelTilt = 0f;                                               // (a fight: how she is turned to lie against a wall or the ceiling, degrees clockwise)
        bool Live() => _wielding && _wield == plan;

        // A gun follows what she aims at: if that is now on the other side of her (it moved, or she came to a stop past it), she turns round (at once,
        // and not more than a few times a second, so a pointer right above her does not make her flicker).
        double lastTurn = -1e9;
        void TurnToAim()
        {
            if (!gun || plan.Toward is not { } where)
            {
                // a horn or a baton turns to the pointer it is about to knock
                if (play && plan.DartTarget is { } mark && !plan.DartStray && (mark().X >= CentreX) != right)
                {
                    right = !right;
                    FacingRight = right;
                    _sprite.Face(right);
                    _sprite.Play(SwingBody(right));
                }
                return;
            }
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
            var shield = ShieldStep(plan, data, right);                   // (moves her far hand; a bash is a step forward)
            if (shield is { } arm) hold = hold with { Free = true, FreeAt = arm.At };
            var shove = Mathf.RoundToInt(ShieldShove * BodySprite.ArtScale) * (right ? 1 : -1);
            var k = thump * (float)Math.Clamp(1.0 - (Time.GetTicksMsec() / 1000.0 - thumpAt) / ThumpSeconds, 0.0, 1.0);
            _sprite.SetSquash(1f + 0.1f * k, 1f - 0.12f * k);            // a heavy weapon landing presses her down for a moment
            // where she is: a lunge's step and a leap's travel ahead of where she stands, and a leap's height
            _win.Position = duelAt ?? home + new Vector2I(Mathf.RoundToInt((hold.Step + hold.Fwd) * BodySprite.ArtScale) * (right ? 1 : -1),
                -Mathf.RoundToInt(hold.Up * BodySprite.ArtScale));
            if (shove != 0) _win.Position += new Vector2I(shove, 0);
            WieldUp = hold.Up;
            WieldStep = hold.Step;
            if (gun && WieldReady) TurnToAim();
            if (gun) hold = hold with { Angle = hold.Angle + AimNow() };
            // her far hand mirrors the near one, a little lower and behind
            if (weapon.Pair) hold = hold with { Free = true, FreeAt = hold.At + new Vector2(-4f, 6f) };
            window.Planted = weapon.Planted is { } spot && WieldReady && played
                ? rig.Shoulder(data.Stances[weapon.Stance].Frame) + spot : null;
            _sprite.ShowSwing(data.PoseOf(rig, hold));
            _sprite.SetRoll(Mathf.DegToRad(hold.Roll % 360f) * (right ? 1f : -1f) + Mathf.DegToRad(duelTilt));     // a forward roll: her head goes the way she faces (and the tilt is the screen's)
            rig.NearArmShown = !window.Ready;
            if (weapon.Pair)
            {
                offAngle = float.IsNaN(offAngle) ? hold.Angle : Mathf.Lerp(offAngle, hold.Angle, 0.3f);
                window.Off = (rig.FarHand, Mathf.DegToRad(offAngle - 16f));
            }
            if (shield is { } on) window.ShieldAt = (rig.FarHand, Mathf.DegToRad(on.Tilt));
            // a blade that glows only while the pointer is near
            if (weapon.Glows && WieldHeld && plan.Asleep != null)
            {
                var near = ((Vector2)Pointer() - WieldShoulder).Length() <= GlowNear * BodySprite.UiFactor;
                if (near != WieldAwake)
                {
                    window.Swap(near ? plan.Picture : plan.Asleep, near ? weapon.Grip : weapon.AsleepGrip);
                    WieldAwake = near;
                    if (near) plan.Woke?.Invoke();
                }
            }
            window.Set((Vector2)_win.Position + rig.Front.Position, rig.Front.Scale, rig, alpha, size, rig.Front.Rotation);
            if (window.Sweeping && alpha > 0.99f)
            {
                WieldSwung?.Invoke(window);
                plan.Swept?.Invoke(window.Edge, window.Before);
            }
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
            rig.Worn = weapon.Worn;
            var sheath = data.HoldOf(weapon, data.SheathOf(weapon));
            var stance = data.HoldOf(weapon, data.Stances[weapon.Stance]);
            var carry = data.HoldOf(weapon, data.Stances[weapon.Carry]);
            _sprite.ShowSwing(data.PoseOf(rig, sheath));
            // the window: a square about her shoulder, big enough for the weapon at arm's length in any direction and what hangs from it
            var size = plan.Picture.GetSize();
            var hang = _sprite.HangOf(plan.Weapon);
            var reach = (Math.Max(weapon.Grip.X, size.X - weapon.Grip.X) + size.Y / 2f + 28f) * BodySprite.ArtScale
                + (weapon.Stretch > 0 ? StretchMost * BodySprite.ArtScale : 0f)
                + (hang is { } h ? (h.Links * 2 + h.Charm.GetSize().Y) * BodySprite.ArtScale : 0);
            reach = Math.Max(reach, ShieldReach(plan, data));
            var shoulder = (Vector2)_win.Position + rig.Front.Position + rig.Front.Scale * rig.Shoulder(0);
            var half = Mathf.CeilToInt(reach + (data.Steps.Length > 0 ? data.Steps.Max(Math.Abs) : 0f) * BodySprite.ArtScale);
            var (ahead, above) = (Mathf.CeilToInt(travel * BodySprite.ArtScale), Mathf.CeilToInt(rise * BodySprite.ArtScale));   // room for a leap
            var box = new Rect2I((Vector2I)(shoulder.Round()) - new Vector2I(half + (right ? 0 : ahead), half + above), new Vector2I(half * 2 + ahead, half * 2 + above));
            if (plan.Duel != null)
            {
                // a fight goes where the pointer goes: the window is the whole stretch of her screen about her (it only lets through what is drawn, and the weapon's window is never moved mid-fight)
                var arena = UsableRect();
                var x0 = Math.Max(arena.Position.X, (int)shoulder.X - 1300);
                var x1 = Math.Min(arena.End.X, (int)shoulder.X + 1300);
                box = new Rect2I(x0, arena.Position.Y, x1 - x0, arena.Size.Y);
                duelArena = new Rect2I(x0, arena.Position.Y, x1 - x0, arena.Size.Y);
            }
            window.Begin(box, sleeps ? plan.Asleep! : plan.Picture, sleeps ? weapon.AsleepGrip : weapon.Grip, hang);
            if (litSheet != null && weapon.Light is { } lit) window.WakeLight(plan.Picture, weapon.Grip, litSheet, lit.Cell, lit.At, lit.Fps, lit.Arts, lit.Whole, 1f, lit: true);
            window.FistShown = !weapon.Bare;
            window.Worn = weapon.Worn;
            var sheet = weapon.Wave ?? weapon.Burn;
            window.SetWave(sheet is { } blows ? BodySprite.Part(blows.File) : null, sheet?.Frames ?? 1, sheet?.Fps ?? 1f, burns: weapon.Burn != null);
            if (weapon.Act is { } moves) window.SetAct(BodySprite.Part(moves.File), moves.Frames, moves.Fps);
            GiveEye(window, weapon, hunting: plan.Duel != null);
            window.Flail = weapon.Flail;
            window.Chain.Floor = weapon.Flail ? home.Y + BodySprite.FeetY - window.Position.Y : float.PositiveInfinity;     // (an anvil does not sink into the ground)
            TakeShield(plan, data, weapon, window);
            if (weapon.Held is { } holds && BodySprite.Part($"wieldpart_{holds[2..]}_00.png") is { } inHand) window.SetHeld(inHand, weapon.HeldGrip);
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
            var fight = plan.Duel != null;
            Move(carry, fight ? 0.2 + 0.1 * weapon.Weight : 0.36 + 0.25 * weapon.Weight, "out", 0f, 1f, 0.4f, 1f);   // out from behind her back, growing as it comes round: carried
            _tween.TweenCallback(Callable.From(() =>
            {
                if (!Live()) return;
                WieldHeld = true;
                WieldAwake = !sleeps;
                window.Chain.Kick(new Vector2(right ? 260f : -260f, -120f));
                plan.Shown?.Invoke();
            }));
            if (sleeps && !weapon.Glows)
            {
                var wakes = Callable.From(() =>                         // in her hands it wakes
                {
                    if (!Live()) return;
                    if (folds) window.WakeLight(plan.Picture, weapon.Grip, foldSheet!, weapon.Light!.Value.Cell, weapon.Light.Value.At, weapon.Light.Value.Fps, weapon.Light.Value.Arts, weapon.Light.Value.Whole, speed);
                    else window.Swap(plan.Picture, weapon.Grip);
                    WieldAwake = true;
                    plan.Woke?.Invoke();
                });
                if (weapon.Start != null && data.Attacks.TryGetValue(weapon.Start, out var starts))
                    foreach (var key in starts)                          // (a saw: by its starter)
                    {
                        Move(data.HoldOf(weapon, key), key.Seconds, key.Ease);
                        if (key.Hit) _tween.TweenCallback(wakes);
                    }
                else
                {
                    Rest(0.5);
                    _tween.TweenCallback(wakes);
                }
                if (folds) Rest(LightBlade.WakeSeconds);                  // (she watches it open)
            }
            Rest(Math.Max(0.1, plan.HoldSeconds));
            var shift = fight ? 0.14 + 0.1 * weapon.Weight : 0.26 + 0.3 * weapon.Weight;    // from carrying it to ready, and back afterwards
            _tween.TweenCallback(Callable.From(() => { if (Live()) { WieldReady = true; readyAt = Time.GetTicksMsec() / 1000.0; } }));
            Move(stance, shift, "out");
            if (!fight) Rest(0.2 + 0.2 * weapon.Weight);
            if (!fight && _shield != null)
                foreach (var move in plan.ShieldShow)                      // (practice: the shield first)
                {
                    var what = move;
                    _tween.TweenCallback(Callable.From(() => { if (Live()) StartShieldMove(what); }));
                    Rest(0.65);
                }
            var strikes = 0;
            var begun = plan.Swings.Count(n => !data.Attacks.ContainsKey(n));
            foreach (var name in fight ? (IEnumerable<string>)Array.Empty<string>() : plan.Swings)
            {
                if (!data.Attacks.TryGetValue(name, out var keys)) continue;
                var swing = name;
                var showsArt = folds && plan.LastArt != null && ++begun == plan.Swings.Count;      // (its last move: with an art)
                if (showsArt)
                {
                    _tween.TweenCallback(Callable.From(() => { if (Live()) window.Light.StartArt(plan.LastArt!); }));
                    Rest(plan.ArtPause);
                }
                _tween.TweenCallback(Callable.From(() =>
                {
                    if (!Live()) return;
                    TurnToAim();
                    WieldSwing = swing;
                    WieldSwingNo++;
                    played = true;
                    if (SpecialName(swing) is { } special) SpecialMove?.Invoke(special);
                }));
                var air = 0f;
                var lift = Lift(keys);
                foreach (var key in keys)
                {
                    var fast = key.Arc || key.Hit;
                    var (stuck, wave) = (key.Stuck, key.Wave);
                    _tween.TweenCallback(Callable.From(() =>
                    {
                        if (!Live()) return;
                        window.TrailOn = fast && !gun && !play;          // (a gun leaves no smear)
                        window.Stuck = stuck ? window.Stuck ?? window.PlaceNow : null;      // she lets go of it: it stays where it stands
                        if (wave == 0 || !fast) window.Wave = wave;       // (the banner blows from the moment the pole is in the ground)
                    }));
                    var hold = data.HoldOf(weapon, key);
                    var longer = key.Up > 0 || air > 0 ? Mathf.Sqrt(lift) : 1f;      // a higher leap takes longer
                    Move(hold with { Up = hold.Up * lift }, key.Seconds * longer, key.Ease, arc: key.Arc);
                    // it comes down on the ground: the weapon's point (a heavy one), or she herself out of a leap
                    var hard = Math.Max(key.Hit && (key.Of == "slam" || key.Wave > 0) ? weapon.Weight : 0f, air > 8f && key.Up <= 0f ? Math.Max(weapon.Weight, 0.45f) : 0f);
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
                            window.Thump(hard, wave > 0);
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
                        if (play && weapon.Muzzle is { } mouth)
                        {
                            var from = window.MuzzleNow(mouth);
                            LaunchDart(from, plan);
                            plan.Shot?.Invoke(from);
                            // the storm song: a little rain cloud goes to hang over the pointer
                            if (swing == "storm" && number == 3 && plan.Rain) LaunchRain(from);
                        }
                        plan.Struck?.Invoke(number);
                    }));
                    // the pole shoots out at the thrust, pokes, and comes back
                    if (weapon.Stretch > 0 && key.Hit && swing == "spear_thrust")
                    {
                        var pose = from;
                        var length = 0f;
                        _tween.TweenCallback(Callable.From(() => { if (Live()) length = StretchTo(window, plan); }));
                        _tween.TweenMethod(Callable.From<float>(f =>
                        {
                            if (!Live()) return;
                            window.Stretch = length * (f < 0.35f ? f / 0.35f : f < 0.6f ? 1f : (1f - f) / 0.4f);
                            WieldStretched = Math.Max(WieldStretched, window.Stretch);
                            Show(pose);
                            if (window.Stretch > 1f) plan.Swept?.Invoke(window.Edge, window.Before);
                        }), 0f, 1f, 0.55 / speed);
                    }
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
                _tween.TweenCallback(Callable.From(() => { if (Live()) { WieldSwing = ""; window.Light.EndArt(); } }));
                Rest(GD.RandRange(0.25, 0.5) + 0.3 * weapon.Weight);
            }

            // the end of it: lowered to how she carries it, put away behind her back, and she turns to the front again
            void Close()
            {
                _tween!.TweenCallback(Callable.From(() => { if (Live()) { WieldReady = false; loweredAt = Time.GetTicksMsec() / 1000.0; } }));
                Move(carry, shift, "out");
                Rest(0.3);
                if (sleeps && !weapon.Glows)
                {
                    if (folds)                                               // the beam goes in and the halves close
                    {
                        _tween.TweenCallback(Callable.From(() => { if (Live()) window.Light.Shut(); }));
                        Rest(LightBlade.WakeSeconds);
                    }
                    _tween.TweenCallback(Callable.From(() =>                 // and goes dark again before it is put away
                    {
                        if (!Live()) return;
                        if (folds) window.RestLight(plan.Asleep!, weapon.AsleepGrip);
                        else window.Swap(plan.Asleep!, weapon.AsleepGrip);
                        WieldAwake = false;
                    }));
                    Rest(folds ? 0.1 : 0.35);
                }
                _tween.TweenCallback(Callable.From(() => { if (Live()) { WieldHeld = false; window.Eye.Closing = true; } }));
                Move(sheath, 0.3 + 0.2 * weapon.Weight, "in", 1f, 1f, 1f, 0.4f);   // back behind her
                _tween.TweenCallback(Callable.From(() => { if (Live()) { window.End(); (rig.NearArmShown, rig.Worn) = (true, false); } }));
                _tween.Finished += () => { if (Live()) Turn(right, true, () => FinishWield(plan)); };
            }

            if (!fight) { Close(); return; }

            // The fight: one long stretch driven every frame by <see cref="Duel"/>, which is told where she and the pointer are and
            // answers with the pose and the way to run. When it is over the tween is replaced by the ordinary way out (Close).
            var cfg = plan.Duel!;
            var scale = BodySprite.ArtScale;
            var screen = ScreenAtX(CentreX);                                // her screen: its floor, its walls and its ceiling are hers to use, and so are the windows on it
            var maxUp = Math.Max(0f, DuelMaxUp * scale);
            var clear = Math.Max(0f, (WieldArmReach + weapon.Grip.X - WieldMiddleHeight + 6f) * scale * 1.1f);
            var canSpin = weapon.Attacks.Any(a => a is "jump_circle" or "front_circle");
            var canThrust = weapon.Attacks.Any(a => a is "thrust" or "jab" or "long_thrust" or "spear_thrust" or "stab" or "lunge_stab" or "point_thrust" or "front_thrust");
            var bodySize = _win.Size;
            var middle0 = new Vector2(_win.Position.X + bodySize.X / 2f, _win.Position.Y + bodySize.Y / 2f);
            var shoulder0 = WieldShoulder;
            var floorWinY = home.Y;
            var duel = new Duel(new Duel.Spec(WieldReachOf(plan.Weapon), WieldArmReach * scale, weapon.Weight, weapon.Class == "one", DuelGravity, maxUp,
                WalkSpeed * 2.8f, canSpin ? clear : 0f, canThrust, canSpin, Math.Max(1, cfg.Attacks), (float)cfg.Seconds, stance.Angle,
                BodySprite.FeetY - bodySize.Y / 2f, (shoulder0.X - middle0.X) * (right ? 1f : -1f), middle0.Y - shoulder0.Y,
                Math.Max(screen.Position.X, duelArena.Position.X), screen.Position.Y, Math.Min(screen.End.X, duelArena.End.X), home.Y + BodySprite.FeetY),
                new System.Numerics.Vector2(middle0.X, middle0.Y), right);
            duel.Arts = folds ? cfg.Arts : null;
            duel.OnlyArt = cfg.OnlyArt;
            _duel = duel;
            DuelArts.Clear();
            DuelMove = "";
            DuelSwings = DuelLeaps = DuelSpins = DuelTurns = 0;
            DuelPeakUp = 0f;
            DuelAirSteps = DuelLandings = DuelKicks = DuelClings = 0;
            var surfaces = new List<Surf>();
            var surfacesAt = -1e9;
            void LookAround(double now)
            {
                if (now - surfacesAt < 0.25) return;
                surfacesAt = now;
                surfaces.Clear();
                foreach (var id in _sensor.StandableWindows(screen.Position.Y + 40))
                {
                    if (!_sensor.TryGetBounds(id, out var r) || r.Width < 100 || r.X > screen.End.X || r.Right < screen.Position.X) continue;
                    var (x0, x1) = (Math.Max(r.X, screen.Position.X), Math.Min(r.Right, screen.End.X));
                    if (_sensor.IsTopEdgeVisible(id, (x0 + x1) / 2)) surfaces.Add(new Surf(new(x0, r.Y), new(x1, r.Y), new(0f, -1f)));       // its top: a place to stand
                    if (r.Height < 40 || r.Width >= screen.Size.X * 0.95f) continue;                                                       // (a thin ledge or a window as big as the screen has no sides of its own)
                    if (r.X > screen.Position.X + 40) surfaces.Add(new Surf(new(r.X, r.Y), new(r.X, Math.Min(r.Bottom, screen.End.Y)), new(-1f, 0f)));
                    if (r.Right < screen.End.X - 40) surfaces.Add(new Surf(new(r.Right, r.Y), new(r.Right, Math.Min(r.Bottom, screen.End.Y)), new(1f, 0f)));
                    if (r.Bottom < screen.End.Y - 80) surfaces.Add(new Surf(new(x0, r.Bottom), new(x1, r.Bottom), new(0f, 1f)));            // its underside: a ceiling
                    if (surfaces.Count > 36) break;
                }
                duel.Surfaces = surfaces;
                DuelSurfaces = surfaces.Count;
            }
            var stepNow = (float)stance.Step;
            var frameNow = stance.Frame;
            var frameAt = 0.0;
            var lastPose = stance;
            var carryX = 0f;
            var last = 0.0;
            var closed = false;
            void Over()
            {
                if (closed || !Live()) return;
                closed = true;
                Callable.From(() =>                                      // (not from inside the tween's own step)
                {
                    if (!Live()) return;
                    _tween!.Kill();
                    _tween = CreateTween();
                    window.TrailOn = false;
                    window.Light.EndArt();
                    window.BladeReach = 1f;
                    _duel = null;
                    home = new Vector2I(_win.Position.X - (int)Math.Round(stepNow * scale) * (right ? 1 : -1), floorWinY);       // down on the floor, where she came to a stop
                    _wieldHome = home;
                    duelAt = null;
                    duelTilt = 0f;
                    from = lastPose with { Roll = 0f, Fwd = 0f, Up = 0f };  // she settles from the pose she is in into how she carries it: no jump
                    Move(stance, 0.18 + 0.12 * weapon.Weight, "out");
                    Close();
                }).CallDeferred();
            }
            void Fight()
            {
                if (!Live() || closed) return;
                var now = Time.GetTicksMsec() / 1000.0;
                var dt = last <= 0.0 ? 0.016f : (float)Math.Clamp(now - last, 0.001, 0.05) * speed;
                last = now;
                var at = plan.Toward?.Invoke() ?? new Vector2I(CentreX, (int)WieldShoulder.Y);
                LookAround(now);
                duel.Step(dt, new System.Numerics.Vector2(at.X, at.Y));
                if (duel.ArtBegan)
                {
                    DuelArts.Add(duel.Art!.Id);
                    window.Light.StartArt(duel.Art.Id);
                }
                else if (duel.Art == null) window.Light.EndArt();
                window.BladeReach = duel.Art?.Reach ?? 1f;
                if (duel.Repelled)
                {
                    var off = new Vector2(at.X, at.Y) - WieldShoulder;
                    cfg.Repelled?.Invoke(off.LengthSquared() > 1f ? off.Normalized() : new Vector2(right ? 1f : -1f, 0f));
                }
                if (duel.Turned)
                {
                    right = duel.Right;
                    FacingRight = right;
                    _sprite.Face(right);
                    _sprite.Play(SwingBody(right));
                    DuelTurns++;
                }
                if (duel.Started)
                {
                    WieldSwingNo++;
                    WieldStrikes++;
                    DuelSwings++;
                    if (duel.Move == Duel.Kind.Spin) DuelSpins++;
                    plan.Struck?.Invoke(WieldStrikes);
                    if (duel.Move == Duel.Kind.Spin) SpecialMove?.Invoke("spin");
                    else if (duel.Up > 20f * scale) SpecialMove?.Invoke("leap");
                }
                DuelLeaps = duel.Jumps;
                DuelKicks = duel.Kicks;
                DuelClings = duel.Clings;
                var attacking = duel.Now is Duel.Phase.Windup or Duel.Phase.Strike or Duel.Phase.Follow;
                WieldSwing = attacking ? duel.Move.ToString().ToLowerInvariant() : "";
                DuelMove = WieldSwing;
                DuelPeakUp = Math.Max(DuelPeakUp, duel.Up / scale);
                duelTilt = duel.Tilt;
                // a crouch and a landing press her down; a landing throws up dust
                if (duel.Crouching) { thump = 0.6f; thumpAt = now; }
                if (duel.Stepped)                                        // a push-off: a puff under her feet (or the wall), harder from the air (she kicks off nothing)
                {
                    window.Puff(new Vector2(duel.StepAt.X, duel.StepAt.Y), duel.KickedOff ? 0.5f : duel.SteppedInAir ? 0.55f : 0.3f);
                    if (duel.SteppedInAir) DuelAirSteps++;
                }
                if (duel.Landed)
                {
                    DuelLandings++;
                    thump = duel.LandHard;
                    thumpAt = now;
                    window.Thump(duel.LandHard);
                    window.Chain.Kick(new Vector2(0, -200f * duel.LandHard));
                }                // the pose: her own (the blade at the angle the duel says, the arm stretched toward it), blended in from the stance
                // The body still follows the blade, but never flips back and forth: one stays for a moment (a body picture cannot be blended, so a
                // change every frame would flicker), and the step it leans by eases.
                var asked = duel.Frame >= 0 ? duel.Frame : duel.Blade >= 65f ? 5 : duel.Blade <= -20f ? 6 : 4;
                if (duel.Mix < 0.5f) asked = stance.Frame;
                if (asked != frameNow && (duel.Frame >= 0 || now - frameAt >= 0.1 + 0.05 * weapon.Weight)) { frameNow = asked; frameAt = now; }
                var want = frameNow >= 0 && frameNow < data.Steps.Length ? data.Steps[frameNow] : 0f;
                stepNow = Mathf.Lerp(stepNow, want, 1f - Mathf.Exp(-22f * dt));
                var rad = Mathf.DegToRad(duel.Blade);
                var own = new WieldRig.Hold(frameNow, new Vector2(-Mathf.Cos(rad), -Mathf.Sin(rad)) * WieldArmReach * duel.Arm, duel.Blade, weapon.Class == "one", data.FreeHand);
                var pose = WieldRig.Blend(stance, own, duel.Mix, "linear");
                window.TrailOn = duel.Trail;
                lastPose = pose with { Up = 0f, Step = stepNow, Fwd = 0f, Roll = duel.Roll };
                duelAt = new Vector2I(Mathf.RoundToInt(duel.C.X - bodySize.X / 2f + stepNow * scale * (right ? 1f : -1f)), Mathf.RoundToInt(duel.C.Y - bodySize.Y / 2f - duel.Bob));
                _wieldHome = new Vector2I(duelAt.Value.X, floorWinY);
                Show(lastPose, 1f, 1f);
                if (duel.Done) Over();
            }
            _tween.TweenCallback(Callable.From(() => { last = 0.0; }));
            _tween.TweenMethod(Callable.From<float>(_ => Fight()), 0f, 1f, cfg.Seconds + 12.0);
            _tween.TweenCallback(Callable.From(Over));                   // (it never got that far: but if it did, it ends here)
        }

        if (plan.Duel != null && _sprite.IsSideAnimation) Begin();      // (she came up to the pointer in her side view: no turn first)
        else Turn(right, false, Begin);
        return true;
    }

    static string? SpecialName(string swing) => swing switch
    {
        "jump_slash" or "front_leap" => "leap", "jump_circle" or "front_circle" => "spin", "rising_cut" or "front_lift" => "rising", "heavy" => "slam", "plant_wave" => "plant", _ => null,
    };

    /// <summary>True for a weapon that is aimed and shoots: a gun, or a staff that casts.</summary>
    public static bool Aimed(string cls) => cls is "gun" or "cast";
    /// <summary>True for a weapon that takes on the pointer from a way off: an aimed one, or an instrument with what it sends out.</summary>
    public static bool Ranged(string cls) => Aimed(cls) || cls == "play";
    /// <summary>How near (desktop px at normal size) the pointer must be for a glowing blade to light up.</summary>
    public float GlowNear { get; set; } = 320f;
    /// <summary>The most a stretching pole stretches (art px), and how far it went this time (for the self-test).</summary>
    public float StretchMost { get; set; } = 220f;
    public float WieldStretched { get; private set; }

    /// <summary>How far to stretch: to the pointer if it is ahead of her and about level with the pole, else a short way for the joy of it.</summary>
    float StretchTo(WeaponWindow window, WieldPlan plan)
    {
        var blade = window.Edge;
        var along = blade.Tip - blade.Fist;
        if (along.Length() < 1f) return 0f;
        var to = (Vector2)Pointer() - blade.Tip;
        var ahead = to.Dot(along.Normalized());
        var off = Math.Abs(to.Cross(along.Normalized()));
        var most = StretchMost * BodySprite.ArtScale;
        var reach = ahead > 0f && ahead <= most && off <= 40f * BodySprite.UiFactor ? ahead + 8f : 60f * BodySprite.ArtScale;
        return Math.Min(StretchMost, reach / BodySprite.ArtScale);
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
        if (plan.DartTarget is { } where && !plan.DartStray)                                         // aimed: not the way the barrel kicks, but the way that lands on it
        {
            var target = where();
            var angle = DartWindow.LaunchAngle(shot.At, target, DartWindow.AmmoOf(plan.Weapon));
            dir = new Vector2((target.X >= shot.At.X ? 1f : -1f) * Mathf.Cos(angle), -Mathf.Sin(angle));
        }
        var pointer = plan.DartTarget;
        var ammo = DartWindow.AmmoOf(plan.Weapon);
        var aimed = plan.DartTarget != null && !plan.DartStray;
        dart.Flung = aimed;                                               // (a note thrown at the pointer flies, one played into the air floats)
        if (DartWindow.Tunes.TryGetValue(plan.Weapon, out var tune)) dart.Tint = (tune.A, tune.B);
        if (ammo is DartWindow.Ammo.Note or DartWindow.Ammo.Spark && !aimed)
        {
            // they float up and a little ahead, no two the same way; the lute's serenade drifts at the pointer
            var ahead = shot.Dir.X >= 0f ? 1f : -1f;
            dir = new Vector2(ahead * (float)GD.RandRange(0.1, 0.9), -1f).Normalized();
            if (plan.Weapon == "w_lute") dir = ((Vector2)Pointer() - shot.At).Normalized();
        }
        if (DartWindow.Spells.TryGetValue(plan.Weapon, out var colours)) dart.Spell = colours;
        var (special, puff) = PrepareSpell(dart, plan.Weapon, ref dir, aimed);
        if (special is { Look: "dot" } && _darts.Any(d => d.DotLeads)) return;                                 // (the pointer is running after it: she keeps the button down)
        dart.SpellSize = DartWindow.IsWand(plan.Weapon) ? 0.7f : 1f;
        dart.Lightning = DartWindow.IsLightning(plan.Weapon);
        if (plan.DartFixed && pointer != null) { var spot = pointer(); pointer = () => spot; }      // (the place it was aimed at, and not where that is by the time it arrives)
        dart.Launch(shot.At, dir, plan.ShotBounds?.Invoke() ?? new Rect2(area.Position, area.Size), pointer, plan.DartRadius, (at, dir) =>
        {
            DartsLanded++;
            SpellLanding = special;                                      // (whose spell it is: a borrowed one hits as the wand it is borrowed from)
            plan.DartHit?.Invoke(at, dir);
            SpellLanding = null;
        }, DartWindow.AmmoOf(plan.Weapon), plan.ShotBlue?.Invoke());
        if (special is { Look: "dot" }) foreach (var other in _darts) if (other != dart) other.DotOut();      // (one wand, one dot: the last one goes out)
        if (puff) dart.Fizzle();
    }

    /// <summary>How many rain clouds she has called (for the self-test).</summary>
    public int RainClouds { get; private set; }

    void LaunchRain(WeaponWindow.Shot shot)
    {
        var cloud = _darts.FirstOrDefault(d => !d.Busy && d.Prepared);
        if (cloud == null) { EnsureDarts(_darts.Count + 1); return; }
        var area = UsableRect();
        cloud.Tint = (Colors.White, Colors.White);
        RainClouds++;
        cloud.Launch(shot.At, Vector2.Up, new Rect2(area.Position, area.Size), () => (Vector2)Pointer(), 0f, null, DartWindow.Ammo.Rain);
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
        DropShield();
        WieldHeld = false;
        WieldAwake = false;
        WieldReady = false;
        WieldSwing = "";
        DuelMove = "";
        _duel = null;
        _weaponWin?.End();
        if (_sprite.Swinger != null) (_sprite.Swinger.NearArmShown, _sprite.Swinger.Worn) = (true, false);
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
