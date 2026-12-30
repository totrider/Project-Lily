using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// What her own cooking does for her (food.json, "buffs"): a dish she made gives her so many uses of its buff, and a use is only
/// spent when it did something for her, so none is lost by waiting. Different buffs work side by side; more of the same adds uses up
/// to a limit, never strength. The uses are kept in her pantry, between runs too. A buff only scales what is there already (energy,
/// leans, luck, pace): it never opens anything the contract keeps shut. She likes a change, so she prefers what she lacks.
/// </summary>
public partial class Brain
{
    /// <summary>An act that costs less than this (a stroll) gets the benefit but does not use anything up.</summary>
    const double SmallAct = 0.02;
    /// <summary>A rest that won back less energy than this was no proper rest, and is free too.</summary>
    const double ProperRest = 0.1;

    Timer? _flameTimer;
    int _flameTries;
    bool _lastLap;                                  // the last quick stroll has been used up, but she is still on it
    double _restGain;                               // energy won back since she sat or lay down

    /// <summary>The buffs working in her now, with their uses left.</summary>
    public IEnumerable<(FoodData.Buff Buff, int Uses)> Buffs => FoodData.Buffs.Select(b => (b, Pantry.Uses(b.Id))).Where(b => b.Item2 > 0);
    public int BuffUses(string id) => Pantry.Uses(id);
    /// <summary>The last thing she said about a buff coming or going.</summary>
    public string LastBuffLine { get; private set; } = "";

    /// <summary>What her buffs multiply <paramref name="what"/> by; 1 = nothing.</summary>
    double Buffed(string what) => Buffs.Aggregate(1.0, (f, b) => f * b.Buff.Factors.GetValueOrDefault(what, 1));

    /// <summary>How much bigger than usual her energy bar is (0 = not).</summary>
    double ExtraRoom => Buffs.Sum(b => b.Buff.Room);
    /// <summary>The most energy she can have now: her usual reserve, and what a rare dish makes room for.</summary>
    public double MaxEnergy => MoodRules.Reserve + ExtraRoom;

    /// <summary>How much likelier the rarer finds are when she digs: the game in front, times what she ate.</summary>
    public double DigLuck => _digLuck * Buffed("dig_luck");
    /// <summary>The same for what bites; <paramref name="helped"/> = the user clicked in time.</summary>
    public double FishLuck(bool helped) => (helped ? FishingData.Luck : 1) * Buffed("fish_luck");
    /// <summary>The chance that a bite nobody helps with gets away.</summary>
    public double FishSlip => FishingData.Slip * Buffed("fish_slip");

    /// <summary>Her numbers as they are this moment, for her Status page.</summary>
    public (double Energy, double Most, double Interest, double Boredom, double Naughtiness) MoodNow()
    {
        MoodTick();
        return (Energy, Math.Max(MaxEnergy, Energy), Interest, Boredom, Naughtiness);
    }

    float PaceNow() => (float)(_lastLap ? FoodData.Buffs.Select(b => b.Factors.GetValueOrDefault("pace", 1)).Max() : Buffed("pace"));

    // ---- eating ----

    /// <summary>She has eaten this: energy, and if she cooked it herself its buff. Returns what she says about the buff ("" = nothing).</summary>
    string Ate(FoodData.Food food)
    {
        MoodTick();
        Pantry.Remember(food.Id);
        var said = AddBuff(food);                           // (first: it may make room for more energy)
        Energy = Math.Max(Energy, Math.Min(MaxEnergy, Energy + food.Energy));
        return said;
    }

    string AddBuff(FoodData.Food food)
    {
        if (FoodData.BuffOf(food.Id) is not { } buff) return "";
        MoodTick();
        Pantry.SetUses(buff.Id, Math.Min(FoodData.MostUses(buff), Pantry.Uses(buff.Id) + FoodData.UsesFrom(food)));
        if (buff.Fill) Energy = Math.Max(Energy, MaxEnergy);
        Changed?.Invoke();
        return LastBuffLine = PickLine(buff.Say);
    }

    string PickLine(string[] lines) => lines.Length == 0 ? "" : lines[_rng.RandiRange(0, lines.Length - 1)];

