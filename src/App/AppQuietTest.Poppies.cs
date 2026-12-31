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
    /// <summary>The sleepy poppies: she smells them, naps beside them, dreams, and wakes to a blanket full of coins; woken early she comes back.</summary>
    async Task TestPoppies()
    {
        var monitor = new Rect2I(Screen.Position, Screen.Size + new Vector2I(0, 40));
        _body.Monitors = () => new[] { monitor };
        _body.TaskbarBusy = (_, _) => Array.Empty<(int, int)>();
        _body.SetWandering(false);
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://poppies_selftest_contract.json");
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0, Pace = 0.3f };
        AddChild(brain);
        var have = new Collection("user://poppies_selftest_collection.json");
        have.Clear();
        brain.Collection = have;
        brain.Pantry = new Pantry("user://poppies_selftest_pantry.json");
        brain.Skills = new Skills("user://poppies_selftest_skills.json");
        brain.Drack = new Drack("user://poppies_selftest_drack.json");
        brain.Drack.Empty();
        var plot = new PlantWindow();
        AddChild(plot);
        plot.Open(Screen.Position);
        brain.StartPlants(plot, "");
        _body.PlantOnWander = null;
        (_body.PlantSpeed, _body.NapSpeed) = (4f, 3f);

        var crop = brain.PlantData.Crops.First(c => c.Id == "poppies");
        var spec = crop.Doze!;
        Check(crop is { Event: true, Chance: > 0 } && spec.Seconds.Least >= 20 && Enumerable.Range(0, 5).All(i => BodySprite.Part($"plant_poppies_{i:00}.png") != null)
            && Enumerable.Range(0, 8).All(i => BodySprite.Part($"drowse_{i:00}.png") != null) && Enumerable.Range(0, 3).All(i => BodySprite.Part($"drowse_dust_{i:00}.png") != null && BodySprite.Part($"drowse_dream_{i:00}.png") != null)
            && !_sprite.HasAnimation("drowse"), "poppies: their pictures are there");
        foreach (var moment in new[] { "poppy_sniff", "poppy_sway", "poppy_wake" })
            Check(brain.DebugFace(moment) is { Length: > 0 } && _sprite.FaceName is { Length: > 0 }, $"poppies: a face for {moment}");
        _body.ShowFace(null);
        Check(Enumerable.Range(0, 30).Count(_ => brain.DebugPlantDice().Contains("poppies")) > 0, "poppies: they come up by themselves");

        bool Owes() => brain.Owed.For("plant") is { Copper: > 0 };
        async Task Start(int x)
        {
            await WaitUntil(() => brain.PlantStage < 0 && _body.IdleOnGround, 30);
            brain.Drack.Empty();
            _win.Position = new Vector2I(x, GroundY);
            brain.DebugPoppies(false);
        }

        // ---- alone ----
        await Start(300);
        var looks = new HashSet<Texture2D>();
        await WaitUntil(() => { if (plot.Show.Plant is { } p) looks.Add(p); return looks.Count >= 8 && plot.Show.Notes.Count > 0; }, 15);
        Check(looks.Count >= 8 && plot.Show.Notes.Count > 0 && Owes() && brain.PlantStage == 3, $"poppies: they breathe and let dust go ({looks.Count} pictures, {plot.Show.Notes.Count} motes)");

        // ---- she smells them, sways and lies down ----
        brain.DebugTend();
        Check(_body.Dozing == "walk" && _body.Planting, $"poppies: she goes over ({_body.Dozing})");
        await WaitUntil(() => _body.Dozing == "sniff", 20);
        Check(_body.Dozing == "sniff" && !_body.InScene, "poppies: one little sniff");
        await WaitUntil(() => _body.Dozing == "sway", 10);
        Check(_body.Dozing == "sway", "poppies: she sways");
        await WaitUntil(() => _body.NapAsleep, 10);
        await WaitUntil(() => brain.Dream.Length > 0, 5);
        Check(_body.NapAsleep && _body.Dozing == "sleep" && _body.Planting && brain.Dream.Length > 0 && Owes() && brain.Drack.Purse == 0, $"poppies: she sleeps beside them and dreams ({brain.Dream})");
        var dreams = new HashSet<string>();
        await WaitUntil(() => { if (brain.Dream.Length > 0) dreams.Add(brain.Dream); return dreams.Count >= 2; }, 10);
        Check(dreams.Count >= 2, $"poppies: of one thing after another ({string.Join(", ", dreams)})");

        // ---- picked up asleep: grumpy, and they wait ----
        Check(_body.Grab() && _body.Dozing == "" && !_body.Napping && brain.LastNapMoment == "nap_woken" && brain.PlantStage == 3 && Owes() && brain.Drack.Purse == 0 && brain.Dream == "", "poppies: woken early she is grumpy, and they wait with the coins");
        _body.LetGo();
        await WaitUntil(() => _body.IdleOnGround, 20);
        brain.DebugTend();
        await WaitUntil(() => _body.NapAsleep, 30);
        await WaitUntil(() => brain.PlantStage == 4, 40);
        var paid = brain.Drack.Purse;
        Check(brain.PlantStage == 4 && paid >= spec.Pays.Least && !Owes() && brain.LastNapMoment == "poppies" && brain.LastCoinsFor != "nap", $"poppies: she sleeps it out, and her blanket is full of coins ({paid})");
        Check(plot.Show.Plant == BodySprite.Part("plant_poppies_04.png") && plot.Show.Notes.Count == 0, "poppies: only their seed heads are left");
        await WaitUntil(() => _body.IdleOnGround && _body.Dozing == "", 20);
        Check(_body.IdleOnGround && _body.Dozing == "" && _sprite.Current == "idle" && _win.Position.Y == GroundY, "poppies: and she is on her feet again");
        await WaitUntil(() => brain.PlantStage < 0, 20);
        Check(brain.PlantStage < 0 && !plot.InUse, "poppies: the ground is clear again");

        // ---- hidden while she sleeps; from the other side ----
        await Start(Screen.End.X - 400);
        brain.DebugTend();
        await WaitUntil(() => _body.NapAsleep, 30);
        _body.Sleep();
        Check(_body.Dozing == "" && !_body.Napping && brain.PlantStage == 3 && Owes(), "poppies: hidden in the middle of it, the coins are kept");
        _body.Wake();
        await WaitUntil(() => _body.IdleOnGround, 20);
        brain.DebugTend();
        await WaitUntil(() => _body.Dozing == "sway", 30);
        _body.Grab();
        Check(_body.Dozing == "" && !_body.Planting && Owes(), "poppies: picked up while she sways");
        _body.LetGo();
        await WaitUntil(() => _body.IdleOnGround, 20);
        brain.DebugTend();
        await WaitUntil(() => _body.NapAsleep, 30);
        _body.WakeUp();
        Check(brain.PlantStage == 4 && !Owes() && brain.Drack.Purse >= spec.Pays.Least, "poppies: woken gently (the note), she has them all the same");
        await WaitUntil(() => brain.PlantStage < 0 && _body.IdleOnGround, 30);

        // ---- an ordinary nap afterwards is an ordinary nap ----
        _body.Nap(0.3);
        await WaitUntil(() => brain.LastNapMoment is "nap_wake" or "nap_coins", 15);
        Check(brain.LastNapMoment is "nap_wake" or "nap_coins" && brain.Dream == "", $"poppies: an ordinary nap is as it was ({brain.LastNapMoment})");
        await WaitUntil(() => _body.IdleOnGround, 15);

        brain.QueueFree();
        plot.QueueFree();
        bubble.QueueFree();
        have.Clear();
        (_body.PlantSpeed, _body.NapSpeed) = (1f, 1f);
        _body.TaskbarBusy = null;
        _body.Monitors = () => _body.Screens();
    }
}
