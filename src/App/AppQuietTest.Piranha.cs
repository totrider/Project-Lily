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
    /// <summary>The piranha plant: it comes and goes in its pipe, snaps at her, is bonked three times (a scene) with weapons short and long, and always pays.</summary>
    async Task TestPiranha()
    {
        var monitor = new Rect2I(Screen.Position, Screen.Size + new Vector2I(0, 40));
        _body.Monitors = () => new[] { monitor };
        _body.TaskbarBusy = (_, _) => Array.Empty<(int, int)>();
        _body.SetWandering(false);
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://piranha_selftest_contract.json");
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0 };
        AddChild(brain);
        var have = new Collection("user://piranha_selftest_collection.json");
        have.Clear();
        brain.Collection = have;
        var pantry = new Pantry("user://piranha_selftest_pantry.json");
        brain.Pantry = pantry;
        brain.Skills = new Skills("user://piranha_selftest_skills.json");
        brain.Drack = new Drack("user://piranha_selftest_drack.json");
        brain.Drack.Empty();
        var plot = new PlantWindow();
        AddChild(plot);
        plot.Open(Screen.Position);
        brain.StartPlants(plot, "");
        _body.PlantOnWander = null;
        (_body.PlantSpeed, _body.WieldSpeed) = (3f, 2.5f);

        var crop = brain.PlantData.Crops.First(c => c.Id == "piranha");
        var spec = crop.Pipe!;
        Check(crop is { Event: true, Chance: > 0 } && spec.Bonks == 3 && Enumerable.Range(0, 5).All(i => BodySprite.Part($"plant_piranha_{i:00}.png") != null)
            && Enumerable.Range(0, 27).All(i => BodySprite.Part($"piranha_{i:00}.png") != null) && !_sprite.HasAnimation("piranha")
            && spec.Hides.All(id => brain.CookingData.ById(id) != null && BodySprite.Part($"ingredient_{id}_00.png") != null), "piranha: its pictures and what its pipe hides are there");
        var swung = brain.Finds.All.Where(f => f.Made && !_body.IsShield(f.Id) && _body.WieldClass(f.Id) is "one" or "two" or "great").ToList();
        var without = swung.Where(f => brain.PipeBlows(f.Id).Blows.Length == 0).Select(f => f.Id).ToList();
        Check(swung.Count > 100 && without.Count == 0, $"piranha: every weapon she can swing has a blow that meets its head (not: {string.Join(", ", without)})");
        foreach (var moment in new[] { "pipe_snap", "pipe_beaten" }) Check(brain.DebugFace(moment) is { Length: > 0 } && _sprite.FaceName is { Length: > 0 }, $"piranha: a face for {moment} ({_sprite.FaceName})");
        _body.ShowFace(null);

        // ---- only once she has something to hit it with ----
        int Rolled() => Enumerable.Range(0, 30).Count(_ => brain.DebugPlantDice().Contains("piranha"));
        Check(Rolled() == 0, "piranha: without a weapon of her own it never comes up");
        have.Add("w_wood_sword");
        Check(Rolled() > 0, "piranha: with one it does");

        bool Owes() => brain.Owed.For("plant") != null;
        int Stock() => spec.Hides.Sum(id => pantry.Stock(id));
        async Task Start(string weapon, bool fight = true)
        {
            await WaitUntil(() => brain.PlantStage < 0 && _body.IdleOnGround && !_body.InScene, 30);
            have.Clear();
            have.Add(weapon);
            brain.Drack.Empty();
            _win.Position = new Vector2I(300, GroundY);
            brain.DebugPiranha(false);
            if (fight) brain.DebugTend();
        }

        // ---- left alone it comes and goes ----
        await Start("w_wood_sword", false);
        var moods = new HashSet<string>();
        var looks = new HashSet<Texture2D>();
        await WaitUntil(() => { moods.Add(brain.PipeMood); if (plot.Show.Plant is { } p) looks.Add(p); return moods.Contains("sink") && moods.Contains("up"); }, 20);
        Check(moods.IsSupersetOf(new[] { "in", "up", "sink" }) && looks.Count >= 4 && Owes(), $"piranha: it comes up, chomps and ducks down again ({string.Join(", ", moods)}; {looks.Count} pictures)");

        // ---- the lesson ----
        brain.DebugTend();
        Check(_body.Bonking == "walk" && !_body.InScene && _body.Planting, $"piranha: she walks up to it, and may still be picked up ({_body.Bonking})");
        await WaitUntil(() => _body.Bonking == "snapped", 20);
        var closest = Math.Abs(_body.CentreX - brain.PlantFoot.X);
        Check(brain.PipeMood == "lunge" && !_body.InScene, $"piranha: it snaps at her ({brain.PipeMood})");
        await WaitUntil(() => _body.Bonking == "fight", 10);
        var stood = Math.Abs(_body.CentreX - brain.PlantFoot.X);
        Check(_body.InScene && _body.Wielding && brain.PipeWeapon?.Id == "w_wood_sword" && stood > closest + 20 && _win.Position.Y == GroundY, $"piranha: she hops back and takes out her weapon, a scene from there ({closest}, {stood})");
        var before = Stock();
        var held = _body.Grab();
        _body.LetGo();
        Check(!held && _body.InScene, "piranha: pulled at she does not let go of it");
        await WaitUntil(() => brain.PipeBonks == 1, 20);
        var first = brain.Drack.Purse;
        Check(brain.PipeBonks == 1 && brain.PipeMood == "struck" && first > 0 && Owes() && brain.PlantStage == 3, $"piranha: bonk, and coins come out of the pipe ({brain.PipeMood}, {first})");
        await WaitUntil(() => brain.PipeMood is "in" or "rise" or "up", 5);
        await WaitUntil(() => brain.PipeMood == "lunge" || brain.PipeBonks == 2, 10);          // (a quick one may have landed between two looks)
        Check(brain.PipeMood == "lunge" || brain.PipeBonks == 2, $"piranha: it ducks down, and goes for her again ({brain.PipeMood}, {brain.PipeBonks})");
        await WaitUntil(() => brain.PlantStage == 4, 20);
        Check(brain.PipeBonks == 3 && brain.LastPipe == "beaten" && brain.Drack.Purse >= spec.Pays.Least && brain.Owed.For("plant") is { Copper: 0 } && Stock() == before, $"piranha: the third bonk settles it, and the pipe is out of coins ({brain.PipeBonks}, {brain.Drack.Purse})");
        await WaitUntil(() => brain.PipeMood == "beaten", 5);
        Check(brain.PipeMood == "beaten" && _body.InScene, "piranha: it hangs over the rim and sees stars");
        await WaitUntil(() => _body.Bonking == "", 20);
        Check(Stock() == before + 1 && !Owes() && !_body.InScene && !_body.Wielding && plot.Show.Crop != null, $"piranha: what the pipe was hiding hops over to her ({Stock() - before})");
        await WaitUntil(() => brain.PlantStage < 0, 20);
        Check(brain.PlantStage < 0 && !plot.InUse && _sprite.Current == "idle" && _win.Position.Y == GroundY, "piranha: the ground is clear again");

        // ---- short and long, light and heavy: the blade itself reaches its head ----
        foreach (var weapon in new[] { "w_wood_dagger", "w_slab_sword", "w_wood_spear", "w_crowbar" })
        {
            if (brain.Finds.ById(weapon) == null) { Check(false, $"piranha: no weapon {weapon}"); continue; }
            await Start(weapon);
            await WaitUntil(() => brain.PlantStage == 4, 60);
            Check(brain.PipeBonks == 3 && brain.PipeWeapon?.Id == weapon && brain.PipeMet >= 1, $"piranha: the {weapon} reaches its head ({brain.PipeBonks} bonks, {brain.PipeMet} of them by the blade on its way)");
            await WaitUntil(() => _body.Bonking == "", 30);
        }

        // ---- picked up on the way; hidden in the fight; the grab let through ----
        await Start("w_wood_sword");
        Check(_body.Grab() && brain.PlantStage == 3 && Owes() && _body.Bonking == "", "piranha: picked up on the way, it waits as it was");
        _body.LetGo();
        await WaitUntil(() => _body.IdleOnGround, 20);
        before = Stock();
        brain.DebugTend();
        await WaitUntil(() => brain.PipeBonks == 1, 40);
        _body.Sleep();
        Check(Stock() == before + 1 && !Owes() && brain.Drack.Purse >= spec.Pays.Least && !_body.InScene && _body.Bonking == "" && !_body.Wielding && brain.LastPipe == "cut", $"piranha: hidden in the middle of it, all of it is hers ({brain.Drack.Purse}, {brain.LastPipe})");
        _body.Wake();
        await Start("w_wood_sword");
        before = Stock();
        await WaitUntil(() => _body.Bonking == "fight" && _body.WieldHeld, 40);
        _body.GrabInScenes = true;
        var got = _body.Grab();
        _body.GrabInScenes = false;
        Check(got && _body.State == BodyController.BodyState.Carried && Stock() == before + 1 && !Owes(), "piranha: with the settings tick she can be pulled out of it, paid all the same");
        _body.LetGo();
        await WaitUntil(() => _body.IdleOnGround && brain.PlantStage < 0, 30);
        Check(_body.IdleOnGround && brain.PlantStage < 0, "piranha: and all is as before");

        brain.QueueFree();
        plot.QueueFree();
        bubble.QueueFree();
        have.Clear();
        (_body.PlantSpeed, _body.WieldSpeed) = (1f, 1f);
        _body.TaskbarBusy = null;
        _body.Monitors = () => _body.Screens();
    }
}
