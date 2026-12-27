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
    // dumpster diving: the bin lands, she goes in head first, comes up and stands again; a grab or hiding ends it at once
    async Task TestDive()
    {
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        _body.AbortWalk();
        _win.Position = new Vector2I(900, GroundY);
        _body.StartOnGround();
        await Delay(0.2);

        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://dive_selftest_contract.json");
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0 };
        AddChild(brain);

        var dived = false;
        var surfaced = false;
        bool? ended = null;
        var plan = new BodyController.DivePlan(1.0, 0.5, () => dived = true, () => surfaced = true, done => ended = done);
        Check(_body.Dive(plan) && _body.Diving && !_body.IdleOnGround, "a dive starts, and she is busy with it");
        await WaitUntil(() => ended != null, 30);
        Check(dived && surfaced && ended == true && !_body.Diving && _body.IdleOnGround, "she dives, comes up and stands again");

        ended = null;
        _body.Dive(plan);
        await Delay(0.2);
        _body.Sleep();
        Check(ended == false && !_body.Diving, "hiding her ends the dive at once");
        _body.Wake();
        await Delay(0.2);

        // food: what she finds is stashed, unless the gull gets it; eating it gives energy back
        const string pantryPath = "user://dive_selftest_pantry.json";
        const string havePath = "user://dive_selftest_collection.json";
        foreach (var path in new[] { pantryPath, havePath })
            if (FileAccess.FileExists(path)) DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(path));
        var pantry = new Pantry(pantryPath);
        var have = new Collection(havePath);
        brain.Pantry = pantry;
        brain.Collection = have;
        var gull = new CritterWindow();
        AddChild(gull);
        gull.Open(Screen.Position);
        brain.StartFood(gull);
        brain.FoodData.CookieChance = brain.FoodData.CookieCrack = 0;      // (the party test is about those)
        _body.DiveOnWander = null;

        brain.DebugDive("fries");
        await WaitUntil(() => brain.GullAbout, 30);
        Check(brain.GullAbout && gull.Now != CritterWindow.Doing.Away, "french fries: the gull always comes");
        gull.Click();
        await WaitUntil(() => !_body.Diving, 30);
        Check(brain.LastGull == "shooed" && pantry.Count("fries") == 1 && have.Count("grey_feather") == 1, "a click shoos it: the fries are stashed, and there is a feather");

        await WaitUntil(() => gull.Now == CritterWindow.Doing.Away, 10);
        brain.DebugDive("fries");
        await WaitUntil(() => brain.LastGull == "stolen", 30);
        await WaitUntil(() => !_body.Diving, 30);
        Check(brain.LastGull == "stolen" && pantry.Count("fries") == 1, "left alone, the gull takes them");

        brain.DebugMood("energy", 0.2);
        var sitSeconds = _body.SitSeconds;                 // she sits on a window, and long enough to finish
        _body.SitSeconds = (60, 60);
        var w = _desk.Open(new DesktopRect(500, 600, 600, 300));
        _desk.Focus(w);
        _body.FollowActiveWindows = true;
        _body.WanderEnabled = true;
        await WaitUntil(() => _body.State == BodyController.BodyState.Perched, 8);
        _body.WanderEnabled = false;
        Check(_body.SitDown(), "she sits down to eat");
        await WaitUntil(() => _body.Sitting != null && brain.DebugSnack() == "snack time", 10);
        await WaitUntil(() => pantry.Count("fries") == 0, 15);
        Check(pantry.Count("fries") == 0 && pantry.Eaten("fries") == 1 && brain.Energy > 0.7, $"the fries give her energy back ({brain.Energy:0.00})");
        var inventory = new CharacterWindow(brain.Finds, have) { Food = brain.FoodData, Pantry = pantry };
        AddChild(inventory);
        inventory.Open(Screen);
        inventory.ShowTab("food");
        inventory.Select("fries");
        var slot = inventory.Slots.Single(s => s.Id == "fries");
        var never = inventory.Slots.First(s => s.Count == 0 && pantry.Eaten(s.Id) == 0);
        Check(slot.Count == 0 && slot.Button.GetChild<CanvasItem>(0).Modulate == CharacterWindow.Spent && inventory.DetailName == brain.FoodData.ById("fries")!.Name
            && never.Button.GetChild<CanvasItem>(0).Modulate != CharacterWindow.Spent, "the last one eaten, she still knows the food; one she never had is a shadow");
        inventory.QueueFree();

        _body.StandUp();
        await WaitUntil(() => _body.Sitting == null, 10);
        _body.SitSeconds = sitSeconds;
        _desk.Close(w);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 8);

        pantry.Clear();
        have.Clear();
        gull.QueueFree();
        brain.QueueFree();
        bubble.QueueFree();
    }
}
