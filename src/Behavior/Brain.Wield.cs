using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// Practice: now and then, on the ground, she takes one of the weapons she has forged from behind her back, holds it, swings
/// it a few times and puts it away (the moves: BodyController.Wield; chance, cooldown and her lines: finds.json 'wield').
/// Each weapon has its own stance and list of attacks (animations.json 'wield_rig'); she does a few of them. Nothing is aimed at; a pointer in the way is caught (Brain.Stray.cs).
/// Needs no contract.
/// </summary>
public partial class Brain
{
    /// <summary>The weapon she had out last and what she said about it.</summary>
    public Finds.Find? LastWield { get; private set; }
    public string LastWieldLine { get; private set; } = "";
    /// <summary>Which shape a two-shaped weapon takes: true = joined, false = apart, null = she picks.</summary>
    public bool? JoinedShape { get; set; }

    void InitWield()
    {
        _body.WieldChance = Finds.WieldChance;
        _body.WieldCooldown = Finds.WieldCooldown;
        _body.WieldOnWander = () => BeginWield(null, _body.Wield);
        InitHoles();
        InitWands();
    }

    void ExitWield()
    {
        _body.WieldOnWander = null;
        ExitHoles();
        ExitWands();
    }

    const string PlantMove = "plant_wave";
    /// <summary>The chance that practice with the standard ends with her planting it and cheering beside it.</summary>
    public float PlantChance { get; set; } = 0.6f;

    /// <summary>
    /// The attacks she does with a weapon, in order: from the weapon's own list. A heavy weapon gets one or two (each takes
    /// long), a light one two or three; never the same attack twice running when it has another.
    /// </summary>
    List<string> SwingsFor(string weapon)
    {
        var has = _body.WieldAttacks(weapon).Where(a => a != PlantMove).ToList();        // (that one is no attack: it ends a practice)
        var plan = new List<string>();
        if (has.Count == 0) return plan;
        var great = _body.WieldClass(weapon) == "great";
        var count = great ? (has.Count > 1 && _rng.Randf() < 0.5f ? 2 : 1) : 1 + (_rng.Randf() < 0.7f ? 1 : 0) + (_rng.Randf() < 0.3f ? 1 : 0);
        plan.Add(has[0]);                                                 // its signature move first
        while (plan.Count < count)
        {
            var pool = has.Where(a => a != plan[^1]).ToList();
            if (pool.Count == 0) { if (great) break; pool = has.ToList(); }
            plan.Add(pool[_rng.RandiRange(0, pool.Count - 1)]);
        }
        return plan;
    }

    /// <summary>Picks one of the weapons she has made (or takes <paramref name="forced"/>) and hands the go to <paramref name="start"/>.</summary>
    bool BeginWield(Finds.Find? forced, Func<BodyController.WieldPlan, bool> start, string move = "")
    {
        if (_body.Asleep || _busy) return false;
        if (forced == null && _bubble.Showing) return false;
        var weapon = forced;
        if (weapon == null)
        {
            var mine = Finds.All.Where(f => f.Made && Collection.Count(f.Id) > 0 && _body.WieldClass(f.Id) != null).ToList();
            if (mine.Count > 1) mine.RemoveAll(f => f.Id == LastWield?.Id);                 // not the same one twice running
            if (mine.Count == 0) return false;
            weapon = mine[_rng.RandiRange(0, mine.Count - 1)];
        }
        if (_body.WieldClass(weapon.Id) is not { } cls || BodySprite.FindPicture(weapon.Id) is not { } picture) return false;
        if (BodyController.Aimed(cls)) _body.EnsureDarts();
        // a weapon with two shapes (two blades, or joined into one): she picks which each time
        var shape = weapon.Id;
        if (_body.WieldOther(weapon.Id) is { } other && BodySprite.FindPicture(other) is { } joined && (JoinedShape ?? _rng.Randf() < 0.5f))
            (shape, picture, cls) = (other, joined, _body.WieldClass(other) ?? cls);
        var shield = ShieldFor(shape);
        var line = Finds.WieldLine(shield != null && (_shieldForce != null || _rng.Randf() < 0.5f) ? shield : weapon, cls, _rng.Randf);
        var after = Finds.WieldAfterLine(weapon, cls, _rng.Randf);
        var seconds = 1.0 + line.Length * 0.045;
        var asleep = _body.WieldAsleep(shape) is { } sleeping ? BodySprite.FindPicture(sleeping) : null;
        var swings = move.Length > 0 && _body.WieldAttacks(shape).Contains(move) ? new List<string> { move } : SwingsFor(shape);
        if (move.Length == 0 && _body.WieldAttacks(shape).Contains(PlantMove) && _rng.Randf() < PlantChance) swings.Add(PlantMove);
        // a foam gun or a blade can catch a pointer that happens to be in the way (Brain.Stray.cs); the hole gun and the flinger do not
        var foam = BodyController.Aimed(cls) && DartWindow.AmmoOf(weapon.Id) is DartWindow.Ammo.Dart or DartWindow.Ammo.Spell;
        var strayed = StrayHits;
        // an instrument: the horn's blast and the baton's gust reach for the pointer (where she may touch it); the rest only look pretty
        var play = cls == "play";
        var knocks = play && weapon.Id is "w_war_horn" or "w_wind_baton" && StrayMayHit();
        return start(WithShield(new BodyController.WieldPlan(shape, picture, swings, seconds, Asleep: asleep,
            Swept: BodyController.Aimed(cls) || play ? null : (now, before) => StraySweep(weapon, now, before),
            DartTarget: foam || knocks ? StrayTarget : null,
            DartRadius: (foam ? StrayRadius : knocks ? KnockRadius : 0f) * BodySprite.UiFactor,
            DartHit: foam ? (_, dir) => StrayDart(weapon, dir) : knocks ? (_, dir) => InstrumentHit(weapon, dir) : null,
            DartStray: !knocks,
            Rain: play && !_sensor.IsFullscreen(_sensor.GetForeground()),
            Shown: () =>
            {
                LastWield = weapon;
                LastWieldLine = line;
                if (line.Length > 0) _bubble.Say(line, seconds + 0.6);
            },
            Ended: done =>
            {
                if (done) Practise(Skills.Combat, "practice");
                // the sleepy flute often works on its own player
                if (done && weapon.Id == "w_dream_flute" && _rng.Randf() < FluteNapChance && _body.Nap(_rng.RandfRange(20f, 60f))) return;
                if (!done || after.Length == 0 || StrayHits != strayed) return;     // (not 'nothing was harmed' after that)
                SayAfter(after);
                Face("dig_keep");
            }) { LastArt = _body.WieldFolds(shape) ? PracticeArt(swings) : null, ArtPause = _artPause }, shield, spar: false, move));
    }

