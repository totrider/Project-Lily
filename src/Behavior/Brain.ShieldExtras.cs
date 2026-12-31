using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// Her shields outside a fight (assets/data/shields.json): over her head when her own trap goes off on her, in the way of her boomerang when it
/// comes home to her, beside her food or her things when a bird is after them, and under her feet when she is thrown hard. She must have one,
/// and it is up to the dice each time. Needs no contract: it touches nothing of the user's.
/// </summary>
public partial class Brain
{
    sealed class ShieldUse
    {
        public float Chance;
        public double Seconds = 1.2;
        public string[] Traps = Array.Empty<string>();
        public Dictionary<string, string[]> Lines = new();
    }

    readonly Dictionary<string, ShieldUse> _shieldUses = new();
    string _shieldSure = "";                  // debug: this one happens the next time, with a shield lent to her if she has none
    int _gullSide = 1;
    Finds.Find? _sledShield;

    /// <summary>Multiplies every chance in shields.json (0 in the self-test, whose throws and thieves are about other things).</summary>
    public static float ShieldLuck { get; set; } = 1f;
    /// <summary>What she last said over one of these.</summary>
    public string LastShieldLine { get; private set; } = "";

    void InitShieldExtras()
    {
        var all = Json.ParseString(FileAccess.GetFileAsString("res://assets/data/shields.json"));
        if (all.VariantType != Variant.Type.Dictionary) { GD.PushWarning("Lily: cannot read shields.json"); return; }
        foreach (var (key, v) in all.AsGodotDictionary())
        {
            if (v.VariantType != Variant.Type.Dictionary) continue;
            var use = new ShieldUse();
            foreach (var (k, x) in v.AsGodotDictionary())
                switch (k.AsString())
                {
                    case "chance": use.Chance = (float)x.AsDouble(); break;
                    case "seconds": use.Seconds = x.AsDouble(); break;
                    case "min_speed": _body.SledMinSpeed = (float)x.AsDouble(); break;
                    case "max_speed": _body.SledMaxSpeed = (float)x.AsDouble(); break;
                    case "friction": _body.SledFriction = (float)x.AsDouble(); break;
                    case "traps": use.Traps = x.AsGodotArray().Select(t => t.AsString()).ToArray(); break;
                    default: use.Lines[k.AsString()] = x.AsGodotArray().Select(t => t.AsString()).ToArray(); break;
                }
            _shieldUses[key.AsString()] = use;
        }
        _body.SledPick = PickSled;
        _body.SledMoment += OnSledMoment;
    }

    string? PickSled() => (_sledShield = ShieldTo("sled"))?.Id;

    void ExitShieldExtras()
    {
        if (_body.SledPick == PickSled) _body.SledPick = null;
        _body.SledMoment -= OnSledMoment;
    }

    /// <summary>The shield she uses for this now, or null: she has none, or the dice say no.</summary>
    Finds.Find? ShieldTo(string use)
    {
        if (!_shieldUses.TryGetValue(use, out var u)) return null;
        var sure = _shieldSure == use;
        if (sure) _shieldSure = "";
        var all = Finds.All.Where(f => _body.IsShield(f.Id)).ToList();
        var mine = all.Where(f => Collection.Count(f.Id) > 0).ToList();
        if (sure && mine.Count == 0) mine = all;
        if (mine.Count == 0 || !sure && _rng.Randf() >= u.Chance * ShieldLuck) return null;
        return mine[_rng.RandiRange(0, mine.Count - 1)];
    }

    string ShieldLine(string use, string kind, Finds.Find shield, string thing = "")
    {
        var lines = _shieldUses.GetValueOrDefault(use)?.Lines.GetValueOrDefault(kind);
        return LastShieldLine = lines is not { Length: > 0 } ? "" : lines[_rng.RandiRange(0, lines.Length - 1)].Replace("{name}", shield.Name).Replace("{thing}", thing);
    }

    void ShieldDid(string what, Finds.Find shield)
    {
        LastShield = shield;
        LastShieldEvent = what;
        Changed?.Invoke();
    }

    /// <summary>Her own trap goes off on her: it lands on the shield she whips up over her head. False = she is caught in it.</summary>
    bool ShieldFromTrap(string kind, Vector2I foot, int ground)
    {
        if (_trap == null || !_shieldUses.TryGetValue("cover", out var u) || !u.Traps.Contains(kind) || ShieldTo("cover") is not { } shield) return false;
        if (!_body.CoverOver(shield.Id, 0.55 + u.Seconds)) return false;
        var target = _body.CoverPoint;
        _trap.Spring(foot, target, ground);
        LastTrapCaughtHer = false;
        ShieldDid("cover", shield);
        var line = LastTrapLine = ShieldLine("cover", "say", shield);
        After(_trap.FlightSeconds, () =>
        {
            _body.CoverHit(new Vector2(Math.Sign(target.X - foot.X) * 0.4f, 1f));
            SayWithFace(line, "shield_smug");
        });
        return true;
    }

    /// <summary>Something that happens a moment later, unless she is gone by then.</summary>
    async void After(double seconds, Action then)
    {
        await ToSignal(GetTree().CreateTimer(Math.Max(0.02, seconds)), SceneTreeTimer.SignalName.Timeout);
        if (IsInsideTree()) then();
    }

