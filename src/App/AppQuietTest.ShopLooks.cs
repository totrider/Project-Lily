using System;
using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;

namespace Lily.App;

public partial class AppQuietTest
{
    /// <summary>What was bought gets a first look later: once per kind, only what is new to her, the rarest first, spread out.</summary>
    async Task TestShopLooks()
    {
        const string shopPath = "user://shoplooks_selftest.json", havePath = "user://shoplooks_selftest_collection.json", pursePath = "user://shoplooks_selftest_purse.json";
        foreach (var path in new[] { shopPath, havePath, pursePath })
            if (FileAccess.FileExists(path)) DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(path));
        var now = 1_800_000_000.0;
        void Pass(double seconds) => now += seconds;
        Shop Again() => new(shopPath, now: () => now);
        var have = new Collection(havePath);
        var purse = new Drack(pursePath);
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://shoplooks_selftest_contract.json");
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0, Collection = have, Drack = purse, Shop = Again() };
        AddChild(brain);
        var (shop, finds, data) = (brain.Shop, brain.Finds, brain.Shop.Data);
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        _body.AbortWalk();
        _win.Position = new Vector2I(900, GroundY);
        _body.StartOnGround();
        _body.PropChance = 0;
        _body.PropSpeed = 2;
        await Delay(0.2);

        var sold = finds.All.Where(f => !f.Made && !f.Joke && !f.Gift && !finds.WishSet.Contains(f.Id)).ToList();
        var mute = sold.Where(f => f.Trivia.Length == 0 && brain.BoughtLines(f).Length == 0).Select(f => f.Id).ToList();
        Check(mute.Count == 0, $"looks: everything the shop can sell has words that fit a bought thing (none: {string.Join(", ", mute)})");
        Check(data.LookOpeners.Length > 2 && brain.BoughtLines(finds.ById("troll_tooth")!).Length > 0
            && !brain.BoughtLines(finds.ById("crown")!).Any(l => l.Contains("down there")), "looks: a line about digging it up is left out");

        // a visit: everything bought, all there is of it; one of them she had before
        have.Clear();
        foreach (var id in shop.Looks.Keys.ToList()) shop.DropLook(id);
        purse.Add(10_000_000);
        brain.DebugShop();
        var old = shop.Offers[0].Id;
        have.Add(old);
        for (var i = 0; i < shop.Offers.Count; i++)
            while (shop.Offers[i].Left > 0) brain.BuyOffer(i);
        Check(shop.Offers.Any(o => have.Count(o.Id) > 1) && shop.Looks.Count == shop.Offers.Count - 1 && !shop.Looks.ContainsKey(old),
            $"looks: one per kind however many were bought, and none for what she had before ({shop.Looks.Count})");
        var best = shop.Looks.Keys.Select(id => finds.ById(id)!.Rarity).OrderByDescending(r => r).Take(data.LooksMost).ToList();
        Pass(3600 * 24);
        _body.DebugWander();
        _body.AbortWalk();
        Check(!_body.Propping, "looks: none while the shop is still here");
        brain.DebugShopLeaves();
        Check(shop.Looks.Count == data.LooksMost && shop.Looks.Keys.Select(id => finds.ById(id)!.Rarity).OrderByDescending(r => r).SequenceEqual(best), "looks: only the rarest few of a visit");
        Check(Again().Looks.OrderBy(l => l.Key).SequenceEqual(shop.Looks.OrderBy(l => l.Key)), "looks: a restart remembers them");

        async Task<bool> Pause()
        {
            await WaitUntil(() => !bubble.Showing && _body.IdleOnGround, 20);
            _body.DebugWander();
            var started = _body.Propping;
            if (!started) _body.AbortWalk();
            return started;
        }

        Check(!await Pause(), "looks: not straight after the shop has gone");
        Pass(data.LookFirst.Most * 60 + 1);
        brain.IdleFor = () => 600;
        Check(!await Pause(), "looks: not while the user is away");
        brain.IdleFor = () => 0;
        Check(await Pause() && shop.Looks.Count == data.LooksMost, "looks: some minutes later she takes one out");
        _body.BeginCarry();
        await Delay(0.3);
        _body.EndCarry();
        Check(shop.Looks.Count == data.LooksMost, "looks: picked up before she has said a word, it keeps its place");
        Pass(61);
        Check(await Pause(), "looks: and she tries again");
        await WaitUntil(() => _body.PropHeldUp, 10);
        Check(brain.LastLook is { } first && first.Rarity == best[0] && !shop.Looks.ContainsKey(first.Id) && bubble.Showing && brain.LastLookLine.Length > 0,
            $"looks: the rarest first, with its own words ({brain.LastLook?.Name}: {brain.LastLookLine})");
        await WaitUntil(() => !_body.Propping, 30);
        Check(have.Count(brain.LastLook!.Id) > 0 && !await Pause(), "looks: back in her pouch, and the next one takes its time");

        // used up, or she came by another one: nothing left to say
        var left = shop.Looks.Keys.ToList();
        have.Take(left[0], have.Count(left[0]));
        have.Add(left[1]);
        Pass(data.LookEvery.Most * 60 + 1);
        Check(await Pause() && !shop.Looks.ContainsKey(left[0]) && !shop.Looks.ContainsKey(left[1]), "looks: what is used up or has had its say meanwhile is let go");
        await WaitUntil(() => !_body.Propping, 30);
        foreach (var id in shop.Looks.Keys.ToList()) shop.DropLook(id);
        Check(brain.DebugLook().StartsWith("nothing"), "looks: with none left there is nothing to show");
        _body.PropSpeed = 1;
        _body.AbortWalk();
        brain.QueueFree();
        bubble.QueueFree();
        await Delay(0.1);
    }
}
