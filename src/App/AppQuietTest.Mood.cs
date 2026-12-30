using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;
using Lily.Platform;

namespace Lily.App;

// Her mood (Brain.Mood.cs, mood.json): the numbers move with what the user does and what she does, and lean her dice.
public partial class AppQuietTest
{
    async Task TestMood()
    {
        var rules = MoodRules.Load();
        Check(rules.Contexts.ContainsKey("game") && rules.Contexts.ContainsKey("idle") && rules.Acts.ContainsKey("climb") && rules.Lean.ContainsKey("sit")
            && rules.IsVideo("x", "vlc") && rules.IsVideo("Cats being cats - YouTube - Browser", "firefox") && !rules.IsVideo("Maximum effort.txt", "notepad"),
            "mood: the rules load from data, and a video is known by its player or its site");

        var state = ContractState.LoadOrNew(ContractText.Load(), "user://mood_selftest.json");
        state.Signed = true;
        state.Ticks["windows"] = state.Ticks["games"] = state.Ticks["typing"] = false;
        state.Choices["mischief"] = "gremlin";
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => Screen);
        AddChild(bubble);
        var clock = 1000.0;
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { MoodOn = true, Seconds = () => clock, RemarkChance = 0, UrgeScale = 0 };
        AddChild(brain);
        await Delay(0.05);
        void Pass(double minutes) => clock += minutes * 60;

        Check(Math.Abs(brain.MoodLean("sit") - 1) < 0.2 && Math.Abs(brain.MoodLean("climb") - 1) < 0.4 && brain.Energy == 1,
            $"mood: she starts out rested and near neutral ({brain.MoodSummary().Replace('\n', ' ')})");

        // nothing to watch, nobody there: boredom grows, she gets restless
        var bored0 = brain.Boredom;
        Pass(12);
        var climb = brain.MoodLean("climb");
        Check(brain.MoodContext == "idle" && brain.Boredom > bored0 + 0.5 && climb > 1.5 && brain.MoodLean("urge") > 1.5 && brain.MoodLean("pause") < 1,
            $"mood: left alone she gets bored, climbs and plots more, pauses less (boredom {brain.Boredom:0.00}, climb x{climb:0.0})");

        // a game in front, but the clause is off: she knows nothing about it
        var game = _desk.Open(new DesktopRect(300, 300, 800, 500));
        _desk.SetInfo(game, "Some Game", "Steam");
        _desk.Focus(game);
        Pass(1);
        brain.MoodLean("sit");
        Check(brain.MoodContext is "" or "idle", $"mood: without Clause 4 a game in front is nothing to her ({brain.MoodContext})");

        // with the clause: interest rises, she sits more, strolls and talks less, boredom fades; digging stays possible
        state.Ticks["games"] = true;
        _desk.Focus(Lily.Platform.WindowId.None);
        _desk.Focus(game);
        Pass(15);
        var sit = brain.MoodLean("sit");
        Check(brain.MoodContext == "game" && brain.Interest > 0.8 && sit > 2.5 && brain.MoodLean("stroll") < 0.6 && brain.MoodLean("climb") < climb
            && brain.MoodLean("talk") < 0.6 && brain.MoodLean("pause") > 1.5 && brain.MoodLean("dig") >= 1,
            $"mood: watching a game she relaxes: sits more, wanders and talks less, still digs (interest {brain.Interest:0.00}, sit x{sit:0.0})");
        Check(brain.Boredom < 0.3, $"mood: and her boredom fades ({brain.Boredom:0.00})");

        // patience: after a long stretch of the same she is restless for a while, then settles again
        Pass(57);
        brain.MoodLean("sit");
        Check(brain.Restless, "mood: a very long stretch of the same thing outlasts her patience");
        Pass(3);
        Check(brain.Interest < 0.7, $"mood: restless, her interest drops ({brain.Interest:0.00})");
        Pass(8);
        brain.MoodLean("sit");
        Check(!brain.Restless, "mood: after her break she can settle down again");

        // a video needs Clause 3
        var player = _desk.Open(new DesktopRect(300, 300, 800, 500));
        _desk.SetInfo(player, "holiday.mkv - VLC media player", "vlc");
        _desk.Focus(player);
        Pass(0.5);
        brain.MoodLean("sit");
        var without = brain.MoodContext;
        state.Ticks["windows"] = true;
        _desk.Focus(game);
        _desk.Focus(player);
        Pass(0.5);
        brain.MoodLean("sit");
        Check(without != "video" && brain.MoodContext == "video", $"mood: a video player counts only under Clause 3 ('{without}' then '{brain.MoodContext}')");

