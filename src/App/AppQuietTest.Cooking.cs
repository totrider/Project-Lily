using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;

namespace Lily.App;

public partial class AppQuietTest
{
    // cooking: ingredients out of the dumpster, a forged pan, pancakes over her fire; cut short, nothing is used up
    async Task TestCooking()
    {
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        _body.AbortWalk();
        _win.Position = new Vector2I(900, GroundY);
        _body.StartOnGround();
        await Delay(0.2);

        const string pantryPath = "user://cooking_selftest_pantry.json";
        const string havePath = "user://cooking_selftest_collection.json";
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://cooking_selftest_contract.json");
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0 };
        AddChild(brain);
        var pantry = new Pantry(pantryPath);
        var have = new Collection(havePath);
        pantry.Clear();
        have.Clear();
        brain.Pantry = pantry;
        brain.Collection = have;
        var gull = new CritterWindow();
        AddChild(gull);
        gull.Open(Screen.Position);
        brain.StartFood(gull);
        brain.FoodData.CookieChance = brain.FoodData.CookieCrack = 0;      // (the party test is about those)
        brain.StartCooking();
        _body.DiveOnWander = null;
        _body.CookOnWander = null;

        var data = brain.CookingData;
        var recipe = data.Recipes.Single(r => r.Id == "pancakes");
        Check(brain.Finds.ById(recipe.Tool) is { Made: true, Recipe.Count: > 0 } && brain.FoodData.ById(recipe.Makes) is { Weight: 0 }
            && recipe.Needs.Keys.SelectMany(k => data.Groups.TryGetValue(k, out var g) ? g.Of : new[] { k }).All(k => data.ById(k) != null && BodySprite.Part($"ingredient_{k}_00.png") != null),
            "the pancake recipe holds together: a pan she can forge, ingredients with pictures, and pancakes that never come out of a bin");

        data.HaulChance = 1;
        brain.DebugDive("none");
        await WaitUntil(() => !_body.Diving, 30);
        Check(pantry.Stocked >= 1, $"a dive brings up ingredients ({pantry.Stocked})");

        foreach (var (id, n) in recipe.Needs)
            while (data.Have(id, pantry.Stock) < n) pantry.AddStock(data.Groups.TryGetValue(id, out var g) ? g.Of[0] : id);
        Check(brain.Cookable() == null, "without a frying pan she cannot cook");
        var panFind = brain.Finds.ById(recipe.Tool)!;
        foreach (var (id, n) in panFind.Recipe!) { have.Take(id, have.Count(id)); for (var i = 0; i < n; i++) have.Add(id); }
        Check(!brain.Finds.CanForge(panFind, have), "a pan does not take her only stick: she cooks on it");
        have.Add("stick");
        Check(brain.Finds.CanForge(panFind, have), "but it may take the last ore and coal she has");
        have.Take("stick", 1);
        have.SetSaved(panFind.Id, true);
        Check(brain.Finds.CanForge(panFind, have) && brain.Finds.StillToFind(brain.Finds.Goals(have).Single(g => g.Id == panFind.Id), have).Count == 0,
            "and the stick too when the user asked her to save up for it");
        have.SetSaved(panFind.Id, false);
        var eats = brain.FoodData;
        Check(eats.SnackChance(1) == 0 && eats.SnackChance(eats.SnackHungryBelow) == 0 && eats.SnackChance(0.1) > eats.SnackChance(0.4) && eats.SnackChance(0.4) > 0,
            $"rested she leaves her stash alone; the more tired, the likelier a snack ({eats.SnackChance(0.4):0.00}, {eats.SnackChance(0.1):0.00})");
        have.Add(recipe.Tool);
        have.Take("stick", have.Count("stick"));                             // what the dive brought up must not make another dish
        pantry.Clear();
        foreach (var (id, n) in recipe.Needs)
            while (data.Have(id, pantry.Stock) < n) pantry.AddStock(data.Groups.TryGetValue(id, out var g) ? g.Of[0] : id);
        Check(brain.Cookable() == recipe, "with the pan and the ingredients she can");
        var acorns = pantry.Stock("acorn");
        Check(brain.BuriedAcorn(true) && brain.TripAcorns(true) is >= 1 and <= 3 && pantry.Stock("acorn") >= acorns + 2, $"acorns also turn up where she digs and in her sack ({pantry.Stock("acorn")})");
        while (pantry.TakeStock("acorn")) { }
        var waffles = data.Recipes.Single(r => r.Id == "waffles");

        var inventory = new CharacterWindow(brain.Finds, have) { Cooking = data, Food = brain.FoodData, Pantry = pantry };
        AddChild(inventory);
        inventory.Open(Screen);
        inventory.ShowTab("tool");
        inventory.Select(recipe.Tool);
        Check(recipe.Needs.Keys.All(k => inventory.DetailText.Contains(data.NameOf(k))), $"the pan, among her tools, says what it cooks ({inventory.DetailText})");
        inventory.QueueFree();

