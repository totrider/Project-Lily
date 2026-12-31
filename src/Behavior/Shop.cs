using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Behavior;

/// <summary>The rules of the travelling shop (assets/data/shop.json): what it sells, for how much, and how many of it.</summary>
public sealed class ShopData
{
    public const string DataPath = "res://assets/data/shop.json";

    public sealed record Basket(string Id, int Count, string[] Rarities);
    /// <summary>What a rarity costs, how high it is stacked, and its discounts (Off = percent, least and most).</summary>
    public sealed record Terms(int Price, (int Least, int Most) Stack, double DiscountChance, (int Least, int Most) Off);

    /// <summary>The basket name of the one special offer.</summary>
    public const string Special = "special";

    public (int Least, int Most) Minutes { get; private set; } = (10, 15);
    /// <summary>Minutes between two visits, and before the very first one.</summary>
    public (int Least, int Most) Every { get; private set; } = (90, 150);
    public double First { get; private set; } = 20;
    /// <summary>Seconds: since the user's last input at which it still comes, before its end at which she calls out, and how long she stays at the sign.</summary>
    public double PresentSeconds { get; private set; } = 120;
    public double LastCall { get; private set; } = 90;
    public (int Least, int Most) Stay { get; private set; } = (8, 12);
    /// <summary>Her first looks at what was bought: how many a visit, minutes before the first and between two, how often one has an opener,
    /// and the words a line about it must not have (it did not come out of the ground).</summary>
    public int LooksMost { get; private set; }
    public (int Least, int Most) LookFirst { get; private set; } = (2, 5);
    public (int Least, int Most) LookEvery { get; private set; } = (5, 10);
    public double LookOpenerChance { get; private set; }
    public string[] LookOpeners { get; private set; } = Array.Empty<string>();
    public string[] LookNot { get; private set; } = Array.Empty<string>();
    public IReadOnlyDictionary<string, string[]> Say => _say;
    readonly Dictionary<string, string[]> _say = new();
    public IReadOnlyList<Basket> Baskets { get; private set; } = Array.Empty<Basket>();
    public string[] SpecialRarities { get; private set; } = Array.Empty<string>();
    public int GoalTimes { get; set; }
    public double GoalChance { get; set; }
    public string[] Stacks { get; private set; } = Array.Empty<string>();
    public int JunkPrice { get; private set; } = 1;
    public int Step { get; private set; } = 5;
    public IReadOnlyDictionary<string, Terms> Rarities => _rarities;
    readonly Dictionary<string, Terms> _rarities = new();

    public static ShopData Load()
    {
        var data = new ShopData();
        if (!FileAccess.FileExists(DataPath)) return data;
        var d = Json.ParseString(FileAccess.GetFileAsString(DataPath)).AsGodotDictionary();
        static string[] Words(Variant v) => v.AsGodotArray().Select(x => x.AsString()).ToArray();
        static (int, int) Range(Variant v, int at = 0) => (v.AsGodotArray()[at].AsInt32(), v.AsGodotArray()[at + 1].AsInt32());
        data.Minutes = Range(d["minutes"]);
        data.Every = Range(d["every"]);
        data.First = d["first"].AsDouble();
        data.PresentSeconds = d["present_seconds"].AsDouble();
        data.LastCall = d["last_call"].AsDouble();
        data.Stay = Range(d["stay"]);
        foreach (var (moment, lines) in d["say"].AsGodotDictionary()) data._say[moment.AsString()] = Words(lines);
        var looks = d["looks"].AsGodotDictionary();
        data.LooksMost = looks["most"].AsInt32();
        data.LookFirst = Range(looks["first"]);
        data.LookEvery = Range(looks["every"]);
        data.LookOpenerChance = looks["opener_chance"].AsDouble();
        data.LookOpeners = Words(looks["openers"]);
        data.LookNot = Words(looks["not"]);
        data.Baskets = d["baskets"].AsGodotDictionary().Select(b =>
        {
            var e = b.Value.AsGodotDictionary();
            return new Basket(b.Key.AsString(), e["count"].AsInt32(), Words(e["rarities"]));
        }).ToArray();
        data.SpecialRarities = Words(d["special"]);
        var goal = d["goal"].AsGodotDictionary();
        data.GoalTimes = goal["times"].AsInt32();
        data.GoalChance = goal["chance"].AsDouble();
        data.Stacks = Words(d["stacks"]);
        data.JunkPrice = d["junk_price"].AsInt32();
        data.Step = Math.Max(1, d["step"].AsInt32());
        foreach (var (rarity, v) in d["rarities"].AsGodotDictionary())
        {
            var e = v.AsGodotDictionary();
            data._rarities[rarity.AsString()] = new Terms(e["price"].AsInt32(), Range(e["stack"]), e["discount"].AsGodotArray()[0].AsDouble(), Range(e["discount"], 1));
        }
        return data;
    }
}

