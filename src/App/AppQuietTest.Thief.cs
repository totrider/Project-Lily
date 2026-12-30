using System.Linq;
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
        const string pantryPath = "user://thief_selftest_pantry.json";
        if (FileAccess.FileExists(pantryPath)) DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(pantryPath));
        var pantry = new Pantry(pantryPath);
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { Collection = have, Pantry = pantry, UrgeScale = 0, RemarkChance = 0 };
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

        foreach (var kind in new[] { "magpie", "seagull", "squirrel" })
            Check(new[] { "stand", "peck", "fly1", "fly2", "fly3" }.All(p => BodySprite.CritterPicture(kind, p) is { } picture
                    && CritterWindow.BeakOf(kind, p) is var at && at.X > 12 && at.X < picture.GetWidth() / 2f && at.Y < 0 && at.Y > -picture.GetHeight()),
                $"the {kind} has every pose, and its bill is inside the picture in each");
        Check(brain.DebugThief().Contains("nothing") && brain.ThiefLoot == null, "nothing to take: no magpie comes");
        have.Add("ruby");
        have.Add("ruby");
        brain.DebugThief();
        Check(brain.ThiefLoot?.Id == "ruby" && bird.Now == CritterWindow.Doing.Swooping, "a magpie comes for the spare");
        await WaitUntil(() => bird.Carrying, 20);
        var off = Mathf.Abs(bird.Feet.X - _body.CentreX);
        Check(bird.Carrying && off < 40 * BodySprite.ArtScale && have.Count("ruby") == 2, $"it snatches it at her side ({off:0} px), and it is still hers");
        await WaitUntil(() => bird.Now == CritterWindow.Doing.Running, 20);
        var lead = Mathf.Abs(bird.Feet.X - _body.CentreX);
        Check(bird.Now == CritterWindow.Doing.Running && bird.Feet.Y >= Screen.End.Y - 1, $"lands nearby and runs on foot ({lead:0} px from her)");
        await WaitUntil(() => bird.CatchBox.HasPoint(bird.Feet), 5);
        var (box, a) = (bird.CatchBox, BodySprite.ArtScale);
        Check(box.HasPoint(bird.Feet + new Vector2(-38, -12) * a) && box.HasPoint(bird.Feet + new Vector2(38, -12) * a) && box.HasPoint(bird.Feet + new Vector2(0, -50) * a),
            $"a near miss counts as a hit on it ({box.Size.X:0} x {box.Size.Y:0} px)");
        bird.Click();
        await Delay(0.1);
        Check(bird.Now != CritterWindow.Doing.Leaving || bird.CatchBox.Encloses(box), "a second click on the same spot still goes to the bird, not to what is behind it");
        Check(brain.LastThief == "helped" && brain.ThiefLoot == null && have.Count("ruby") == 2 && brain.LastThiefDrop != "" && have.Count(brain.LastThiefDrop) + pantry.Stock(brain.LastThiefDrop) == 1,
            $"a click shoos it: she keeps the thing and gets what it leaves behind, {brain.LastThiefDrop} ({brain.LastThiefLine})");
        await Calm();

        brain.ThiefDrops.Clear();
        brain.ThiefDrops["egg"] = 1;
        var eggs = pantry.Stock("egg");
        brain.DebugThief();
        await WaitUntil(() => bird.Now == CritterWindow.Doing.Running, 20);
        // held where it cannot reach the edge: she must run it down
        var away = bird.Feet.X < _body.CentreX ? -200 : 200;
        bird.Run(bird.Feet.X + away, 8);
        await WaitUntil(() => brain.ThiefLoot == null, 30);
        Check(brain.LastThief == "caught" && have.Count("ruby") == 2, $"she runs it down and has it back ({brain.LastThief}: {brain.LastThiefLine})");
        Check(brain.LastThiefDrop == "egg" && pantry.Stock("egg") == eggs + 1 && have.Count("egg") == 0, "an egg it leaves goes to her ingredients");
        await Calm();

        brain.DebugThief();
        await WaitUntil(() => bird.Now == CritterWindow.Doing.Running, 20);
        var taken = brain.ThiefLoot!.Id;
        var before = have.Count(taken);
        bird.Run(bird.Feet.X + 5, 500);
        await WaitUntil(() => brain.ThiefLoot == null, 10);
        Check(brain.LastThief == "lost" && have.Count(taken) == before - 1, $"one that gets away takes it for good ({brain.LastThiefLine})");
        await Calm();

        // an acorn in her larder: a squirrel comes for it, on foot
        have.Add("ruby");
        have.Add("ruby");
        brain.SquirrelChance = 0;
        brain.DebugThief();
        Check(!brain.ThiefIsSquirrel, "without an acorn it is the magpie");
        await WaitUntil(() => bird.Carrying, 20);
        bird.Click();
        await Calm();
        brain.DebugSquirrel();
        Check(brain.ThiefIsSquirrel && brain.ThiefLoot?.Id == "acorn" && pantry.Stock("acorn") == 1, "with one, a squirrel comes for the acorn");
        var highest = Screen.End.Y - 0f;
        while (!bird.Carrying && brain.ThiefLoot != null) { highest = Mathf.Min(highest, bird.Feet.Y); await Delay(0.02); }
        Check(bird.Carrying && highest > Screen.End.Y - 60 * BodySprite.ArtScale, $"it keeps to the ground and leaps at her side ({Screen.End.Y - highest:0} px up at most)");
        await WaitUntil(() => bird.Now == CritterWindow.Doing.Running, 20);
        bird.Click();
        Check(brain.LastThief == "helped" && pantry.Stock("acorn") == (brain.LastThiefDrop == "acorn" ? 2 : 1), $"a click and she keeps it ({brain.LastThiefLine})");
        await Calm();
        while (pantry.Stock("acorn") > 1) pantry.TakeStock("acorn");
        brain.DebugSquirrel();
        await WaitUntil(() => bird.Now == CritterWindow.Doing.Running, 20);
        bird.Run(bird.Feet.X + 5, 500);
        await WaitUntil(() => brain.ThiefLoot == null, 10);
        Check(brain.LastThief == "lost" && pantry.Stock("acorn") == 0, $"one that gets away has the acorn for good ({brain.LastThiefLine})");
        await Calm();

        // her urge to go for the pointer is up while she chases: the thief comes first
        have.Add("ruby");
        have.Add("ruby");
        state.Signed = true;
        state.Choices["mischief"] = "gremlin";
        brain.DebugThief();
        await WaitUntil(() => _body.IsChasing, 20);
        brain.MinGapSeconds = 0;
        brain.UrgeScale = 1_000_000;
        await Delay(0.1);
        brain.CheckUrges();
        brain.UrgeScale = 0;
        Check(_body.IsChasing && brain.ThiefLoot != null, "no new idea of her own while she is after it");

        // picked up and put down again while it still runs: she takes the chase up again
        var ahead = bird.Feet.X < _body.CentreX ? -200 : 200;
        bird.Run(bird.Feet.X + ahead, 8);
        _pointer = new Vector2I(_body.CentreX, GroundY);
        _body.BeginCarry();
        await Delay(0.5);
        _body.EndCarry();
        await WaitUntil(() => brain.ThiefLoot == null, 30);
        Check(brain.LastThief == "caught", $"put down again, she goes after it again ({brain.LastThief})");
        await Calm();

        bird.QueueFree();
        brain.QueueFree();
        bubble.QueueFree();
        have.Clear();
    }
}
