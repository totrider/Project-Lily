using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;

namespace Lily.App;

public partial class AppQuietTest
{
    // the hoard thief: a magpie makes off with a spare; she runs it down, or a click shoos it, or it gets away with the thing
    async Task TestThief()
    {
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        _body.AbortWalk();
        _win.Position = new Vector2I(900, GroundY);
        _body.StartOnGround();
        await Delay(0.2);

        const string havePath = "user://thief_selftest_collection.json";
        if (FileAccess.FileExists(havePath)) DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(havePath));
        var have = new Collection(havePath);
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://thief_selftest_contract.json");
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { Collection = have, UrgeScale = 0, RemarkChance = 0 };
        AddChild(brain);
        var bird = new CritterWindow();
        AddChild(bird);
        bird.Open(Screen.Position);
        brain.StartThief(bird);

        async Task Calm()
        {
            await WaitUntil(() => bird.Now == CritterWindow.Doing.Away && _body.IdleOnGround && !_body.Wielding, 30);
            bubble.Fade();
        }

        Check(brain.DebugThief().Contains("nothing") && brain.ThiefLoot == null, "nothing to take: no magpie comes");
        have.Add("ruby");
        have.Add("ruby");
        brain.DebugThief();
        Check(brain.ThiefLoot?.Id == "ruby" && bird.Now == CritterWindow.Doing.Arriving, "a magpie comes for the spare");
        await WaitUntil(() => bird.Carrying, 20);
        Check(bird.Carrying && have.Count("ruby") == 2, "it takes it up, and it is still hers");
        bird.Click();
        Check(brain.LastThief == "helped" && brain.ThiefLoot == null && have.Count("ruby") == 2 && have.Count("grey_feather") == 1,
            $"a click shoos it: she keeps the thing and gets a feather ({brain.LastThiefLine})");
        await Calm();

        brain.DebugThief();
        await WaitUntil(() => bird.Carrying, 20);
        // held where it cannot reach the edge: she must run it down
        var away = bird.Feet.X < _body.CentreX ? -200 : 200;
        bird.Run(bird.Feet.X + away, 8);
        await WaitUntil(() => brain.ThiefLoot == null, 30);
        Check(brain.LastThief == "caught" && have.Count("ruby") == 2, $"she runs it down and has it back ({brain.LastThief}: {brain.LastThiefLine})");
        await Calm();

        brain.DebugThief();
        await WaitUntil(() => bird.Carrying, 20);
        var taken = brain.ThiefLoot!.Id;
        var before = have.Count(taken);
        bird.Run(bird.Feet.X + 5, 500);
        await WaitUntil(() => brain.ThiefLoot == null, 10);
        Check(brain.LastThief == "lost" && have.Count(taken) == before - 1, $"one that gets away takes it for good ({brain.LastThiefLine})");
        await Calm();

        bird.QueueFree();
        brain.QueueFree();
        bubble.QueueFree();
        have.Clear();
    }
}