        // what she does by herself costs energy; worn out she only sits and strolls; from the debug window nothing is counted
        brain.DebugMood("see", 0, "idle");
        brain.DebugMood("energy", 1);
        brain.DebugMood("interest", 0);
        _body.WanderEnabled = false;
        await Delay(1.5);                           // (she hops onto the window that came to the front)
        var before = brain.Energy;
        var said = _body.DebugSit();
        await Delay(0.1);
        Check(brain.Energy >= before, $"mood: something started from the debug window costs her nothing ({said})");
        _body.StartOnGround();
        _body.WanderEnabled = false;
        brain.DebugMood("energy", 0.02);
        brain.DebugMood("boredom", 1);
        Check(brain.MoodLean("climb") < 0.2 && brain.MoodLean("dig") < 0.2 && brain.MoodLean("sit") > 2 && brain.MoodLean("urge") < 1.2 && brain.MoodLean("stroll") > 0.1,
            $"mood: worn out she will not climb or dig however bored, and likes to sit (climb x{brain.MoodLean("climb"):0.00}, sit x{brain.MoodLean("sit"):0.0})");

        // her own choices at a wander are counted
        brain.DebugMood("energy", 1);
        brain.DebugMood("boredom", 0.5);
        _body.ClimbChance = 0;
        _body.TaskbarSitChance = 0;
        _body.WanderPause = (0.05, 0.1);
        var e0 = brain.Energy;
        var b0 = brain.Boredom;
        _body.SetWandering(true);
        await WaitUntil(() => brain.Energy < e0, 6);
        _body.SetWandering(false);
        Check(brain.Energy < e0 && brain.Boredom < b0, $"mood: a stroll of her own costs a little energy and is a little fun (energy {e0:0.000} -> {brain.Energy:0.000})");

        // resting: sitting wins energy back faster than standing, and with something to watch she stores a reserve
        brain.DebugMood("energy", 0.5);
        brain.DebugMood("see", 0, "");
        Pass(10);
        brain.MoodLean("sit");
        var standing = brain.Energy - 0.5;
        brain.DebugMood("energy", 0.5);
        brain.DebugMood("see", 0, "game");
        brain.DebugMood("interest", 1);
        var w = _desk.Open(new DesktopRect(500, 600, 600, 300));
        _desk.Focus(w);
        brain.DebugMood("see", 0, "game");
        await WaitUntil(() => _body.State == BodyController.BodyState.Perched, 4);
        _body.SitSeconds = (30, 30);
        _body.DebugSit();
        await WaitUntil(() => _body.Sitting != null && _sprite.Current.StartsWith("sit") && !_sprite.Current.EndsWith("_down"), 6);
        await Delay(0.2);
        Pass(10);
        brain.MoodLean("sit");
        var sitting = brain.Energy - 0.5;
        Pass(60);
        brain.MoodLean("sit");
        Check(sitting > standing * 2 && standing > 0, $"mood: sitting rests her faster than standing (+{sitting:0.00} against +{standing:0.00} in ten minutes)");
        Check(brain.Energy > 1.05, $"mood: chilling out with something to watch stores a reserve ({brain.Energy:0.00})");
        _desk.Close(w);
        await Delay(0.3);

        // rough handling makes her naughty for a while
        brain.DebugMood("naughtiness", 0);
        brain.DebugMood("boredom", 0);
        brain.DebugMood("interest", 0);
        brain.DebugMood("energy", 1);
        var urge0 = brain.MoodLean("urge");
        _body.DebugHandled("shaken");
        var shaken = brain.Naughtiness;
        Check(shaken > 0.1 && brain.MoodLean("urge") > urge0, $"mood: shaken, she turns naughty (naughtiness {shaken:0.00})");
        Pass(30);
        brain.MoodLean("urge");
        Check(brain.Naughtiness < shaken * 0.2, $"mood: and it wears off ({brain.Naughtiness:0.00})");

