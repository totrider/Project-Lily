using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// Spar: with a weapon she has forged she goes up to the pointer, turns to face it and swings (the swings are the practice ones,
/// BodyController.Wield). The blade is swept against the pointer every frame it is swung fast: where it touches the pointer, the pointer
/// is knocked away, along the cut and harder the heavier the weapon (a great sword sends it flying). Once per attack; an attack that
/// finds nothing is a miss, and she says so after the last. Cheeky and Gremlin only, never in streamer mode; the urge 'spar' builds like the others.
/// Needs a signed contract, like all mischief.
/// </summary>
public partial class Brain
{
    /// <summary>How close (px) the blade must come to the pointer to hit it.</summary>
    public float MeleeRadius { get; set; } = 36f;
    /// <summary>How far the lightest weapon knocks the pointer (times <see cref="FlickPixels"/>), and how much more a weight of 1 adds.</summary>
    public float MeleeFlick { get; set; } = 0.9f;
    public float MeleeFlickWeight { get; set; } = 1.6f;
    /// <summary>How far (px) from the pointer she stands, at least, to play at it.</summary>
    public float InstrumentStandOff { get; set; } = 180f;

    /// <summary>What happened with the last go: "hit", "miss" or "" (none yet), how often she has hit the pointer, and her last line.</summary>
    public string LastMeleeEvent { get; private set; } = "";
    public int MeleeHits { get; private set; }
    public string LastMeleeLine { get; private set; } = "";
    /// <summary>The weapon of the go going on or the last one.</summary>
    public Finds.Find? LastMeleeWeapon { get; private set; }

    /// <summary>The closest the blade came to the pointer in the last go (px), and where the pointer was.</summary>
    public float MeleeClosest { get; private set; } = float.MaxValue;
    bool _melee;                  // a spar is going on (from the walk to the pointer until the weapon is away)
    int _meleeAttempt, _meleeHitNo = -1, _meleeLanded;
    string _meleeClass = "one";
    bool _meleeForce;             // debug: whatever the mischief choice, and the weapon may be lent

    List<Finds.Find> MeleeWeapons(bool lend) =>
        Finds.All.Where(f => f.Made && (lend || Collection.Count(f.Id) > 0) && _body.WieldClass(f.Id) != null && BodySprite.FindPicture(f.Id) != null).ToList();

    /// <summary>Why she may not spar, or "" if she may.</summary>
    string MeleeBlocked(bool lend)
    {
        if (Active == null) return "contract not signed (tick 'pretend' in the debug window)";
        if (StreamerOn) return "streamer mode is on: she leaves the pointer alone";
        if (!Pesters && !_meleeForce) return "mischief is Angelic";
        if (_busy || _melee || CordOut || PointerStuck) return "she is already busy";
        if (!_body.CanAct || _body.State != BodyController.BodyState.Ground || !_body.IdleOnGround) return "she is busy (or not on the ground)";
        if (_sensor.IsFullscreen(_sensor.GetForeground())) return "a fullscreen window is in front";
        if (OtherScreenOfPointer() != null) return "the pointer is on another monitor";
        if (MeleeWeapons(lend).Count == 0) return lend ? "there is no weapon she can hold" : "she has made no weapon she can swing";
        return "";
    }

    /// <summary>The weapon she takes for a pointer this far above or below her shoulder: one that reaches it (null = none does).</summary>
    Finds.Find? MeleePick(List<Finds.Find> pool, Vector2 pointer)
    {
        var fits = pool.Where(f => BodyController.Ranged(_body.WieldClass(f.Id) ?? "") || _body.DuelReaches(f.Id, pointer)).ToList();     // (a gun or an instrument stands back as far as it needs to; a blade may leap)
        if (fits.Count == 0) return null;
        if (fits.Count > 1 && LastMeleeWeapon != null) fits.RemoveAll(f => f.Id == LastMeleeWeapon.Id);
        return fits[_rng.RandiRange(0, fits.Count - 1)];
    }

