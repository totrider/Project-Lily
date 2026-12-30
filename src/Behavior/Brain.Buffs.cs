using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// What her own cooking does for her (food.json, "buffs"): eating a dish she made gives one buff for a while, and the next dish
/// takes its place. A buff only scales what is there already: energy and boredom (MoodTick, MoodDid), leans (MoodLean), luck in
/// digging and fishing, her pace. It never opens anything the contract keeps shut. Nothing ticks: whoever needs a factor asks for
/// it, and one timer tells her when it has worn off. Like her mood it is not kept between runs.
/// </summary>
public partial class Brain
{
    sealed record Running(FoodData.Food Dish, FoodData.Buff Buff, double Began, double Until);

    Running? _buff;
    Timer? _buffTimer, _flameTimer;

    /// <summary>The buff working in her now; null = none.</summary>
    public FoodData.Buff? Buff => _buff is { } b && Seconds() < b.Until ? b.Buff : null;
    /// <summary>The dish it came from.</summary>
    public FoodData.Food? BuffDish => Buff == null ? null : _buff!.Dish;
    public double BuffMinutesLeft => Buff == null ? 0 : (_buff!.Until - Seconds()) / 60;
    /// <summary>The last thing she said about a buff coming or going.</summary>
    public string LastBuffLine { get; private set; } = "";

    /// <summary>What the buff working at the moment <paramref name="at"/> multiplies <paramref name="what"/> by; 1 = nothing.</summary>
    double BuffedAt(string what, double at) =>
        _buff is { } b && at >= b.Began && at < b.Until ? b.Buff.Factors.GetValueOrDefault(what, 1) : 1;

    double Buffed(string what) => BuffedAt(what, Seconds());

    /// <summary>How much likelier the rarer finds are when she digs: the game in front, times what she ate.</summary>
    public double DigLuck => _digLuck * Buffed("dig_luck");
    /// <summary>The same for what bites; <paramref name="helped"/> = the user clicked in time.</summary>
    public double FishLuck(bool helped) => (helped ? FishingData.Luck : 1) * Buffed("fish_luck");
    /// <summary>The chance that a bite nobody helps with gets away.</summary>
    public double FishSlip => FishingData.Slip * Buffed("fish_slip");

    /// <summary>She has eaten this: energy, and if she cooked it herself its buff. Returns what she says about the buff ("" = nothing).</summary>
    string Ate(FoodData.Food food)
    {
        MoodTick();
        Energy = Math.Min(MoodRules.Reserve, Energy + food.Energy);
        return StartBuff(food);
    }

    string StartBuff(FoodData.Food food)
    {
        if (FoodData.BuffOf(food.Id) is not { } buff) return "";
        MoodTick();                                         // the time so far belongs to the buff before this one
        var now = Seconds();
        _buff = new Running(food, buff, now, now + 60 * _rng.RandfRange((float)FoodData.BuffMinutes.Min, (float)FoodData.BuffMinutes.Max));
        _body.Pace = () => (float)Buffed("pace");
        if (_buffTimer == null)
        {
            _buffTimer = new Timer { OneShot = true };
            _buffTimer.Timeout += BuffTimerDone;
            AddChild(_buffTimer);
            _flameTimer = new Timer { OneShot = true };
            _flameTimer.Timeout += OddFlame;
            AddChild(_flameTimer);
        }
        AwaitBuffEnd();
        NextFlame();
        Changed?.Invoke();
        return LastBuffLine = PickLine(buff.Say);
    }

    string PickLine(string[] lines) => lines.Length == 0 ? "" : lines[_rng.RandiRange(0, lines.Length - 1)];

    void AwaitBuffEnd()
    {
        if (_buff is { } b) _buffTimer?.Start(Math.Max(0.1, b.Until - Seconds() + 0.05));
    }

    void BuffTimerDone()
    {
        if (_buff == null) return;
        if (Buff != null) { AwaitBuffEnd(); return; }       // (the clock says not yet)
        MoodTick();                                         // the last of it still counts
        var line = PickLine(_buff.Buff.Over);
        StopBuff();
        if (line.Length == 0 || _rng.Randf() >= FoodData.BuffOverChance * MoodLean("talk")) return;
        SayAfter(LastBuffLine = line);
    }

    void StopBuff()
    {
        _buff = null;
        _buffTimer?.Stop();
        _flameTimer?.Stop();
        _body.Pace = null;
        Changed?.Invoke();
    }

    void ExitBuffs()
    {
        if (_buff != null) _body.Pace = null;
        _buff = null;
    }

    // ---- the spicy stew's odd flame ----

    void NextFlame()
    {
        if (Buff is { FlameEvery: > 0 } b) _flameTimer!.Start(b.FlameEvery * _rng.RandfRange(0.6f, 1.6f));
        else _flameTimer?.Stop();
    }

    void OddFlame()
    {
        if (Buff is not { FlameEvery: > 0 }) return;
        Hiccup();
        NextFlame();
    }

    bool Hiccup() => !_busy && _body.Hiccup(Enumerable.Range(0, 4).Select(i => BodySprite.Part($"cook_flame_{i:00}.png")).OfType<Texture2D>().ToList());

    // ---- debug ----

    /// <summary>For the debug window: what is working in her, and for how long.</summary>
    public string BuffSummary() => Buff is { } b
        ? $"{b.Name} from {_buff!.Dish.Name}, {BuffMinutesLeft:0.#} min left: {string.Join(", ", b.Factors.Select(f => $"{f.Key.Replace('_', ' ')} x{f.Value:0.##}"))}"
        : "no buff";

    /// <summary>Debug: as if she had just eaten a dish with this buff (no food is used and no energy given); "" = it wears off now.</summary>
    public string DebugBuff(string id)
    {
        if (id.Length == 0)
        {
            if (Buff == null) return "no buff to end";
            MoodTick();
            _buff = _buff! with { Until = Seconds() };
            BuffTimerDone();
            return "it has worn off";
        }
        if (FoodData.Buffs.FirstOrDefault(b => b.Id == id) is not { } buff || FoodData.ById(buff.Dishes[0]) is not { } dish) return $"no buff called {id}";
        SayAfter(StartBuff(dish));
        return BuffSummary();
    }

    /// <summary>Debug: she breathes a flame now.</summary>
    public string DebugHiccup() => Hiccup() ? "hic!" : "she has to be standing still, facing the front";
}
