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

public partial class AppQuietTest
{
    // a claw line swing brings her down where she wants to be, not far past it
    async Task TestSwingAim()
    {
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.StowAfterHook = false;

        async Task<int> Swing(int x, int to)
        {
            await WaitUntil(() => _body.CanAct && !_body.Hooking && !_body.Tumbling, 25);
            _win.Position = new Vector2I(x, GroundY);
            _body.StartOnGround();
            await Delay(0.2);
            var target = _body.CentreX + to;
            if (!_body.HookSwingTo(target)) return 9999;
            await WaitUntil(() => !_body.Hooking, 20);
            return (_body.CentreX - target) * Math.Sign(to);
        }
        var before = new List<int>();
        var now = new List<int>();
        foreach (var (x, to) in new[] { (60, 900), (60, 1050), (60, 1300), (60, 1500), (1560, -950), (1560, -1200) })
        {
            _body.HookAimsLanding = false;
            before.Add(await Swing(x, to));
            _body.HookAimsLanding = true;
            now.Add(await Swing(x, to));
        }
        Check(now.All(o => Math.Abs(o) < 110), $"a swing comes down where she wants to be (px past it: {string.Join(", ", now)}; the old way {string.Join(", ", before)})");

        // from a high window: flung along the cord, and let go in time
        var offs = new List<int>();
        foreach (var aims in new[] { false, true })
        {
            await WaitUntil(() => _body.CanAct && !_body.Hooking && !_body.Tumbling, 25);
            _body.HookAimsLanding = aims;
            var w = _desk.Open(new DesktopRect(60, 260, 500, 500));
            _win.Position = new Vector2I(150, GroundY);
            _body.StartOnGround();
            _body.PerchOn(w, false);
            var goal = _body.CentreX + 1100;
            var flung = _body.HookSwingTo(goal);
            await WaitUntil(() => !_body.Hooking, 20);
            offs.Add(flung ? _body.CentreX - goal : 9999);
            _desk.Close(w);
        }
        Check(Math.Abs(offs[1]) < 160, $"flung off a high window she comes down there too ({offs[1]} px past it; the old way {offs[0]})");
        await WaitUntil(() => _body.CanAct && !_body.Tumbling, 15);

        // after the pointer: it slips away just before she gets there. She must not sail far past it, nor shoot the line again to come back
        var state = new ContractState { Signed = true };
        state.Choices["mischief"] = "gremlin";
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => Screen);
        AddChild(bubble);
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load())
        { UrgeScale = 0, MissChance = 0, FarShotChance = 0, HookGetawayChance = 0, PerchHookGetawayChance = 0, SwingGrabChance = 0 };
        AddChild(brain);
        var follow = _body.Pointer;
        _body.Pointer = () => new Vector2I(_desk.Cursor.X, _desk.Cursor.Y);
        var seen = new List<string>();
        var good = true;
        foreach (var aims in new[] { false, true })
            foreach (var (x, at, to) in new[] { (60, new Vector2I(850, 560), new Vector2I(850, 820)), (60, new Vector2I(1000, 480), new Vector2I(760, 700)), (1560, new Vector2I(900, 520), new Vector2I(1000, 860)) })
            {
                await WaitUntil(() => _body.CanAct && !_body.Hooking, 25);
                _body.AbortWalk();
                _body.HookAimsLanding = aims;
                _win.Position = new Vector2I(x, GroundY);
                _body.StartOnGround();
                _body.SetWandering(false);
                _desk.SetCursorGrab(false);
                _desk.MoveCursor(at.X, at.Y);
                await Delay(0.3);
                var side = Math.Sign(at.X - _body.CentreX);
                var said = brain.DebugSwingGrab();
                await WaitUntil(() => _body.State == BodyController.BodyState.Hopping, 10);
                await Delay(0.25);
                _desk.MoveCursor(to.X, to.Y);
                var past = -9999;
                var lines = 1;
                var line = true;
                var until = Time.GetTicksMsec() + 15000;
                while (!_desk.CursorGrab && Time.GetTicksMsec() < until)
                {
                    past = Math.Max(past, (_body.CentreX - to.X) * side);
                    if (_body.Hooking && !line) lines++;
                    line = _body.Hooking;
                    await Delay(0.01);
                }
                var got = _desk.CursorGrab;
                seen.Add($"{(aims ? "now" : "old")} {past} px past, {lines} line(s), got it {got}");
                if (aims) good &= got && lines == 1 && past < 480 && said.StartsWith("she swings");
                _desk.UserTakesCursorBack();
            }
        Check(good, $"the pointer slips away at the last moment: she lets go in time and gets it all the same ({string.Join("; ", seen)})");
        _body.HookAimsLanding = true;

        await WaitUntil(() => _body.IdleOnGround, 15);
        _body.Pointer = follow;
        _body.StowAfterHook = true;
        brain.QueueFree();
        bubble.QueueFree();
        await Delay(0.3);
        _body.AbortWalk();
        _win.Position = new Vector2I(700, GroundY);
        _body.StartOnGround();
    }
}