    /// <summary>She goes to the pointer and swings at it. Returns what happened, in words.</summary>
    public string TryMelee(Finds.Find? forced = null, string move = "")
    {
        var lend = forced != null || _meleeForce;
        var why = MeleeBlocked(lend);
        if (why.Length > 0) return "she does not: " + why;
        var p = _body.Pointer();
        var gap = Math.Abs(p.Y - _body.WieldShoulder.Y);
        var pointer = new Vector2(p.X, p.Y);
        var weapon = forced ?? MeleePick(MeleeWeapons(lend), pointer);
        if (weapon == null) return "she does not: the pointer is out of reach of every weapon she has";
        if (_body.WieldClass(weapon.Id) is not { } cls || !BodyController.Ranged(cls) && !_body.DuelReaches(weapon.Id, pointer)) return "she does not: the pointer is out of reach of that weapon";
        _melee = true;
        _busy = true;
        _meleeClass = cls;
        if (BodyController.Ranged(cls)) _body.EnsureDarts(cls == "play" ? 6 : 3);                  // (the darts' windows get ready while she walks up)
        var attempt = ++_meleeAttempt;
        var shield = ShieldFor(weapon.Id);
        var within = Math.Max(40.0, _body.WieldReachOf(weapon.Id) * (BodyController.Ranged(cls) ? 0.9 : 1.1));       // near enough to start (a blade closes the rest with a lunge or a leap; a gun shoots from further off)
        if (cls == "play") within = Math.Max(within, InstrumentStandOff * BodySprite.UiFactor);      // (she plays at it, not into it)
        if (BodyController.Ranged(cls)) within = Math.Max(within, gap * 1.2);                  // and far enough back that she need not aim steeply
        void Over() { if (attempt == _meleeAttempt) { _melee = false; _busy = false; } }
        var started = _body.Chase(() => _body.Pointer().X, within, ChaseMaxSeconds, null, ok =>
        {
            if (attempt != _meleeAttempt || !_melee) return;
            if (!ok || !BeginMelee(weapon, move, Over, shield)) Over();
        }, endInSide: true, speed: StealApproachSpeed);
        if (!started) { Over(); return "she cannot move now"; }
        return $"she goes up to the pointer with {weapon.Name}{(shield != null ? " and " + shield.Name : "")} ({cls})";
    }

    bool BeginMelee(Finds.Find weapon, string move, Action over, Finds.Find? shield = null)
    {
        if (_body.Asleep) return false;
        if (_body.WieldClass(weapon.Id) is not { } cls || BodySprite.FindPicture(weapon.Id) is not { } picture) return false;
        var line = shield != null && (_shieldForce != null || _rng.Randf() < 0.5f) ? Finds.FightLine(shield, "one", _rng.Randf) : Finds.FightLine(weapon, cls, _rng.Randf);
        var seconds = 0.8 + line.Length * 0.045;                          // (how long the line stays up)
        var swings = move.Length > 0 && _body.WieldAttacks(weapon.Id).Contains(move) ? new List<string> { move } : SwingsFor(weapon.Id);
        // A blade is a fight, not practice: no long carrying while she talks, and the line is said as she fights. How many attacks: a great weapon
        // fewer, a light one more; the seconds are only the limit.
        var great = _body.WieldClass(weapon.Id) == "great";
        var fight = BodyController.Ranged(cls) ? null : new BodyController.DuelPlan(great ? _rng.RandiRange(3, 5) : _rng.RandiRange(5, 8), 14.0,
            _body.WieldFolds(weapon.Id) ? Arts : null, _onlyArt, away => ArtRepels(away));
        _onlyArt = "";
        var asleep = _body.WieldAsleep(weapon.Id) is { } sleeping ? BodySprite.FindPicture(sleeping) : null;
        _meleeHitNo = -1;
        _meleeLanded = 0;
        MeleeClosest = float.MaxValue;
        LastMeleeEvent = "";
        var plan = new BodyController.WieldPlan(weapon.Id, picture, swings, fight != null ? 0.05 : seconds, Asleep: asleep, Duel: fight,
            Toward: () => _body.Pointer(),
            Swept: BodyController.Ranged(cls) ? null : (now, before) => MeleeSweep(weapon, now, before),
            DartTarget: BodyController.Ranged(cls) ? () => { var p = _body.Pointer(); return new Vector2(p.X, p.Y); } : null,
            DartRadius: BodyController.Ranged(cls) ? MeleeRadius * Lily.Body.BodySprite.UiFactor : 0f,
            DartHit: BodyController.Ranged(cls) ? (at, dir) => MeleeDartHit(weapon, at, dir) : null,
            Rain: cls == "play",                                              // (the ocarina's storm; never with a fullscreen window: she would not be sparring)
            Shown: () =>
            {
                LastWield = weapon;
                LastMeleeWeapon = weapon;
                LastWieldLine = line;
                if (line.Length > 0) { LastMeleeLine = line; _bubble.Say(line, seconds + 0.4); }
            },
            Ended: done =>
            {
                over();
                if (!done) return;
                Practise(Skills.Combat, "fight");
                Practise(Skills.Combat, "hit", Math.Min(_meleeLanded, 6));
                if (BodyController.Ranged(cls) && _meleeLanded == 0 && _body.DartsInFlight > 0) { WaitForDart(weapon, cls); return; }     // a dart may still be on its way
                if (_meleeLanded == 0)
                {
                    LastMeleeEvent = "miss";
                    var miss = Finds.MissLine(weapon, cls, _rng.Randf);
                    if (miss.Length > 0) { LastMeleeLine = miss; SayAfter(miss, 4); }
                    Face("poke_miss");
                }
            });
        return _body.Wield(WithShield(plan, shield, spar: true));
    }

