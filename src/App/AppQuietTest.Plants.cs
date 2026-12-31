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
    // taskbar plants: the forged can, a patch watered, grown and picked, the plant waiting through an interruption, fading,
    // staying out of the way, and the new dishes
    async Task TestPlants()
    {
        const int bar = 40;
        var monitor = new Rect2I(Screen.Position, Screen.Size + new Vector2I(0, bar));
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.Monitors = () => new[] { monitor };
        IReadOnlyList<(int From, int To)> taken = Array.Empty<(int, int)>();
        _body.TaskbarBusy = (_, _) => taken;
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        _body.AbortWalk();
        _win.Position = new Vector2I(900, GroundY);
        _body.StartOnGround();
        await Delay(0.2);

        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://plants_selftest_contract.json");
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0 };
        AddChild(brain);
        var pantry = new Pantry("user://plants_selftest_pantry.json");
        var have = new Collection("user://plants_selftest_collection.json");
        pantry.Clear();
        have.Clear();
        brain.Pantry = pantry;
        brain.Collection = have;
        brain.Skills = new Skills("user://plants_selftest_skills.json");
        var plot = new PlantWindow();
        AddChild(plot);
        plot.Open(Screen.Position);
        brain.StartPlants(plot, "");
        _body.PlantOnWander = null;
        _body.PlantSpeed = 4f;

        var data = brain.PlantData;
        var cooking = brain.CookingData;
        bool Pictured(PlantData.Crop c) => Enumerable.Range(0, 5).All(i => BodySprite.Part($"plant_{c.Id}_{i:00}.png") != null);
        var single = data.Crops.Where(c => c.Field == null && c.Cow == null && c.Pull == null && c.Sun == null && c.Shoot == null && c.Bean == null && c.Pipe == null && c.Groove == null && c.Doze == null && c.Blow == null && c.Bomb == null && c.Crew == null && c.Moon == null).ToList();      // (TestTiberium, TestCowPlant, TestMandrake, TestSunflower, TestPeaShooter, TestBeanstalk, TestPiranha, TestGroove, TestPoppies, TestDandelion, TestBomb, TestRootlings, TestHarvestMoon)
        var grown = single.Where(c => c.Gives.Length == 0).ToList();
        Check(brain.Finds.ById(PlantData.Can) is { Made: true, Recipe.Count: > 0 } && single.Count == 20 && single.All(Pictured)
            && grown.All(c => cooking.ById(c.Id) is { Haul: false } && BodySprite.Part($"ingredient_{c.Id}_00.png") != null && cooking.Recipes.Any(r => cooking.Uses(r, c.Id)))
            && BodySprite.Part("plant_can_00.png") != null && BodySprite.FindPicture(PlantData.Can) != null,
            "the plants hold together: a can she can forge, pictures, and a dish for every crop");
        var broken = cooking.Recipes.Where(r => r.With.Length == 0).Where(r => brain.Finds.ById(r.Tool) is not { Made: true, Recipe.Count: > 0 } || brain.FoodData.ById(r.Makes) == null
            || BodySprite.FoodPicture(r.Makes) == null || r.Tool != CookingData.Jug && (BodySprite.Part($"cook_{r.Pan}_00.png") == null || BodySprite.Part($"cook_{r.Pan}_01.png") == null)
            || r.Needs.Keys.Any(k => cooking.ById(k) == null && !cooking.Groups.ContainsKey(k))).Select(r => r.Id).ToList();
        Check(broken.Count == 0 && cooking.Recipes.Count >= 30 && BodySprite.Part("cook_jug_00.png") != null && BodySprite.Part("cook_jug_01.png") != null,
            $"every recipe has its tool, ingredients and pictures ({string.Join(", ", broken)})");
        var dishes = new[] { "tomato_soup", "buttered_corn", "warm_salad" };
        Check(dishes.All(id => cooking.Recipes.FirstOrDefault(r => r.Id == id) is { } r && brain.FoodData.ById(id) is { Weight: 0 }
                && BodySprite.FoodPicture(id) != null && BodySprite.Part($"cook_{r.Pan}_00.png") != null && BodySprite.Part($"cook_{r.Pan}_01.png") != null),
            "the three new dishes hold together");
        pantry.AddStock("wheat");
        Check(cooking.Have("any_flour", pantry.Stock) == 1, "wheat counts as flour");
        pantry.Clear();

        // the whole loop
        brain.DebugSprout("tomato");
        Check(brain.PlantStage == 0 && plot.InUse && plot.Show.Out && have.Count(PlantData.Can) == 1 && Mathf.IsEqualApprox(brain.PlantFoot.Y, _win.Position.Y + BodySprite.FeetY),
            $"a patch appears on top of the taskbar, on the ground she stands on ({brain.PlantFoot})");
        brain.DebugTend();
        Check(_body.Planting && !_body.IdleOnGround && !_body.CanAct, "she goes to see to it");
        await WaitUntil(() => brain.PlantStage == 3, 40);
        await WaitUntil(() => !_body.Planting, 40);
        Check(brain.LastPlant == "picked" && pantry.Stock("tomato") == 1 && brain.SkillXp(Skills.Scavenging) > 0 && _body.IdleOnGround,
            $"watered, grown, picked: a tomato in the larder ({pantry.Stock("tomato")}, {brain.LastPlant})");
        await WaitUntil(() => brain.PlantStage < 0, 15);
        Check(!plot.InUse, "and the soil goes");

        // roaming, as she is in real use: her timer must not take her away in the middle of it
        var pause = _body.WanderPause;
        _body.WanderPause = (0.2, 0.3);
        brain.DebugSprout("corn");
        brain.DebugTend();
        _body.WanderEnabled = true;
        await WaitUntil(() => brain.LastPlant == "picked" && plot.Show.Crop != null, 40);
        var picking = _win.Position.X;
        var strayed = false;
        await WaitUntil(() => { strayed |= _body.Planting && _win.Position.X != picking; return !_body.Planting; }, 20);
        Check(!_body.Planting && !strayed && plot.Show.Crop == null && pantry.Stock("corn") == 1,
            $"roaming, she stays until the corn is in her pouch (still at it {_body.Planting}, strayed {strayed}, corn in the air {plot.Show.Crop != null})");
        _body.SetWandering(false);
        _body.AbortWalk();
        _body.WanderPause = pause;
        pantry.Clear();
        await WaitUntil(() => brain.PlantStage < 0 && _body.IdleOnGround, 15);

        // disturbed once it is watered: it grows on and waits for her
        brain.DebugSprout("corn");
        brain.DebugTend();
        await WaitUntil(() => brain.PlantStage >= 1, 40);
        _body.Sleep();
        brain.SyncPlants();
        Check(!_body.Planting && !plot.Show.Out && plot.Show.Can == null, "hidden away: she drops it, the plant hides with her");
        _body.Wake();
        brain.SyncPlants();
        await WaitUntil(() => brain.PlantStage == 3, 20);
        await WaitUntil(() => _body.IdleOnGround, 10);
        Check(brain.PlantStage == 3 && plot.Show.Out && pantry.Stock("corn") == 0, "it grew anyway and stands ripe");
        brain.DebugTend();
        await WaitUntil(() => !_body.Planting, 40);
        Check(pantry.Stock("corn") == 1, "and she comes back for it");
        await WaitUntil(() => brain.PlantStage < 0, 15);

        // in nobody's way, and it does not linger
        data.Patch = 1.5;
        brain.DebugSprout("wheat");
        taken = new[] { ((int)brain.PlantFoot.X - 20, (int)brain.PlantFoot.X + 20) };
        brain.SyncPlants();
        Check(!plot.Show.Out, "a program's button on the spot: the patch hides");
        taken = Array.Empty<(int, int)>();
        brain.SyncPlants();
        Check(plot.Show.Out, "and shows again when it is free");
        await WaitUntil(() => brain.PlantStage < 0, 10);
        Check(brain.LastPlant == "faded" && !plot.InUse && pantry.Stock("wheat") == 0, "never watered, it fades");
        taken = new[] { (Screen.Position.X, Screen.End.X) };
        brain.DebugSprout("lettuce");
        Check(brain.PlantStage < 0, "a full taskbar gets no patch");
        taken = Array.Empty<(int, int)>();

        // out of the new things, a dish
        var gull = new CritterWindow();
        AddChild(gull);
        gull.Open(Screen.Position);
        brain.StartFood(gull);
        brain.StartCooking();
        _body.DiveOnWander = null;
        _body.CookOnWander = null;
        brain.DebugMood("energy", 0.9);
        brain.DebugCook("tomato_soup");
        await WaitUntil(() => !_body.Cooking, 60);
        Check(pantry.Count("tomato_soup") == 1, "and soup from what she grew");

        // a drink from the jug, and the dish that bites back
        brain.DebugCook("strawberry_shake");
        await WaitUntil(() => !_body.Cooking, 60);
        Check(pantry.Count("strawberry_shake") + pantry.Eaten("strawberry_shake") == 1 && have.Count(CookingData.Jug) == 1, "a shake from the jug");
        brain.DebugCook("spicy_stew");
        await WaitUntil(() => !_body.Cooking, 60);
        Check(pantry.Count("spicy_stew") + pantry.Eaten("spicy_stew") == 1 && !_sprite.FireShowing, "a spicy stew, and the flames are out again");

        // the two odd plants
        brain.DebugSprout("sunflower");
        brain.DebugTend();
        await WaitUntil(() => !_body.Planting, 40);
        Check(pantry.Count("sunflower_seeds") == 1 && pantry.Stock("sunflower") == 0, "the sunflower's seeds go into her food");
        await WaitUntil(() => brain.PlantStage < 0, 15);
        var gems = brain.Finds.All.Where(f => f.Category == "gem").Sum(f => have.Count(f.Id));
        brain.DebugSprout("golden");
        brain.DebugTend();
        await WaitUntil(() => !_body.Planting, 40);
        Check(brain.Finds.All.Where(f => f.Category == "gem").Sum(f => have.Count(f.Id)) == gems + 1, "the golden plant holds a gem");

        // nods: a crop with its own, a crop without, and a dish
        await WaitUntil(() => brain.PlantStage < 0 && _body.IdleOnGround, 20);
        brain.Refs = References.Load();
        brain.Refs.Chance = 1;
        var heard = new HashSet<string>();
        foreach (var crop in new[] { "potato", "lettuce" })
        {
            brain.DebugSprout(crop);
            brain.DebugTend();
            await WaitUntil(() => { heard.Add(brain.LastMoment); return !_body.Planting; }, 40);
            await WaitUntil(() => brain.PlantStage < 0, 15);
        }
        brain.DebugCook("mash");
        await WaitUntil(() => { heard.Add(brain.LastMoment); return !_body.Cooking; }, 60);
        Check(new[] { "plant_notice", "plant_water", "plant_grow", "plant_potato", "plant_pick", "cook_start", "cook_done_mash" }.All(heard.Contains) && !bubble.Text.Contains('{'),
            $"her garden and her kitchen get their nods ({string.Join(", ", heard)})");
        brain.Refs = new References();
        await WaitUntil(() => _body.IdleOnGround, 10);

        // she goes on an expedition: the patch is out of sight till she is back, and keeps
        await WaitUntil(() => brain.PlantStage < 0 && _body.IdleOnGround, 20);
        var sign = new SignWindow();
        AddChild(sign);
        sign.Open(Screen.Position);
        brain.StartExpeditions(sign);
        data.Patch = 180;                        // (shortened further up)
        _win.Position = new Vector2I(Screen.End.X - _win.Size.X - 300, GroundY);
        brain.DebugSprout("tomato");
        var before = plot.Show.Out;
        var sent = brain.DebugExpedition();
        await WaitUntil(() => brain.Trip == Brain.Expedition.Out, 90);
        Check(before && brain.Trip == Brain.Expedition.Out && !plot.Show.Out && brain.PlantStage == 0, $"while she is out on an expedition the patch is out of sight ({sent}; {brain.Trip}, before {before}, showing {plot.Show.Out}, stage {brain.PlantStage})");
        sign.Click();
        Check(plot.Show.Out && brain.PlantStage == 0, "she is back, and so is the patch");
        await WaitUntil(() => brain.Trip == Brain.Expedition.Home && _body.IdleOnGround && !_body.Digging, 60);
        sign.QueueFree();

        pantry.Clear();
        have.Clear();
        gull.QueueFree();
        plot.QueueFree();
        brain.QueueFree();
        bubble.QueueFree();
        _body.PlantSpeed = 1f;
        _body.TaskbarBusy = null;
        _body.Monitors = () => _body.Screens();
    }
}
