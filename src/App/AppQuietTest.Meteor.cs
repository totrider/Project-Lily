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
    /// <summary>Meteors: the light, the fall, the strike, too hot, cracked open and shown; clicked open; a field seeded; hers whatever happens; the pointer is knocked only where it may be.</summary>
    async Task TestMeteor()
    {
        var monitor = new Rect2I(Screen.Position, Screen.Size + new Vector2I(0, 40));
        _body.Monitors = () => new[] { monitor };
        IReadOnlyList<(int From, int To)> taken = Array.Empty<(int, int)>();
        _body.TaskbarBusy = (_, _) => taken;
        _body.SetWandering(false);
        var realPointer = _body.Pointer;
        var away = new Vector2I(Screen.Position.X + 5, Screen.Position.Y + 5);
        var pointer = away;
        _body.Pointer = () => pointer;
        var rest = _desk.Cursor;
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = new ContractState();
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0, Pace = 0.3f };
        AddChild(brain);
        var have = new Collection("user://meteor_selftest_collection.json");
        have.Clear();
        brain.Collection = have;
        brain.Pantry = new Pantry("user://meteor_selftest_pantry.json");
        brain.Skills = new Skills("user://meteor_selftest_skills.json");
        brain.Drack = new Drack("user://meteor_selftest_drack.json");
        T Window<T>(T w) where T : Lily.Platform.OverlayWindow { AddChild(w); w.Open(Screen.Position); return w; }
        var plot = Window(new PlantWindow());
        var roots = Window(new RootsWindow());
        var field = Window(new FieldWindow(roots));
        brain.UseField(field);
        brain.StartPlants(plot, "");
        _body.PlantOnWander = null;
        Check(brain.DebugMeteor("stone").StartsWith("no "), "meteor: without its windows none comes");
        var rock = Window(new MeteorWindow());
        var sky = Window(new MeteorSky());
        brain.UseMeteors(rock, sky, "");
        _body.PlantSpeed = 4f;

        // ---- data, pictures, dice ----
        var data = brain.MeteorData;
        Check(data.Kinds.Count == 5 && data.Kinds.All(k => rock.Has(k.Id) && sky.Has(k.Id)) && !_sprite.HasAnimation("meteor_rockstone"), "meteor: all its pictures are there");
        Check(data.Kinds.All(k => k.Finds.All(id => brain.Finds.ById(id) != null && BodySprite.FindPicture(id) != null) && (k.Crop.Length > 0 ? brain.PlantData.Crops.Any(c => c.Id == k.Crop && c.Field != null) : k.Strikes > 0 && k.Pays.Least > 0)), "meteor: what they bring exists");
        Check(new[] { "see", "land", "hot", "crack", "back", "seed", "click", "caught", "done" }.All(m => data.Lines.GetValueOrDefault(m) is { Length: >= 2 }), "meteor: a line for everything");
        foreach (var moment in new[] { "meteor_see", "meteor_fall", "meteor_land", "meteor_hot", "meteor_seed" })
            Check(brain.DebugFace(moment) is { Length: > 0 } && _sprite.FaceName is { Length: > 0 }, $"meteor: a face for {moment}");
        _body.ShowFace(null);
        brain.MeteorHour = () => 12;
        var day = brain.DebugMeteorDice();
        brain.MeteorHour = () => 23;
        var night = brain.DebugMeteorDice();
        Check(day.Contains("stone") && day.Contains("tib") && !day.Contains("star") && night.Contains("star"), $"meteor: stars only fall at night ({night})");

        // the meteorite comes with a meteor and in no other way of finding things; saving up for something of it makes its meteor likelier
        var fromSky = brain.Finds.ById("meteorite")!;
        var toss = new RandomNumberGenerator { Seed = 5 };
        Check(fromSky.Sky && !fromSky.Made && Enumerable.Range(0, 3000).All(_ => brain.Finds.Pick(toss.Randf, category: "ore", rarity: fromSky.Rarity, favours: new[] { "meteorite" })!.Id != "meteorite"), "meteor: a meteorite is never dug up");
        int Stones() => Enumerable.Range(0, 20).Sum(_ => System.Text.RegularExpressions.Regex.Match(brain.DebugMeteorDice(), @"(\d+) stone") is { Success: true } m ? int.Parse(m.Groups[1].Value) : 0);
        have.Clear();
        var usual = Stones();
        have.SetSaved("w_egyptian_dagger", true);
        var saving = Stones();
        Check(saving > usual * 1.15 && Enumerable.Range(0, 200).All(_ => brain.Finds.Wanted(fromSky.Rarity, have, toss.Randf)?.Id != "meteorite"), $"meteor: saving up for star iron brings more of them, not from the ground ({usual} then {saving} of 2000)");
        have.SetSaved("w_egyptian_dagger", false);
        Check(brain.Finds.Line(fromSky, 1, toss.Randf).Contains(fromSky.Trivia[0]) && fromSky.Found!.Any(f => brain.Finds.Line(fromSky, 1, () => 0).Contains(f.Replace("{a}", "a").Replace("{name}", "meteorite"))), "meteor: with words of its own for the first");

        bool Owes() => brain.Owed.For("meteor") != null;
        var art = BodySprite.ArtScale;
        async Task Come(string kind, int x = 600)
        {
            _body.LetGo();
            await WaitUntil(() => _body.IdleOnGround && !_body.Planting && brain.MeteorPhase == "" && brain.PlantStage < 0, 40);
            brain.Drack.Empty();
            have.Clear();
            pointer = away;
            _win.Position = new Vector2I(x, GroundY);
            var said = brain.DebugMeteor(kind);
            Check(said.StartsWith("look up"), $"meteor: a {kind} comes ({said})");
        }
        async Task ClickAll()
        {
            for (var i = 0; i < 12 && brain.MeteorPhase == "cool"; i++) rock.Click(rock.Foot - new Vector2(0, 20 * art));
            await WaitUntil(() => rock.Lying.Count > 0 && rock.Lying.All(l => l.Lies), 10);
            foreach (var loot in rock.Lying.ToList()) rock.Click(rock.Place(loot));
        }

        // ---- all of it, as it should go ----
        await Come("stone");
        var pays = data.Kinds.First(k => k.Id == "stone").Pays;
        Check(sky.State == "sign" && rock.State == "mark" && _body.Meteoring == "look" && !_body.InScene && _sprite.FaceName == "look_u" && brain.MeteorPhase == "coming", "meteor: a light in the sky, and she looks up");
        Check(brain.Owed.For("meteor") is { } owed && owed.Finds.SequenceEqual(new[] { "meteorite" }) && owed.Copper >= pays.Least && owed.Copper <= pays.Most, "meteor: what it brings is settled");
        Check(Screen.HasPoint((Vector2I)sky.At) && sky.At.Y < Screen.Position.Y + Screen.Size.Y / 2 && Math.Abs(rock.Foot.X - _body.CentreX) >= 95 * art, "meteor: from high up, and not onto her");
        Check(brain.DebugMeteor("stone") == "there is one already" && brain.DebugSprout().StartsWith("no room"), "meteor: one thing at a time");
        await WaitUntil(() => sky.State == "fall", 10);
        Check(_body.Meteoring == "duck", "meteor: it falls, she ducks");
        await WaitUntil(() => sky.State == "blast", 10);
        Check(brain.MeteorPhase == "hot" && rock.State == "rock" && rock.Heat > 0.9f && _body.Meteoring == "rocked" && _desk.Cursor == rest, "meteor: it strikes");
        rock.Click(rock.Foot - new Vector2(0, 20 * art));
        Check(rock.Stage == 0 && rock.MousePassthrough, "meteor: too hot to be clicked");
        await WaitUntil(() => _body.Meteoring == "back", 20);
        Check(_body.Meteoring == "back" && _sprite.FaceName == "flinch" && Math.Abs(rock.Foot.X - _body.CentreX) < 60 * art, "meteor: she touches it: ow");
        await WaitUntil(() => _body.Meteoring == "", 10);
        Check(_body.WindowPosition.Y == GroundY && _sprite.Squash == Vector2.One, "meteor: and stands again");
        await WaitUntil(() => !sky.InUse, 10);
        Check(!sky.InUse, "meteor: the smoke clears");
        await WaitUntil(() => brain.MeteorPhase == "cool", 20);
        Check(rock.Heat <= 0 && !rock.MousePassthrough, "meteor: it has cooled, and can be clicked");
        await WaitUntil(() => _body.Chopping, 10);
        Check(_body.Chopping, "meteor: she gets to work by herself");
        await WaitUntil(() => rock.Stage is > 0 and < 4, 30);
        Check(rock.Stage is > 0 and < 4 && brain.Drack.Purse > 0, "meteor: it cracks, and pays with every blow");
        await WaitUntil(() => brain.MeteorPhase == "open", 30);
        Check(rock.Stage == 4 && rock.Lying.Count == 1, "meteor: open, and something hops out");
        await WaitUntil(() => _body.Catching == "show", 40);
        Check(_body.Catching == "show" && _body.ShownThing() != null && have.Count("meteorite") == 1 && !Owes(), "meteor: she holds it over her head, and it is hers");
        await WaitUntil(() => _body.Meteoring == "" && _body.Catching == "", 20);
        Check(brain.Drack.Purse >= pays.Least && !_body.Planting, $"meteor: all of it paid ({brain.Drack.Purse})");
        await WaitUntil(() => brain.MeteorPhase == "" && !rock.InUse, 20);
        Check(!rock.InUse, "meteor: the ground is clear again");

        // ---- picked up while it is coming: it lands without her, waits, and the user clicks it open; the pointer is left alone unsigned ----
        await Come("geode");
        Check(_body.Grab() && _body.Meteoring == "" && brain.MeteorPhase == "coming", "meteor: picked up while it is coming, it comes all the same");
        pointer = (Vector2I)rock.Foot - new Vector2I(20, 30);
        await WaitUntil(() => brain.MeteorPhase == "hot", 20);
        Check(_desk.Cursor == rest, "meteor: without a contract the pointer is left alone, right beside it");
        await WaitUntil(() => brain.MeteorPhase == "cool", 20);
        await ClickAll();
        Check(brain.MeteorPhase == "done" && brain.Finds.All.Where(f => f.Category == "gem").Sum(f => have.Count(f.Id)) == 2 && brain.Drack.Purse >= 60 && !Owes(), $"meteor: clicked open with her in the air: two gems and {brain.Drack.Purse}");

        // ---- called away in the middle of the work, and with the find in the air: she comes back for it ----
        await Come("star");
        await WaitUntil(() => _body.Chopping && rock.Stage > 0, 40);
        Check(_body.Grab() && brain.MeteorPhase == "cool" && Owes(), "meteor: picked up at work, the rock waits");
        _body.LetGo();
        await WaitUntil(() => _body.IdleOnGround, 20);
        Check(_body.MeteorOnWander!(), "meteor: on a pause she goes on");
        await WaitUntil(() => _body.Catching == "reach" || brain.MeteorPhase == "done", 60);
        var inAir = _body.Catching == "reach";
        _body.Grab();
        Check(inAir && brain.MeteorPhase == "open" && Owes() && have.Count("star_shard") == 0 && rock.Lying.All(l => l.To == null) && _body.ShownThing() == null, "meteor: picked up with it in the air, it drops back");
        _body.LetGo();
        await WaitUntil(() => _body.IdleOnGround, 20);
        Check(_body.MeteorOnWander!(), "meteor: she comes back for it");
        await WaitUntil(() => brain.MeteorPhase is "done" or "", 40);
        Check(have.Count("star_shard") == 1 && !Owes(), "meteor: and has it");

        // ---- a tiberium one: it hatches by itself and is a field from then on ----
        foreach (var (kind, crop) in new[] { ("tib", "tiberium"), ("blue", "tiberium_blue") })
        {
            await Come(kind);
            var spot = rock.Foot;
            var promise = brain.Owed.For("meteor")!;
            await WaitUntil(() => brain.MeteorPhase == "hatching", 40);
            await WaitUntil(() => brain.PlantStage > 0, 20);
            Check(brain.Crop == crop && brain.PlantFoot == spot && field.InUse && !Owes() && brain.Owed.For("plant") is { } moved && moved.Copper == promise.Copper && brain.Drack.Purse == 0,
                $"meteor: {kind} seeds a field where it lies, with all it owes");
            Check(field.Pods.Count == 1 && rock.Rooting, $"meteor: {kind} takes root before it grows");
            brain.DebugGrowField();
            Check(brain.PlantStage == 3 && brain.Standing.Any(), "meteor: the field grows as any other");
            for (var i = 0; i < 20 && brain.PlantStage == 3; i++) brain.DebugShatter();
            Check(brain.Drack.Purse >= promise.Copper, "meteor: and pays as any other");
        }

        // ---- hidden, full-screen, covered: hers at once ----
        await Come("stone");
        _body.Sleep();
        brain.SyncMeteor();
        Check(!Owes() && have.Count("meteorite") == 1 && brain.Drack.Purse >= pays.Least && !rock.InUse && !sky.InUse && brain.MeteorPhase == "", "meteor: hidden while it is coming, all of it is hers");
        _body.Wake();
        await Come("tib");
        await WaitUntil(() => brain.MeteorPhase == "hot", 20);
        _body.Sleep();
        brain.SyncMeteor();
        Check(!Owes() && brain.Drack.Purse >= 250 && brain.PlantStage < 0 && !rock.InUse, "meteor: the same with a tiberium one, and no field");
        _body.Wake();
        await Come("stone");
        await WaitUntil(() => brain.MeteorPhase == "hot", 20);
        _body.Grab();
        taken = new[] { ((int)rock.Foot.X - 30, (int)rock.Foot.X + 30) };
        brain.SyncMeteor();
        Check(!rock.Out && Owes(), "meteor: a button in its place: it is out of sight, and kept");
        await WaitUntil(() => brain.MeteorPhase == "", 40);
        Check(!Owes() && have.Count("meteorite") == 1, "meteor: and after a while simply hers");
        taken = Array.Empty<(int, int)>();

        // ---- signed and cheeky: a pointer too near is knocked away ----
        state.Choices["mischief"] = "cheeky";
        state.Signed = true;
        await Come("stone");
        pointer = (Vector2I)rock.Foot - new Vector2I(20, 30);
        rest = _desk.Cursor;
        await WaitUntil(() => brain.MeteorPhase == "hot", 20);
        await Delay(0.3);
        Check(_desk.Cursor != rest, "meteor: signed and cheeky, the strike knocks a pointer beside it away");
        await WaitUntil(() => brain.MeteorPhase == "cool", 20);
        await ClickAll();
        state.Signed = false;

        // ---- by itself: due, it waits for a pause of hers and for the user; switched off, none comes ----
        await WaitUntil(() => brain.MeteorPhase == "" && _body.IdleOnGround && !_body.Planting, 40);
        var idle = 0.0;
        brain.IdleFor = () => idle;
        data.Every = (0.05, 0.06);
        brain.SetMeteorsOn(true);
        await Delay(0.4);
        idle = 9999;
        Check(!_body.MeteorOnWander!() && brain.MeteorPhase == "", "meteor: none while nobody is there");
        idle = 0;
        _win.Position = new Vector2I(600, GroundY);
        Check(_body.MeteorOnWander!() && brain.MeteorPhase == "coming", $"meteor: due, it comes on her next pause ({brain.MeteorSummary()})");
        brain.SetMeteorsOn(false);
        Check(brain.MeteorPhase == "" && !Owes() && !rock.InUse, "meteor: switched off, it is gone, and paid");
        await WaitUntil(() => _body.IdleOnGround && !_body.Planting, 20);
        await Delay(0.3);
        Check(!_body.MeteorOnWander!() && _body.Meteoring == "" && !_body.Planting, "meteor: none comes, and she has stopped staring at the sky");

        brain.QueueFree();
        foreach (var w in new Node[] { plot, field, roots, rock, sky, bubble }) w.QueueFree();
        have.Clear();
        _body.PlantSpeed = 1f;
        _body.Pointer = realPointer;
        _body.TaskbarBusy = null;
        _body.Monitors = () => _body.Screens();
    }
}