        // napping: only a tired Lily lies down by herself; asleep she does nothing else, and it fills her up fast
        _body.StartOnGround();
        _body.WanderEnabled = false;
        await WaitUntil(() => _body.IdleOnGround, 4);
        brain.DebugMood("see", 0, "");
        brain.DebugMood("energy", 1);
        var napRested = brain.MoodLean("nap");
        brain.DebugMood("energy", 0.02);
        var napTired = brain.MoodLean("nap");
        Check(napRested <= 1.01 && napTired > 50, $"nap: rested she hardly ever naps, worn out she is far likelier to (x{napRested:0.0} against x{napTired:0.0})");
        _body.NapSpeed = 4f;
        brain.Drack = new Drack("user://nap_selftest_drack.json");
        brain.Drack.Empty();
        brain.Drack.NapChance = 0;                         // (no coins in the blanket until their own check)
        brain.DebugMood("energy", 0.2);
        await WaitUntil(() => _body.Nap(600), 8);          // (a walk from the checks before may still be ending)
        var napSaid = _body.Napping ? "she lies down" : _body.DebugNap(600);
        Check(_body.Napping && !_body.CanAct && !_body.IdleOnGround, $"nap: told to, she lies down and starts nothing else meanwhile ({napSaid})");
        await WaitUntil(() => _body.NapAsleep, 4);
        await Delay(1.2);
        Check(_body.NapAsleep && _sprite.Current == "nap" && _sprite.ZzzShowing && _sprite.ZzzRisen > 0,
            $"nap: asleep under her blanket, Zzz rising ({_sprite.Current}, {_sprite.ZzzRisen} so far)");
        Pass(5);
        brain.MoodLean("nap");
        Check(brain.Energy > 1.05, $"nap: five minutes asleep fill her up, reserve included (energy 0.20 -> {brain.Energy:0.00})");
        _body.DebugNap();
        Check(_sprite.NapPlush == "", "nap: waking, the plushie is put away");
        Check(!_sprite.ZzzShowing && _body.Napping && !_body.NapAsleep, "nap: woken, the Zzz stop and she gets up");
        await WaitUntil(() => !_body.Napping, 4);
        await Delay(0.1);
        Check(!_body.Napping && _sprite.Current == "idle" && _body.IdleOnGround, $"nap: and stands again ({_sprite.Current})");
        await Delay(brain.NapWakeDelay + 0.3);
        Check(brain.LastNapMoment == "nap_wake" && brain.LastFaceMoment.StartsWith("nap_wake") && _body.FaceName is "yawn" or "sleepy",
            $"nap: awake by herself she yawns ({brain.LastNapMoment}, face moment {brain.LastFaceMoment}, face '{_body.FaceName}')");
        var restingAwake = brain.Energy;
        Pass(1);
        brain.MoodLean("nap");
        Check(brain.Energy <= restingAwake + 0.02, "nap: awake again she no longer rests at the nap's pace");

        // the plushie she takes to bed: one she owns, or none while she has none
        var had = brain.Collection;
        const string bedPath = "user://nap_selftest_collection.json";
        DirAccess.RemoveAbsolute(bedPath);
        brain.Collection = new Collection(bedPath);
        var plushFinds = Finds.Load().All.Where(f => f.Category == "plush").Select(f => f.Id).ToList();
        var unpictured = plushFinds.Where(id => !_sprite.NapPlushies.Contains(id)).ToList();
        Check(plushFinds.Count >= 24 && unpictured.Count == 0, $"nap: every plushie has a nap-size picture ({plushFinds.Count} plushies, without one: {string.Join(", ", unpictured)})");
        _body.Nap(600);
        await WaitUntil(() => _body.NapAsleep, 4);
        Check(_sprite.NapPlush == "", $"nap: with no plushie of her own she sleeps without one ('{_sprite.NapPlush}')");
        _body.WakeUp();
        await WaitUntil(() => !_body.Napping, 4);
        await Delay(brain.NapWakeDelay + 0.3);
        brain.Collection.Add("plush_cube");

