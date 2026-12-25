using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;

namespace Lily.App;

public partial class AppQuietTest
{
    // expeditions: away long enough, she walks off and leaves a sign; back again, she comes home with a sack and a tale
    async Task TestExpedition()
    {
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        _body.AbortWalk();
        _win.Position = new Vector2I(900, GroundY);
        _body.StartOnGround();
        await Delay(0.2);

        const string havePath = "user://expedition_selftest_collection.json";
        if (FileAccess.FileExists(havePath)) DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(havePath));
        var have = new Collection(havePath);
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://expedition_selftest_contract.json");
        var idle = 0.0;
        var gone = false;
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { Collection = have, UrgeScale = 0, RemarkChance = 0, IdleFor = () => idle, Vanish = v => gone = v };
        AddChild(brain);
        var sign = new SignWindow();
        AddChild(sign);
        sign.Open(Screen.Position);
        brain.StartExpeditions(sign);

        await Delay(6);
        Check(brain.Trip == Brain.Expedition.Home, "while the user is about she stays home");

        brain.ExpeditionItemSeconds = 3;
        idle = 3600 * 2;
        await WaitUntil(() => brain.Trip == Brain.Expedition.Out, 90);
        Check(brain.Trip == Brain.Expedition.Out && gone && _body.Asleep && sign.Standing, $"away long enough: she walks off and leaves a sign ({brain.LastExpeditionLine})");
        idle = 0;
        await WaitUntil(() => sign.Shows.Found > 1, 30);
        Check(brain.Trip == Brain.Expedition.Out && sign.Shows.Found > 1 && sign.Shows.Room == 12,
            $"the user being about does not call her back, and the sign fills ({sign.Shows.Found} of {sign.Shows.Room})");
        await WaitUntil(() => brain.Trip == Brain.Expedition.Home, 120);
        Check(!gone && !_body.Asleep && !sign.Standing, "her sack full, she comes home by herself and the sign is gone");
        await WaitUntil(() => brain.LastHaul.Count > 0 && brain.LastHaul.GroupBy(f => f.Id).All(g => have.Count(g.Key) >= g.Count()), 90);
        Check(brain.LastHaul.Count == 12 && brain.LastHaul.GroupBy(f => f.Id).All(g => have.Count(g.Key) == g.Count()), $"a full sack of twelve ({brain.LastHaul.Count})");
        await WaitUntil(() => _body.IdleOnGround && !_body.Digging, 90);
        bubble.Fade();

        idle = 3600;
        await Delay(11);
        Check(brain.Trip == Brain.Expedition.Home, "not again so soon");

        idle = 0;
        brain.ExpeditionItemSeconds = 3600;
        brain.DebugExpedition();
        await WaitUntil(() => brain.Trip == Brain.Expedition.Out, 90);
        sign.Click();
        Check(brain.Trip != Brain.Expedition.Out && !gone, "a click on the sign calls her home");
        await WaitUntil(() => brain.Trip == Brain.Expedition.Home && _body.IdleOnGround && !_body.Digging, 90);
        Check(brain.LastHaul.Count == 1, "called back at once: one thing");

        sign.QueueFree();
        brain.QueueFree();
        bubble.QueueFree();
        have.Clear();
    }
}
