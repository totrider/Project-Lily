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
    // however much she has to say about a thing, her speech bubble never covers it
    async Task TestBubbleRoom()
    {
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        _body.AbortWalk();
        _win.Position = new Vector2I(900, GroundY);
        _body.StartOnGround();
        await Delay(0.2);
        const string path = "user://bubbleroom_selftest.json";
        var collection = new Collection(path);
        collection.Clear();
        var state = new ContractState();
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => Screen);
        AddChild(bubble);
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { Collection = collection, ThrowChance = 0 };
        AddChild(brain);
        await Delay(0.1);
        _body.PropSpeed = 2;
        _body.DigSpeed = 2;
        var most = string.Join(" ", Enumerable.Repeat("I have a great deal to tell you about this one.", 7));
        Rect2I Box() => new(bubble.Position, bubble.Size);
        bool Clear() => _body.ShownThing() is { } thing && !Box().Intersects(thing) && Screen.Encloses(Box());

        // over her head, with a tall hat on (the bubble was made before she dressed)
        var plain = BodySprite.Headroom;
        Check(_sprite.SetOutfit("halloween") && BodySprite.Headroom > plain, $"she wears a tall hat (headroom {BodySprite.Headroom}, her own {plain})");
        brain.DebugDig("ruby");
        await WaitUntil(() => _sprite.FindShowing, 30);
        await WaitUntil(() => brain.LastFind != null, 20);
        var over = _win.Position.Y + _sprite.FindPosition.Y - _sprite.FindHalf.Y;
        Check(bubble.Showing && bubble.BottomY <= over, $"a tall hat: the bubble is above the find (ends at {bubble.BottomY}, the find starts at {over:0})");
        bubble.Say(most, 5);
        await Delay(0.1);
        Check(Clear() && !bubble.Aside, $"a very long line without a lift goes above it as well ({Box()}, the thing {_body.ShownThing()})");
        await WaitUntil(() => !_body.Digging, 40);
        _sprite.SetOutfit("own");
        bubble.Fade();
        await Delay(0.4);

        // held out on her hand, with her head just under the top of the screen, in the middle and at both ends of it
        foreach (var x in new[] { 700, 0, Screen.End.X - 500 })
        {
            var w = _desk.Open(new DesktopRect(x, BodySprite.Headroom + 6, 500, 500));
            Check(_body.PerchOn(w), "she stands on a window near the top of the screen");
            await WaitUntil(() => _body.CanAct, 10);
            await Delay(0.5);
            brain.DebugProp("meteorite");
            await WaitUntil(() => _body.PropHeldUp, 15);
            Check(_body.PropHeldUp && _body.ShownThing() != null, "she holds a thing out on her hand");
            bubble.Say(most, 5);
            await Delay(0.1);
            Check(Clear() && bubble.Aside && !bubble.TailOut, $"no room above: the long line stands beside her, on the screen ({Box()}, the thing {_body.ShownThing()})");
            await WaitUntil(() => !_body.Propping, 20);
            bubble.Say("Short.");
            Check(!bubble.Aside && bubble.TailOut, "the next line is over her head again");
            bubble.Fade();
            await Delay(0.4);
            _body.AbortWalk();
            _desk.Close(w);
            await WaitUntil(() => _body.State == BodyController.BodyState.Ground && _body.CanAct, 10);
        }

        collection.Clear();
        _body.PropSpeed = 1;
        _body.DigSpeed = 1;
        brain.QueueFree();
        bubble.QueueFree();
    }
}