    /// <summary>The words the debug buttons use for a kind of weapon: "gun" (the foam guns only), "hole" (the hole gun), "flinger" (the junk flinger), "great" or "small".</summary>
    static bool IsWeaponKind(string what) => what is "small" or "great" or "gun" or "hole" or "flinger" or "cast" or "play" or "wand" or "staff" or "scifi_small" or "scifi_great";

    /// <summary>Debug: is this weapon of that kind? The foam guns, the hole gun and the junk flinger are three kinds, never mixed in one pick.</summary>
    bool SizeIs(Finds.Find f, string what) => what switch
    {
        "gun" => _body.WieldClass(f.Id) == "gun" && DartWindow.AmmoOf(f.Id) == DartWindow.Ammo.Dart,
        "hole" => f.Id == "w_portal_gun",
        "flinger" => f.Id == "w_gravity_gun",
        "cast" => _body.WieldClass(f.Id) == "cast",
        "scifi_small" or "scifi_great" => f.Id.StartsWith("w_scifi_") && _body.WieldAsleep(f.Id) != null && SizeIs(f, what[6..]),      // (the ones that light up in her hands)
        "wand" => DartWindow.IsWand(f.Id),
        "staff" => _body.WieldClass(f.Id) == "cast" && !DartWindow.IsWand(f.Id),
        "play" => _body.WieldClass(f.Id) == "play",
        _ => !_body.IsShield(f.Id) && _body.WieldClass(f.Id) != "play" && !BodyController.Aimed(_body.WieldClass(f.Id) ?? "") && f.Great == (what == "great"),
    };

    /// <summary>
    /// Debug: she takes a weapon out and swings it now. <paramref name="what"/>: a weapon's id (lent if she has not made it),
    /// "small" / "great" for a random weapon of that size, or "" for one of her own.
    /// </summary>
    public string DebugWield(string what = "", string move = "")
    {
        if (DebugShield(what) is { } shield)
        {
            _shieldForce = shield;
            try { return DebugWield(ShieldPartner(blade: false), move) + $", with the {shield.Name}"; }
            finally { _shieldForce = null; }
        }
        Finds.Find? forced = null;
        if (IsWeaponKind(what))
        {
            var pool = Finds.All.Where(f => f.Made && SizeIs(f, what) && _body.WieldClass(f.Id) != null
                && (move.Length == 0 || _body.WieldAttacks(f.Id).Contains(move))).ToList();
            if (pool.Count == 0) return move.Length > 0 ? $"no {what} weapon can do that move ({move})" : $"there is no {what} weapon she can hold";
            forced = pool[_rng.RandiRange(0, pool.Count - 1)];
        }
        else if (what.Length > 0)
        {
            if ((forced = Finds.ById(what)) == null) return $"no find called {what}";
            if (_body.WieldClass(forced.Id) == null) return $"{forced.Name} is not something she can hold and swing (not a weapon she can hold)";
        }
        else if (!Finds.All.Any(f => f.Made && Collection.Count(f.Id) > 0 && _body.WieldClass(f.Id) != null))
            return "she has not made a weapon she can swing yet: forge one, or use the small / great buttons";
        if (_body.Asleep || _busy) return "she is busy";
        var said = "she has no picture for it";
        Finds.Find? picked = forced;
        BeginWield(forced, plan =>
        {
            picked ??= Finds.ById(plan.Weapon);
            said = $"{_body.DebugWield(plan)}: {(Finds.ById(plan.Weapon) ?? picked)?.Name} ({_body.WieldClass(plan.Weapon)}, carried {_body.WieldCarry(plan.Weapon)}, ready {_body.WieldStance(plan.Weapon)}; {string.Join(", ", plan.Swings)})";
            return true;
        }, move);
        return said;
    }
}
