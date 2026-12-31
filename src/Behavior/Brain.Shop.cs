using System;
using System.Linq;
using Godot;

namespace Lily.Behavior;

/// <summary>The travelling shop from her side: opening a visit, buying with her purse. The rules are <see cref="Shop"/>'s.</summary>
public partial class Brain
{
    public Shop Shop { get => _shop ??= new Shop(); set => _shop = value; }
    Shop? _shop;

    readonly RandomNumberGenerator _shopDice = new();       // its own, so a visit never shifts her other dice

    /// <summary>A visit begins, with fresh stock. False if one is going on already.</summary>
    public bool OpenShop()
    {
        ClearPlushies();
        if (!Shop.Open(Finds, Collection, _shopDice.Randf)) return false;
        StockPlushies();
        PrankShopStock();
        Changed?.Invoke();
        return true;
    }

    /// <summary>The user buys <paramref name="n"/> of an offer (its place in <see cref="Shop.Offers"/>).</summary>
    public Shop.Sale BuyOffer(int index, int n = 1)
    {
        ClearPlushies();
        var find = index >= 0 && index < Shop.Offers.Count ? Finds.ById(Shop.Offers[index].Id) : null;
        var known = find != null && Collection.Known(find.Id);
        var sale = Shop.Buy(index, n, Drack, Collection);
        if (sale == Shop.Sale.Sold)
        {
            if (find != null) Bought(find, known);
            Changed?.Invoke();
            if (find is { Joke: true }) JokeBought();
            else if (_shopSign != null && find is { Gift: true, Say.Length: > 0 }) SayWithFace(LastShopLine = find.Say[_shopDice.RandiRange(0, find.Say.Length - 1)], "dig_keep");
            else if (_shopSign != null && find != null) ShopSay(find.Rarity >= 3 ? "bought_fine" : "bought", "dig_keep", find.Name);
        }
        else if (sale == Shop.Sale.TooDear && _shopSign != null) ShopSay("poor", "dig_toss");
        return sale;
    }

    string OfferWords(Shop.Offer o) => $"{Finds.ById(o.Id)?.Name ?? o.Id} ({o.Basket}), "
        + (o.Left == 0 ? "sold out" : $"{o.Left} at {Drack.Words(o.Cost)}{(o.Off > 0 ? $" (-{o.Off}%)" : "")}")
        + (o.Goal.Length > 0 ? $", for the {Finds.ById(o.Goal)?.Name ?? Finds.CosmeticById(o.Goal)?.Name ?? o.Goal}" : "") + (o.Aside ? ", set aside" : "");

    /// <summary>What the shop has, for the debug window.</summary>
    public string ShopSummary() => string.Join((char)10, Shop.Offers.Select(OfferWords)
        .Prepend($"{(Shop.IsOpen ? $"the shop is here for {(Shop.Until - Shop.Now()) / 60:0} more minutes" : "no shop now")}. {PurseSummary()}"));

    /// <summary>Debug: a new visit now; one that is going on leaves first.</summary>
    public string DebugShop()
    {
        if (_shopSign != null)
        {
            if (ShopWaits is { Length: > 0 } why) return why;
            if (Shop.Visiting) { Shop.Leave(); _shopSign.PutAway(); CloseShopSheet?.Invoke(); LeaveShopSide(); }
            if (!ShopComes()) return "no free place for its sign on her screen";
            SetShopClock();
            return ShopSummary();
        }
        if (Shop.IsOpen) Shop.Leave();
        OpenShop();
        return ShopSummary();
    }

    /// <summary>Debug: buys one of something she can afford.</summary>
    public string DebugBuy()
    {
        if (!Shop.IsOpen) return "no shop now";
        var can = Enumerable.Range(0, Shop.Offers.Count).Where(i => Shop.Offers[i] is var o && o.Left > 0 && o.Cost <= Drack.Purse).ToList();
        if (can.Count == 0) return $"nothing she can afford. {PurseSummary()}";
        var at = can[_shopDice.RandiRange(0, can.Count - 1)];
        var offer = Shop.Offers[at];
        BuyOffer(at);
        return $"bought {Finds.ById(offer.Id)?.Name} for {Drack.Words(offer.Cost)}. {PurseSummary()}";
    }

    /// <summary>Debug: sets something aside for the next visit.</summary>
    public string DebugSetAside()
    {
        var can = Enumerable.Range(0, Shop.Offers.Count).Where(i => Shop.Offers[i] is { Left: > 0, Aside: false }).ToList();
        if (!Shop.IsOpen || can.Count == 0) return "nothing to set aside";
        var at = can[_shopDice.RandiRange(0, can.Count - 1)];
        Shop.SetAside(at);
        return OfferWords(Shop.Offers[at]);
    }

    /// <summary>Debug: the visit ends now.</summary>
    public string DebugShopLeaves()
    {
        if (ShopHere) EndShop("gone");
        else { Shop.Leave(); PlanLooks(); }
        return ShopSummary();
    }
}
