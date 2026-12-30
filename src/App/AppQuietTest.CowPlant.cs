using System;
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
    /// <summary>The cow plant: grown, its cake, the gulp, inside (a scene), knocks, out again, and always a present; cut short in every way.</summary>
    async Task TestCowPlant()
    {
        var monitor = new Rect2I(Screen.Position, Screen.Size + new Vector2I(0, 40));
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.Monitors = () => new[] { monitor };
        IReadOnlyList<(int From, int To)> taken = Array.Empty<(int, int)>();
        _body.TaskbarBusy = (_, _) => taken;
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        _body.AbortWalk();
        _win.Position = new Vector2I(300, GroundY);
        _body.StartOnGround();
        await Delay(0.2);

        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://cow_selftest_contract.json");
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0 };
        AddChild(brain);
        var have = new Collection("user://cow_selftest_collection.json");
        have.Clear();
        brain.Collection = have;
        brain.Pantry = new Pantry("user://cow_selftest_pantry.json");
        brain.Skills = new Skills("user://cow_selftest_skills.json");
        brain.Drack = new Drack("user://cow_selftest_drack.json");
        brain.Drack.Empty();
        var plot = new PlantWindow();
        AddChild(plot);
        plot.Open(Screen.Position);
        var cow = new CowPlant();
        AddChild(cow);
        cow.Open(Screen.Position);
        brain.UseCow(cow);
        brain.StartPlants(plot, "");
        _body.PlantOnWander = null;
        _body.PlantSpeed = 5f;
        var spat = 0;
        void Began(string kind) { if (kind == "spit") spat++; }
        _body.TumbleBegan += Began;

        var crop = brain.PlantData.Crops.First(c => c.Id == "cow_plant");
        Check(cow.Loaded && crop is { Event: true, Chance: > 0, Cow: not null } && BodySprite.Part("plant_cow_plant_00.png") != null
            && crop.Cow!.Gifts.All(g => g != "junk" && brain.Finds.Pick(() => 0.5f, category: g) is { } f && BodySprite.FindPicture(f.Id) != null),
            "cow plant: its pictures, a chance of its own, and only proper things to give");
        Check(BodySprite.WindowSize.X < 600, $"cow plant: its big pictures do not count as frames of her ({BodySprite.WindowSize.X})");

        int Total() => brain.Finds.All.Sum(f => have.Count(f.Id));
        bool Owes() => brain.Owed.For("plant") != null;
        async Task Baited(bool fromRight = false)
        {
            await WaitUntil(() => brain.PlantStage < 0 && !cow.InUse && _body.IdleOnGround && !_body.InScene, 30);
            _win.Position = new Vector2I(fromRight ? Screen.End.X - 500 : 300, GroundY);
            var free = taken;
            taken = new[] { (Screen.Position.X, Screen.Position.X + 800), (Screen.Position.X + 1150, Screen.End.X) };      // it comes up in the middle
            brain.DebugSprout("cow_plant");
            taken = free;
            brain.SyncPlants();
            brain.DebugTend();
            await WaitUntil(() => brain.PlantStage == 3 && !_body.Planting && _body.IdleOnGround, 40);
        }

        // ---- the whole of it, left alone ----
        await Baited();
        Check(brain.PlantStage == 3 && cow.InUse && cow.Out && cow.Doing is "offer" or "bait" && plot.Show.Plant == null && Owes() && _body.IdleOnGround,
            $"cow plant: watered it grows up and holds out its cake; what it gives is settled ({brain.PlantStage}, {cow.Doing})");
        Check(Math.Abs(cow.Cake.X - brain.PlantFoot.X) > 100 && cow.FacesRight == cow.Cake.X > brain.PlantFoot.X, "cow plant: the cake is held out to its side");
        var (before, coins) = (Total(), brain.Drack.Purse);
        var began = brain.DebugTend();
        await WaitUntil(() => _body.Planting && cow.Doing is "snatch" or "gape", 30);
        Check(!_body.InScene && Math.Abs(_win.Position.X + BodySprite.WindowSize.X / 2f - cow.Cake.X) < BodySprite.WindowSize.X && _body.FacingRight != cow.FacesRight,
            $"cow plant: she stands at the cake, facing it, and the cake is gone; no scene yet ({began})");
        await WaitUntil(() => _body.Swallowed, 20);
        Check(_body.InScene && _body.SceneName == "swallowed" && cow.Doing is "gulp" or "chew" && cow.Clickable && brain.PlantStage == 3, $"cow plant: gulp, she is in it, and it is a scene ({cow.Doing})");
        var middle = (Vector2)_win.Position + (Vector2)_win.Size / 2;
        Check(middle.DistanceTo(cow.Belly) < 3, "cow plant: her window is where its belly is");
        brain.SyncPlants();
        _body.RaiseSelf();
        await Delay(0.1);
        Check(_body.Swallowed && _body.InScene, "cow plant: the windows being put in order again changes nothing");
        await WaitUntil(() => spat == 1, 40);
        Check(spat == 1 && _body.Tumbling && !_body.InScene && !_body.Swallowed && !cow.Clickable && brain.CowKnocks == 0, "cow plant: left alone it spits her out by itself, and the scene is over");
        await WaitUntil(() => brain.LastCowGift.Length > 0, 30);
        Check(_body.IdleOnGround && !Owes() && Total() == before + 1 && brain.Drack.Purse > coins && brain.PlantStage == 4, $"cow plant: on her feet again she gets what it swallowed before her ({brain.LastCowGift})");
        await WaitUntil(() => brain.PlantStage < 0 && !cow.InUse, 30);
        Check(!cow.InUse && brain.PlantStage < 0 && _body.IdleOnGround, "cow plant: it licks its lips and wilts");

        // ---- knocks; she comes from the other side ----
        await Baited(true);
        Check(cow.FacesRight, "cow plant: it holds the cake to the side she is on");
        brain.PlantData.Crops[brain.PlantData.Crops.FindIndex(c => c.Id == "cow_plant")] = crop with { Cow = crop.Cow! with { Inside = (400, 400), Knock = 150 } };
        brain.DebugTend();
        await WaitUntil(() => _body.Swallowed, 30);
        cow.Click();
        await Delay(0.3);
        Check(brain.CowKnocks == 1 && _body.Swallowed, "cow plant: one knock, and it still has her");
        Check(!_body.Grab() && brain.CowKnocks == 2 && _body.State != BodyController.BodyState.Carried, "cow plant: she cannot be picked up in there; it counts as a knock");
        _body.LetGo();
        brain.DebugKnock();
        await WaitUntil(() => spat == 2, 10);
        Check(spat == 2, "cow plant: enough of it and out she comes, long before her time");
        before = Total();
        _body.Grab();                                                      // caught in the air: she never tumbles to rest
        await WaitUntil(() => brain.LastCowGift.Length > 0, 20);
        Check(Total() == before + 1 && !Owes(), "cow plant: caught in the air she gets her present all the same");
        _body.LetGo();

        // ---- picked up on the way, hidden inside, covered up, cleared ----
        await Baited();
        brain.DebugTend();
        await WaitUntil(() => cow.Doing is "snatch" or "gape", 30);
        Check(_body.Grab() && brain.PlantStage == 3 && cow.Doing is "offer" or "bait" && Owes(), $"cow plant: snatched away from its mouth, it holds its cake out again ({cow.Doing})");
        _body.LetGo();
        await WaitUntil(() => _body.IdleOnGround, 20);
        before = Total();
        brain.DebugTend();
        await WaitUntil(() => _body.Swallowed, 30);
        _body.Sleep();
        Check(!_body.InScene && !_body.Swallowed && !Owes() && Total() == before + 1 && brain.PlantStage < 0, "cow plant: hidden while in there she is out of it, and paid");
        _body.Wake();
        await WaitUntil(() => _body.IdleOnGround, 20);

        await Baited();
        brain.DebugTend();
        await WaitUntil(() => _body.Swallowed, 30);
        var n = spat;
        taken = new[] { (Screen.Position.X, Screen.End.X) };
        brain.SyncPlants();
        Check(!cow.Out, "cow plant: a button in its place hides it");
        await WaitUntil(() => spat > n, 10);
        Check(spat > n, "cow plant: and it does not keep her in there unseen");
        await WaitUntil(() => !Owes(), 20);
        Check(!Owes(), "cow plant: paid all the same");
        taken = Array.Empty<(int, int)>();

        await Baited();
        brain.DebugTend();
        await WaitUntil(() => _body.Swallowed, 30);
        before = Total();
        brain.SetPlantsOn(false);
        Check(!_body.Swallowed && !_body.InScene && _body.Tumbling && !Owes() && Total() == before + 1, "cow plant: plants switched off, out she comes, paid");
        await WaitUntil(() => _body.IdleOnGround && !cow.InUse, 20);
        Check(_body.IdleOnGround && !cow.InUse, "cow plant: and all is as before");

        _body.TumbleBegan -= Began;
        brain.QueueFree();
        cow.QueueFree();
        plot.QueueFree();
        bubble.QueueFree();
        have.Clear();
        _body.PlantSpeed = 1f;
        _body.TaskbarBusy = null;
        _body.Monitors = () => _body.Screens();
    }
}
