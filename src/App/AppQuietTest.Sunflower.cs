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
    // the smiling sunflower: it grows, gives its suns one by one and holds back when enough lie there; a click or her gathering catches
    // them; every bit of the Drack is paid once, whatever happens; covered, moved, hidden and cut short
    async Task TestSunflower()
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
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://sunflower_selftest_contract.json");
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0 };
        AddChild(brain);
        var have = new Collection("user://sunflower_selftest_collection.json");
        have.Clear();
        var pantry = new Pantry("user://sunflower_selftest_pantry.json");
        pantry.Clear();
        (brain.Collection, brain.Pantry) = (have, pantry);
        brain.Skills = new Skills("user://sunflower_selftest_skills.json");
        brain.Drack = new Drack("user://sunflower_selftest_drack.json");
        brain.Drack.Empty();
        var shares = new List<int>();
        brain.CoinsEarned += (copper, _) => { if (brain.LastCoinsFor == "sunflower") shares.Add(copper); };
        var plot = new PlantWindow();
        AddChild(plot);
        plot.Open(Screen.Position);
        var suns = new SunWindow();
        AddChild(suns);
        suns.Open(Screen.Position);
        brain.UseSuns(suns);
        brain.StartPlants(plot, "");
        _body.PlantOnWander = null;
        _body.PlantSpeed = 5f;

        var data = brain.PlantData;
        var spec = data.Crops.FirstOrDefault(c => c.Id == "smiling_sunflower")?.Sun;
        var say = new[] { "sun_up", "sun_gather", "sun_click", "sun_big", "sun_done" };
        Check(spec is { Suns: > 3, Lying: > 1, Pays.Least: > 0 } && brain.FoodData.ById(spec.Leaves) != null && say.All(data.Lines.ContainsKey)
            && Enumerable.Range(0, 21).All(i => BodySprite.Part($"sunny_{i:00}.png") != null) && Enumerable.Range(0, 5).All(i => BodySprite.Part($"plant_smiling_sunflower_{i:00}.png") != null)
            && Enumerable.Range(0, 4).All(i => BodySprite.Part($"sunny_sun_{i:00}.png") != null && BodySprite.Part($"sunny_big_{i:00}.png") != null), "sunflower: its numbers, lines and pictures are there");
        if (spec == null) return;

        int Promised() => brain.Owed.For("plant")?.Copper ?? 0;
        async Task Grown()
        {
            await WaitUntil(() => brain.PlantStage < 0 && _body.IdleOnGround, 30);
            shares.Clear();
            brain.DebugSprout("smiling_sunflower");
            brain.DebugTend();
            await WaitUntil(() => brain.PlantStage == 3, 60);
            await WaitUntil(() => _body.IdleOnGround, 20);
        }

        // ---- it shines ----
        await Grown();
        var promised = Promised();
        Check(brain.PlantStage == 3 && suns.InUse && promised >= spec.Pays.Least && brain.Owed.For("plant")!.Food.SequenceEqual(new[] { spec.Leaves }), $"sunflower: watered it grows, and what it gives is settled ({promised})");
        var looks = new HashSet<Texture2D?>();
        await WaitUntil(() => { looks.Add(plot.Show.Plant); return suns.Suns.Count == spec.Lying && suns.Suns.All(s => s.Lies); }, 60);
        await Delay(3);
        var half = suns.Suns.FirstOrDefault()?.Half ?? 0;
        Check(suns.Suns.Count == spec.Lying && brain.SunCount == (spec.Lying, 0), $"sunflower: with {spec.Lying} suns lying there it holds the next one back ({brain.SunCount})");
        Check(looks.Count >= 10, $"sunflower: it sways, puffs its cheeks and beams ({looks.Count} pictures)");
        Check(suns.Suns.All(a => suns.Suns.All(b => a == b || Math.Abs(a.X - b.X) > 2 * half * BodySprite.ArtScale)) && suns.Suns.All(s => Math.Abs(s.X - brain.PlantFoot.X) > 30 * BodySprite.ArtScale),
            $"sunflower: they lie beside it, none on another ({brain.PlantFoot.X:0}: {string.Join(", ", suns.Suns.Select(s => s.X.ToString("0")))})");

        // ---- the user catches some ----
        var one = suns.Suns[0];
        suns.Click(new Vector2(one.X, brain.PlantFoot.Y - 300));
        Check(brain.SunCount.Caught == 0, "sunflower: a click above a sun does nothing");
        suns.Click(suns.Place(one));
        suns.Click(suns.Place(one));
        Check(brain.SunCount.Caught == 1 && shares.Count == 1 && shares[0] > 0 && Promised() == promised - shares[0], $"sunflower: a click catches one, once ({string.Join(",", shares)})");
        await WaitUntil(() => suns.Suns.Any(s => s.Fly is > 0.1f and < 0.8f), 30);
        var flying = suns.Suns.FirstOrDefault(s => s.Fly < 0.9f && s.Gone < 0);
        if (flying != null) suns.Click(suns.Place(flying));
        Check(flying is { Gone: >= 0 } && brain.SunCount.Caught == 2, "sunflower: then the next one comes, and it can be caught in the air");

        // ---- she gathers the rest ----
        await WaitUntil(() => suns.Suns.Count(s => s.Lies) >= 2, 30);
        Check(brain.DebugTend().StartsWith("off") && _body.Gathering && !_body.IdleOnGround, "sunflower: she goes round and gathers them");
        await WaitUntil(() => brain.SunCount.Caught >= 3, 40);
        _body.Grab();
        Check(!_body.Gathering && !_body.Planting && brain.PlantStage == 3 && Promised() > 0, "sunflower: picked up, the rest lies there and waits");
        _body.LetGo();
        await WaitUntil(() => _body.IdleOnGround, 20);
        for (var i = 0; i < 40 && brain.PlantStage == 3; i++)
        {
            if (_body.IdleOnGround) brain.DebugTend();
            await Delay(0.6);
        }
        Check(brain.PlantStage == 4 && brain.SunCount == (spec.Suns, spec.Suns) && shares.Sum() == promised && shares.Count == spec.Suns && brain.Owed.Scenes.Count == 0,
            $"sunflower: all {spec.Suns} suns caught, every bit of the Drack is hers ({shares.Sum()} of {promised}, {brain.SunCount})");
        var usual = shares.Take(spec.Suns - 1).ToList();
        Check(shares.Max() >= usual.Min() * (spec.Big - 0.5) && usual.Count(s => s > usual.Min() * 1.5) <= 1, $"sunflower: the big one is worth {spec.Big} ({string.Join(",", shares)})");
        Check(pantry.Count(spec.Leaves) == 1 && brain.LastPlant == "picked", "sunflower: and it leaves her its seeds");
        await WaitUntil(() => brain.PlantStage < 0, 20);
        Check(!suns.InUse && !plot.InUse && brain.PlantStage < 0, "sunflower: then the ground is empty again");

        // ---- in the way ----
        await Grown();
        promised = Promised();
        await WaitUntil(() => suns.Suns.Count(s => s.Lies) >= 1, 30);
        _body.Sleep();
        brain.SyncPlants();
        var given = brain.SunCount.Given;
        await Delay(4);
        Check(suns.Suns.All(s => !s.Out) && brain.SunCount.Given == given && brain.PlantStage == 3, "sunflower: she is hidden, so are they, and it keeps the rest");
        _body.Wake();
        brain.SyncPlants();
        await WaitUntil(() => _body.IdleOnGround, 10);
        (data.Fetch, data.Move) = (0.4, 1.0);
        var was = brain.PlantFoot;
        var lies = suns.Suns.Count(s => s.Gone < 0);
        taken = new[] { ((int)was.X - 260, (int)was.X + 260) };
        brain.SyncPlants();
        Check(!plot.Show.Out && suns.Suns.All(s => !s.Out || Math.Abs(s.X - was.X) > 230), "sunflower: with buttons on its place it is out of the way");
        await WaitUntil(() => plot.Show.Out, 40);
        Check(Math.Abs(brain.PlantFoot.X - was.X) > 260 && suns.Suns.Count(s => s.Gone < 0) >= lies && suns.Suns.All(s => s.Out && Math.Abs(s.X - brain.PlantFoot.X) < 130 * BodySprite.ArtScale),
            "sunflower: its place stays taken, it comes up elsewhere with its suns");
        var purse = brain.Drack.Purse;
        var seeds = pantry.Count(spec.Leaves);
        brain.SetPlantsOn(false);
        Check(brain.PlantStage < 0 && !suns.InUse && brain.Drack.Purse > purse && shares.Sum() + brain.Drack.Purse - purse == promised && pantry.Count(spec.Leaves) == seeds + 1 && brain.Owed.Scenes.Count == 0,
            $"sunflower: switched off in the middle, she still gets all of it ({brain.Drack.Purse - purse} of {promised})");

        // ---- debug ----
        brain.SetPlantsOn(true);
        taken = Array.Empty<(int, int)>();
        await WaitUntil(() => _body.IdleOnGround, 20);
        var shine = brain.DebugShine();
        var puff = brain.DebugSun();
        await WaitUntil(() => suns.Suns.Count > 0, 10);
        var caught = brain.DebugCatchSun();
        Check(shine.StartsWith("it shines") && puff.StartsWith("it fills") && caught.StartsWith("caught"), $"sunflower: the debug buttons work ({shine} / {puff} / {caught})");

        brain.SetPlantsOn(false);
        _body.PlantSpeed = 1f;
        brain.QueueFree();
        bubble.QueueFree();
        plot.QueueFree();
        suns.QueueFree();
        have.Clear();
        pantry.Clear();
    }
}
