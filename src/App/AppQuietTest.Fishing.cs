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
    // fishing: the forged rod, the pond, a bite helped and a bite left alone, the fish counted and into the larder
    async Task TestFishing()
    {
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        _body.AbortWalk();
        _win.Position = new Vector2I(900, GroundY);
        _body.StartOnGround();
        await Delay(0.2);

        const string pantryPath = "user://fishing_selftest_pantry.json";
        const string havePath = "user://fishing_selftest_collection.json";
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://fishing_selftest_contract.json");
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0 };
        AddChild(brain);
        var pantry = new Pantry(pantryPath);
        var have = new Collection(havePath);
        pantry.Clear();
        have.Clear();
        brain.Pantry = pantry;
        brain.Collection = have;
        brain.Skills = new Skills("user://fishing_selftest_skills.json");
        brain.Skills.Set(Skills.Fishing, 0);
        var pond = new FishingWindow();
        AddChild(pond);
        pond.Open(Screen.Position);
        brain.StartFishing(pond);
        _body.FishOnWander = null;

        var data = brain.FishingData;
        Check(brain.Finds.ById(FishingData.Rod) is { Made: true, Recipe.Count: > 0 } && data.Kinds.Count >= 50 && data.Waters.Count == 16
            && data.Kinds.All(f => (f.Meat == 0) == (f.Thanks != null))
            && data.Waters.All(w => data.Kinds.Any(f => f.Water == w.Id) && BodySprite.Part($"fish_pond_{w.Id}_02.png") != null
                && brain.CookingData.Groups["any_fish"].Of.Contains(FishingData.Fillet(w.Id)))
            && data.Kinds.All(f => data.Waters.Any(w => w.Id == f.Water))
            && data.Kinds.All(f => BodySprite.Part($"fish_{f.Id}_00.png") != null && brain.Finds.Rarities.Any(r => r.Id == f.Rarity) && f.Say.Length > 0)
            && data.JunkFinds.All(j => brain.Finds.ById(j) != null)
            && data.Waters.All(w => w.Finds?.Of.All(id => brain.Finds.ById(id) is { Made: false } && BodySprite.FindPicture(id) != null) != false
                && w.Larder?.Of.All(id => brain.CookingData.ById(id) is { Haul: false } && BodySprite.Part($"ingredient_{id}_00.png") != null && data.Lines.ContainsKey("larder_" + id)) != false)
            && data.Kinds.Where(f => f.Meat > 0).All(f => brain.CookingData.ById(FishingData.Fillet(f.Water)) is { Haul: false } && BodySprite.Part($"ingredient_{FishingData.Fillet(f.Water)}_00.png") != null),
            "the fish hold together: a rod she can forge, pictures, rarities and lines");

        var nods = References.Load();
        var mute = new[] { "fish_shy_shark", "fish_acorn", "fish_fossil", "fish_mammoth_tusk", "fish_raptor_claw", "fish_dino_egg", "fish_dunkleosteus", "fish_lantern_ray", "fish_spirit_koi", "fish_coelacanth", "fish_fern_print", "fish_bone", "fish_crab" }
            .Where(m => nods.Pick(m, new System.DateTime(2026, 7, 1), () => 0.5f, "angelic") == null).ToList();
        Check(mute.Count == 0, $"the shark, the acorn, the old bones and the new fish have nods of their own ({string.Join(", ", mute)})");

        brain.DebugFish("perch");
        await WaitUntil(() => _body.FishBiting, 30);
        Check(_body.Fishing && pond.InUse && _sprite.SeatShowing && !_body.IdleOnGround, "she sits down by her pond and the float goes under");
        Check(pond.Splashing && data.Waters.All(w => w.Splash != null), "the water splashes at the float, each water in its own way");
        pond.Click();
        Check(!_body.FishBiting && brain.LastCatch == "perch" && pantry.Caught("perch") == 1 && pantry.Stock("fillet_lake") == 1 && brain.LastWater == "lake",
            $"a click helps: a perch, counted and into the larder ({brain.LastCatch}, {pantry.Stock("fillet_lake")} fillets)");
        Check(brain.SkillXp(Skills.Fishing) > 0, "and she gets better at fishing");
        await WaitUntil(() => !_body.Fishing, 30);
        Check(!_body.Fishing && !pond.InUse && !_sprite.SeatShowing && _body.IdleOnGround, "then she packs up");

        brain.DebugFish("golden_carp");
        await WaitUntil(() => !_body.Fishing, 40);                              // nobody clicks: a fish asked for still comes
        Check(brain.LastCatch == "golden_carp" && pantry.Caught("golden_carp") == 1 && pantry.Stocked == 1,
            "left alone she reels it in herself; the golden one goes back");
        var rank = brain.Finds.Rarities.ToList().FindIndex(r => r.Id == "rare");
        Check(brain.Finds.ById(brain.LastGift) is { Made: false } gift && gift.Rarity >= rank && gift.Category is "gem" or "treasure" && have.Count(gift.Id) == 1,
            $"and leaves a rare gem or treasure behind as thanks ({brain.LastGift})");

        brain.DebugFish("boot");
        await WaitUntil(() => _body.FishBiting, 30);
        brain.DebugHelpFish();
        Check(have.Count("boot") == 1 && brain.LastCatch == "boot", "a boot is a boot: it goes to her finds");
        await WaitUntil(() => !_body.Fishing, 30);

        brain.DebugFish("dino_egg");
        await WaitUntil(() => _body.FishBiting, 30);
        brain.DebugHelpFish();
        Check(have.Count("dino_egg") == 1 && brain.LastCatch == "dino_egg" && brain.LastWater == "jungle" && brain.LastDropLine.Contains("dinosaur egg"), $"a pond gives up old bones too ({brain.LastCatch} from {brain.LastWater}: {brain.LastDropLine})");
        await WaitUntil(() => !_body.Fishing, 30);

        brain.DebugFish("acorn");
        await WaitUntil(() => _body.FishBiting, 30);
        brain.DebugHelpFish();
        Check(pantry.Stock("acorn") == 1 && brain.LastCatch == "acorn" && brain.LastWater == "ice", $"an acorn out of the ice goes into the larder ({pantry.Stock("acorn")})");
        await WaitUntil(() => !_body.Fishing, 30);

        brain.DebugFish("lava");
        await WaitUntil(() => _body.FishBiting, 30);
        brain.DebugHelpFish();
        Check(brain.LastWater == "lava" && data.ById(brain.LastCatch) is { Water: "lava" }, $"at the lava only lava things bite ({brain.LastCatch})");
        await WaitUntil(() => !_body.Fishing, 30);

        brain.DebugFish("catfish");
        await WaitUntil(() => _body.FishBiting, 30);
        _body.Sleep();
        Check(!_body.Fishing && !pond.InUse && !_sprite.SeatShowing && pantry.Caught("catfish") == 0, "cut short, nothing is caught and the pond is gone");
        _body.Wake();
        await Delay(0.3);

        var inventory = new CharacterWindow(brain.Finds, have) { Fishing = data, Pantry = pantry };
        AddChild(inventory);
        inventory.Open(Screen);
        inventory.ShowTab("fish");
        inventory.Select("perch");
        Check(inventory.DetailText.Contains("larder"), $"the fish tab shows what she caught ({inventory.DetailText})");
        inventory.QueueFree();

        // the four dishes
        var cooking = brain.CookingData;
        var gull = new CritterWindow();
        AddChild(gull);
        gull.Open(Screen.Position);
        brain.StartFood(gull);
        brain.StartCooking();
        _body.DiveOnWander = null;
        _body.CookOnWander = null;
        var dishes = new[] { "grilled_fish", "fish_and_chips", "fish_stew", "sea_surprise" };
        Check(dishes.All(id => cooking.Recipes.Any(r => r.Id == id && r.Needs.Keys.All(k => cooking.ById(k) != null || cooking.Groups.ContainsKey(k)))
                && brain.FoodData.ById(id) is { Weight: 0 } && BodySprite.FoodPicture(id) != null && BodySprite.Part(id == "grilled_fish" ? "roast_grilled_fish_00.png" : $"cook_{cooking.Recipes.Single(r => r.Id == id).Pan}_00.png") != null),
            "the four fish dishes hold together");
        pantry.Clear();
        pantry.Catch("pufferfish", 1, "ocean");
        pantry.Catch("perch", 2, "lake");
        var grilled = cooking.Recipes.Single(r => r.Id == "grilled_fish");
        Check(cooking.Resolve(grilled, pantry.Stock) is { } used && used.GetValueOrDefault("fillet_lake") == 1 && used.Count == 1,
            "any fillet is the kind she has most of");
        brain.DebugMood("energy", 0.9);
        brain.DebugCook("fish_stew");
        await WaitUntil(() => !_body.Cooking, 60);
        Check(pantry.Count("fish_stew") == 1 && pantry.Stock("fillet_lake") == 1 && pantry.Stock("fillet_ocean") == 1 && _body.CookFlips == 0,
            $"fish stew uses a lake fillet and is not flipped ({pantry.Count("fish_stew")}, {_body.CookFlips} flips)");
        brain.DebugCook("grilled_fish");
        await WaitUntil(() => !_body.Cooking, 60);
        Check(pantry.Count("grilled_fish") == 1 && pantry.Stock("fillet_lake") + pantry.Stock("fillet_ocean") == 1, "grilled fish takes either kind");

        pantry.Clear();
        have.Clear();
        gull.QueueFree();
        pond.QueueFree();
        brain.QueueFree();
        bubble.QueueFree();
    }
}