    /// <summary>The boomerang she has just shot will come home to her own head: the shield she will have up by then, or null.</summary>
    Finds.Find? ShieldForReturn()
    {
        if (ShieldTo("return") is not { } shield) return null;
        // up a moment before it arrives
        void Watch()
        {
            if (_arrow is not { Flying: true } arrow) return;
            if (!arrow.Returning || arrow.Position2.DistanceTo(_body.EyePoint) > 340 * BodySprite.UiFactor) { After(0.05, Watch); return; }
            RaiseForReturn(shield, arrow.Position2);
        }
        After(0.2, Watch);
        return shield;
    }

    bool RaiseForReturn(Finds.Find shield, Vector2 from) =>
        _body.CoverBeside(shield.Id, from.X < _body.EyePoint.X ? -1 : 1, _body.EyePoint.Y - _body.WindowPosition.Y, _shieldUses["return"].Seconds);

    bool ReturnBlocked(Finds.Find shield, ArrowKind kind, Vector2 way)
    {
        if (_arrow is not { } arrow || !_body.Covering && !RaiseForReturn(shield, arrow.Position2)) return false;
        var at = arrow.Position2;
        _body.CoverHit(way);
        var off = new Vector2(at.X < _body.EyePoint.X ? -1 : 1, -0.55f) * 260;
        arrow.FireStraight(at, off, 1100, ScreensBounds(), _ => ArrowSpent(kind));       // off it, and away
        LastArrowEvent = "blocked";
        ShieldDid("return", shield);
        SayWithFace(ShieldLine("return", "say", shield), "shield_smug");
        return true;
    }

    /// <summary>The gull's patience is out and it goes for the food: into the shield. False = it gets it.</summary>
    bool ShieldFromGull(FoodData.Food food)
    {
        if (_gull == null || ShieldTo("guard") is not { } shield) return false;
        var y = _gull.Middle.Y - _body.WindowPosition.Y;
        if (!_body.CoverBeside(shield.Id, _gullSide, y, _shieldUses["guard"].Seconds)) return false;
        LastGull = "blocked";
        Bonk(_gull, _gullSide);
        ShieldDid("guard", shield);
        SayWithFace(LastDiveLine = ShieldLine("guard", "gull", shield, food.Name), "shield_smug");
        return true;
    }

    /// <summary>The thief is at her side and reaches for her things: into the shield. False = it has what it came for.</summary>
    bool ShieldFromThief()
    {
        if (_critter == null || ThiefLoot is not { } loot || ShieldTo("guard") is not { } shield) return false;
        if (!_body.CoverBeside(shield.Id, -_thiefWay, BodySprite.FeetY - 32 * BodySprite.ArtScale, _shieldUses["guard"].Seconds)) return false;
        var line = ShieldLine("guard", ThiefIsSquirrel ? "squirrel" : "thief", shield, loot.Name);
        Bonk(_critter, -_thiefWay);
        LastThief = "blocked";
        EndThief();
        ShieldDid("guard", shield);
        SayWithFace(LastThiefLine = line, "shield_smug");
        return true;
    }

    void Bonk(CritterWindow bird, int side)
    {
        After(0.12, () => { _body.CoverHit(new Vector2(-side, 0.2f)); bird.Recoil(); });
    }

    void OnSledMoment(string moment)
    {
        if (_sledShield is not { } shield) return;
        if (moment == "on") ShieldDid("sled", shield);
        var line = ShieldLine("sled", moment, shield);
        if (moment == "off") { SayWithFace(line, "shield_smug"); return; }
        Say(new[] { line }, seconds: 1.4, turn: Turn.Skip);
    }

    // ---- debug ----

    /// <summary>
    /// Debug: one of these for certain, with one of her shields or a lent one: "cover" (a pie of her own), "return", "gull", "thief", "sled".
    /// </summary>
    public string DebugShieldUse(string what)
    {
        _shieldSure = what is "gull" or "thief" ? "guard" : what;
        string Try()
        {
            switch (what)
            {
                case "cover":
                    if (_trap == null) return "no traps in this mode";
                    if (TrapArmed) return "her trap is still up: spring it, with her on that window";
                    if (_body.State is not (BodyController.BodyState.Ground or BodyController.BodyState.Perched)) return "she is busy";
                    _trap.PutAway();
                    var foot = new Vector2I(_body.CentreX + (_body.CentreX < _body.UsableRect().GetCenter().X ? 1 : -1) * 260, _body.HeadPoint.Y);
                    _trap.Arm("pie", foot);
                    return ShieldFromTrap("pie", foot, _body.UsableRect().End.Y) ? $"a pie comes at her: onto the {LastShield!.Name}" : "she cannot hold it up right now";
                case "return": return DebugArrow("boomerang");
                case "gull":
                    _gullNext = true;
                    return DebugDive("fries") + ": leave the gull alone";
                case "thief": return DebugThief() + ": it meets the shield";
                case "sled": return _body.DebugSled();
                default: return "?";
            }
        }
        var said = Try();
        if (what == "cover" || new[] { "cannot", "does not", "busy", "hidden", "nothing", "this mode", "already", "still", "press again" }.Any(said.Contains)) (_shieldSure, _gullNext) = ("", false);
        return said;
    }

    bool _gullNext;                           // debug: a gull comes to the next food, whatever the dice
}
