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
    /// <summary>The rootlings: plucked one by one, at her heels, sent off, home with their loads; what they bring is gathered or clicked, and hers whatever happens.</summary>
    async Task TestRootlings()
    {
        var monitor = new Rect2I(Screen.Position, Screen.Size + new Vector2I(0, 40));
        _body.Monitors = () => new[] { monitor };
        _body.TaskbarBusy = (_, _) => Array.Empty<(int, int)>();
        _body.SetWandering(false);
        var realPointer = _body.Pointer;
        var pointer = new Vector2I(Screen.Position.X + 5, Screen.Position.Y + 5);
        _body.Pointer = () => pointer;
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = new ContractState();
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0, Pace = 0.3f };
        AddChild(brain);
        var have = new Collection("user://rootlings_selftest_collection.json");
        have.Clear();
        brain.Collection = have;
        brain.Pantry = new Pantry("user://rootlings_selftest_pantry.json");
        brain.Skills = new Skills("user://rootlings_selftest_skills.json");
        brain.Drack = new Drack("user://rootlings_selftest_drack.json");
        var plot = new PlantWindow();
        AddChild(plot);
        plot.Open(Screen.Position);
        var crew = new CrewWindow();
        AddChild(crew);
        crew.Open(Screen.Position);
        Check(!brain.DebugPlantDice().Contains("rootlings") && brain.DebugCrew(true).StartsWith("no "), "rootlings: without its window it stays away");
        brain.UseCrew(crew);
        brain.StartPlants(plot, "");
        _body.PlantOnWander = null;
        _body.PlantSpeed = 4f;

        var spec = brain.PlantData.Crops.First(c => c.Id == "rootlings").Crew!;
        Check(spec is { Gifts.Length: > 0 } && crew.Loaded && Enumerable.Range(0, 5).All(i => BodySprite.Part($"plant_rootlings_{i:00}.png") != null) && !_sprite.HasAnimation("rootkin_coin"), "rootlings: their pictures are there");
        foreach (var moment in new[] { "crew_pluck", "crew_whistle", "crew_march", "crew_send", "crew_bye" })
            Check(brain.DebugFace(moment) is { Length: > 0 } && _sprite.FaceName is { Length: > 0 }, $"rootlings: a face for {moment}");
        _body.ShowFace(null);
        Check(Enumerable.Range(0, 30).Any(_ => brain.DebugPlantDice().Contains("rootlings")), "rootlings: they come up by themselves");

        int Kept() => brain.Finds.All.Sum(f => have.Count(f.Id));
        bool Owes() => brain.Owed.For("plant") is { } p && (p.Copper > 0 || p.Finds.Length > 0);
        int Planted() => crew.Crew.Count(k => k.Doing == CrewWindow.Doing.Planted);
        bool AllHers(int had) => Kept() == had + 2 && brain.Drack.Purse >= spec.Pays.Least && !Owes();
        var before = 0;
        async Task Start(int x)
        {
            await WaitUntil(() => brain.PlantStage < 0 && _body.IdleOnGround, 30);
            brain.Drack.Empty();
            _win.Position = new Vector2I(x, GroundY);
            brain.DebugCrew(false);
            before = Kept();
        }

        // ---- all of it, as it should go ----
        await Start(500);
        Check(brain.CrewPhase == "ground" && Planted() == 5 && Owes() && brain.Owed.For("plant")!.Finds.Length == 2 && plot.Show.Plant == BodySprite.Part("plant_rootlings_04.png"), "rootlings: five sprigs, and what they will bring is settled");
        Check(crew.MousePassthrough, "rootlings: in the ground they take no clicks");
        brain.DebugTend();
        await WaitUntil(() => Planted() is > 0 and < 5, 20);
        Check(_body.Gathering && crew.Crew.Any(k => k.Doing == CrewWindow.Doing.Air) && crew.Crew.Count(k => k.Out) < 5, "rootlings: out they pop, one after the other");
        await WaitUntil(() => Planted() == 0, 20);
        Check(brain.CrewPhase == "follow" && !crew.MousePassthrough, "rootlings: all five are out, and can be clicked");
        await WaitUntil(() => _body.Leading == "march", 20);
        var start = _body.CentreX;
        var farthest = 0f;
        await WaitUntil(() => { farthest = Math.Max(farthest, Math.Abs(_body.CentreX - start)); return _body.Leading == "wait"; }, 40);
        var span = crew.Crew.Max(k => Math.Abs(k.X - _body.CentreX)) / BodySprite.ArtScale;
        Check(farthest > 60 * BodySprite.ArtScale && span < 130, $"rootlings: she leads and they follow ({farthest / BodySprite.ArtScale:0} far, the last {span:0} behind)");
        Check(brain.CrewPhase == "fetch" && crew.Hauls.Count == 2 && crew.Hauls.Select(h => h.Crew.Length).OrderBy(n => n).SequenceEqual(new[] { 2, 3 }), "rootlings: sent off, a party of three and one of two");
        await WaitUntil(() => crew.Crew.Any(k => k.Doing == CrewWindow.Doing.Carry), 20);
        Check(crew.Loads.Count > 0 && crew.Loads.All(l => !l.Lies && l.Up > 15), "rootlings: over their heads they carry it home");
        var (least, most, highest) = (0f, 0f, 0f);
        void Look() { foreach (var k in crew.Crew.Where(k => k.Doing == CrewWindow.Doing.Carry)) (least, most) = (Math.Min(least, k.Bend), Math.Max(most, k.Bend)); }
        await WaitUntil(() => { Look(); return crew.Loads.Any(l => l.Tossed); }, 40);
        Check(_body.Catching == "reach" && _sprite.Current.StartsWith("present") && !crew.Loads.Any(l => l.Here), $"rootlings: home, they toss it to her and up go her arms ({_body.Catching}, {_sprite.Current})");
        Check(most - least > 1.5f && most < 4.5f && least > -4.5f, $"rootlings: their stalks swing as they go ({least:0.0} to {most:0.0})");
        await WaitUntil(() => { foreach (var l in crew.Loads.Where(l => l.Tossed)) highest = Math.Max(highest, l.Up); return _body.Catching == "show"; }, 10);
        Check(_sprite.FindShowing && _body.ShownThing() != null && highest * BodySprite.ArtScale > BodySprite.Headroom - 20 && Kept() == before + 1, $"rootlings: she has it over her head and it is hers ({highest:0} up, {Kept() - before} kept)");
        await WaitUntil(() => _body.Catching == "", 40);
        Check(!_sprite.FindShowing && _body.ShownThing() == null && _body.Leading == "wait", "rootlings: into her pouch, and she waits for the rest");
        await WaitUntil(() => Kept() == before + 2, 40);
        Check(Kept() == before + 2 && !crew.Loads.Any(l => l.Here) && crew.Crew.All(k => k.Tip >= 1), "rootlings: the second one she catches too, and their leaves have become buds");
        await WaitUntil(() => crew.Hauls.Any(h => h.Crew.Length == 5), 20);
        Check(crew.Hauls.Any(h => h.Crew.Length == 5 && h.Load.Find == "") && brain.PlantStage == 3, "rootlings: all five go for the big coin");
        await WaitUntil(() => brain.PlantStage == 4, 60);
        Check(brain.PlantStage == 4 && AllHers(before), $"rootlings: she takes everything they brought ({Kept() - before} finds, {brain.Drack.Purse})");
        await WaitUntil(() => crew.Crew.All(k => k.Doing == CrewWindow.Doing.Gone), 20);
        Check(crew.Crew.All(k => k.Doing == CrewWindow.Doing.Gone && k.Tip == 2), "rootlings: in flower they dig themselves in again");
        await WaitUntil(() => brain.PlantStage < 0, 20);
        Check(!plot.InUse && !crew.InUse, "rootlings: the ground is clear again");

        // ---- left in the ground: leaf, bud, flower ----
        await Start(500);
        Check(crew.Crew.All(k => k.Tip == 0) && spec.Ripen > 0, "rootlings: they start with a leaf");
        crew.Ripen = 0.5f;
        await WaitUntil(() => crew.Crew.Any(k => k.Tip == 1), 10);
        Check(crew.Crew.Any(k => k.Tip == 1) && Planted() == 5, "rootlings: left in the ground, a leaf becomes a bud");
        await WaitUntil(() => crew.Crew.All(k => k.Tip == 2), 10);
        Check(crew.Crew.All(k => k.Tip == 2) && Planted() == 5, "rootlings: and the buds become flowers");
        _body.Sleep();
        brain.SyncPlants();
        Check(brain.PlantStage == 3 && Owes(), "rootlings: hidden before she has plucked one, they wait");
        _body.Wake();
        await WaitUntil(() => _body.IdleOnGround, 30);
        brain.DebugTend();
        await WaitUntil(() => brain.PlantStage == 4, 120);
        Check(AllHers(before) && crew.Crew.All(k => k.Tip == 2), "rootlings: plucked in flower, they bring it all the same");
        await WaitUntil(() => brain.PlantStage < 0, 30);

        // ---- picked up among them: the rest wait; at her heels they wait too; after they are sent they manage alone; the user clicks what they bring ----
        await Start(500);
        brain.DebugTend();
        await WaitUntil(() => Planted() is > 0 and < 5, 20);
        var left = Planted();
        Check(_body.Grab() && Planted() == left && brain.CrewPhase == "ground" && Owes(), "rootlings: picked up in between, the others stay in the ground");
        _body.LetGo();
        await WaitUntil(() => _body.IdleOnGround, 20);
        brain.DebugTend();
        await WaitUntil(() => _body.Leading == "whistle", 40);
        Check(_body.Grab() && _body.Leading == "" && brain.CrewPhase == "follow", "rootlings: picked up as she whistles, they wait for her");
        _body.LetGo();
        await WaitUntil(() => _body.IdleOnGround && crew.Crew.All(k => k.Doing == CrewWindow.Doing.Stand), 20);
        var one = crew.Crew[2];
        crew.Click(new Vector2(one.X, GroundY + BodySprite.FeetY - 20 * BodySprite.ArtScale));
        Check(one.Doing == CrewWindow.Doing.Air, "rootlings: one that is clicked jumps");
        brain.DebugTend();
        await WaitUntil(() => _body.Leading == "wait", 60);
        Check(_body.Grab() && crew.Hauls.Count == 2, "rootlings: picked up after they are sent, they go on");
        await WaitUntil(() => crew.Loads.Count(l => l.Here) == 3, 60);
        foreach (var load in crew.Loads.ToList()) crew.Click(new Vector2(load.X, GroundY + BodySprite.FeetY - 8 * BodySprite.ArtScale));
        Check(brain.PlantStage == 4 && AllHers(before), $"rootlings: everything clicked, all of it hers ({Kept() - before}, {brain.Drack.Purse})");
        _body.LetGo();

        // ---- picked up while something is on its way to her: it lands on the ground, nothing is lost ----
        await WaitUntil(() => brain.PlantStage < 0, 30);
        await Start(500);
        brain.DebugTend();
        await WaitUntil(() => crew.Loads.Any(l => l.Tossed) && _body.Catching == "reach", 120);
        Check(_body.Grab() && _body.Catching == "" && !crew.Loads.Any(l => l.Tossed) && crew.Loads.Any(l => l.Lies) && Kept() == before, "rootlings: picked up as it flies, it comes down on the ground");
        _body.LetGo();
        await WaitUntil(() => _body.IdleOnGround && crew.Loads.Count(l => l.Here) == 3, 60);
        brain.DebugTend();
        await WaitUntil(() => brain.PlantStage == 4, 60);
        Check(AllHers(before) && !_sprite.FindShowing, $"rootlings: and she picks it up herself ({Kept() - before}, {brain.Drack.Purse})");
        await WaitUntil(() => brain.PlantStage < 0, 30);

        // ---- picked up while she shows it: it was hers already ----
        await Start(500);
        brain.DebugTend();
        await WaitUntil(() => _body.Catching == "show", 120);
        Check(Kept() == before + 1 && _body.Grab() && _body.Catching == "" && !_sprite.FindShowing && _body.ShownThing() == null && Kept() == before + 1, "rootlings: picked up with it over her head, it is in her pouch");
        _body.LetGo();
        await WaitUntil(() => _body.IdleOnGround && crew.Hauls.Count == 0 && crew.Loads.Count(l => l.Here) == 2, 60);
        brain.DebugTend();
        await WaitUntil(() => brain.PlantStage == 4, 60);
        Check(AllHers(before), $"rootlings: the rest of it as well ({Kept() - before}, {brain.Drack.Purse})");
        await WaitUntil(() => brain.PlantStage < 0, 30);

        // ---- hidden: all of it at once ----
        await Start(500);
        brain.DebugTend();
        await WaitUntil(() => crew.Crew.Any(k => k.Doing == CrewWindow.Doing.Carry), 90);
        _body.Sleep();
        brain.SyncPlants();
        Check(brain.PlantStage == 4 && !crew.InUse && AllHers(before), "rootlings: hidden while they carry, all of it is hers at once");
        _body.Wake();
        await WaitUntil(() => _body.IdleOnGround && brain.PlantStage < 0, 30);

        // ---- nobody comes for them ----
        await Start(500);
        foreach (var kin in crew.Crew.ToList()) crew.Pluck(kin);
        Check(Planted() == 0 && _body.IdleOnGround, "rootlings: out, and she has not come");
        brain.DebugTend();
        await WaitUntil(() => brain.PlantStage == 4, 120);
        Check(AllHers(before), "rootlings: she still leads them, and gets it all");
        await WaitUntil(() => brain.PlantStage < 0, 30);

        brain.QueueFree();
        plot.QueueFree();
        crew.QueueFree();
        bubble.QueueFree();
        have.Clear();
        _body.PlantSpeed = 1f;
        _body.Pointer = realPointer;
        _body.TaskbarBusy = null;
        _body.Monitors = () => _body.Screens();
    }
}
