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
    /// <summary>The dancing flower: it sways by itself, she dances with it or plays for it, a share a verse; called away she comes back for the rest.</summary>
    async Task TestGroove()
    {
        var monitor = new Rect2I(Screen.Position, Screen.Size + new Vector2I(0, 40));
        _body.Monitors = () => new[] { monitor };
        _body.TaskbarBusy = (_, _) => Array.Empty<(int, int)>();
        _body.SetWandering(false);
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://groove_selftest_contract.json");
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0, GroovePlayChance = 0 };
        AddChild(brain);
        var have = new Collection("user://groove_selftest_collection.json");
        have.Clear();
        brain.Collection = have;
        brain.Pantry = new Pantry("user://groove_selftest_pantry.json");
        brain.Skills = new Skills("user://groove_selftest_skills.json");
        brain.Drack = new Drack("user://groove_selftest_drack.json");
        brain.Drack.Empty();
        var plot = new PlantWindow();
        AddChild(plot);
        plot.Open(Screen.Position);
        brain.StartPlants(plot, "");
        _body.PlantOnWander = null;
        (_body.PlantSpeed, _body.WieldSpeed) = (3f, 2.5f);

        var crop = brain.PlantData.Crops.First(c => c.Id == "dancing_flower");
        var spec = crop.Groove!;
        Check(crop is { Event: true, Chance: > 0 } && spec.Verses > 1 && Enumerable.Range(0, 5).All(i => BodySprite.Part($"plant_dancing_flower_{i:00}.png") != null)
            && Enumerable.Range(0, 18).All(i => BodySprite.Part($"groove_{i:00}.png") != null) && Enumerable.Range(0, 4).All(i => BodySprite.Part($"groove_note_{i:00}.png") != null)
            && !_sprite.HasAnimation("groove") && _sprite.FrameCount("dance") == 8 && _sprite.FrameCount("danceup") == 8, "groove: its pictures and her dance are there");
        Check(brain.DebugFace("groove_done") is { Length: > 0 } && _sprite.FaceName is { Length: > 0 }, "groove: a face for when it is over");
        _body.ShowFace(null);
        Check(Enumerable.Range(0, 30).Count(_ => brain.DebugPlantDice().Contains("dancing_flower")) > 0, "groove: it comes up by itself");

        bool Owes() => brain.Owed.For("plant") is { Copper: > 0 };
        async Task Start()
        {
            await WaitUntil(() => brain.PlantStage < 0 && _body.IdleOnGround, 30);
            brain.Drack.Empty();
            _win.Position = new Vector2I(300, GroundY);
            brain.DebugGroove("");
        }

        // ---- alone ----
        await Start();
        var looks = new HashSet<Texture2D>();
        var notes = 0;
        await WaitUntil(() => { if (plot.Show.Plant is { } p) looks.Add(p); notes = Math.Max(notes, plot.Show.Notes.Count); return looks.Count >= 5 && notes > 0; }, 15);
        Check(looks.Count >= 5 && notes > 0 && Owes() && brain.PlantStage == 3, $"groove: it sways to its own beat and notes rise ({looks.Count} pictures, {notes} notes)");

        // ---- she dances ----
        brain.DebugTend();
        Check(_body.Dancing == "walk" && _body.Planting, $"groove: she goes over ({_body.Dancing})");
        await WaitUntil(() => _body.Dancing == "dance", 20);
        var steps = new HashSet<int>();
        var together = 0;
        await WaitUntil(() =>
        {
            steps.Add(_body.DanceStep);
            if (_body.DanceStep is >= 0 and var s && plot.Show.Plant == BodySprite.Part($"groove_{s:00}.png")) together++;
            return brain.GrooveVerses >= 1;
        }, 20);
        var first = brain.Drack.Purse;
        Check(brain.GrooveVerses == 1 && first > 0 && Owes() && together > 0 && steps.Count >= 4 && !_body.InScene, $"groove: they dance in step, and the first verse pays ({steps.Count} poses, {together} together, {first})");
        await WaitUntil(() => _sprite.PlayingRaw == "danceup", 10);
        Check(_sprite.PlayingRaw == "danceup" && !_sprite.HaloShowing, "groove: arms up for the second");

        // ---- picked up in the middle: the rest waits ----
        Check(_body.Grab() && _body.Dancing == "" && brain.PlantStage == 3 && Owes(), "groove: she can be picked up at any time, and the flower waits");
        _body.LetGo();
        await WaitUntil(() => _body.IdleOnGround, 20);
        var had = brain.GrooveVerses;
        brain.DebugTend();
        await WaitUntil(() => _body.Dancing == "bow", 40);
        Check(had >= 1 && brain.GrooveVerses == spec.Verses && !Owes() && brain.PlantStage == 4 && brain.Drack.Purse >= spec.Pays.Least, $"groove: she comes back for the verses that are left, and has all of it ({had}, {brain.GrooveVerses}, {brain.Drack.Purse})");
        await WaitUntil(() => plot.Show.Plant == BodySprite.Part("groove_17.png"), 5);
        Check(plot.Show.Plant == BodySprite.Part("groove_17.png"), "groove: it takes a bow");
        await WaitUntil(() => plot.Show.Plant == BodySprite.Part("plant_dancing_flower_04.png"), 10);
        Check(plot.Show.Plant == BodySprite.Part("plant_dancing_flower_04.png"), "groove: and is danced out");
        await WaitUntil(() => brain.PlantStage < 0, 20);
        Check(brain.PlantStage < 0 && !plot.InUse && plot.Show.Notes.Count == 0 && _sprite.Current == "idle" && _win.Position.Y == GroundY && _body.Dancing == "", "groove: the ground is clear again");

        // ---- she plays for it, on each of her instruments ----
        brain.GroovePlayChance = 1;
        var instruments = brain.Finds.All.Where(f => f.Made && _body.WieldClass(f.Id) == "play").Select(f => f.Id).ToList();
        Check(instruments.Count >= 10, $"groove: there are instruments ({instruments.Count})");
        foreach (var id in new[] { "w_ocarina", "w_harp", "w_metal_guitar" })
        {
            await Start();
            have.Clear();
            have.Add(id);
            brain.DebugTend();
            await WaitUntil(() => _body.Dancing == "play", 20);
            var seen = _body.Dancing == "play" && _body.Wielding;
            await WaitUntil(() => brain.PlantStage == 4, 60);
            Check(seen && brain.GrooveInstrument?.Id == id && brain.GrooveVerses == spec.Verses && !Owes() && brain.Drack.Purse >= spec.Pays.Least, $"groove: she plays the {id} for it ({brain.GrooveVerses} verses, {brain.Drack.Purse})");
            await WaitUntil(() => _body.Dancing == "" && _body.IdleOnGround, 30);
        }

        // ---- hidden while she plays ----
        await Start();
        brain.DebugTend();
        await WaitUntil(() => brain.GrooveVerses == 1, 60);
        _body.Sleep();
        Check(_body.Dancing == "" && !_body.Wielding && brain.PlantStage == 3 && Owes() && brain.GrooveVerses == 1, $"groove: hidden in the middle of it, the rest is kept ({brain.GrooveVerses})");
        _body.Wake();
        await WaitUntil(() => _body.IdleOnGround, 20);
        brain.GroovePlayChance = 0;
        brain.DebugTend();
        await WaitUntil(() => brain.PlantStage == 4, 60);
        Check(brain.GrooveVerses == spec.Verses && !Owes(), "groove: and danced to the end afterwards");
        await WaitUntil(() => brain.PlantStage < 0 && _body.IdleOnGround, 30);

        brain.QueueFree();
        plot.QueueFree();
        bubble.QueueFree();
        have.Clear();
        (_body.PlantSpeed, _body.WieldSpeed) = (1f, 1f);
        _body.TaskbarBusy = null;
        _body.Monitors = () => _body.Screens();
    }
}