        brain.DebugMood("energy", 0.9);
        var stocked = pantry.Stocked;
        brain.DebugCook();
        await WaitUntil(() => _body.CookFlips >= 1, 30);
        _body.Sleep();
        Check(!_body.Cooking && pantry.Stocked == stocked && pantry.Count("pancakes") == 0, "cut short, the ingredients are still hers");
        _body.Wake();
        await Delay(0.3);

        data.OnHead = 1;
        brain.DebugCook();
        await WaitUntil(() => !_body.Cooking, 60);
        Check(brain.LastDish?.Id == "pancakes" && pantry.Count("pancakes") == 1 && pantry.Stocked == stocked - recipe.Needs.Values.Sum(),
            $"cooked and stashed, the ingredients used up ({pantry.Count("pancakes")} pancakes, {pantry.Stocked} left)");

        foreach (var (id, n) in recipe.Needs)
            while (data.Have(id, pantry.Stock) < n) pantry.AddStock(data.Groups.TryGetValue(id, out var g) ? g.Of[0] : id);
        brain.DebugMood("energy", 0.1);
        brain.DebugCook();
        await WaitUntil(() => !_body.Cooking, 60);
        Check(pantry.Eaten("pancakes") == 1 && pantry.Count("pancakes") == 1 && brain.Energy > 0.5, $"worn out, she eats them there and then ({brain.Energy:0.00})");

        foreach (var (id, n) in waffles.Needs)
            while (data.Have(id, pantry.Stock) < n) pantry.AddStock(data.Groups.TryGetValue(id, out var g) ? g.Of[0] : id);
        brain.DebugMood("energy", 0.9);
        brain.DebugCook("waffles");
        await WaitUntil(() => !_body.Cooking, 60);
        Check(waffles.Tool == recipe.Tool && brain.LastDish?.Id == "waffles" && pantry.Count("waffles") == 1,
            $"waffles come out of the same pan ({pantry.Count("waffles")})");

        // the copper pot: every stirred dish is made in it once she has it, in the pan until then
        var stirred = data.Recipes.Where(r => r.Better == CookingData.Pot).ToList();
        var bare = stirred.Where(r => Brain.PotKitFor(r) == null).Select(r => r.Id).ToList();
        Check(stirred.Count == 13 && bare.Count == 0 && brain.Finds.ById(CookingData.Pot) is { Made: true, Recipe.Count: 3 } && BodySprite.FindPicture(CookingData.Pot) != null,
            $"the copper pot can be forged, and has a picture of all {stirred.Count} dishes ({string.Join(", ", bare)})");
        var stew = stirred.Single(r => r.Id == "vegetable_stew");
        void Stock()
        {
            pantry.Clear();
            foreach (var (id, n) in stew.Needs)
                while (data.Have(id, pantry.Stock) < n) pantry.AddStock(data.Groups.TryGetValue(id, out var g) ? g.Of[0] : id);
        }
        Stock();
        Check(brain.Equipped(stew), "without the pot a stew is made in the pan");
        have.Take(recipe.Tool, have.Count(recipe.Tool));
        Check(!brain.Equipped(stew), "with neither it is not");
        have.Add(CookingData.Pot);
        Check(brain.Equipped(stew) && !brain.Equipped(recipe), "the pot alone will do for a stew, not for pancakes");
        brain.DebugMood("energy", 0.9);
        brain.DebugCook(stew.Id, better: true);
        await WaitUntil(() => _body.PotStage == "stir", 30);
        Check(_sprite.PotShowing && !_sprite.FireShowing, "the pot stands over its own fire");
        await WaitUntil(() => _body.PotStage == "taste", 40);
        Check(_body.CookFlips >= 5, $"she stirs, then tastes ({_body.CookFlips} rounds)");
        await WaitUntil(() => !_body.Cooking, 60);
        Check(pantry.Count(stew.Makes) == 1 && pantry.Stocked == 0 && !_sprite.PotShowing && have.Count(CookingData.Pot) == 1, "the stew is stashed, and the pot packed away");
        Stock();
        brain.DebugCook(stew.Id, better: true);
        await WaitUntil(() => _body.PotStage == "stir", 30);
        _body.Sleep();
        Check(!_body.Cooking && !_sprite.PotShowing && pantry.Stocked == stew.Needs.Values.Sum(), "cut short at the pot, the ingredients are still hers");
        _body.Wake();
        await Delay(0.3);

        pantry.Clear();
        have.Clear();
        gull.QueueFree();
        brain.QueueFree();
        bubble.QueueFree();
    }
}
