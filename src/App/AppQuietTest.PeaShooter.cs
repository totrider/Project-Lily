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
    // the pea shooter: it looks after the pointer, shoots at it, knocks it only where mischief is allowed, can be dodged, holds its
    // fire when it should, and in the end she picks its pod; every bit of the Drack is paid once
    async Task TestPeaShooter()
    {
        const int bar = 40;
        var monitor = new Rect2I(Screen.Position, Screen.Size + new Vector2I(0, bar));
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.Monitors = () => new[] { monitor };
        _body.TaskbarBusy = (_, _) => Array.Empty<(int, int)>();
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        _body.AbortWalk();
        _win.Position = new Vector2I(300, GroundY);
        _body.StartOnGround();
        await Delay(0.2);

        var state = new ContractState { Signed = true };
        state.Choices["mischief"] = "cheeky";
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0 };
        AddChild(brain);
        var have = new Collection("user://peashooter_selftest_collection.json");
        have.Clear();
        var pantry = new Pantry("user://peashooter_selftest_pantry.json");
        pantry.Clear();
        (brain.Collection, brain.Pantry) = (have, pantry);
        brain.Skills = new Skills("user://peashooter_selftest_skills.json");
        brain.Drack = new Drack("user://peashooter_selftest_drack.json");
        brain.Drack.Empty();
        var shares = new List<int>();
        brain.CoinsEarned += (copper, _) => { if (brain.LastCoinsFor == "pea") shares.Add(copper); };
        var plot = new PlantWindow();
        AddChild(plot);
        plot.Open(Screen.Position);
        brain.StartPlants(plot, "");
        _body.PlantOnWander = null;
        _body.PlantSpeed = 4f;

        var data = brain.PlantData;
        var spec = data.Crops.FirstOrDefault(c => c.Id == "pea_shooter")?.Shoot;
        Check(spec is { Peas: > 5, Flick: > 0, Pays.Least: > 0 } && spec.Leaves.All(id => brain.CookingData.ById(id) is { Haul: false } && brain.CookingData.Recipes.Any(r => brain.CookingData.Uses(r, id)))
            && new[] { "pea_up", "pea_hit", "pea_miss", "pea_disc", "pea_disc_hit", "pea_ripe", "pea_done" }.All(data.Lines.ContainsKey) && BodySprite.Part("ingredient_peas_00.png") != null && BodySprite.Part("peashooter_pea_00.png") != null
            && Enumerable.Range(0, 4).All(i => new[] { "splat", "disc", "shards" }.All(w => BodySprite.Part($"peashooter_{w}_{i:00}.png") != null))
            && Enumerable.Range(0, 78).All(i => BodySprite.Part($"peashooter_{i:00}.png") != null) && Enumerable.Range(0, 5).All(i => BodySprite.Part($"plant_pea_shooter_{i:00}.png") != null),
            "pea shooter: its numbers, lines and pictures are there, and a dish for its peas");
        if (spec == null) return;
        void With(PlantData.ShootSpec shoot) { var i = data.Crops.FindIndex(c => c.Id == "pea_shooter"); data.Crops[i] = data.Crops[i] with { Shoot = shoot }; }
        With(spec with { Peas = 90 });                                      // (enough for all that is tried here)

        int Promised() => brain.Owed.For("plant")?.Copper ?? 0;
        void Point(float x, float y)
        {
            _pointer = new Vector2I((int)x, (int)y);
            _desk.MoveCursor(_pointer.X, _pointer.Y);
            _desk.MovePointer();
        }
        async Task Grown()
        {
            await WaitUntil(() => brain.PlantStage < 0 && _body.IdleOnGround, 30);
            shares.Clear();
            brain.DebugSprout("pea_shooter");
            brain.DebugTend();
            await WaitUntil(() => brain.PlantStage == 3, 60);
            await WaitUntil(() => _body.IdleOnGround, 20);
        }
        async Task Emptied() => await WaitUntil(() => brain.Peas.All(p => !p.Busy), 20);

        // ---- it looks after the pointer and waits for it to move ----
        await Grown();
        var promised = Promised();
        await Delay(3);
        Check(promised >= spec.Pays.Least && brain.PeaCount.Shot == 0, $"pea shooter: grown, it leaves a pointer that lies still in peace ({brain.PeaCount})");
        var foot = brain.PlantFoot;
        var looks = new HashSet<Texture2D?>();
        foreach (var (x, y) in new[] { (300f, -20f), (300f, -300f), (0f, -500f), (-300f, -300f), (-300f, -60f) })
        {
            Point(foot.X + x, foot.Y + y);
            await Delay(0.15);
            looks.Add(plot.Show.Plant);
        }
        Check(looks.Count == 5 && Math.Abs(brain.PeaAim) > 2.8f, $"pea shooter: its snout follows the pointer round ({looks.Count} pictures, {brain.PeaAim:0.0})");

        // ---- hits ----
        var at = new Vector2(Math.Clamp(foot.X - 350, Screen.Position.X + 200, Screen.End.X - 200), foot.Y - 320);
        await Delay(0.4);                                                   // (a hit while it was led round is over)
        Point(at.X, at.Y);
        var early = brain.PeaCount.Hit;
        await WaitUntil(() => brain.PeaCount.Hit > early, 40);
        await Delay(0.5);
        var moved = new Vector2(_desk.Cursor.X, _desk.Cursor.Y).DistanceTo(at);
        Check(brain.PeaCount.Hit > early && moved is > 20 and < 200, $"pea shooter: a pea finds the pointer and knocks it a little way ({brain.PeaCount}, {moved:0} px)");
        Check(shares.Count == brain.PeaCount.Hit && shares.All(s => s > 0) && Promised() == promised - shares.Sum(), $"pea shooter: and shakes a share loose ({string.Join(",", shares)})");

        // ---- no mischief: it leaves the pointer alone and shoots discs ----
        state.Choices["mischief"] = "angelic";
        await Emptied();
        await Delay(1);
        await Emptied();
        Point(at.X, at.Y);
        brain.DiscMiss = 0;
        var (hits, sum, discShot) = (brain.PeaCount.Hit, shares.Sum(), brain.PeaCount.Shot);
        var highest = 0f;
        for (var i = 0; i < 4000 && brain.PeaCount.Shot < discShot + 4; i++)
        {
            await Delay(0.01);
            foreach (var d in brain.Discs.Where(d => d.Busy)) highest = Math.Max(highest, foot.Y - d.Where.Y);
            _desk.MovePointer();
        }
        brain.DiscMiss = 1;                                                 // (from here on it shoots past them)
        await Emptied();
        Check(brain.PeaPeaceful && highest > 150 && brain.PeaCount.Hit >= hits + 3 && shares.Sum() > sum && _desk.Cursor == ((int)at.X, (int)at.Y),
            $"pea shooter: with an angelic Lily it shoots discs out of the air for the same pay and leaves the pointer alone ({brain.PeaCount.Hit - hits} of {brain.PeaCount.Shot - discShot}, {highest:0} px up, cursor {_desk.Cursor})");
        hits = brain.PeaCount.Hit;
        discShot = brain.PeaCount.Shot;
        for (var i = 0; i < 3000 && brain.PeaCount.Shot < discShot + 2; i++) { await Delay(0.01); _desk.MovePointer(); }
        await Emptied();
        Check(brain.PeaCount.Shot > discShot && brain.PeaCount.Hit == hits, "pea shooter: a disc it misses comes down and pays nothing");
        await WaitUntil(() => brain.Discs.All(d => !d.Busy), 10);
        state.Choices["mischief"] = "cheeky";

        // ---- it holds its fire ----
        _body.Listen(true);
        await Delay(0.6);
        await Emptied();
        var shot = brain.PeaCount.Shot;
        Point(at.X + 5, at.Y);
        await Delay(3);
        Check(brain.PeaCount.Shot == shot, "pea shooter: not while the note is open");
        _body.Listen(false);

        // ---- dodged ----
        await Emptied();
        hits = brain.PeaCount.Hit;
        shot = brain.PeaCount.Shot;
        // with every pea it is somewhere else, never in the line of one that is still in the air
        var places = new[] { new Vector2(-420, -120), new Vector2(-330, -330), new Vector2(0, -480), new Vector2(330, -330), new Vector2(420, -120) };
        Point(foot.X + places[0].X, foot.Y + places[0].Y);
        for (var (i, seen) = (0, shot); i < 3000 && (brain.PeaCount.Shot < shot + 3 || brain.Peas.Any(p => p.Busy)); i++)
        {
            if (brain.PeaCount.Shot >= shot + 3 && !_body.Listening) _body.Listen(true);      // (no new burst: it is still dodging until the last one is down)
            await Delay(0.01);
            if (brain.PeaCount.Shot == seen) continue;
            seen = brain.PeaCount.Shot;
            var place = places[(seen - shot) % places.Length];
            Point(foot.X + place.X, foot.Y + place.Y);
        }
        _body.Listen(false);
        Check(brain.PeaCount.Shot > shot && brain.PeaCount.Hit == hits, $"pea shooter: a pointer that gets out of the way is missed ({brain.PeaCount})");

        // ---- out of peas: the pod ----
        var last = brain.PeaCount.Shot + 3;
        With(spec with { Peas = last });
        for (var i = 0; i < 400 && !brain.PodRipe; i++)
        {
            Point(at.X + i % 2, at.Y);
            await Delay(0.2);
        }
        Check(brain.PodRipe && brain.PeaCount.Shot == last && Promised() > 0, $"pea shooter: when all its peas are shot its pod is ripe, and what was missed is still in it ({brain.PeaCount}, {Promised()})");
        var purse = brain.Drack.Purse;
        var rest = Promised();
        await WaitUntil(() => _body.IdleOnGround, 20);
        Check(brain.DebugTend().StartsWith("off"), "pea shooter: now she comes for it");
        await WaitUntil(() => brain.PlantStage == 4, 30);
        await WaitUntil(() => _body.IdleOnGround, 20);
        Check(brain.PlantStage is 4 or -1 && pantry.Stock("peas") == spec.Leaves.Length && brain.Owed.Scenes.Count == 0 && shares.Sum() + rest == promised && brain.Drack.Purse - purse >= rest,
            $"pea shooter: the pod's peas are in her larder and every bit of the Drack is hers ({shares.Sum()} + {rest} of {promised})");
        await WaitUntil(() => brain.PlantStage < 0, 20);
        Check(!plot.InUse, "pea shooter: then the ground is empty again");

        // ---- cut short, and nobody there ----
        await Grown();
        promised = Promised();
        Point(at.X, at.Y);
        await WaitUntil(() => brain.Peas.Any(p => p.Busy), 40);
        purse = brain.Drack.Purse;
        shares.Clear();
        promised = Promised();
        brain.SetPlantsOn(false);
        await Emptied();
        Check(brain.PlantStage < 0 && brain.Drack.Purse - purse == promised && shares.Count == 0 && brain.Owed.Scenes.Count == 0, $"pea shooter: switched off with a pea in the air, she is paid once ({brain.Drack.Purse - purse} of {promised})");
        brain.SetPlantsOn(true);
        With(spec with { Patience = 6 });
        await Grown();
        await WaitUntil(() => brain.PodRipe, 30);
        Check(brain.PodRipe && brain.PeaCount.Shot == 0, "pea shooter: with nobody at the computer it ripens in the end all the same");

        // ---- debug ----
        brain.SetPlantsOn(false);
        brain.SetPlantsOn(true);
        await WaitUntil(() => _body.IdleOnGround, 20);
        var (grown, burst) = (brain.DebugPeaShooter(), brain.DebugPeaBurst());
        await WaitUntil(() => brain.PeaCount.Shot > 0, 10);
        await WaitUntil(() => brain.DebugPeaDisc().StartsWith("its leaves"), 20);
        Check(!brain.PeaPeaceful && brain.Discs.Any(d => d.Busy), "pea shooter: the debug button flings a disc up, cheeky or not");
        var ripe = brain.DebugPeaRipe();
        Check(grown.StartsWith("it stands") && burst.StartsWith("it puffs") && brain.PeaCount.Shot > 0 && ripe.StartsWith("its pod"), $"pea shooter: the debug buttons work ({grown} / {burst} / {ripe})");

        brain.SetPlantsOn(false);
        _body.PlantSpeed = 1f;
        brain.QueueFree();
        bubble.QueueFree();
        plot.QueueFree();
        have.Clear();
        pantry.Clear();
    }
}
