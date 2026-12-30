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
        await WaitUntil(() => _body.PropHeldUp, 60);
        Check(brain.Trip == Brain.Expedition.Leaving && _body.PropHeldUp && !sign.Planted && sign.Standing, "off she goes: near the edge she takes her sign out");
        await WaitUntil(() => sign.Planted, 20);
        await Delay(0.6);
        var signX = sign.Position.X + sign.Outline.Average(p => p.X);
        Check(sign.Planted && !gone && Math.Abs(signX - _body.CentreX) < 90 * BodySprite.ArtScale && sign.PointsLeft == (_body.CentreX < Screen.GetCenter().X),
            $"she sets it up beside her while she is still there, its arrow the way she goes (sign {signX:0}, she {_body.CentreX}, left {sign.PointsLeft})");
        sign.Rest();
        Check(!sign.Resting && sign.Shows.Found == 0, "sign: it does not go to rest before she is gone, and no square is lit");
        await WaitUntil(() => brain.Trip == Brain.Expedition.Out, 90);
        Check(brain.Trip == Brain.Expedition.Out && gone && _body.Asleep && sign.Standing, $"away long enough: she walks off and leaves a sign ({brain.LastExpeditionLine})");
        idle = 0;
        // the squares in the picture are where the game lights them
        var wood = BodySprite.ExpeditionPicture("sign")!.GetImage();
        Color Hole(int i, int dx, int dy) => wood.GetPixel(SignWindow.Squares.X + i % SignWindow.Columns * SignWindow.Step + dx, SignWindow.Squares.Y + i / SignWindow.Columns * SignWindow.Step + dy);
        Check(Enumerable.Range(0, SignWindow.Holes).All(i => Hole(i, 2, 2) == Hole(0, 2, 2) && Hole(i, 0, 0) == Hole(0, 0, 0)) && Hole(0, 2, 2) != Hole(0, 0, 0), "sign: twelve empty squares in the wood, where they are lit");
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
        await TestSignRest(brain, sign);
        sign.Click();
        Check(brain.Trip != Brain.Expedition.Out && !gone, "a click on the sign calls her home");
        await WaitUntil(() => brain.Trip == Brain.Expedition.Home && _body.IdleOnGround && !_body.Digging, 90);
        Check(brain.LastHaul.Count == 2, $"called back early: the two things she had ({brain.LastHaul.Count})");

        // nothing the user does by chance costs a trip: a click on the sign before she is gone, or picking her up, only holds her up
        _win.Position = new Vector2I(500, GroundY);
        brain.DebugExpedition();
        await WaitUntil(() => _body.PropHeldUp, 60);
        var left = sign.PointsLeft;
        _body.BeginCarry();
        Check(left && brain.Trip == Brain.Expedition.Leaving && brain.HeldUp && !sign.Standing, $"picked up with the sign in her hand: it goes back in the pouch, the trip waits (to the left it points left: {left})");
        await Delay(1);
        _body.EndCarry();
        await WaitUntil(() => sign.Planted, 90);
        Check(sign.Planted && !gone, $"put down, she starts again and sets up her sign ({brain.LastExpeditionLine})");
        await Delay(0.3);
        sign.Click();
        Check(brain.Trip == Brain.Expedition.Leaving && sign.Planted, "a click on the sign before she is gone changes nothing");
        await WaitUntil(() => _body.IsChasing, 20);
        _body.BeginCarry();
        await Delay(1);
        Check(brain.HeldUp && sign.Standing && !gone, "picked up when the sign stands already: it stays");
        _body.EndCarry();
        await WaitUntil(() => brain.Trip == Brain.Expedition.Out, 90);
        Check(brain.Trip == Brain.Expedition.Out && gone && sign.Standing, "put down, she walks on and is off");

        // picked up on her way in with the sack: she unpacks when she is put down
        var trips = brain.LastHaul;
        sign.Click();
        await WaitUntil(() => _body.IsChasing, 10);
        _body.BeginCarry();
        await Delay(1);
        Check(brain.Trip == Brain.Expedition.Returning, "picked up on her way home: the sack is still full");
        _body.EndCarry();
        await WaitUntil(() => brain.Trip == Brain.Expedition.Home, 60);
        Check(brain.LastHaul != trips && brain.LastHaul.Count > 0, $"put down, she unpacks it ({brain.LastHaul.Count})");
        await WaitUntil(() => _body.IdleOnGround && !_body.Digging, 60);
        bubble.Fade();

        // hidden through the tray while she is out: what she had found is kept
        await Delay(0.5);
        brain.DebugExpedition();
        await WaitUntil(() => brain.Trip == Brain.Expedition.Out, 90);
        var owned = brain.Finds.All.Sum(f => have.Count(f.Id));
        brain.CancelExpedition();
        Check(brain.Trip == Brain.Expedition.Home && brain.Finds.All.Sum(f => have.Count(f.Id)) == owned + 1, "hidden while she is out: her finds so far are kept");
        gone = false;
        _body.Wake();

        _tray.SetOut(true);
        var talk = _tray.Menu.GetItemIndex(AppTray.TalkItem);
        Check(_tray.Menu.IsItemDisabled(talk) && _tray.Menu.GetItemText(talk).Contains("expedition"), "tray: while she is out the menu says so, and there is no talking");
        _tray.SetOut(false);
        Check(!_tray.Menu.IsItemDisabled(talk) && _tray.Menu.GetItemText(talk) == "Talk to Lily", "tray: back home she can be talked to");

        // with references on: she sets out with one, and comes home with the end of the same joke
        await WaitUntil(() => _body.IdleOnGround && !bubble.Showing, 30);
        brain.Refs = References.Load();
        brain.TripReferenceChance = 1;
        brain.DebugExpedition();
        var setOut = brain.LastReference;
        await WaitUntil(() => brain.Trip == Brain.Expedition.Out, 90);
        brain.TripReferenceChance = 0;
        sign.Click();
        await WaitUntil(() => brain.Trip == Brain.Expedition.Home, 60);
        Check(setOut != null && setOut.On.Contains("trip_leave") && brain.LastMoment == "trip_back" && brain.LastReference!.Franchise == setOut.Franchise,
            $"she comes home with the end of the joke she set out with ({setOut?.Id}, {brain.LastReference?.Id})");
        await WaitUntil(() => _body.IdleOnGround && !_body.Digging, 60);

        sign.QueueFree();
        brain.QueueFree();
        bubble.QueueFree();
        have.Clear();
    }

    // the sign goes to rest after a while (smaller, see-through, both or neither), and comes back for the pointer and for news
    async Task TestSignRest(Brain brain, SignWindow sign)
    {
        float Width() => sign.Outline.Max(p => p.X) - sign.Outline.Min(p => p.X);
        float Bottom() => sign.Outline.Max(p => p.Y);
        await WaitUntil(() => sign.Outline.Length > 2, 10);
        var (wide, foot) = (Width(), Bottom());
        Check(SignRest.Expedition.Shrink && SignRest.Expedition.Fade && sign.Full && sign.Shrunk == 1 && sign.Solid == 1, "sign: at first full size and solid; shrinking and fading are both on");
        await WaitUntil(() => sign.Resting && sign.Shrunk < 0.99f, 20);
        await WaitUntil(() => Width() < wide * 0.7f, 10);
        var small = sign.Shrunk;
        Check(small is > 0.3f and < 0.7f && sign.Solid < 0.8f && Math.Abs(Bottom() - foot) <= 1, $"sign: after a while it is small and see-through, its foot where it was ({small:0.00}, {sign.Solid:0.00})");
        sign.Click();
        Check(brain.Trip == Brain.Expedition.Out && !sign.Resting && Width() == wide, "sign: a click on it at rest does not call her home, it only brings it back");
        await WaitUntil(() => sign.Resting, 20);
        await Delay(1);
        sign.Hover(true);
        await WaitUntil(() => sign.Full, 5);
        Check(sign.Full && sign.Shrunk == 1 && sign.Solid == 1, "sign: the pointer on it brings it back");
        await Delay(6);
        Check(sign.Full, "sign: and it stays for as long as the pointer does");
        sign.Hover(false);
        await WaitUntil(() => sign.Resting, 10);
        await Delay(1);
        Check(sign.Resting && sign.Shrunk == small, "sign: the pointer gone, it goes back to rest");
        var had = sign.Shows.Found;
        brain.DebugSign(true);
        Check(sign.Shows.Found == had + 1 && !sign.Resting, "sign: something new in the sack: it shows itself");
        brain.DebugSign(false);
        await WaitUntil(() => sign.Resting, 10);

        // the two ticks on the settings sheet
        var sheet = new SettingsWindow();
        AddChild(sheet);
        sheet.Open(Screen);
        await Delay(0.4);
        Check(sheet.SignShrinkTick is { Checked: true } && sheet.SignFadeTick is { Checked: true }, "settings: both ticks for the sign are set at first");
        sheet.SignSizeSlider!.Value = 75;
        await WaitUntil(() => sign.Resting && Math.Abs(sign.Shrunk - 0.75f) < 0.01f && Math.Abs(Width() - wide * 0.75f) < 3, 10);
        Check(Math.Abs(sign.Shrunk - 0.75f) < 0.01f && Math.Abs(Width() - wide * 0.75f) < 3 && sheet.SignSizeSlider.Editable, $"sign: the slider says how small it gets ({sign.Shrunk:0.00})");
        sheet.SignSizeSlider.Value = 40;
        SignRest.Expedition.Load();
        Check(SignRest.Expedition.Percent == 40, "sign: and that is remembered");
        sheet.SignSizeSlider.Value = 50;
        sheet.SignShrinkTick!.Press();
        Check(!sheet.SignSizeSlider.Editable, "settings: with shrinking off the slider is out of use");
        await WaitUntil(() => sign.Resting && sign.Solid < 0.5f, 10);
        Check(sign.Resting && sign.Shrunk == 1 && sign.Solid < 0.5f, $"sign: without shrinking it only fades ({sign.Shrunk:0.00}, {sign.Solid:0.00})");
        sheet.SignShrinkTick.Press();
        sheet.SignFadeTick!.Press();
        await WaitUntil(() => sign.Resting && sign.Shrunk == small, 10);
        Check(sign.Shrunk == small && sign.Solid == 1, $"sign: without fading it only shrinks ({sign.Shrunk:0.00}, {sign.Solid:0.00})");
        sheet.SignShrinkTick.Press();
        SignRest.Expedition.Load();
        await Delay(5);
        Check(!SignRest.Expedition.Any && sign.Full && sign.Shrunk == 1 && sign.Solid == 1, "sign: with neither it stays as it is, and the choice is remembered");
        SignRest.Expedition.Set(true, true);
        sheet.Close();
        sheet.QueueFree();
        await WaitUntil(() => sign.Resting, 10);
        sign.Hover(true);
        await WaitUntil(() => sign.Full, 5);
    }
}
