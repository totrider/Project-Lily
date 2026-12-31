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
    // stealing in one go: the pointer snatched in the middle of a claw line swing, or taken off the cord she reeled it in on
    async Task TestSwingGrab()
    {
        // the click that frees the pointer never reaches the program behind it (the real hook only does what this says)
        var guard = new Lily.Platform.GrabGuard();
        var plain = guard.Press(1, 10) == (false, false);
        guard.On = true;
        var dragged = !guard.Release(1);                                  // it was down before she came: that program must hear it come up
        var freed0 = guard.Press(1, 11) == (true, true);
        guard.On = false;                                                 // she lets go at once, the button is still down
        var waits = !guard.Done(20) && guard.Release(1) && guard.Done(20);
        guard.On = true;
        guard.Press(2, 30);
        guard.On = false;
        var twice = guard.Release(2) && guard.Press(1, 30.2) == (true, false) && guard.Release(1);
        Check(plain && dragged && freed0 && waits && twice && guard.Press(1, 30.5) == (false, false) && !guard.Release(1),
            $"the click that frees the pointer is kept from the program behind it, press and release, and a quick second one too; later ones go through ({plain}, {dragged}, {freed0}, {waits}, {twice})");

        _body.WanderEnabled = false;
        _body.SetWandering(false);
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        var state = new ContractState { Signed = true };
        state.Choices["mischief"] = "gremlin";
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => Screen);
        AddChild(bubble);
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load())
        { UrgeScale = 0, MissChance = 0, FarShotChance = 0, NextArrowChance = 0, HookGetawayChance = 0, PerchHookGetawayChance = 0, SwingGrabChance = 0 };
        AddChild(brain);
        var follow = _body.Pointer;
        var let0 = _desk.Cursor;

        async Task Ready(int x, Vector2I pointer)
        {
            await WaitUntil(() => _body.CanAct && !_body.Hooking, 25);
            _body.AbortWalk();
            _win.Position = new Vector2I(x, GroundY);
            _body.StartOnGround();
            _body.SetWandering(false);
            _desk.SetCursorGrab(false);
            _desk.MoveCursor(pointer.X, pointer.Y);
            _body.Pointer = () => new Vector2I(_desk.Cursor.X, _desk.Cursor.Y);      // the pretend pointer goes where she puts it
            await Delay(0.4);
        }

        // how far the pointer is from her hand, on every frame while she is on the line or in the air with it; when she gets hold of it
        // and when her pose changes (hanging, then falling) it glides into the hand, which takes about a quarter of a second
        var off = new List<(float Px, string Pose)>();
        var settled = 0.0;
        var pose = "";
        void Watch()
        {
            if (!_desk.CursorGrab || !_body.Hooking) { pose = ""; return; }
            if (_body.SmoothHandPose != pose) { pose = _body.SmoothHandPose; settled = 0; }
            settled += GetProcessDeltaTime();
            if (settled > 0.25) off.Add((new Vector2(_desk.Cursor.X, _desk.Cursor.Y).DistanceTo(_body.HandPoint), pose));
        }
        GetTree().ProcessFrame += Watch;

        foreach (var (x, at) in new[] { (100, new Vector2I(900, 520)), (100, new Vector2I(1250, 420)), (1500, new Vector2I(700, 600)), (60, new Vector2I(1500, 500)) })
        {
            await Ready(x, at);
            var clock = System.Diagnostics.Stopwatch.StartNew();
            var said = brain.DebugSwingGrab();
            var ms = clock.Elapsed.TotalMilliseconds;
            await WaitUntil(() => _desk.CursorGrab || !_body.Hooking, 20);
            var onLine = _desk.CursorGrab && _body.Hooking && _body.SwingCaught;
            var where = _body.CentreX;
            await WaitUntil(() => !_body.Hooking, 10);
            await WaitUntil(() => _body.IsChasing || !_desk.CursorGrab, 15);
            var keeps = _desk.CursorGrab && !_body.Hooking;
            await WaitUntil(() => !_desk.CursorGrab, 30);
            await WaitUntil(() => _body.CanAct, 15);
            Check(onLine && keeps && _body.CanAct, $"pointer {Math.Abs(at.X - x - _win.Size.X / 2)} px away: she snatches it on the swing (on the line {onLine}, at x {where}), lands and makes off with it ({keeps}; {said}; planned in {ms:F1} ms)");
        }
        // (at the pouch her arm is moved by a tween, a frame after the pointer: at this test's 4x time that shows as some px)
        // the getaway by the line with a pointer she already has
        await Ready(200, new Vector2I(600, 700));
        brain.HookGetawayChance = 1;
        brain.DebugSteal();
        await WaitUntil(() => _desk.CursorGrab && _body.Hooking, 20);
        await WaitUntil(() => !_desk.CursorGrab, 30);
        brain.HookGetawayChance = 0;
        GetTree().ProcessFrame -= Watch;
        Check(off.Count > 20 && off.All(o => o.Px <= (o.Pose.StartsWith("shootbody") ? 26f : 3f)), $"on the line the pointer sits in her hand all the way (most px off, by pose: {string.Join(", ", off.GroupBy(o => o.Pose).Select(g => $"{g.Key} {g.Max(o => o.Px):F1} in {g.Count()} frames"))})");

        // while she has it, a coin or a few shake loose from it now and then: out of her hand, and never once she has let go
        var coins = new List<(int Copper, float Off, bool Held)>();
        void Coins(int copper, Vector2? at)
        {
            if (brain.LastCoinsFor == "stolen pointer") coins.Add((copper, at is { } p ? p.DistanceTo(new Vector2(_desk.Cursor.X, _desk.Cursor.Y)) : 999, _desk.CursorGrab));
        }
        brain.CoinsEarned += Coins;
        async Task<int> CoinSteal(bool sure, float chance)
        {
            coins.Clear();
            brain.Drack.HoldChance = chance;
            for (var i = 0; i < 6 && (i == 0 || sure && coins.Count == 0); i++)      // (a short dash can be over before the first try)
            {
                await Ready(300, new Vector2I(700, 700));
                if (sure) brain.DebugCoinSteal(); else brain.DebugSteal();
                await WaitUntil(() => _desk.CursorGrab, 20);
                await WaitUntil(() => !_desk.CursorGrab && _body.CanAct, 30);
            }
            return coins.Count;
        }
        var fell = await CoinSteal(true, 0);
        var most = brain.Drack.HoldAmount.Most * brain.CoinBonus + 1;
        Check(fell > 0 && coins.All(c => c.Held && c.Off < 2 && c.Copper >= 1 && c.Copper <= most), $"coins fall out of the pointer while she holds it ({string.Join(", ", coins)})");
        var none = await CoinSteal(false, 0);
        Check(none == 0, $"the sure drops last for that one theft only; otherwise the dice decide ({none})");
        brain.CoinsEarned -= Coins;

        // done with it, she tosses it: an arm swing, then it flies, drops and comes to rest near the ground, free
        async Task Toss()
        {
            await Ready(700, new Vector2I(1000, 700));
            brain.DebugSteal();
            await WaitUntil(() => _body.Tossing, 25);
        }
        await Toss();
        // (watched on every frame: the way up takes a sixteenth of a second at this test's speed)
        var from0 = _desk.Cursor;
        var top = from0.Y;
        void Flight()
        {
            if (!brain.PointerFlung && _body.Tossing) { from0 = _desk.Cursor; top = from0.Y; }
            else top = Math.Min(top, _desk.Cursor.Y);
        }
        GetTree().ProcessFrame += Flight;
        var swung = _body.Tossing && _desk.CursorGrab;
        await WaitUntil(() => brain.PointerFlung, 5);
        var flung = brain.PointerFlung && !_body.Tossing;
        await WaitUntil(() => !brain.PointerFlung, 8);
        GetTree().ProcessFrame -= Flight;
        var rest = _desk.Cursor;
        await WaitUntil(() => _body.IdleOnGround && _sprite.Current == "idle", 10);
        Check(swung && flung && top < from0.Y - 25 && rest.Y > from0.Y + 60 && Math.Abs(rest.X - from0.X) > 80 && !_desk.CursorGrab && _body.CanAct && !_sprite.HoldsNear,
            $"she lets go with a toss: up out of her hand, down and to rest (swing {swung}, flung {flung}, from {from0}, top {top}, rest {rest}; {_sprite.Current})");
        await Toss();
        await WaitUntil(() => brain.PointerFlung, 5);
        _desk.MoveCursor(400, 300);
        await WaitUntil(() => !brain.PointerFlung, 5);
        await Delay(0.3);
        Check(_desk.Cursor == (400, 300) && !_desk.CursorGrab, $"the mouse is moved while it flies: it is the user's at once ({_desk.Cursor})");
        await Toss();
        _desk.UserTakesCursorBack();
        let0 = _desk.Cursor;
        await WaitUntil(() => _body.IdleOnGround && _sprite.Current == "idle", 10);
        Check(!brain.PointerFlung && _desk.Cursor == let0 && _body.CanAct, "a click during the arm swing: she tosses nothing");
        await Toss();
        _body.Sleep();
        await Delay(0.3);
        Check(!_desk.CursorGrab && !_body.Tossing && !brain.PointerFlung, "hidden during the arm swing: it is free");
        _body.Wake();

        // a swing that does not snatch it ends in one movement all the same: a pounce from the air or off the landing, the device not
        // packed away and no turn or run in between
        foreach (var (x, at) in new[] { (100, new Vector2I(1500, 500)), (1500, new Vector2I(300, 600)), (100, new Vector2I(1300, 950)), (60, new Vector2I(1650, 750)) })
        {
            await Ready(x, at);
            var airs = _body.AirPounces;
            var fuss = new HashSet<string>();
            void Between()
            {
                if (_body.Hooking || _desk.CursorGrab) return;
                if (_body.Pouching) fuss.Add("pouch");
                if (_body.IsChasing) fuss.Add("run");
                if (_sprite.Current.StartsWith("turn")) fuss.Add("turn");
            }
            var said = brain.DebugSwingPounce();
            await WaitUntil(() => _body.Hooking, 3);
            GetTree().ProcessFrame += Between;
            await WaitUntil(() => _desk.CursorGrab || !_body.Hooking, 20);
            var clock = System.Diagnostics.Stopwatch.StartNew();
            await WaitUntil(() => _desk.CursorGrab, 20);
            var gap = clock.Elapsed.TotalSeconds * Engine.TimeScale;
            GetTree().ProcessFrame -= Between;
            await WaitUntil(() => _body.IsChasing || _body.Hooking || !_desk.CursorGrab, 15);
            var off2 = _desk.CursorGrab;
            await WaitUntil(() => !_desk.CursorGrab, 30);
            await WaitUntil(() => _body.CanAct, 15);
            Check(said.StartsWith("she swings") && fuss.Count == 0 && gap < 0.3 && off2, $"swinging at a pointer at {at} without snatching it: she springs straight at it ({(_body.AirPounces > airs ? "from the air" : "off the landing")}, {gap:F2} s after the swing, in between: {string.Join(", ", fuss)}; makes off with it {off2}; {said})");
        }
        Check(_body.AirPounces > 0, $"some of those were from the air ({_body.AirPounces})");

        // it moves away while she is on her way: she lands without it, then goes and gets it
        await Ready(100, new Vector2I(1100, 480));
        brain.DebugSwingGrab();
        await WaitUntil(() => _body.State == BodyController.BodyState.Hopping, 10);
        _desk.MoveCursor(60, 1000);                                      // (behind her: anywhere ahead she might still pick it up in passing)
        await WaitUntil(() => !_body.Hooking, 15);
        var missed = !_body.SwingCaught;
        await WaitUntil(() => _desk.CursorGrab, 25);
        Check(missed && _desk.CursorGrab, $"the pointer moved away: she lands without it, then goes and gets it (missed {missed}, got it then {_desk.CursorGrab})");
        _desk.UserTakesCursorBack();
        await WaitUntil(() => _body.CanAct, 15);

        // a click frees it in mid-air; hidden or picked up on the way the theft is over, and she is free for the next one
        await Ready(100, new Vector2I(1000, 480));
        brain.DebugSwingGrab();
        await WaitUntil(() => _desk.CursorGrab, 15);
        _desk.UserTakesCursorBack();
        var let = _desk.Cursor;
        await WaitUntil(() => _body.CanAct && !_body.Hooking, 15);
        await Delay(0.5);
        Check(!_desk.CursorGrab && _desk.Cursor == let, "a click takes the pointer back in the middle of the swing, and she leaves it alone");
        await Ready(100, new Vector2I(1000, 480));
        brain.DebugSwingGrab();
        await WaitUntil(() => _desk.CursorGrab, 15);
        _body.Sleep();
        var freed = !_desk.CursorGrab;
        _body.Wake();
        await Ready(100, new Vector2I(1000, 480));
        brain.DebugSwingGrab();
        await WaitUntil(() => _body.State == BodyController.BodyState.Hopping, 10);
        _body.Sleep();                                                   // before she has it
        _body.Wake();
        await Ready(100, new Vector2I(1000, 480));
        var again = brain.DebugSwingGrab();
        Check(freed && again.StartsWith("she swings"), $"hidden on the way: the pointer is free, and she can do it again ({again})");
        await WaitUntil(() => _desk.CursorGrab, 15);
        _desk.UserTakesCursorBack();

        // where no swing gets to: right beside her, or down at the ground
        await Ready(700, new Vector2I(1000, 480));
        Check(brain.DebugSwingGrab().StartsWith("no swing"), "a pointer close by is not worth a swing");
        await Ready(100, new Vector2I(1000, 1030));
        Check(brain.DebugSwingGrab().StartsWith("no swing"), "a pointer at the ground is out of a swing's reach");

        // the arrow on a cord: a gremlin keeps what she reels in
        async Task Reel()
        {
            for (var i = 0; i < 5; i++)
            {
                await Ready(300, new Vector2I(1000, 500));
                brain.DebugReelSteal();
                await WaitUntil(() => brain.Reeling || brain.LastArrowEvent == "miss" && !brain.CordOut, 20);
                if (brain.Reeling) return;
            }
        }
        await Reel();
        await WaitUntil(() => !brain.CordOut, 20);
        var took = brain.LastArrowEvent == "snatched" && _desk.CursorGrab;
        var from = _body.CentreX;
        await WaitUntil(() => _body.IsChasing || !_desk.CursorGrab || !_body.IdleOnGround && !_body.Shooting, 10);
        var ran = _desk.CursorGrab;
        await WaitUntil(() => !_desk.CursorGrab, 30);
        await WaitUntil(() => _body.CanAct, 15);
        Check(took && ran && Math.Abs(_body.CentreX - from) > 80, $"reeled in on the cord: she takes it and runs off with it ({brain.LastArrowEvent}, held {took}, off with it {ran}, from {from} to {_body.CentreX})");
        await Reel();
        await WaitUntil(() => !brain.CordOut, 20);
        _desk.UserTakesCursorBack();
        await WaitUntil(() => _body.IdleOnGround, 15);
        Check(!_desk.CursorGrab && _body.IdleOnGround && !_body.HurryBow, "a click frees it before she runs: she just puts the bow away");
        state.Choices["mischief"] = "cheeky";
        brain.ReelStealChance = 1;
        for (var i = 0; i < 5; i++)
        {
            await Ready(300, new Vector2I(1000, 500));
            brain.DebugArrow("sucker");
            await WaitUntil(() => brain.Reeling || brain.LastArrowEvent == "miss" && !brain.CordOut, 20);
            if (brain.Reeling) break;
        }
        await WaitUntil(() => !brain.CordOut, 20);
        Check(brain.LastArrowEvent == "reeled" && !_desk.CursorGrab, $"cheeky only lands it and lets go ({brain.LastArrowEvent})");

        await WaitUntil(() => _body.IdleOnGround, 15);
        _body.Pointer = follow;
        brain.QueueFree();
        bubble.QueueFree();
        await Delay(0.3);
        _body.AbortWalk();
        _win.Position = new Vector2I(700, GroundY);
        _body.StartOnGround();
    }
}
