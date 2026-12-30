using System;
using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;
using Lily.Platform;

namespace Lily.App;

public partial class AppQuietTest
{
    /// <summary>The shop's visits: when it comes, its sign, her part in it, the sheet, and what the inventory shows of it.</summary>
    async Task TestShopVisit()
    {
        const string shopPath = "user://shopvisit_selftest.json", havePath = "user://shopvisit_selftest_collection.json", pursePath = "user://shopvisit_selftest_purse.json";
        foreach (var path in new[] { shopPath, havePath, pursePath })
            if (FileAccess.FileExists(path)) DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(path));
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        _body.AbortWalk();
        _win.Position = new Vector2I(500, GroundY);
        _body.StartOnGround();
        await Delay(0.2);

        var now = 1_800_000_000.0;
        var idle = 0.0;
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://shop_selftest_contract.json");
        var have = new Collection(havePath);
        var shop = new Shop(shopPath, now: () => now);
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load())
            { UrgeScale = 0, RemarkChance = 0, Collection = have, Drack = new Drack(pursePath), Shop = shop, IdleFor = () => idle, Vanish = _ => { } };
        AddChild(brain);
        brain.Drack.Empty();
        var trip = new SignWindow();
        AddChild(trip);
        trip.Open(Screen.Position);
        brain.StartExpeditions(trip);
        var sign = new ShopSignWindow();
        AddChild(sign);
        sign.Open(Screen.Position);
        var sheet = new ShopWindow(brain);
        AddChild(sheet);
        brain.OpenShopSheet = () => sheet.Open(Screen);
        brain.CloseShopSheet = sheet.Close;
        brain.StartShop(sign);
        var data = shop.Data;
        Check(new[] { "come", "look", "open", "bought", "bought_fine", "poor", "last", "gone", "left", "dismissed" }.All(m => data.Say.TryGetValue(m, out var l) && l.Length > 1)
            && BodySprite.Part("shop_sign_00.png") is { } art && (int)art.GetSize().X == ShopSignWindow.Wide, "visit: its lines and its sign are there");
        Check(!brain.ShopHere && Math.Abs(shop.Next - now - data.First * 60) < 1, "visit: the very first one is not long in coming");

        // it does not come before its time, nor to an empty chair, nor under something full screen
        brain.CheckShop();
        Check(!brain.ShopHere, "visit: not before its time");
        now = shop.Next + 1;
        idle = 600;
        brain.CheckShop();
        Check(!brain.ShopHere, "visit: not while the user is away: they would never know");
        idle = 0;
        var film = _desk.Open(new DesktopRect(Screen.Position.X, Screen.Position.Y, Screen.Size.X, Screen.Size.Y));
        _desk.Fullscreen.Add(film.Value);
        _desk.Focus(film);
        brain.CheckShop();
        Check(!brain.ShopHere, "visit: not under something full screen");
        _desk.Fullscreen.Remove(film.Value);
        _desk.Close(film);
        await WaitUntil(() => _body.IdleOnGround, 20);

        brain.CheckShop();
        Check(brain.ShopHere && shop.IsOpen && sign.Standing && shop.Offers.Count == 10 && data.Say["come"].Contains(brain.LastShopLine), $"visit: then it comes, and she says so ({brain.LastShopLine})");
        Check(shop.Next - shop.Until >= data.Every.Least * 60 - 1 && shop.Next - shop.Until <= data.Every.Most * 60 + 1, "visit: and the one after that is planned");
        float Middle() => sign.Position.X + (sign.Outline.Min(p => p.X) + sign.Outline.Max(p => p.X)) / 2;
        await WaitUntil(() => sign.Outline.Length > 2, 10);
        var feet = sign.Position.Y + sign.Outline.Max(p => p.Y);
        Check(Math.Abs(feet - Screen.End.Y) <= 2, $"visit: the sign stands on the ground ({feet:0} of {Screen.End.Y})");
        await WaitUntil(() => brain.AtShop, 60);
        var off = Math.Abs(Middle() - _body.CentreX);
        Check(brain.AtShop && off > 60 && off < 260, $"visit: she goes and stands beside it ({off:0} px)");
        await WaitUntil(() => sign.Resting, 20);
        Check(sign.Resting, "visit: the sign goes to rest like her own");
        await WaitUntil(() => !brain.AtShop, 20);
        Check(!brain.AtShop && !_body.StayingNear, "visit: after some seconds she gets on with her day");
        Check(brain.DebugExpedition().Contains("shop") && brain.Trip == Brain.Expedition.Home, "visit: no expedition while the shop is here");

        // settings of its own
        SignRest.Shop.Set(false, true);
        Check(SignRest.Expedition.Shrink && SignRest.Shop is { Shrink: false, Fade: true }, "visit: the shop's sign has its own ticks");
        SignRest.Shop.Set(true, true);
        var settings = new SettingsWindow();
        AddChild(settings);
        settings.Open(Screen);
        await Delay(0.4);
        settings.ShopSign!.Size.Value = 70;
        settings.ShopSign.FadeTick.Press();
        SignRest.LoadAll();
        Check(SignRest.Shop is { Percent: 70, Fade: false, Shrink: true } && SignRest.Expedition is { Percent: 50, Fade: true }, "settings: the two signs are set and remembered apart");
        SignRest.Shop.Set(true, true, 50);
        settings.QueueFree();

        // something full screen: the sign is out of sight, and the visit waits
        await WaitUntil(() => sign.Resting, 20);
        film = _desk.Open(new DesktopRect(Screen.Position.X, Screen.Position.Y, Screen.Size.X, Screen.Size.Y));
        _desk.Fullscreen.Add(film.Value);
        _desk.Focus(film);
        now = shop.Until + 5;
        brain.CheckShop();
        Check(!sign.Standing && brain.ShopHere, "visit: under something full screen the sign is out of sight, and the shop waits");
        _desk.Fullscreen.Remove(film.Value);
        _desk.Close(film);
        brain.SyncShop();
        Check(sign.Standing && shop.IsOpen && shop.Until - now >= 299, "visit: seen again, there are some minutes left for it");
        await WaitUntil(() => _body.IdleOnGround, 20);

        // the sheet; she has nothing yet, so what it shows is new to her
        await Delay(1);
        sign.Hover(true);
        await WaitUntil(() => sign.Full, 5);
        Check(shop.Offers.All(o => !have.Seen(o.Id)), "seen: nothing before the sheet is opened");
        sign.Click();
        await Delay(0.4);
        Check(sheet.Showing && brain.ShopSheetOpen && sheet.Cards.Count == 10 && sheet.PurseShown == "0c", "sheet: a click on the sign opens it, with a card for everything");
        Check(shop.Offers.All(o => have.Seen(o.Id) && !have.Known(o.Id)) && shop.Offers.All(o => new Collection(havePath).Seen(o.Id)), "seen: what is on offer is seen now, and that is remembered");
        await WaitUntil(() => brain.AtShop, 60);
        Check(brain.AtShop, "sheet: she comes over to look");
        Check(sheet.BuyButton.Disabled && sheet.Says.Length > 0, "sheet: with an empty purse nothing can be bought");
        foreach (var amount in new long[] { 7, 999_999, 1_239_999, 12_349_999, 99_999_999, 9_999_999_999 })
        {
            sheet.ShowPurse(amount);
            await Delay(0.1);
            Check(sheet.PurseWidth <= sheet.PurseRoom && Math.Abs(sheet.PurseLast.End.X - sheet.PurseBox.End.X) <= 1 && (amount > 999_999 || sheet.PurseSize == 18),
                $"purse: {Drack.Words(amount)} fits, against the right end ({sheet.PurseWidth} of {sheet.PurseRoom} px, size {sheet.PurseSize})");
        }
        sheet.ShowPurse(0);
        var bag = new CharacterWindow(brain.Finds, have) { Her = brain };
        AddChild(bag);
        bag.Open(Screen);
        await Delay(0.3);
        var icon = bag.PurseBag!.GetGlobalRect();
        var bar = ((Control)bag.PurseBag.GetParent().GetParent().GetParent()).GetGlobalRect();
        Check(icon.Position.Y >= bar.Position.Y - 2 && icon.End.Y <= bar.End.Y + 2 && icon.Position.X > bar.Position.X && bag.PurseBag.GetParent().GetIndex() == 0,
            $"inventory: her bag sits inside the top bar, beside her money ({icon}, the bar {bar})");
        var special = shop.Offers.ToList().FindIndex(o => o.Basket == ShopData.Special);
        var thing = brain.Finds.ById(shop.Offers[special].Id)!;
        bag.ShowTab(thing.Tab);
        bag.Select(thing.Id);
        Check(bag.DetailName == thing.Name && !bag.DetailText.Contains(thing.Say.FirstOrDefault() ?? "?"), "inventory: a thing seen in the shop has its name, but not her words about it");
        var hidden = brain.Finds.All.First(f => f.Tab == thing.Tab && !f.Made && !have.Seen(f.Id) && !have.Known(f.Id) && BodySprite.FindPicture(f.Id) != null);
        bag.Select(hidden.Id);
        Check(bag.DetailName == "???", "inventory: one she has never seen is still a secret");
        bag.QueueFree();

        brain.Drack.Add(1_000_000);
        sheet.Refresh();
        var stack = shop.Offers.ToList().FindIndex(o => o.Left > 1);
        sheet.Select(stack);
        var pile = shop.Offers[stack];
        Check(!sheet.BuyButton.Disabled && sheet.BuyAllButton.Visible && sheet.Says.Length == 0 && sheet.DetailName == brain.Finds.ById(pile.Id)!.Name, "sheet: with Drack in her purse the buttons work");
        sheet.Point(stack);
        Check(sheet.NameShown == sheet.DetailName && sheet.Hopping, "stall: pointing at a thing shows its name, and it hops");
        Check(sheet.CategoryShown.Length > 0 && !sheet.DetailText.Contains(sheet.CategoryShown), $"stall: its category is an icon now, not a word ({sheet.CategoryShown})");
        Check(brain.Finds.Categories.Where(c => brain.Finds.All.Any(f => f.Tab == c.Id && !f.Made)).All(c => ResourceLoader.Exists($"res://assets/ui/tabs/tab_{c.Id}.png")), "stall: every category has its icon");
        var frames = new System.Collections.Generic.HashSet<int>();
        await WaitUntil(() => { frames.Add(sheet.AwningFrame); return frames.Count > 2; }, 8);
        Check(frames.Count > 2, "stall: the awning moves");
        Effects.Light = true;
        await Delay(0.2);
        frames.Clear();
        await WaitUntil(() => { frames.Add(sheet.AwningFrame); return false; }, 1.5f);
        Check(frames.Count == 1, "stall: in performance mode it keeps still");
        Effects.Light = false;
        await Delay(1.5);
        sheet.BuyButton.EmitSignal(BaseButton.SignalName.Pressed);
        Check(sheet.Flying == 1 && sheet.SparkCount >= 16, "stall: what is bought flies off to her bag, with sparks");
        Check(have.Count(pile.Id) == 1 && !have.Seen(pile.Id) && shop.Offers[stack].Left == pile.Left - 1 && brain.Drack.Purse == 1_000_000 - pile.Cost && sheet.PurseShown == Drack.Words(brain.Drack.Purse), "sheet: one bought");
        sheet.BuyAllButton.EmitSignal(BaseButton.SignalName.Pressed);
        Check(have.Count(pile.Id) == pile.Left && shop.Offers[stack].Left == 0 && sheet.BuyButton.Disabled && !sheet.BuyAllButton.Visible && sheet.KeepButton.Disabled, "sheet: and the rest; sold out");
        sheet.Select(special);
        sheet.KeepButton.EmitSignal(BaseButton.SignalName.Pressed);
        Check(shop.Offers[special].Aside && sheet.DetailText.Contains("Kept"), "sheet: something kept for the next visit");

        await WaitUntil(() => sheet.Flying == 0, 5);
        Check(sheet.Flying == 0, "stall: and lands in it");

        // it never packs up under an open sheet
        now = shop.Until + 1;
        brain.CheckShop();
        Check(brain.ShopHere && shop.IsOpen && sheet.Showing, "visit: it does not pack up while the sheet is open");
        sheet.Close();
        await WaitUntil(() => !sheet.Visible, 5);
        await WaitUntil(() => !brain.AtShop, 40);
        Check(!brain.ShopSheetOpen && !brain.AtShop, "sheet: closed, she goes her way again");

        // picked up on her way to the last call: she goes on once she is put down
        _win.Position = new Vector2I(Middle() > Screen.GetCenter().X ? 40 : Screen.End.X - _win.Size.X - 40, GroundY);
        now = shop.Until - 60;
        brain.CheckShop();
        Check(data.Say["last"].Contains(brain.LastShopLine), $"visit: she calls out once more before the end ({brain.LastShopLine})");
        await WaitUntil(() => _body.IsChasing, 10);
        _body.BeginCarry();
        await Delay(1);
        _body.EndCarry();
        await WaitUntil(() => brain.AtShop, 90);
        Check(brain.AtShop, "visit: picked up on the way, she goes on once she is put down");
        now = shop.Until + 1;
        brain.CheckShop();
        await Delay(2);
        Check(!brain.ShopHere && !sign.Standing && !_body.StayingNear && shop.Offers.Count == 1 && data.Say["gone"].Contains(brain.LastShopLine), "visit: its time is up: gone, with the thing kept back");

        // a right click sends it away, at rest too; and it waits for her to be home
        await WaitUntil(() => _body.IdleOnGround, 20);
        Check(brain.DebugShop().Contains("the shop is here") && sign.Standing && shop.Offers.Count == 10 && shop.Offers.Count(o => o.Aside) == 1, "visit: called by hand, with what was kept");
        await WaitUntil(() => sign.Resting, 20);
        sign.RightClick();
        Check(!brain.ShopHere && !sign.Standing && shop.Next > now, "visit: a right click sends it away, small as it is");
        await WaitUntil(() => _body.IdleOnGround && !bubble.Showing, 20);
        brain.DebugExpedition();
        now = shop.Next + 1;
        brain.CheckShop();
        Check(brain.Trip == Brain.Expedition.Leaving && !brain.ShopHere, "visit: it waits until she is home from an expedition");
        brain.CancelExpedition();
        _body.AbortWalk();
        await WaitUntil(() => _body.IdleOnGround, 20);
        brain.CheckShop();
        Check(brain.ShopHere, "visit: and comes when she is");

        // the cross asks first; no stays, yes ends the visit there and then
        brain.DebugShopSheet();
        await Delay(0.4);
        sheet.AskLeave();
        await Delay(0.6);
        Check(sheet.Asking && sheet.Showing && brain.ShopHere, "leaving: the cross asks first");
        sheet.NoButton.EmitSignal(BaseButton.SignalName.Pressed);
        Check(!sheet.Asking && sheet.Showing && brain.ShopHere, "leaving: no, and the shopping goes on");
        now = shop.Until + 4000;
        brain.CheckShop();
        Check(sheet.Showing && shop.IsOpen, "leaving: it stays open however long it takes");
        sheet.AskLeave();
        sheet.YesButton.EmitSignal(BaseButton.SignalName.Pressed);
        Check(!sheet.Showing && !brain.ShopHere && !sign.Standing && shop.Next > now && data.Say["left"].Contains(brain.LastShopLine), $"leaving: yes, and the shop is gone ({brain.LastShopLine})");
        await WaitUntil(() => !sheet.Visible, 5);
        Check(!sheet.Visible && !brain.ShopSheetOpen, "leaving: the stall is put away");
        sign.QueueFree();
        trip.QueueFree();
        sheet.QueueFree();
        brain.QueueFree();
        bubble.QueueFree();
        _body.AbortWalk();
        await Delay(0.1);
    }
}
