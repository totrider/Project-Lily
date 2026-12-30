using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;

namespace Lily.App;

public partial class AppQuietTest
{
    /// <summary>The travelling shop's stock, prices, discounts, buying, the thing set aside, and what a restart remembers.</summary>
    async Task TestShop()
    {
        const string shopPath = "user://shop_selftest.json", havePath = "user://shop_selftest_collection.json", pursePath = "user://shop_selftest_purse.json";
        foreach (var path in new[] { shopPath, havePath, pursePath })
            if (FileAccess.FileExists(path)) DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(path));
        var finds = Finds.Load();
        var have = new Collection(havePath);
        var purse = new Drack(pursePath);
        var now = 1_800_000_000.0;
        var dice = new RandomNumberGenerator { Seed = 5 };
        Shop Again() => new(shopPath, now: () => now);
        var shop = Again();
        var data = shop.Data;
        Finds.Find Of(Shop.Offer o) => finds.ById(o.Id)!;
        string Rarity(Shop.Offer o) => finds.RarityOf(Of(o)).Id;
        // many visits, each over before the next
        List<List<Shop.Offer>> Visits(int n) => Enumerable.Range(0, n).Select(_ =>
        {
            shop.Open(finds, have, dice.Randf);
            var stock = shop.Offers.ToList();
            shop.Leave();
            return stock;
        }).ToList();

        Check(data.Baskets.Sum(b => b.Count) == 9 && finds.Rarities.All(r => data.Rarities.ContainsKey(r.Id)), "shop: the rules load, with terms for every rarity");
        Check(!shop.IsOpen && shop.Offers.Count == 0 && shop.Buy(0, 1, purse, have) == Shop.Sale.Closed && !shop.SetAside(0), "shop: before the first visit there is nothing");

        var visits = Visits(400);
        var all = visits.SelectMany(v => v).ToList();
        Check(visits.All(v => v.Count == 10 && data.Baskets.All(b => v.Count(o => o.Basket == b.Id) == b.Count) && v.Count(o => o.Basket == ShopData.Special) == 1), "shop: every basket is full, and there is one special");
        Check(visits.All(v => v.Select(o => o.Id).Distinct().Count() == v.Count), "shop: nothing is on offer twice");
        Check(all.All(o => (o.Basket == ShopData.Special ? data.SpecialRarities : data.Baskets.First(b => b.Id == o.Basket).Rarities).Contains(Rarity(o))), "shop: each basket keeps to its rarities");
        Check(all.All(o => !Of(o).Made && !Of(o).Junk && !finds.WishSet.Contains(o.Id) && o.Goal == ""), "shop: no weapons, tools, wish orbs or junk");
        Check(all.All(o => o.Price == data.Rarities[Rarity(o)].Price), "shop: the price goes by rarity");
        Check(all.All(o => data.Stacks.Contains(Of(o).Category) ? o.Left >= data.Rarities[Rarity(o)].Stack.Least && o.Left <= data.Rarities[Rarity(o)].Stack.Most : o.Left == 1), "shop: materials come in stacks by rarity, anything else one of a kind");
        Check(all.All(o => o.Off == 0 || o.Basket != ShopData.Special && o.Off % data.Step == 0 && o.Off >= data.Rarities[Rarity(o)].Off.Least && o.Off <= data.Rarities[Rarity(o)].Off.Most), "shop: a discount stays inside its rarity's range, and the special has none");
        double Share(string rarity) { var of = all.Where(o => o.Basket != ShopData.Special && Rarity(o) == rarity).ToList(); return of.Count(o => o.Off > 0) / (double)of.Count; }
        Check(Share("common") is > 0.25 and < 0.35 && Share("uncommon") is > 0.14 and < 0.26 && Share("rare") is > 0.06 and < 0.14, $"shop: discounts are rarer on rarer things ({Share("common"):0.00}, {Share("uncommon"):0.00}, {Share("rare"):0.00})");
        Check(new Shop.Offer("x", "", 60, 35, 1).Cost == 39 && new Shop.Offer("x", "", 1, 60, 1).Cost == 1 && new Shop.Offer("x", "", 1600, 0, 1).Cost == 1600, "shop: a discount comes off the price, rounded up");

