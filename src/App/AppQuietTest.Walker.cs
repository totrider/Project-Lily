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
    /// <summary>The walking machine: it comes, takes her over by the hand, races her, gives and goes; waits when she is picked up; hers whatever happens; when it comes and when not.</summary>
    async Task TestWalker()
    {
        _body.Monitors = () => new[] { new Rect2I(Screen.Position, Screen.Size + new Vector2I(0, 40)) };
        _body.SetWandering(false);
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var latch = new SpeechBubble(_win, Vector2I.Zero, () => _body.UsableRect());
        AddChild(latch);
        var state = new ContractState();
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0, Pace = 0.3f };
        AddChild(brain);
        var have = new Collection("user://walker_selftest_collection.json");
        have.Clear();
        brain.Collection = have;
        brain.Pantry = new Pantry("user://walker_selftest_pantry.json");
        brain.Skills = new Skills("user://walker_selftest_skills.json");
        brain.Drack = new Drack("user://walker_selftest_drack.json");
        T Window<T>(T w) where T : Lily.Platform.OverlayWindow { AddChild(w); w.Open(Screen.Position); return w; }
        var plot = Window(new PlantWindow());
        brain.StartPlants(plot, "");
        _body.PlantOnWander = null;
        var rock = Window(new MeteorWindow());
        var sky = Window(new MeteorSky());
        brain.UseMeteors(rock, sky, "");
        Check(brain.DebugWalker().StartsWith("no "), "walker: without its window none comes");
        const string saved = "user://walker_selftest_settings.cfg";
        new ConfigFile().Save(saved);
        var day = 1_800_000_000.0;
        brain.WalkerClock = () => day;
        var it = Window(new WalkerWindow());
        brain.UseWalker(it, latch, saved);
        _body.PlantSpeed = 4f;
        var data = brain.WalkerData;
        var art = BodySprite.ArtScale;
        bool Owes() => brain.Owed.For("walker") != null;

        // ---- pictures, words, dates ----
        Check(it.Complete && it.Held == 0 && it.Clips.Values.All(c => c.Count > 0 && c.Order.Max() < c.Boxes.Length), "walker: all its pictures are there, and none in memory while it is away");
        Check(it.Clips["give"].Item![0] != null && it.Clips["rummage"].Item!.Any(i => i != null) && it.CoinFrames.Length == 3 && it.CoinFrames.Max() < it.Clips["spit"].Count, "walker: it holds the find in the moves of the gift");
        Check(new[] { "hear", "meet", "sync", "answer", "race", "won", "lost", "take", "thanks", "wave", "after", "back" }.All(m => data.Lines.GetValueOrDefault(m) is { Length: >= 2 })
            && new[] { "meet", "first", "race", "won", "lost", "rummage", "show", "spit", "bye", "gone", "wait", "leave", "click", "poke" }.All(m => data.Latch.GetValueOrDefault(m) is { Length: >= 1 }), "walker: a line for everything");
        foreach (var moment in new[] { "hear", "see", "meet", "sync", "race", "won", "lost", "show", "dance" })
            Check(brain.DebugFace("walker_" + moment) is { Length: > 0 } && _sprite.FaceName is { Length: > 0 }, $"walker: a face for {moment}");
        _body.ShowFace(null);
        Check(Math.Abs(brain.WalkerNext - day - data.FirstDays * 86400) < 1, "walker: the first visit after three days");

        async Task Come(string from = "", int x = 700)
        {
            _body.LetGo();
            await WaitUntil(() => _body.IdleOnGround && !_body.Planting && !brain.WalkerHere, 40);
            brain.Drack.Empty();
            have.Clear();
            _win.Position = new Vector2I(x, GroundY);
            var said = brain.DebugWalker(from);
            Check(said.StartsWith("here it comes"), $"walker: it comes ({said})");
        }
        int Finds() => brain.Finds.All.Sum(f => have.Count(f.Id));

        // ---- all of it, as it should go ----
        state.Signed = true;
        state.Choices["mischief"] = "cheeky";
        brain.WalkerWins = true;
        await Come();
        Check(brain.Owed.For("walker") is { } owed && owed.Finds.Count() == 1 && brain.Finds.ById(owed.Finds.First())!.Rarity >= data.Least && owed.Copper >= data.Pays.Least, "walker: what it gives is settled when it comes");
        Check(_body.Visiting && !_body.InScene && !_body.IdleOnGround && brain.DebugMeteor("stone").Length > 0 && brain.MeteorPhase == "" && brain.DebugWalker() == "it is here already", "walker: one thing at a time");
        await WaitUntil(() => it.InUse, 20);
        Check(it.InUse && it.Rolling && it.Held > 0 && !Screen.HasPoint(new Vector2I((int)it.X, Screen.Position.Y + 5)), "walker: it rolls in from outside the screen");
        await WaitUntil(() => !it.Rolling, 20);
        var apart = Math.Abs(it.X - _body.CentreX);
        Check(Math.Abs(apart - it.Number("gift_apart") * art) < 6 && it.Right == _body.CentreX > it.X && !it.MousePassthrough, $"walker: and stops beside her, facing her ({apart})");
        await WaitUntil(() => it.Playing == "hide", 20);
        Check(it.Front && it.Playing == "hide", "walker: shy at first");
        await WaitUntil(() => brain.WalkerPhase == "sync", 40);
        await WaitUntil(() => it.Playing == "touch", 60);
        var gap = _body.VisitHandAt.DistanceTo(it.Point("meet"));
        Check(it.Playing == "touch" && _body.VisitDoing == "side" && _body.FacingRight == it.X > _body.CentreX && !it.Front && gap < 5 * art, $"walker: their hands meet ({gap:0.0} px)");
        await WaitUntil(() => brain.LastLatchLine.Contains("Latch") || data.Latch["first"].Contains(brain.LastLatchLine), 40);
        Check(latch.Showing && data.Latch["first"].Concat(data.Latch["first_cheeky"]).Contains(brain.LastLatchLine), $"walker: it speaks like her now ({brain.LastLatchLine})");
        await WaitUntil(() => brain.WalkerPhase == "race", 60);
        await WaitUntil(() => _body.VisitDoing == "walk" && it.Rolling, 60);
        Check(it.Rolling && _body.VisitDoing == "walk", "walker: they race");
        await WaitUntil(() => brain.LastRace.Length > 0, 60);
        Check(brain.LastRace == "lost" && Math.Abs(it.X - _body.CentreX) > 60 * art && Screen.HasPoint(new Vector2I((int)it.X, Screen.Position.Y + 5)), $"walker: it was to win, and did ({brain.LastRace})");
        await WaitUntil(() => brain.WalkerPhase == "gift", 60);
        await WaitUntil(() => it.Playing == "show", 60);
        Check(it.Front && it.Item != null && Finds() == 0, "walker: it holds up what it has dug out");
        await WaitUntil(() => _body.Catching == "show", 60);
        Check(_body.Catching == "show" && Finds() == 1 && it.Item == null, "walker: and she holds it over her head");
        await WaitUntil(() => brain.WalkerPhase == "bye", 60);
        Check(!Owes() && brain.Drack.Purse >= data.Pays.Least && Finds() == 1, $"walker: all of it given, once ({brain.Drack.Purse})");
        await WaitUntil(() => it.Playing == "rave", 30);
        var hopped = false;
        await WaitUntil(() => { hopped |= _win.Position.Y < GroundY - 4; return it.Playing != "rave"; }, 40);
        Check(hopped, "walker: they dance");
        await WaitUntil(() => it.Rolling, 40);
        Check(it.Rolling && brain.WalkerPhase == "leave", "walker: it rolls off");
        await WaitUntil(() => !brain.WalkerHere, 40);
        Check(!it.InUse && it.Held == 0 && !_body.Visiting && _body.IdleOnGround && _win.Position.Y == GroundY && brain.WalkerSummary().StartsWith("not here"), "walker: gone, and she is her own again");

        // ---- the race the other way; then picked up in the middle: it waits, and they go on where they were ----
        brain.WalkerWins = false;
        await Come("race", 300);
        await WaitUntil(() => brain.LastRace.Length > 0, 80);
        Check(brain.LastRace == "won", $"walker: it let her win ({brain.LastRace})");
        await WaitUntil(() => it.Playing == "rummage", 60);
        Check(_body.Grab() && !_body.Visiting, "walker: she can be picked up at any time");
        await WaitUntil(() => brain.WalkerPhase == "wait" && it.Playing == "puzzled", 20);
        Check(it.InUse && Owes() && Finds() == 0, "walker: it wonders where she went, and keeps her things");
        _body.LetGo();
        await WaitUntil(() => _body.Visiting, 30);
        Check(brain.WalkerPhase == "gift", "walker: she is back, and they go on");
        await WaitUntil(() => brain.WalkerPhase == "bye", 80);
        Check(!Owes() && Finds() == 1 && brain.Drack.Purse >= data.Pays.Least, "walker: nothing lost, nothing twice");

        // ---- clicked, and sent home with the right button ----
        await WaitUntil(() => !brain.WalkerHere, 80);
        await Come();
        await WaitUntil(() => brain.WalkerPhase == "arrive" && it.InUse && it.Front, 40);
        it.Click(new Vector2(it.X, Screen.Position.Y + 5));
        it.Click(it.Body.GetCenter(), true);
        await WaitUntil(() => brain.WalkerPhase == "gift", 20);
        Check(brain.WalkerPhase == "gift" && brain.LastRace == "", "walker: goodbye for today: straight to its gift");
        await WaitUntil(() => !brain.WalkerHere, 120);
        Check(!Owes() && Finds() == 1, "walker: given, and gone");

        // ---- held too long, hidden, full-screen: hers all the same; silent without a contract ----
        state.Signed = false;
        latch.Fade();
        data.Patience = 3;
        await Come();
        await WaitUntil(() => it.InUse, 20);
        _body.Grab();
        await WaitUntil(() => brain.WalkerPhase == "leave", 30);
        Check(brain.WalkerPhase == "leave" && !latch.Showing, "walker: she does not come back: it goes, without a word before the contract is signed");
        await WaitUntil(() => !brain.WalkerHere, 40);
        await WaitUntil(() => Finds() == 1, 20);
        Check(!Owes() && Finds() == 1 && brain.Drack.Purse >= data.Pays.Least && _body.State == BodyController.BodyState.Carried, "walker: and leaves her things");
        await Come();
        await WaitUntil(() => it.InUse, 20);
        _body.Sleep();
        brain.SyncWalker();
        Check(!brain.WalkerHere && !it.InUse && !_body.Visiting && !Owes(), "walker: hidden, it is gone at once, and paid");
        _body.Wake();

        // ---- by itself: due, on a pause of hers, while somebody is there ----
        await WaitUntil(() => _body.IdleOnGround && !_body.Planting, 40);
        have.Clear();
        var idle = 0.0;
        brain.IdleFor = () => idle;
        _win.Position = new Vector2I(700, GroundY);
        Check(!_body.WalkerOnWander!(), "walker: not before its day");
        day = brain.WalkerNext + 60;
        brain.SetWalkersOn(true);
        idle = 9999;
        Check(!_body.WalkerOnWander!(), "walker: not while nobody is there");
        idle = 0;
        Check(_body.WalkerOnWander!() && brain.WalkerPhase == "arrive", $"walker: due, it comes ({brain.WalkerSummary()})");
        var file = new ConfigFile();
        file.Load(saved);
        var days = (brain.WalkerNext - day) / 86400;
        Check(days >= 6 && days <= 12 && (double)file.GetValue("walker", "next", 0.0) == brain.WalkerNext, $"walker: the next visit is written down at once (in {days:0.0} days)");
        brain.SetWalkersOn(false);
        file.Load(saved);
        Check(!brain.WalkerHere && !Owes() && !(bool)file.GetValue("walker", "on", true), "walker: switched off, it is gone");
        day = brain.WalkerNext + 60;
        await WaitUntil(() => _body.IdleOnGround && !_body.Planting, 20);
        Check(!_body.WalkerOnWander!() && !_body.Visiting, "walker: and none comes");

        brain.QueueFree();
        foreach (var w in new Node[] { plot, rock, sky, it, latch, bubble }) w.QueueFree();
        have.Clear();
        _body.PlantSpeed = 1f;
        _body.Monitors = () => _body.Screens();
    }
}
