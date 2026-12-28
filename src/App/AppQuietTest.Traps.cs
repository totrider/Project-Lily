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
            await WaitUntil(() => _body.State is BodyController.BodyState.Ground or BodyController.BodyState.Perched && _sprite.Current == "idle", 15);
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
        Check(await GetUp(), "up for a third");
        _pointer = Screen.Position;
        brain.DebugTrap("popper");
        await WaitUntil(() => brain.TrapArmed, 10);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground && _sprite.Current == "idle", 15);
        Check(brain.TrapArmed && _body.Perch.IsNone && _body.OffLimits(window), "she hops off her own trap and keeps off that window");
        await Delay(0.4);
        Check(brain.TrapArmed, "a pointer elsewhere leaves it alone");
        _pointer = trap.Foot - new Vector2I(0, 20);
        await WaitUntil(() => !brain.TrapArmed, 5);
        Check(!brain.TrapArmed && brain.LastTrapCaughtHer == false, $"pointing at it springs it ({brain.LastTrapLine})");
        _pointer = Screen.Position;
        await WaitUntil(() => !trap.Active, 15);
        _desk.Close(window);

        // the ones that throw are also set off by a click anywhere in the window
        brain.TrapClickDelay = 0;
        foreach (var kind in new[] { "pie", "bucket", "balloon" })
        {
            window = _desk.Open(rect);
            Check(await GetUp(), "up for a throwing one");
            brain.DebugTrap(kind);
            await WaitUntil(() => brain.TrapArmed, 10);
            await WaitUntil(() => _body.State == BodyController.BodyState.Ground && _sprite.Current == "idle", 15);
            Check(_desk.ClickWatch, $"with the {kind} set, clicks are watched");
            var far = new Vector2I(trap.Foot.X < rect.X + rect.Width / 2 ? rect.Right - 20 : rect.X + 20, rect.Y + 250);
            _desk.Click(new WindowId(window.Value + 1000), far.X, far.Y);
            Check(brain.TrapArmed, "a click in another window does not set it off");
            _desk.Click(window, far.X, far.Y);
            Check(!brain.TrapArmed && trap.Springing && brain.LastTrapCaughtHer == false, $"a click across the window does ({brain.LastTrapLine})");
            Check(!_desk.ClickWatch, "and clicks are no longer watched");
            _pointer = Screen.Position;
            await WaitUntil(() => !trap.Active, 15);
            _desk.Close(window);
        }

        // and the pointer passing over one still sets it off, as does a click right beside it
        foreach (var byClick in new[] { false, true })
        {
            window = _desk.Open(rect);
            Check(await GetUp(), "up for a throwing one again");
            _pointer = Screen.Position;
            brain.DebugTrap("pie");
            await WaitUntil(() => brain.TrapArmed, 10);
            await WaitUntil(() => _body.State == BodyController.BodyState.Ground && _sprite.Current == "idle", 15);
            await Delay(0.4);
            if (byClick) _desk.Click(window, trap.Foot.X + 30, trap.Foot.Y + 30);
            else _pointer = trap.Foot - new Vector2I(0, 20);
            await WaitUntil(() => !brain.TrapArmed, 5);
            Check(!brain.TrapArmed && brain.LastTrapCaughtHer == false, byClick ? "a click close by sets the pie off" : "so does the pointer on it");
            _pointer = Screen.Position;
            await WaitUntil(() => !trap.Active, 15);
            _desk.Close(window);
        }

        window = _desk.Open(rect);
        Check(await GetUp(), "a new window");
        brain.DebugTrap("popper");
        await WaitUntil(() => brain.TrapArmed, 10);
        brain.DebugPackTrap();
        Check(!brain.TrapArmed && !trap.Active, "she can take it down");

        foreach (var kind in new[] { "bucket", "popper", "jack", "pie", "balloon" })
        {
            Check(BodySprite.TrapPicture(kind) != null && (kind == "popper" || BodySprite.TrapPicture(kind, 2) != null), $"the {kind} has its art");
            Check(await GetUp(), "up once more");
            brain.DebugTrap(kind);
            await WaitUntil(() => brain.TrapArmed, 10);
            Check(brain.TrapKindArmed == kind, $"she rigs the {kind}");
            _desk.Move(window, rect with { X = rect.X + 120 });
            Check(!brain.TrapArmed && trap.Springing && brain.LastTrapLine.Length > 0, $"and it springs ({brain.LastTrapLine})");
            await WaitUntil(() => !trap.Active, 15);
            Check(!trap.Active, "and is gone afterwards");
            _desk.Move(window, rect);
        }

        _desk.Close(window);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground && _sprite.Current == "idle", 15);
        bubble.Fade();
        trap.QueueFree();
        brain.QueueFree();
        bubble.QueueFree();
    }
}
