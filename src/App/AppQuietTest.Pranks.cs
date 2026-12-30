using System;
using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;
using Lily.Intro;

namespace Lily.App;

public partial class AppQuietTest
{
    /// <summary>April Fools: the legendary boot, the crystal she is not in, and the shop on its head with its invisible robe.</summary>
    async Task TestPranks()
    {
        const string prankPath = "user://pranks_selftest.cfg", shopPath = "user://pranks_selftest_shop.json", havePath = "user://pranks_selftest_collection.json", pursePath = "user://pranks_selftest_purse.json";
        foreach (var path in new[] { prankPath, shopPath, havePath, pursePath })
            if (FileAccess.FileExists(path)) DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(path));
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        _body.AbortWalk();
        _win.Position = new Vector2I(500, GroundY);
        _body.StartOnGround();
        await Delay(0.2);

        var today = new DateTime(2027, 3, 31, 12, 0, 0);
        var idle = 0.0;
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => Screen);
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://pranks_selftest_contract.json");
        var have = new Collection(havePath);
        Brain Another() => new(_desk, _body, bubble, () => state, Remarks.Load())
            { UrgeScale = 0, RemarkChance = 0, Now = () => today, Refs = References.Load(), Collection = have, Drack = new Drack(pursePath), Shop = new Shop(shopPath), IdleFor = () => idle, Vanish = _ => { } };
        var brain = Another();
        AddChild(brain);
        brain.StartPranks(prankPath);
        var pranks = brain.Jokes.Days.First(d => d.Season == "april_fools").Pranks;
        var find = pranks.Find!;
        Check(find is { Say.Length: > 1, Reveal.Length: > 1 } && find.Props.All(p => brain.Finds.ById(p) is { Junk: true } && BodySprite.FindPicture(p) != null) && pranks.Crystal is { Say.Length: > 1 }
            && pranks.Shop!.Say.Values.All(l => l.Length > 1), "pranks: the words are there, and what she shows off with is junk");
        var robe = brain.Finds.ById(pranks.Shop!.Thing);
        Check(robe is { Joke: true, Made: true } && BodySprite.FindPicture(robe.Id) != null, "pranks: the invisible robe has its (empty) box");
        var dice = new RandomNumberGenerator { Seed = 3 };
        Check(Enumerable.Range(0, 3000).All(_ => brain.Finds.Pick(dice.Randf)!.Id != robe!.Id), "pranks: the robe is never dug up");

        // the legendary boot
        _body.DigSpeed = 4;
        Check(!brain.CrystalPrankDue && !brain.ShopUpsideDown && !brain.TurnShopOver(), "pranks: none of it on an ordinary day");
        var before = have.Total;
        async Task<bool> Dig()
        {
            _body.DigOnWander!();
            if (!_body.Digging) return false;
            await WaitUntil(() => !_body.Digging, 60);
            await WaitUntil(() => _body.IdleOnGround && !bubble.Showing, 20);
            return true;
        }
        Check(await Dig() && brain.LastFakeFind == null, "pranks: the day before she digs as always");
        today = today.AddDays(1);
        idle = 3600;
        await Dig();
        Check(brain.LastFakeFind == null, "pranks: no fake find while the user is away: they would miss it");
        idle = 0;
        before = have.Total;
        for (var i = 0; i < 25 && brain.LastFakeFind == null; i++)
        {
            before = have.Total;
            _body.DigOnWander!();
            await WaitUntil(() => brain.LastFakeFind != null || !_body.Digging, 60);
            if (brain.LastFakeFind == null) await WaitUntil(() => _body.IdleOnGround && !bubble.Showing, 20);
        }
        var fake = brain.LastFakeFind;
        Check(fake is { Junk.Junk: true } && bubble.Text.Contains(fake.Value.Junk.Name) && have.Total == before, $"pranks: on 1 April she is thrilled with some junk ({bubble.Text})");
        await WaitUntil(() => find.Reveal.Contains(bubble.Text), 30);
        Check(find.Reveal.Contains(bubble.Text) && _body.DigCheers >= 3, $"pranks: then she owns up ({bubble.Text})");
        await WaitUntil(() => !_body.Digging, 60);
        Check(fake != null && have.Total == before + 1 && have.Count(fake.Value.Real.Id) >= 1 && brain.LastFind == fake.Value.Real && !fake.Value.Real.Junk, $"pranks: and the real find is hers ({fake?.Real.Name})");
        Check(brain.PrankTimes("find") == 1, "pranks: that was one");
        var again = 0;
        for (var i = 0; i < 6; i++)
        {
            await WaitUntil(() => _body.IdleOnGround && !bubble.Showing, 20);
            await Dig();
            again = brain.PrankTimes("find");
        }
        Check(again == 1, "pranks: not again so soon");

        // backwards day
        await WaitUntil(() => _body.IdleOnGround && !bubble.Showing, 20);
        var back = pranks.Backwards!;
        Check(back is { Start.Length: > 1, Middle.Length: > 1, End.Length: > 1, Strolls: > 2 }, "pranks: words for backwards day");
        _body.WanderPause = (0.2, 0.4);
        _body.OddPause = (0.2, 0.4);
        _win.Position = new Vector2I(Screen.Position.X + Screen.Size.X / 2, GroundY);
        _body.WanderEnabled = true;
        _body.Pace = () => 2f;
        Check(brain.DebugBackwards().StartsWith("she walks") && _body.WalksBackwards, "pranks: she walks backwards");
        var heard = new System.Collections.Generic.HashSet<string>();
        int wrong = 0, seen = 0, last = _win.Position.X;
        var until = Time.GetTicksMsec() + 60000;
        while (Time.GetTicksMsec() < until && !heard.Overlaps(back.End))
        {
            await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame);
            if (bubble.Showing) heard.Add(bubble.Text);
            var moved = _win.Position.X - last;
            last = _win.Position.X;
            if (moved == 0 || Math.Abs(moved) > 60 || !_body.WalksBackwards || !_sprite.Current.Contains("walk")) continue;
            seen++;
            if (moved > 0 == _sprite.WantsRight || _sprite.FacingRight != _sprite.WantsRight) wrong++;
        }
        Check(seen > 20 && wrong == 0, $"pranks: she looks the other way than she goes ({seen} steps, {wrong} wrong)");
        Check(heard.Overlaps(back.Start) && heard.Overlaps(back.Middle) && heard.Overlaps(back.End) && !_body.WalksBackwards, $"pranks: she finds nothing odd in it, and owns up at the end ({string.Join(" | ", heard)})");
        _body.Chase(() => Screen.Position.X + 300, 20, 20, null, _ => { }, false, 3f);
        await WaitUntil(() => !_body.IsChasing, 20);
        Check(!_sprite.WantsRight || _win.Position.X > Screen.Position.X + 300, "pranks: afterwards she walks the right way round");

        // her silly walk
        await WaitUntil(() => _body.IdleOnGround && !bubble.Showing, 20);
        var silly = pranks.Silly!;
        Check(silly is { Start.Length: > 1, Middle.Length: > 1, End.Length: > 1, Strolls: > 2 }, "pranks: words for her silly walk");
        Check(_sprite.SpeedOf("silly_side", 0) > _sprite.SpeedOf("walk_side", 0) && _sprite.HasAnimation("sillyp_side"), "pranks: the silly walk is drawn, for both directions, with a speed of its own");
        _win.Position = new Vector2I(Screen.Position.X + Screen.Size.X / 2, GroundY);
        Check(brain.DebugSillyWalk().StartsWith("she walks") && _body.WalksSilly && !_body.WalksBackwards, "pranks: she walks her silly walk");
        heard.Clear();
        (seen, wrong, last) = (0, 0, _win.Position.X);
        var plain = 0;
        until = Time.GetTicksMsec() + 60000;
        while (Time.GetTicksMsec() < until && !heard.Overlaps(silly.End))
        {
            await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame);
            if (bubble.Showing) heard.Add(bubble.Text);
            var moved = _win.Position.X - last;
            last = _win.Position.X;
            if (_body.WalksSilly && _sprite.Current.StartsWith("walk")) plain++;
            if (moved == 0 || Math.Abs(moved) > 60 || !_sprite.Current.StartsWith("silly")) continue;
            seen++;
            if (moved > 0 != _sprite.WantsRight || _sprite.Current != (_sprite.WantsRight ? "sillyp_side" : "silly_side")) wrong++;
        }
        Check(seen > 20 && wrong == 0 && plain == 0, $"pranks: every stroll of it is a silly one, the way she looks ({seen} steps, {wrong} wrong, {plain} ordinary)");
        Check(heard.Overlaps(silly.Start) && heard.Overlaps(silly.Middle) && heard.Overlaps(silly.End) && !_body.WalksOddly, $"pranks: it is an official walk, until she owns up ({string.Join(" | ", heard)})");
        await WaitUntil(() => _body.IdleOnGround && !_sprite.Current.Contains("_side"), 20);
        _body.Chase(() => Screen.Position.X + 300, 20, 20, null, _ => { }, false, 3f);
        await WaitUntil(() => _sprite.Current.Contains("_side"), 10);
        Check(_sprite.Current.StartsWith("walk"), $"pranks: afterwards she walks as always ({_sprite.Current})");
        await WaitUntil(() => !_body.IsChasing, 20);

        // the day picks between the two, and never both in one go
        Check(brain.JokeDay != null && !Enumerable.Range(0, 60).Any(_ => _body.OddWalkOnWander!()), "pranks: no second odd walk right after one");

        // what she wears comes along
        var hers = _sprite.FrameImage("silly_side", 2).GetData();
        _sprite.SetOutfit("april_fools");
        var worn = _sprite.FrameImage("silly_side", 2);
        Check(!hers.AsSpan().SequenceEqual(worn.GetData()) && worn.GetSize() == _sprite.FrameImage("walk_side", 2).GetSize(), "pranks: she wears her clothes in it");
        _sprite.SetOutfit("");
        Check(hers.AsSpan().SequenceEqual(_sprite.FrameImage("silly_side", 2).GetData()), "pranks: and her own again afterwards");

        _body.Pace = null;
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        _body.WanderPause = (3, 7);
        _body.OddPause = (1, 2.5);
        _body.AbortWalk();

        // the crystal
        var transit = new CrystalTransit(_win, 0, _desk, _body, _sprite, () => Screen, () => CrystalTint.Fallback) { Speed = 2f };
        AddChild(transit);
        Check(brain.CrystalPrankDue, "pranks: the crystal she arrives in is to be empty");
        transit.PopNothing(brain.CrystalPrankSprung, brain.CrystalPrankOver);
        await WaitUntil(() => transit.Crystal is { Ready: true }, 10);
        await Delay(12);
        Check(transit is { Waiting: true, Banged: false } && _body.Asleep && !_desk.OverlayVisible && brain.CrystalPrankDue, "pranks: it waits for the click, however long that takes");
        transit.CallOff();
        Check(!transit.Busy && transit.Crystal == null && brain.CrystalPrankDue, "pranks: hidden meanwhile it goes, and is not used up");
        transit.PopNothing(brain.CrystalPrankSprung, brain.CrystalPrankOver);
        await WaitUntil(() => transit.Crystal is { Ready: true }, 10);
        transit.Crystal!.Click();
        Check(!transit.Waiting && !transit.Crystal.Broken && transit.Crystal.Clicks == 0 && !brain.CrystalPrankDue, "pranks: one click is enough, and it does not crack");
        await WaitUntil(() => transit.Banged, 5);
        Check(transit.Banged && _body.Asleep, "pranks: only confetti comes out");
        await WaitUntil(() => _desk.OverlayVisible, 15);
        var edge = Math.Min(_win.Position.X - Screen.Position.X, Screen.End.X - _win.Position.X - _win.Size.X);
        Check(_desk.OverlayVisible && !_body.Asleep && edge is >= 0 and < 40 && _win.Position.Y == GroundY && !transit.Busy, $"pranks: she walks in from the side of the screen ({edge} px from it)");
        await WaitUntil(() => pranks.Crystal!.Say.Contains(bubble.Text), 30);
        edge = Math.Min(_win.Position.X - Screen.Position.X, Screen.End.X - _win.Position.X - _win.Size.X);
        Check(pranks.Crystal!.Say.Contains(bubble.Text) && edge > 100, $"pranks: and asks what the matter is ({bubble.Text})");
        var later = Another();
        AddChild(later);
        later.StartPranks(prankPath);
        Check(!later.CrystalPrankDue && later.PrankTimes("find") == 1, "pranks: started again that day she remembers what she has played");
        today = today.AddYears(1);
        Check(later.CrystalPrankDue && later.PrankTimes("find") == 0, "pranks: and next year she plays them again");
        today = today.AddYears(-1);
        later.QueueFree();
        transit.QueueFree();

        // the shop
        await WaitUntil(() => _body.IdleOnGround && !bubble.Showing, 20);
        var sign = new ShopSignWindow();
        AddChild(sign);
        sign.Open(Screen.Position);
        var sheet = new ShopWindow(brain);
        AddChild(sheet);
        brain.OpenShopSheet = () => sheet.Open(Screen);
        brain.CloseShopSheet = sheet.Close;
        brain.StartShop(sign);
        brain.Drack.Empty();
        brain.Drack.Add(5);
        brain.DebugShop();
        var offers = brain.Shop.Offers;
        var at = offers.ToList().FindIndex(o => o.Id == robe!.Id);
        Check(sign is { Standing: true, UpsideDown: true } && offers.Count == 10 && at >= 0 && offers[at] is { Cost: 1, Left: 1 } && pranks.Shop!.Say["come"].Contains(brain.LastShopLine),
            $"pranks: the shop's sign stands on its head, and there is a robe for one copper ({brain.LastShopLine})");
        await WaitUntil(() => sign.Outline.Length > 2, 10);
        var feet = sign.Position.Y + sign.Outline.Max(p => p.Y);
        Check(Math.Abs(feet - Screen.End.Y) <= 2, "pranks: on its head it still stands on the ground");
        var bag = new CharacterWindow(brain.Finds, new Collection("user://pranks_selftest_none.json")) { Her = brain };
        AddChild(bag);
        bag.Open(Screen);
        bag.ShowTab(robe!.Tab);
        Check(bag.Slots.All(s => s.Id != robe.Id), "pranks: the inventory does not give the robe away");
        bag.QueueFree();
        brain.DebugShopSheet();
        Check(sheet.TurnedOver, "pranks: the stall opens on its head");
        await WaitUntil(() => !sheet.TurnedOver, 15);
        Check(!sheet.TurnedOver && sheet.Upright, $"pranks: and turns the right way up by itself (on its head {sheet.TurnedOver}, upright {sheet.Upright}, showing {sheet.Showing})");
        sheet.Select(at);
        sheet.BuyButton.EmitSignal(BaseButton.SignalName.Pressed);
        Check(have.Count(robe.Id) == 1 && brain.Drack.Purse == 4 && pranks.Shop!.Say["bought"].Contains(brain.LastShopLine), $"pranks: bought, and on it goes ({brain.LastShopLine})");
        sheet.Close();
        await WaitUntil(() => !sheet.Visible, 5);
        brain.DebugShopSheet();
        Check(!sheet.TurnedOver, "pranks: opened again it is the right way up");
        sheet.Close();
        await WaitUntil(() => !sheet.Visible, 5);
        brain.DebugShop();
        Check(brain.Shop.Offers.All(o => o.Id != robe.Id), "pranks: one invisible robe is enough");
        today = today.AddDays(1);
        brain.DebugShop();
        Check(!sign.UpsideDown && !brain.TurnShopOver(), "pranks: the day after the sign is the right way up");
        brain.LeaveShop();

        _body.DigSpeed = 1;
        sign.QueueFree();
        sheet.QueueFree();
        brain.QueueFree();
        bubble.QueueFree();
        _body.AbortWalk();
        await Delay(0.2);
    }
}