        // the special: something she has never had, while there is such a thing
        var fine = finds.All.Where(f => !f.Made && !f.Junk && f.Rarity >= 2 && !finds.WishSet.Contains(f.Id)).ToList();
        foreach (var f in fine.Skip(3)) have.Add(f.Id);
        var fresh = fine.Take(3).Select(f => f.Id).ToHashSet();
        Check(Visits(30).All(v => fresh.Contains(v.Single(o => o.Basket == ShopData.Special).Id)), "shop: the special is something she has never had");
        foreach (var f in fine.Take(3)) have.Add(f.Id);
        Check(Visits(5).All(v => v.Count(o => o.Basket == ShopData.Special) == 1), "shop: with everything found there is still a special");

        // brought along for what she is saving for
        have.Clear();
        have.SetSaved("w_portal_gun", true);
        have.SetSaved("wings_drake", true);
        have.SetSaved("w_light_true", true);
        visits = Visits(600);
        var brought = visits.Count(v => v.Any(o => o.Goal != "")) / 600.0;
        Check(brought is > 0.69 and < 0.81, $"shop: three visits in four bring something she is saving for ({brought:0.00})");
        Check(visits.All(v => v.Count == 10 && v.Where(o => o.Goal != "").Select(o => o.Goal).Distinct().Count() <= 1 && v.Count(o => o.Goal != "") <= data.GoalTimes), "shop: for one goal a visit, inside the ordinary number of things");
        var goals = finds.Goals(have).ToDictionary(g => g.Id, g => finds.StillToFind(g, have).Select(m => m.Thing.Id).ToHashSet());
        var forGoal = visits.SelectMany(v => v).Where(o => o.Goal != "").ToList();
        Check(forGoal.All(o => goals[o.Goal].Contains(o.Id)) && goals.Keys.All(g => forGoal.Any(o => o.Goal == g)), "shop: what it brings is missing for that goal, and every goal gets its turn");
        Check(forGoal.Any(o => Of(o).Junk) && visits.SelectMany(v => v).Where(o => Of(o).Junk).All(o => o.Goal != "" && o.Price == data.JunkPrice), "shop: junk only for a goal, and cheap");
        foreach (var (id, things) in goals) foreach (var t in things) for (var i = 0; i < 12; i++) have.Add(t);
        Check(Visits(40).All(v => v.All(o => o.Goal == "")), "shop: with nothing missing it brings nothing extra");

        // a visit, and what a restart remembers
        have.Clear();
        purse.Empty();
        Check(shop.Open(finds, have, dice.Randf) && shop.IsOpen && shop.Until - now >= data.Minutes.Least * 60 && shop.Until - now <= data.Minutes.Most * 60, "shop: a visit lasts as long as it should");
        var stock = shop.Offers.ToList();
        Check(!shop.Open(finds, have, dice.Randf) && shop.Offers.SequenceEqual(stock), "shop: opening it again does not change the stock");
        Check(Again() is { IsOpen: true } same && same.Offers.SequenceEqual(stock) && System.Math.Abs(same.Until - shop.Until) < 1, "shop: nor does a restart");

