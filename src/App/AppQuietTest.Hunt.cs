using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;

namespace Lily.App;

public partial class AppQuietTest
{
    // the hunting trap: what each kind of shadow leaves, the whole go from the crate to the larder, a thief, a boot, being picked
    // up before and after the crate is down, and that it keeps out of the way
    async Task TestHunt()
    {
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        _body.AbortWalk();
        _win.Position = new Vector2I(900, GroundY);
        _body.StartOnGround();
        await Delay(0.2);

        const string pantryPath = "user://hunt_selftest_pantry.json";
        const string havePath = "user://hunt_selftest_collection.json";
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://hunt_selftest_contract.json");
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0 };
        AddChild(brain);
        var pantry = new Pantry(pantryPath);
        var have = new Collection(havePath);
        pantry.Clear();
        have.Clear();
        brain.Pantry = pantry;
        brain.Collection = have;
        brain.Skills = new Skills("user://hunt_selftest_skills.json");
        var snare = new HuntWindow();
        AddChild(snare);
        snare.Open(Screen.Position);
        brain.StartHunting(snare);
        _body.HuntOnWander = null;
        _body.HuntSpeed = 3f;
        var pause = _body.WanderPause;

        var data = brain.HuntData;
        var cooking = brain.CookingData;
        Check(brain.Finds.ById(HuntData.Trap) is { Made: true, Recipe.Count: > 0 } && data.Shadows.Count == 4
            && data.Shadows.All(s => BodySprite.Part($"hunt_shadow_{s.Id}_01.png") != null && s.Say.Length > 0 && s.Likes.Keys.All(data.Bait.ContainsKey)
                && (s.Drops.Count > 0 || s.Swag.Length > 0) && s.Drops.All(d => d.Of.All(id => cooking.ById(id) is { } thing && (id == "egg" || !thing.Haul) && BodySprite.Part($"ingredient_{id}_00.png") != null)))
            && data.Bait.Values.SelectMany(b => b).All(id => cooking.ById(id) != null)
            && new[] { "set", "hide", "wait", "shut", "sit", "ride", "open", "loot", "swag", "boot", "stolen", "late" }.All(data.Lines.ContainsKey),
            "the trap holds together: she can forge it, every shadow has pictures, lines, a favourite bait and something to leave");
        var meats = data.Shadows.ToDictionary(s => s.Id, s => s.Drops.SelectMany(d => d.Of).ToHashSet());
        Check(meats["small"].Contains("drumstick") && meats["medium"].SetEquals(new[] { "bacon", "sausage" }) && meats["large"].SetEquals(new[] { "steak", "mince" })
            && meats.Values.SelectMany(m => m).GroupBy(m => m).All(g => g.Count() == 1), "each kind has its own drops: seen coming, known what");
        int Drawn(string bait, string who) => Enumerable.Range(0, 400).Count(_ => brain.DrawnBy(bait)?.Id == who);
        Check(Drawn("corn", "small") > 200 && Drawn("potato", "medium") > 160 && Drawn("lettuce", "large") > 110 && Drawn("egg", "sly") > 100
            && Drawn("corn", "large") < 80, "the bait decides who is likely to come");
        var meals = cooking.Recipes.Where(r => r.Needs.Keys.Any(n => meats.Values.Any(m => m.Contains(n)) && n != "egg")).ToList();
        Check(meals.Count == 7 && meats.Values.SelectMany(m => m).All(id => id == "egg" || meals.Any(r => r.Needs.ContainsKey(id)))
            && meals.All(r => BodySprite.FoodPicture(r.Makes) != null && (r.With == "stick" ? BodySprite.Part($"roast_{r.Id}_03.png") != null : BodySprite.Part($"cook_{r.Pan}_01.png") != null)),
            $"every meat goes into a dish, each with its pictures ({meals.Count})");

        // a big one, from start to finish
        brain.DebugHunt("large", "caught");
        Check(_body.Hunting && !_body.IdleOnGround, $"off she goes with her trap ({brain.HuntSummary()})");
        await WaitUntil(() => _body.HiddenInBush && _sprite.Sunk > 50, 40);
        Check(snare.InUse && snare.Crate.Picture != null && snare.Bait.Picture != null && snare.Bush.Picture != null && snare.Sign.Picture != null && snare.Cord != null
            && _sprite.Sunk > 50 && !_body.InScene, "the crate is up on its stick over the bait, and she is down behind a bush with the string");
        await WaitUntil(() => snare.Shadow.Picture != null, 30);
        Check(brain.LastHunt.Shadow == "large" && pantry.Stock("lettuce") + pantry.Stock("rhubarb") >= 1, "a shadow comes; the bait is still there");
        await WaitUntil(() => _body.CrateShut, 40);
        Check(_body.InScene && snare.Shadow.Picture == null && snare.Bait.Picture == null && pantry.Stock("lettuce") == 0 && brain.Owed.For("hunt") is { Stock.Length: > 0 },
            "down comes the crate: it is in there, the bait is gone, and what is under it is hers from now on");
        var before = brain.LastLoot.Count;
        for (var i = 0; i < data.HelpFor; i++) snare.Click();
        Check(brain.LastLoot.Count == before + 1, $"holding the crate for her earns one more ({before} -> {brain.LastLoot.Count})");
        await WaitUntil(() => _body.SittingOnCrate, 30);
        Check(_win.Position.Y < GroundY - 20 && _sprite.Sunk == 0 && snare.Bush.Picture == null, "she sits on it, the bush is gone");
        Check(!_body.Grab() && _body.InScene, "she cannot be picked up off it");
        _body.LetGo();
        await WaitUntil(() => snare.Loot.Picture != null, 40);
        Check(_win.Position.Y == GroundY && !_body.SittingOnCrate, "she is down again and something comes out from under it");
        await WaitUntil(() => snare.Sign.Picture == null, 60);
        Check(snare.InUse && snare.Crate.Picture != null && snare.Crate.Scale == Vector2.One, "packing up: the sign goes into her pouch first, the crate after it");
        await WaitUntil(() => !_body.Hunting, 60);
        Check(pantry.Stock("steak") >= 2 && brain.LastLoot.Count == pantry.Stock("steak") + pantry.Stock("mince") && brain.Owed.For("hunt") == null && !snare.InUse && !_body.InScene && _body.IdleOnGround
            && brain.LastHuntLine.Length > 0, $"steak in the larder, paid once, the trap packed up ({string.Join(", ", brain.LastLoot)}: {brain.LastHuntLine})");
        Check(brain.SkillXp(Skills.Scavenging) > 0, "and she gets better at scavenging");

