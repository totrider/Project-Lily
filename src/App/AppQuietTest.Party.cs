using System;
using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;
using Lily.Platform;

namespace Lily.App;

public partial class AppQuietTest
{
    // party days: the hand-held popper, the favoured arrows; and the fortune cookie out of the dumpster
    async Task TestParty()
    {
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        _body.AbortWalk();
        _win.Position = new Vector2I(600, GroundY);
        _body.StartOnGround();
        await Delay(0.2);

        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://party_selftest_contract.json");
        state.Signed = true;
        state.SignedAt = "2025-06-10T12:00:00";
        state.Choices["mischief"] = "cheeky";
        var day = new DateTime(2026, 7, 15);
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0, Now = () => day };
        AddChild(brain);
        const string pantryPath = "user://party_selftest_pantry.json";
        var pantry = new Pantry(pantryPath);
        pantry.Clear();
        brain.Pantry = pantry;
        brain.StartOutfits(Outfits.Load(), null);
        var popper = new PopperWindow { Speed = 3 };
        AddChild(popper);
        popper.Open(Screen.Position);
        brain.StartParty(popper);
        Check(brain.PartyWaitMinutes is >= 1 and <= 3, $"party: the first popper is thought of early ({brain.PartyWaitMinutes:0.0} min)");

        Check(!brain.Partying, "party: an ordinary day is no party");
        day = new DateTime(2026, 12, 31);
        Check(brain.Partying, "party: New Year's Eve is");
        day = new DateTime(2026, 6, 10);
        Check(brain.Partying, "party: so is the day she signed, a year on");

        var speed = _body.PropSpeed;
        _body.PropSpeed = 3;
        await WaitUntil(() => _body.CanAct && _sprite.Current == "idle", 15);
        bubble.Fade();
        Check(brain.PullPopper(), "party: she takes a popper out");
        await WaitUntil(() => brain.PoppersPulled == 1, 20);
        Check(brain.PoppersPulled == 1 && popper.Fired && popper.Streamers > 0 && brain.LastPartyLine.Length > 0, $"party: it goes off ({brain.LastPartyLine})");
        var middle = (Vector2)Screen.Position + (Vector2)Screen.Size / 2;
        Check((popper.Target - middle).Length() < Screen.Size.X * 0.12f, $"party: it is fired at about the middle of her screen ({popper.Target} / {middle})");
        Check(_sprite.FacingRight == popper.Target.X >= _win.Position.X + _win.Size.X / 2f, "party: she faces the way she fires it");
        await WaitUntil(() => popper.Age > 0.9f, 10);
        var bits = popper.Confetti.ToArray();
        var inside = bits.Count(b => (b - popper.Target).Length() < popper.Radius * 1.4f);
        Check(bits.Length > 50 && inside > bits.Length * 0.8, $"party: the confetti flies to the circle, not all round her ({inside} of {bits.Length}, radius {popper.Radius:0})");
        await WaitUntil(() => !_body.Propping && !popper.Active, 20);
        Check(!_body.Propping && !popper.Active, "party: confetti gone, popper put away");
        Effects.Light = true;
        popper.Load(new Vector2(300, 900), middle, Screen);
        popper.Fire(new Vector2(300, 900));
        Check(popper.Confetti.Count() < bits.Length / 2 && popper.Streamers is > 0 and < 5, $"party: in performance mode it holds far less ({bits.Length} -> {popper.Confetti.Count()})");
        popper.PutAway();
        Effects.Light = false;
        bubble.Fade();
        await WaitUntil(() => _body.CanAct && _sprite.Current == "idle", 15);
        brain.PartyTime();
        Check(brain.PartyWaitMinutes >= 30, $"party: after one, the next is a good while off ({brain.PartyWaitMinutes:0} min)");
        await WaitUntil(() => brain.PoppersPulled == 2 && !_body.Propping && !popper.Active, 20);
        day = new DateTime(2026, 7, 15);
        brain.PartyTime();
        Check(brain.PartyWaitMinutes <= 3, "party: on an ordinary day she only looks again shortly");
        _body.PropSpeed = speed;

        var kinds = ArrowKinds.Load();
        var rng = new RandomNumberGenerator { Seed = 7 };
        int Fireworks(Func<ArrowKind, double>? favour) => Enumerable.Range(0, 400).Count(_ => kinds.Pick("cheeky", 1, rng, favour)?.Id == "firework");
        var plain = Fireworks(null);
        var festive = Fireworks(k => k.Id == "firework" ? 12 : 1);
        Check(festive > plain * 3, $"party: the favoured arrow comes up far more ({plain} -> {festive} of 400)");

        var gull = new CritterWindow();
        AddChild(gull);
        gull.Open(Screen.Position);
        brain.StartFood(gull);
        _body.DiveOnWander = null;
        brain.FoodData.CookieChance = 1;
        var diveSpeed = _body.DiveSpeed;
        _body.DiveSpeed = 3;
        await WaitUntil(() => _body.CanAct && _sprite.Current == "idle", 15);
        bubble.Fade();
        brain.DebugDive("grapes");
        await WaitUntil(() => _body.Diving, 5);
        await WaitUntil(() => !_body.Diving, 30);
        Check(pantry.Count("grapes") == 1 && pantry.Count(FoodData.Cookie) == 1, $"cookie: an extra on top of what she found ({pantry.Total} stashed)");
        _body.DiveSpeed = diveSpeed;
        Check(BodySprite.FoodPicture(FoodData.Cookie) != null && brain.FoodData.Fortunes.Length >= 10, "cookie: its picture and its fortunes load");

        await WaitUntil(() => _body.CanAct && _sprite.Current == "idle", 15);
        var sitSeconds = _body.SitSeconds;                 // she sits on a window, and long enough to finish
        _body.SitSeconds = (60, 60);
        var w = _desk.Open(new DesktopRect(500, 600, 600, 300));
        _desk.Focus(w);
        _body.FollowActiveWindows = true;
        _body.WanderEnabled = true;
        await WaitUntil(() => _body.State == BodyController.BodyState.Perched, 8);
        _body.WanderEnabled = false;
        brain.FoodData.CookieCrack = 0;                    // only when asked here
        bubble.Fade();
        _body.SitDown();
        await WaitUntil(() => _body.Sitting != null && brain.DebugFortune() == "crack!", 10);
        await WaitUntil(() => brain.LastFortune.Length > 0, 20);
        Check(brain.LastFortune.Length > 0 && pantry.Count(FoodData.Cookie) == 0 && bubble.Text.Contains('"'), $"cookie: cracked, and she reads it out ({bubble.Text})");

        _body.StandUp();
        await WaitUntil(() => _body.Sitting == null, 10);
        _body.SitSeconds = sitSeconds;
        _desk.Close(w);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground && _sprite.Current == "idle", 15);
        pantry.Clear();
        bubble.Fade();
        gull.QueueFree();
        popper.QueueFree();
        brain.QueueFree();
        bubble.QueueFree();
        await Delay(0.2);
    }
}
