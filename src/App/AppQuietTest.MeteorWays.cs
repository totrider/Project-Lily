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
    /// <summary>The ways meteors come in: from the upper edge, at every angle, from and onto another monitor; and how a tiberium one roots, opens and flings its spores.</summary>
    async Task TestMeteorWays()
    {
        var left = Screen;
        var right = new Rect2I(new Vector2I(Screen.End.X, Screen.Position.Y), Screen.Size);
        var tall = new Vector2I(0, 40);
        _body.Screens = () => new[] { left, right };
        _body.Monitors = () => new[] { new Rect2I(left.Position, left.Size + tall), new Rect2I(right.Position, right.Size + tall) };
        _body.UsableRect = () => _body.CentreX < left.End.X ? left : right;
        _body.TaskbarBusy = (_, _) => Array.Empty<(int, int)>();
        _body.SetWandering(false);
        var realPointer = _body.Pointer;
        _body.Pointer = () => Screen.Position + new Vector2I(5, 5);
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = new ContractState();
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0, Pace = 0.3f };
        AddChild(brain);
        var have = new Collection("user://meteorways_selftest_collection.json");
        have.Clear();
        brain.Collection = have;
        brain.Pantry = new Pantry("user://meteorways_selftest_pantry.json");
        brain.Skills = new Skills("user://meteorways_selftest_skills.json");
        brain.Drack = new Drack("user://meteorways_selftest_drack.json");
        T Window<T>(T w) where T : Lily.Platform.OverlayWindow { AddChild(w); w.Open(Screen.Position); return w; }
        var plot = Window(new PlantWindow());
        var roots = Window(new RootsWindow());
        var field = Window(new FieldWindow(roots));
        brain.UseField(field);
        brain.StartPlants(plot, "");
        _body.PlantOnWander = null;
        var rock = Window(new MeteorWindow());
        var sky = Window(new MeteorSky());
        brain.UseMeteors(rock, sky, "");
        _body.PlantSpeed = 4f;
        var art = BodySprite.ArtScale;

        // ---- where from, at what angle, where to ----
        _win.Position = new Vector2I(left.End.X - 700, GroundY);
        var angles = new HashSet<int>();
        var sides = new HashSet<int>();
        int across = 0, there = 0, high = 0, bad = 0, near = 0;
        const int throws = 60;
        for (var i = 0; i < throws; i++)
        {
            if (!brain.DebugMeteor("stone").StartsWith("look up")) { bad++; continue; }
            var (from, foot) = (sky.From, rock.Foot);
            angles.Add(sky.Angle);
            sides.Add(Math.Sign(foot.X - from.X));
            if (left.HasPoint((Vector2I)from) != left.HasPoint((Vector2I)foot - new Vector2I(0, 5))) across++;
            if (right.HasPoint((Vector2I)foot - new Vector2I(0, 5))) there++;
            if (from.Y < Screen.Position.Y + 45 * art) high++;
            var way = foot - new Vector2(0, MeteorSky.Lying * art) - from;
            if (Math.Abs(Mathf.RadToDeg(Mathf.Atan2(Math.Abs(way.X), way.Y)) - MeteorSky.Angles[sky.Angle]) > 1.5f) bad++;
            var her = new Vector2(_body.CentreX, GroundY + BodySprite.FeetY - 45 * art);
            if (Geometry2D.GetClosestPointToSegment(her, from, foot).DistanceTo(her) < 45 * art) near++;
            brain.SetMeteorsOn(false);
            brain.SetMeteorsOn(true);
            if (_body.Planting || brain.MeteorPhase != "") bad++;
        }
        Check(bad == 0 && angles.Count >= 4 && sides.Count == 2, $"meteor ways: {angles.Count} angles, from both sides, each drawn the way it flies ({bad} wrong)");
        Check(high > throws / 2 && near == 0, $"meteor ways: from the upper edge ({high} of {throws}), never through her ({near})");
        Check(across > 3 && there is > 8 and < 40, $"meteor ways: {across} cross from one monitor to the other, {there} come down on the other one");

        // ---- onto the other monitor: she only watches, then goes over and opens it ----
        await WaitUntil(() => _body.IdleOnGround && !_body.Planting, 20);
        have.Clear();
        _win.Position = new Vector2I(left.End.X - 700, GroundY);
        Check(brain.DebugMeteor("stone", true).StartsWith("look up") && right.HasPoint((Vector2I)rock.Foot - new Vector2I(0, 5)), "meteor ways: one onto the other monitor");
        await WaitUntil(() => sky.State == "fall", 10);
        Check(_body.Meteoring == "look", "meteor ways: that far away she does not duck");
        await WaitUntil(() => right.HasPoint(new Vector2I(_body.CentreX, right.End.Y - 5)), 40);
        Check(right.HasPoint(new Vector2I(_body.CentreX, right.End.Y - 5)) && brain.MeteorHere, "meteor ways: she goes over to it");
        await WaitUntil(() => brain.MeteorPhase == "cool" && _body.IdleOnGround, 30);
        await WaitUntil(() => brain.MeteorPhase == "", 60);
        Check(have.Count("meteorite") == 1 && brain.Owed.For("meteor") == null, $"meteor ways: and has what was in it (phase {brain.MeteorPhase}, {have.Count("meteorite")} kept, owed {brain.Owed.For("meteor") != null}, chopping {_body.Chopping}, busy {!_body.IdleOnGround}, she {_body.CentreX}, rock {rock.Foot.X})");

        // ---- a tiberium one: roots out of the stone, into the ground, then spores, and each of them grows ----
        _body.Screens = () => new[] { Screen };
        _body.Monitors = () => new[] { new Rect2I(Screen.Position, Screen.Size + tall) };
        await WaitUntil(() => _body.IdleOnGround && !_body.Planting, 20);
        _win.Position = new Vector2I(500, GroundY);
        Check(brain.DebugMeteor("tib").StartsWith("look up"), "meteor ways: a green one");
        await WaitUntil(() => rock.Rooting, 40);
        Check(rock is { Stage: 3, Rooting: true } && brain.PlantStage == 1 && field.Pods.Count == 1, "meteor ways: roots break out of the stone");
        await WaitUntil(() => field.Pods[0].Roots >= 2, 10);
        Check(field.Pods[0].Roots >= 2 && rock.Stage == 3, "meteor ways: they reach down into the taskbar before it opens");
        int seeds = 0, bits = 0;
        await WaitUntil(() =>
        {
            seeds = Math.Max(seeds, field.Pods.Count(p => p.Step == -1));
            bits = Math.Max(bits, field.Flying);
            return rock.Stage == 4 && seeds >= 2 && bits > 3 && rock.Rooted > 0.9f;
        }, 6);
        Check(rock.Stage == 4 && rock.Rooted > 0.9f && seeds >= 2 && bits > 3, $"meteor ways: it breaks open and flings out spores (stage {rock.Stage}, rooted {rock.Rooted:0.00}, {seeds} on their way, {bits} in the air)");
        await WaitUntil(() => field.Pods.Count >= 5, 20);
        Check(field.Pods.Count >= 5 && brain.PlantStage == 1, "meteor ways: a second handful");
        await WaitUntil(() => !rock.InUse, 20);
        Check(!rock.InUse && brain.MeteorPhase == "", "meteor ways: the shell has fallen apart round what grew in it");
        Check(field.Pods[0].Creeps && field.Pods.Skip(1).All(p => !p.Creeps), "meteor ways: its roots stay behind, as those of the middle one");
        await WaitUntil(() => brain.PlantStage == 3, 40);
        Check(brain.PlantStage == 3 && field.Pods.All(p => p.Gone || p.Grown), "meteor ways: all of it is full grown");
        for (var i = 0; i < 20 && brain.PlantStage == 3; i++) brain.DebugShatter();
        Check(brain.Owed.For("plant") == null, "meteor ways: and pays");

        brain.QueueFree();
        foreach (var w in new Node[] { plot, field, roots, rock, sky, bubble }) w.QueueFree();
        have.Clear();
        _body.PlantSpeed = 1f;
        _body.UsableRect = () => Screen;
        _body.Screens = () => new[] { Screen };
        _body.Pointer = realPointer;
        _body.TaskbarBusy = null;
        _body.Monitors = () => _body.Screens();
    }
}