        // the thief
        brain.DebugHunt("sly", "stolen");
        await WaitUntil(() => !_body.Hunting, 90);
        Check(brain.LastHunt is { Shadow: "sly", End: "stolen" } && !snare.InUse && _sprite.Sunk == 0 && brain.Owed.For("hunt") == null && _body.IdleOnGround
            && data.Bait["rich"].Sum(pantry.Stock) == 0, "a sneaky one is off with the bait: nothing caught, everything packed up");
        brain.DebugHunt("sly", "caught");
        await WaitUntil(() => !_body.Hunting, 120);
        Check(brain.LastLoot.Any(id => have.Count(id) > 0 && brain.Finds.ById(id) is { Category: "treasure" or "gem" }), $"caught, it leaves what it had stolen ({string.Join(", ", brain.LastLoot)})");

        // only a boot
        brain.DebugHunt("small", "boot");
        await WaitUntil(() => !_body.Hunting, 90);
        Check(have.Count("boot") == 1 && pantry.Stock("drumstick") == 0, "now and then it is only a boot");

        // picked up while it stands there: it waits, and she goes back to it
        brain.DebugHunt("small", "caught");
        await WaitUntil(() => _body.HiddenInBush, 40);
        Check(_body.Grab(), "before anything is caught she can be picked up");
        Check(!_body.Hunting && _body.TrapWaits && snare.InUse && _sprite.Sunk == 0 && snare.Bush.Picture == null && snare.Bait.Picture != null, "the trap stands and waits for her");
        _body.LetGo();
        _body.StartOnGround();
        _body.WanderPause = (0.1, 0.1);
        _body.SetWandering(true);
        await WaitUntil(() => _body.Hunting, 20);
        _body.SetWandering(false);
        _body.WanderPause = pause;
        Check(_body.Hunting && !_body.TrapWaits, "put down again she goes back to it");
        await WaitUntil(() => _body.CrateShut, 60);
        // hidden in the middle of it: the meat is hers all the same
        var owed = brain.LastLoot.Count(id => id == "drumstick");
        _body.Sleep();
        Check(!_body.Hunting && !snare.InUse && !_body.InScene && pantry.Stock("drumstick") == owed && owed >= 2 && brain.Owed.For("hunt") == null,
            $"called away with the crate down, what was in it is hers all the same ({pantry.Stock("drumstick")} drumsticks)");
        _body.Wake();
        await Delay(0.2);

        // left standing when she is hidden: packed up, the bait not lost
        brain.DebugHunt("small", "caught");
        await WaitUntil(() => _body.HiddenInBush, 40);
        var seeds = data.Bait["seed"].Sum(pantry.Stock);
        _body.Sleep();
        _body.LeaveTrap();
        Check(!snare.InUse && !_body.TrapWaits && data.Bait["seed"].Sum(pantry.Stock) == seeds && seeds >= 1, "hidden before anything came: the trap is packed up and the bait kept");
        _body.Wake();
        await Delay(0.2);

        // each way of moving in the pan
        foreach (var (id, face) in new[] { ("fries", "loose bits are tossed"), ("steak_dinner", "a steak is turned over"), ("sausage_and_mash", "sausages are rolled about") })
        {
            brain.StartCooking();
            _body.CookOnWander = null;
            _body.CookSpeed = 3f;
            brain.DebugCook(id);
            await WaitUntil(() => _body.CookFlips > 0, 30);
            var moved = _body.CookFlips > 0;
            await WaitUntil(() => !_body.Cooking, 40);
            var makes = cooking.Recipes.First(r => r.Id == id).Makes;
            Check(moved && pantry.Count(makes) + pantry.Eaten(makes) == 1 && !_sprite.FindShowing && !_sprite.FireShowing, $"{face} ({makes})");
        }

        _body.HuntSpeed = _body.CookSpeed = 1f;
        _body.HuntOnWander = _body.CookOnWander = null;
        pantry.Clear();
        have.Clear();
        brain.QueueFree();
        bubble.QueueFree();
        snare.QueueFree();
        await Delay(0.1);
    }
}
