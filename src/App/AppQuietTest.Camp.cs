using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;

namespace Lily.App;

// Dishes that need no pan: on a stick, in a borrowed bowl, cut with one of her blades.
public partial class AppQuietTest
{
    async Task TestCamp()
    {
        _body.Sleep();
        _body.Wake();
        _win.Position = new Vector2I(900, GroundY);
        _body.StartOnGround();
        await Delay(0.2);

        const string pantryPath = "user://camp_selftest_pantry.json";
        const string havePath = "user://camp_selftest_collection.json";
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://camp_selftest_contract.json");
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
        brain.StartCooking();
        _body.DiveOnWander = null;
        _body.CookOnWander = null;

        var data = brain.CookingData;
        var camp = data.Recipes.Where(r => r.With.Length > 0).ToList();
        var things = data.Borrow.SelectMany(b => b.Value).ToList();
        var lost = things.Where(b => brain.Finds.ById(b.Id) == null || BodySprite.FindPicture(b.Id) == null).Select(b => b.Id)
            .Concat(data.Borrow["knife"].Where(k => _body.WieldGrip(k.Id) == null).Select(k => k.Id))
            .Concat(data.Bin.Of.Append(data.Dud.Id).Where(id => brain.Finds.ById(id) == null)).ToList();
        Check(lost.Count == 0 && camp.Count == 15 && camp.All(r => data.Borrow.ContainsKey(r.With)), $"camp: {camp.Count} dishes, and every stick, bowl and blade is a find with a picture ({string.Join(", ", lost)})");
        var bare = camp.Where(r => brain.FoodData.ById(r.Makes) is not { Weight: 0 } || BodySprite.FoodPicture(r.Makes) == null
            || r.With == "bowl" && data.Borrow["bowl"].Any(b => CampArt.Served(b.Id, r.Makes) == null)
            || r.With == "stick" && Enumerable.Range(0, 4).Any(i => BodySprite.Part($"roast_{r.Id}_{i:00}.png") == null)
            || r.With == "knife" && Enumerable.Range(0, 2).Any(i => BodySprite.Part($"roll_{r.Id}_{i:00}.png") == null)).Select(r => r.Id).ToList();
        Check(bare.Count == 0, $"camp: every dish has its pictures, a salad in each of the bowls ({string.Join(", ", bare)})");

        void Stock(CookingData.Recipe r)
        {
            pantry.Clear();
            foreach (var (need, n) in r.Needs)
                while (data.Have(need, pantry.Stock) < n) pantry.AddStock(data.Groups.TryGetValue(need, out var g) ? g.Of[0] : need);
        }
        async Task Make(string id, string with = "", bool mishap = false)
        {
            Stock(camp.Single(r => r.Id == id));
            brain.DebugMood("energy", 0.9);
            brain.DebugCamp(id, with, mishap);
            await WaitUntil(() => !_body.Cooking, 60);
        }

        var fish = camp.Single(r => r.Id == "grilled_fish");
        Stock(fish);
        Check(brain.Cookable() == null, "camp: without a stick there is no fish on a stick");
        have.Add("stick");
        Check(brain.Cookable() == fish, "camp: with one there is, and no pan is needed");
        await Make("grilled_fish");
        Check(pantry.Count("grilled_fish") == 1 && pantry.Stocked == 0 && have.Count("stick") == 1 && _body.CookFlips >= 2,
            $"camp: grilled and stashed, and the stick is still hers ({_body.CookFlips} turns)");

        await Make("snobrod", mishap: true);
        Check(pantry.Count("burnt_snobrod") == 1 && pantry.Count("snobrod") == 0 && brain.LastMishap == "burnt" && brain.LastDish?.Id == "burnt_snobrod", "camp: the bread burns now and then, and is eaten all the same");
        data.Recipes[data.Recipes.FindIndex(r => r.Id == "snobrod")] = data.Recipes.Single(r => r.Id == "snobrod") with { Burnt = null };
        await Make("snobrod");
        Check(pantry.Count("snobrod") == 1 && brain.LastMishap == "", "camp: with a little patience it is golden");

        // bowls: which one is picked anew each time and never remembered
        var garden = camp.Single(r => r.Id == "garden_salad");
        Stock(garden);
        have.Add("frying_pan");
        Check(brain.Cookable()?.Id == "warm_salad", "camp: a salad without a bowl happens in the pan");
        have.Add("bowl_wood");
        Check(Enumerable.Range(0, 20).All(_ => brain.Cookable() == garden), "camp: with a bowl it is a proper one, never the one from the pan");
        await Make("garden_salad", "old_helmet");
        Check(pantry.Count("garden_salad") == 1 && brain.LastBorrowed == "old_helmet" && have.Count("old_helmet") == 1 && have.Count("bowl_wood") == 1, "camp: served in the helmet, and the helmet is still hers");
        Stock(garden);
        data.OnHead = 1;
        brain.DebugCamp("garden_salad", "bowl_wood");
        await WaitUntil(() => _body.CampStage == "toss", 30);
        _body.Sleep();
        Check(!_body.Cooking && pantry.Stocked == garden.Needs.Values.Sum() && pantry.Count("garden_salad") == 0, "camp: cut short, the ingredients are still hers");
        _body.Wake();
        await Delay(0.3);
        await Make("garden_salad", "bowl_wood");
        Check(pantry.Count("garden_salad") == 1, "camp: a leaf on her head does not stop her");

        // sushi
        var roll = camp.Single(r => r.Id == "fish_roll");
        Stock(roll);
        have.Add("w_wood_dagger");
        Check(brain.Borrow("knife") == null, "camp: the wooden dagger does not count as a knife");
        have.Add("w_bronze_dagger");
        Check(brain.Borrow("knife")?.Id == "w_bronze_dagger", "camp: a real one does");
        brain.DebugCamp("fish_roll", "w_bronze_dagger", mishap: true);
        await WaitUntil(() => _body.CampStage == "squashed", 30);
        Check(_body.CampStage == "squashed" && _body.CookFlips == 0, "camp: the wooden dagger only squashes the roll");
        await WaitUntil(() => _body.CampStage == "cut" || !_body.Cooking, 30);
        Check(_body.CampStage == "cut" && _body.CookFlips >= 2, $"camp: the real one cuts it ({_body.CookFlips} cuts)");
        await WaitUntil(() => !_body.Cooking, 60);
        Check(pantry.Count("fish_roll") == 1 && pantry.Stocked == 0, "camp: fish rolls in her stash");
        Stock(camp.Single(r => r.Id == "lava_roll"));
        Check(data.Resolve(roll, pantry.Stock) == null && data.Resolve(camp.Single(r => r.Id == "lava_roll"), pantry.Stock) != null, "camp: a strange fillet makes a mystery roll, not a fish roll");

        // the bin has a bowl for her now and then, but not twice the same
        have.Clear();
        data.Bin = (1, data.Bin.Of);
        data.HaulChance = 0;
        for (var i = 0; i < 3; i++)
        {
            brain.DebugDive("none");
            await WaitUntil(() => !_body.Diving, 30);
        }
        Check(data.Bin.Of.All(id => have.Count(id) == 1), $"camp: three dives bring up each of the two bowls once ({string.Join(", ", data.Bin.Of.Select(id => have.Count(id)))})");

        pantry.Clear();
        have.Clear();
        gull.QueueFree();
        brain.QueueFree();
        bubble.QueueFree();
    }
}
