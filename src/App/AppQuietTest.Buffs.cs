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
    // what her own dishes do for her: one buff at a time, each changes what it says, wears off, and shows in the food tab
    async Task TestBuffs()
    {
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        _body.AbortWalk();
        _win.Position = new Vector2I(900, GroundY);
        _body.StartOnGround();
        await Delay(0.2);

        const string pantryPath = "user://buffs_selftest_pantry.json", havePath = "user://buffs_selftest_collection.json";
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://buffs_selftest_contract.json");
        var clock = 1000.0;
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { MoodOn = true, Seconds = () => clock, UrgeScale = 0, RemarkChance = 0 };
        AddChild(brain);
        void Pass(double minutes) => clock += minutes * 60;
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
        brain.FoodData.BuffOverChance = 0;

        var food = brain.FoodData;
        var made = brain.CookingData.Recipes.Select(r => r.Makes).Distinct().ToList();
        // (the fries of a recipe are the very same fries as the bin's, so they do nothing either)
        var bare = made.Where(id => food.ById(id)!.Weight == 0 && food.Buffs.Count(b => b.Dishes.Contains(id)) != 1).ToList();
        var strays = food.Buffs.SelectMany(b => b.Dishes).Where(id => food.ById(id) == null || !made.Contains(id)).ToList();
        Check(food.Buffs.Count == 7 && bare.Count == 0 && strays.Count == 0,
            $"every dish she makes has exactly one buff, and nothing else has ({food.Buffs.Count} kinds; without: {string.Join(", ", bare)}; strays: {string.Join(", ", strays)})");
        Check(food.All.Where(f => f.Weight > 0).All(f => food.BuffOf(f.Id) == null) && food.BuffOf("burnt_snobrod") == null, "food out of a bin does nothing for her, nor does burnt bread");
        Check(food.Buffs.All(b => b.Name.Length > 0 && b.Does.Length > 0 && b.Say.Length > 0 && b.Over.Length > 0), "every buff has a name, what it does and its lines");

        // eaten from the stash: energy and the buff; bin food leaves a running one alone; another dish takes its place
        _body.SitSeconds = (90, 90);
        _desk.Focus(_desk.Open(new DesktopRect(500, 600, 600, 300)));
        _body.FollowActiveWindows = true;
        _body.WanderEnabled = true;
        await WaitUntil(() => _body.State == BodyController.BodyState.Perched, 8);
        _body.WanderEnabled = false;
        _body.SitDown();
        async Task<bool> Eat(string id)
        {
            pantry.Add(id);
            brain.DebugMood("energy", 0.1);
            await WaitUntil(() => _body.Sitting != null && brain.DebugSnack(id) == "snack time", 10);
            await WaitUntil(() => !_body.Eating, 20);
            return pantry.Count(id) == 0;
        }
        var ate = await Eat("tomato_soup");
        Check(ate && brain.Buff?.Id == "cosy" && brain.BuffDish?.Id == "tomato_soup" && brain.BuffMinutesLeft is > 19 and <= 30 && brain.Energy > 0.2,
            $"soup from her stash feeds her and warms her ({brain.BuffSummary()}; energy {brain.Energy:0.00})");
        ate = await Eat("fries");
        Check(ate && brain.Buff?.Id == "cosy", $"fries out of a bin change nothing about it ({brain.BuffSummary()})");
        ate = await Eat("orange_juice");
        Check(ate && brain.Buff?.Id == "zippy", $"the next dish of her own takes its place ({brain.BuffSummary()})");
        _body.StandUp();
        await WaitUntil(() => _body.Sitting == null, 10);
        _body.FollowActiveWindows = false;
        _body.DropDown(_ => { });
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 10);

        // each one does what it says
        void None() => brain.DebugBuff("");
        double Rested() { brain.DebugMood("energy", 0.5); Pass(10); brain.MoodLean("sit"); return brain.Energy - 0.5; }
        double Bored() { brain.DebugMood("see", 0, "idle"); brain.DebugMood("interest", 0); brain.DebugMood("boredom", 0); Pass(5); brain.MoodLean("sit"); return brain.Boredom; }
        None();
        Check(brain.Buff == null && _body.Pace == null && brain.BuffSummary() == "no buff", "and when it wears off nothing is left of it");
        double rest = Rested(), bore = Bored();
        brain.DebugMood("energy", 1);
        double climb = brain.MoodLean("climb"), urge = brain.MoodLean("urge"), nap = brain.MoodLean("nap_length");
        double dig = brain.DigLuck, fish = brain.FishLuck(false), helped = brain.FishLuck(true), slip = brain.FishSlip;

        brain.DebugBuff("cosy");
        var warm = Rested();
        Check(Math.Abs(warm / rest - 1.6) < 0.05 && brain.MoodLean("nap_length") > nap * 1.4, $"soup: she rests faster and naps longer (+{rest:0.000} to +{warm:0.000})");
        brain.DebugBuff("calm");
        var calm = Bored();
        Check(calm < bore * 0.6 && calm > 0, $"salad: she gets bored more slowly ({bore:0.00} to {calm:0.00} in five minutes)");
        brain.DebugMood("energy", 1);
        brain.DebugMood("boredom", bore);
        brain.DebugBuff("zippy");
        Check(brain.MoodLean("climb") > climb * 1.4 && _body.Pace?.Invoke() > 1.3f, $"a fruit drink: she climbs more and walks faster (climb x{climb:0.0} to x{brain.MoodLean("climb"):0.0}, pace x{_body.Pace?.Invoke():0.00})");
        brain.DebugBuff("fiery");
        Check(brain.MoodLean("urge") > urge * 1.4, $"spicy stew: more mischief (x{urge:0.0} to x{brain.MoodLean("urge"):0.0})");
        brain.DebugBuff("nose");
        Check(brain.DigLuck > dig * 1.4 && brain.FishLuck(false) == fish, $"pumpkin and acorns: better luck digging (x{dig:0.0} to x{brain.DigLuck:0.0})");
        brain.DebugBuff("fisher");
        Check(brain.FishLuck(false) > fish * 1.5 && brain.FishLuck(true) > helped * 1.5 && brain.FishSlip < slip * 0.6 && brain.DigLuck == dig,
            $"fish: better fish bite and fewer get away (luck x{brain.FishLuck(false):0.0}, slips {slip:0.00} to {brain.FishSlip:0.00})");

        // what she does by herself costs less after pancakes, and nothing is charged for the button itself
        double Stroll()
        {
            brain.DebugMood("energy", 0.8);
            brain.DebugMood("did", 0, "dig");
            return 0.8 - brain.Energy;
        }
        None();
        var full = Stroll();
        brain.DebugBuff("hearty");
        var less = Stroll();
        Check(full > 0.07 && Math.Abs(less / full - 0.67) < 0.02, $"pancakes: digging costs her a third less ({full:0.000} to {less:0.000})");

        // it counts for as long as it lasted and no longer
        brain.DebugBuff("cosy");
        var left = brain.BuffMinutesLeft;
        brain.DebugMood("energy", 0);
        Pass(left + 20);
        brain.MoodLean("sit");
        var gained = brain.Energy;
        var fair = brain.MoodRules.RestStanding * (left * 1.6 + 20);
        Check(brain.Buff == null && Math.Abs(gained - fair) < 0.02, $"slept through its end it counts only until then ({gained:0.00}, {fair:0.00} is fair)");
        brain.DebugBuff("cosy");
        brain.DebugMood("minutes", 31);
        Check(brain.Buff == null, "the debug window's minutes pass for it too");
        brain.DebugBuff("zippy");
        Pass(31);
        brain.DebugMood("minutes", 0);
        await WaitUntil(() => _body.Pace == null, 6);
        Check(_body.Pace == null, "her pace goes back by itself when the time is up");

        // walking with fruit in her feet: the same way in less time
        async Task<double> Walk()
        {
            _body.StartOnGround();
            _win.Position = new Vector2I(300, GroundY);
            await Delay(0.1);
            var arrived = false;
            var from = Time.GetTicksMsec();
            _body.WalkOnGround(300 + _win.Size.X / 2 + 500, null, () => arrived = true);
            await WaitUntil(() => arrived, 40);
            return arrived ? (Time.GetTicksMsec() - from) / 1000.0 : -1;
        }
        var slow = await Walk();
        brain.DebugBuff("zippy");
        var quick = await Walk();
        Check(slow > 0 && quick > 0 && quick < slow * 0.88, $"she walks the same way faster ({slow:0.00} s to {quick:0.00} s)");

        // the odd flame, only while she stands there facing the front
        None();
        _body.StartOnGround();
        _body.WanderEnabled = false;
        await WaitUntil(() => _sprite.Current == "idle" && _body.CanAct, 5);
        brain.DebugBuff("fiery");
        var hic = brain.DebugHiccup();
        await WaitUntil(() => _sprite.FireShowing, 2);
        var flame = _sprite.FireShowing;
        await WaitUntil(() => !_body.Hiccuping, 5);
        Check(hic == "hic!" && flame && !_sprite.FireShowing, $"a small flame comes and goes ({hic})");
        brain.DebugHiccup();
        await Delay(0.05);
        var lit = _body.Hiccuping;
        _body.Sleep();
        Check(lit && !_body.Hiccuping && !_sprite.FireShowing, "anything she starts puts it out");
        _body.Wake();

        // the food tab: what is working and for how long, and what each dish she knows does
        var inventory = new CharacterWindow(brain.Finds, have, Screen.Size.Y) { Her = brain, Food = food, Pantry = pantry };
        AddChild(inventory);
        inventory.Open(Screen);
        inventory.ShowTab("food");
        var running = inventory.BuffText;
        Check(running.Contains("Fire in her belly") && running.Contains("spicy stew") && running.Contains("min left"), $"the food tab says what is working in her ({running})");
        inventory.Select("tomato_soup");
        Check(inventory.DetailText.Contains("rests faster") && inventory.DetailText.Contains("20 to 30 minutes"), $"a dish she knows says what it does for her ({inventory.DetailText})");
        inventory.Select("waffles");
        Check(inventory.DetailName == "???" && !inventory.DetailText.Contains("third less"), "one she has never made keeps it to itself");
        inventory.Select("fries");
        Check(!inventory.DetailText.Contains("minutes"), "bin food promises nothing");
        inventory.ShowTab("gem");
        Check(inventory.BuffText == "", "it stays under the food tab");
        inventory.ShowTab("food");
        None();
        await WaitUntil(() => inventory.BuffText == "", 3);
        Check(inventory.BuffText == "", "and goes when it has worn off");
        inventory.Close();
        inventory.QueueFree();

        brain.QueueFree();
        bubble.QueueFree();
        gull.QueueFree();
        pantry.Clear();
        have.Clear();
        _body.StartOnGround();
        await Delay(0.2);
    }
}