/// <summary>
/// The travelling shop itself: the visit going on, what is on offer and what is set aside for the next one, saved in
/// user://shop.json so that opening it again or restarting changes nothing. It knows no window and no clock of its own
/// (<see cref="Now"/>); whoever shows the sign asks <see cref="IsOpen"/> and calls <see cref="Leave"/>.
/// </summary>
public sealed class Shop
{
    /// <summary>One thing on offer. Price = for one, before the discount (Off, percent); Left = how many there still are (0 = sold
    /// out); Goal = what she is saving for that it was brought along for, or ""; Aside = kept for the next visit.</summary>
    public sealed record Offer(string Id, string Basket, int Price, int Off, int Left, string Goal = "", bool Aside = false)
    {
        /// <summary>What one costs now, in copper (rounded up, never free).</summary>
        public int Cost => Math.Max(1, (int)((Price * (100L - Off) + 99) / 100));
    }

    public enum Sale { Sold, Closed, SoldOut, TooDear }

    public ShopData Data { get; }
    /// <summary>The time, in seconds since 1970.</summary>
    public Func<double> Now { get; set; } = Time.GetUnixTimeFromSystem;
    /// <summary>When the visit going on ends; 0 = none.</summary>
    public double Until { get; private set; }
    public bool IsOpen => Until > Now();
    /// <summary>A visit has begun and nobody has ended it yet, even if its time is up.</summary>
    public bool Visiting => Until > 0;
    /// <summary>When it comes again; 0 = not decided yet.</summary>
    public double Next { get; private set; }
    /// <summary>What is on offer; between visits only the thing set aside.</summary>
    public IReadOnlyList<Offer> Offers => _offers;
    readonly List<Offer> _offers = new();
    /// <summary>What was bought and she has yet to look over -> how many of it she had then.</summary>
    public IReadOnlyDictionary<string, int> Looks => _looks;
    readonly Dictionary<string, int> _looks = new();
    double _nextLook;
    readonly string _path;

    public Shop(string path = "user://shop.json", ShopData? data = null, Func<double>? now = null)
    {
        _path = path;
        Data = data ?? ShopData.Load();
        if (now != null) Now = now;
        if (!FileAccess.FileExists(path)) return;
        var parsed = Json.ParseString(FileAccess.GetFileAsString(path));
        if (parsed.VariantType != Variant.Type.Dictionary) return;
        var d = parsed.AsGodotDictionary();
        if (!d.ContainsKey("until") || !d.ContainsKey("offers")) return;
        Until = d["until"].AsDouble();
        if (d.ContainsKey("next")) Next = d["next"].AsDouble();
        foreach (var e in d["offers"].AsGodotArray().Select(x => x.AsGodotDictionary()))
            _offers.Add(new Offer(e["id"].AsString(), e["basket"].AsString(), e["price"].AsInt32(), e["off"].AsInt32(), e["left"].AsInt32(),
                e["goal"].AsString(), e["aside"].AsBool()));
        if (d.ContainsKey("looks"))
            foreach (var (id, count) in d["looks"].AsGodotDictionary()) _looks[id.AsString()] = count.AsInt32();
        if (d.ContainsKey("next_look")) _nextLook = d["next_look"].AsDouble();
        // over while she was not running, or the clock was set back
        if (Until > 0 && (!IsOpen || Until > Now() + Data.Minutes.Most * 60)) Leave();
    }

    /// <summary>
    /// A new visit: fresh stock, with the thing set aside in its old place at its old price. False if one is going on.
    /// </summary>
    public bool Open(Finds finds, Collection has, Func<float> roll)
    {
        if (IsOpen) return false;
        var kept = _offers.Where(o => o.Aside && o.Left > 0 && finds.ById(o.Id) != null).Take(1).ToList();
        _offers.Clear();
        _offers.AddRange(kept);
        Stock(finds, has, roll);
        Until = Now() + 60 * (Data.Minutes.Least + roll() * (Data.Minutes.Most - Data.Minutes.Least));
        Next = Until + Pause(roll);
        Save();
        return true;
    }

    double Pause(Func<float> roll) => 60 * (Data.Every.Least + roll() * (Data.Every.Most - Data.Every.Least));

    /// <summary>Decides when it comes next, counted from now (<paramref name="first"/>: the very first time).</summary>
    public void PlanNext(Func<float> roll, bool first = false)
    {
        Next = Now() + (first ? 60 * Data.First : Pause(roll));
        Save();
    }

