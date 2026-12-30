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
    /// <summary>Saving up: recipes inside recipes, what is spoken for, what she makes first, and finds leaning toward it.</summary>
    async Task TestSaving()
    {
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        _body.AbortWalk();
        _win.Position = new Vector2I(900, GroundY);
        _body.StartOnGround();
        await Delay(0.2);

        const string havePath = "user://saving_selftest_collection.json";
        const string pantryPath = "user://saving_selftest_pantry.json";
        foreach (var path in new[] { havePath, pantryPath })
            if (FileAccess.FileExists(path)) DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(path));
        var finds = Finds.Load();
        var have = new Collection(havePath);
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://saving_selftest_contract.json");
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0, Finds = finds, Collection = have, Pantry = new Pantry(pantryPath) };
        AddChild(brain);
        void Give(string id, int n) { for (var i = 0; i < n; i++) have.Add(id); }

        // three deep: the finished sword of light takes stage two, which takes stage one
        var one = finds.ById("w_light_on")!;
        var two = finds.ById("w_light_two")!;
        var last = finds.ById("w_light_true")!;
        int Direct(string id, params Finds.Find[] of) => of.Sum(f => f.Recipe!.GetValueOrDefault(id));
        have.SetSaved(last.Id, true);
        var goal = finds.Goals(have).Single();
        Check(goal.First.Select(f => f.Id).SequenceEqual(new[] { one.Id, two.Id }), $"saving: what a recipe takes is made first, the deepest one before the others ({brain.SavingSummary()})");
        Check(finds.Reserved("garnet", have) == Direct("garnet", one, two, last) && finds.Reserved(one.Id, have) == 1, $"saving: the things for all of it are spoken for ({finds.Reserved("garnet", have)} garnets)");
        Check(finds.StillToFind(goal, have).All(m => !m.Thing.Made && m.More == finds.Reserved(m.Thing.Id, have) + 1), "saving: the list is things to find, one of each on top, and no weapons");
        Give("garnet", finds.Reserved("garnet", have));
        Check(finds.WantedForForge(finds.ById("garnet")!, have), "saving: she keeps what the whole list still wants");
        Give("garnet", 1);
        Check(finds.StillToFind(goal, have).All(m => m.Thing.Id != "garnet"), "saving: with enough of a thing it is off the list");

        // the first stage is made by herself, without her stockpile, before anything else she could make
        have.Clear();
        have.SetSaved(last.Id, true);
        foreach (var (id, n) in one.Recipe!) Give(id, n + 1);
        Check(finds.CanForge(one, have), "saving: a weapon made for a goal needs only its recipe and one to keep");
        have.SetSaved(last.Id, false);
        Check(!finds.CanForge(one, have), "saving: for nothing in particular she waits for her stockpile");
        have.SetSaved(last.Id, true);
        var other = finds.ById("w_forest_sword")!;
        foreach (var (id, n) in other.Recipe!) Give(id, n + 40);
        Check(finds.CanForge(other, have), "saving: she could make something else as well");
        brain.DebugForge();
        await WaitUntil(() => brain.LastForge != null, 40);
        Check(brain.LastForge?.Id == one.Id && have.Count(one.Id) == 1 && have.IsSaved(last.Id), $"saving: she makes the first stage, and goes on saving ({brain.LastForge?.Id})");
        await WaitUntil(() => !_body.Digging, 40);
        Check(finds.Goals(have).Single().First.Single().Id == two.Id && finds.GoalOf(two.Id, have)?.Id == last.Id && finds.GoalOf(one.Id, have) == null, "saving: then only the second is left to make");

        // a weapon that two goals share, or that is a goal itself
        have.Clear();
        have.SetSaved(one.Id, true);
        have.SetSaved(two.Id, true);
        Check(finds.Reserved("garnet", have) == Direct("garnet", one, two) && finds.Goals(have).All(g => g.First.Count == 0), "saving: a weapon marked itself is not counted a second time");
        have.Clear();
        have.SetSaved("w_key_cross", true);
        Give("w_key_white", 1);
        Check(finds.Goals(have).Single().First.Select(f => f.Id).ToHashSet().SetEquals(new[] { "w_key_black", "w_key_twin", "w_key_gold" }), "saving: a weapon she has does not have to be made");
        Check(finds.ForgeNeeds("w_battle_pan", finds.ById("w_key_white")!, 1, have) == 2, "saving: and it is spoken for: nothing else may take it");

        // her finds lean toward it, never to another rarity, and only to what is missing
        var dice = new RandomNumberGenerator { Seed = 11 };
        have.Clear();
        have.SetSaved(one.Id, true);
        finds.SavingChance = 1;
        var lacks = finds.StillToFind(finds.Goals(have).Single(), have).Select(m => m.Thing).ToList();
        var pairs = Enumerable.Range(0, 400).Select(_ => finds.Pick(dice.Randf)!).Select(f => (Was: f, Now: finds.Toward(f, have, dice.Randf)!)).ToList();
        Check(pairs.All(p => p.Was.Rarity == p.Now.Rarity) && pairs.All(p => lacks.All(l => l.Rarity != p.Was.Rarity) ? p.Now == p.Was : lacks.Contains(p.Now)),
            "saving: a find turns into a missing one of its own rarity, or stays what it was");
        Check(lacks.All(l => pairs.Any(p => p.Now == l)), "saving: every missing thing gets its turn");
        finds.SavingChance = 0.25;
        var plain = finds.All.First(f => !f.Made && !lacks.Contains(f) && lacks.Any(l => l.Rarity == f.Rarity));
        var hits = Enumerable.Range(0, 2000).Count(_ => finds.Toward(plain, have, dice.Randf) != plain);
        Check(hits is > 420 and < 580, $"saving: about a quarter of them ({hits} of 2000)");
        finds.SavingChance = 1;
        var batch = new List<Finds.Find>();
        for (var i = 0; i < 60; i++) batch.Add(finds.Toward(plain, have, dice.Randf, batch: batch)!);
        Check(finds.StillToFind(finds.Goals(have).Single(), have).Where(m => m.Thing.Rarity == plain.Rarity).All(m => batch.Count(b => b == m.Thing) == m.More),
            "saving: things that come up together do not overshoot the list");
        foreach (var (thing, more) in finds.StillToFind(finds.Goals(have).Single(), have)) Give(thing.Id, more);
        Check(finds.Toward(plain, have, dice.Randf) == plain, "saving: with everything there, finds are as they come");
        have.Clear();
        Check(finds.Toward(plain, have, dice.Randf) == plain, "saving: and with nothing marked");

        // a craft to wear counts the same way
        var drake = finds.CosmeticById("wings_drake")!;
        have.SetSaved(drake.Id, true);
        Check(drake.Recipe!.All(r => finds.Reserved(r.Key, have) == r.Value) && finds.Wanted(finds.ById(drake.Recipe!.Keys.First())!.Rarity, have, dice.Randf) is { } w && drake.Recipe.ContainsKey(w.Id),
            "saving: a cosmetic's things are looked for too");

        // a dumpster dive
        var gull = new CritterWindow();
        AddChild(gull);
        gull.Open(Screen.Position);
        brain.StartFood(gull);
        brain.FoodData.CookieChance = brain.FoodData.CookieCrack = 0;
        _body.DiveOnWander = null;
        have.Clear();
        foreach (var f in finds.Cosmetics.Where(c => c.Recipe != null)) have.SetSaved(f.Id, true);      // (something of nearly every rarity)
        finds.SavingDiveChance = 1;
        for (var i = 0; i < 6 && brain.LastDiveFind == null; i++)
        {
            bubble.Fade();
            brain.DebugDive("none");
            await WaitUntil(() => !_body.Diving, 30);
            await Delay(0.2);
        }
        Check(brain.LastDiveFind is { } bin && have.Count(bin.Id) == 1 && finds.Reserved(bin.Id, have) > 0, $"saving: a dive can bring up something for it ({brain.LastDiveFind?.Id})");
        have.Clear();
        brain.DebugDive("none");
        await WaitUntil(() => !_body.Diving, 30);
        Check(brain.LastDiveFind == null && have.Total == 0, "saving: not when she is saving for nothing");

        have.Clear();
        gull.QueueFree();
        bubble.QueueFree();
        brain.QueueFree();
        await Delay(0.1);
    }
}