        // coins in the blanket: they fall out as she gets up, and she is pleased instead of drowsy
        var fell = new List<(int Copper, Vector2? At)>();
        void OnCoins(int copper, Vector2? at) => fell.Add((copper, at));
        brain.CoinsEarned += OnCoins;
        Check(brain.Drack.Purse == 0 && brain.LastNapMoment == "nap_wake", "nap: most times there is nothing in the blanket");
        brain.DebugNapCoins();
        await WaitUntil(() => fell.Count > 0, 8);
        await WaitUntil(() => !_body.Napping, 4);
        await Delay(brain.NapWakeDelay + 0.3);
        var most = brain.Drack.NapAmount.Most * brain.CoinBonus + 1;
        Check(fell.Count == 1 && fell[0].Copper >= brain.Drack.NapAmount.Least && fell[0].Copper <= most && brain.Drack.Purse == fell[0].Copper && brain.LastCoinsFor == "nap",
            $"nap: coins fall out of the blanket, once, into her purse ({fell.Count} times, {brain.Drack.Purse} copper)");
        Check(fell.Count == 1 && fell[0].At is { } spot && System.Math.Abs(spot.X - _win.Position.X - BodySprite.WindowSize.X / 2f) < 2 && spot.Y < _win.Position.Y + BodySprite.FeetY,
            "nap: from the blanket, not from the ground beside her");
        Check(brain.LastNapMoment == "nap_coins" && brain.LastFaceMoment.StartsWith("nap_coins"), $"nap: and she looks pleased about it ({brain.LastNapMoment}, face moment {brain.LastFaceMoment})");
        Check(Remarks.Load().NapSay.TryGetValue("coins", out var coinLines) && coinLines.Length > 3 && References.Load().Entries.Count(e => e.On.Contains("nap_coins")) > 3,
            "nap: lines and references for the coins are in the data");
        brain.CoinsEarned -= OnCoins;

        // picked up in her sleep: the nap is over at once
        _body.Nap(600);
        await WaitUntil(() => _body.NapAsleep, 4);
        Check(_sprite.NapPlush == "plush_cube", $"nap: the plushie she owns is in bed with her ('{_sprite.NapPlush}')");
        brain.Collection = had;
        var cut = false;
        void OnNapEnded(bool cutShort) => cut = cutShort;
        _body.NapEnded += OnNapEnded;
        _pointer = _win.Position + new Vector2I(100, 150);
        _body.BeginCarry();
        Check(!_body.Napping && cut && !_sprite.ZzzShowing && _body.State == BodyController.BodyState.Carried, "nap: picked up asleep, she is awake and hanging on at once");
        _body.NapEnded -= OnNapEnded;
        Check(_sprite.NapPlush == "", "nap: and the plushie is gone with the blanket");
        Check(brain.LastNapMoment == "nap_woken" && brain.LastFaceMoment.StartsWith("nap_woken") && _body.FaceName is "angry" or "startled" or "pout",
            $"nap: disturbed in her sleep she is not pleased ({brain.LastNapMoment}, face moment {brain.LastFaceMoment}, face '{_body.FaceName}')");
        Check(Remarks.Load().NapSay.TryGetValue("woken", out var wokenLines) && wokenLines.Length > 3 && Remarks.Load().NapSay.ContainsKey("woken_angelic") && Remarks.Load().NapSay.ContainsKey("wake"),
            "nap: lines for being woken and for waking are in the data");
        _body.EndCarry();
        await WaitUntil(() => _body.IdleOnGround && !_body.Tumbling, 6);

        // by her own choice: worn out, a pause on the ground becomes a nap
        _body.StartOnGround();
        brain.DebugMood("energy", 0.02);
        brain.DebugMood("boredom", 0);
        _body.NapChance = 0.05;
        _body.NapCooldown = 0;
        _body.NapSeconds = (600, 600);
        _body.SetWandering(true);
        await WaitUntil(() => _body.Napping, 8);
        _body.SetWandering(false);
        Check(_body.Napping, "nap: worn out, she lies down by herself at a pause");
        await WaitUntil(() => _body.NapAsleep, 4);
        _body.WakeUp();
        await WaitUntil(() => !_body.Napping, 4);
        _body.SetWandering(false);
        _body.NapChance = 0.002;
        _body.NapCooldown = 600;
        _body.NapSpeed = 1f;

        // off: everything as written
        brain.DebugMood("boredom", 1);
        brain.DebugMood("off");
        Check(brain.MoodLean("climb") == 1 && _body.Leaning == null, "mood: switched off, every chance is as written");

        _desk.Close(game);
        _desk.Close(player);
        _body.SetWandering(false);
        brain.QueueFree();
        bubble.QueueFree();
        _body.StartOnGround();
        _body.WanderEnabled = false;
        await Delay(0.1);
    }
}
