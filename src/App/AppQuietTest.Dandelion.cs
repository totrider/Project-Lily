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
    /// <summary>The dandelion: she blows it bare, its seeds cling to the pointer until it is shaken, all of it is paid once, and the wish comes true.</summary>
    async Task TestDandelion()
    {
        var monitor = new Rect2I(Screen.Position, Screen.Size + new Vector2I(0, 40));
        _body.Monitors = () => new[] { monitor };
        _body.TaskbarBusy = (_, _) => Array.Empty<(int, int)>();
        _body.SetWandering(false);
        var realPointer = _body.Pointer;
        var pointer = new Vector2I(Screen.Position.X + Screen.Size.X / 2 + 200, Screen.End.Y - 330);
        _body.Pointer = () => pointer;
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://dandelion_selftest_contract.json");
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0, Pace = 0.3f };
        AddChild(brain);
        var have = new Collection("user://dandelion_selftest_collection.json");
        have.Clear();
        brain.Collection = have;
        brain.Pantry = new Pantry("user://dandelion_selftest_pantry.json");
        brain.Skills = new Skills("user://dandelion_selftest_skills.json");
        brain.Drack = new Drack("user://dandelion_selftest_drack.json");
        brain.Drack.Empty();
        const string settings = "user://dandelion_selftest_settings.cfg";
        new ConfigFile().Save(settings);
        var plot = new PlantWindow();
        AddChild(plot);
        plot.Open(Screen.Position);
        var seeds = new SeedWindow();
        AddChild(seeds);
        seeds.Open(Screen.Position);
        Check(!brain.DebugPlantDice().Contains("dandelion") && brain.DebugDandelion(true).StartsWith("no "), "dandelion: without its wind it stays away");
        brain.UseSeeds(seeds);
        brain.StartPlants(plot, settings);
        _body.PlantOnWander = null;
        _body.PlantSpeed = 4f;

        var spec = brain.PlantData.Crops.First(c => c.Id == "dandelion").Blow!;
        Check(spec is { Puffs: >= 2, Seeds: >= 6 } && Enumerable.Range(0, 5).All(i => BodySprite.Part($"plant_dandelion_{i:00}.png") != null)
            && Enumerable.Range(0, 4).All(s => Enumerable.Range(0, 5).All(l => BodySprite.Part($"clock_{s}{l}.png") != null))
            && Enumerable.Range(0, 3).All(i => new[] { "seed", "wish", "puff" }.All(w => BodySprite.Part($"clockbit_{w}_{i:00}.png") != null)) && !_sprite.HasAnimation("clock"), "dandelion: its pictures are there");
        foreach (var moment in new[] { "dandy_breath", "dandy_blow", "dandy_watch" })
            Check(brain.DebugFace(moment) is { Length: > 0 } && _sprite.FaceName is { Length: > 0 }, $"dandelion: a face for {moment}");
        _body.ShowFace(null);
        Check(Enumerable.Range(0, 30).Count(_ => brain.DebugPlantDice().Contains("dandelion")) > 0, "dandelion: it comes up by itself");

        bool Owes() => brain.Owed.For("plant") is { Copper: > 0 };
        bool Straight() => _sprite.Squash == Vector2.One;
        async Task Start(int x)
        {
            await WaitUntil(() => brain.PlantStage < 0 && _body.IdleOnGround, 30);
            brain.Drack.Empty();
            _win.Position = new Vector2I(x, GroundY);
            brain.DebugDandelion(false);
        }

        // ---- it sways; she blows, and is picked up after the first breath ----
        await Start(300);
        var looks = new HashSet<Texture2D>();
        await WaitUntil(() => { if (plot.Show.Plant is { } p) looks.Add(p); return looks.Count >= 3; }, 15);
        Check(looks.Count >= 3 && Owes() && brain.Wished && brain.PlantStage == 3, $"dandelion: it sways, and the wish is hers from the start ({looks.Count})");
        brain.DebugTend();
        Check(_body.Blowing == "walk" && _body.Planting, $"dandelion: she goes over ({_body.Blowing})");
        await WaitUntil(() => _body.Blowing == "breath", 20);
        Check(_body.Blowing == "breath" && !_body.InScene && seeds.InUse, "dandelion: a deep breath");
        await WaitUntil(() => brain.DandelionCount.Puffs == 1, 10);
        Check(_body.Blowing == "blow" && seeds.Seeds.Count(s => s.Kind == SeedWindow.Kind.Seed) == spec.Seeds / spec.Puffs && seeds.Seeds.All(s => s.Kind != SeedWindow.Kind.Wish)
            && plot.Show.Plant != BodySprite.Part("plant_dandelion_03.png"), $"dandelion: the first of its seeds are off ({seeds.Seeds.Count} in the air)");
        await Delay(0.05);
        Check(_body.Grab() && _body.Blowing == "" && !_body.Planting && Straight() && brain.PlantStage == 3 && Owes(), "dandelion: picked up in the middle of it, the rest stays on");
        _body.LetGo();
        await WaitUntil(() => _body.IdleOnGround, 20);

        // ---- the rest; they cling to the pointer ----
        brain.DebugTend();
        await WaitUntil(() => brain.DandelionCount.Puffs == spec.Puffs, 30);
        Check(brain.DandelionCount.Puffs == spec.Puffs && seeds.Seeds.Count(s => s.Kind == SeedWindow.Kind.Wish) == 1, "dandelion: blown bare, a golden one among them");
        await WaitUntil(() => _body.Blowing == "" && _body.IdleOnGround, 15);
        Check(_body.IdleOnGround && !_body.Planting && Straight() && _sprite.Current == "idle" && _win.Position.Y == GroundY && !brain.DebugTend().StartsWith("off"), "dandelion: she is through, and has nothing left to do there");
        await WaitUntil(() => seeds.Clinging > 0 || brain.PlantStage != 3, 25);
        seeds.Speed = 1.5f;                                                   // (slow enough to be shaken off before they let go)
        var clung = seeds.Clinging;
        pointer += new Vector2I(60, -40);
        await Delay(0.4);
        Check(clung > 0 && seeds.Seeds.Where(s => s.Clings).All(s => s.At.DistanceTo(pointer) < 24 * BodySprite.ArtScale) && seeds.MousePassthrough, $"dandelion: some cling to the pointer and go where it goes ({clung})");
        var (done, purse) = (brain.DandelionCount.Done, brain.Drack.Purse);
        await WaitUntil(() =>
        {
            pointer = new Vector2I(pointer.X + (Time.GetTicksMsec() / 60 % 2 == 0 ? 45 : -45), pointer.Y);
            return seeds.Clinging == 0;
        }, 10);
        Check(seeds.Clinging == 0 && (brain.DandelionCount.Done > done && brain.Drack.Purse > purse || clung == 0), $"dandelion: a shake throws them off, and each leaves coins ({brain.DandelionCount.Done - done})");
        seeds.Speed = 6f;
        await WaitUntil(() => brain.PlantStage == 4, 40);
        Check(brain.PlantStage == 4 && brain.DandelionCount.Done == spec.Seeds && brain.Drack.Purse >= spec.Pays.Least && !Owes(), $"dandelion: all are down and all of it is paid ({brain.Drack.Purse})");
        Check(plot.Show.Plant == BodySprite.Part("plant_dandelion_04.png"), "dandelion: only the bare head is left");
        await WaitUntil(() => brain.PlantStage < 0, 20);
        Check(brain.PlantStage < 0 && !plot.InUse && !seeds.InUse && brain.Wished, "dandelion: the ground and the air are clear again");

        // ---- the wish ----
        var saved = new ConfigFile();
        saved.Load(settings);
        Check((bool)saved.GetValue("plants", "wish", false), "dandelion: the wish is kept between runs");
        var dice = brain.DebugPlantDice();
        Check(dice.StartsWith("50 of 50") && !dice.Contains("dandelion"), $"dandelion: the next patch is an event plant for sure, and no dandelion ({dice})");
        brain.DebugSprout();
        saved.Load(settings);
        Check(brain.PlantData.Crops.First(c => c.Id == brain.Crop).Event && !brain.Wished && !(bool)saved.GetValue("plants", "wish", false) && !brain.DebugPlantDice().StartsWith("50 of 50"), $"dandelion: it has come true, once ({brain.Crop})");

        // ---- hidden with the seeds in the air ----
        brain.DebugSprout("dandelion");
        await Start(Screen.End.X - 400);
        brain.DebugDandelion(true);
        await WaitUntil(() => brain.DandelionCount.Puffs == spec.Puffs, 40);
        _body.Sleep();
        brain.SyncPlants();
        Check(brain.PlantStage == 4 && !seeds.InUse && !Owes() && brain.Drack.Purse >= spec.Pays.Least && _body.Blowing == "", $"dandelion: hidden while they fly, all of it is hers at once ({brain.Drack.Purse})");
        _body.Wake();
        await WaitUntil(() => _body.IdleOnGround && brain.PlantStage < 0, 30);

        brain.QueueFree();
        plot.QueueFree();
        seeds.QueueFree();
        bubble.QueueFree();
        have.Clear();
        _body.PlantSpeed = 1f;
        _body.Pointer = realPointer;
        _body.TaskbarBusy = null;
        _body.Monitors = () => _body.Screens();
    }
}