    /// <summary>The visit going on lasts at least this much longer (the user is looking at the sheet, or could not see the sign).</summary>
    public void StayFor(double seconds)
    {
        if (!Visiting || Until >= Now() + seconds) return;
        Until = Now() + seconds;
        Save();
    }

    /// <summary>Debug: the visit ends this soon.</summary>
    public void CutTo(double seconds)
    {
        if (!Visiting) return;
        Until = Now() + seconds;
        Save();
    }

    /// <summary>The visit is over (its time is up, or it was sent away): only what was set aside stays.</summary>
    public void Leave()
    {
        Until = 0;
        _offers.RemoveAll(o => !o.Aside || o.Left == 0);
        Save();
    }

    /// <summary>Buys <paramref name="n"/> of an offer: the money goes, the things are hers. All of them or nothing.</summary>
    public Sale Buy(int index, int n, Drack purse, Collection into)
    {
        if (!IsOpen || index < 0 || index >= _offers.Count || n < 1) return Sale.Closed;
        var offer = _offers[index];
        if (offer.Left < n) return Sale.SoldOut;
        if (!purse.Spend((long)offer.Cost * n)) return Sale.TooDear;
        _offers[index] = offer with { Left = offer.Left - n, Aside = offer.Aside && offer.Left > n };
        Save();
        for (var i = 0; i < n; i++) into.Add(offer.Id);
        return Sale.Sold;
    }

    /// <summary>It is time for the next look (also when the clock was set back).</summary>
    public bool LookDue => _nextLook <= Now() || _nextLook > Now() + 60 * Math.Max(Data.LookFirst.Most, Data.LookEvery.Most);
    public void QueueLook(string id, int count) { _looks[id] = count; Save(); }
    public void DropLook(string id) { if (_looks.Remove(id)) Save(); }
    /// <summary>The next look is this many minutes off.</summary>
    public void PlanLook((int Least, int Most) minutes, Func<float> roll)
    {
        _nextLook = Now() + 60 * (minutes.Least + roll() * (minutes.Most - minutes.Least));
        Save();
    }

    /// <summary>Keeps an offer for the next visit (only one: another lets go of the first), or lets go of it again.</summary>
    public bool SetAside(int index, bool on = true)
    {
        if (!IsOpen || index < 0 || index >= _offers.Count || on && _offers[index].Left == 0) return false;
        for (var i = 0; i < _offers.Count; i++)
            if (i == index || on) _offers[i] = _offers[i] with { Aside = on && i == index };
        Save();
        return true;
    }

    /// <summary>
    /// One of this at this price in the place of an ordinary thing (a joke day's, a festival's), if it can be of this basket; never of
    /// the special one, one kept back or brought for a goal, or one that is to <paramref name="stay"/>.
    /// </summary>
    public bool Slip(string id, int price, string basket = "", Func<string, bool>? stay = null)
    {
        bool Free(Offer o) => o.Basket != ShopData.Special && !o.Aside && o.Goal.Length == 0 && stay?.Invoke(o.Id) != true;
        var at = _offers.FindIndex(o => Free(o) && o.Basket == basket);
        if (at < 0) at = _offers.FindIndex(Free);
        if (!IsOpen || at < 0 || _offers.Any(o => o.Id == id)) return false;
        _offers[at] = new Offer(id, _offers[at].Basket, price, 0, 1);
        Save();
        return true;
    }

    /// <summary>These are not for sale any more, nor kept for the next visit: their places stay, empty.</summary>
    public void Withdraw(Func<string, bool> which)
    {
        var any = false;
        for (var i = 0; i < _offers.Count; i++)
            if (_offers[i].Left > 0 && which(_offers[i].Id)) { _offers[i] = _offers[i] with { Left = 0, Aside = false }; any = true; }
        if (any) Save();
    }

    // ---- the stock ----

    /// <summary>Can the shop sell this at all? Not what she makes herself, nor the orbs a wish takes; junk only for a goal.</summary>
    bool Sells(Finds finds, Finds.Find f, bool goal = false) =>
        !f.Made && (goal || !f.Junk) && !finds.WishSet.Contains(f.Id) && Data.Rarities.ContainsKey(finds.RarityOf(f).Id);

