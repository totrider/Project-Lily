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
    // the tiberium event: its data and pictures, a field that spreads over the free taskbar and stops, the blossom tree, her
    // chopping it down, the user's clicks, the Drack it pays in every case, and a field that is in somebody's way
    async Task TestTiberium()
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
        _win.Position = new Vector2I(300, GroundY);
        _body.StartOnGround();
        await Delay(0.2);

        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://tiberium_selftest_contract.json");
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0 };
        AddChild(brain);
        var have = new Collection("user://tiberium_selftest_collection.json");
        have.Clear();
        brain.Collection = have;
        brain.Pantry = new Pantry("user://tiberium_selftest_pantry.json");
        brain.Skills = new Skills("user://tiberium_selftest_skills.json");
        brain.Drack = new Drack("user://tiberium_selftest_drack.json");
        brain.Drack.Empty();
        var paid = 0;
        void Count(int copper, Vector2? at) { if (brain.LastCoinsFor == "tiberium") paid += copper; }
        brain.CoinsEarned += Count;
        var plot = new PlantWindow();
        AddChild(plot);
        plot.Open(Screen.Position);
        var roots = new RootsWindow();
        AddChild(roots);
        roots.Open(Screen.Position);
        var field = new FieldWindow(roots);
        AddChild(field);
        field.Open(Screen.Position);
        brain.UseField(field);
        brain.StartPlants(plot, "");
        _body.PlantOnWander = null;
        _body.PlantSpeed = 6f;

        var data = brain.PlantData;
        var crops = data.Crops.Where(c => c.Field != null).ToList();
        var events = data.Crops.Where(c => c.Event).Sum(c => c.Chance);
        Check(crops.Count == 4 && crops.Select(c => (c.Field!.Kind, c.Field.Tree)).Distinct().Count() == 4 && events < 0.14
            && crops.All(c => c.Event && c.Chance > 0 && BodySprite.Part($"plant_{c.Id}_00.png") != null && c.Field!.Pays.Least > 0
                && brain.Finds.ById(c.Field.Crystal) != null && BodySprite.FindPicture(c.Field.Crystal) != null),
            $"four kinds of tiberium field, each with a mound, a crystal and Drack ({crops.Count}, events {events:0.000})");
        Check(new[] { "tib", "blue" }.All(k => Enumerable.Range(0, FieldArt.Shapes.Length).All(i => FieldArt.Sprite("pod", k, i, 1, false) is { } s && s.Texture.GetWidth() == FieldArt.Cell.X * FieldArt.Steps
                && FieldArt.Sprite("deep", k, i, 1, true) != null) && FieldArt.Sprite("tree", k, 0, 1, false) != null && FieldArt.Sprite("treedeep", k, 0, 1, true) != null),
            "and all of its pictures");
        Check(crops.Average(c => c.Field!.CrystalChance) < 0.5 && crops.First(c => c.Id == "tiberium_blue_tree").Field!.Pays.Least > crops.First(c => c.Id == "tiberium").Field!.Pays.Most,
            "mostly money, and the rarer the richer");

        int Promised() => brain.Owed.For("plant")?.Copper ?? 0;
        async Task Water(string crop)
        {
            await WaitUntil(() => brain.PlantStage < 0 && !field.InUse && _body.IdleOnGround, 30);
            paid = 0;
            _win.Position = new Vector2I(300, GroundY);             // (never standing where the patch is to come up)
            // the mound itself comes up away from the screen's edges, where there is room for all of a field on either side
            var free = taken;
            taken = free.Append((Screen.Position.X, Screen.Position.X + 700)).Append((Screen.Position.X + 1250, Screen.End.X)).ToList();
            brain.DebugSprout(crop);
            taken = free;
            brain.SyncPlants();
            brain.DebugTend();
            await WaitUntil(() => brain.PlantStage >= 1, 40);
        }

        // she waters it, goes her way, and it spreads to its size and no further
        await Water("tiberium");
        var promised = Promised();
        Check(field.InUse && field.Pods.Count == 1 && promised >= 250 && plot.Show.Plant == null, $"watered: the field takes over from the mound, and what it gives is settled ({promised})");
        await WaitUntil(() => !_body.Planting, 20);
        Check(brain.PlantStage == 1 && _body.IdleOnGround, "she does not stand and wait for it");
        await WaitUntil(() => brain.PlantStage == 3, 60);
        var pods = field.Pods.ToList();
        bool Apart() => pods.All(a => pods.All(b => a == b || Math.Abs(a.X - b.X) >= (a.Half + b.Half) * BodySprite.ArtScale));
        Check(pods.Count == 6 && pods.All(p => p.Grown) && Apart(), $"it grows to six pods, none on top of another ({pods.Count})");
        await Delay(0.5);
        Check(field.Pods.Count == 6 && brain.PlantStage == 3, "and there it stops and waits");

        // the user shatters one, she does the rest from the outside in
        var clicked = pods.OrderByDescending(p => p.X).First();
        field.Click(new Vector2(clicked.X, brain.PlantFoot.Y - 20));
        Check(clicked.Cut && paid > 0 && Promised() == promised - paid && field.Flying > 0, $"a click shatters a crystal and pays its share ({paid} of {promised})");
        field.Click(new Vector2(clicked.X, brain.PlantFoot.Y - 20));
        field.Click(new Vector2(brain.PlantFoot.X, brain.PlantFoot.Y - 600));
        Check(pods.Count(p => p.Cut) == 1, "the same place again, or the air above, does nothing");
        var order = new List<float>();
        Check(brain.DebugTend().StartsWith("off") && _body.Chopping && !_body.IdleOnGround, "she sets to work on the rest");
        await WaitUntil(() =>
        {
            foreach (var p in pods.Where(p => p.Cut && !order.Contains(p.X))) order.Add(p.X);
            return !_body.Planting;
        }, 90);
        var heart = pods[0].X;
        Check(pods.All(p => p.Cut) && order.Count == 6 && order[^1] == heart && _body.ChopStrikes >= 10 && _body.IdleOnGround,
            $"she breaks them all, the big one last ({pods.Count(p => p.Cut)} cut, {_body.ChopStrikes} strikes, last {order.LastOrDefault() == heart})");
        Check(paid == promised && brain.Owed.For("plant") == null && brain.LastPlant == "picked", $"and every bit of the Drack is hers ({paid} of {promised})");
        await WaitUntil(() => brain.PlantStage < 0 && !field.InUse, 20);
        Check(!field.InUse && !plot.InUse && field.Flying == 0, "then the ground is empty again");

        // interrupted in the middle: the rest stands and waits, she comes back; hidden, it hides
        await Water("tiberium_blue");
        promised = Promised();
        brain.DebugGrowField();
        await WaitUntil(() => _body.IdleOnGround, 20);
        brain.DebugTend();
        await WaitUntil(() => field.Pods.Any(p => p.Cut), 40);
        _body.Sleep();
        brain.SyncPlants();
        var standing = brain.Standing.Count();
        Check(!_body.Planting && !_body.Chopping && standing is > 0 and < 6 && brain.Standing.All(p => !p.Out) && field.Kind == "blue", $"cut short, the rest keeps, out of sight with her ({standing} left)");
        _body.Wake();
        brain.SyncPlants();
        await WaitUntil(() => _body.IdleOnGround, 10);
        brain.DebugTend();
        await WaitUntil(() => !_body.Planting, 90);
        Check(paid == promised && brain.PlantStage != 3, $"she comes back and finishes it ({paid} of {promised})");

        // the blossom tree, broken by clicks alone; a crystal that is promised arrives
        var tree = data.Crops.FindIndex(c => c.Id == "tiberium_blue_tree");
        data.Crops[tree] = data.Crops[tree] with { Field = data.Crops[tree].Field! with { CrystalChance = 1 } };
        await Water("tiberium_blue_tree");
        have.Clear();                                              // (the blue field before may have held one)
        promised = Promised();
        await WaitUntil(() => brain.PlantStage == 3, 90);
        pods = field.Pods.ToList();
        Check(pods.Count == 7 && pods[0].IsTree && pods.Count(p => p.IsTree) == 1 && Apart(), $"a blossom tree comes up and seeds its field ({pods.Count})");
        while (brain.PlantStage == 3 && brain.DebugShatter().StartsWith("it")) { }
        Check(paid == promised && have.Count("tiberium_blue") == 1 && brain.PlantStage == 4, $"clicked away by the user: all the Drack and the crystal are hers ({paid} of {promised}, {have.Count("tiberium_blue")})");

        // a full taskbar: only what fits; then something comes over it
        await WaitUntil(() => brain.PlantStage < 0 && !field.InUse && _body.IdleOnGround, 30);
        taken = new[] { (Screen.Position.X, Screen.Position.X + 900), (Screen.Position.X + 1100, Screen.End.X) };
        await Water("tiberium");
        promised = Promised();
        brain.DebugGrowField();
        pods = field.Pods.ToList();
        Check(pods.Count is > 0 and < 6 && brain.PlantStage == 3 && pods.All(p => p.X > Screen.Position.X + 900 && p.X < Screen.Position.X + 1100), $"with little room it stays small, and never comes up over a button ({pods.Count})");
        await WaitUntil(() => _body.IdleOnGround, 20);
        taken = new[] { (Screen.Position.X + 700, Screen.End.X) };
        brain.SyncPlants();
        Check(brain.Standing.All(p => !p.Out), "buttons over all of it: it hides");
        (data.Fetch, data.Move) = (0.2, 0.4);
        var was = brain.PlantFoot.X;
        await WaitUntil(() => brain.PlantFoot.X != was && brain.Standing.Any(p => p.Out), 15);
        Check(brain.PlantFoot.X < Screen.Position.X + 700 && brain.Standing.Any(p => p.Out), "and comes up again where there is room");
        for (var i = 0; i < 9 && brain.PlantStage == 3; i++) { brain.SyncPlants(); brain.DebugShatter(); await Delay(0.3); }
        Check(paid == promised, $"nothing of it is lost ({paid} of {promised})");
        taken = Array.Empty<(int, int)>();

        // switched off in the middle: paid all the same
        (data.Fetch, data.Move) = (10, 60);
        await Water("tiberium_tree");
        promised = Promised();
        var purse = brain.Drack.Purse;
        brain.SetPlantsOn(false);
        Check(brain.PlantStage < 0 && brain.Drack.Purse == purse + promised && brain.Owed.For("plant") == null, "plants switched off with a field half grown: she is paid for it");
        await WaitUntil(() => !field.InUse, 10);

        brain.CoinsEarned -= Count;
        have.Clear();
        field.QueueFree();
        roots.QueueFree();
        plot.QueueFree();
        brain.QueueFree();
        bubble.QueueFree();
        _body.PlantSpeed = 1f;
        _body.TaskbarBusy = null;
        _body.Monitors = () => _body.Screens();
    }
}