    /// <summary>The blade has moved from <paramref name="before"/> to <paramref name="now"/>: does it meet the pointer on the way?</summary>
    void MeleeSweep(Finds.Find weapon, WeaponWindow.Blade now, WeaponWindow.Blade before)
    {
        if (!_melee || _meleeHitNo == _body.WieldSwingNo) return;
        var p = _body.Pointer();
        var pointer = new Vector2(p.X, p.Y);
        var touched = false;
        var art = _body.DuelArt;                                         // (a sword of light: what the sign in its ring does for this attack)
        for (var i = 0; i <= 4 && !touched; i++)                         // the fast swing is a few frames' jump: look in between as well
        {
            var t = i / 4f;
            var a = before.Fist.Lerp(now.Fist, t);
            var b = before.Tip.Lerp(now.Tip, t);
            var near = Geometry2D.GetClosestPointToSegment(pointer, a, b);
            MeleeClosest = Math.Min(MeleeClosest, near.DistanceTo(pointer));
            touched = near.DistanceTo(pointer) <= MeleeRadius * Lily.Body.BodySprite.UiFactor * (art?.Near ?? 1f);
        }
        if (!touched) return;
        _meleeHitNo = _body.WieldSwingNo;
        _meleeLanded++;
        MeleeHits++;
        DropCoins();
        var along = now.Tip - before.Tip;                               // the way the cut was going, and the way away from her
        var away = pointer - _body.WieldShoulder;
        var ahead = new Vector2(_body.FacingRight ? 1 : -1, 0);
        var dir = (along.LengthSquared() > 1f ? along.Normalized() : Vector2.Zero) + (away.LengthSquared() > 1f ? away.Normalized() : ahead);
        dir = dir.LengthSquared() > 0.01f ? dir.Normalized() : ahead;
        // A rising cut must not send the pointer up out of her reach: it goes along the ground (away from her) and, at most, a little up; down is fine.
        // And wherever it goes, it stays within what she can follow with a leap.
        var sideways = away.X != 0f ? Math.Sign(away.X) : (_body.FacingRight ? 1 : -1);
        dir = new Vector2(Math.Abs(dir.X) < 0.25f ? sideways * 0.8f : dir.X, Math.Min(dir.Y, 0.15f));
        dir = dir.Normalized();
        _body.DuelHit();
        Flick(dir, (MeleeFlick + MeleeFlickWeight * _body.WieldWeight(weapon.Id)) * (art?.Knock ?? 1f), _body.DuelCeiling(weapon.Id, pointer.Y));
        LastMeleeEvent = "hit";
        var hit = Finds.HitLine(weapon, _meleeClass, _rng.Randf);
        if (hit.Length > 0) { LastMeleeLine = hit; SayAfter(hit, 2); }
        Face("poke_hit");
    }

    /// <summary>
    /// A shot has hit the pointer (a foam dart, a spell, or what an instrument sends; it flies on until it meets something): a knock, along its way.
    /// Every one of a burst can land.
    /// </summary>
    void MeleeDartHit(Finds.Find weapon, Vector2 at, Vector2 dir)
    {
        _meleeLanded++;
        MeleeHits++;
        DropCoins();
        if (weapon.Id == "w_war_horn") Shake(); else GunHit(weapon, at, dir);       // (the horn's blast rattles it where it is)
        LastMeleeEvent = "hit";
        if (_meleeHitNo == _body.WieldSwingNo) return;                  // (she says her line once an attack)
        _meleeHitNo = _body.WieldSwingNo;
        var hit = Finds.HitLine(weapon, _meleeClass, _rng.Randf);
        if (hit.Length > 0) { LastMeleeLine = hit; SayAfter(hit, 2); }
        Face("poke_hit");
    }

    /// <summary>She has put the gun away with a dart still flying: she waits a moment before she decides it was a miss.</summary>
    void WaitForDart(Finds.Find weapon, string cls)
    {
        var attempt = _meleeAttempt;
        var timer = GetTree().CreateTimer(1.2);
        timer.Timeout += () =>
        {
            if (attempt != _meleeAttempt || _meleeLanded > 0) return;
            LastMeleeEvent = "miss";
            var miss = Finds.MissLine(weapon, cls, _rng.Randf);
            if (miss.Length > 0) { LastMeleeLine = miss; SayAfter(miss, 4); }
            Face("poke_miss");
        };
    }

    /// <summary>Debug: she goes after the pointer with a weapon now (lent if she has not made it): <paramref name="what"/> = a weapon's id, "small" / "great" or "" for one of hers.</summary>
    public string DebugMelee(string what = "", string move = "")
    {
        _meleeForce = true;
        try
        {
            if (DebugShield(what) is { } shield)
            {
                _shieldForce = shield;
                what = ShieldPartner(blade: true);
            }
            Finds.Find? forced = null;
            if (IsWeaponKind(what))
            {
                var pool = Finds.All.Where(f => f.Made && SizeIs(f, what) && _body.WieldClass(f.Id) != null && BodySprite.FindPicture(f.Id) != null).ToList();
                if (pool.Count == 0) return $"there is no {what} weapon she can hold";
                forced = pool[_rng.RandiRange(0, pool.Count - 1)];
            }
            else if (what.Length > 0)
            {
                if ((forced = Finds.ById(what)) == null) return $"no find called {what}";
                if (_body.WieldClass(forced.Id) == null) return $"{forced.Name} is not something she can hold and swing";
            }
            return TryMelee(forced, move);
        }
        finally { _meleeForce = false; _shieldForce = null; }
    }
}
