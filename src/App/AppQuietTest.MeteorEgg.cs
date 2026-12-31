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
    /// <summary>The leathery egg: it stirs, she goes up to it, it opens, the leap past her, everything after it on both sides; picked up at any point, clicked, hidden, no room.</summary>
    async Task TestMeteorEgg()
    {
        var monitor = new Rect2I(Screen.Position, Screen.Size + new Vector2I(0, 40));
        _body.Monitors = () => new[] { monitor };
        _body.TaskbarBusy = (_, _) => Array.Empty<(int, int)>();
        _body.SetWandering(false);
        var realPointer = _body.Pointer;
        _body.Pointer = () => Screen.Position + new Vector2I(5, 5);
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = new ContractState();
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0, Pace = 0.3f };
        AddChild(brain);
        var have = new Collection("user://meteoregg_selftest_collection.json");
        have.Clear();
        brain.Collection = have;
        brain.Pantry = new Pantry("user://meteoregg_selftest_pantry.json");
        brain.Skills = new Skills("user://meteoregg_selftest_skills.json");
        brain.Drack = new Drack("user://meteoregg_selftest_drack.json");
        T Window<T>(T w) where T : Lily.Platform.OverlayWindow { AddChild(w); w.Open(Screen.Position); return w; }
        var plot = Window(new PlantWindow());
        brain.StartPlants(plot, "");
        _body.PlantOnWander = null;
        var rock = Window(new MeteorWindow());
        var sky = Window(new MeteorSky());
        brain.UseMeteors(rock, sky, "");
        Check(brain.DebugMeteor("egg").StartsWith("that kind cannot"), "egg: none without its creature");
        var leaper = Window(new LeaperWindow());
        brain.UseEgg(leaper);
        _body.PlantSpeed = 4f;

        // ---- the scene as data ----
        var kind = brain.MeteorData.Kinds.First(k => k.Egg);
        var tape = EggTape.Load();
        string[] beats = { "shut", "twitch", "open", "fingers", "gather", "leap", "splat", "hug", "hm", "feel", "oh", "up", "turn", "see", "rear", "come", "small", "start", "spin", "bolt" };
        Check(beats.All(tape.Beats.ContainsKey) && beats.Zip(beats.Skip(1)).All(b => tape.Beats[b.First] < tape.Beats[b.Second]) && tape.Beats["bolt"] < tape.Shots.Count, "egg: the scene has all its parts, in order");
        Check(leaper.Has() && rock.Has("egg") && sky.Has("egg") && tape.Shots.All(s => s.Pieces.All(p => p.Id < tape.Cuts.Length) && s.Guest < s.Pieces.Length), "egg: and all its pictures");
        Check(!_sprite.HasAnimation("meteor_eggshell"), "egg: which are no frames of her");
        Check(tape.Shots.Skip(tape.Beats["splat"]).All(s => s.Guest > 0) && tape.Shots.Take(tape.Beats["leap"]).All(s => s.Guest < 0), "egg: the creature is there from the leap to the end, its puddle first");
        // it never comes near her face: her head as she leans, against the middle of the creature
        var nearest = tape.Shots.Skip(tape.Beats["leap"]).Take(15).Min(s =>
        {
            var lean = Mathf.DegToRad(s.Her.Lean);
            var head = new Vector2(s.Her.X - Mathf.Sin(lean) * 84, -Mathf.Cos(lean) * 84);
            return head.DistanceTo(s.GuestAt);
        });
        Check(nearest > 34, $"egg: it goes past her, not into her face ({nearest:0} px)");
        var gift = brain.Finds.ById("plush_leaper")!;
        Check(gift.Gift && kind.Maybe.Single() == ("plush_leaper", kind.Maybe[0].Chance) && BodySprite.FindPicture("plush_leaper") != null, "egg: the plushie comes only in it");
        foreach (var moment in new[] { "land_egg", "back_egg", "peek", "open", "miss", "loom", "bolt", "poke", "click_egg", "done_egg" })
            Check(brain.MeteorData.Lines.GetValueOrDefault(moment) is { Length: >= 2 }, $"egg: lines for {moment}");
        foreach (var moment in new[] { "meteor_miss", "meteor_egg" }) Check(brain.DebugFace(moment) is { Length: > 0 }, $"egg: a face for {moment}");
        _body.ShowFace(null);

        var art = BodySprite.ArtScale;
        bool Owes() => brain.Owed.For("meteor") != null;
        int Gems() => brain.Finds.All.Where(f => f.Category == "gem").Sum(f => have.Count(f.Id));
        async Task Come(int x)
        {
            _body.LetGo();
            await WaitUntil(() => _body.IdleOnGround && !_body.Planting && brain.MeteorPhase == "", 40);
            brain.Drack.Empty();
            have.Clear();
            _win.Position = new Vector2I(x, GroundY);
            var said = brain.DebugMeteor("egg");
            Check(said.StartsWith("look up"), $"egg: it comes ({said})");
        }

        // ---- all of it, on either side: near the left edge there is only room to the right of it, and the other way round ----
        foreach (var x in new[] { Screen.End.X - 420, Screen.Position.X + 60 })
        {
            await Come(x);
            var side = rock.EggSide;
            Check(rock.Foot.X + side * 262 * art > Screen.Position.X && rock.Foot.X + side * 262 * art < Screen.End.X, $"egg: there is room for the leap (side {side})");
            await WaitUntil(() => brain.MeteorPhase == "hot", 20);
            rock.Click(rock.Foot - new Vector2(0, 20 * art));
            Check(rock.State == "rock" && rock.Heat > 0.8f && !rock.EggOpen, "egg: hot, and shut");
            await WaitUntil(() => _body.Peering.Length > 0, 40);
            Check(brain.MeteorPhase == "cool" && !rock.MousePassthrough, "egg: once it is cold she goes up to it");
            await WaitUntil(() => brain.MeteorPhase == "opening", 20);
            var beside = (_body.CentreX - rock.Foot.X) * side;
            Check(_body.Peering == "scene" && Math.Abs(beside - 100 * art) < 6 && _body.FacingRight == side < 0 && _sprite.IsSideAnimation && !_sprite.Animating, $"egg: it opens before her eyes ({beside:0} px)");
            Check(!_body.InScene && _body.Planting && leaper.MousePassthrough, "egg: she can be picked up, and there is nothing to click yet");
            float most = 0, least = 0;
            bool filled = false, above = false;
            var pace = (Engine.TimeScale, rock.Speed);
            await WaitUntil(() =>
            {
                if (rock.EggShot >= tape.Beats["leap"] - 40) (Engine.TimeScale, rock.Speed) = (1, 1);      // (the leap is over in a blink: at full speed a busy machine never sees her far back)
                most = Math.Max(most, _sprite.Lean * side);
                least = Math.Min(least, _sprite.Lean * side);
                above |= rock.EggShot < tape.Beats["splat"] && leaper.Guest is { } g && Math.Abs(g.GetCenter().X - _body.CentreX) < 40 * art && g.End.Y < rock.Foot.Y - 70 * art;
                filled |= rock.Lying.Count > 0;
                return rock.EggShot >= tape.Beats["splat"];
            }, 20);
            (Engine.TimeScale, rock.Speed) = pace;
            Check(-least > 0.25f && most > 0.1f, $"egg: she leans in, and far back under the leap ({most:0.00}, {least:0.00})");
            Check(above && filled, "egg: it goes by over her head, and something is left in the egg");
            Check(brain.LastFaceMoment.StartsWith("meteor_miss:") && leaper.Guest is { } down && (down.GetCenter().X - _body.CentreX) * side > 60 * art, "egg: it comes down well behind her");
            await WaitUntil(() => rock.EggShot >= tape.Beats["feel"], 20);
            Check(!leaper.MousePassthrough && _body.FacingRight == side > 0, "egg: she has turned to see");
            var was = _body.CentreX;
            await WaitUntil(() => rock.EggShot >= tape.Beats["small"] + 8, 20);
            Check((_body.CentreX - was) * side > 25 * art && _sprite.Lean * -side > 0.1f && _body.Peering == "scene", "egg: she steps up and bends down to it");
            await WaitUntil(() => brain.MeteorPhase is "open" or "done" or "", 20);
            Check(leaper.Gone && leaper.State == "rest" && leaper.MousePassthrough && _body.Peering == "" && _sprite.Lean == 0, "egg: it has run off the screen, and she stands straight");
            Check(brain.Drack.Purse >= kind.Pays.Least && brain.Drack.Purse <= kind.Pays.Most, $"egg: the coins that were in it ({brain.Drack.Purse})");
            await WaitUntil(() => _body.Catching == "show", 40);
            Check(_body.Catching == "show" && _body.ShownThing() != null, "egg: she takes what sticks in it and shows it");
            await WaitUntil(() => brain.MeteorPhase == "" && !rock.InUse && !leaper.InUse, 60);
            Check(!Owes() && Gems() == 1 && !rock.InUse && !leaper.InUse, "egg: it is hers, and the ground is clear again");
        }

        // ---- picked up while she looks at it, in the middle of the leap, and with nobody there at all ----
        await Come(Screen.End.X - 420);
        await WaitUntil(() => _body.Peering == "look", 60);
        Check(_body.Grab() && _body.Peering == "" && brain.MeteorPhase == "cool" && !rock.EggOpen && Owes(), "egg: picked up before it opens, it stays shut");
        _body.LetGo();
        await WaitUntil(() => _body.IdleOnGround, 20);
        Check(_body.MeteorOnWander!(), "egg: on a pause she goes back to it");
        await WaitUntil(() => rock.EggPlaying && rock.EggShot >= tape.Beats["leap"] + 5, 40);
        Check(_body.Grab() && _body.Peering == "" && brain.MeteorPhase == "opening" && _sprite.Lean == 0, "egg: picked up under the leap, it goes on without her");
        await WaitUntil(() => brain.MeteorPhase == "open", 20);
        Check(leaper.Gone && Owes() && rock.Lying.Count >= 1 && rock.Lying.All(l => l.Lies), "egg: to the end, and what is in it waits");
        foreach (var loot in rock.Lying.ToList()) rock.Click(rock.Place(loot));
        Check(brain.MeteorPhase == "done" && Gems() == 1 && !Owes(), "egg: or the user takes it out");

        // ---- knocked open by the user, with her in the air; the creature pays when it is clicked, but not for ever ----
        await Come(Screen.End.X - 420);
        _body.Grab();
        await WaitUntil(() => brain.MeteorPhase == "cool", 40);
        for (var i = 0; i < kind.Strikes; i++)
        {
            Check(!rock.EggOpen, $"egg: knock {i + 1}");
            rock.Click(rock.Foot - new Vector2(0, 30 * art));
        }
        Check(rock.EggOpen && brain.MeteorPhase == "opening", "egg: enough knocking opens it");
        await WaitUntil(() => rock.EggShot >= tape.Beats["leap"] + 4, 20);
        leaper.Click(leaper.Guest!.Value.GetCenter());
        Check(brain.Drack.Purse == 0, "egg: in the air it cannot be clicked");
        await WaitUntil(() => rock.EggShot >= tape.Beats["hug"], 20);
        leaper.Click(leaper.Guest!.Value.GetCenter() - new Vector2(0, 150 * art));
        Check(brain.Drack.Purse == 0, "egg: a click beside it is none");
        for (var i = 0; i < 6; i++) leaper.Click(leaper.Guest!.Value.GetCenter());
        var shaken = brain.Drack.Purse;
        Check(shaken >= kind.Poke.Least * brain.MeteorData.Pokes && shaken <= kind.Poke.Most * brain.MeteorData.Pokes, $"egg: clicked, it drops coins, {brain.MeteorData.Pokes} times ({shaken})");
        await WaitUntil(() => brain.MeteorPhase == "open", 20);
        Check(brain.Drack.Purse >= shaken + kind.Pays.Least, "egg: on top of what was promised");
        foreach (var loot in rock.Lying.ToList()) rock.Click(rock.Place(loot));

        // ---- hidden in the middle of it: all hers at once, and nothing stays behind ----
        await Come(Screen.End.X - 420);
        await WaitUntil(() => rock.EggPlaying && rock.EggShot >= tape.Beats["leap"] + 5, 60);
        _body.Sleep();
        brain.SyncMeteor();
        Check(!Owes() && Gems() == 1 && brain.Drack.Purse >= kind.Pays.Least && !rock.InUse && !leaper.InUse && brain.MeteorPhase == "" && _body.Peering == "", "egg: hidden in the middle of it, all of it is hers");
        _body.Wake();
        await Come(Screen.End.X - 420);
        await WaitUntil(() => _body.Peering == "scene", 60);
        brain.SetMeteorsOn(false);
        Check(!rock.InUse && !leaper.InUse && _body.Peering == "" && !_body.Planting && _sprite.Lean == 0, "egg: switched off, she is free again");
        brain.SetMeteorsOn(true);

        // ---- the plushie: now and then, and then both things stick in it ----
        kind.Maybe[0] = ("plush_leaper", 1);
        await Come(Screen.End.X - 420);
        Check(brain.Owed.For("meteor")!.Finds.Contains("plush_leaper"), "egg: with the plushie in it");
        _body.Grab();
        await WaitUntil(() => brain.MeteorPhase == "cool", 40);
        brain.DebugOpenEgg();
        await WaitUntil(() => brain.MeteorPhase == "open", 30);
        Check(rock.Lying.Count == 2, "egg: two things in it");
        foreach (var loot in rock.Lying.ToList()) rock.Click(rock.Place(loot));
        await WaitUntil(() => brain.MeteorPhase is "done" or "", 10);
        Check(have.Count("plush_leaper") == 1 && Gems() == 1, "egg: both hers");

        // ---- a screen too narrow for the leap: none comes ----
        _body.LetGo();
        await WaitUntil(() => _body.IdleOnGround && !_body.Planting && brain.MeteorPhase == "", 40);
        var narrow = new Rect2I(Screen.Position, new Vector2I((int)(480 * art), Screen.Size.Y));
        var (usable, screens) = (_body.UsableRect, _body.Screens);
        (_body.UsableRect, _body.Screens) = (() => narrow, () => new[] { narrow });
        _win.Position = new Vector2I(narrow.Position.X + narrow.Size.X / 2 - _win.Size.X / 2, GroundY);
        var spots = Enumerable.Range(0, 12).Select(_ =>
        {
            var said = brain.DebugMeteor("egg");
            var ok = !said.StartsWith("look up") || (rock.Foot.X + rock.EggSide * 262 * art is var end && end > narrow.Position.X && end < narrow.End.X);
            brain.SetMeteorsOn(false);
            brain.SetMeteorsOn(true);
            return ok;
        }).ToList();
        Check(spots.All(ok => ok), "egg: on a small screen only where the leap fits");
        (_body.UsableRect, _body.Screens) = (usable, screens);

        brain.QueueFree();
        foreach (var w in new Node[] { plot, rock, sky, leaper, bubble }) w.QueueFree();
        have.Clear();
        _body.PlantSpeed = 1f;
        _body.Pointer = realPointer;
        _body.TaskbarBusy = null;
        _body.Monitors = () => _body.Screens();
    }
}
