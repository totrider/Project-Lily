using System;
using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;

namespace Lily.App;

public partial class AppQuietTest
{
    // the December presents: one a day up to the 24th, missed ones wait; she and the user open them together with clicks; what is
    // inside goes into her collection when the box flies open, and only then is the day used up
    async Task TestPresents()
    {
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        _body.AbortWalk();
        _win.Position = new Vector2I(300, GroundY);
        _body.StartOnGround();
        await Delay(0.2);

        const string logPath = "user://presents_selftest.json", havePath = "user://presents_selftest_collection.json";
        foreach (var path in new[] { logPath, havePath })
            if (FileAccess.FileExists(path)) DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(path));
        var finds = Finds.Load();
        var presents = Presents.Load();
        var dice = new RandomNumberGenerator { Seed = 5 };

        Check(presents.Wraps.Append(presents.SpecialWrap).All(w => BodySprite.FindPicture($"present_{w}") != null && BodySprite.FindPicture($"present_{w}_open") != null),
            "every wrapping has a closed and an open picture");
        var log = new PresentLog(logPath);
        var early = new DateTime(2026, 11, 1);
        Check(log.Owed(presents, new DateTime(2026, 11, 30), early).Count == 0 && log.Owed(presents, new DateTime(2026, 12, 3), early).SequenceEqual(new[] { 1, 2, 3 })
            && log.Owed(presents, new DateTime(2026, 12, 30), early).Count == 24,
            "none in November, three by the 3rd of December, 24 after Christmas Eve");
        var tenth = new DateTime(2026, 12, 10);
        Check(log.Owed(presents, tenth, tenth).SequenceEqual(new[] { 10 }) && log.Owed(presents, new DateTime(2026, 12, 12), tenth).SequenceEqual(new[] { 10, 11, 12 })
            && log.Owed(presents, new DateTime(2027, 12, 3), tenth).Count == 3 && log.Owed(presents, new DateTime(2026, 12, 28), new DateTime(2026, 12, 26)).Count == 0,
            "none from before her birthday; the next year counts from the 1st again");
        log.Mark(2026, 2);
        Check(new PresentLog(logPath).Owed(presents, new DateTime(2026, 12, 3), early).SequenceEqual(new[] { 1, 3 })
            && new PresentLog(logPath).Owed(presents, new DateTime(2027, 12, 3), early).Count == 3,
            "an opened day is remembered, and a new year starts again");
        var daily = Enumerable.Range(1, 23).SelectMany(d => presents.Loot(finds, d, dice.Randf)).ToList();
        var big = presents.Loot(finds, presents.SpecialDay, dice.Randf);
        Check(daily.Count == 23 && big.Count == presents.SpecialCount && big[^1].Rarity == 4 && big.Count(f => f.Rarity >= 3) >= 3
            && daily.Concat(big).All(f => !f.Junk && !f.Made),
            $"a day holds one find, the big box {big.Count} with the best last ({string.Join(", ", big.Select(f => f.Id))})");

        log.Forget();
        var bubble = new Lily.Behavior.SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var collection = new Collection(havePath);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://presents_selftest_contract.json");
        state.Signed = true;
        state.SignedAt = "2026-11-01 12:00:00";
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load())
            { Finds = finds, Collection = collection, Presents = presents, PresentLog = log, PresentClock = () => new DateTime(2026, 12, 2), UrgeScale = 0, RemarkChance = 0 };
        AddChild(brain);
        var pile = new PresentPile(brain, _body, _desk);
        AddChild(pile);
        _body.DigSpeed = 3;
        await Delay(0.4);
        Check(pile.Window.Active && pile.Window.Count == 2, $"on the 2nd two presents wait ({pile.Window.Count})");

        Check(new[] { 2, 10, 24 }.All(n => PresentWindow.ShownRect(n).Encloses(PresentWindow.LabelRect(n))), $"the number above the pile is not clipped ({PresentWindow.LabelRect(24)} in {PresentWindow.ShownRect(24)})");

        pile.Click();
        Check(pile.LastClick == "come", $"a click from across the screen: she comes over ({pile.LastClick})");
        await WaitUntil(() => Math.Abs(_body.MiddleX - pile.Window.SpotX) <= brain.PresentReach && _sprite.Current == "idle", 30);
        Check(Math.Abs(_body.MiddleX - pile.Window.SpotX) <= brain.PresentReach && collection.Total == 0, "she stands by it, and nothing is opened yet");

        // picked up before the box flies open: it is still waiting
        pile.Click();
        Check(pile.LastClick == "open" && brain.Unwrapping && pile.Window.Count == 1, $"the next click opens it, and it leaves the pile ({pile.LastClick})");
        _body.BeginCarry();
        _body.EndCarry();
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground && _sprite.Current == "idle", 10);
        Check(!brain.Unwrapping && brain.PresentsOwed.Count == 2 && collection.Total == 0, "cut short before it opened: it waits again, and nothing is lost");

        for (var day = 1; day <= 2; day++)
        {
            await WaitUntil(() => pile.Window.Active, 5);
            pile.Click();
            if (pile.LastClick == "come")
            {
                await WaitUntil(() => Math.Abs(_body.MiddleX - pile.Window.SpotX) <= brain.PresentReach && _sprite.Current == "idle", 30);
                pile.Click();
            }
            await WaitUntil(() => _body.DigOpened, 20);
            Check(brain.LastPresent?.Day == day && collection.Total == day, $"December {day}'s is opened, the oldest first ({collection.Total} in her collection)");
            await WaitUntil(() => !_body.Digging, 40);
        }
        await Delay(0.2);
        Check(brain.PresentsOwed.Count == 0 && !pile.Window.Active, "none left: the pile is gone");

        // the big box takes several pulls and everything comes out
        brain.DebugSpecialPresent();
        await Delay(0.4);
        var had = collection.Total;
        pile.Click();
        if (pile.LastClick == "come")
        {
            await WaitUntil(() => Math.Abs(_body.MiddleX - pile.Window.SpotX) <= brain.PresentReach && _sprite.Current == "idle", 30);
            pile.Click();
        }
        for (var i = 1; i < presents.SpecialTugs; i++)
        {
            Check(pile.LastClick == "tug" && collection.Total == had, $"the big box: pull {i} ({pile.LastClick})");
            pile.Click();
        }
        Check(pile.LastClick == "open", $"the last pull opens it ({pile.LastClick})");
        await WaitUntil(() => _body.DigLooted == 2, 60);
        Check(_body.InScene && !_body.Grab() && _body.Digging, "the big box is a scene: she cannot be picked up while she unpacks it");
        _body.LetGo();
        await WaitUntil(() => !_body.Digging, 90);
        Check(!_body.InScene, "and it ends with the last thing");
        Check(_body.DigLooted == presents.SpecialCount && collection.Total == had + presents.SpecialCount,
            $"all {presents.SpecialCount} things come out ({_body.DigLooted})");
        brain.DebugPresentDay(0);
        Check(brain.PresentsOwed.Count == 0, "the pretend day used up no real present");

        _body.DigSpeed = 1;
        bubble.Fade();
        pile.Window.Clear();
        pile.QueueFree();
        brain.QueueFree();
        bubble.QueueFree();
        collection.Clear();
        log.Forget();
    }
}
