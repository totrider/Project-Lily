using System;
using System.Linq;

namespace Lily.Behavior;

/// <summary>
/// The travelling shop during Chinese New Year (lunar.json 'shop'): it brings a few plushies of the other animals, those she has
/// not got yet. This year's own only comes in the red envelope. They are for sale while the festival is on and at no other time: one kept for the next
/// visit, or still on the shelf when the festival ends, is gone.
/// </summary>
public partial class Brain
{
    int _plushCount, _plushPrice;
    string[] _plushOpen = Array.Empty<string>();

    void ReadLunarShop(Godot.Collections.Dictionary d)
    {
        _plushCount = d["count"].AsInt32();
        _plushPrice = d["price"].AsInt32();
        _plushOpen = d["open"].AsGodotArray().Select(x => x.AsString()).ToArray();
    }

    bool IsYearPlush(string id) => Finds.ById(id) is { Gift: true, Category: "plush" };

    /// <summary>May the shop sell this plushie of a year just now?</summary>
    bool PlushForSale(string id) => LunarFestival && id != YearPlush(YearAnimal);

    /// <summary>Takes the plushies off the shelf that are not for sale (any more).</summary>
    void ClearPlushies() => Shop.Withdraw(id => IsYearPlush(id) && !PlushForSale(id));

    /// <summary>Puts this visit's plushies among the fine things; one kept from the last visit counts as one of them.</summary>
    void StockPlushies()
    {
        if (!LunarFestival) return;
        var others = LunarYear.Animals.Select(YearPlush)
            .Where(id => IsYearPlush(id) && PlushForSale(id) && Collection.Count(id) == 0 && Shop.Offers.All(o => o.Id != id)).ToList();
        for (var i = Shop.Offers.Count(o => IsYearPlush(o.Id)); i < _plushCount && others.Count > 0; i++)
        {
            var at = _shopDice.RandiRange(0, others.Count - 1);
            if (!Shop.Slip(others[at], _plushPrice, "fine", IsYearPlush)) return;
            others.RemoveAt(at);
        }
    }

    /// <summary>What she says as the shop is opened with plushies in it (null: nothing about them).</summary>
    string[]? PlushShopLines(string moment) =>
        moment == "open" && _plushOpen.Length > 0 && Shop.Offers.Any(o => o.Left > 0 && IsYearPlush(o.Id)) && _shopDice.Randf() < 0.6f ? _plushOpen : null;

    /// <summary>Debug: a new visit now, with plushies.</summary>
    public string DebugPlushShop() => LunarFestival ? DebugShop() : "they are only sold during the festival: pretend a day of it first";
}