    /// <summary>
    /// How much she feels like a food, whatever her hunger: most for a dish whose buff she lacks, less the more of it is still in
    /// her, and little for what she had just now. How many of it she has does not come into it.
    /// </summary>
    public double Appetite(FoodData.Food food)
    {
        var want = 1.0;
        if (FoodData.BuffOf(food.Id) is { } buff) want = 0.15 + 1.85 * (1 - Math.Min(1.0, (double)Pantry.Uses(buff.Id) / FoodData.MostUses(buff)));
        var ago = Pantry.Lately.ToList().IndexOf(food.Id);          // 0 = her last meal
        return want * (ago < 0 ? 1 : ago < 3 ? 0.2 : 0.6);
    }

    /// <summary>One of these at random, by weight; null if there are none.</summary>
    T? Weighted<T>(IReadOnlyList<T> of, Func<T, double> weight) where T : class
    {
        if (of.Count == 0) return null;
        var roll = _rng.Randf() * of.Sum(weight);
        return of.FirstOrDefault(x => (roll -= weight(x)) <= 0) ?? of[^1];
    }

    // ---- using them up ----

    /// <summary>One use of every buff that is spent by this ("doing", "rest", "nap", "bite", "dig", "trip", "mischief").</summary>
    void Spend(string by)
    {
        foreach (var (buff, uses) in Buffs.Where(b => b.Buff.SpentBy == by).ToList())
        {
            Pantry.SetUses(buff.Id, uses - 1);
            if (buff.Flame) { _flameTries = 20; AwaitFlame(5); }
            if (uses > 1) continue;
            if (by == "trip") _lastLap = true;
            var line = PickLine(buff.Over);
            if (line.Length > 0 && _rng.Randf() < FoodData.BuffOverChance * MoodLean("talk")) SayAfter(LastBuffLine = line);
        }
        Changed?.Invoke();
    }

    /// <summary>She did something of her own choice: which buffs did that use?</summary>
    void SpendOnAct(string kind, double cost)
    {
        _lastLap = false;
        if (cost >= SmallAct) Spend("doing");
        if (kind is "stroll" or "climb" or "hop") Spend("trip");
        if (kind is "poke" or "steal" or "spar") Spend("mischief");
    }

    void RestBegins() => _restGain = 0;

    void RestEnds(bool nap)
    {
        if (_restGain >= ProperRest)
        {
            Spend("rest");
            if (nap) Spend("nap");
        }
        _restGain = 0;
    }

    // ---- the spicy stew's flame, after each bit of mischief ----

    void AwaitFlame(double seconds)
    {
        if (_flameTimer == null)
        {
            _flameTimer = new Timer { OneShot = true };
            _flameTimer.Timeout += () => { if (!Hiccup() && --_flameTries > 0) AwaitFlame(3); };      // once she stands still again
            AddChild(_flameTimer);
        }
        _flameTimer.Start(seconds);
    }

    bool Hiccup() => !_busy && _body.Hiccup(Enumerable.Range(0, 4).Select(i => BodySprite.Part($"cook_flame_{i:00}.png")).OfType<Texture2D>().ToList());

    void InitBuffs() => _body.Pace = PaceNow;

    void ExitBuffs()
    {
        if (_body.Pace == PaceNow) _body.Pace = null;
    }

    // ---- debug ----

    /// <summary>For the debug window: what is working in her, and how much of it is left.</summary>
    public string BuffSummary() => Buffs.Any()
        ? "buffs: " + string.Join("; ", Buffs.Select(b => $"{b.Buff.Name} ({b.Buff.Left(b.Uses)})"))
        : "no buffs";

    /// <summary>Debug: as if she had just eaten a dish with this buff (no food is used, and only what the buff itself does happens); "" = all of them are gone.</summary>
    public string DebugBuff(string id)
    {
        MoodTick();
        if (id.Length == 0)
        {
            foreach (var (buff, _) in Buffs.ToList()) Pantry.SetUses(buff.Id, 0);
            _lastLap = false;
            Changed?.Invoke();
            return BuffSummary();
        }
        if (FoodData.Buffs.FirstOrDefault(b => b.Id == id) is not { } kind || FoodData.ById(kind.Dishes[0]) is not { } dish) return $"no buff called {id}";
        SayAfter(AddBuff(dish));
        return BuffSummary();
    }

    /// <summary>Debug: one use of every buff that is spent by this, as if she had just done it.</summary>
    public string DebugSpend(string by)
    {
        Spend(by);
        return BuffSummary();
    }

    /// <summary>Debug: she breathes a flame now.</summary>
    public string DebugHiccup() => Hiccup() ? "hic!" : "she has to be standing still, facing the front";
}