        // buying
        var at = stock.FindIndex(o => o.Left >= 2);
        var pick = stock[at];
        purse.Add(pick.Cost * 2 - 1);
        Check(shop.Buy(at, 2, purse, have) == Shop.Sale.TooDear && have.Count(pick.Id) == 0 && purse.Purse == pick.Cost * 2 - 1 && shop.Offers[at] == pick, "shop: a copper short, nothing changes hands");
        purse.Add(1);
        Check(shop.Buy(at, pick.Left + 1, purse, have) == Shop.Sale.SoldOut && purse.Purse == pick.Cost * 2, "shop: not more than there is");
        Check(shop.Buy(at, 2, purse, have) == Shop.Sale.Sold && have.Count(pick.Id) == 2 && purse.Purse == 0 && shop.Offers[at].Left == pick.Left - 2, "shop: two bought: the money goes, they are hers, two fewer are left");
        Check(new Drack(pursePath).Purse == 0 && new Collection(havePath).Count(pick.Id) == 2 && Again().Offers[at].Left == pick.Left - 2, "shop: and all of it is saved");
        purse.Add(1_000_000);
        while (shop.Offers[at].Left > 0) shop.Buy(at, 1, purse, have);
        Check(shop.Buy(at, 1, purse, have) == Shop.Sale.SoldOut && shop.Offers.Count == 10 && !shop.SetAside(at) && have.Count(pick.Id) == pick.Left, "shop: sold out, it stays on the shelf empty and cannot be set aside");
        Check(shop.Buy(99, 1, purse, have) == Shop.Sale.Closed && shop.Buy(at, 0, purse, have) == Shop.Sale.Closed && shop.Buy(at, -3, purse, have) == Shop.Sale.Closed, "shop: nonsense buys nothing");

        // set aside
        var one = shop.Offers.ToList().FindIndex(o => o.Left > 0);
        var special = shop.Offers.ToList().FindIndex(o => o.Basket == ShopData.Special);
        Check(shop.SetAside(one) && shop.SetAside(special) && shop.Offers.Count(o => o.Aside) == 1 && shop.Offers[special].Aside, "shop: only one thing is set aside at a time");
        Check(shop.SetAside(special, false) && shop.Offers.All(o => !o.Aside) && shop.SetAside(special), "shop: and it can be let go of");
        var held = shop.Offers[special];
        now = shop.Until + 1;
        Check(!shop.IsOpen && shop.Buy(special, 1, purse, have) == Shop.Sale.Closed, "shop: when its time is up it sells nothing");
        shop = Again();
        Check(!shop.IsOpen && shop.Offers.SequenceEqual(new[] { held }), "shop: over while she was not running: only the thing set aside is kept");
        shop.Open(finds, have, dice.Randf);
        Check(shop.Offers.Count == 10 && shop.Offers.Count(o => o == held) == 1 && shop.Offers.Count(o => o.Basket == ShopData.Special) == 1, "shop: it is there again at the same price, in its own place");
        Check(shop.Buy(shop.Offers.ToList().IndexOf(held), 1, purse, have) == Shop.Sale.Sold && shop.Offers.All(o => !o.Aside), "shop: bought, it is not set aside any more");
        shop.Leave();
        Check(!shop.IsOpen && shop.Offers.Count == 0 && Again().Offers.Count == 0, "shop: sent away, it is gone");
        shop.Open(finds, have, dice.Randf);
        now -= 86400;
        Check(!Again().IsOpen, "shop: a clock set back does not keep it for a day");

        // through her, as the sheet and the debug window will
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://shop_selftest_contract.json");
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0, Finds = finds, Collection = have, Drack = purse, Shop = Again() };
        AddChild(brain);
        have.Clear();
        var changes = 0;
        brain.Changed += () => changes++;
        var said = brain.DebugShop();
        Check(brain.Shop.IsOpen && changes == 1 && said.Split((char)10).Length == 11, $"shop: a visit through her ({said.Split((char)10)[0]})");
        var bought = brain.DebugBuy();
        Check(bought.StartsWith("bought") && have.Total == 1 && changes == 2, $"shop: she buys with her own purse ({bought})");
        Check(brain.DebugSetAside().EndsWith("set aside") && brain.DebugShopLeaves().Split((char)10).Length == 2, "shop: and it leaves with one thing set aside");

        brain.QueueFree();
        bubble.QueueFree();
        await Delay(0.1);
        await TestShopVisit();
    }
}
