using System;
using System.Linq;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// Dumplings (lunar.json 'dumplings'): a dish of the frying pan like any other (cooking.json), but one of them may have a coin in it, which she
/// finds with her teeth. During Chinese New Year she makes them far more often, and there is a coin in more of them, and a bigger one.
/// </summary>
public partial class Brain
{
    const string Dumplings = "dumplings";

    double _dumplingCoin, _dumplingFestive;
    (int Least, int Most) _dumplingCopper, _dumplingFestiveCopper;
    double _dumplingCook = 1;
    string[] _dumplingSay = Array.Empty<string>(), _dumplingFestiveSay = Array.Empty<string>();
    bool _coinSure;

    /// <summary>How many coins she has bitten on this run.</summary>
    public int DumplingCoins { get; private set; }
    /// <summary>The chance that there is a coin in the next one she eats.</summary>
    public double DumplingCoinChance => LunarFestival ? _dumplingFestive : _dumplingCoin;

    void ReadDumplings(Godot.Collections.Dictionary d)
    {
        string[] Lines(string key) => d[key].AsGodotArray().Select(x => x.AsString()).ToArray();
        (int, int) Span(string key) => (d[key].AsGodotArray()[0].AsInt32(), d[key].AsGodotArray()[1].AsInt32());
        (_dumplingCoin, _dumplingFestive) = (d["coin_chance"].AsDouble(), d["festival_coin_chance"].AsDouble());
        (_dumplingCopper, _dumplingFestiveCopper) = (Span("copper"), Span("festival_copper"));
        _dumplingCook = d["festival_cook_weight"].AsDouble();
        (_dumplingSay, _dumplingFestiveSay) = (Lines("coin"), Lines("festival_coin"));
    }

    /// <summary>How much likelier she cooks this just now because of the festival.</summary>
    double FestiveDish(string id) => id == Dumplings && LunarFestival ? _dumplingCook : 1;

    /// <summary>She has eaten this: was there a coin in it? Then it drops into her pouch, and this is what she says ("" = no coin).</summary>
    string BiteCoin(FoodData.Food food)
    {
        if (food.Id != Dumplings || _dumplingSay.Length == 0 || !_coinSure && _coinDice.Randf() >= DumplingCoinChance) return "";
        _coinSure = false;
        DumplingCoins++;
        Pay(Roll(LunarFestival ? _dumplingFestiveCopper : _dumplingCopper), "dumpling", _body.EyePoint);
        var lines = LunarFestival ? _dumplingFestiveSay : _dumplingSay;
        return lines[_rng.RandiRange(0, lines.Length - 1)];
    }

    /// <summary>Debug: she makes dumplings now and eats them at once; <paramref name="coin"/> = with a coin in one for certain.</summary>
    public string DebugDumplings(bool coin)
    {
        DebugMood("energy", 0.2);                       // (hungry enough not to put them away)
        var said = DebugCook(Dumplings);
        _coinSure = coin && _body.Cooking;
        return said;
    }
}
