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
    // the dragon oven and the heart waffle iron: forged, better than the pan for what belongs in them, cut short nothing is used up
    async Task TestOven()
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
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://oven_selftest_contract.json");
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0 };
        AddChild(brain);
        var pantry = new Pantry("user://oven_selftest_pantry.json");
        var have = new Collection("user://oven_selftest_collection.json");
        pantry.Clear();
        have.Clear();
        brain.Pantry = pantry;
        brain.Collection = have;
        var gull = new CritterWindow();
        AddChild(gull);
        gull.Open(Screen.Position);
        brain.StartFood(gull);
        brain.StartCooking();
        _body.DiveOnWander = null;
        _body.CookOnWander = null;

        Check(BodySprite.WindowSize.X is > 250 and < 330, $"none of the kitchen's pictures counts as a frame of her: her window keeps its size ({BodySprite.WindowSize})");
        var data = brain.CookingData;
        CookingData.Recipe Recipe(string id) => data.Recipes.Single(r => r.Id == id);
        void Stock(CookingData.Recipe recipe)
        {
            pantry.Clear();
            foreach (var (id, n) in recipe.Needs)
                while (data.Have(id, pantry.Stock) < n) pantry.AddStock(data.Groups.TryGetValue(id, out var g) ? g.Of[0] : id);
        }

        var baked = data.Recipes.Where(r => r.MadeWith(CookingData.Oven)).ToList();
        var hearts = data.Recipes.Where(r => r.MadeWith(CookingData.Iron)).ToList();
        var bare = baked.Where(r => Brain.OvenKitFor(r) == null || BodySprite.FoodPicture(r.Makes) == null || brain.FoodData.ById(r.Makes) == null)
            .Concat(hearts.Where(r => Brain.IronKitFor() == null || BodySprite.Part($"heart_{r.Makes}_00.png") == null)).Select(r => r.Id).ToList();
        Check(baked.Count == 5 && hearts.Count == 2 && bare.Count == 0, $"five dishes for the oven, two for the iron, all with their pictures ({string.Join(", ", bare)})");
        Check(new[] { CookingData.Oven, CookingData.Iron }.All(id => brain.Finds.ById(id) is { Made: true, Recipe.Count: > 0 } && BodySprite.FindPicture(id) != null), "both can be forged");
        Check(new[] { "oven", "sniff", "hot", "iron", "shut", "peek", "peek_done" }.All(k => data.Lines.GetValueOrDefault(k) is { Length: > 0 }), "she has something to say at each step");

        var (pie, bread, waffles) = (Recipe("pumpkin_pie"), Recipe("bread"), Recipe("waffles"));
        have.Add("frying_pan");
        Check(brain.Equipped(pie) && brain.Equipped(waffles) && !brain.Equipped(bread), "with only a pan: pie and waffles, but no bread");
        have.Take("frying_pan", 1);
        have.Add(CookingData.Oven);
        Check(brain.Equipped(pie) && brain.Equipped(bread) && !brain.Equipped(waffles), "with only the oven: pie and bread, but no waffles");

        // bread, all the way
        brain.DebugMood("energy", 0.9);
        Stock(bread);
        brain.DebugCook(bread.Id, better: true);
        await WaitUntil(() => _body.BakeStage == "in", 30);
        Check(_sprite.PotShowing && !_sprite.FireShowing, "the dragon burns by itself, no campfire");
        await WaitUntil(() => _body.BakeStage == "bake" && _body.CookFlips == 2, 40);
        Check(_body.Cooking && pantry.Stocked == bread.Needs.Values.Sum(), "she sniffs twice while it bakes");
        await WaitUntil(() => _body.BakeStage == "out", 30);
        await WaitUntil(() => _sprite.FireShowing, 30);
        Check(_body.Cooking, "it comes out steaming");
        await WaitUntil(() => !_body.Cooking, 60);
        Check(brain.LastDish?.Id == "bread" && pantry.Count("bread") == 1 && pantry.Stocked == 0 && !_sprite.PotShowing && !_sprite.FireShowing && have.Count(CookingData.Oven) == 1,
            "the bread is stashed, the oven packed away and still hers");

        // cut short with the pie in the dragon
        Stock(pie);
        brain.DebugCook(pie.Id, better: true);
        await WaitUntil(() => _body.BakeStage == "bake", 40);
        _body.Sleep();
        Check(!_body.Cooking && !_sprite.PotShowing && pantry.Stocked == pie.Needs.Values.Sum() && pantry.Count(pie.Makes) == 0, "cut short at the oven, the ingredients are still hers");
        _body.Wake();
        await Delay(0.3);

        // waffles in the iron
        Stock(waffles);
        brain.DebugCook(waffles.Id, better: true);
        await WaitUntil(() => _body.BakeStage == "shut", 40);
        Check(_sprite.FireShowing && !_sprite.PotShowing, "the iron is held over the campfire");
        await WaitUntil(() => _body.BakeStage == "peek", 40);
        Check(_body.CookFlips == 1, "she peeks: too pale");
        await WaitUntil(() => _body.BakeStage == "done", 40);
        Check(_body.CookFlips >= 2, "and then it is golden");
        await WaitUntil(() => !_body.Cooking, 60);
        Check(pantry.Count("waffles") == 1 && have.Count(CookingData.Iron) == 1 && !_sprite.FireShowing, "waffles out of the iron");

        var inventory = new CharacterWindow(brain.Finds, have) { Cooking = data, Food = brain.FoodData, Pantry = pantry };
        AddChild(inventory);
        inventory.Open(Screen);
        inventory.ShowTab("food");
        Texture2D? Icon() => inventory.Slots.Single(s => s.Id == "waffles").Button.GetChildren().OfType<TextureRect>().First().Texture;
        Check(Icon() == BodySprite.Part("heart_waffles_00.png"), "her inventory shows them as hearts");
        have.Take(CookingData.Iron, 1);
        inventory.Refresh();
        Check(Icon() == BodySprite.FoodPicture("waffles"), "and as squares without the iron");
        inventory.QueueFree();

        pantry.Clear();
        have.Clear();
        gull.QueueFree();
        brain.QueueFree();
        bubble.QueueFree();
    }
}
