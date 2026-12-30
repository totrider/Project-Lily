using System;
using Godot;

namespace Lily.Behavior;

/// <summary>
/// Earning Drack: a bonus for what she finds and does (nothing is taken from the loot), raised by her scavenging level, and
/// coins that drop off the pointer when she hits it. The amounts are drack.json; the pop is whoever listens to
/// <see cref="CoinsEarned"/>.
/// </summary>
public partial class Brain
{
    public Drack Drack { get; set; } = new();

    /// <summary>She has earned this much copper; with a place (desktop pixels) when it dropped off the pointer.</summary>
    public event Action<int, Vector2?>? CoinsEarned;
    /// <summary>The last amount earned (copper) and what for.</summary>
    public int LastCoins { get; private set; }
    public string LastCoinsFor { get; private set; } = "";

    readonly RandomNumberGenerator _coinDice = new();       // its own, so earning never shifts her other dice
    ulong _lastDrop;

    /// <summary>How much more she gets for her scavenging level.</summary>
    public double CoinBonus => 1 + Drack.Scavenging * (SkillLevel(Skills.Scavenging) - 1);

    void Pay(int copper, string what, Vector2? at = null)
    {
        if (copper <= 0) return;
        Drack.Add(copper);
        LastCoins = copper;
        LastCoinsFor = what;
        CoinsEarned?.Invoke(copper, at);
    }

    int Roll((int Least, int Most) range, double times = 1) =>
        (int)Math.Round(_coinDice.RandiRange(range.Least, range.Most) * times * CoinBonus);

    /// <summary>Something she has done (skills.json's act); a catch goes by its rarity.</summary>
    void EarnAct(string skill, string act, double times, string rarity)
    {
        var key = $"{skill}.{act}";
        if (rarity.Length > 0 && skill == Skills.Fishing) { if (Drack.Catch.TryGetValue(rarity, out var fish)) Pay(Roll(fish, times), key); }
        else if (Drack.Acts.TryGetValue(key, out var range)) Pay(Roll(range, times), key);
    }

    /// <summary>Something she has dug up (or taken out of a loot box).</summary>
    void EarnFind(Finds.Find find)
    {
        var key = find.Category == "junk" ? "junk" : Finds.Rarities[find.Rarity].Id;
        if (Drack.Finds.TryGetValue(key, out var range)) Pay(Roll(range), "find");
    }

    /// <summary>A skill has gone from one level to a higher one: every level passed pays by its number.</summary>
    void EarnLevels(int from, int to)
    {
        var copper = 0;
        for (var level = from + 1; level <= to; level++) copper += Drack.LevelPay * level;
        Pay(copper, "level up");
    }

    /// <summary>Something of hers has hit the pointer: coins may drop off it. With <paramref name="sure"/> (the coin arrow, a gem arrow) that much
    /// always does, whatever the dice.</summary>
    void DropCoins((int Least, int Most)? sure = null, string what = "coin arrow")
    {
        var now = Time.GetTicksMsec();
        if (sure == null && _lastDrop != 0 && now - _lastDrop < Drack.HitGap * 1000) return;
        if (sure == null && _coinDice.Randf() >= Drack.HitChance) return;
        _lastDrop = now;
        var p = _body.Pointer();
        Pay(Roll(sure ?? Drack.HitAmount), sure == null ? "hit" : what, new Vector2(p.X, p.Y));
    }

    /// <summary>Debug: pays her outright.</summary>
    public string DebugPay(int copper)
    {
        Pay(copper, "debug");
        Changed?.Invoke();
        return $"+{Drack.Words(copper)}. {PurseSummary()}";
    }

    /// <summary>Debug: a hit drop, whatever the dice.</summary>
    public string DebugDrop()
    {
        var chance = Drack.HitChance;
        (Drack.HitChance, _lastDrop) = (1.1f, 0);
        DropCoins();
        Drack.HitChance = chance;
        return $"dropped off the pointer: +{Drack.Words(LastCoins)}. {PurseSummary()}";
    }

    public string PurseSummary() => $"purse: {Drack.Words(Drack.Purse)} (scavenging {SkillLevel(Skills.Scavenging)}: earnings x{CoinBonus:0.00})";

    public string DebugEmptyPurse()
    {
        Drack.Empty();
        Changed?.Invoke();
        return PurseSummary();
    }
}