    void Stock(Finds finds, Collection has, Func<float> roll)
    {
        bool Free(Finds.Find f) => _offers.All(o => o.Id != f.Id);
        int Room(ShopData.Basket b) => b.Count - _offers.Count(o => o.Basket == b.Id);
        string Rarity(Finds.Find f) => finds.RarityOf(f).Id;

        // one of the things she is saving for, at random, of those the shop has something for
        var goals = finds.Goals(has).Select(g => (g.Id, Things: finds.StillToFind(g, has).Select(m => m.Thing).Where(f => Sells(finds, f, goal: true)).ToList()))
            .Where(g => g.Things.Count > 0).ToList();
        if (goals.Count > 0)
        {
            var goal = goals[Index(goals.Count, roll)];
            for (var i = 0; i < Data.GoalTimes; i++)
            {
                if (roll() >= Data.GoalChance) continue;
                var thing = ByShare(finds, goal.Things.Where(f => Free(f) && Data.Baskets.Any(b => b.Rarities.Contains(Rarity(f)) && Room(b) > 0)), roll);
                if (thing != null) Add(finds, thing, Data.Baskets.First(b => b.Rarities.Contains(Rarity(thing)) && Room(b) > 0).Id, roll, goal.Id);
            }
        }
        // the special before the baskets, so that they do not take what she has never had
        if (_offers.All(o => o.Basket != ShopData.Special))
        {
            var fine = finds.All.Where(f => Sells(finds, f) && Free(f) && Data.SpecialRarities.Contains(Rarity(f))).ToList();
            var fresh = fine.Where(f => !has.Known(f.Id)).ToList();
            if (ByShare(finds, fresh.Count > 0 ? fresh : fine, roll) is { } special) Add(finds, special, ShopData.Special, roll);
        }
        foreach (var basket in Data.Baskets)
            while (Room(basket) > 0
                && ByShare(finds, finds.All.Where(f => Sells(finds, f) && Free(f) && basket.Rarities.Contains(Rarity(f))), roll) is { } thing)
                Add(finds, thing, basket.Id, roll);
        // in the order of the baskets, the special last
        var order = Data.Baskets.Select(b => b.Id).Append(ShopData.Special).ToList();
        var sorted = _offers.OrderBy(o => order.IndexOf(o.Basket)).ThenBy(o => finds.ById(o.Id)!.Rarity).ToList();
        _offers.Clear();
        _offers.AddRange(sorted);
    }

    void Add(Finds finds, Finds.Find find, string basket, Func<float> roll, string goal = "")
    {
        var terms = Data.Rarities[finds.RarityOf(find).Id];
        var count = Data.Stacks.Contains(find.Category) ? Between(terms.Stack, roll) : 1;
        var off = basket != ShopData.Special && roll() < terms.DiscountChance
            ? Between((terms.Off.Least / Data.Step, terms.Off.Most / Data.Step), roll) * Data.Step : 0;
        _offers.Add(new Offer(find.Id, basket, find.Junk ? Data.JunkPrice : terms.Price, off, count, goal));
    }

    static int Index(int count, Func<float> roll) => Math.Min(count - 1, (int)(roll() * count));
    static int Between((int Least, int Most) range, Func<float> roll) => range.Least + Index(range.Most - range.Least + 1, roll);

    /// <summary>One of these as a dig would have it: the rarity by its share, then the category by its weight, then the find.</summary>
    static Finds.Find? ByShare(Finds finds, IEnumerable<Finds.Find> from, Func<float> roll)
    {
        var pool = from.ToList();
        if (pool.Count == 0) return null;
        T One<T>(IEnumerable<T> all, Func<T, double> weight)
        {
            var list = all.ToList();
            var at = roll() * list.Sum(weight);
            foreach (var x in list)
                if ((at -= weight(x)) < 0) return x;
            return list[^1];
        }
        var rarity = One(pool.Select(f => f.Rarity).Distinct(), r => Math.Max(0.0001, finds.Rarities[r].Chance));
        pool.RemoveAll(f => f.Rarity != rarity);
        var category = One(pool.Select(f => f.Category).Distinct(), c => Math.Max(0.0001, finds.Categories.FirstOrDefault(x => x.Id == c)?.Weight ?? 1));
        return One(pool.Where(f => f.Category == category), f => Math.Max(0.0001, f.Weight));
    }

    void Save()
    {
        var offers = new Godot.Collections.Array();
        foreach (var o in _offers)
            offers.Add(new Godot.Collections.Dictionary { ["id"] = o.Id, ["basket"] = o.Basket, ["price"] = o.Price, ["off"] = o.Off, ["left"] = o.Left, ["goal"] = o.Goal, ["aside"] = o.Aside });
        var looks = new Godot.Collections.Dictionary();
        foreach (var (id, count) in _looks) looks[id] = count;
        using var f = FileAccess.Open(_path, FileAccess.ModeFlags.Write);
        f?.StoreString(Json.Stringify(new Godot.Collections.Dictionary { ["until"] = Until, ["next"] = Next, ["offers"] = offers, ["looks"] = looks, ["next_look"] = _nextLook }, "  "));
    }
}
