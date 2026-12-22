using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;
using Lily.Platform;

namespace Lily.App;

public partial class AppQuietTest
{
    // window traps: rigged while she stands on a window; moving or closing it springs them; still on it she is caught
    async Task TestTraps()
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
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://traps_selftest_contract.json");
        state.Signed = true;
        state.Choices["mischief"] = "angelic";
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0 };
        AddChild(brain);
        var trap = new TrapWindow { Speed = 3 };
        AddChild(trap);
        trap.Open(Screen.Position);
        brain.StartTraps(trap);

        var rect = new DesktopRect(Screen.Position.X + 300, Screen.End.Y - 400, 700, 300);
        var window = _desk.Open(rect);
        async Task<bool> GetUp()
        {
            await WaitUntil(() => _body.State == BodyController.BodyState.Ground && _sprite.Current == "idle", 15);
            _win.Position = new Vector2I(rect.X + 200, GroundY);
            var up = _body.PerchOn(window, false);
            await Delay(0.3);
            bubble.Fade();
            return up;
        }

        Check(await GetUp(), "she stands on a window");
        Check(brain.DebugTrap("bucket").Contains("Cheeky") && !brain.TrapArmed, "angelic, she sets no traps");
        state.Choices["mischief"] = "cheeky";
        brain.DebugTrap("bucket");
        await WaitUntil(() => brain.TrapArmed, 10);
        Check(brain.TrapArmed && brain.TrapKindArmed == "bucket" && trap.Foot.Y == rect.Y && trap.Foot.X > rect.X && trap.Foot.X < rect.Right,
            $"cheeky, she rigs a bucket on its top edge ({trap.Foot})");
        _desk.Move(window, rect with { X = rect.X + 3 });
        Check(brain.TrapArmed, "a nudge does not spring it");
        _desk.Move(window, rect with { X = rect.X + 120 });
        Check(!brain.TrapArmed && brain.LastTrapCaughtHer == true && brain.LastTrapLine.Length > 0, $"moved while she stands on it: she is caught ({brain.LastTrapLine})");
        await WaitUntil(() => !trap.Active, 15);
        Check(!trap.Active, "and it is gone when it has sprung");
        _desk.Move(window, rect);

        Check(await GetUp(), "up again");
        brain.DebugTrap("popper");
        await WaitUntil(() => brain.TrapArmed, 10);
        _body.Fall();
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground && _sprite.Current == "idle", 15);
        _desk.Close(window);
        Check(!brain.TrapArmed && brain.LastTrapCaughtHer == false, $"closed after she left: she is delighted ({brain.LastTrapLine})");
        await WaitUntil(() => !trap.Active, 15);

        window = _desk.Open(rect);
        Check(await GetUp(), "a new window");
        brain.DebugTrap("popper");
        await WaitUntil(() => brain.TrapArmed, 10);
        brain.DebugPackTrap();
        Check(!brain.TrapArmed && !trap.Active, "she can take it down");

        _desk.Close(window);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground && _sprite.Current == "idle", 15);
        bubble.Fade();
        trap.QueueFree();
        brain.QueueFree();
        bubble.QueueFree();
    }
}
