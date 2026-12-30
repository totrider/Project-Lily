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
    // what her own dishes do for her: counted in uses that only go when they helped, side by side, capped, kept; and she likes a change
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
        var ledge = _desk.Open(new DesktopRect(500, 600, 600, 300));
        _desk.Focus(ledge);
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
        FoodData.Buff Kind(string id) => food.Buffs.Single(b => b.Id == id);
        var ate = await Eat("tomato_soup");
        Check(ate && brain.BuffUses("cosy") == 2 && brain.Energy > 0.2, $"soup from her stash feeds her and warms her ({brain.BuffSummary()}; energy {brain.Energy:0.00})");
        ate = await Eat("fries");
        Check(ate && brain.Buffs.Count() == 1 && brain.BuffUses("cosy") == 2, $"fries out of a bin change nothing about it ({brain.BuffSummary()})");
        ate = await Eat("orange_juice");
        Check(ate && brain.BuffUses("cosy") == 2 && brain.BuffUses("zippy") == 6, $"another dish works beside it, and a nibble gives half ({brain.BuffSummary()})");
        Check(pantry.Lately.SequenceEqual(new[] { "orange_juice", "fries", "tomato_soup" }), $"she remembers her last meals ({string.Join(", ", pantry.Lately)})");
        var again = new Pantry(pantryPath);
        Check(again.Uses("cosy") == 2 && again.Uses("zippy") == 6 && again.Lately.Count == 3, "all of it is there after a restart");
        _body.StandUp();
        await WaitUntil(() => _body.Sitting == null, 10);
        _body.FollowActiveWindows = false;
        _body.DropDown(_ => { });
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 10);

        // each one does what it says
        void None() => brain.DebugBuff("");
        None();
        Check(!brain.Buffs.Any() && brain.BuffSummary() == "no buffs" && _body.Pace?.Invoke() == 1, "used up, nothing is left of them");
        double climb = brain.MoodLean("climb"), urge = brain.MoodLean("urge"), nap = brain.MoodLean("nap_length");
        double dig = brain.DigLuck, fish = brain.FishLuck(false), helped = brain.FishLuck(true), slip = brain.FishSlip, most = brain.MaxEnergy;

        brain.DebugBuff("cosy");
        Check(brain.MoodLean("nap_length") > nap * 1.4, "soup: she naps longer");
        brain.DebugMood("energy", 0.2);
        brain.DebugBuff("roomy");
        Check(Math.Abs(brain.MaxEnergy - most - 0.4) < 0.001 && Math.Abs(brain.Energy - brain.MaxEnergy) < 0.001, $"a rare dish: more energy fits in her, and she is full of it at once ({most:0.0} to {brain.MaxEnergy:0.0}, energy {brain.Energy:0.0})");
        brain.DebugMood("energy", 1);
        Pass(10);
        brain.MoodLean("sit");
        Check(brain.Energy > 1.05, $"and just standing about fills it beyond the usual ({brain.Energy:0.00})");
        brain.DebugMood("energy", 1);
        brain.DebugBuff("zippy");
        Check(brain.MoodLean("climb") > climb * 1.4 && _body.Pace?.Invoke() > 1.3f, $"a fruit drink: she climbs more and walks faster (climb x{climb:0.0} to x{brain.MoodLean("climb"):0.0}, pace x{_body.Pace?.Invoke():0.00})");
        brain.DebugBuff("fiery");
        Check(brain.MoodLean("urge") > urge * 1.4, $"spicy stew: more mischief (x{urge:0.0} to x{brain.MoodLean("urge"):0.0})");
        brain.DebugBuff("nose");
        Check(brain.DigLuck > dig * 1.4 && brain.FishLuck(false) == fish, $"pumpkin and acorns: better luck digging (x{dig:0.0} to x{brain.DigLuck:0.0})");
        brain.DebugBuff("fisher");
        Check(brain.FishLuck(false) > fish * 1.5 && brain.FishLuck(true) > helped * 1.5 && brain.FishSlip < slip * 0.6,
            $"fish: better fish bite and fewer get away (luck x{brain.FishLuck(false):0.0}, slips {slip:0.00} to {brain.FishSlip:0.00})");
        brain.DebugBuff("hearty");
        Check(brain.Buffs.Count() == 7, $"all seven work side by side ({brain.BuffSummary()})");
        for (var i = 0; i < 6; i++) brain.DebugBuff("nose");
        Check(brain.BuffUses("nose") == food.MostUses(Kind("nose")) && food.MostUses(Kind("nose")) == 12 && brain.DigLuck < dig * 1.7, $"more of the same adds uses up to a limit, not strength ({brain.BuffUses("nose")} digs, luck x{brain.DigLuck:0.0})");

        // uses go only when they helped
        double Did(string what, double energy)
        {
            brain.DebugMood("energy", energy);
            brain.DebugMood("did", 0, what);
            return energy - brain.Energy;
        }
        None();
        var full = Did("dig", 0.8);
        brain.DebugBuff("hearty");
        brain.DebugBuff("roomy");
        var (belly, room) = (brain.BuffUses("hearty"), brain.BuffUses("roomy"));
        var less = Did("dig", 0.8);
        Check(full > 0.07 && Math.Abs(less / full - 0.67) < 0.02, $"pancakes: digging costs her a third less ({full:0.000} to {less:0.000})");
        Check(brain.BuffUses("hearty") == belly - 1 && brain.BuffUses("roomy") == room, "that used up one of the pancakes'; the bigger bar stays however much she does");
        belly = brain.BuffUses("hearty");
        Did("stroll", 0.8);
        Check(brain.BuffUses("hearty") == belly, "a stroll is too small to count");

        None();
        brain.DebugBuff("zippy");
        while (brain.BuffUses("zippy") > 1) brain.DebugSpend("trip");
        Did("stroll", 0.8);
        Check(brain.BuffUses("zippy") == 0 && _body.Pace?.Invoke() > 1.3f, "the last quick stroll is still quick");
        Did("stroll", 0.8);
        Check(_body.Pace?.Invoke() == 1, "and the one after it is not");
        brain.DebugBuff("fiery");
        var hot = brain.BuffUses("fiery");
        Did("poke", 0.8);
        Check(brain.BuffUses("fiery") == hot - 1, "a bit of mischief uses one of the stew's");

        // a real dig and a real bite
        None();
        brain.DebugBuff("nose");
        _body.StartOnGround();
        _body.WanderEnabled = false;
        await WaitUntil(() => _body.CanAct && _sprite.Current == "idle", 5);
        bubble.Fade();
        await WaitUntil(() => !bubble.Showing, 5);
        var digs = brain.BuffUses("nose");
        brain.DebugDig();
        await WaitUntil(() => brain.BuffUses("nose") < digs, 40);
        Check(brain.BuffUses("nose") == digs - 1, $"a dig of her own uses one ({digs} to {brain.BuffUses("nose")})");
        await WaitUntil(() => !_body.Digging, 60);

        // resting: a proper nap uses one and gives more, lying down for a moment does not
        async Task<double> Nap(double minutes)
        {
            await WaitUntil(() => _body.CanAct && _sprite.Current == "idle", 10);
            _body.Nap(60);
            await WaitUntil(() => _body.NapAsleep, 10);
            var gained = RestedFor(minutes);
            _body.WakeUp();
            await WaitUntil(() => !_body.Napping, 10);
            return gained;
        }
        double RestedFor(double minutes) { brain.DebugMood("energy", 0.5); Pass(minutes); brain.MoodLean("sit"); return brain.Energy - 0.5; }
        None();
        var plain = await Nap(2);
        brain.DebugBuff("cosy");
        var rests = brain.BuffUses("cosy");
        await Nap(0.1);
        var after = brain.BuffUses("cosy");
        var warm = await Nap(2);
        Check(plain > 0.3 && Math.Abs(warm / plain - 1.6) < 0.05, $"soup: a nap gives her more ({plain:0.00} to {warm:0.00} in two minutes)");
        Check(after == rests && brain.BuffUses("cosy") == rests - 1, $"a proper nap uses one, a moment of it none ({rests}, {after}, {brain.BuffUses("cosy")})");

        // the bigger bar lasts for naps, and a nap fills all of it
        None();
        brain.DebugBuff("roomy");
        var naps = brain.BuffUses("roomy");
        _body.StartOnGround();
        await Nap(0.1);
        var moment = brain.BuffUses("roomy");
        await Nap(15);
        Check(naps == 2 && moment == 2 && brain.BuffUses("roomy") == 1 && brain.Energy > most + 0.3, $"a rare dish: it lasts for two naps, a nap fills the bigger bar, a moment's nap is free ({naps}, {moment}, {brain.BuffUses("roomy")}; energy {brain.Energy:0.00})");
        await Nap(2);
        Check(!brain.Buffs.Any() && Math.Abs(brain.MaxEnergy - most) < 0.001, "after the last nap the bar is its usual size");

        // she likes a change: ten soups in the stash do not mean ten soups
        None();
        pantry.Clear();
        for (var i = 0; i < 10; i++) pantry.Add("tomato_soup");
        pantry.Add("roasted_acorns");
        pantry.Add("fruit_salad");
        brain.DebugMood("energy", 0.45);
        int Soups() => Enumerable.Range(0, 300).Count(_ => brain.PickSnack()?.Id == "tomato_soup");
        var first = Soups();
        pantry.SetUses("cosy", 8);
        pantry.Remember("tomato_soup");
        var then = Soups();
        Check(first is > 60 and < 145 && then < 20, $"she picks from her stash for a change, not by how much there is (soup {first} of 300; full of soup {then})");
        var soup = food.ById("tomato_soup")!;
        Check(brain.Appetite(food.ById("pumpkin_pie")!) > brain.Appetite(food.ById("pizza") ?? food.All.First(f => f.Weight > 0)) && brain.Appetite(soup) < 0.1, "a dish whose buff she lacks tempts her more than bin food, what she is full of hardly at all");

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

        // the food tab, and her Status page
        None();
        pantry.Clear();
        pantry.Add("tomato_soup");
        brain.DebugBuff("fiery");
        brain.DebugBuff("nose");
        var inventory = new CharacterWindow(brain.Finds, have, Screen.Size.Y) { Her = brain, Food = food, Pantry = pantry };
        AddChild(inventory);
        inventory.Open(Screen);
        inventory.ShowTab("food");
        var running = inventory.BuffText;
        Check(running.Contains("ire in her belly: 6 bits of mischief left") && running.Contains("nose for treasure: 3 digs left"), $"the food tab says what is working in her ({running})");
        inventory.Select("tomato_soup");
        Check(inventory.DetailText.Contains("rests faster") && inventory.DetailText.Contains("+2 good rests"), $"a dish she knows says what it does for her ({inventory.DetailText})");
        inventory.Select("waffles");
        Check(inventory.DetailName == "???" && !inventory.DetailText.Contains("third less"), "one she has never made keeps it to itself");
        inventory.ShowTab("gem");
        Check(inventory.BuffText == "", "it stays under the food tab");

        brain.DebugMood("energy", 0.3);
        inventory.ShowPage(CharacterWindow.StatusPage);
        Check(inventory.Page == CharacterWindow.StatusPage && inventory.EnergyText.StartsWith("30 %") && inventory.EnergyText.Contains("tired") && Math.Abs(inventory.EnergyShown - 0.3 / brain.MaxEnergy) < 0.01,
            $"status: her energy, in words and as a bar ({inventory.EnergyText})");
        Check(inventory.BuffLines.Count == 2 && inventory.BuffLines.Any(l => l == "A nose for treasure: 3 digs left"), $"status: a line per buff ({string.Join("; ", inventory.BuffLines)})");
        brain.DebugSpend("dig");
        pantry.Remember("tomato_soup");
        await WaitUntil(() => inventory.MealsShown == 1, 3);
        Check(inventory.MealsShown == 1 && inventory.BuffLines.Any(l => l == "A nose for treasure: 2 digs left"), $"status: it follows her while it is open ({string.Join("; ", inventory.BuffLines)})");
        None();
        await WaitUntil(() => inventory.BuffLines.Count == 0, 3);
        Check(inventory.BuffLines.Count == 0, "status: and says so when nothing is working in her");
        inventory.Close();
        inventory.QueueFree();

        brain.QueueFree();
        bubble.QueueFree();
        gull.QueueFree();
        pantry.Clear();
        have.Clear();
        _desk.Close(ledge);
        _body.StartOnGround();
        await Delay(0.2);
    }
}
