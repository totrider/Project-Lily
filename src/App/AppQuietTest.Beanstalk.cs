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
    /// <summary>The beanstalk: touched it shoots up, she climbs into the cloud (a scene), comes down with a treasure or the egg; tugged at; cut short before and after.</summary>
    async Task TestBeanstalk()
    {
        var monitor = new Rect2I(Screen.Position, Screen.Size + new Vector2I(0, 40));
        _body.Monitors = () => new[] { monitor };
        _body.TaskbarBusy = (_, _) => Array.Empty<(int, int)>();
        _body.SetWandering(false);
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://beanstalk_selftest_contract.json");
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0 };
        AddChild(brain);
        var have = new Collection("user://beanstalk_selftest_collection.json");
        have.Clear();
        brain.Collection = have;
        brain.Pantry = new Pantry("user://beanstalk_selftest_pantry.json");
        brain.Skills = new Skills("user://beanstalk_selftest_skills.json");
        brain.Drack = new Drack("user://beanstalk_selftest_drack.json");
        brain.Drack.Empty();
        var plot = new PlantWindow();
        AddChild(plot);
        plot.Open(Screen.Position);
        var stalk = new Beanstalk();
        AddChild(stalk);
        stalk.Open(Screen.Position);
        brain.UseStalk(stalk);
        brain.StartPlants(plot, "");
        _body.PlantOnWander = null;
        _body.PlantSpeed = 3f;

        var crop = brain.PlantData.Crops.First(c => c.Id == "beanstalk");
        var spec = crop.Bean!;
        Check(crop is { Event: true, Chance: > 0 } && stalk.Loaded && _body.HasClimb && Enumerable.Range(0, 5).All(i => BodySprite.Part($"plant_beanstalk_{i:00}.png") != null)
            && brain.Finds.ById(spec.Egg) is { Gift: true, Say.Length: > 0 } && BodySprite.FindPicture(spec.Egg) != null,
            $"beanstalk: its pictures, her climb and the egg are there ({stalk.Loaded}, {_body.HasClimb})");
        Check(!Enumerable.Range(0, 1500).Any(_ => brain.Finds.Pick(GD.Randf, category: "treasure", luck: 8)?.Id == spec.Egg), "beanstalk: the golden egg is never dug up");
        foreach (var moment in new[] { "bean_tall", "bean_egg" }) Check(brain.DebugFace(moment) is { Length: > 0 } && _sprite.FaceName is { Length: > 0 }, $"beanstalk: a face for {moment} ({_sprite.FaceName})");
        _body.ShowFace(null);

        var square = new Vector2[] { new(0, 0), new(10, 0), new(10, 10), new(0, 10) };
        Check(BodySprite.Below(square, 20).Length == 0 && BodySprite.Below(square, -5).Length == 4 && BodySprite.Below(square, 4) is { Length: 4 } half && half.Min(p => p.Y) == 4 && half.Max(p => p.Y) == 10,
            "beanstalk: what is in the cloud is cut from her outline");

        bool Owes() => brain.Owed.For("plant") != null;
        int Kept() => brain.Finds.All.Sum(f => have.Count(f.Id));
        async Task Start(bool? egg)
        {
            await WaitUntil(() => brain.PlantStage < 0 && _body.IdleOnGround && !_body.InScene && !stalk.InUse, 30);
            _win.Position = new Vector2I(300, GroundY);
            brain.DebugBeanstalk(egg);
            await WaitUntil(() => _body.Planting && brain.PlantStage == 3, 5);
        }

        // ---- up and down, with a treasure ----
        await Start(false);
        var before = Kept();
        Check(Owes() && _body.Climbing == "walk" && !_body.InScene && !stalk.InUse, $"beanstalk: she walks up to it, and may still be picked up ({_body.Climbing})");
        await WaitUntil(() => stalk.Up, 40);
        Check(stalk.Up && _body.InScene && brain.PlantStage == 4 && plot.Show.Plant == null, $"beanstalk: she touches it and it shoots up into the cloud, a scene from there ({_body.Climbing}, stage {brain.PlantStage})");
        Check(Math.Abs(_win.Position.X + BodySprite.WindowSize.X / 2 - stalk.Foot.X) > 60 && _win.Position.Y == GroundY, "beanstalk: she stands beside it and looks");
        await WaitUntil(() => _body.Climbing == "climb" && _win.Position.Y < GroundY - 100, 20);
        Check(_sprite.Current == "climb" && Math.Abs(_win.Position.X + BodySprite.WindowSize.X / 2 - stalk.Foot.X) < 24, $"beanstalk: she climbs it, on its middle ({_sprite.Current}, {_win.Position.X + BodySprite.WindowSize.X / 2 - stalk.Foot.X:0})");
        var was = _win.Position.Y;
        var held = _body.Grab();
        var bent = 0f;
        await WaitUntil(() => (bent = Math.Max(bent, Math.Abs(stalk.Bend))) > 3, 3);
        _body.LetGo();
        Check(!held && _body.Climbing == "climb" && bent > 3, $"beanstalk: pulled at she hangs on and the stalk sways ({held}, {bent:0.0})");
        await WaitUntil(() => _win.Position.Y < was - 60, 5);
        Check(_win.Position.Y < was - 60, "beanstalk: and she goes on up");
        var lowest = int.MaxValue;
        await WaitUntil(() => { lowest = Math.Min(lowest, _win.Position.Y); return _body.Climbing == "aloft"; }, 30);
        await WaitUntil(() => _sprite.OverCeiling, 3);
        Check(_body.Climbing == "aloft" && _sprite.OverCeiling && lowest >= Screen.Position.Y, $"beanstalk: she is gone in the cloud, her window never off the screen ({_body.Climbing}, {_sprite.OverCeiling}, {lowest})");
        Check(Kept() == before && Owes(), "beanstalk: nothing is hers yet up there");
        await WaitUntil(() => _body.Climbing == "slide", 30);
        Check(_sprite.Current == "climb_down", $"beanstalk: she slides down again ({_sprite.Current})");
        await WaitUntil(() => _body.Climbing == "show" && _sprite.FindShowing, 20);
        Check(_win.Position.Y == GroundY && !_sprite.OverCeiling && _sprite.Current.StartsWith("present") && _body.ShownThing() != null && _body.InScene, $"beanstalk: on the ground she holds it up ({_sprite.Current})");
        await WaitUntil(() => _body.IdleOnGround, 30);
        Check(Kept() == before + 1 && have.Count(spec.Egg) == 0 && !Owes() && brain.Drack.Purse >= spec.Pays.Least && brain.LastClimb == "treasure" && !_body.InScene, $"beanstalk: the treasure and the Drack are hers ({Kept() - before}, {brain.Drack.Purse}, {brain.LastClimb})");
        await WaitUntil(() => brain.PlantStage < 0 && !stalk.InUse, 20);
        Check(brain.PlantStage < 0 && !stalk.InUse && !plot.InUse && _sprite.Current == "idle", "beanstalk: it withers, and the ground is clear again");

        // ---- the egg, in other clothes ----
        _body.Wear("christmas", false);
        await Start(true);
        await WaitUntil(() => _body.Climbing == "climb", 40);
        await WaitUntil(() => _body.IdleOnGround, 60);
        Check(have.Count(spec.Egg) == 1 && brain.LastClimb == "egg", $"beanstalk: sometimes it is the golden egg ({brain.LastClimb})");
        _body.Wear("", false);

        // ---- picked up on the way there; hidden while she climbs; the grab let through ----
        await Start(true);
        Check(_body.Grab() && brain.PlantStage == 3 && Owes() && !stalk.InUse && plot.Show.Plant != null, "beanstalk: picked up on the way, it waits as it was");
        _body.LetGo();
        await WaitUntil(() => _body.IdleOnGround, 20);
        brain.DebugTend();
        await WaitUntil(() => _body.Climbing == "climb" && _win.Position.Y < GroundY - 150, 40);
        _body.Sleep();
        Check(have.Count(spec.Egg) == 2 && !Owes() && !_body.InScene && _body.Climbing == "" && brain.LastClimb == "cut", $"beanstalk: hidden while she climbs, it is hers all the same ({have.Count(spec.Egg)}, {brain.LastClimb})");
        _body.Wake();
        Check(_win.Position.Y == GroundY && !_sprite.OverCeiling, "beanstalk: and she is back on the ground");
        await Start(true);
        await WaitUntil(() => _body.Climbing == "aloft", 60);
        _body.GrabInScenes = true;
        var got = _body.Grab();
        _body.GrabInScenes = false;
        Check(got && have.Count(spec.Egg) == 3 && !_sprite.OverCeiling && _body.State == BodyController.BodyState.Carried, "beanstalk: with the settings tick she can be pulled out of the cloud, egg and all");
        _body.LetGo();
        await WaitUntil(() => _body.IdleOnGround && brain.PlantStage < 0 && !stalk.InUse, 30);
        Check(_body.IdleOnGround && _win.Position.Y == GroundY && brain.PlantStage < 0 && !stalk.InUse, "beanstalk: she falls down and all is as before");

        brain.QueueFree();
        plot.QueueFree();
        stalk.QueueFree();
        bubble.QueueFree();
        have.Clear();
        _body.PlantSpeed = 1f;
        _body.TaskbarBusy = null;
        _body.Monitors = () => _body.Screens();
    }
}
