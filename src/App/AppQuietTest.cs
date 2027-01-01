using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Contract;
using Lily.Intro;
using Lily.Body;
using Lily.Platform;
using Lily.Weather;

namespace Lily.App;

/// <summary>
/// The everyday self-test (run with: godot --headless --path . -- --selftest). It shows nothing, takes no focus and
/// never touches the real mouse or other programs: the desktop is a <see cref="DesktopSensorFake"/>, the pointer and
/// the screen are made up, and time runs four times faster. Prints PASS/FAIL lines and quits with a non-zero exit code
/// if anything failed. What it cannot check (the real click-through region, the real mouse, real window events) is
/// left to the desktop test, which is only run on request.
/// </summary>
public partial class AppQuietTest : Node
{
    static readonly Rect2I Screen = new(0, 0, 1920, 1040);

    int _failures;
    Window _win = null!;
    DesktopSensorFake _desk = null!;
    BodyController _body = null!;
    BodySprite _sprite = null!;
    Vector2I _pointer;
    AppTray _tray = null!;

    /// <summary>The ledge layer over the pretend desktop (the body listens to it, the tests drive the desktop underneath).</summary>
    public LedgeSensor Ledges { get; set; } = null!;

    int GroundY => Screen.End.Y - BodySprite.FeetY;

    public async void Run(Window win, DesktopSensorFake desk, BodyController body, BodySprite sprite, AppTray tray)
    {
        _win = win; _desk = desk; _body = body; _sprite = sprite; _tray = tray;
        _body.Pointer = () => _pointer;
        _body.UsableRect = () => Screen;
        _body.Monitors = () => _body.Screens();   // no taskbar, except where a test makes one
        Engine.TimeScale = 4;
        Lily.Behavior.Brain.ShieldLuck = 0;          // no shield in the way of a throw or a thief: only its own test has that
        Lily.Behavior.Brain.MoodDefault = false;     // her mood leans the dice: only the mood test has one
        _body.SitChance = 0;                      // she only sits where a test asks for it
        _body.HideChance = 0;                     // and only hides where a test asks for it
        _body.SideHideChance = 0;
        _body.DigChance = 0;                      // and only digs where a test asks for it
        _body.PropChance = 0;                     // nor takes things out of her pouch by herself
        _body.FollowActiveWindows = true;         // the follow-the-window-in-front tests: on, every time
        _body.FollowChance = 1;
        _body.FollowCooldown = 0;
        try
        {
            await Delay(0.3);
            foreach (var (name, test) in Chosen())
            {
                var started = Time.GetTicksMsec();
                GD.Print($"GROUP: {name}");
                await FreshStart();
                await test();
                GD.Print($"TIME: {name} {(Time.GetTicksMsec() - started) / 1000.0:0}");
            }
        }
        catch (Exception e)
        {
            Check(false, $"self-test crashed: {e}");
        }
        GD.Print(_failures == 0 ? "SELFTEST RESULT: ALL PASSED" : $"SELFTEST RESULT: {_failures} FAILED");
        GetTree().Quit(_failures == 0 ? 0 : 1);
    }

    /// <summary>The same start for every group, whichever ran before it (or none): idle on the ground of the one screen.</summary>
    async Task FreshStart()
    {
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.Monitors = () => _body.Screens();
        _body.WanderEnabled = false;
        _body.AbortWalk();
        _win.Position = new Vector2I(Screen.Position.X + 800, GroundY);
        _body.StartOnGround();
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground && _sprite.Current == "idle", 10);
    }

    static Func<Task> Now(Action test) => () => { test(); return Task.CompletedTask; };

    /// <summary>Every part of the test, in the order a full run takes them. A new test method gets a row here.</summary>
    (string Name, Func<Task> Test)[] Groups() => new (string, Func<Task>)[]
    {
        ("sprite", Now(TestSprite)),
        ("faces", TestFaces),
        ("carry", TestCarry),
        ("pickupregion", TestPickupRegion),
        ("perch", TestPerch),
        ("foreground", TestForeground),
        ("follow", TestFollow),
        ("climb", TestClimb),
        ("screens", TestScreens),
        ("wander", TestWander),
        ("sit", TestSit),
        ("ground", TestGround),
        ("ledges", TestLedges),
        ("swingrig", Now(TestSwingRig)),
        ("duel", Now(TestDuel)),
        ("hide", TestHide),
        ("hideside", TestHideSide),
        ("hideinfront", TestHideInFront),
        ("contract", TestContract),
        ("blink", TestBlink),
        ("tray", TestTray),
        ("bubble", TestBubble),
        ("brain", TestBrain),
        ("remarks", TestRemarks),
        ("steam", TestSteam),
        ("streamer", TestStreamer),
        ("references", TestReferences),
        ("mischief", TestMischief),
        ("stray", TestStray),
        ("shield", TestShield),
        ("shieldextras", TestShieldExtras),
        ("standard", TestStandard),
        ("scifi", TestScifi),
        ("livingeye", TestLivingEye),
        ("longblades", TestLongBlades),
        ("arts", TestArts),
        ("swinggrab", TestSwingGrab),
        ("swingaim", TestSwingAim),
        ("arrowkinds", TestArrowKinds),
        ("chasespeed", TestChaseSpeed),
        ("crossalone", TestCrossAlone),
        ("keepclear", TestKeepClear),
        ("hook", TestHook),
        ("pouch", TestPouch),
        ("dig", TestDig),
        ("saving", TestSaving),
        ("shop", TestShop),
        ("shoplooks", TestShopLooks),
        ("presents", TestPresents),
        ("inventory", TestInventory),
        ("traps", TestTraps),
        ("thief", TestThief),
        ("expedition", TestExpedition),
        ("dive", TestDive),
        ("party", TestParty),
        ("lunar", TestLunar),
        ("cooking", TestCooking),
        ("oven", TestOven),
        ("camp", TestCamp),
        ("buffs", TestBuffs),
        ("fishing", TestFishing),
        ("seachest", TestSeaChests),
        ("hunt", TestHunt),
        ("target", TestTarget),
        ("plants", TestPlants),
        ("tiberium", TestTiberium),
        ("cowplant", TestCowPlant),
        ("mandrake", TestMandrake),
        ("sunflower", TestSunflower),
        ("peashooter", TestPeaShooter),
        ("beanstalk", TestBeanstalk),
        ("piranha", TestPiranha),
        ("groove", TestGroove),
        ("poppies", TestPoppies),
        ("dandelion", TestDandelion),
        ("bomb", TestBomb),
        ("meteor", TestMeteor),
            ("walker", TestWalker),
        ("meteorways", TestMeteorWays),
        ("meteoregg", TestMeteorEgg),
        ("meteordino", TestMeteorDino),
        ("meteorjunk", TestMeteorJunk),
        ("rootlings", TestRootlings),
        ("moon", TestHarvestMoon),
        ("scene", TestScene),
        ("locks", TestLocks),
        ("drack", TestDrack),
        ("props", TestProps),
        ("bubbleroom", TestBubbleRoom),
        ("wish", TestWish),
        ("outfits", TestOutfits),
        ("ahead", TestAhead),
        ("gear", TestGear),
        ("gearpick", TestGearPick),
        ("gearclaw", TestGearClaw),
        ("geartab", TestGearTab),
        ("tumble", TestTumble),
        ("crystal", TestCrystal),
        ("intro", TestIntro),
        ("chat", TestChat),
        ("lookup", TestLookup),
        ("setup", TestSetup),
        ("mood", TestMood),
        ("games", TestGames),
        ("jokes", TestJokes),
        ("carols", TestCarols),
        ("pranks", TestPranks),
        ("seasons", TestSeasons),
    };

    /// <summary>All of them, or with --only=name,name just those (test.ps1 -List shows the names). Each must pass on its own.</summary>
    (string Name, Func<Task> Test)[] Chosen()
    {
        var all = Groups();
        var only = OS.GetCmdlineUserArgs().FirstOrDefault(a => a.StartsWith("--only="))?["--only=".Length..]
            .Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries);
        if (only == null) return all;
        foreach (var name in only)
            Check(all.Any(g => g.Name == name), $"there is a test group called '{name}'");
        return all.Where(g => only.Contains(g.Name)).ToArray();
    }

    void Check(bool ok, string what)
    {
        if (!ok) _failures++;
        GD.Print($"{(ok ? "PASS" : "FAIL")}: {what}");
    }

    async Task Delay(double seconds) => await ToSignal(GetTree().CreateTimer(seconds), SceneTreeTimer.SignalName.Timeout);

    async Task WaitUntil(Func<bool> condition, double timeout)
    {
        var until = Time.GetTicksMsec() + timeout * 1000;
        while (!condition() && Time.GetTicksMsec() < until) await Delay(0.05);
    }

    void Button(bool pressed) =>
        _sprite.EmitSignal(Control.SignalName.GuiInput, new InputEventMouseButton { ButtonIndex = MouseButton.Left, Pressed = pressed });

    void MovePointer(Vector2I to)
    {
        _pointer = to;
        _sprite.EmitSignal(Control.SignalName.GuiInput, new InputEventMouseMotion());
    }

    // 1: the art is all there
    void TestSprite()
    {
        foreach (var a in new[] { "idle", "walk_side", "walkp_side", "turn_l", "turn_r", "fall", "grab1_start", "grab1", "grab2_start", "grab2", "sitA_down", "sitA", "sitB_down", "sitB", "present_start", "present" })
            Check(_sprite.HasAnimation(a), $"animation '{a}' is loaded");
        foreach (var a in new[] { "idle", "walk_side", "walkp_side", "grab1", "grab2", "sitA", "sitB" })
            Check(_sprite.HasLids(a, "half") && _sprite.HasLids(a, "closed"), $"blink overlays for '{a}' are loaded");
        Check(BodySprite.Hitbox.Length >= 3, $"clickable silhouette has {BodySprite.Hitbox.Length} corners");
        Check(BodySprite.FeetY > 0 && BodySprite.FeetY < BodySprite.WindowSize.Y, $"feet line {BodySprite.FeetY} inside the window {BodySprite.WindowSize}");
    }

    // faces: overlays put together from the art's layers, over the front-facing poses
    async Task TestFaces()
    {
        Check(_sprite.FaceNames.Count >= 30, $"the faces are loaded ({_sprite.FaceNames.Count})");
        await WaitUntil(() => _sprite.Current == "idle", 5);
        var whole = new Rect2I(0, 0, (BodySprite.WindowSize.X - 72) / 2, (BodySprite.WindowSize.Y - 72) / 2);
        var missing = new List<string>();
        foreach (var face in _sprite.FaceNames)
        {
            _sprite.SetFace(face);
            var r = _sprite.FaceRect;
            if (!_sprite.FaceShowing || r.Size.X <= 0 || !whole.Encloses(r)) missing.Add(face);
        }
        Check(missing.Count == 0, $"every face shows on the standing pose, inside the frame ({(missing.Count == 0 ? "all" : "not: " + string.Join(", ", missing))})");
        Check(_sprite.SetFace("sly") && _sprite.FaceShowing && _sprite.FaceName == "sly", "a face can be set by name");
        Check(_sprite.LidsPaused, "a face with eyes of its own pauses the blinking");
        var blinks = BodySprite.BlinkCount;
        await Delay(5);
        Check(BodySprite.BlinkCount == blinks, "and she does not blink under it");
        Check(!_sprite.SetFace("no such face") && _sprite.FaceName == "sly", "an unknown face is refused and changes nothing");
        _sprite.SetFace("blush");
        Check(_sprite.FaceShowing && !_sprite.LidsPaused, "a face without eyes of its own leaves the blinking alone");
        _sprite.SetFace("content", 0.5f);
        await Delay(0.9);
        Check(_sprite.FaceName == "" && !_sprite.FaceShowing, "a timed face goes away by itself");
        _sprite.SetFace("gotcha");
        _sprite.Play("walk_side");
        Check(!_sprite.FaceShowing && _sprite.FaceName == "gotcha", "in the side view the face is kept but not shown");
        _sprite.Play("idle");
        Check(_sprite.FaceShowing, "and it is back when she faces the front again");
        _sprite.SetFace("look_l");
        _sprite.Play("fall");
        Check(_sprite.PlayingRaw == "fall" && _sprite.FaceShowing, $"eyes alone go on the falling pose as it is ({_sprite.PlayingRaw})");
        _sprite.SetFace("scream");
        Check(_sprite.Current == "fall" && _sprite.PlayingRaw == "fall_plain" && _sprite.FaceShowing, $"a face with its own mouth uses the plain-faced fall ({_sprite.PlayingRaw})");
        _sprite.SetFace(null);
        Check(_sprite.PlayingRaw == "fall" && !_sprite.FaceShowing, $"cleared: the fall has its own face again ({_sprite.PlayingRaw})");
        _sprite.Play("idle");
    }

    // 2: pressing the mouse on her picks her up, she follows the pointer, and falls when dropped over nothing
    async Task TestCarry()
    {
        _win.Position = new Vector2I(1000, 600);
        _pointer = _win.Position + new Vector2I(100, 150);
        Button(true);
        await Delay(0.5);   // she leaps up and grabs the pointer
        await WaitUntil(() => ((Vector2)(_pointer - _win.Position)).DistanceTo(_sprite.HangGrip) <= 2, 2);     // (a slow first frame can leave her mid-leap)
        var grip = _pointer - _win.Position;
        Check(_body.State == BodyController.BodyState.Carried, $"state is Carried while the button is held (is {_body.State})");
        Check(((Vector2)grip).DistanceTo(_sprite.HangGrip) <= 2, $"the pointer is at her gripping hand: {grip}, expected {_sprite.HangGrip}");
        Check(_sprite.Current.StartsWith("grab"), $"she plays a hanging animation ({_sprite.Current})");
        var from = _pointer;
        var peak = 0f;
        for (var i = 1; i <= 10; i++)
        {
            MovePointer(from + new Vector2I(-i * 30, -i * 20));
            await Delay(0.03);
            peak = Math.Max(peak, _body.CarrySwing);
        }
        Check(peak > 0.01, $"dragged left, her body swings out to the right (peak lean {peak:0.000})");
        {
            var hand = _sprite.HangGrip;
            var onHand = (Vector2)_pointer - (Vector2)_win.Position;
            Check(onHand.DistanceTo(hand) <= 3f && _sprite.Tumbling, $"however far she swings, her hand stays on the pointer ({onHand} vs {hand}) and the sprite turns inside the window");
        }
        await Delay(3.0);
        Check(Math.Abs(_body.CarrySwing) < 0.01, $"the pointer rests and she hangs still again (lean {_body.CarrySwing:0.000})");
        {
            // the hanging rig: arms as parts of their own, the body dangling under them
            var (lo, hi) = _sprite.DangleRange;
            Check(_sprite.HangArmsShowing && hi > lo, $"hanging, her arms are separate parts and the body has room to dangle ({lo:0.00}..{hi:0.00})");
            Check(_body.NudgeCount > 0, $"held still, she wriggles by herself ({_body.NudgeCount} pushes)");
            _body.DangleNudges = false;
            await Delay(2.5);
            Check(Math.Abs(_body.Dangle) < 0.01f && Math.Abs(_body.LimpSwing) < 0.02f, $"left alone, the dangle dies away (dangle {_body.Dangle:0.000}, limp arm {_body.LimpSwing:0.000})");
            _body.DebugNudge();
            var most = 0f;
            var onHand = true;
            for (var i = 0; i < 20; i++)
            {
                await Delay(0.03);
                most = Math.Max(most, Math.Abs(_body.Dangle));
                onHand &= ((Vector2)_pointer - (Vector2)_win.Position).DistanceTo(_sprite.HangGrip) <= 3f;
            }
            Check(most > 0.03f && most <= Math.Max(-lo, hi) + 0.001f, $"a push makes the body dangle under her arms, inside its room (most {most:0.000})");
            Check(onHand && Math.Abs(_body.CarrySwing) < 0.01, "while it dangles her hand stays on the pointer and the swing about the grip is not disturbed");
            Check(Math.Abs(_sprite.HangBodyAngle - (-_body.CarrySwing + _sprite.HangDangle)) < 0.4f, $"the body picture is turned by the swing, its rest angle and the dangle ({_sprite.HangBodyAngle:0.00})");
            await Delay(2.5);
        }
        var back = _pointer;
        var low = 0f;
        for (var i = 1; i <= 10; i++)
        {
            MovePointer(back + new Vector2I(i * 30, 0));
            await Delay(0.03);
            low = Math.Min(low, _body.CarrySwing);
        }
        Check(low < -0.01, $"dragged right, her body swings out to the left too (lean {low:0.000})");
        await Delay(3.0);

        // swung right round: no limit on the angle, dizziness builds, she says so
        var handled = new List<string>();
        void OnHandled(string k) => handled.Add(k);
        _body.Handled += OnHandled;
        var turnedOver = false;
        for (var i = 0; i < 60; i++)
        {
            if (i < 40) _body.DebugSpin(16f);            // kept going, like a pointer that circles
            await Delay(0.05);
            turnedOver |= Math.Abs(_body.CarrySwing) > 2.8f;
            if (i == 30) Check(Math.Abs(_body.Dangle) < 0.12f, $"whipped round, she goes round as one piece (dangle {_body.Dangle:0.000})");
        }
        Check(turnedOver, "she can swing right over the top, a full turn (no limit on the lean)");
        Check(handled.Contains("spun") && _body.Dizziness > 0, $"spun in circles: she gets dizzy (events {string.Join(",", handled)}, dizziness {_body.Dizziness:0.0})");
        await Delay(8.0);
        _body.DangleNudges = true;
        _body.Handled -= OnHandled;
        Check(_body.Dizziness < _body.DizzyAt * 0.5f && Math.Abs(_body.CarrySwing) < 0.3f, $"hung calmly, the dizziness drains again ({_body.Dizziness:0.0}, lean {_body.CarrySwing:0.00})");
        Button(false);
        Check(_body.State == BodyController.BodyState.Falling && !_body.Tumbling, $"dropped over nothing while the pointer rests: the plain drop, no tumble (is {_body.State}, tumbling {_body.Tumbling})");
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 4);
        Check(_body.State == BodyController.BodyState.Ground && _win.Position.Y == GroundY,
            $"she landed on the ground: state {_body.State}, window y {_win.Position.Y}, expected {GroundY}");
        Check(_sprite.Current == "idle", $"she stands idle after landing ({_sprite.Current})");
    }

    // 3: dropped above a window she lands on it, follows it when it moves, and falls when it closes
    async Task TestPerch()
    {
        var w = _desk.Open(new DesktopRect(600, 700, 500, 300));
        _win.Position = new Vector2I(700, 200);
        _pointer = _win.Position + new Vector2I(100, 150);
        Button(true);
        await Delay(0.5);
        Button(false);
        await WaitUntil(() => _body.State == BodyController.BodyState.Perched, 4);
        Check(_body.State == BodyController.BodyState.Perched && _body.Perch == w, $"dropped above a window: she perched on it (is {_body.State})");
        Check(_win.Position.Y == 700 - BodySprite.FeetY, $"feet on the top edge: window y {_win.Position.Y}, expected {700 - BodySprite.FeetY}");

        _desk.Move(w, new DesktopRect(900, 500, 500, 300));
        await WaitUntil(() => _win.Position.Y == 500 - BodySprite.FeetY && _win.Position.X >= 900, 3);       // (she eases over to where the window went)
        Check(_win.Position.Y == 500 - BodySprite.FeetY && _win.Position.X >= 900 && _win.Position.X <= 1400,
            $"followed the window when it moved: window {_win.Position}");

        _desk.Move(w, new DesktopRect(0, 0, 1920, 1040));   // maximized: no top edge to stand on
        Check(_body.State == BodyController.BodyState.Falling, $"the window was maximized: she falls (is {_body.State})");
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 4);

        _desk.Move(w, new DesktopRect(600, 600, 500, 300));
        Check(_body.PerchOn(w), "the restored window is standable again");
        await WaitUntil(() => _body.State == BodyController.BodyState.Perched, 4);
        Check(_body.State == BodyController.BodyState.Perched, $"hopped up and is Perched (is {_body.State})");
        _desk.Close(w);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 4);
        Check(_body.State == BodyController.BodyState.Ground && _win.Position.Y == GroundY, "closed the window: she fell to the ground");
    }

    // 4: she hops onto whatever window comes to the front, unless it cannot be stood on
    async Task TestForeground()
    {
        var a = _desk.Open(new DesktopRect(300, 500, 600, 300));
        _desk.Focus(a);
        await WaitUntil(() => _body.State == BodyController.BodyState.Perched, 4);
        Check(_body.State == BodyController.BodyState.Perched && _body.Perch == a, "a window came to the front: she hopped onto it");
        var tall = _desk.Open(new DesktopRect(300, 100, 600, 300));   // its top edge is too near the top of the screen for her to fit
        _desk.Focus(tall);
        await Delay(0.3);
        Check(_body.State == BodyController.BodyState.Perched && _body.Perch == a, $"a window with no room above it (headroom {BodySprite.Headroom} px) is not stood on");
        _desk.Close(tall);
        var full = _desk.Open(new DesktopRect(0, 0, 1920, 1040));
        _desk.Focus(full);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 4);
        Check(_body.State == BodyController.BodyState.Ground, "a maximized window came to the front and covers hers: she drops to the ground instead of walking underneath it");
        _desk.Close(full);
        _desk.Close(a);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 4);
    }

    // 4b: following the window in front is opt-in, and even then only now and then (a chance and a cooldown)
    async Task TestFollow()
    {
        _body.FollowActiveWindows = false;                  // the default
        var a = _desk.Open(new DesktopRect(300, 500, 600, 300));
        _desk.Focus(a);
        await Delay(0.4);
        Check(_body.State == BodyController.BodyState.Ground && _body.Perch.IsNone, "by default a window coming to the front is not stood on");
        _tray.SetFollowActive(true);
        Check(_body.FollowActiveWindows && _tray.Menu.IsItemChecked(_tray.Menu.GetItemIndex(AppTray.FollowItem)), "'Visit the window in front' is on and ticked in the tray menu");
        _body.FollowChance = 0;
        var b = _desk.Open(new DesktopRect(1000, 500, 600, 300));
        _desk.Focus(b);
        await Delay(0.4);
        Check(_body.State == BodyController.BodyState.Ground, "opted in, but the dice said no: she stays down");
        _body.FollowChance = 1;
        _desk.Focus(a);
        await WaitUntil(() => _body.State == BodyController.BodyState.Perched, 4);
        Check(_body.State == BodyController.BodyState.Perched && _body.Perch == a, "opted in and the dice said yes: she hops onto it");
        _body.FollowCooldown = 1000;
        _desk.Focus(b);
        await Delay(0.4);
        Check(_body.Perch == a, "she does not visit again so soon (cooldown)");
        _desk.Close(a);
        _desk.Close(b);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 4);
        _tray.SetFollowActive(true);                        // the other tests follow the window in front, every time
        _body.FollowChance = 1;
        _body.FollowCooldown = 0;
    }

    // 4c: on her own she sometimes walks to a window within reach and hops up, and later hops down again
    async Task TestClimb()
    {
        _body.WanderPause = (0.1, 0.2);
        _body.ClimbChance = 1;
        _body.ScreenHopStep = (0, 0);
        _body.ScreenHopPressure = 0;
        _body.LeaveChance = 0;
        _body.WanderEnabled = true;
        var high = _desk.Open(new DesktopRect(700, 300, 600, 300));     // top edge 740 px above the ground: out of reach
        _body.StartOnGround();
        await Delay(3);
        Check(_body.State != BodyController.BodyState.Perched, "a window too high above the ground is not climbed");
        var w = _desk.Open(new DesktopRect(300, 600, 600, 300));        // 440 px above the ground
        await WaitUntil(() => _body.State == BodyController.BodyState.Perched, 15);
        Check(_body.State == BodyController.BodyState.Perched && _body.Perch == w, $"she walked to a window in reach and hopped onto it (is {_body.State})");
        _body.LeaveChance = 1;
        await WaitUntil(() => _body.State == BodyController.BodyState.Falling || _body.State == BodyController.BodyState.Ground, 10);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 4);
        Check(_body.State == BodyController.BodyState.Ground, "she hops down from the window again");
        _body.ClimbChance = 0;
        _body.WanderEnabled = false;
        await WaitUntil(() => _sprite.Current == "idle", 20);        // a walk in progress is finished first
        _desk.Close(w);
        _desk.Close(high);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 4);
        _body.WanderPause = (3.0, 7.0);
        _body.ClimbChance = 0.3;
        _body.ScreenHopStep = (0.03, 0.15);
        _body.LeaveChance = 0.12;
    }

    // 4d: with two monitors she walks to the edge and jumps across (squashing and stretching), and lands on the other screen's ground
    async Task TestScreens()
    {
        var left = Screen;
        var right = new Rect2I(1920, 100, 1920, 900);                    // shorter: its ground is higher
        _body.Screens = () => new[] { left, right };
        _body.UsableRect = () => (_win.Position.X + _win.Size.X / 2 >= right.Position.X) ? right : left;
        _body.WanderPause = (0.1, 0.2);
        _body.ClimbChance = 0;
        _body.ScreenHopStep = (0.0, 0.0);
        _body.ScreenHopPressure = 0;
        _body.WanderEnabled = true;
        _win.Position = new Vector2I(1200, GroundY);
        _body.StartOnGround();
        await Delay(1.5);
        Check(_body.ScreenHopPressure == 0 && _win.Position.X + _win.Size.X / 2 < left.End.X, "with a chance of 0 she stays on her own screen");
        _body.ScreenHopStep = (0.001, 0.001);
        await WaitUntil(() => _body.ScreenHopPressure > 0, 20);
        Check(_body.ScreenHopPressure > 0 && _body.ScreenHopPressure < 0.1, $"the chance grows by a small step on each wander (now {_body.ScreenHopPressure})");
        _body.ScreenHopStep = (1.0, 1.0);
        var centre = () => _win.Position.X + _win.Size.X / 2;
        var highest = _win.Position.Y;
        var hopped = false;
        var squashed = false;
        var stretched = false;
        var sideInAir = true;
        var edgeRoom = int.MaxValue;
        var lastCentre = centre();
        await WaitUntil(() =>
        {
            highest = Math.Min(highest, _win.Position.Y);
            hopped |= _body.State == BodyController.BodyState.Hopping;
            if (hopped) _body.ScreenHopStep = (0, 0);                         // no second crossing while this is measured
            squashed |= _sprite.Squash.Y < 0.9f && _sprite.Squash.X > 1.05f;
            stretched |= _sprite.Squash.Y > 1.08f;
            if (_body.State == BodyController.BodyState.Hopping) sideInAir &= IsWalking();      // she keeps her side pose in the air
            if (_body.State == BodyController.BodyState.Ground && centre() < left.End.X) edgeRoom = Math.Min(edgeRoom, left.End.X - (_win.Position.X + _win.Size.X));
            lastCentre = centre();
            return centre() >= right.Position.X + 100 && _body.State == BodyController.BodyState.Ground && _sprite.Squash == Vector2.One;
        }, 40);
        Check(sideInAir, "she stays sideways in the air (no turning to the front before the jump)");
        Check(edgeRoom >= 0, $"her whole window stays on the screen until the leap (room left {edgeRoom})");
        Check(hopped, "she jumps over to the other screen (state Hopping on the way)");
        Check(highest < GroundY - 80, $"the jump is an arc (highest point {GroundY - highest} px above the ground)");
        Check(squashed && stretched, "she squashes before the jump and stretches in the air");
        Check(centre() >= right.Position.X + 100, $"she landed on the second screen (x {centre()})");
        Check(_win.Position.Y == right.End.Y - BodySprite.FeetY, $"her feet are on the second screen's ground (window y {_win.Position.Y}, expected {right.End.Y - BodySprite.FeetY})");
        Check(_body.ScreenHopPressure == 0, "after a crossing the chance starts at 0 again");
        _body.ScreenHopStep = (0, 0);
        _body.ScreenHopPressure = 0;
        _body.SetWandering(false);
        await Delay(0.5);
        _body.ScreenHopStep = (0.03, 0.15);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground && _sprite.Current == "idle", 40);
        await Delay(0.3);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground && _sprite.Current == "idle", 40);
        // the debug menu's button: jump back to the first screen on demand (no wandering, no dice)
        var answer = _body.DebugJumpToOtherScreen();
        await WaitUntil(() => centre() < left.End.X - 100 && _body.State == BodyController.BodyState.Ground, 20);
        Check(centre() < left.End.X - 100, $"the debug button makes her jump to the other screen ({answer})");
        await Delay(0.6);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground && _sprite.Current == "idle", 40);
        _body.WanderPause = (3.0, 7.0);
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _win.Position = new Vector2I(1000, GroundY);
        _body.StartOnGround();
    }

    bool IsWalking() => _sprite.Current is "walk_side" or "walkp_side";

    // 5: with nothing to stand on she wanders along the ground: a turn pose, then the side view facing where she goes
    // (the pouch is on her right hip, so only the right-facing walk shows it), and a turn pose again before she stands
    async Task TestWander()
    {
        _body.TurnSpeed = 0.15f;                       // slow enough, at the test's 4x time, to be seen
        _body.WanderPause = (0.1, 0.2);
        _body.WanderEnabled = true;
        _body.StartOnGround();
        var x0 = _win.Position.X;
        var seen = new List<string>();
        var movedInTurn = false;
        void Note()
        {
            var c = _sprite.Current;
            if (seen.Count == 0 || seen[^1] != c) seen.Add(c);
            if (c.StartsWith("turn_") && _win.Position.X != x0) movedInTurn = true;
        }
        await WaitUntil(() => { Note(); return IsWalking(); }, 6);
        Check(IsWalking(), $"she starts walking in the side view ({_sprite.Current})");
        await WaitUntil(() => Math.Abs(_win.Position.X - x0) >= 20, 6);
        var dx = _win.Position.X - x0;
        var right = dx > 0;
        Check(Math.Abs(dx) >= 20 && _win.Position.Y == GroundY, $"she walked {dx} px along the ground");
        Check(_sprite.FacingRight == right, $"she faces the way she walks (right: {_sprite.FacingRight}, moved {dx})");
        Check(seen.Contains(right ? "turn_r" : "turn_l"), $"she turned through the three-quarter pose first ({string.Join(" > ", seen)})");
        Check(movedInTurn, "the movement starts during the turn (she leans into it, not turn then walk)");
        Check(_sprite.Current == (right ? "walkp_side" : "walk_side"), $"the pouch shows only when facing right ({_sprite.Current}, right: {right})");
        _body.WanderEnabled = false;
        seen.Clear();
        await WaitUntil(() => { Note(); return _sprite.Current == "idle"; }, 20);
        Check(_sprite.Current == "idle", $"she stops and stands again ({_sprite.Current})");
        Check(seen.Contains(right ? "turn_r" : "turn_l"), $"she turned back through the three-quarter pose ({string.Join(" > ", seen)})");
        _body.TurnSpeed = 1f;
    }

    /// <summary>
    /// The fight's own logic (<see cref="Duel"/>, no engine needed): against a pointer that stays where it is, that moves about, or that is
    /// knocked away after every hit, every kind of attack finds it: the blade (a line from the fist, turned by her roll) passes within a few
    /// pixels of it. Simple stand-in geometry: shoulder 120 px above her feet, the arm 66 px, the blade 138.
    /// </summary>
    void TestDuel()
    {
        const float groundY = 1000f, armPx = 66f, bladeLen = 138f, hitRadius = 40f, feetD = 70f, shoulderUp = 50f, shoulderFwd = 8f;
        var scenes = new (string Name, Func<float, System.Numerics.Vector2> At, bool Windows)[]
        {
            ("ahead on the ground", _ => new(900f, groundY - 120f), false),
            ("behind her", _ => new(200f, groundY - 120f), false),
            ("low", _ => new(800f, groundY - 20f), false),
            ("moving about", t => new(850f + MathF.Cos(t * 2.2f) * 120f, groundY - 120f + MathF.Sin(t * 2.2f) * 90f), false),
            ("far above her (the top of her screen)", _ => new(650f, 60f), false),
            ("in a top corner of her screen", _ => new(40f, 40f), true),
            ("far across her screen", _ => new(1800f, 900f), true),
            ("moving about high up", t => new(700f + MathF.Cos(t * 1.7f) * 260f, 300f + MathF.Sin(t * 1.7f) * 160f), true),
            ("above a window", _ => new(1300f, 150f), true),
        };
        // three windows: their tops to stand on, their sides and undersides to kick off from
        var windows = new List<Surf>();
        void Window(float x, float y, float w, float h)
        {
            windows.Add(new Surf(new(x, y), new(x + w, y), new(0, -1)));
            windows.Add(new Surf(new(x, y), new(x, y + h), new(-1, 0)));
            windows.Add(new Surf(new(x + w, y), new(x + w, y + h), new(1, 0)));
            windows.Add(new Surf(new(x, y + h), new(x + w, y + h), new(0, 1)));
        }
        Window(300, 520, 500, 300);
        Window(1100, 300, 600, 400);
        Window(850, 120, 300, 150);
        foreach (var (name, at, withWindows) in scenes)
        {
            int swings = 0, hits = 0, spins = 0, landings = 0, airSteps = 0, kicks = 0, runs = 0, finished = 0, outside = 0, jumps = 0;
            for (var seed = 0; seed < 12; seed++)
            {
                var rng = new Random(seed * 7 + 3);
                var spec = new Duel.Spec(armPx + bladeLen, armPx, 0f, true, 2600f, 330f, 520f, 120f, true, true, 5, 14f, 15f, feetD, shoulderFwd, shoulderUp, 0f, 0f, 1920f, groundY);
                var duel = new Duel(spec, new System.Numerics.Vector2(500f, groundY - feetD), true, () => (float)rng.NextDouble());
                if (withWindows) duel.Surfaces = windows;
                var dt = 1f / 90f;
                var (lastHand, lastTip) = (System.Numerics.Vector2.Zero, System.Numerics.Vector2.Zero);
                var hitOn = -1;
                var first = true;
                for (var t = 0f; !duel.Done && t < 20f; t += dt)
                {
                    var pointer = at(t);
                    duel.Step(dt, pointer);
                    if (duel.C.X < 0f || duel.C.X > 1920f || duel.C.Y < 0f || duel.C.Y > groundY) outside++;
                    if (duel.Started && duel.Move == Duel.Kind.Spin) spins++;
                    var dir = duel.Right ? 1f : -1f;
                    var shoulder = duel.C + new System.Numerics.Vector2(dir * shoulderFwd, -shoulderUp);
                    var a = duel.Blade * MathF.PI / 180f;
                    var u = new System.Numerics.Vector2(dir * MathF.Cos(a), -MathF.Sin(a));
                    var hand = shoulder + u * armPx * duel.Arm;
                    var tip = hand + u * bladeLen;
                    var r = (duel.Roll * dir + duel.Tilt) * MathF.PI / 180f;
                    System.Numerics.Vector2 Turned(System.Numerics.Vector2 p)
                    {
                        var v = p - duel.C;
                        return duel.C + new System.Numerics.Vector2(v.X * MathF.Cos(r) - v.Y * MathF.Sin(r), v.X * MathF.Sin(r) + v.Y * MathF.Cos(r));
                    }
                    (hand, tip) = (Turned(hand), Turned(tip));
                    if (first) { (lastHand, lastTip) = (hand, tip); first = false; }
                    if (duel.Trail && hitOn != duel.Swings)
                        for (var i = 0; i <= 4 && hitOn != duel.Swings; i++)
                        {
                            var f = i / 4f;
                            var (p, q) = (System.Numerics.Vector2.Lerp(lastHand, hand, f), System.Numerics.Vector2.Lerp(lastTip, tip, f));
                            var pq = q - p;
                            var along = Math.Clamp(System.Numerics.Vector2.Dot(pointer - p, pq) / Math.Max(1e-3f, pq.LengthSquared()), 0f, 1f);
                            if ((p + pq * along - pointer).Length() <= hitRadius) { hitOn = duel.Swings; hits++; }
                        }
                    (lastHand, lastTip) = (hand, tip);
                }
                swings += duel.Swings;
                landings += duel.Landings;
                airSteps += duel.AirSteps;
                kicks += duel.Kicks;
                jumps += duel.Jumps;
                if (duel.Done) finished++;
                runs++;
            }
            Check(swings > 0 && hits >= swings * 0.8, $"fight logic, pointer {name}: {hits} of {swings} attacks find it ({spins} spins, {jumps} jumps, {airSteps} air steps, {kicks} kicks off a surface)");
            Check(finished == runs && outside == 0, $"fight logic, pointer {name}: she always ends it back on the floor ({finished} of {runs}) and never leaves her screen ({outside} frames outside)");
            if (name.StartsWith("far above") || name.StartsWith("in a top")) Check(landings <= runs * 2, $"the pointer is at the top of her screen: she gets up there and stays (the air walk: {airSteps} air steps, {landings} landings in {runs} fights)");
        }
    }
    // 5b: on a window's edge she sits down (legs over the front), idles seated, and stands up again; a window that goes away
    // or a grab ends the sit at once
    /// <summary>The swing rig's numbers: the tool is in her hands, every strike lands on the ground row in front of her, the window shows all of it.</summary>
    void TestSwingRig()
    {
        var rig = _sprite.Swinger;
        Check(rig is { Loaded: true } && rig.Swings.ContainsKey("dig") && _sprite.HasAnimation("swingbody_side") && _sprite.HasAnimation("swingbodyp_side"),
            "the swing rig, the dig swing and the swing bodies are loaded");
        if (rig is not { Loaded: true } || !rig.Swings.TryGetValue("dig", out var dig)) return;
        Check(rig.Hold(dig.Tool), $"she can hold the {dig.Tool}");
        var hits = 0;
        var onGround = true;
        var strike = Vector2.Zero;
        foreach (var key in dig.Keys)
        {
            _sprite.ShowSwing(key.Pose);
            if (!key.Hit) { onGround &= rig.StrikePoint.Y < _sprite.FeetRow - 1f; continue; }
            hits++;
            strike = rig.StrikePoint;
            onGround &= Mathf.Abs(strike.Y - (_sprite.FeetRow + 0.5f)) <= 0.6f;
        }
        Check(hits == 1 && onGround, $"the point meets the ground on the strike and nowhere else (strike at {strike}, feet row {_sprite.FeetRow})");
        Check(Mathf.IsEqualApprox(rig.GroundRow, _sprite.FeetRow), $"the rig's ground row is the feet row ({rig.GroundRow} / {_sprite.FeetRow})");
        // other pickaxes: the swing is fitted to the marked tip, whatever the picture's size
        rig.AddTool("drawn", GD.Load<Texture2D>($"{BodySprite.ArtDir}/swingtool_pickaxe_00.png"), new Vector2(49.5f, 15.5f), new Vector2(14.5f, 28.5f));
        var own = rig.Fitted(dig, "drawn");
        Check(own.Keys.Zip(dig.Keys).All(k => k.First.Pose.Grip.DistanceTo(k.Second.Pose.Grip) < 0.3f && Mathf.IsEqualApprox(k.First.Pose.Angle, k.Second.Pose.Angle)),
            "the pickaxe the swing was drawn for swings as it was drawn");
        foreach (var (what, size, tip) in new[]
        {
            ("a stubby pick", new Vector2I(62, 24), new Vector2(18.5f, 20.5f)), ("a long drooping pick", new Vector2I(70, 60), new Vector2(8.5f, 38.5f)),
            ("a straight spike", new Vector2I(70, 20), new Vector2(4.5f, 15.5f)), ("a pick with a blade drawn far beyond its tip", new Vector2I(80, 70), new Vector2(14.5f, 28.5f)),
        })
        {
            rig.AddTool("test", ImageTexture.CreateFromImage(Image.CreateEmpty(size.X, size.Y, false, Image.Format.Rgba8)), new Vector2(49.5f, 15.5f), tip);
            var fitted = rig.Fitted(dig, "test");
            rig.Hold("test");
            var (lands, clear) = (0f, true);
            foreach (var key in fitted.Keys)
            {
                _sprite.ShowSwing(key.Pose);
                if (key.Hit) lands = rig.StrikePoint.Y; else clear &= rig.StrikePoint.Y < _sprite.FeetRow;
            }
            Check(Mathf.Abs(lands - (_sprite.FeetRow + 0.5f)) <= 0.6f && clear, $"{what}: its tip meets the ground on the strike and nowhere else ({lands}, feet row {_sprite.FeetRow}, {Mathf.RadToDeg(fitted.Keys.First(k => k.Hit).Pose.Angle):0} degrees)");
        }
        rig.Hold(dig.Tool);
        var inside = true;
        var worst = Vector2.Zero;
        foreach (var q in rig.SweepPoints())
        {
            var w = BodySprite.FrameToWindow(q);
            if (w.X < 0 || w.Y < 0 || w.X > BodySprite.WindowSize.X || w.Y > BodySprite.WindowSize.Y) { inside = false; worst = w; }
        }
        Check(inside, $"the whole swing fits inside her window (window {BodySprite.WindowSize}{(inside ? "" : $", a point at {worst}")})");
    }

    async Task TestSit()
    {
        _body.SitChance = 1;
        _body.LeaveChance = 0;                     // she stays on the window
        _body.SitSeconds = (0.6, 0.8);
        _body.WanderPause = (0.1, 0.2);
        _body.WanderEnabled = true;
        var w = _desk.Open(new DesktopRect(500, 600, 600, 300));
        _desk.Focus(w);
        await WaitUntil(() => _body.State == BodyController.BodyState.Perched, 4);
        var y = _win.Position.Y;
        await WaitUntil(() => _body.Sitting != null, 6);
        Check(_body.Sitting != null, "on a window she sits down");
        var variant = _body.Sitting ?? "A";
        Check(_sprite.Current == $"sit{variant}_down", $"she plays the sit-down first ({_sprite.Current})");
        await WaitUntil(() => _sprite.Current == $"sit{variant}", 6);
        Check(_sprite.Current == $"sit{variant}", $"then she idles seated ({_sprite.Current})");
        Check(_win.Position.Y == y && y == 600 - BodySprite.FeetY, $"seated, her seat stays on the edge (window y {_win.Position.Y}, edge {600 - BodySprite.FeetY})");
        await WaitUntil(() => _body.Sitting == null, 8);
        Check(_body.Sitting == null && _body.State == BodyController.BodyState.Perched, "after a while she gets up again");
        // a window that goes away while she sits: she falls, standing
        await WaitUntil(() => _body.Sitting != null && _sprite.Current.StartsWith("sit") && !_sprite.Current.EndsWith("_down"), 8);
        _desk.Close(w);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 4);
        Check(_body.State == BodyController.BodyState.Ground && _body.Sitting == null, "the window went away: she is not sitting any more");
        // a grab while seated
        w = _desk.Open(new DesktopRect(500, 600, 600, 300));
        _desk.Focus(w);
        await WaitUntil(() => _body.State == BodyController.BodyState.Perched, 4);
        await WaitUntil(() => _body.Sitting != null, 6);
        MovePointer(_win.Position + new Vector2I(60, 60));
        Button(true);
        Check(_body.State == BodyController.BodyState.Carried && _body.Sitting == null, "grabbed while sitting: she is carried, not sitting");
        Button(false);
        _body.SitChance = 0;
        _body.LeaveChance = 0.12;
        _desk.Close(w);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 6);
    }

    // 5a2: the taskbar is a seat; a full-screen window hides it and the ground drops to the monitor's bottom edge, and comes back
    async Task TestGround()
    {
        const int bar = 40;
        var monitor = new Rect2I(Screen.Position, new Vector2I(Screen.Size.X, Screen.Size.Y + bar));
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.Monitors = () => new[] { monitor };
        _body.WanderEnabled = false;
        _body.TaskbarSitChance = 0;
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground && _body.SitDown("A"), 8);
        Check(_body.TaskbarUnderHer == bar, $"she knows the taskbar under her ({_body.TaskbarUnderHer})");
        Check(_body.Sitting == "A" && _body.State == BodyController.BodyState.Ground, "on the ground with a taskbar she sits down on it");
        await WaitUntil(() => _sprite.Current == "sitA", 6);
        Check(_sprite.Current == "sitA" && _win.Position.Y == GroundY, $"seated on the taskbar, her seat is on its top edge ({_sprite.Current}, y {_win.Position.Y})");
        var raises = _body.TaskbarRaises;
        Check(raises > 0, "sitting down on the taskbar she puts herself in front of it");
        var shell = _desk.Open(new DesktopRect(Screen.Position.X, Screen.End.Y, Screen.Size.X, bar));
        _desk.Shell.Add(shell.Value);
        _body.FollowActiveWindows = false;         // (the pretend taskbar is not a window to visit)
        _desk.Focus(shell);                        // the taskbar is clicked: it would go in front of her legs
        Check(_body.TaskbarRaises > raises && _body.Sitting == "A", "the taskbar is used while she sits on it: she goes in front of it again and stays seated");
        _desk.Close(shell);
        _body.FollowActiveWindows = true;
        _body.StandUp();
        await WaitUntil(() => _body.Sitting == null, 6);
        Check(_body.Sitting == null && _sprite.Current == "idle", $"she gets up from the taskbar ({_sprite.Current})");

        // a full-screen window comes to the front while she sits: the taskbar is gone, she hops down to the monitor's bottom edge
        Check(_body.SitDown("B"), "she sits again");
        var full = _desk.Open(new DesktopRect(monitor.Position.X, monitor.Position.Y, monitor.Size.X, monitor.Size.Y));
        _desk.Fullscreen.Add(full.Value);
        _desk.Focus(full);
        Check(_body.GroundSunk && _body.Sitting == null, "a full-screen window in front: the taskbar counts as hidden and she is off her seat");
        Check(_body.UsableRect().End.Y == monitor.End.Y && _body.Screens()[0].End.Y == monitor.End.Y, "her screen now reaches down to the monitor's bottom edge");
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground && _win.Position.Y == GroundY + bar, 4);
        Check(_win.Position.Y == GroundY + bar, $"she hopped down to the bottom of the monitor (y {_win.Position.Y}, expected {GroundY + bar})");
        Check(!_body.SitDown(), "no taskbar to sit on while it is hidden");

        // the window leaves full-screen (same window, smaller): the taskbar is back and she hops up onto it
        _desk.Fullscreen.Remove(full.Value);
        _desk.Move(full, new DesktopRect(Screen.Position.X + 200, Screen.Position.Y + 20, 500, 200));
        Check(!_body.GroundSunk, "the window left full-screen: the taskbar counts as showing");
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground && _win.Position.Y == GroundY, 4);
        Check(_win.Position.Y == GroundY, $"she hopped back up onto the taskbar (y {_win.Position.Y}, expected {GroundY})");

        // perched when the full-screen window arrives: she lands on the sunk ground, not in mid-air on a taskbar that is not there
        var w = _desk.Open(new DesktopRect(Screen.Position.X + 300, Screen.Position.Y + 500, 600, 300));
        Check(_body.PerchOn(w, false), "she stands on a window");
        _desk.Fullscreen.Add(full.Value);
        _desk.Move(full, new DesktopRect(monitor.Position.X, monitor.Position.Y, monitor.Size.X, monitor.Size.Y));
        _desk.Focus(full);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 4);
        Check(_win.Position.Y == GroundY + bar, $"covered by a full-screen window she drops to the monitor's bottom (y {_win.Position.Y})");
        _desk.Close(full);
        _desk.Close(w);
        await WaitUntil(() => !_body.GroundSunk && _body.State == BodyController.BodyState.Ground && _win.Position.Y == GroundY, 4);
        Check(_win.Position.Y == GroundY, "the full-screen window closed: back up on the taskbar");

        // icons on the taskbar: she sits between them, not on them
        var spans = TaskbarLayout.Busy(new[]
        {
            new UiElement("pane", 0, 0, 1000, 40), new UiElement("button", 0, 0, 48, 40), new UiElement("button", 48, 0, 48, 40),
            new UiElement("pane", 900, 0, 60, 40),
        });
        Check(spans.Count == 2 && spans[0] == (0, 96) && spans[1] == (900, 960), $"taskbar parts: the buttons count, the frame round them does not ({string.Join(" ", spans)})");
        var bar2 = _desk.Open(new DesktopRect(Screen.Position.X, Screen.End.Y, Screen.Size.X, bar));
        _desk.Shell.Add(bar2.Value);
        Check(_desk.TaskbarAt(Screen.Position.X + 5, Screen.End.Y + 5) == bar2 && _desk.TaskbarAt(Screen.Position.X + 5, Screen.End.Y - 5).IsNone, "the taskbar is found at a point on it");
        _desk.Close(bar2);
        _desk.Shell.Remove(bar2.Value);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground && _body.IdleOnGround, 4);
        var icon = (From: _body.CentreX - 60, To: _body.CentreX + 60);
        IReadOnlyList<(int From, int To)>? taken = new[] { icon };
        _body.TaskbarBusy = (_, _) => taken;
        var half = _body.TaskbarSeatWidth / 2;
        var walks = _body.SeatWalks;
        Check(_body.SitOnTaskbar("A") && _body.Sitting == null, "standing over an icon she does not sit down there");
        await WaitUntil(() => _body.Sitting != null, 30);
        Check(_body.SeatWalks > walks && _body.Sitting == "A" && (_body.CentreX + half <= icon.From || _body.CentreX - half >= icon.To),
            $"she walked to a clear stretch of the taskbar and sat down there (x {_body.CentreX}, icon {icon.From}-{icon.To})");
        taken = new[] { icon, (_body.CentreX - 10, _body.CentreX + 40) };
        _body.TaskbarChanged();
        await WaitUntil(() => _body.Sitting == null, 6);
        Check(_body.Sitting == null, "a program's button appears under her seat: she gets up");
        walks = _body.SeatWalks;
        taken = new[] { (Screen.Position.X, Screen.End.X) };
        Check(!_body.SitOnTaskbar() && _body.SeatWalks == walks, "a taskbar full of icons: she does not sit");
        taken = null;
        Check(!_body.SitOnTaskbar(), "what is on the taskbar is not known yet: she does not sit");
        taken = Array.Empty<(int, int)>();
        Check(_body.SitOnTaskbar("B") && _body.Sitting == "B", "an empty taskbar: she sits where she stands");
        _body.StandUp();
        await WaitUntil(() => _body.Sitting == null, 6);
        _body.TaskbarBusy = null;
        _body.Monitors = () => _body.Screens();
        _body.TaskbarSitChance = 0.06;
    }

    // 5a3: ledges inside a program's window: a maximized window cannot be stood on, a ledge in it can (stand, follow, fall onto, climb, drop when gone)
    async Task TestLedges()
    {
        _body.WanderEnabled = false;
        _body.FollowActiveWindows = false;
        var allowed = false;
        var wasAllowed = Ledges.MayReadWindows;
        Ledges.MayReadWindows = () => allowed;
        var layouts = LedgeLayouts.Parse("""
            { "apps": [ { "programs": ["chatapp"], "min_width": 800,
                          "ledges": [ { "id": "box", "left": 400, "right": "20%", "bottom": 300, "quiet": true },
                                      { "id": "sliver", "left": 0, "right": "97%", "top": 500 } ] } ] }
            """);
        Check(layouts.Count == 1, "the layout data is read");
        Ledges.Sources.Add(layouts);
        var app = _desk.Open(new DesktopRect(0, 0, 1920, 1040));         // maximized: its own top edge is no place to stand
        _desk.SetInfo(app, "general - Chat", "ChatApp");
        var minTop = Screen.Position.Y + BodySprite.Headroom;
        Check(Ledges.StandableWindows(minTop).Count == 0, "a maximized window with no ledges: nothing to stand on");
        Check(Ledges.LedgesOf(app).Count == 0, "while she may not look at windows, a program's layout gives no ledges");
        allowed = true;
        Ledges.Invalidate();
        var found = Ledges.LedgesOf(app);
        Check(found.Count == 1, $"allowed to look: the window has its ledge, and one too narrow to stand on is left out ({found.Count})");
        var ledge = found.Count > 0 ? found[0] : WindowId.None;
        Ledges.TryGetBounds(ledge, out var lb);
        Check(lb.X == 400 && lb.Right == 1920 - 384 && lb.Y == 740, $"the ledge is measured from the window's edges ({lb.X}..{lb.Right}, y {lb.Y})");
        Check(Ledges.IsLedge(ledge) && Ledges.IsQuiet(ledge) && Ledges.ParentOf(ledge) == app && Ledges.KeyOf(ledge) == "box", "it knows its window, its name and that it is a quiet spot");
        Check(Ledges.StandableWindows(minTop).Count == 1 && Ledges.IsStandable(ledge, minTop), "now there is one place to stand in the maximized window");
        Check(Ledges.FindPerchBelow(900, 500, minTop) == ledge && Ledges.FindPerchBelow(100, 500, minTop).IsNone, "falling over the ledge she lands on it; beside it she does not");

        // she stands on it, and it moves with its window
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground && _sprite.Current == "idle", 10);
        _win.Position = new Vector2I(700, _win.Position.Y);
        Check(_body.PerchOn(ledge, false), "she can stand on the ledge");
        Check(_body.State == BodyController.BodyState.Perched && _win.Position.Y == 740 - BodySprite.FeetY, $"her feet are on the ledge (y {_win.Position.Y})");
        _desk.Move(app, new DesktopRect(0, 0, 1920, 940));
        await WaitUntil(() => _win.Position.Y == 640 - BodySprite.FeetY, 3);
        Check(_body.State == BodyController.BodyState.Perched && _win.Position.Y == 640 - BodySprite.FeetY, $"the window was resized: she moved with the ledge (y {_win.Position.Y})");
        Check(!_body.DebugHidePeek().StartsWith("she hides"), "a ledge is a line, not something to hide behind");

        // another window in front of the ledge where she stands: she drops, as from a covered top edge
        var cover = _desk.Open(new DesktopRect(600, 560, 500, 200));
        _desk.Focus(cover);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 4);
        Check(_body.State == BodyController.BodyState.Ground, "a window came in front of the ledge under her: she drops to the ground");
        _desk.Close(cover);

        // she climbs it on her own, like any window in reach
        _body.DebugClimb();
        await WaitUntil(() => _body.State == BodyController.BodyState.Perched, 25);
        Check(_body.State == BodyController.BodyState.Perched && _body.Perch == ledge, $"she walks to the ledge and hops onto it (is {_body.State})");

        // the permission is taken away: the ledge is gone and she drops
        allowed = false;
        Ledges.Invalidate();
        Check(Ledges.LedgesOf(app).Count == 0, "not allowed to look any more: the ledge is gone");
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 4);
        Check(_body.State == BodyController.BodyState.Ground, "and she drops off it");

        // the window closes while she stands on its ledge
        allowed = true;
        Ledges.Invalidate();
        found = Ledges.LedgesOf(app);
        Check(found.Count == 1 && found[0] == ledge, "allowed again: the same ledge is back under the same id");
        await WaitUntil(() => _sprite.Current == "idle", 10);
        Check(_body.PerchOn(ledge, false), "she stands on it again");
        _desk.Close(app);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 4);
        Check(_body.State == BodyController.BodyState.Ground && !Ledges.IsLedge(ledge), "its window closed: the ledge is gone and she is on the ground");

        // ledges on a found part of the interface: the wide text field near the bottom, the small panel in the bottom-left corner
        var found2 = LedgeLayouts.Parse("""
            { "apps": [ { "programs": ["chatapp"], "ledges": [
                { "id": "message_box", "find": { "kind": "edit", "min_width": "25%", "max_bottom": 200 }, "raise": 4 },
                { "id": "user_panel", "quiet": true, "find": { "kind": "group", "max_left": 48, "max_bottom": 48, "min_width": 200, "max_width": 600, "min_height": 40, "max_height": 100 }, "span": { "right": 10, "width": 130 } },
                { "id": "nothing", "find": { "kind": "slider" } } ] } ] }
            """);
        Ledges.Sources.Remove(layouts);            // (the fixed-line layout above is for the same pretend program)
        var parts = new PartsFake();
        found2.Lookup = parts;
        Ledges.Sources.Add(found2);
        app = _desk.Open(new DesktopRect(100, 0, 1920, 1040));
        _desk.SetInfo(app, "general - Chat", "ChatApp");
        Check(Ledges.LedgesOf(app).Count == 0, "the parts of the window are not known yet: no ledges on them");
        // (as the probe saw a chat program: a narrow field in the header, the message field, the panel in the corner and its inner group)
        parts.Parts = new[]
        {
            new UiElement("edit", 100 + 1669, 46, 218, 22), new UiElement("edit", 100 + 504, 975, 883, 56),
            new UiElement("group", 100 + 8, 974, 416, 58), new UiElement("group", 100 + 16, 982, 241, 42), new UiElement("group", 100 + 432, 82, 1168, 908),
        };
        Ledges.Refresh(app);                       // what the lookup's change notice does
        var names = Ledges.LedgesOf(app).Select(Ledges.KeyOf).OrderBy(n => n).ToArray();
        Check(names.SequenceEqual(new[] { "message_box", "user_panel" }), $"once known, the ledges sit on the parts that fit ({string.Join(",", names)})");
        var box = Ledges.LedgesOf(app).First(l => Ledges.KeyOf(l) == "message_box");
        Ledges.TryGetBounds(box, out var bb);
        Check(bb.X == 604 && bb.Width == 883 && bb.Y == 971, $"on the top edge of the message field, raised as the data says ({bb.X}, {bb.Width} wide, y {bb.Y})");
        var panel = Ledges.LedgesOf(app).First(l => Ledges.KeyOf(l) == "user_panel");
        Ledges.TryGetBounds(panel, out var pb);
        Check(pb.Right == 108 + 416 - 10 && pb.Width == 130, $"a ledge may be only a stretch of its part, measured from one end ({pb.X}, {pb.Width} wide)");
        Check(_body.PerchOn(panel, false) && Math.Abs(_body.CentreX - (pb.X + pb.Width / 2)) <= 1, $"on a ledge narrower than her window she stands in its middle (x {_body.CentreX}, ledge {pb.X}-{pb.Right})");
        _desk.Close(app);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 4);
        Ledges.Sources.Remove(found2);

        Ledges.Sources.Remove(layouts);
        Ledges.MayReadWindows = wasAllowed;
        _body.FollowActiveWindows = true;
    }

    /// <summary>A pretend lookup: the test says which parts a window has (desktop pixels).</summary>
    sealed class PartsFake : IElementLookup
    {
        public UiElement[]? Parts;
        public bool TryGet(WindowId window, DesktopRect bounds, out IReadOnlyList<UiElement> elements)
        {
            elements = Parts ?? Array.Empty<UiElement>();
            return Parts != null;
        }
    }

    // Steam: she notices which part of Steam is showing (games clause only, Steam in front) and says something about it
    async Task TestSteam()
    {
        Check(SteamWatchLog.Parse("[2026-01-01 10:00:00] SteamBrowser-'Welcome to': STARTUP LoadEnd t=1.0 +2.0ms from create", new SteamView(false, "")) == new SteamView(false, "Welcome to"),
            "Steam's log: a loaded page gives the start of its title");
        Check(SteamWatchLog.Parse("[2026-01-01 10:00:00] SteamBrowser-'data:text/': WasHidden 0: (0, 92) 2560x1258", new SteamView(false, "x")) == new SteamView(true, "x")
            && SteamWatchLog.Parse("[2026-01-01 10:00:00] SteamBrowser-'x': WasHidden 1: (0, 0) 2x1", new SteamView(true, "x")) == new SteamView(false, "x"),
            "Steam's log: the browser being shown and hidden is read");
        Check(SteamWatchLog.Parse("[2026-01-01 10:00:00] SteamBrowser-'data:text/': STARTUP LoadEnd t=1.0", new SteamView(true, "x")) == null
            && SteamWatchLog.Parse("[2026-01-01 10:00:00] contextmenu_9_uid0-'Store Supe': WasHidden 1: (0, 0) 2x1", new SteamView(true, "x")) == null,
            "Steam's log: blank pages and other lines say nothing");
        var data = SteamPages.Load();
        string Kind(bool browser, string title) => data.Classify(new SteamView(browser, title), new[] { "SomePlayerName" })?.Page.Kind ?? "";
        Check(Kind(true, "Welcome to") == "store_front" && Kind(true, "Save 20% o") == "sale" && Kind(true, "Shopping C") == "cart" && Kind(false, "Welcome to") == "library",
            "steam.json: store front, a sale, the cart and the library are told apart");
        Check(Kind(true, "SomePlayer") == "own" && Kind(true, "Error") == "" && Kind(true, "Dirt Town ") == "game", "your own pages, pages to ignore and a game's page too");
        Check(SteamPages.NameFrom("Meltopia o") == "Meltopia" && SteamPages.NameFrom("Dirt Town ") == "Dirt Town..." && SteamPages.NameFrom("DungeonBox") == "DungeonBox...",
            $"a game's name is whole when the title's ending shows, cut off otherwise ({SteamPages.NameFrom("Meltopia o")}, {SteamPages.NameFrom("Dirt Town ")})");
        Check(data.Pages.All(p => p.Say.Count > 0), "every kind of Steam page has something to say");
        // the address, when the browser's history has it
        var browsing = new SteamView(true, "Steam Comm");
        Check(SteamWatchLog.Detail("https://steamcommunity.com/id/someone/?l=english", "Steam Community :: SomePlayerName", browsing) is { Address: "steamcommunity.com/id/someone/", FullTitle: "Steam Community :: SomePlayerName" },
            "the history: a page's address and whole title are added to the view");
        Check(SteamWatchLog.Detail("https://store.steampowered.com/app/5/Old_Page/", "Old Page on Steam", browsing) == null
            && SteamWatchLog.Detail("https://steamcommunity.com/home/", "Steam Community", new SteamView(false, "Steam Comm")) == null,
            "the history: an entry that is not about the view of now is left alone");
        Check(SteamWatchLog.Detail("data:text/html,<body></body><!--tracking:abc:/library/app/440-->", "", new SteamView(false, "x")) is { Address: "/library/app/440" },
            "the history: a built-in view's route is read");
        var apps = new Dictionary<int, string> { [440] = "Hat Fortress" };
        (string Kind, string Name) At(bool browser, string address, string title = "")
        {
            var f = data.Classify(new SteamView(browser, title.Length > 10 ? title[..10] : title, address, title), new[] { "SomePlayerName" }, id => apps.TryGetValue(id, out var n) ? n : "");
            return (f?.Page.Kind ?? "", f?.Name ?? "");
        }
        Check(At(true, "steamcommunity.com/home/", "Steam Community").Kind == "community"
            && At(true, "steamcommunity.com/id/someone/", "Steam Community :: SomePlayerName").Kind == "own_profile"
            && At(true, "steamcommunity.com/id/other/", "Steam Community :: Rival") == ("profile", "Rival"),
            $"by address: the community hub, your own profile and someone else's differ ({At(true, "steamcommunity.com/id/other/", "Steam Community :: Rival")})");
        Check(At(true, "store.steampowered.com/app/99/Dirt_Town_Deluxe/", "Save 40% on Dirt Town Deluxe on Steam") == ("sale", "Dirt Town Deluxe")
            && At(true, "store.steampowered.com/app/99/Dirt_Town_Deluxe/", "Dirt Town Deluxe on Steam") == ("game", "Dirt Town Deluxe")
            && At(true, "store.steampowered.com/app/440/", "") == ("game", "Hat Fortress")
            && At(true, "store.steampowered.com/", "Welcome to Steam").Kind == "store_front",
            $"by address: a game's page gives the whole name, on sale or not ({At(true, "store.steampowered.com/app/99/Dirt_Town_Deluxe/", "Save 40% on Dirt Town Deluxe on Steam")})");
        Check(At(false, "/library/app/440") == ("library_game", "Hat Fortress") && At(false, "/library/app/7").Kind == "library" && At(false, "/library/home").Kind == "library"
            && At(false, "/library/app/440/achievements/x").Kind == "achievements",
            $"by route: the game selected in the library, if she can name it ({At(false, "/library/app/440")})");
        Check(At(true, "store.steampowered.com/news/", "News on Steam").Kind == "", "a page she has no kind for is not taken for a game");

        var state = ContractState.LoadOrNew(ContractText.Load(), "user://steam_selftest.json");
        state.Signed = true;
        state.Ticks["games"] = false;
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => Screen);
        AddChild(bubble);
        var watch = new SteamWatchFake();
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { Steam = watch, SteamCooldown = 0, SteamChance = 1, SteamVisitChance = 0, SteamSettle = 0.1, RemarkChance = 0, UrgeScale = 0 };
        AddChild(brain);
        Check(!watch.Watch, "the games clause is off: Steam is not watched");
        state.Ticks["games"] = true;
        brain.Refresh();
        Check(watch.Watch, "the games clause is on: Steam is watched");
        var steam = _desk.Open(new DesktopRect(0, 0, 1920, 1040));
        _desk.SetInfo(steam, "Steam", "steamwebhelper");
        var other = _desk.Open(new DesktopRect(300, 500, 500, 300));
        _desk.SetInfo(other, "notes", "notepad");
        _body.FollowActiveWindows = false;
        _desk.Focus(other);
        watch.Show(true, "Welcome to");
        await Delay(0.6);
        Check(bubble.Text == "" && brain.SteamKind == "", $"Steam is not the window in front: she takes no notice ({bubble.Text})");
        _desk.Focus(steam);
        watch.Show(false, "Welcome to");           // on the way from one part of Steam to another the browser blinks out and in
        watch.Show(true, "Welcome to");
        await WaitUntil(() => brain.SteamKind == "store_front", 3);
        Check(brain.SteamKind == "store_front" && data.Of("store_front")!.Say.Contains(bubble.Text), $"the store front: she notices and says so ({brain.SteamKind}: {bubble.Text})");
        bubble.Fade();                             // (the line before it would be left to be read)
        watch.Show(true, "Meltopia o");
        await WaitUntil(() => brain.SteamKind == "game", 3);
        Check(brain.SteamName == "Meltopia" && bubble.Text.Contains("Meltopia") && !bubble.Text.Contains('{'), $"a game's page: she names the game ({bubble.Text})");
        var said = bubble.Text;
        watch.Show(true, "Meltopia o");
        await Delay(0.6);
        Check(bubble.Text == said, "the same page again: nothing new to say");
        bubble.Fade();                             // (the line before it would be left to be read)
        watch.Show(false, "Meltopia o");
        await WaitUntil(() => brain.SteamKind == "library", 3);
        Check(brain.SteamKind == "library" && data.Of("library")!.Say.Contains(bubble.Text), $"the browser went away: back in the library ({bubble.Text})");
        // with addresses to come she waits for them
        watch.Detailed = true;
        watch.Apps[440] = "Hat Fortress";
        watch.Library[440] = DateTime.UtcNow.AddDays(-60);
        brain.SteamDetailWait = 1.5;
        watch.Show(true, "Steam Comm");
        await Delay(0.6);
        Check(brain.SteamKind == "library", $"an address is to come: she waits for it ({brain.SteamKind})");
        bubble.Fade();                             // (the line before it would be left to be read)
        watch.Show(true, "Steam Comm", "steamcommunity.com/id/other/", "Steam Community :: Rival");
        await WaitUntil(() => brain.SteamKind == "profile", 3);
        Check(brain.SteamKind == "profile" && brain.SteamName == "Rival" && bubble.Text.Contains("Rival"), $"the address came: someone's profile, by name ({brain.SteamKind}: {bubble.Text})");
        watch.Show(true, "Welcome to");
        await WaitUntil(() => brain.SteamKind == "store_front", 4);
        Check(brain.SteamKind == "store_front", $"no address came: she makes do with the title ({brain.SteamKind})");
        bubble.Fade();                             // (the line before it would be left to be read)
        watch.Show(false, "Welcome to", "/library/app/440");
        await WaitUntil(() => brain.SteamKind == "library_game", 3);
        Check(brain.SteamName == "Hat Fortress" && bubble.Text.Contains("Hat Fortress"), $"a game selected in the library: she names it ({bubble.Text})");
        brain.SteamPlayChance = 1;
        bubble.Fade();                             // (the line before it would be left to be read)
        watch.Play(440);
        Check(brain.SteamPlaying == "Hat Fortress" && data.PlayStart.Exists(l => l.Replace("{title}", "Hat Fortress") == bubble.Text), $"a game is started: she says so ({bubble.Text})");
        bubble.Fade();
        watch.Play(0);
        Check(brain.SteamPlaying == "" && data.PlayEnd.Exists(l => l.Replace("{title}", "Hat Fortress") == bubble.Text), $"the game ends: she says so ({bubble.Text})");
        await TestSteamGames(data, watch, brain, bubble);
        state.Ticks["games"] = false;
        brain.Refresh();
        Check(!watch.Watch, "the clause is switched off: the watch stops");
        _body.FollowActiveWindows = true;
        _desk.Close(steam);
        _desk.Close(other);
        brain.QueueFree();
        bubble.QueueFree();
        await Delay(0.2);
    }

    // Steam: whose game is it? A game in the shop, one in the cart, one of the user's, the one running, one played lately
    async Task TestSteamGames(SteamPages data, SteamWatchFake watch, Brain brain, SpeechBubble bubble)
    {
        var played = SteamWatchLog.ReadPlayed("\"UserLocalConfigStore\"\n{\n\"friends\"\n{\n\"apps\"\n{\n\"9\"\n{\n\"LastPlayed\"\t\"5\"\n}\n}\n}\n\"Software\"\n{\n\"valve\"\n{\n\"Steam\"\n{\n\"apps\"\n{\n"
            + "\"440\"\n{\n\"LastPlayed\"\t\"1700000000\"\n\"Playtime\"\t\"12\"\n\"cloud\"\n{\n\"LastPlayed\"\t\"1\"\n}\n}\n\"441\"\n{\n\"cloud\"\n{\n\"x\"\t\"y \\\"q\\\" {\"\n}\n}\n}\n}\n}\n}\n}\n");
        Check(played.Count == 2 && played[440] == 1700000000 && played[441] == 0,
            $"Steam's list of the account's games: the games and when each was played last, nothing else ({string.Join(", ", played.Select(p => $"{p.Key}:{p.Value}"))})");
        Check(SteamWatchLog.StorePage("https://store.steampowered.com/app/99/Dirt_Town/?snr=1") == "store.steampowered.com/app/99/Dirt_Town/"
            && SteamWatchLog.StorePage("https://store.steampowered.com/cart/") == "" && SteamWatchLog.StorePage("https://example.com/app/99/") == "",
            "the page before the cart only counts if it is a game's page in Steam's store");

        var now = DateTime.UtcNow;
        var names = new Dictionary<int, string> { [440] = "Hat Fortress", [441] = "Old Mine", [442] = "Fresh Box" };
        var library = new Dictionary<int, DateTime?> { [440] = now.AddDays(-2), [441] = now.AddDays(-400), [442] = null, [443] = now.AddDays(-60) };
        names[443] = "Middle Road";
        (string Kind, string Name) Of(bool browser, string address, string title = "", string from = "", int playing = 0, string inCart = "")
        {
            var f = data.Classify(new SteamView(browser, title.Length > 10 ? title[..10] : title, address, title, from), new[] { "SomePlayerName" }, new SteamPages.Facts
            {
                AppName = id => names.TryGetValue(id, out var n) ? n : "", Owns = library.ContainsKey, LastPlayed = id => library.TryGetValue(id, out var t) ? t : null,
                Playing = playing, InCart = inCart, Recent = "Hat Fortress", Now = now,
            });
            return (f?.Page.Kind ?? "", f?.Name ?? "");
        }
        const string shop = "store.steampowered.com/app/99/Dirt_Town_Deluxe/", cart = "store.steampowered.com/cart/";
        Check(Of(true, shop, "Dirt Town Deluxe on Steam") == ("game", "Dirt Town Deluxe") && Of(true, shop, "Save 20% on Dirt Town Deluxe on Steam") == ("sale", "Dirt Town Deluxe"),
            $"1. a game in the shop that is not yours: just a game she is curious about ({Of(true, shop, "Dirt Town Deluxe on Steam")})");
        Check(Of(true, cart, "Shopping Cart", shop) == ("cart_game", "Dirt Town Deluxe") && Of(true, cart, "Shopping Cart") == ("cart", "")
            && Of(true, cart, "Shopping Cart", inCart: "Dirt Town Deluxe") == ("cart", "Dirt Town Deluxe") && Of(true, cart, "Shopping Cart", "store.steampowered.com/app/440/Hat_Fortress/").Kind == "cart",
            $"2. the cart opened from a game's page: that game is in the cart, not yours ({Of(true, cart, "Shopping Cart", shop)})");
        Check(Of(true, "store.steampowered.com/app/440/Hat_Fortress/", "Hat Fortress on Steam") == ("game_owned", "Hat Fortress")
            && Of(true, "store.steampowered.com/app/440/Hat_Fortress/", "Save 50% on Hat Fortress on Steam").Kind == "game_owned"
            && Of(false, "/library/app/443") == ("library_game", "Middle Road"),
            $"3. a game of yours, in the shop or the library ({Of(true, "store.steampowered.com/app/440/Hat_Fortress/", "Hat Fortress on Steam")}, {Of(false, "/library/app/443")})");
        Check(Of(false, "/library/app/440", playing: 440).Kind == "library_playing" && Of(false, "/library/app/441", playing: 440).Kind != "library_playing",
            $"4. the game that is running ({Of(false, "/library/app/440", playing: 440)})");
        Check(Of(false, "/library/app/440").Kind == "library_recent" && Of(false, "/library/app/441").Kind == "library_dusty" && Of(false, "/library/app/442").Kind == "library_new"
            && Of(false, "/library/home") == ("library", "Hat Fortress"),
            $"5. played lately, long ago, never; and the library names the game played last ({Of(false, "/library/app/440")}, {Of(false, "/library/app/441")}, {Of(false, "/library/app/442")}, {Of(false, "/library/home")})");
        var wanted = new[] { "game", "sale", "cart_game", "cart" }.SelectMany(k => data.Of(k)!.Say).ToList();
        var yours = data.Pages.Where(p => p.Yours || p.Owned).SelectMany(p => p.Say).ToList();
        Check(!wanted.Intersect(yours).Any() && data.Of("game")!.Yours == false && data.Of("cart_game")!.Yours == false && data.Of("library_game")!.Yours && data.Of("game_owned")!.Yours,
            "no line about a game in the shop or the cart is also a line about a game of yours");
        Check(!wanted.Exists(l => l.Contains("{title} again") || l.Contains("you have got", StringComparison.OrdinalIgnoreCase) || l.Contains("you own", StringComparison.OrdinalIgnoreCase)),
            "the shop and cart lines do not speak of the game as yours");

        // the same through her: the fake Steam says what is whose
        watch.Apps[441] = "Old Mine";
        watch.Library[440] = now.AddDays(-2);
        watch.Library[441] = now.AddDays(-400);
        async Task<bool> Sees(string kind, bool browser, string title, string address, string full = "", string from = "")
        {
            bubble.Fade();
            watch.Show(browser, title, address, full, from);
            await WaitUntil(() => brain.SteamKind == kind, 3);
            return brain.SteamKind == kind && data.Of(kind)!.Say.Exists(l => l.Replace("{title}", brain.SteamName) == bubble.Text);
        }
        Check(await Sees("game", true, "Dirt Town ", shop, "Dirt Town Deluxe on Steam") && bubble.Text.Contains("Dirt Town Deluxe") && brain.SteamSeenInShop == "Dirt Town Deluxe",
            $"1. she looks at a game in the shop: curious, not hers to call yours ({brain.SteamKind}: {bubble.Text})");
        Check(await Sees("cart_game", true, "Shopping C", cart, "Shopping Cart", shop) && bubble.Text.Contains("Dirt Town Deluxe") && brain.SteamSeenInCart == "Dirt Town Deluxe",
            $"2. the cart opens right after it: she takes it that it went in ({brain.SteamKind}: {bubble.Text})");
        Check(await Sees("game_owned", true, "Hat Fortre", "store.steampowered.com/app/440/Hat_Fortress/", "Hat Fortress on Steam") && bubble.Text.Contains("Hat Fortress"),
            $"3. the shop page of a game of yours: she knows you have it ({brain.SteamKind}: {bubble.Text})");
        Check(await Sees("cart", true, "Shopping C", cart, "Shopping Cart") && brain.SteamName == "Dirt Town Deluxe",
            $"2. the cart again later: she remembers what she saw go in ({brain.SteamKind} {brain.SteamName}: {bubble.Text})");
        Check(await Sees("library_recent", false, "Shopping C", "/library/app/440") && bubble.Text.Contains("Hat Fortress"),
            $"5. a game played two days ago, in the library ({brain.SteamKind}: {bubble.Text})");
        Check(await Sees("library_dusty", false, "Shopping C", "/library/app/441") && bubble.Text.Contains("Old Mine"),
            $"5. a game not played for over a year ({brain.SteamKind}: {bubble.Text})");
        watch.Play(441);
        watch.Show(false, "Shopping C", "/library/app/440");
        await WaitUntil(() => brain.SteamKind == "library_recent", 3);
        Check(await Sees("library_playing", false, "Shopping C", "/library/app/441") && bubble.Text.Contains("Old Mine"),
            $"4. the library page of the game that is running ({brain.SteamKind}: {bubble.Text})");
        watch.Play(0);
        watch.Library[99] = now;                                                    // it was bought
        watch.Show(true, "Welcome to", "store.steampowered.com/", "Welcome to Steam");
        await WaitUntil(() => brain.SteamKind == "store_front", 3);
        Check(await Sees("cart", true, "Shopping C", cart, "Shopping Cart") && brain.SteamName == "" && brain.SteamSeenInCart == "",
            $"the game from the cart was bought: she no longer speaks of it as waiting in the cart ({brain.SteamName}: {bubble.Text})");
        // the debug buttons take real games as their example, each from the right side
        var owned = brain.DebugSteam("library_game");
        Check(owned.Contains("Hat Fortress") && bubble.Text.Contains("Hat Fortress") && !owned.Contains("Dirt Town"), $"debug, a kind about your games: the game played last is the example ({owned})");
        var shopped = brain.DebugSteam("game");
        Check(shopped.Contains("Dirt Town Deluxe") && !shopped.Contains("Hat Fortress"), $"debug, a kind about the shop: the last game seen there is the example ({shopped})");
        var started = brain.DebugSteamPlaying(true);
        Check(started.Contains("Hat Fortress") && bubble.Text.Contains("Hat Fortress"), $"debug, a game was started: a game of yours is the example ({started})");
        watch.Library.Clear();
        Check(brain.DebugSteam("library_game").Contains(Brain.SteamSampleName), "debug with no game to go by: a made-up name, said to be made up");
    }

    // 5b2: hiding behind a window: the overlay goes behind it, sinks out of sight, peeks (upper half only), travels; every interruption brings her back
    async Task TestHide()
    {
        _body.WanderEnabled = false;
        _body.LeaveChance = 0;
        _body.HideChance = 0;
        _body.HideSeconds = (0.3, 0.4);
        _body.PeekHoldSeconds = (0.2, 0.3);
        const int top = 400;
        var P = BodyController.BodyState.Perched;
        var edgeY = top - BodySprite.FeetY;
        async Task<WindowId> StandOn(DesktopRect r)
        {
            var id = _desk.Open(r);
            _desk.Focus(id);
            await WaitUntil(() => _body.State == P && _body.Perch == id, 6);
            await Delay(0.3);
            return id;
        }
        bool Visible(int y) => y + BodySprite.FeetY - BodySprite.Headroom < top;      // her top is above the window's top edge

        var w = await StandOn(new DesktopRect(500, top, 700, 700));
        Check(_body.State == P && _win.Position.Y == edgeY, $"she stands on the tall window (y {_win.Position.Y}, edge {edgeY})");
        var answer = _body.DebugHidePeek();
        Check(_body.IsHiding && _desk.BehindWindow == w, $"hiding: her window is placed behind the window she stood on ({answer})");
        await WaitUntil(() => _body.Hiding == BodyController.HideStage.Hidden, 3);
        Check(_body.Hiding == BodyController.HideStage.Hidden && !Visible(_win.Position.Y), $"fully hidden behind it (y {_win.Position.Y})");
        var peeked = false;
        var halfOnly = true;
        var looked = false;
        await WaitUntil(() =>
        {
            if (_body.Hiding == BodyController.HideStage.Peeking && Visible(_win.Position.Y))
            {
                peeked = true;
                var shown = top - (_win.Position.Y + BodySprite.FeetY - BodySprite.Headroom);
                if (shown > BodySprite.Headroom * 0.6) halfOnly = false;
                if (_sprite.Current is "turn_l" or "turn_r") looked = true;
            }
            return !_body.IsHiding;
        }, 15);
        Check(peeked && halfOnly, "she peeked out: her upper half above the top edge, no more");
        Check(looked, "she looked to a side with the turn poses");
        Check(!_body.IsHiding && _desk.BehindWindow.IsNone && _body.State == P, "afterwards she is back on top (always on top again)");
        await WaitUntil(() => _win.Position.Y == edgeY, 2);
        Check(_win.Position.Y == edgeY, $"standing on the edge again (y {_win.Position.Y})");

        // fast travel through a window that stands on the ground: she comes out at its side on foot, along the ground, never in the air
        var G = BodyController.BodyState.Ground;
        var groundY = Screen.End.Y - BodySprite.FeetY;
        var hitLeft = BodySprite.Hitbox.Min(p => p.X);
        var hitRight = BodySprite.Hitbox.Max(p => p.X);
        bool Outside(DesktopRect r) => _win.Position.X + hitRight <= r.X || _win.Position.X + hitLeft >= r.Right;
        _body.HideTravelTopChance = 0;
        var tall = new DesktopRect(500, top, 700, 700);
        var behind = false;
        var inAir = false;
        answer = _body.DebugHideTravel();
        await WaitUntil(() =>
        {
            behind |= _desk.BehindWindow == w;
            // in plain view beside the window, anywhere but on the ground
            if (_body.IsHiding && Outside(tall) && _win.Position.Y < groundY - 2) inAir = true;
            if (_body.State == BodyController.BodyState.Falling) inAir = true;
            return !_body.IsHiding && _body.State == G;
        }, 25);
        Check(behind && !_body.IsHiding && _desk.BehindWindow.IsNone, $"through the window: gone behind it, then out again ({answer})");
        Check(_body.State == G && Outside(tall) && _win.Position.Y == groundY, $"a window that stands on the ground: she comes out beside it, on the ground ({_body.State}, {_win.Position})");
        Check(!inAir, "... on foot: she was never beside it in the air");
        _desk.Close(w);
        await Delay(0.2);

        // ... through a window that hangs in the air: a peek round its side edge, then a short hop out, and she drops
        var high = new DesktopRect(500, top, 700, 400);
        w = await StandOn(high);
        var leaned = false;
        var leanedHidden = true;
        var hopped = false;
        var walkedOut = false;
        var lowestBefore = int.MaxValue;
        answer = _body.DebugHideTravel();
        await WaitUntil(() =>
        {
            if (_body.Hiding == BodyController.HideStage.Leaning && Math.Abs(_body.Lean) > 0.05f)
            {
                leaned = true;
                if (Outside(high) || _desk.BehindWindow != w) leanedHidden = false;      // her feet stay behind the window while she peeks
            }
            if (_body.Hiding == BodyController.HideStage.Leaving)
            {
                if (_win.Position.Y < lowestBefore) lowestBefore = _win.Position.Y;
                if (_sprite.Current is "walk_side" or "walkp_side") walkedOut = true;
            }
            if (_body.State == BodyController.BodyState.Falling && Outside(high)) hopped = true;
            return !_body.IsHiding && _body.State == G;
        }, 25);
        Check(leaned && leanedHidden, $"a window in the air: she peeks round its side edge from behind it ({answer})");
        Check(lowestBefore < top - BodySprite.FeetY + BodySprite.Headroom + 6 - 20, $"then a hop: she rises as she comes out (top y {lowestBefore})");
        Check(hopped && !walkedOut, "out beside the window she drops; she did not walk out through the air");
        Check(_body.State == G && Outside(high) && _desk.BehindWindow.IsNone && _body.Lean == 0f, $"she lands beside it, in front again ({_win.Position})");
        _body.HideTravelTopChance = 0.25;
        _desk.Close(w);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 5);

        // the window goes away while she hides
        w = await StandOn(new DesktopRect(500, top, 700, 700));
        _body.HideSeconds = (5, 5);
        _body.DebugHidePeek();
        await WaitUntil(() => _body.Hiding == BodyController.HideStage.Hidden, 3);
        _desk.Close(w);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 5);
        Check(_body.State == BodyController.BodyState.Ground && !_body.IsHiding && _desk.BehindWindow.IsNone, "the window closed while she hid: she falls and is on top again");

        // the window is moved while she hides: she moves with it
        w = await StandOn(new DesktopRect(500, top, 700, 700));
        _body.DebugHidePeek();
        await WaitUntil(() => _body.Hiding == BodyController.HideStage.Hidden, 3);
        _desk.Move(w, new DesktopRect(700, top + 40, 700, 700));
        Check(_body.IsHiding && _win.Position.X >= 700 && _win.Position.Y >= top + 40 - BodySprite.FeetY + BodySprite.Headroom, $"she hides along when the window moves ({_win.Position})");
        // it shrinks too small to hide her
        _desk.Move(w, new DesktopRect(700, top + 40, 700, 220));
        Check(!_body.IsHiding && _desk.BehindWindow.IsNone && _win.Position.Y == top + 40 - BodySprite.FeetY, "the window got too small: she climbs out on top");
        _desk.Close(w);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 5);

        // grabbed while hiding
        w = await StandOn(new DesktopRect(500, top, 700, 700));
        _body.DebugHidePeek();
        await WaitUntil(() => _body.Hiding == BodyController.HideStage.Hidden, 3);
        MovePointer(_win.Position + new Vector2I(60, 60));
        Button(true);
        Check(_body.State == BodyController.BodyState.Carried && !_body.IsHiding && _desk.BehindWindow.IsNone, "grabbed while hiding: she is carried and in front again");
        Button(false);
        _desk.Close(w);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 6);

        // a full-screen window (a game) comes to the front while she hides, and she does not hide while one is in front
        w = await StandOn(new DesktopRect(500, top, 700, 700));
        _body.DebugHidePeek();
        await WaitUntil(() => _body.Hiding == BodyController.HideStage.Hidden, 3);
        var full = _desk.Open(new DesktopRect(0, 0, Screen.Size.X, Screen.Size.Y));
        _desk.Fullscreen.Add(full.Value);
        _desk.Focus(full);
        Check(!_body.IsHiding && _desk.BehindWindow.IsNone, "a full-screen window came to the front: she stops hiding");
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 5);
        _desk.Close(w);
        w = _desk.Open(new DesktopRect(500, top, 700, 700));
        _body.PerchOn(w, false);
        var refused = _body.DebugHidePeek();
        Check(!_body.IsHiding, $"with a full-screen window in front she does not hide ({refused})");
        _desk.Close(full);
        _desk.Close(w);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 5);
        _body.HideSeconds = (2.0, 5.0);
        _body.PeekHoldSeconds = (0.6, 1.4);
        _body.LeaveChance = 0.12;
    }

    int SideHidePosX() => (int)Math.Round(1300 - 8 - BodySprite.Hitbox.Max(p => p.X));

    // 5b3: hiding at the side of a low window (one that reaches the taskbar): she steps behind its edge and leans out around it
    async Task TestHideSide()
    {
        var G = BodyController.BodyState.Ground;
        _body.WanderEnabled = false;
        _body.HideChance = 0;
        _body.SideHideChance = 0;
        _body.HideSeconds = (0.3, 0.4);
        _body.PeekHoldSeconds = (0.2, 0.3);
        var hitL = float.MaxValue; var hitR = float.MinValue;
        foreach (var p in BodySprite.Hitbox) { hitL = Math.Min(hitL, p.X); hitR = Math.Max(hitR, p.X); }
        var rect = new DesktopRect(600, 300, 700, Screen.End.Y - 300);      // reaches the bottom of the screen
        var w = _desk.Open(rect);
        _win.Position = new Vector2I(1000, GroundY);
        _body.StartOnGround();
        await Delay(0.3);
        bool Inside(bool allowTail = false) => _win.Position.X + hitL >= rect.X && _win.Position.X + hitR <= rect.Right;

        var answer = _body.DebugHideSide();
        Check(_body.IsHiding && answer.Contains("low window"), $"she goes to hide beside the low window ({answer})");
        await WaitUntil(() => _body.Hiding == BodyController.HideStage.Hidden, 15);
        Check(_body.Hiding == BodyController.HideStage.Hidden && _desk.BehindWindow == w, "she stepped behind it: her window is behind the window in the z-order");
        Check(Inside() && _body.Lean == 0 && _body.State == G, $"her body is entirely behind the window (x {_win.Position.X}, lean {_body.Lean})");
        var leaned = 0f;
        var leanedAs = new HashSet<string>();                  // what her sprite showed while she leaned
        await WaitUntil(() =>
        {
            if (_body.Hiding == BodyController.HideStage.Leaning && Math.Abs(_body.Lean) > Math.Abs(leaned)) leaned = _body.Lean;
            if (_body.Hiding == BodyController.HideStage.Leaning && _body.Lean != 0) leanedAs.Add(_sprite.Current);
            return !_body.IsHiding;
        }, 20);
        Check(leaned < -0.1f, $"she leaned out over the right edge with her front-facing body (lean {leaned:0.00}; negative = head to the right)");
        var edgeFrame = BodySprite.FrameX(rect.Right - SideHidePosX());
        Check(Math.Abs(leaned) >= _sprite.MinLeanForEye(false, edgeFrame) - 0.01f, $"even the smallest lean shows an eye ({Math.Abs(leaned):0.00} >= {_sprite.MinLeanForEye(false, edgeFrame):0.00})");
        Check(leanedAs.SetEquals(new[] { "idle" }), $"the lean is a turn of the front sprite, not the turn animation ({string.Join(", ", leanedAs)})");
        Check(!_body.IsHiding && _desk.BehindWindow.IsNone && _body.Lean == 0 && _body.State == G, "afterwards she is clear of the window, upright and on top again");
        Check(!Inside() && (_win.Position.X + hitL >= rect.Right || _win.Position.X + hitR <= rect.X), $"and she stands beside it, not in it (x {_win.Position.X})");

        // out the other side
        _win.Position = new Vector2I(300, GroundY);          // left of the window: she hides behind its left edge
        await Delay(0.2);
        answer = _body.DebugHideSideTravel();
        var behindSeen = false;
        await WaitUntil(() => { behindSeen |= _desk.BehindWindow == w; return !_body.IsHiding; }, 25);
        Check(behindSeen && !_body.IsHiding && _desk.BehindWindow.IsNone, $"behind the window she crossed to its other edge and came out ({answer})");
        Check(_win.Position.X + hitL >= rect.Right, $"she came out at the right edge, the other one (x {_win.Position.X})");

        // the window goes away
        _win.Position = new Vector2I(1000, GroundY);
        await Delay(0.2);
        _body.HideSeconds = (5, 5);
        _body.DebugHideSide();
        await WaitUntil(() => _body.Hiding == BodyController.HideStage.Hidden, 15);
        _desk.Close(w);
        Check(!_body.IsHiding && _desk.BehindWindow.IsNone && _body.Lean == 0 && _body.State == G, "the window closed while she hid: she stands there, on top again");
        // moved
        w = _desk.Open(rect);
        _body.DebugHideSide();
        await WaitUntil(() => _body.Hiding == BodyController.HideStage.Hidden, 15);
        _desk.Move(w, new DesktopRect(rect.X + 50, rect.Y, rect.Width, rect.Height));
        Check(!_body.IsHiding && _desk.BehindWindow.IsNone, "the window was moved while she hid: she comes out");
        // a maximized window is no full-screen program: clicking one elsewhere leaves her hidden
        _win.Position = new Vector2I(1000, GroundY);
        await Delay(0.3);
        _body.DebugHideSide();
        await WaitUntil(() => _body.Hiding == BodyController.HideStage.Hidden, 15);
        var maxed = _desk.Open(new DesktopRect(Screen.End.X, Screen.Position.Y, Screen.Size.X, Screen.Size.Y));
        _desk.Focus(maxed);
        Check(_body.IsHiding && _desk.BehindWindow == w, "a maximized window (not a full-screen program) came to the front elsewhere: she stays hidden");
        // a window in front of the space beside her edge: behind both she would be gone, so she comes out
        var beside = _desk.Open(new DesktopRect(rect.X + 50 + rect.Width, rect.Y, 500, rect.Height));
        _desk.Focus(beside);
        Check(!_body.IsHiding && _desk.BehindWindow.IsNone, "a window came to the front right beside her hiding place: she comes out instead of vanishing behind both");
        _desk.Close(beside);
        _desk.Close(maxed);
        // grabbed while leaning
        _body.HideSeconds = (0.2, 0.2);
        _body.PeekHoldSeconds = (3, 3);
        _win.Position = new Vector2I(1000, GroundY);
        await Delay(0.3);
        _body.DebugHideSide();
        await WaitUntil(() => _body.Hiding == BodyController.HideStage.Leaning && Math.Abs(_body.Lean) > 0.2f, 20);
        MovePointer(_win.Position + new Vector2I(120, 120));
        Button(true);
        Check(_body.State == BodyController.BodyState.Carried && !_body.IsHiding && _desk.BehindWindow.IsNone && _body.Lean == 0, "grabbed while leaning out: she is carried, upright and in front");
        Button(false);
        await WaitUntil(() => _body.State == G, 6);
        // a window that does not reach the taskbar is no place for it
        _desk.Close(w);
        w = _desk.Open(new DesktopRect(600, 300, 700, 400));
        var no = _body.DebugHideSide();
        Check(!_body.IsHiding, $"a window that does not reach the taskbar is not used ({no})");
        _desk.Close(w);
        _body.HideSeconds = (2.0, 5.0);
        _body.PeekHoldSeconds = (0.6, 1.4);
        await WaitUntil(() => _body.State == G, 5);
    }

    // 5b4: forcing a hide while she stands in front of the window (inside its span), and pressing it twice
    async Task TestHideInFront()
    {
        var G = BodyController.BodyState.Ground;
        _body.WanderEnabled = false;
        _body.HideSeconds = (0.3, 0.4);
        _body.PeekHoldSeconds = (0.2, 0.3);
        var rect = new DesktopRect(600, 300, 700, Screen.End.Y - 300);
        var w = _desk.Open(rect);
        foreach (var x in new[] { 760, 1000 })
        {
            _win.Position = new Vector2I(x, GroundY);
            _body.StartOnGround();
            await Delay(0.3);
            var a = _body.DebugHideSide();
            await WaitUntil(() => _body.IsHiding, 2);
            await WaitUntil(() => !_body.IsHiding, 30);
            await Delay(0.8);
            Check(!_body.IsHiding && _body.State == G && _sprite.Current == "idle" && _body.Lean == 0 && _desk.BehindWindow.IsNone,
                $"in front of the window at x {x}: the forced hide ran and she is standing normally again ({a}; {_sprite.Current}, lean {_body.Lean}, x {_win.Position.X})");
        }
        // standing in front of it, she walks out past the edge and comes back in from the side: she is never behind it without having walked there
        {
            _win.Position = new Vector2I(1000, GroundY);
            _body.StartOnGround();
            await Delay(0.3);
            _body.DebugHideSide();
            var wasBehind = false;
            var teleported = false;
            var last = _win.Position.X;
            var outside = false;
            var oL = BodySprite.Hitbox.Min(p => p.X);
            var oR = BodySprite.Hitbox.Max(p => p.X);
            await WaitUntil(() =>
            {
                var x = _win.Position.X;
                if (Math.Abs(x - last) > 90) teleported = true;                        // a jump, not walking
                last = x;
                if (!wasBehind && _desk.BehindWindow == w)
                {
                    wasBehind = true;
                    if (!outside) teleported = true;                                    // she went behind it without having been outside of it
                }
                if (_desk.BehindWindow.IsNone && (x + oL >= 1300 || x + oR <= 600)) outside = true;
                return _body.Hiding == BodyController.HideStage.Hidden;
            }, 20);
            Check(wasBehind && !teleported && outside, $"in front of the window she first walked out beside it, then in behind it (behind {wasBehind}, teleported {teleported}, outside {outside})");
            await WaitUntil(() => !_body.IsHiding, 30);
            await Delay(0.6);
        }
        // pressed again in the middle of a hide
        _win.Position = new Vector2I(1000, GroundY);
        _body.StartOnGround();
        await Delay(0.3);
        _body.DebugHideSide();
        await WaitUntil(() => _body.Hiding == BodyController.HideStage.Hidden, 15);
        _body.DebugHideSide();
        await WaitUntil(() => !_body.IsHiding, 30);
        await Delay(0.8);
        Check(!_body.IsHiding && _body.State == G && _sprite.Current == "idle" && _body.Lean == 0, $"pressed twice: she still ends up standing normally ({_sprite.Current})");
        // from the ground, towards a window she can climb (top hide), starting in front of it
        _desk.Close(w);
        w = _desk.Open(new DesktopRect(600, 450, 700, 600));
        _win.Position = new Vector2I(800, GroundY);
        _body.StartOnGround();
        await Delay(0.3);
        _body.ClimbReach = 800;
        var b = _body.DebugHidePeek();
        await WaitUntil(() => _body.IsHiding, 15);
        await WaitUntil(() => !_body.IsHiding, 40);
        await Delay(0.8);
        Check(!_body.IsHiding && _sprite.Current == "idle", $"top hide started in front of the window: finished, standing ({b}; {_body.State}, {_sprite.Current})");
        _body.ClimbReach = 600;
        _desk.Close(w);
        await WaitUntil(() => _body.State == G, 6);

        // the debug climb ignores the usual reach, and works when she is in the middle of a walk
        w = _desk.Open(new DesktopRect(300, 260, 600, 780));              // its top is 780 px above the ground: beyond her own reach of 600
        _win.Position = new Vector2I(1200, GroundY);
        _body.StartOnGround();
        _body.WanderEnabled = true;
        _body.WanderPause = (0.05, 0.05);
        await WaitUntil(() => _sprite.Current.EndsWith("_side") || _sprite.Current.StartsWith("turn"), 6);      // she is in the middle of a walk
        _body.WanderEnabled = false;
        var c = _body.DebugClimb();
        await WaitUntil(() => _body.State == BodyController.BodyState.Perched, 25);
        await Delay(0.5);
        Check(_body.State == BodyController.BodyState.Perched && _body.Perch == w && _sprite.Current == "idle", $"the debug climb works mid-walk and for a high window ({c}; {_body.State}, {_sprite.Current})");
        _body.WanderPause = (3.0, 7.0);
        _desk.Close(w);
        await WaitUntil(() => _body.State == G, 6);
    }

    // 5c: the contract: words from data, choices and signature saved and loaded again, the scroll window builds and reacts
    /// <summary>Her eyes follow the pointer: eight directions, changed only on crossing into another one.</summary>
    /// <summary>The debug menu's layout: a status pane that keeps its height, sections that fold out and are remembered.</summary>
    async Task TestDebugWindow(Brain brain)
    {
        const string path = "user://debug_selftest.cfg";
        DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(path));
        var win = new DebugWindow(brain, _desk) { Body = _body, Sprite = _sprite, SettingsFile = path };
        AddChild(win);
        win.Open(Screen);
        await Delay(0.3);
        Check(win.Size.X >= win.NeededWidth && win.Size.X <= Screen.Size.X && win.Size.Y <= Screen.Size.Y, $"debug menu: opens wide enough for its widest button and inside the screen ({win.Size}, needs {win.NeededWidth})");
        var height = win.StatusPaneHeight;
        win.ShowResult(string.Join(" ", System.Linq.Enumerable.Repeat("a very long answer", 300)));
        await Delay(0.3);
        Check(height > 100 && win.StatusPaneHeight == height, $"debug menu: the status pane keeps its height whatever the text ({height} -> {win.StatusPaneHeight})");
        Check(win.SectionOpen("switches") && !win.SectionOpen("references"), "debug menu: the long sections start folded");
        win.SetSectionOpen("references", true);
        win.SetSectionOpen("switches", false);
        var size = win.Size;
        win.Close();
        win.QueueFree();
        var again = new DebugWindow(brain, _desk) { Body = _body, Sprite = _sprite, SettingsFile = path };
        AddChild(again);
        again.Open(Screen);
        await Delay(0.2);
        Check(again.SectionOpen("references") && !again.SectionOpen("switches") && again.Size == size, "debug menu: the open sections and the size are remembered");
        again.Close();
        again.QueueFree();
        DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(path));
    }

    async Task TestGaze(Brain brain)
    {
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground && _sprite.Current == "idle", 6);
        var realPointer = _body.Pointer;
        var p = _body.EyePoint;
        _body.Pointer = () => p;
        Check(brain.GazeToward(new Vector2(300, 0), "") == "r" && brain.GazeToward(new Vector2(-300, -300), "") == "ul" && brain.GazeToward(new Vector2(0, 300), "") == "d",
            "gaze: right, up-left and down are told apart (screen y points down)");
        Check(brain.GazeToward(new Vector2(300, -140), "r") == "r" && brain.GazeToward(new Vector2(300, -200), "r") == "ur", "gaze: a little past a border she keeps looking where she looked, further on her eyes move");
        Check(brain.GazeAttentive, "she was just put down: the pointer has her attention");
        _desk.MovePointer();
        Check(_body.Gaze == "", "the pointer on her face: she looks straight ahead");
        p = _body.EyePoint + new Vector2I(-500, 0);
        _desk.MovePointer();
        Check(_body.Gaze == "l" && _sprite.GazeShowing && !_sprite.FaceShowing && !_sprite.LidsPaused, $"the pointer to her left: her eyes turn left, and she still blinks ({_body.Gaze})");
        p = _body.EyePoint + new Vector2I(400, -400);
        _desk.MovePointer();
        Check(_body.Gaze == "ur", $"the pointer up to her right: up-right ({_body.Gaze})");
        _sprite.SetFace("pout");
        Check(_sprite.FaceShowing && !_sprite.GazeShowing && _body.Gaze == "ur", "a face wins over the gaze, which is kept underneath");
        _sprite.ClearFace();
        Check(_sprite.GazeShowing, "the face gone: her eyes are on the pointer again");
        brain.GazeRestSeconds = 0.3;
        _desk.MovePointer();
        await WaitUntil(() => _body.Gaze == "", 3);
        Check(_body.Gaze == "", "the pointer still for a while: she looks ahead again");
        brain.GazeFollows = false;
        p = _body.EyePoint + new Vector2I(-500, 0);
        _desk.MovePointer();
        Check(_body.Gaze == "" && !brain.GazeAttentive, "switched off: her eyes stay put");
        brain.GazeFollows = true;
        _desk.MovePointer();
        Check(_body.Gaze == "", "left alone, the pointer moving does not draw her eyes: she looks out of the screen");
        brain.GazeGlanceSeconds = (0.4, 0.4);
        brain.TriggerGlanceForTest();
        _desk.MovePointer();
        Check(_body.Gaze == "l" && brain.GazeAttentive, $"now and then its movement catches her eye: a glance ({_body.Gaze})");
        await WaitUntil(() => !brain.GazeAttentive, 3);
        _desk.MovePointer();
        Check(_body.Gaze == "" && !brain.GazeAttentive, "the glance over: she looks ahead again and the pointer is left alone");
        brain.GazeGlanceSeconds = (2, 6);
        brain.GazeRestSeconds = 4;
        _body.Pointer = realPointer;
    }

    /// <summary>The speech bubble goes where she goes; when she moves fast it lets go, slides on a little and stays there until the next line.</summary>
    async Task TestBubble()
    {
        var area = new Rect2I(0, 0, 4000, 3000);
        var her = new Window { Position = new Vector2I(1500, 1500) };      // (a stand-in for her window: only its position is read)
        var offset = new Vector2I(100, 40);
        Vector2I? held = null;
        var bubble = new SpeechBubble(her, offset, () => area) { Holder = () => held };
        AddChild(bubble);
        bool Over(Vector2I point) => Math.Abs(bubble.Position.X + bubble.Size.X / 2 - point.X) <= 1 && bubble.BottomY == point.Y - 2;
        bubble.Say("A line long enough to want reading in peace.", 60);
        Check(Over(her.Position + offset) && bubble.TailOut && bubble.Attached, $"a new line appears right over her head ({bubble.Position})");

        for (var i = 0; i < 40; i++)                                        // a walk: about 100 px a second
        {
            her.Position += new Vector2I(5, 0);
            await Delay(0.05);
        }
        await Delay(0.1);
        Check(bubble.Attached && Over(her.Position + offset) && bubble.TailOut, $"she walks: the bubble goes with her ({bubble.Position})");

        var before = bubble.Position;
        for (var i = 0; i < 10; i++)                                        // thrown: about 1600 px a second, to the right and down
        {
            her.Position += new Vector2I(80, 40);
            await Delay(0.05);
        }
        await Delay(0.5);
        var slid = bubble.Position - before;
        Check(!bubble.Attached && slid.X > 0 && slid.Y > 0 && slid.X <= 140 && slid.X > slid.Y,
            $"she shoots off: it lets go and only slides on a little the way she went ({slid} of her (800, 400))");
        Check(!bubble.TailOut, "and with her gone its tail is in");
        var rest = bubble.Position;
        await Delay(2.0);
        Check(bubble.Position == rest, "then it stays where it came to rest");
        area = new Rect2I(4000, 0, 4000, 3000);                             // she has been flung over to another monitor
        await Delay(0.3);
        Check(bubble.Position == rest, $"she lands on another monitor: the bubble is not pulled over to it ({bubble.Position})");
        area = new Rect2I(0, 0, 4000, 3000);
        for (var i = 0; i < 20; i++)
        {
            her.Position += new Vector2I(5, 0);
            await Delay(0.05);
        }
        Check(bubble.Position == rest && !bubble.Attached, "she walks on elsewhere: it does not take up with her again");
        her.Position = (Vector2I)bubble.Anchor - offset + new Vector2I(30, 20);
        await Delay(0.5);
        Check(bubble.TailOut && bubble.Position == rest, "she comes back to it: the tail points at her again, the box stays");
        // a line that waits its turn, and how long a line shows
        Check(SpeechBubble.ReadTime(new string('a', 100)) > SpeechBubble.ReadTime(new string('a', 50)) * 1.5, "a long line gets clearly more time than a short one");
        const string first = "The first line, which somebody is still reading.";
        bubble.Say(first, 0.1);
        bubble.SayWhenFree("Second.");
        bubble.SayWhenFree("Third.");
        await Delay(SpeechBubble.ReadTime(first) * 0.8);
        Check(bubble.Text == first && bubble.HasWaiting, $"asked for too short a time it still shows until it is read, and nothing cuts it off ({bubble.Text})");
        await WaitUntil(() => bubble.Text == "Third.", 5);
        Check(bubble.Text == "Third." && !bubble.HasWaiting, $"then the newest of the waiting lines is said ({bubble.Text})");
        bubble.Say(first);
        bubble.SayWhenFree("Stale.", patience: 0.5);
        await WaitUntil(() => !bubble.Visible, 10);
        await Delay(0.3);
        Check(!bubble.Visible, "a line that waited too long is dropped");
        var free = false;
        bubble.SayWhenFree("Busy.", ready: () => free);
        await Delay(1.0);
        Check(!bubble.Visible && bubble.HasWaiting, "not a good moment: it goes on waiting");
        free = true;
        await WaitUntil(() => bubble.Text == "Busy.", 3);
        Check(bubble.Text == "Busy.", "and is said when it is one");

        bubble.Say("Next.", 60);
        Check(bubble.Attached && Over(her.Position + offset), "the next line is attached to her again");

        // held: the bubble belongs to the pointer, whatever she does around it
        her.Position = new Vector2I(2600, 2000);
        held = new Vector2I(2700, 1900);
        bubble.Say("Put me down.", 60);
        var atPointer = bubble.Position;
        Check(Over(held.Value - new Vector2I(0, bubble.HolderGap)), $"held: a new line appears above the pointer ({atPointer})");
        for (var i = 0; i < 12; i++)
        {
            her.Position = new Vector2I(2600 + (int)(300 * Math.Cos(i)), 2000 + (int)(300 * Math.Sin(i)));     // spun around the pointer
            await Delay(0.1);
        }
        Check(bubble.Position == atPointer && bubble.TailOut && bubble.Attached, "she is spun around the pointer: the bubble does not move at all");
        for (var i = 0; i < 20; i++)
        {
            held = held.Value + new Vector2I(4, -2);
            await Delay(0.05);
        }
        await Delay(0.1);
        Check(bubble.Attached && Over(held.Value - new Vector2I(0, bubble.HolderGap)), "she is carried along slowly: it goes with the pointer");
        held = null;
        her.Position = new Vector2I(2600, 2400);
        bubble.Say("Down again.", 60);
        Check(Over(her.Position + offset) && bubble.TailOut, "put down, the next line appears over her head");

        her.Position = new Vector2I(area.End.X - 110, 2000);
        bubble.Say("At the edge.", 60);
        Check(bubble.Position.X + bubble.Size.X == area.End.X, "at the screen's edge it stays on the screen");
        bubble.QueueFree();
        her.QueueFree();
    }

    async Task TestBrain()
    {
        var text = ContractText.Load();
        var remarks = Remarks.Load();
        Check(remarks.ForWindow(new WindowInfo("Budget.xlsx - Excel", "EXCEL")) != null, "a spreadsheet window has a remark");
        Check(remarks.ForWindow(new WindowInfo("Password reset", "chrome")) is { } r1 && r1 == remarks.ForWindow(new WindowInfo("x", "chrome")), "a plain word matches whole words only (Password is not Word)");
        Check(remarks.IsGame("Steam") && !remarks.IsGame("explorer"), "game programs are recognised");

        var state = ContractState.LoadOrNew(text, "user://brain_selftest.json");
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => Screen);
        AddChild(bubble);
        var brainNames = new Names(text, () => state);
        var brain = new Brain(_desk, _body, bubble, () => state, remarks) { RemarkCooldown = 0, RemarkChance = 1, GrabChance = 1, Names = brainNames };
        AddChild(brain);
        var w = _desk.Open(new DesktopRect(200, 400, 600, 400));
        _desk.SetInfo(w, "Budget.xlsx - Excel", "EXCEL");

        _desk.Focus(w);
        Check(bubble.Text == "", "unsigned contract: she says nothing about windows");
        state.Signed = true;
        _desk.Focus(w);
        Check(bubble.Text == "", "signed but Clause 3 not ticked: she still does not look at window titles");
        state.Ticks["windows"] = true;
        _desk.Focus(w);
        Check(bubble.Showing && bubble.Text.Length > 0, "ticked: she remarks on the window that came to the front");
        Check(brain.Faces.Names.Count > 20 && brain.Faces.Names.All(m => brain.Faces.FacesFor(m, "gremlin").All(f => f == "normal" || _sprite.FaceNames.Contains(f))),
            "faces.json: every moment names faces the art has");
        Check(brain.Faces.FacesFor("window", "").Contains(_body.FaceName), $"the remark comes with a face of the 'window' moment ({_body.FaceName})");
        bubble.Fade();
        await WaitUntil(() => !bubble.Visible, 3);
        Check(!bubble.Visible, "the bubble fades away");

        // the desktop, system pop-ups and listed system windows are no programs: she says nothing about them
        var desktop = _desk.Open(new DesktopRect(100, 100, 300, 200));
        _desk.SetInfo(desktop, "Program Manager", "explorer");
        _desk.Shell.Add(desktop.Value);
        _desk.Focus(desktop);
        Check(!bubble.Showing && brain.LastDecision.StartsWith("not a program"), $"the desktop comes to the front: no remark ({brain.LastDecision})");
        var popup = _desk.Open(new DesktopRect(100, 100, 300, 200));
        _desk.SetInfo(popup, "Helper", "SomeTool");
        _desk.NotPrograms.Add(popup.Value);
        _desk.Focus(popup);
        Check(!bubble.Showing && brain.LastDecision.StartsWith("not a program"), "a system pop-up or helper window: no remark");
        var switcher = _desk.Open(new DesktopRect(100, 100, 300, 200));
        _desk.SetInfo(switcher, "Task Switching", "explorer");
        _desk.Focus(switcher);
        Check(!bubble.Showing && brain.LastDecision.Contains("ignore_windows"), $"a window on the ignore list: no remark ({brain.LastDecision})");
        foreach (var gone in new[] { desktop, popup, switcher }) _desk.Close(gone);
        _desk.Focus(w);
        bubble.Fade();
        await WaitUntil(() => !bubble.Visible, 3);

        // the naming clause: she remarks when her word for the user really changes, and every line passes through the names
        brain.ReactToField("you");
        Check(!bubble.Visible, "names: a line left as it was gets no remark");
        state.Fields["you"] = "Mira";
        brain.ReactToField("you");
        Check(bubble.Showing && remarks.ContractName.Contains(bubble.Text), $"names: a new name gets a remark ({bubble.Text})");
        Check(brain.Faces.FacesFor("contract_name", "").Contains(_body.FaceName), $"... with a face ({_body.FaceName})");
        bubble.Fill = brainNames.Fill;
        state.Fields["you"] = "Pip";
        brain.ReactToField("you");
        Check(bubble.Text.Contains("Pip", StringComparison.OrdinalIgnoreCase) && !bubble.Text.Contains('{'), $"names: the bubble fills the name in ({bubble.Text})");
        state.Choices["others"] = "lord";
        brain.ReactToClause("others");
        Check(bubble.Text.Contains("lord", StringComparison.OrdinalIgnoreCase) && !bubble.Text.Contains('{'), $"names: a new word for other people gets a remark ({bubble.Text})");
        state.Fields["you"] = "lord";
        brain.ReactToField("you");
        Check(remarks.ContractNameSame.Select(brainNames.Fill).Contains(bubble.Text), $"names: the same word for the user and everybody else gets its own remark ({bubble.Text})");
        state.Fields.Remove("you");
        brain.ReactToField("you");
        Check(remarks.ContractNameDefault.Select(brainNames.Fill).Contains(bubble.Text), $"names: back to her own word ({bubble.Text})");
        bubble.Fill = null;
        state.Choices["others"] = "big";
        bubble.Fade();
        await WaitUntil(() => !bubble.Visible, 3);

        await Delay(1.0);                              // (a remark's own timer may still be running)
        state.Choices["mischief"] = "angelic";
        brain.TriggerIgnoredForTest();
        Check(bubble.Text == "", "angelic: she does not complain about being ignored");
        Check(brain.Faces.FacesFor("ignored", "angelic").Contains(_body.FaceName), $"... but she looks it ({_body.FaceName})");
        state.Choices["mischief"] = "cheeky";
        brain.TriggerIgnoredForTest();
        Check(bubble.Showing, "cheeky: she complains about being ignored");
        Check(remarks.TumbleSay.Length >= 3 && remarks.SuckSay.Length > 0 && remarks.PopSay.Length > 0, "her cries for tumbling, the crystal's pull and the pop-out load from data");
        bubble.Fade();
        await WaitUntil(() => !bubble.Visible, 3);
        _body.StartTumble(new Vector2(0, -400), 3f);
        Check(bubble.Showing && remarks.TumbleSay.Contains(bubble.Text), $"cheeky: she cries out when she is thrown ({bubble.Text})");
        Check(_body.FaceName == "scream", $"thrown: she screams ({_body.FaceName})");
        await WaitUntil(() => !_body.Tumbling, 8);
        await WaitUntil(() => _body.FaceName == "dizzy", 3);       // (she is on her feet a moment after she has come to rest)
        Check(_body.FaceName == "dizzy", $"the tumble over: she is dizzy ({_body.FaceName})");
        state.Choices["mischief"] = "angelic";
        bubble.Fade();
        await WaitUntil(() => !bubble.Visible, 3);
        _body.StartTumble(new Vector2(0, -400), 3f);
        Check(!bubble.Visible, "angelic: she is thrown in silence");
        await WaitUntil(() => !_body.Tumbling, 8);
        state.Choices["mischief"] = "cheeky";
        _body.Screens = () => new[] { Screen };
        _win.Position = new Vector2I(_win.Position.X, GroundY);      // (the throw may have set her down on a window: the tests after this expect the ground)
        _body.StartOnGround();
        await Delay(0.3);
        bubble.Fade();
        await Delay(0.5);

        brain.GrabFaceSeconds = 0.3;
        _body.BeginCarry();
        Check(_body.FaceName == "startled", $"picked up: startled first ({_body.FaceName})");
        await Delay(0.5);                              // she protests once she has leaped up to the pointer
        Check(bubble.Showing, "cheeky: she protests when picked up");
        const string unread = "Something long enough that it takes a while to read it all.";
        bubble.Say(unread);
        Check(brain.Faces.FacesFor("carried", "cheeky").Contains(_body.FaceName) && _sprite.FaceShowing, $"held: the face of a cheeky one being carried, on the hanging pose ({_body.FaceName})");
        _body.EndCarry();
        Check(_body.FaceName == "", $"put down: her own face again ({_body.FaceName})");
        Check(bubble.Showing && bubble.Text == unread, $"put down: what she was saying stays up until it is read ({bubble.Text})");
        _body.StartTumble(new Vector2(0, -400), 3f);
        Check(bubble.Text == unread, $"thrown while a line is unread: no cry in its place ({bubble.Text})");
        await WaitUntil(() => !_body.Tumbling, 8);
        _win.Position = new Vector2I(_win.Position.X, GroundY);
        _body.StartOnGround();
        bubble.Fade();
        await Delay(0.5);
        _sprite.ClearFace();
        await TestGaze(brain);
        await TestDebugWindow(brain);
        await Delay(1.0);
        bubble.Fade();
        await Delay(0.5);
        // Clause 5: typing rhythm. The keyboard watch exists only while ticked; only timing is used, never which keys.
        double clock = 1000;
        var hour = 14;
        brain.Seconds = () => clock;
        brain.Now = () => new DateTime(2026, 12, 3, hour, 0, 0);
        brain.LongStreakSeconds = 10;
        Check(!_desk.KeyWatch, "Clause 5 not ticked: the keyboard watch is off");
        for (var i = 0; i < 30; i++) { clock += 1; _desk.PressKey(); }
        Check(bubble.Text == "", "Clause 5 not ticked: typing is not noticed");
        state.Ticks["typing"] = true;
        brain.RefreshKeyWatch();
        Check(_desk.KeyWatch, "Clause 5 ticked: the keyboard watch is on");
        for (var i = 0; i < 5; i++) { clock += 0.3; _desk.PressKey(); }
        Check(bubble.Text == "", "a short burst of typing at midday gets no remark");
        for (var i = 0; i < 12; i++) { clock += 1; _desk.PressKey(); }
        Check(bubble.Showing && remarks.TypingStreakSay.Contains(bubble.Text), "a long streak of typing gets a remark");
        bubble.Fade();
        await Delay(0.5);
        clock += 100;                            // a pause ends the streak
        hour = 2;
        for (var i = 0; i < 25; i++) { clock += 0.2; _desk.PressKey(); }
        Check(bubble.Showing && remarks.TypingLateSay.Contains(bubble.Text), "typing at 02:00 gets an up-late remark");
        bubble.Fade();
        await Delay(0.5);
        for (var i = 0; i < 25; i++) { clock += 0.2; _desk.PressKey(); }
        Check(bubble.Text == "", "the up-late remark is not repeated straight away");
        state.Ticks["typing"] = false;
        brain.RefreshKeyWatch();
        Check(!_desk.KeyWatch, "Clause 5 unticked: the keyboard watch is off again");

        // she comments on the scroll while it is filled in, even before it is signed
        async Task Quiet() { bubble.Fade(); await Delay(0.5); }
        state.Signed = false;
        state.Ticks["windows"] = false;
        brain.ReactToClause("windows");
        Check(bubble.Showing && remarks.ContractTickOff["windows"].Contains(bubble.Text), "unticking Clause 3 gets a comment");
        await Quiet();
        state.Ticks["windows"] = true;
        brain.ReactToClause("windows");
        Check(remarks.ContractTickOn["windows"].Contains(bubble.Text), "ticking Clause 3 gets a comment");
        await Quiet();
        state.Choices["mischief"] = "gremlin";
        brain.ReactToClause("mischief");
        Check(remarks.ContractMischief["gremlin"].Contains(bubble.Text), "choosing Gremlin gets a comment");
        await Quiet();
        foreach (var k in new[] { "windows", "games", "typing", "weather" }) state.Ticks[k] = true;
        brain.ReactToClause("weather");
        Check(remarks.ContractAllOn.Contains(bubble.Text), "ticking the last optional box gets the 'you trust me' comment");
        await Quiet();
        brain.ReactToSigned();
        Check(remarks.ContractSignedAll.Contains(bubble.Text), "signing with everything ticked");
        await WaitUntil(() => !brain.WrappingUp, 30);       // (nothing is said until her closing words are done)
        await Quiet();
        foreach (var k in new[] { "windows", "games", "typing", "weather" }) state.Ticks[k] = false;
        brain.ReactToSigned();
        Check(remarks.ContractSignedNone.Contains(bubble.Text), "signing with nothing ticked: the polite statue");
        await WaitUntil(() => !brain.WrappingUp, 30);
        await Quiet();
        state.Ticks["games"] = true;
        brain.ReactToSigned();
        Check(remarks.ContractSigned.Contains(bubble.Text), "signing with some boxes ticked");
        await WaitUntil(() => !brain.WrappingUp, 30);
        await Quiet();
        brain.ReactToClosedEarly();
        Check(remarks.ContractClosedEarly.Contains(bubble.Text), "closing the scroll early gets a comment");
        await Quiet();

        // Clause 6: weather. Nothing is asked unless the clause is ticked, the contract signed and a town written.
        Check(SkyKind.Category(new WeatherReport("x", 95, 10, true)) == "storm" && SkyKind.Category(new WeatherReport("x", 63, 10, true)) == "rain"
            && SkyKind.Category(new WeatherReport("x", 73, -3, true)) == "snow" && SkyKind.Category(new WeatherReport("x", 0, 31, true)) == "hot"
            && SkyKind.Category(new WeatherReport("x", 0, 15, true)) == "clear" && SkyKind.Category(new WeatherReport("x", 3, 15, true)) == "cloudy",
            "weather codes become storm, rain, snow, hot, clear, cloudy");
        await WaitUntil(() => !brain.WrappingUp, 30);       // (the closing words after the signing above are not cut into, and nothing else is said until they are done)
        await Quiet();
        var fake = new WeatherFake { Report = new WeatherReport("Testville", 63, 9, true) };
        brain.Weather = fake;
        brain.UrgeScale = 0;                         // no shot at the pointer (and a word about it) between the weather lines
        brain.WeatherCooldown = 0;
        state.Signed = true;
        state.Ticks["weather"] = false;
        state.Ticks["town_auto"] = false;            // (the scroll starts with the town left to her; these checks are about a written town)
        state.Fields["town"] = "Testville";
        brain.Refresh();
        Check(fake.Asked == 0, "Clause 6 not ticked: the weather service is never asked");
        state.Ticks["weather"] = true;
        state.Fields["town"] = "";
        brain.Refresh();
        Check(fake.Asked == 0, "no town written: the weather service is never asked");
        state.Fields["town"] = "Testville";
        brain.Refresh();
        Check(fake.Asked == 1 && fake.LastTown == "Testville", "ticked, signed and a town written: she asks once");
        Check(bubble.Showing && bubble.Text.Length > 0 && !bubble.Text.Contains('{') && brain.LastSky == "rain", $"rain gets a remark ({bubble.Text})");
        await Quiet();
        brain.Refresh();
        Check(fake.Asked == 1, "another box changing does not ask again");
        state.Signed = false;
        brain.Refresh();
        state.Signed = true;
        brain.Refresh();
        Check(fake.Asked == 2, "after the contract is torn up and signed again she asks again");
        await Quiet();
        fake.Report = null;
        state.Fields["town"] = "Nowhere";
        brain.Refresh();
        Check(fake.Asked == 3 && bubble.Text == "", "an unknown town or no connection: she stays quiet");
        // the scroll is told how the look went: a name the service knows nothing of, against a service that did not answer
        var places = new List<PlaceStatus>();
        void Noted(PlaceStatus s) => places.Add(s);
        brain.PlaceChecked += Noted;
        fake.UnknownTowns.Add("Nowhereton");
        state.Fields["town"] = "Nowhereton";
        brain.Refresh();
        Check(places.Count > 0 && places[^1].State == PlaceState.Unknown, "a name nobody knows: the scroll is told it cannot be found");
        state.Fields["town"] = "Elsewhere";
        brain.Refresh();
        Check(places[^1].State == PlaceState.Offline, "no answer from the service: not reported as a wrong name");
        fake.Report = new WeatherReport("Testville", 3, 15, true, Where: "Testville, Testland");
        state.Fields["town"] = "Testville";
        brain.Refresh();
        Check(places[^1] is { State: PlaceState.Found, Where: "Testville, Testland" }, "a name that is found: the scroll is told where");
        brain.PlaceChecked -= Noted;
        fake.Report = null;
        await Quiet();
        await Quiet();

        // the town left to her: the network address finds it, a written town is ignored while the box is ticked
        Check(SkyKind.TempBand(-2) == "freezing" && SkyKind.TempBand(5) == "cold" && SkyKind.TempBand(12) == "cool" && SkyKind.TempBand(18) == "mild"
            && SkyKind.TempBand(25) == "warm" && SkyKind.TempBand(30) == "hot", "temperatures become freezing, cold, cool, mild, warm, hot");
        fake.Report = new WeatherReport("Autoville", 63, 9, true);
        fake.Asked = 0; fake.AskedHere = 0;
        state.Fields["town"] = "Testville";
        state.Ticks["town_auto"] = true;
        brain.Refresh();
        Check(fake.AskedHere == 1 && fake.LastTown == "", "the town left to her: she asks about 'here', not the written town");
        Check(bubble.Showing && bubble.Text.Length > 0 && !bubble.Text.Contains('{'), $"rain remark for the detected town ({bubble.Text})");
        var wearRain = remarks.WeatherWear["rain"];
        Check(Array.Exists(wearRain, w => bubble.Text.EndsWith(w)), "rain: the remark ends with what to wear for rain");
        await Quiet();
        state.Ticks["town_auto"] = false;
        brain.Refresh();
        Check(fake.AskedHere == 1 && fake.LastTown == "Testville", "the box unticked: the written town is asked about again");
        await Quiet();
        fake.Report = new WeatherReport("Autoville", 3, 30, true);
        state.Ticks["town_auto"] = true;
        brain.Refresh();
        Check(brain.LastBand == "hot" && bubble.Showing && Array.Exists(remarks.WeatherWear["hot"], w => bubble.Text.EndsWith(w)), $"a hot cloudy day: she says the temperature and what to wear ({bubble.Text})");
        await Quiet();
        // a change during the quiet time is not lost: it is owed, and said the moment the quiet time is over
        brain.WeatherCooldown = 2.5;
        fake.Report = new WeatherReport("Autoville", 3, 5, true);
        brain.AskWeatherNow();
        await Delay(0.3);
        Check(!bubble.Showing && brain.LastBand == "cold", "a change within the quiet time: nothing yet");
        clock += 3;                                  // (her clock is the test's: the quiet time ends when it is moved on)
        await WaitUntil(() => bubble.Showing, 5);
        Check(bubble.Showing && Array.Exists(remarks.WeatherWear["cold"], w => bubble.Text.EndsWith(w)), $"the quiet time over: the owed remark about the cold is said ({bubble.Text})");
        brain.WeatherCooldown = 0;
        await Quiet();
        // the weather never cuts into what she is saying: it waits until that has been read
        bubble.Say("a word about the fish she has just caught");
        var fishy = bubble.Text;
        fake.Report = new WeatherReport("Autoville", 3, 30, true);
        brain.AskWeatherNow();
        await Delay(1.0);
        Check(brain.LastBand == "hot" && bubble.Text == fishy, $"the weather changes while she talks: she finishes first ({bubble.Text})");
        await WaitUntil(() => bubble.Showing && bubble.Text != fishy, 15);
        Check(Array.Exists(remarks.WeatherWear["hot"], w => bubble.Text.EndsWith(w)), $"and then she tells about the weather ({bubble.Text})");
        await Quiet();
        // fixed times of the day: the first answer in a new part of the day brings its own sky update, once
        var realNow = brain.Now;
        brain.WeatherSlotGap = 0.1;
        brain.Now = () => new DateTime(2030, 1, 1, 12, 5, 0);
        clock += 5;
        brain.AskWeatherNow();
        await Delay(0.3);
        Check(bubble.Showing && remarks.WeatherSlot["midday"].Any(p => bubble.Text.StartsWith(p)), $"midday: the scheduled update opens with the midday words ({bubble.Text})");
        await Quiet();
        brain.AskWeatherNow();
        await Delay(0.3);
        Check(!bubble.Showing, "the same part of the day again with nothing changed: nothing more is said");
        brain.Now = () => new DateTime(2030, 1, 1, 3, 0, 0);
        clock += 5;
        brain.AskWeatherNow();
        await Delay(0.3);
        Check(bubble.Showing && remarks.WeatherSlot["night"].Any(p => bubble.Text.StartsWith(p)), $"3 in the morning is still the night's slot ({bubble.Text})");
        brain.Now = realNow;
        brain.WeatherSlotGap = 1200;
        await Quiet();
        state.Ticks["town_auto"] = false;

        brain.QueueFree();
        bubble.QueueFree();
    }

    // 5d: the first-run intro: crystal out of a portal, three clicks, she steps out and talks, poking makes her miffed, closing early is remembered
    // a chase moves at her own speed whatever the frame rate (it once moved a whole pixel per frame, i.e. at the monitor's rate)
    async Task TestChaseSpeed()
    {
        _body.SetWandering(false);
        await WaitUntil(() => _body.IdleOnGround, 15);
        _body.AbortWalk();
        _win.Position = new Vector2I(200, GroundY);
        _body.StartOnGround();
        _body.SetWandering(false);
        await Delay(0.3);
        var goal = 1700;
        Check(_body.Chase(() => goal, 6, 30, null, null, endInSide: false, speed: 1.6f), "she starts a chase");
        await Delay(0.8);                                  // (the turn into the side view is over)
        var x0 = _win.Position.X;
        var t0 = Time.GetTicksMsec();
        await Delay(2.0);
        var seconds = (Time.GetTicksMsec() - t0) / 1000.0 * Engine.TimeScale;
        var speed = (_win.Position.X - x0) / seconds;
        var want = _sprite.SpeedOf("walk_side", 0) * 1.6f;
        Check(Math.Abs(speed - want) < want * 0.15, $"the chase covers ground at her speed, not the frame rate's ({speed:0} px/s, wanted {want:0})");
        _body.AbortWalk();
        await Delay(0.3);
    }
    // her references: data loads, seasons follow the date, the contract gates them, and they take the place of ordinary lines
    async Task TestReferences()
    {
        var refs = References.Load();
        Check(refs.Entries.Count > 50 && refs.Entries.Select(e => e.Id).Distinct().Count() == refs.Entries.Count, $"the references load from data, every id once ({refs.Entries.Count})");
        Check(refs.Entries.All(e => e.Franchise.Length > 0 && e.On.Length > 0 && e.On.All(m => m.Length > 0) && (!e.On.Contains("window") || e.Match.Length > 0 || e.Theme.Length > 0)
            && (e.Season.Length == 0 || refs.Seasons.Contains(e.Season)) && (e.Theme.Length == 0 || refs.Themes.ContainsKey(e.Theme))),
            "every reference has a franchise and a moment, window ones have match words or a theme, and its season and theme exist");
        Check(refs.Themes.Count >= 10 && refs.Themes.Keys.All(t => refs.Entries.Any(e => e.Theme == t)), $"the themes load, each with lines ({refs.Themes.Count})");
        Check(refs.InSeason("christmas", new DateTime(2026, 12, 24)) && !refs.InSeason("christmas", new DateTime(2026, 7, 1))
            && refs.InSeason("new_year", new DateTime(2026, 12, 31)) && refs.InSeason("new_year", new DateTime(2027, 1, 1)), "seasons follow the date, also over new year");
        var summer = new DateTime(2026, 7, 1, 14, 0, 0);
        var minecraft = new WindowInfo("Minecraft 1.21", "javaw");
        var film = new WindowInfo("The Matrix (1999) - VLC media player", "vlc");
        Check(refs.Pick("window", summer, () => 0.5f, "cheeky", minecraft, gamesOnly: true)?.Franchise == "Minecraft", "a game window has its reference");
        Check(refs.Pick("window", summer, () => 0.5f, "cheeky", film, gamesOnly: true) == null
            && refs.Pick("window", summer, () => 0.5f, "cheeky", film)?.Franchise == "The Matrix", "a film counts only when window titles may be read");
        Check(refs.Pick("window", summer, () => 0.5f, "cheeky", new WindowInfo("notes.txt - Notepad", "notepad")) == null, "an ordinary window has none");
        Check(new[] { "dig", "dig_find", "dig_rare", "dig_junk", "hide", "peek", "spun", "spun_hard", "upside_down", "special_leap", "special_spin", "special_rising", "special_slam", "special_plant", "special_hook", "special_pounce" }.All(m => refs.Pick(m, summer, () => 0.5f, "cheeky") != null),
            "digging, hiding, peeking, being spun and her special moves each have references");
        var picks = Enumerable.Range(0, 200).Select(i => refs.Pick("idle", summer, () => i / 200f, "cheeky")!).ToList();
        Check(picks.All(e => e.Season.Length == 0 && e.Theme.Length == 0) && picks.Select(e => e.Franchise).Distinct().Count() > 5, "out of season and with no theme on she draws from many franchises, never a seasonal or themed line");
        var dark = new WindowInfo("Darkest Dungeon", "darkest");
        Check(refs.Pick("window", summer, () => 0.5f, "cheeky", dark)?.Theme == "darkness" && refs.Pick("window", summer, () => 0.5f, "cheeky", dark, gamesOnly: true) == null,
            "a window with a theme's word in its title gets a line of that theme (only when titles may be read)");
        var themed = Enumerable.Range(0, 60).Select(i => refs.Pick("window", summer, () => i / 60f, "cheeky", new WindowInfo("Pizza recipes - Firefox", "firefox"))!).ToList();
        Check(themed.All(e => e.Theme == "food") && themed.Select(e => e.Franchise).Distinct().Count() >= 3, "a theme draws its lines from several franchises");
        refs.ThemeWeight = 1e6;
        Check(refs.Pick("idle", new DateTime(2026, 7, 1, 23, 0, 0), () => 0.5f, "cheeky")?.Theme == "darkness", "at night the darkness theme is on by the hour");
        Check(refs.Pick("idle", summer, () => 0.5f, "cheeky", new WindowInfo("Pizza recipes - Firefox", "firefox"))?.Theme == "food", "out of the blue she picks up the theme of the window in front");
        refs.ThemeWeight = 3;
        Check(Enumerable.Range(1, picks.Count - 1).All(i => picks[i].Id != picks[i - 1].Id), "she never uses the same reference twice in a row");
        refs.SubtleWeight = 0;
        Check(Enumerable.Range(0, 50).All(i => !refs.Pick("idle", summer, () => i / 50f, "cheeky")!.Subtle), "the subtlety weights tune the mix");
        refs.SubtleWeight = 1;
        refs.SeasonWeight = 1e6;
        Check(refs.Pick("idle", new DateTime(2026, 10, 31), () => 0.5f, "cheeky")?.Franchise == "Halloween", "in season the seasonal lines come up");
        refs.SeasonOverride = "christmas";
        Check(refs.Pick("idle", summer, () => 0.5f, "cheeky")?.Franchise == "Christmas", "the debug season switch overrides the date");
        refs.SeasonOverride = null;
        refs.SeasonWeight = 3;

        // running gags: each telling moves one on, the count is remembered, and entries that only look at it do not move it
        const string gagFile = "user://references_selftest_gags.cfg";
        if (FileAccess.FileExists(gagFile)) DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(gagFile));
        var gags = References.Load().RememberGags(gagFile);
        Check(gags.Gags.Count() >= 8 && gags.Entries.Where(e => e.Gag.Length > 0).All(e => e.Stages.Length > 1 && e.Stages[0].From == 1 && e.Stages.All(s => s.Say.Length > 0) && e.Stages.Select(s => s.From).Distinct().Count() == e.Stages.Length)
            && gags.Gags.All(g => gags.Entries.Any(e => e.Gag == g && e.Counts)), $"the running gags hold together ({string.Join(", ", gags.Gags)})");
        var home = gags.Entries.Single(e => e.Id == "fo_back");
        var off = gags.Entries.Single(e => e.Id == "fo_leave");
        var first = gags.AsTold(home).Say[0];
        gags.Count(off);
        Check(gags.Told("settlement") == 0, "setting out for a settlement does not count it");
        gags.Count(home);
        gags.Count(home);
        Check(gags.AsTold(home).Say[0] != first && gags.AsTold(home).Say[0].Contains("number 3") && !gags.AsTold(home, 40).Say.Any(l => l.Contains("{n}")), $"the third settlement is told as the third ({gags.AsTold(home).Say[0]})");
        Check(References.Load().RememberGags(gagFile).Told("settlement") == 2, "and the count is there again in the next run");
        gags.ForgetGags();
        Check(References.Load().RememberGags(gagFile).Told("settlement") == 0, "until they are started over");
        Check(new[] { "trip_leave", "trip_resume", "trip_back", "trip_tale", "fish_start", "fish_slip", "fish_catch", "fish_big", "fish_gift", "fish_sandworm", "fish_sea_bass", "fish_clownfish", "fish_blue_tang" }.Concat(FishingData.Load().Waters.Select(w => "fish_" + w.Id)).All(m => refs.Pick(m, summer, () => 0.5f, "angelic") != null)
            && refs.Entries.Where(e => e.On.Contains("trip_leave")).All(e => refs.Pick("trip_back", summer, () => 0.5f, "cheeky", franchise: e.Franchise)?.Franchise == e.Franchise),
            "expeditions and fishing have references, and whatever she sets out with has its end when she is home");

        // the ones about her garden and her kitchen: each names a moment, crop or dish there is
        var crops = PlantData.Load().Crops.Select(c => "plant_" + c.Id).Concat(new[] { "plant_notice", "plant_water", "plant_grow", "plant_pick" })
            .Concat(PlantData.Load().Lines.Keys.Where(k => k.StartsWith("tib_") || k.StartsWith("cow_") || k.StartsWith("man_") || k.StartsWith("sun_") || k.StartsWith("pea_") || k.StartsWith("bean_") || k.StartsWith("pipe_") || k.StartsWith("groove_") || k.StartsWith("poppy_") || k.StartsWith("dandy_") || k.StartsWith("bomb_") || k.StartsWith("crew_") || k.StartsWith("moon_")).Select(k => "plant_" + k)).ToHashSet();
        var kitchen = new[] { "start", "pour", "done", "eat" }.SelectMany(m => CookingData.Load().Recipes.Select(r => $"cook_{m}_{r.Id}").Append($"cook_{m}")).ToHashSet();
        var lost = refs.Moments.Where(m => m.StartsWith("plant_") && !crops.Contains(m) || m.StartsWith("cook_") && !kitchen.Contains(m)).ToList();
        Check(lost.Count == 0 && new[] { "plant_potato", "plant_notice", "plant_water", "plant_grow", "plant_pick", "cook_start", "cook_done_mash", "cook_pour_vegetable_stew" }.All(m => refs.Pick(m, summer, () => 0.5f, "angelic") != null),
            $"plants and cooking have references, all for a crop or dish that exists ({string.Join(", ", lost)})");

        var remarks = Remarks.Load();
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://references_selftest.json");
        state.Signed = false;
        state.Ticks.Clear();
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => Screen);
        AddChild(bubble);
        var brain = new Brain(_desk, _body, bubble, () => state, remarks) { Refs = refs, RemarkCooldown = 0, RemarkChance = 1, GrabChance = 1, HardLandingChance = 1, Now = () => summer };
        AddChild(brain);
        async Task Quiet() { bubble.Fade(); await WaitUntil(() => !bubble.Visible, 3); }
        bool SaidReference(string on) => bubble.Showing && brain.LastReference is { } e && brain.LastMoment == on && e.On.Contains(on) && e.Say.Contains(bubble.Text);
        refs.Chance = 1;
        refs.WindowChance = 1;

        brain.TriggerMusingForTest();
        Check(!bubble.Showing, "unsigned contract: she says nothing out of the blue");
        state.Signed = true;
        state.Choices["mischief"] = "cheeky";
        brain.TriggerMusingForTest();
        Check(SaidReference("idle"), $"signed: now and then a reference out of the blue ({bubble.Text})");
        await Quiet();

        var player = _desk.Open(new DesktopRect(200, 400, 600, 400));
        _desk.SetInfo(player, film.Title, film.Program);
        var game = _desk.Open(new DesktopRect(900, 400, 600, 400));
        _desk.SetInfo(game, minecraft.Title, minecraft.Program);
        state.Ticks["games"] = true;
        _desk.Focus(player);
        Check(!bubble.Showing, "games clause alone: a film in a player gets nothing");
        _desk.Focus(game);
        Check(SaidReference("window") && brain.LastReference!.Franchise == "Minecraft", $"games clause: the game gets its reference ({bubble.Text})");
        await Quiet();
        state.Ticks["windows"] = true;
        _desk.Focus(player);
        Check(SaidReference("window") && brain.LastReference!.Franchise == "The Matrix", $"windows clause: the film gets its reference ({bubble.Text})");
        await Quiet();
        var dungeon = _desk.Open(new DesktopRect(300, 500, 600, 300));
        _desk.SetInfo(dungeon, dark.Title, dark.Program);
        refs.ThemeWindowChance = 0;
        _desk.Focus(dungeon);
        Check(bubble.Showing && !SaidReference("window"), "a window that only fits a theme has its own chance: with that at zero she says her ordinary remark");
        await Quiet();
        refs.ThemeWindowChance = 1;
        _desk.Focus(dungeon);
        Check(SaidReference("window") && brain.LastReference!.Theme == "darkness", $"a title with 'dark' in it gets a darkness line ({bubble.Text})");
        await Quiet();
        refs.ThemeWeight = 1e6;
        brain.TriggerMusingForTest();
        Check(SaidReference("idle") && brain.LastReference!.Theme == "darkness", $"while that window is in front the theme colours what she says out of the blue ({bubble.Text})");
        await Quiet();
        refs.ThemeWeight = 3;
        _desk.Close(dungeon);
        refs.WindowChance = 0;
        refs.Chance = 0;
        _desk.Focus(game);
        Check(bubble.Showing && remarks.GameSay.Contains(bubble.Text), "with the dice against a reference she says her ordinary line");
        await Quiet();
        _desk.Close(player);
        _desk.Close(game);

        refs.Chance = 1;
        _body.StartTumble(new Vector2(0, -400), 3f);
        Check(SaidReference("tumble"), $"thrown: a reference takes the place of her cry ({bubble.Text})");
        await WaitUntil(() => brain.LastMoment == "landed_hard" && SaidReference("landed_hard"), 15);     // (once her cry has been read)
        Check(SaidReference("landed_hard"), $"she has something to say about the hard landing ({bubble.Text})");
        await WaitUntil(() => !_body.Tumbling, 8);
        _body.Screens = () => new[] { Screen };
        _win.Position = new Vector2I(_win.Position.X, GroundY);      // (the throw may have set her down on a window: the tests after this expect the ground)
        _body.StartOnGround();
        await Delay(0.3);

        Check(brain.DebugReferenceOf("Seagull").StartsWith("Seagull") && bubble.Showing, "debug: a line of one franchise on request");
        Check(brain.DebugReferenceOn("no such moment").Contains("no reference"), "debug: a moment without references says so");
        await Quiet();
        brain.QueueFree();
        bubble.QueueFree();
    }


    // running to the edge to cross monitors is one walk: the wander timer must not start a second one on top of it (she flickered
    // between two places, then slid along in her standing pose)
    async Task TestCrossAlone()
    {
        await WaitUntil(() => _body.IdleOnGround, 15);
        var other = new Rect2I(Screen.End.X, Screen.Position.Y, 1920, 1080);
        _body.Screens = () => new[] { Screen, other };
        _body.AbortWalk();
        _win.Position = new Vector2I(500, GroundY);
        _body.StartOnGround();
        var pause = _body.WanderPause;
        _body.WanderPause = (0.2, 0.3);
        _body.WanderEnabled = true;
        _body.SetWandering(true);                          // the timer is running, as it is when she roams
        var crossed = false;
        Check(_body.CrossToScreen(other, 3f, () => crossed = true), "she sets off for the other monitor");
        var last = _win.Position.X;
        var back = 0;
        var standing = 0;
        for (var i = 0; i < 600 && !crossed; i++)
        {
            await Delay(0.05);
            var x = _win.Position.X;
            if (x < last) back++;
            if (x != last && _sprite.Current == "idle") standing++;
            last = x;
        }
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        _body.WanderPause = pause;
        Check(crossed, "and gets there");
        Check(back == 0 && standing == 0, $"in one go: never a step back, never moving in her standing pose ({back} steps back, {standing} moves while standing)");
        await WaitUntil(() => _body.IdleOnGround, 10);
        _body.Screens = () => new[] { Screen };
        _body.AbortWalk();
        _win.Position = new Vector2I(300, GroundY);
        _body.StartOnGround();
        _body.SetWandering(false);
        await Delay(0.3);
    }

    /// <summary>The special arrows: who shoots which, what a hit does, bouncing, sparkles that stay on the pointer.</summary>
    async Task TestArrowKinds()
    {
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://arrows_selftest.json");
        state.Signed = true;
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => Screen);
        AddChild(bubble);
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { MissChance = 0, FarShotChance = 0, NextArrowChance = 0, UrgeScale = 0 };
        AddChild(brain);
        async Task Ready()
        {
            await WaitUntil(() => _body.IdleOnGround && brain.Arrow is not { Flying: true } and not { Bursting: true } and not { Lingering: true }, 20);
            _body.AbortWalk();
            _win.Position = new Vector2I(300, GroundY);
            _body.StartOnGround();
            _body.SetWandering(false);
            _pointer = new Vector2I(900, 500);
            await Delay(0.6);                                            // (a knocked pointer has come to rest by then)
        }
        Check(brain.Arrows.All.Count >= 14 && _sprite.Rig is { } rig && brain.Arrows.All.All(k => k.Gems || rig.Arrows.ContainsKey(k.Id))
            && brain.Finds.All.Where(f => f.Gem).ToList() is { Count: >= 12 } stones && stones.All(f => rig.StrapOn(f.Id, BodySprite.FindPicture(f.Id)!) is { Tones.Length: 4, Length: > 25 and <= 38 }),
            $"every kind of arrow in the data has its picture, and every gem can be strapped onto a shaft ({string.Join(", ", brain.Arrows.All.Select(k => k.Id))})");

        // angelic: only her own arrow (the heart), and it leaves the pointer where it is
        state.Choices["mischief"] = "angelic";
        await Ready();
        Check(brain.DebugArrow("magic", anyone: false).Contains("Angelic"), "angelic: no arrow that pesters");
        var before = _desk.Cursor;
        var said = brain.DebugArrow("heart", anyone: false);
        await WaitUntil(() => brain.Arrow is { Flying: true }, 15);
        var flew = brain.Arrow is { Flying: true, Kind: "heart" };
        await WaitUntil(() => brain.Arrow is { Flying: false }, 15);
        Check(flew && brain.Arrow is { Bursting: true } && _desk.Cursor == before, $"angelic: she shoots a heart, it bursts on the pointer and does not move it ({said})");

        // magic: homes in, bursts, knocks the pointer away
        state.Choices["mischief"] = "cheeky";
        await Ready();
        before = _desk.Cursor;
        brain.DebugArrow("magic");
        await WaitUntil(() => _desk.Cursor != before, 20);
        Check(_desk.Cursor != before && brain.Arrow is { Kind: "magic", Bursting: true }, "magic: it finds the pointer, bursts and knocks it away");

        // frost: knocks it away and the snow stays on the pointer for a while, then the window is put away
        await Ready();
        before = _desk.Cursor;
        brain.DebugArrow("frost");
        await WaitUntil(() => _desk.Cursor != before, 20);
        var stays = brain.Arrow is { Kind: "frost", Lingering: true };
        await Delay(0.4);
        var snow = brain.Arrow?.Sparkles ?? 0;
        await WaitUntil(() => brain.Arrow is { Lingering: false, Visible: false }, 12);
        Check(stays && snow > 0 && brain.Arrow is { Lingering: false, Visible: false }, $"frost: flakes stay on the pointer ({snow} at once), then they are gone");

        // bouncy: the pointer steps aside, the arrow comes back off the edge of the screen
        await Ready();
        brain.DebugArrow("bouncy");
        await WaitUntil(() => brain.Arrow is { Flying: true }, 15);
        _pointer = new Vector2I(900, 60);
        await WaitUntil(() => brain.Arrow is { Bounced: > 0 } or { Flying: false }, 15);
        var bounced = brain.Arrow?.Bounced ?? 0;
        await WaitUntil(() => brain.Arrow is { Flying: false }, 20);
        Check(bounced > 0, $"bouncy: it missed and came back off the edge ({brain.Arrow?.Bounced} bounces in all)");

        // corkscrew: it flies and comes to an end one way or the other
        await Ready();
        brain.DebugArrow("corkscrew");
        await WaitUntil(() => brain.Arrow is { Flying: true }, 15);
        var weaving = brain.Arrow is { Kind: "corkscrew", Wobble: > 0 };
        await WaitUntil(() => brain.Arrow is { Flying: false }, 20);
        Check(weaving && brain.Arrow is { Flying: false }, "corkscrew: it weaves off and ends (hit or miss)");
        // split: one arrow leaves the bow, three are in the air after it comes apart
        await Ready();
        _pointer = new Vector2I(1500, 400);
        brain.DebugArrow("split");
        await WaitUntil(() => brain.Arrow is { Flying: true }, 15);
        await WaitUntil(() => brain.ArrowsFlying >= 3 || brain.ArrowsFlying == 0, 20);
        var three = brain.ArrowsFlying;
        await WaitUntil(() => brain.ArrowsFlying == 0, 20);
        Check(three == 3 && brain.LastArrowEvent == "hit", $"split: it comes apart into three in the air and one of them hits ({three} flying, {brain.LastArrowEvent})");

        // boomerang: past the pointer, round, and into it from behind; or back at her
        await Ready();
        brain.Arrows.Get("boomerang")!.SelfChance = 0;
        before = _desk.Cursor;
        brain.DebugArrow("boomerang");
        await WaitUntil(() => brain.Arrow is { Flying: true }, 15);
        await WaitUntil(() => brain.Arrow is { Returning: true } or { Flying: false }, 20);
        var came = brain.Arrow is { Returning: true } && _desk.Cursor == before;
        await WaitUntil(() => brain.Arrow is { Flying: false }, 20);
        await WaitUntil(() => _desk.Cursor != before, 2);      // (the hit flicks the pointer over the next moments)
        Check(came && brain.LastArrowEvent == "hit" && _desk.Cursor != before, $"boomerang: it goes past, comes round and hits the pointer on the way back ({brain.LastArrowEvent}; came {came}, cursor {before} -> {_desk.Cursor})");
        await Ready();
        brain.Arrows.Get("boomerang")!.SelfChance = 1;
        before = _desk.Cursor;
        brain.DebugArrow("boomerang");
        await WaitUntil(() => brain.Arrow is { Flying: true }, 15);
        await WaitUntil(() => brain.Arrow is { Flying: false }, 20);
        Check(brain.LastArrowEvent == "self" && _desk.Cursor == before && bubble.Text.Length > 0, $"boomerang: or it comes back at her, and the pointer is left alone ({brain.LastArrowEvent}; cursor {before} -> {_desk.Cursor}; \"{bubble.Text}\")");

        // gem-tipped: a gem she kept is the tip; the rarer, the more it does; without one, the debug button takes any gem
        brain.Collection = new Collection("user://arrows_selftest_collection.json");
        brain.Collection.Clear();
        brain.Collection.Add("ruby");
        await Ready();
        before = _desk.Cursor;
        brain.DebugArrow("gem");
        await WaitUntil(() => brain.Arrow is { Flying: true }, 15);
        var ruby = brain.Arrow is { Kind: "gem_ruby", Trail: not null } && brain.LastGemArrow == "ruby" && !bubble.Text.Contains('{');
        await WaitUntil(() => brain.Arrow is { Flying: false }, 20);
        await WaitUntil(() => _desk.Cursor != before || brain.LastArrowEvent == "miss", 2);
        var price = brain.Shop.Data.Rarities["epic"].Price * brain.CoinBonus;
        Check(brain.LastArrowEvent == "miss" || brain.LastCoinsFor == "gem arrow" && brain.LastCoins >= price * 0.09 && brain.LastCoins <= price * 0.16,
            $"gem: a hit pays a share of what the shop asks for such a gem ({brain.LastArrowEvent}: {brain.LastCoins} copper for {brain.LastCoinsFor}, the price {price:F0})");
        Check(ruby && (brain.LastArrowEvent == "miss" || _desk.Cursor != before && brain.Arrow is { Lingering: true }) && brain.Collection.Count("ruby") == 1,
            $"gem: the ruby she kept is the arrow's tip, an epic one leaves sparkles on the pointer, and she still has it ({brain.LastArrowEvent}; ruby {ruby}, cursor {before} -> {_desk.Cursor}, lingering {brain.Arrow?.Lingering}, has {brain.Collection.Count("ruby")}; \"{bubble.Text}\")");
        var gemKind = brain.Arrows.Get("gem")!;
        var pays = brain.Finds.Rarities.Select(r => brain.GemPay(gemKind, brain.Finds.All.First(f => f.Gem && brain.Finds.RarityOf(f) == r))!.Value).ToList();
        foreach (var g in brain.Finds.All.Where(f => f.Gem)) brain.Collection.Add(g.Id);
        var picked = Enumerable.Range(0, 2000).Select(_ => brain.PickGem()!.Rarity).ToList();
        Check(pays.Zip(pays.Skip(1)).All(p => p.First.Most < p.Second.Least) && picked.Count(r => r == 0) > 900 && picked.Count(r => r == 4) is > 0 and < 60,
            $"gem: the rarer, the more it pays and the seldomer she shoots it ({string.Join(", ", pays.Select(p => $"{p.Least}-{p.Most}"))}; {picked.Count(r => r == 4)} legendary in 2000)");
        brain.Collection.Clear();
        await Ready();
        brain.DebugArrow("gem");
        await WaitUntil(() => brain.Arrow is { Flying: true }, 15);
        Check(brain.Arrow is { } ga && ga.Kind.StartsWith("gem_"), $"gem: with none kept the debug button takes any gem ({brain.Arrow?.Kind})");
        await WaitUntil(() => brain.Arrow is { Flying: false }, 20);

        // portal: the pointer comes out somewhere else, with a burst at each hole
        await Ready();
        _desk.MoveCursor(_pointer.X, _pointer.Y);
        brain.DebugArrow("portal");
        await WaitUntil(() => brain.LastArrowEvent == "portal" || brain.LastArrowEvent == "miss" && brain.Arrow is { Flying: false }, 20);
        var gone = new Vector2(_desk.Cursor.X, _desk.Cursor.Y).DistanceTo(_pointer);
        Check(brain.LastArrowEvent == "portal" && gone > 250 && Screen.HasPoint(new Vector2I(_desk.Cursor.X, _desk.Cursor.Y)) && brain.Arrow is { Bursting: true },
            $"portal: the pointer drops out of sight and comes out {gone:F0} px away, on the screen ({brain.LastArrowEvent})");
        await Delay(0.6);

        // firework: one bang on the pointer and more around it
        await Ready();
        before = _desk.Cursor;
        brain.DebugArrow("firework");
        await WaitUntil(() => brain.Arrow is { Flying: true }, 15);
        await WaitUntil(() => brain.Arrow is { Flying: false }, 20);
        var first = brain.Arrow is { Bursting: true };
        var most = 0;
        for (var i = 0; i < 12; i++) { await Delay(0.08); most = Math.Max(most, brain.BangsNow); }
        await WaitUntil(() => _desk.Cursor != before || brain.LastArrowEvent == "miss", 2);
        Check(first && most >= 2 && _desk.Cursor != before, $"firework: it goes off on the pointer and more bangs follow around it ({most} at once)");
        await Delay(0.8);

        // coin: a hit always pays, and more than an ordinary one
        await Ready();
        var paid = 0;
        void Paid(int copper, Vector2? at) { if (at != null) paid += copper; }
        brain.CoinsEarned += Paid;
        brain.Drack.HitChance = 0;                                       // (an ordinary hit drops nothing now)
        brain.DebugArrow("coin");
        await WaitUntil(() => brain.Arrow is { Flying: true }, 15);
        await WaitUntil(() => brain.Arrow is { Flying: false }, 20);
        Check(brain.LastArrowEvent == "hit" && brain.LastCoinsFor == "coin arrow" && paid >= 20 && paid > brain.Drack.HitAmount.Most,
            $"coin: a hit knocks a handful of coins off the pointer ({paid} copper; {brain.LastArrowEvent})");

        // a miss: the ones with something in them go off at the edge of the screen, a plain one sticks; and nobody pays for a miss
        brain.MissChance = 100;
        paid = 0;
        foreach (var id in new[] { "firework", "frost", "sticky", "portal", "gem", "coin", "plain" })
        {
            await Ready();
            before = _desk.Cursor;
            brain.DebugArrow(id);
            await WaitUntil(() => brain.Arrow is { Flying: true }, 15);
            await WaitUntil(() => brain.Arrow is { Flying: false }, 20);
            var (went, tip) = (brain.Arrow is { Bursting: true }, brain.Arrow!.Position2);
            var b = (Rect2)_body.UsableRect();
            var atEdge = Math.Min(Math.Min(tip.X - b.Position.X, b.End.X - tip.X), Math.Min(tip.Y - b.Position.Y, b.End.Y - tip.Y)) < 2f;
            var bangs = 0;
            for (var i = 0; id == "firework" && i < 12; i++) { await Delay(0.08); bangs = Math.Max(bangs, brain.BangsNow); }
            Check(brain.LastArrowEvent == "miss" && atEdge && went == (id != "plain") && (id != "firework" || bangs >= 2) && _desk.Cursor == before && paid == 0,
                $"{id}, missed: {(id == "plain" ? "it sticks in" : "it goes off at")} the edge of the screen (at {tip}, burst {went}, more bangs {bangs}, {brain.LastArrowEvent}, paid {paid})");
            await WaitUntil(() => brain.Arrow is { Visible: false }, 12);
        }
        brain.MissChance = 0;
        brain.CoinsEarned -= Paid;

        // note: it sticks beside the pointer with something to read, leaves the pointer alone, and fades
        await Ready();
        before = _desk.Cursor;
        brain.DebugArrow("note");
        await WaitUntil(() => brain.LastArrowEvent == "note", 20);
        var note = brain.Arrow?.Note ?? "";
        var beside = brain.Arrow is { } nw ? nw.Position2.DistanceTo(_pointer) : 0f;
        Check(note.Length > 0 && beside is > 30 and < 110 && _desk.Cursor == before, $"note: it sticks {beside:F0} px beside the pointer and says \"{note}\"");
        await WaitUntil(() => brain.Arrow is { Visible: false }, 12);
        Check(brain.Arrow is { Visible: false, Note: "" }, "note: after a while arrow and paper are gone");
        state.Choices["mischief"] = "angelic";
        await Ready();
        var angel = brain.DebugArrow("note", anyone: false);
        await WaitUntil(() => brain.LastArrowEvent == "note" && brain.Arrow is { Note.Length: > 0 }, 20);
        Check(brain.Arrow is { Note.Length: > 0 }, $"note: angelic sends them too, kind ones (\"{brain.Arrow?.Note}\"; {angel})");
        state.Choices["mischief"] = "cheeky";

        // sticky: the pointer is glued to the spot for a moment, then the honey pops; a click frees it at once
        await Ready();
        before = _desk.Cursor;
        brain.DebugArrow("sticky");
        await WaitUntil(() => brain.PointerStuck, 20);
        var glued = brain.PointerStuck && _desk.CursorGrab && brain.Arrow is { Held: true };
        await Delay(0.1);
        var kept = _desk.Cursor == (_pointer.X, _pointer.Y);
        await WaitUntil(() => !brain.PointerStuck, 10);
        Check(glued && kept && !_desk.CursorGrab && brain.LastArrowEvent == "unstuck" && brain.Arrow is { Held: false, Bursting: true },
            $"sticky: it glues the pointer where it was hit, then lets go with a pop ({brain.LastArrowEvent})");
        await Ready();
        brain.DebugArrow("sticky");
        await WaitUntil(() => brain.PointerStuck, 20);
        _desk.UserTakesCursorBack();
        Check(!brain.PointerStuck && brain.LastArrowEvent == "taken", "sticky: a click frees the pointer at once");
        _desk.SetCursorGrab(false);

        // sucker on a cord: it sticks, she reels the pointer in, bow still up; a hard pull pops it off; a click frees it
        var follow = _body.Pointer;
        async Task Hooked()
        {
            await Ready();
            _desk.MoveCursor(_pointer.X, _pointer.Y);
            _body.Pointer = () => new Vector2I(_desk.Cursor.X, _desk.Cursor.Y);      // the pretend pointer goes where she puts it
            brain.DebugArrow("sucker");
            await WaitUntil(() => brain.Reeling || brain.LastArrowEvent == "miss" && !brain.CordOut, 20);
        }
        await Hooked();
        var bit = brain.Reeling && _desk.CursorGrab && brain.Cord is { Active: true } && brain.Arrow is { Held: true };
        var far0 = _body.BowGrip.DistanceTo(new Vector2(_desk.Cursor.X, _desk.Cursor.Y));
        await Delay(0.25);
        var far1 = _body.BowGrip.DistanceTo(new Vector2(_desk.Cursor.X, _desk.Cursor.Y));
        var up = _body.Shooting && _sprite.Current.StartsWith("shootbody");
        await WaitUntil(() => !brain.CordOut, 15);
        var near = _body.BowGrip.DistanceTo(new Vector2(_desk.Cursor.X, _desk.Cursor.Y));
        Check(bit && far1 < far0 - 20 && up && brain.LastArrowEvent == "reeled" && near <= brain.ReelTo + 8 && !_desk.CursorGrab && brain.Cord is { Active: false },
            $"sucker: it sticks and she reels the pointer in with the bow up ({far0:F0} px, {far1:F0}, then {near:F0}; {brain.LastArrowEvent})");
        await WaitUntil(() => _body.IdleOnGround, 15);
        Check(_body.IdleOnGround && !_body.Shooting, "sucker: afterwards the bow goes back and she stands as before");
        _body.Pointer = follow;

        await Hooked();
        var grip0 = _body.BowGrip;
        _body.Pointer = () =>                                                         // the user drags it away from her, hard
        {
            var c = new Vector2(_desk.Cursor.X, _desk.Cursor.Y);
            return (Vector2I)(c + (c - grip0).Normalized() * 60f);
        };
        await WaitUntil(() => !brain.CordOut, 10);
        Check(brain.LastArrowEvent == "pulled" && !_desk.CursorGrab, $"sucker: a hard pull away from her pops it off ({brain.LastArrowEvent})");
        _body.Pointer = follow;

        await Hooked();
        _desk.UserTakesCursorBack();
        Check(!brain.CordOut && brain.LastArrowEvent == "taken", $"sucker: a click frees the pointer at once ({brain.LastArrowEvent})");
        _desk.SetCursorGrab(false);
        _body.Pointer = follow;

        await Hooked();
        _body.BeginCarry();
        await Delay(0.2);
        var dropped = !brain.CordOut && !_desk.CursorGrab && brain.Cord is { Active: false };
        _body.EndCarry();
        Check(dropped, "sucker: picking her up puts the cord away and frees the pointer");
        _body.Pointer = follow;

        await Ready();
        brain.QueueFree();
        bubble.QueueFree();
    }

    async Task TestMischief()
    {
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://mischief_selftest.json");
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => Screen);
        AddChild(bubble);
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { StealMaxSeconds = 30, MissChance = 0, FarShotChance = 0, NextArrowChance = 0, SpecialArrowChance = 0, HookGetawayChance = 0, HookApproachChance = 0, SwingGrabChance = 0 };
        AddChild(brain);
        _body.AbortWalk();
        _win.Position = new Vector2I(300, GroundY);
        _body.StartOnGround();
        _body.SetWandering(false);
        await Delay(0.3);
        _pointer = new Vector2I(700, 500);

        Check(brain.DebugPoke().Contains("contract not signed"), "unsigned: she leaves the pointer alone");
        state.Signed = true;
        state.Choices["mischief"] = "angelic";
        Check(brain.DebugPoke().Contains("Angelic"), "angelic: no mischief");
        state.Choices["mischief"] = "cheeky";
        Check(brain.DebugSteal().Contains("Gremlin"), "cheeky: she pokes but does not steal");

        var before = _desk.Cursor;
        Check(brain.DebugPoke().Contains("firing spot"), "cheeky: she goes to shooting range to shoot at the pointer");
        await WaitUntil(() => _desk.Cursor != before, 15);
        Check(_desk.Cursor != before && bubble.Text.Length > 0, "the arrow flicks the pointer away and she says something");
        Check(!_desk.CursorGrab, "a poke never holds the pointer");
        await WaitUntil(() => _body.IdleOnGround, 10);
        bubble.Fade();

        await WaitUntil(() => _body.IdleOnGround, 15);
        await Delay(0.8);                                  // (the arrow and the flick are over)
        // the pointer moves while she is on her way: she follows it, and pokes it where it is now
        await WaitUntil(() => _body.IdleOnGround, 5);
        _win.Position = new Vector2I(100, GroundY);
        _pointer = new Vector2I(1100, 500);
        before = _desk.Cursor;
        brain.DebugPoke();
        await Delay(0.8);
        _pointer = new Vector2I(600, 500);
        await WaitUntil(() => _desk.Cursor != before, 20);
        await Delay(1.0);                                  // let the flick finish
        var flicked = Math.Sqrt(Math.Pow(_desk.Cursor.X - 600, 2) + Math.Pow(_desk.Cursor.Y - 500, 2));
        Check(flicked > 100 && flicked < 230, $"she followed the moving pointer and her arrow flicked it off the tip where it was then, not where it had been (moved {flicked:0} px from 600,500)");

        await WaitUntil(() => _body.IdleOnGround, 15);
        await Delay(0.8);
        // roaming (a walk in progress) counts as free time: she drops it and goes for the pointer
        _body.WalkOnGround(_body.CentreX + 400, null, null);
        await Delay(1.0);
        _pointer = new Vector2I(_body.CentreX - 300, 500);
        before = _desk.Cursor;
        Check(brain.DebugPoke().Contains("firing spot"), "she may go for the pointer while she is walking around");
        await WaitUntil(() => _desk.Cursor != before, 20);
        Check(_desk.Cursor != before, "and gets there");
        await WaitUntil(() => _body.IdleOnGround, 5);

        // spar: a weapon in her hands knocks the pointer away, once per attack
        await WaitUntil(() => _body.IdleOnGround, 15);
        await Delay(0.8);
        bubble.Fade();
        _body.AbortWalk();
        _win.Position = new Vector2I(100, GroundY);
        _body.StartOnGround();
        _body.SetWandering(false);
        _body.WieldSpeed = 2;
        state.Choices["mischief"] = "cheeky";
        _pointer = new Vector2I(380, (int)_body.WieldShoulder.Y + 12);
        _desk.MoveCursor(_pointer.X, _pointer.Y);
        before = _desk.Cursor;
        var hitsBefore = brain.MeleeHits;
        var sparSaid = brain.DebugMelee("w_key_gold", "front_chop");
        Check(sparSaid.Contains("goes up to the pointer"), $"spar: she walks up to the pointer with a sword ({sparSaid})");
        await WaitUntil(() => brain.LastMeleeEvent != "" && !_body.Wielding, 40);
        await Delay(0.6);
        Check(brain.LastMeleeEvent == "hit" && brain.MeleeHits >= hitsBefore + 1 && brain.MeleeHits - hitsBefore <= _body.DuelSwings && _desk.Cursor != before && !_desk.CursorGrab,
            $"spar: the blade meets the pointer and knocks it away, at most once an attack ({brain.LastMeleeEvent}; {brain.MeleeHits - hitsBefore} hits in {_body.DuelSwings} attacks; {sparSaid}; closest {brain.MeleeClosest:0} px, pointer {_pointer}, shoulder {_body.WieldShoulder}, she at {_body.CentreX}; cursor {before} -> {_desk.Cursor}; \"{brain.LastMeleeLine}\")");
        await WaitUntil(() => _body.IdleOnGround, 15);
        await Delay(0.6);
        bubble.Fade();
        _body.AbortWalk();
        _win.Position = new Vector2I(100, GroundY);
        _body.StartOnGround();
        // the flail: she fights with it too, and only its beads count
        _pointer = new Vector2I(380, (int)_body.WieldShoulder.Y + 12);
        _desk.MoveCursor(_pointer.X, _pointer.Y);
        hitsBefore = brain.MeleeHits;
        sparSaid = brain.DebugMelee("w_egyptian_flail", "flail_lash");
        await WaitUntil(() => _body.Wielding, 20);                      // (or the last fight's result is read)
        await WaitUntil(() => brain.LastMeleeEvent != "" && !_body.Wielding, 40);
        await Delay(0.6);
        Check(brain.LastMeleeEvent == "hit" && brain.MeleeHits > hitsBefore, $"spar: the flail's beads find the pointer ({brain.LastMeleeEvent}; {brain.MeleeHits - hitsBefore} hits in {_body.DuelSwings} attacks; closest {brain.MeleeClosest:0} px; {sparSaid})");
        await WaitUntil(() => _body.IdleOnGround, 15);
        await Delay(0.6);
        bubble.Fade();
        _body.AbortWalk();
        _win.Position = new Vector2I(100, GroundY);
        _body.StartOnGround();
        // a pointer a leap up: she does not stand and wait, she jumps and cuts or spins at it in the air
        var reachPx = _body.WieldReachOf("w_key_gold");
        var jumpable = new Vector2I(380, (int)(_body.WieldShoulder.Y - 1.6f * reachPx));
        _pointer = jumpable;
        _desk.MoveCursor(_pointer.X, _pointer.Y);
        before = _desk.Cursor;
        hitsBefore = brain.MeleeHits;
        var leapSaid = brain.DebugMelee("w_key_gold", "front_chop");
        var peak = 0f;
        var wasAirborne = false;
        for (var i = 0; i < 4000 && !(wasAirborne && !_body.Wielding); i++)
        {
            await Delay(0.01);
            wasAirborne |= _body.Wielding;
            peak = Math.Max(peak, _body.DuelPeakUp);
        }
        await Delay(0.6);
        Check(leapSaid.Contains("goes up to the pointer") && peak > 8f && _body.DuelLeaps + _body.DuelAirSteps > 0 && brain.MeleeHits >= hitsBefore + 1,
            $"spar: a pointer far above her is met in the air (the air walk) ({leapSaid}; peak {peak:0} art px, {_body.DuelLeaps} jumps, {_body.DuelAirSteps} air steps, {_body.DuelKicks} kicks, {brain.MeleeHits - hitsBefore} hits; pointer {_pointer}, shoulder {_body.WieldShoulder})");
        await WaitUntil(() => _body.IdleOnGround, 15);
        await Delay(0.6);
        bubble.Fade();
        _body.AbortWalk();
        _win.Position = new Vector2I(100, GroundY);
        _body.StartOnGround();
        _pointer = new Vector2I(380, -200);      // off the top of her screen: not even the air walk gets her there
        Check(brain.DebugMelee("w_key_gold", "front_chop").Contains("out of reach"), "spar: a pointer off her screen is out of reach of a sword");
        _pointer = new Vector2I(380, 20);
        var farGun = brain.DebugMelee("w_foam_pistol", "shoot");
        Check(farGun.Contains("goes up to the pointer"), $"spar with a gun: a pointer high above her is no problem, she stands further back ({farGun})");
        await WaitUntil(() => _body.IdleOnGround, 30);
        await Delay(1.5);
        bubble.Fade();
        _body.AbortWalk();
        _win.Position = new Vector2I(100, GroundY);
        _body.StartOnGround();
        _pointer = new Vector2I(380, (int)_body.WieldShoulder.Y + 12);
        // a gun: lent to her, she goes up to the pointer, aims at it and a dart knocks it
        _pointer = new Vector2I(380, (int)_body.WieldShoulder.Y - 40);
        _desk.MoveCursor(_pointer.X, _pointer.Y);
        before = _desk.Cursor;
        hitsBefore = brain.MeleeHits;
        var gunSpar = brain.DebugMelee("w_foam_pistol", "shoot");
        var dartsSeen = 0;
        var gunDrawn = false;
        for (var i = 0; i < 4000 && !(gunDrawn && !_body.Wielding); i++)
        {
            await Delay(0.01);
            gunDrawn |= _body.Wielding;
            dartsSeen = Math.Max(dartsSeen, _body.DartsInFlight);
        }
        await Delay(0.8);
        Check(gunSpar.Contains("goes up to the pointer") && brain.LastMeleeEvent == "hit" && brain.MeleeHits == hitsBefore + 1 && dartsSeen > 0,
            $"spar with a gun: she walks up, aims at the pointer and the dart knocks it ({gunSpar}; {brain.LastMeleeEvent}; closest {brain.MeleeClosest:0} px; darts {dartsSeen}; pointer {_pointer}, shoulder {_body.WieldShoulder})");
        await WaitUntil(() => _body.IdleOnGround, 15);
        await Delay(0.6);
        // the hole gun sends the pointer through a hole to somewhere else; the junk flinger lifts it, holds it and throws it
        foreach (var gunId in new[] { "w_portal_gun", "w_gravity_gun" })
        {
            bubble.Fade();
            _body.AbortWalk();
            _win.Position = new Vector2I(100, GroundY);
            _body.StartOnGround();
            _pointer = new Vector2I(380, (int)_body.WieldShoulder.Y - 40);
            _desk.MoveCursor(_pointer.X, _pointer.Y);
            before = _desk.Cursor;
            var (holes, grabs, landed) = (brain.HolesOpened, brain.GrabsDone, brain.MeleeHits);
            var shotSaid = brain.DebugMelee(gunId, "shoot");
            var (heldUp, drawn) = (false, false);
            for (var i = 0; i < 4000 && !(drawn && !_body.Wielding); i++)
            {
                await Delay(0.01);
                drawn |= _body.Wielding;
                heldUp |= brain.PointerGrabbed;
            }
            await Delay(0.4);
            for (var i = 0; i < 300 && brain.PointerGrabbed; i++) { await Delay(0.01); heldUp = true; }
            await Delay(1.5);
            var moved = new Vector2(_desk.Cursor.X - before.X, _desk.Cursor.Y - before.Y).Length();
            var onScreen = Screen.HasPoint(new Vector2I(_desk.Cursor.X, _desk.Cursor.Y));
            if (gunId == "w_portal_gun")
                Check(shotSaid.Contains("goes up to the pointer") && brain.MeleeHits == landed + 1 && brain.HolesOpened == holes + 1 && moved > 250 && onScreen,
                    $"hole gun: the orb finds the pointer and it comes out of another hole {moved:0} px away ({shotSaid}; {brain.LastMeleeEvent}; \"{brain.LastMeleeLine}\")");
            else
                Check(shotSaid.Contains("goes up to the pointer") && brain.MeleeHits == landed + 1 && brain.GrabsDone == grabs + 1 && heldUp && !brain.PointerGrabbed && moved > 150 && onScreen,
                    $"junk flinger: the beam lifts the pointer, holds it and throws it {moved:0} px away ({shotSaid}; {brain.LastMeleeEvent}; held {heldUp}; \"{brain.LastMeleeLine}\")");
            await WaitUntil(() => _body.IdleOnGround, 15);
            await Delay(0.6);
        }
        // the instruments take on the pointer as well: what they send flies at it and knocks it (the horn shakes it)
        foreach (var tuneId in new[] { "w_harp", "w_war_horn", "w_banjo" })
        {
            bubble.Fade();
            _body.AbortWalk();
            _win.Position = new Vector2I(100, GroundY);
            _body.StartOnGround();
            _pointer = new Vector2I(520, (int)_body.WieldShoulder.Y - 30);
            _desk.MoveCursor(_pointer.X, _pointer.Y);
            var landed = brain.MeleeHits;
            var tuneSaid = brain.DebugMelee(tuneId);
            var drawn = false;
            for (var i = 0; i < 4000 && !(drawn && !_body.Wielding); i++)
            {
                await Delay(0.01);
                drawn |= _body.Wielding;
            }
            await Delay(1.6);
            Check(tuneSaid.Contains("goes up to the pointer") && brain.MeleeHits > landed && brain.LastMeleeEvent == "hit",
                $"spar with an instrument: what {tuneId} sends finds the pointer ({tuneSaid}; {brain.LastMeleeEvent}; {brain.MeleeHits - landed} hits; \"{brain.LastMeleeLine}\")");
            await WaitUntil(() => _body.IdleOnGround, 15);
            await Delay(0.6);
        }
        // the hole gun as a way about: two holes, through the first and out of the second, onto a window's ledge and over to another monitor
        {
            bubble.Fade();
            _body.AbortWalk();
            _win.Position = new Vector2I(100, GroundY);
            _body.StartOnGround();
            var ledge = _desk.Open(new DesktopRect(800, 650, 500, 300));
            await Delay(0.3);
            var trips = _body.HoleTrips;
            var orbsBefore = _body.DartsLanded;
            var tripSaid = brain.HoleTripNow("ledge", true);
            var (thin, shots, bothOpen, lockedThin, lockedWide) = (1f, 0, false, false, false);
            for (var i = 0; i < 4000 && _body.HoleTrips == trips; i++)
            {
                await Delay(0.01);
                thin = Math.Min(thin, _sprite.Squash.X);
                if (!_body.InScene && _sprite.Squash.X < 0.6f && _body.Holing) lockedWide = true;
                if (_body.InScene && _body.State == BodyController.BodyState.Perched && _sprite.Squash.X < 0.6f && !_body.Grab()) { lockedThin = true; _body.LetGo(); }
                shots = Math.Max(shots, _body.DartsInFlight);
                bothOpen |= _body.HoleAOpen && _body.HoleBOpen;
            }
            await Delay(0.2);
            Check(tripSaid.Contains("takes out") && _body.HoleTrips == trips + 1 && _body.HoleLast == "ledge" && _body.State == BodyController.BodyState.Perched && _body.Perch == ledge
                && thin < 0.2f && shots > 0 && _sprite.Squash == Vector2.One && _body.DartsLanded == orbsBefore + 2 && bothOpen,
                $"hole gun trip: two orbs open two holes, she goes in thin and comes out on the window's ledge ({tripSaid}; thinnest {thin:0.00}; orbs landed {_body.DartsLanded - orbsBefore}; holes open together {bothOpen}; state {_body.State})");
            Check(lockedThin && !lockedWide && !_body.InScene, $"hole gun trip: squeezed thin she cannot be picked up, on the ledge either; then she can ({lockedThin}, {lockedWide})");
            await WaitUntil(() => !_body.Holing, 5);
            await WaitUntil(() => _body.HolesGone, 5);
            Check(_body.HolesGone, "and both holes close behind her");
            _desk.Close(ledge);
            await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 5);
            await Delay(0.5);
            var holeNear = Screen;
            var holeFar = new Rect2I(1920, 100, 1920, 900);
            _body.Screens = () => new[] { holeNear, holeFar };
            _body.UsableRect = () => _win.Position.X + _win.Size.X / 2 >= holeFar.Position.X ? holeFar : holeNear;
            bubble.Fade();
            _body.AbortWalk();
            _win.Position = new Vector2I(900, GroundY);
            _body.StartOnGround();
            trips = _body.HoleTrips;
            tripSaid = brain.HoleTripNow("monitor", true);
            await WaitUntil(() => _body.HoleTrips == trips + 1, 40);
            await Delay(0.3);
            Check(tripSaid.Contains("another monitor") && _body.HoleTrips == trips + 1 && _body.HoleLast == "monitor" && _body.CentreX >= holeFar.Position.X + 100
                && _win.Position.Y == holeFar.End.Y - BodySprite.FeetY && _body.State == BodyController.BodyState.Ground,
                $"hole gun trip: she shoots a hole ahead and one onto the other monitor's floor and walks out of it there ({tripSaid}; x {_body.CentreX}; window y {_win.Position.Y}, expected {holeFar.End.Y - BodySprite.FeetY})");
            await WaitUntil(() => _body.IdleOnGround, 10);
            _body.Screens = () => new[] { Screen };
            _body.UsableRect = () => Screen;
            // along her own floor, and out at the side of the screen (walking away from the wall)
            foreach (var where in new[] { "floor", "wall" })
            {
                bubble.Fade();
                _body.AbortWalk();
                _win.Position = new Vector2I(100, GroundY);
                _body.StartOnGround();
                await Delay(0.3);
                trips = _body.HoleTrips;
                tripSaid = "";
                for (var tries = 0; tries < 12 && !tripSaid.Contains("takes out"); tries++) tripSaid = brain.HoleTripNow(where, true);
                await WaitUntil(() => _body.HoleTrips == trips + 1, 40);
                await Delay(0.3);
                Check(tripSaid.Contains("takes out") && _body.HoleTrips == trips + 1 && _body.HoleLast == where && _body.State == BodyController.BodyState.Ground
                    && _win.Position.Y == GroundY && _body.CentreX > 100 + 400 && _sprite.Squash == Vector2.One,
                    $"hole gun trip: out of a hole {where} ({tripSaid}; x {_body.CentreX}; squash {_sprite.Squash})");
                await WaitUntil(() => _body.IdleOnGround && _body.HolesGone, 10);
            }
            // a second press after a ledge trip: she is up on the window then, and climbs down first
            {
                _body.AbortWalk();
                _win.Position = new Vector2I(100, GroundY);
                _body.StartOnGround();
                var ledge2 = _desk.Open(new DesktopRect(800, 650, 500, 300));
                await Delay(0.3);
                trips = _body.HoleTrips;
                brain.HoleTripNow("ledge", true);
                await WaitUntil(() => _body.HoleTrips == trips + 1 && _body.State == BodyController.BodyState.Perched, 40);
                await WaitUntil(() => !_body.Holing && _body.HolesGone, 5);
                var again = brain.HoleTripNow("floor", true);
                await WaitUntil(() => _body.HoleTrips == trips + 2, 60);
                Check(_body.HoleTrips == trips + 2, $"hole gun trip: pressing again from up on the ledge works too ({again}; trips {_body.HoleTrips - trips}, state {_body.State}, holing {_body.Holing}, x {_body.CentreX})");
                _desk.Close(ledge2);
                await WaitUntil(() => _body.IdleOnGround && _body.HolesGone, 10);
            }
        }
        bubble.Fade();
        _body.AbortWalk();
        _win.Position = new Vector2I(100, GroundY);
        _body.StartOnGround();
        _pointer = new Vector2I(380, (int)_body.WieldShoulder.Y + 12);
        state.Choices["mischief"] = "angelic";
        Check(brain.TryMelee().Contains("Angelic"), "spar: angelic never goes for the pointer");
        state.Choices["mischief"] = "cheeky";
        _body.WieldSpeed = 1;

        await WaitUntil(() => _body.IdleOnGround, 15);
        await Delay(0.8);
        state.Choices["mischief"] = "gremlin";
        _pointer = new Vector2I(900, 500);
        Check(brain.DebugSteal().Contains("steal"), "gremlin: she walks over to steal the pointer");
        await WaitUntil(() => _desk.CursorGrab, 15);
        Check(_desk.CursorGrab, "while she holds it, the click / Escape watch is on");
        await Delay(0.5);
        var hand = _body.FrontHand;
        await Delay(1.0);
        var held = _desk.Cursor;
        Check(Math.Abs(held.X - _body.HandPoint.X) <= 45 && Math.Abs(held.Y - _body.HandPoint.Y) <= 45, $"the pointer follows her hand while she walks (pointer {held}, hand {_body.HandPoint})");
        Check(_body.FrontHand != hand, "she walks off with it");
        _desk.UserTakesCursorBack();
        Check(!_desk.CursorGrab, "a click takes the pointer back: the watch is off again");
        await WaitUntil(() => _body.IdleOnGround, 10);
        Check(_body.IdleOnGround, "she stands still again");
        var after = _desk.Cursor;
        await Delay(0.5);
        Check(_desk.Cursor == after, "and does not move the pointer any more");

        // a pointer high above the floor: she leaps up for it, hangs on with both hands and pulls it down as she lands
        await WaitUntil(() => _body.IdleOnGround, 10);
        brain.StealMaxSeconds = 30;
        _pointer = new Vector2I(_body.CentreX + 150, 450);
        var topY = int.MaxValue;
        var cursorTop = int.MaxValue;
        var cursorEnd = 0;
        var cursorDrop = 0;                                              // the most it came down after its highest point so far
        brain.DebugSteal();
        for (var i = 0; i < 400 && !_desk.CursorGrab; i++) await Delay(0.05);
        for (var i = 0; i < 100; i++)
        {
            topY = Math.Min(topY, _win.Position.Y);
            if (_desk.Cursor.Y != 0) { cursorTop = Math.Min(cursorTop, _desk.Cursor.Y); cursorEnd = _desk.Cursor.Y; cursorDrop = Math.Max(cursorDrop, cursorEnd - cursorTop); }
            await Delay(0.05);
        }
        Check(topY < GroundY - 200, $"she leaps up toward a pointer high above her (highest window y {topY}, ground {GroundY})");
        Check(cursorDrop > 150, $"and the pointer comes down with her (by {cursorDrop} px; highest y {cursorTop}, in the end {cursorEnd})");
        _desk.UserTakesCursorBack();
        await WaitUntil(() => _body.IdleOnGround, 10);
        await Delay(0.5);

        // across the monitors: the pointer is on another screen, and she shoots at it from her own
        await WaitUntil(() => _body.IdleOnGround, 15);
        var other = new Rect2I(Screen.End.X, Screen.Position.Y, 1920, 1080);
        _body.Screens = () => new[] { Screen, other };
        _pointer = new Vector2I(other.Position.X + 900, other.Position.Y + 300);
        before = _desk.Cursor;
        Check(brain.DebugPoke().Contains("shoot"), "the pointer is on another monitor: she still goes to shoot at it");
        await WaitUntil(() => _desk.Cursor != before, 30);
        await Delay(1.0);
        Check(other.HasPoint(new Vector2I(_desk.Cursor.X, _desk.Cursor.Y)), $"her arrow crossed to the other monitor and flicked the pointer there (at {_desk.Cursor})");
        await WaitUntil(() => _body.IdleOnGround, 25);
        _body.Screens = () => new[] { Screen };
        await Delay(0.5);

        // a pointer right at the top of the screen: she still goes for it, and never ends up stuck in a walking pose
        await WaitUntil(() => _body.IdleOnGround, 10);
        _pointer = new Vector2I(_body.CentreX + 300, 40);
        brain.DebugSteal();
        for (var i = 0; i < 400 && !_desk.CursorGrab; i++) await Delay(0.05);
        await WaitUntil(() => _body.IdleOnGround && _desk.CursorGrab == false, 12);
        _desk.UserTakesCursorBack();
        await WaitUntil(() => _body.IdleOnGround, 15);
        await Delay(0.6);
        Check(_body.IdleOnGround && !_desk.CursorGrab, "a pointer at the very top: she goes for it and ends up standing, not stuck");

        // a pointer that keeps getting away: she misses, keeps flying and comes down by gravity (and says so)
        _pointer = new Vector2I(_body.CentreX + 300, 450);
        brain.DebugSteal();
        var pointerX = _pointer.X;
        for (var i = 0; i < 400 && !_desk.CursorGrab; i++) await Delay(0.05);
        var missedLanding = false;
        for (var i = 0; i < 200; i++)
        {
            pointerX += 60;
            if (pointerX > Screen.End.X - 10) pointerX = Screen.Position.X + 10;      // (stopped in the corner she would sometimes catch it after all)
            _pointer = new Vector2I(Math.Min(pointerX, Screen.End.X - 10), Math.Max(10, _pointer.Y - 25));    // always running away
            await Delay(0.03);
            if (!_desk.CursorGrab) { missedLanding = true; break; }
        }
        await WaitUntil(() => _body.IdleOnGround, 15);
        Check(missedLanding && _body.IdleOnGround && !_desk.CursorGrab, $"the pointer got away: she missed, came down again and let go (let go {missedLanding}, idle {_body.IdleOnGround}, held {_desk.CursorGrab}, state {_body.State})");
        await Delay(0.5);

        // she turns to face the pointer: aiming right she faces right, aiming left she faces left
        _win.Position = new Vector2I(900, GroundY);
        _body.StartOnGround();
        _body.SetWandering(false);
        brain.MissChance = 0;
        _pointer = new Vector2I(900 + 600, 500);
        var poked = brain.DebugPoke();
        await WaitUntil(() => _body.FacingRight, 5);
        Check(_body.FacingRight, $"the pointer is to her right: she faces right to shoot ({poked}; state {_body.State}, x {_body.CentreX})");
        await WaitUntil(() => _body.IdleOnGround, 25);
        await Delay(1.0);
        _pointer = new Vector2I(_body.CentreX - 600, 500);
        brain.DebugPoke();
        await Delay(0.3);
        Check(!_body.FacingRight, "the pointer is to her left: she faces left to shoot");
        await WaitUntil(() => _body.IdleOnGround, 25);
        await Delay(1.0);

        // the pointer is on another monitor: she runs to the edge, jumps over and goes for it there
        await WaitUntil(() => _body.IdleOnGround, 15);
        var far = new Rect2I(Screen.End.X, Screen.Position.Y, 1920, 1080);
        _body.Screens = () => new[] { Screen, far };
        _body.UsableRect = () => (_win.Position.X + _win.Size.X / 2 >= far.Position.X) ? far : Screen;
        _win.Position = new Vector2I(Screen.Position.X + 300, GroundY);
        _body.StartOnGround();
        _body.SetWandering(false);
        _pointer = new Vector2I(far.Position.X + 600, 500);
        Check(brain.DebugSteal().Contains("steal"), "the pointer is on another monitor: she still goes after it");
        for (var i = 0; i < 1200 && !_desk.CursorGrab; i++) await Delay(0.05);
        var onFar = false;
        for (var i = 0; i < 1200 && !onFar; i++) { onFar = _body.CentreX >= far.Position.X; await Delay(0.05); }
        Check(onFar, $"she crossed to the other monitor to steal the pointer (centre x {_body.CentreX})");
        _desk.UserTakesCursorBack();
        await WaitUntil(() => _body.IdleOnGround, 25);
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _win.Position = new Vector2I(Screen.Position.X + 300, GroundY);
        _body.StartOnGround();
        _body.SetWandering(false);
        await Delay(0.5);

        // an uninterrupted theft ends by itself, at the time limit
        brain.StealMaxSeconds = 1.5;
        _pointer = new Vector2I(_body.CentreX + 400, 500);
        brain.DebugSteal();
        await WaitUntil(() => _desk.CursorGrab, 15);
        await WaitUntil(() => !_desk.CursorGrab, 10);
        Check(!_desk.CursorGrab, "she gives the pointer back by herself after the time limit");
        await WaitUntil(() => _body.IdleOnGround, 10);

        // picking her up takes it back too
        brain.StealMaxSeconds = 30;
        _pointer = new Vector2I(_body.CentreX + 400, 500);
        brain.DebugSteal();
        await WaitUntil(() => _desk.CursorGrab, 15);
        _body.BeginCarry();
        Check(!_desk.CursorGrab, "picking her up ends the theft");
        _body.EndCarry();
        await Delay(1.5);

        // standing on a window she still shoots at the pointer (and does not climb down first)
        await WaitUntil(() => _body.IdleOnGround, 15);
        var plat = _desk.Open(new DesktopRect(Screen.Position.X + 500, Screen.Position.Y + 500, 700, 400));
        _body.PerchOn(plat);
        await WaitUntil(() => _body.State == BodyController.BodyState.Perched && _body.CanAct, 10);
        _pointer = new Vector2I(Screen.Position.X + 1500, Screen.Position.Y + 300);
        before = _desk.Cursor;
        var onWindow = brain.DebugPoke();
        await WaitUntil(() => _desk.Cursor != before, 30);
        Check(_desk.Cursor != before, $"standing on a window she shoots at the pointer from there ({onWindow})");
        await Delay(1.0);
        await WaitUntil(() => _body.CanAct, 15);

        state.Choices["mischief"] = "gremlin";
        _body.PerchOn(plat);
        await WaitUntil(() => _body.State == BodyController.BodyState.Perched && _body.CanAct, 10);
        _pointer = new Vector2I(_body.CentreX + 300, Screen.Position.Y + 350);
        brain.DebugSteal();
        for (var i = 0; i < 300 && !_desk.CursorGrab; i++) await Delay(0.05);
        Check(_desk.CursorGrab, "standing on a window she leaps off it at the pointer");
        _desk.UserTakesCursorBack();
        await WaitUntil(() => _body.CanAct, 20);
        await Delay(0.5);

        // she grabs the pointer above a window and comes down on that window: she does not let go there, she makes off with it
        if (_body.State == BodyController.BodyState.Perched) _body.Fall();
        await WaitUntil(() => _body.IdleOnGround, 15);
        _win.Position = new Vector2I(Screen.Position.X + 700, GroundY);
        _body.StartOnGround();
        _body.SetWandering(false);
        brain.PerchHookGetawayChance = 0;
        _pointer = new Vector2I(Screen.Position.X + 850, Screen.Position.Y + 80);       // high enough that her feet hang above the window's edge
        brain.DebugSteal();
        for (var i = 0; i < 400 && !_desk.CursorGrab; i++) await Delay(0.05);
        var heldOnWindow = false;
        var heldOnGroundAfter = false;
        var way = "";
        var wayWas = "";
        for (var i = 0; i < 400 && _desk.CursorGrab && !heldOnGroundAfter; i++)
        {
            // (she steps off the window in the frame she lands on it: what shows is the drop from it, which a leap itself never is)
            if (_body.State is BodyController.BodyState.Perched or BodyController.BodyState.Falling) heldOnWindow = true;
            else if (heldOnWindow && _body.State == BodyController.BodyState.Ground) heldOnGroundAfter = true;
            var step = $"{_body.State}/{_sprite.Current}";
            if (step != wayWas) { wayWas = step; way += $" {i}:{step}@{_win.Position}"; }
            await Delay(0.03);
        }
        way += $" end:{_body.State}/{_sprite.Current}@{_win.Position}, held {_desk.CursorGrab}";
        Check(heldOnWindow && heldOnGroundAfter && _desk.CursorGrab, $"landed on a window with the pointer she keeps hold and goes on to the ground with it (on the window {heldOnWindow}, then the ground {heldOnGroundAfter};{way})");
        _desk.UserTakesCursorBack();
        await WaitUntil(() => _body.CanAct, 20);
        await Delay(0.5);
        _body.PerchOn(plat);
        await WaitUntil(() => _body.State == BodyController.BodyState.Perched && _body.CanAct, 10);

        // a pointer far from her window: she does not fly across the desktop at it. She gets near first (the claw line, or down
        // and on foot) and only then springs.
        brain.LeapRange = 500;
        _pointer = new Vector2I(_body.CentreX > Screen.Position.X + Screen.Size.X / 2 ? Screen.Position.X + 60 : Screen.End.X - 60, Screen.Position.Y + 350);
        var farAway = Math.Abs(_pointer.X - _body.CentreX);
        var farAnswer = brain.DebugSteal();
        for (var i = 0; i < 1200 && !_desk.CursorGrab; i++) await Delay(0.05);
        var grabAway = Math.Abs(_pointer.X - _body.CentreX);
        Check(farAway > 500 && _desk.CursorGrab && grabAway <= 650, $"a pointer {farAway} px from her window: she gets near before she springs (sprang from {grabAway} px; {farAnswer})");
        _desk.UserTakesCursorBack();
        await WaitUntil(() => _body.CanAct, 25);
        brain.LeapRange = 1100;
        await Delay(0.5);

        // picked up in the middle of a leap, or sent to sleep: the theft is over and the pointer watch is off (she never hangs there)
        _body.PerchOn(plat);
        await WaitUntil(() => _body.State == BodyController.BodyState.Perched && _body.CanAct, 10);
        _pointer = new Vector2I(_body.CentreX + 300, Screen.Position.Y + 350);
        brain.DebugSteal();
        for (var i = 0; i < 300 && !_desk.CursorGrab; i++) await Delay(0.05);
        _body.Sleep();
        Check(!_desk.CursorGrab, "a leap that is cut short ends the theft: the pointer watch is off");
        _body.Wake();
        await WaitUntil(() => _body.IdleOnGround, 15);
        Check(brain.DebugSteal().Contains("steal"), "and she is free for the next mischief");
        for (var i = 0; i < 400 && !_desk.CursorGrab; i++) await Delay(0.05);
        _desk.UserTakesCursorBack();
        await WaitUntil(() => _body.CanAct, 25);
        await Delay(0.5);

        // an edge hidden behind the window in front is no place to land: she would stand in the middle of that window
        var hiddenWin = _desk.Open(new DesktopRect(Screen.Position.X + 1300, Screen.Position.Y + 600, 500, 300));
        var coverWin = _desk.Open(new DesktopRect(Screen.Position.X + 1250, Screen.Position.Y, 650, Screen.Size.Y - 200));
        var landTop = Screen.Position.Y + BodySprite.Headroom;
        _desk.Focus(coverWin);
        Check(Ledges.FindPerchBelow(Screen.Position.X + 1500, Screen.Position.Y + 400, landTop).IsNone, "falling over a window that is behind another one she does not land on its hidden edge");
        _desk.Focus(hiddenWin);
        Check(Ledges.FindPerchBelow(Screen.Position.X + 1500, Screen.Position.Y + 400, landTop) == hiddenWin, "with that window in front she lands on its edge");
        _desk.Close(coverWin);
        _desk.Close(hiddenWin);
        await Delay(0.3);
        _body.PerchOn(plat);
        await WaitUntil(() => _body.State == BodyController.BodyState.Perched && _body.CanAct, 10);

        // the urges: a push from what she sees makes her act, and the urge falls back afterwards
        _body.AbortWalk();
        brain.MinGapSeconds = 0;
        brain.Bump("poke", 5);
        brain.Bump("steal", -5);
        state.Choices["mischief"] = "cheeky";
        before = _desk.Cursor;
        _pointer = new Vector2I(Screen.Position.X + 700, Screen.Position.Y + 300);
        brain.CheckUrges();
        await WaitUntil(() => _desk.Cursor != before, 40);
        Check(_desk.Cursor != before, "an urge pushed far over its threshold makes her do it when she next checks");
        Check(brain.UrgeSummary().Contains("poke") && !brain.UrgeSummary().Contains("poke 5"), $"afterwards the urge has fallen back ({brain.UrgeSummary()})");
        await Delay(1.0);
        await WaitUntil(() => _body.CanAct, 20);
        _desk.Close(plat);
        await Delay(0.5);

        // a fullscreen window in front: no mischief
        var full = _desk.Open(new DesktopRect(Screen.Position.X, Screen.Position.Y, Screen.Size.X, Screen.Size.Y));
        _desk.Fullscreen.Add(full.Value);
        _desk.Focus(full);
        await WaitUntil(() => _body.IdleOnGround, 10);
        _pointer = new Vector2I(Screen.Position.X + 400, 500);
        var fsAnswer = brain.DebugPoke();
        Check(fsAnswer.Contains("fullscreen"), $"with a fullscreen window in front she does nothing ({fsAnswer})");
        _desk.Close(full);
        brain.QueueFree();
        bubble.QueueFree();
        _body.SetWandering(true);
    }

    async Task TestKeepClear()
    {
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        _body.AbortWalk();
        var w = _desk.Open(new DesktopRect(Screen.Position.X + 300, Screen.Position.Y + 80, 1200, Screen.Size.Y - 80));   // reaches the bottom of the screen
        _win.Position = new Vector2I(Screen.Position.X + 900 - _win.Size.X / 2, GroundY);
        _body.StartOnGround();
        _body.SetWandering(false);
        await Delay(0.3);
        var span = _body.KeepClearSpan();
        Check(span == null, "a window that is not in front is not avoided");
        _desk.Focus(w);
        span = _body.KeepClearSpan();
        Check(span is { } sp && sp.From > Screen.Position.X + 300 && sp.To < Screen.Position.X + 1500, $"the front window's middle is a no-go span ({span})");
        await WaitUntil(() => span is { } s2 && (_body.CentreX <= s2.From || _body.CentreX >= s2.To) && _body.IdleOnGround, 30);
        Check(span is { } s3 && (_body.CentreX <= s3.From || _body.CentreX >= s3.To), $"standing in its middle when it came to the front, she strolled out of it (now at {_body.CentreX})");
        // a stroll to a place just beside the middle stops there, whatever the length of her steps makes of the way
        if (span is { } edge)
        {
            var stops = new List<string>();
            var into = 0;
            foreach (var (side, border) in new[] { (-1, edge.From), (1, edge.To) })
                foreach (var far in new[] { 130, 140, 150, 160, 170 })
                {
                    _body.AbortWalk();
                    _win.Position = new Vector2I(border + side * far - _win.Size.X / 2, GroundY);
                    _body.StartOnGround();
                    _body.StrollForTest(border + side * 2);
                    await Delay(0.2);
                    await WaitUntil(() => _sprite.PlayingRaw == "idle", 15);
                    var over = (border - _body.CentreX) * side;                  // how far she is inside
                    stops.Add($"{over}");
                    if (over > 0) into++;
                }
            Check(into == 0 && stops.Count == 10, $"a stroll to the edge of the middle does not end inside it ({string.Join(", ", stops)} px inside)");
        }
        // while it stays in front her wandering never takes her back into the middle
        _body.WanderPause = (0.05, 0.1);
        _body.ClimbChance = 0;
        _body.SetWandering(true);
        var inside = 0;
        var caught = new List<string>();
        for (var i = 0; i < 120; i++)
        {
            await Delay(0.25);
            if (span is { } s4 && _body.CentreX > s4.From + 8 && _body.CentreX < s4.To - 8 && _body.IdleOnGround) { inside++; caught.Add($"{_body.CentreX} {_sprite.PlayingRaw}"); }
        }
        Check(inside == 0, $"her wandering keeps out of the front window's middle (caught inside {inside} times{(inside > 0 ? $": {string.Join(", ", caught)}; the span is {span}" : "")})");
        _body.SetWandering(false);
        _desk.Close(w);
        await WaitUntil(() => _body.IdleOnGround, 20);
        _body.WanderPause = (3.0, 7.0);
    }

    async Task TestIntro()
    {
        const string cfgPath = "user://intro_selftest.cfg";
        DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(cfgPath));
        var text = IntroText.Load();
        Check(text.Script.Length >= 3 && text.Landing.Length > 0 && text.Poked.Length > 0 && text.Miffed.Length > 0 && text.BackDisappointed.Length > 0 && text.BackMiffed.Length > 0, "the intro's words load from data");
        Check(IntroDirector.IsNeeded(cfgPath), "a new install needs the intro");

        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => Screen);
        AddChild(bubble);
        var intro = new IntroDirector(_win, 0, _desk, _body, _sprite, bubble, () => Screen, text, cfgPath) { Pace = 0.15 };
        AddChild(intro);
        var finished = false;
        intro.Finished += () => finished = true;
        _body.WanderEnabled = true;
        _body.WanderPause = (0.2, 0.4);
        var strayed = 0;                                   // how far from the crystal's spot she got on her own feet while the intro ran
        var places = new HashSet<int>();
        var carriedAway = false;                           // (the test puts her down far away on purpose and watches her come back)
        void Watch()
        {
            if (carriedAway) return;
            if (!_body.StayingNear || _body.State != BodyController.BodyState.Ground) return;
            strayed = Math.Max(strayed, Math.Abs(_body.CentreX - intro.SpotX));
            places.Add(_body.CentreX / 20);
        }
        GetTree().ProcessFrame += Watch;
        intro.Start();
        var crystal = intro.Crystal!;
        Check(_body.Asleep, "while she rests in the crystal she is off");
        await WaitUntil(() => crystal.Ready, 6);
        Check(crystal.Ready && crystal.Visible, "the crystal came out of the portal and can be clicked");
        Check(new ConfigFile().Load(cfgPath) == Error.Ok, "the intro marks itself as begun");
        Check(crystal.FootPoint.Y < GroundY && Math.Abs(crystal.FootPoint.X - Screen.Size.X / 2) <= 2 && Math.Abs(crystal.FootPoint.Y - (Screen.Position.Y + Screen.Size.Y / 2)) <= 2, "the crystal is in the middle of the screen");
        Check(crystal.Fx.Lit && crystal.Fx.Visible, "the hovering crystal is lit (glow, beams, twinkles)");
        for (var i = 0; i < crystal.ClicksNeeded - 1; i++) crystal.Click();
        Check(crystal.ClicksNeeded == 6 && !crystal.Broken && _body.Asleep, "five clicks only crack it");
        Check(crystal.Shaking, "a crack shakes it");
        crystal.Click();
        Check(crystal.Broken && !_body.Asleep, "the sixth click shatters it and she drops out");
        Check(crystal.Fx.Flying >= 6 && !crystal.Fx.Lit, $"it bursts into its pieces ({crystal.Fx.Flying} flying) and the light goes out");
        Check(Math.Abs(_win.Position.X + _win.Size.X / 2 - crystal.FootPoint.X) <= 2 && _win.Position.Y + BodySprite.FeetY < GroundY + BodySprite.FeetY - 100 && _body.State == BodyController.BodyState.Falling,
            "she appears where the crystal was, in mid-air, and falls");
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 6);
        Check(_win.Position.Y == GroundY, "she lands on the bottom of the screen");
        await WaitUntil(() => crystal.Fx.Flying == 0, 3);
        Check(crystal.Fx.Flying == 0, "the pieces fade away");
        await Delay(0.1);
        Check(bubble.Showing && text.Landing.Contains(bubble.Text), "she comments on the rough landing");
        await WaitUntil(() => text.Script.Contains(bubble.Text), 6);
        Check(text.Script.Contains(bubble.Text), "and then she starts to talk");
        var interrupted = bubble.Text;
        intro.SettleSeconds = 0;                 // (a real grab also has to come a moment after she starts)
        _body.BeginCarry();
        await WaitUntil(() => text.Poked.Contains(bubble.Text), 2);      // (and be held: a stray tap is let go)
        Check(text.Poked.Contains(bubble.Text), "picked up while she talks: she says it is rude");
        carriedAway = true;
        _win.Position = new Vector2I(Math.Min(Screen.End.X - _win.Size.X, intro.SpotX + 500), _win.Position.Y);      // put down away from the crystal
        _body.EndCarry();
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 4);
        await WaitUntil(() => text.Resume.Contains(bubble.Text), 30);
        Check(text.Resume.Contains(bubble.Text) && Math.Abs(_body.CentreX - intro.SpotX) <= 120, $"back at the crystal she says 'as I was saying' ({bubble.Text}; {Math.Abs(_body.CentreX - intro.SpotX)} px from the spot)");
        carriedAway = false;
        await WaitUntil(() => bubble.Text == interrupted, 10);
        Check(bubble.Text == interrupted, "and then she says the interrupted line again");
        Check(_body.StayingNear && _body.NearX == intro.SpotX, "while she talks she keeps to the spot under the crystal");
        await WaitUntil(() => finished, 30);
        Check(finished && intro.Done, "the intro ends after her last line");
        GetTree().ProcessFrame -= Watch;
        Check(strayed <= BodyController.NearRadiusDefault + 2, $"she never went further than her stretch from the crystal's spot ({strayed} px)");
        Check(places.Count >= 2, $"but she did not stand rooted either ({places.Count} places)");
        Check(!_body.StayingNear, "with nothing following the intro she roams again");

        // the contract follows: she goes on keeping to the spot, comes back when put down elsewhere, and climbs nothing
        _body.StayNear(intro.SpotX);
        var far = Math.Min(Screen.End.X - _win.Size.X, intro.SpotX + 700);
        _win.Position = new Vector2I(far, GroundY);
        _body.StartOnGround();
        await WaitUntil(() => Math.Abs(_body.CentreX - intro.SpotX) <= BodyController.NearRadiusDefault && _body.State == BodyController.BodyState.Ground, 30);
        Check(Math.Abs(_body.CentreX - intro.SpotX) <= BodyController.NearRadiusDefault, "put down far away, she walks back to her spot");
        var up = _desk.Open(new DesktopRect(intro.SpotX - 300, GroundY + BodySprite.FeetY - 300, 600, 250));
        for (var i = 0; i < 12; i++) { _body.DebugWander(); await Delay(0.3); }
        Check(_body.State == BodyController.BodyState.Ground && _body.Perch.IsNone, "a window right above her is not climbed while she keeps to her spot");
        _desk.Close(up);
        Check(_body.DebugStayNear().Contains("roams") && !_body.StayingNear, "the debug switch lets her roam again");
        _body.WanderPause = (3.0, 7.0);
        _body.SetWandering(false);
        _body.Sleep();                                     // (ends a walk in progress)
        _win.Position = new Vector2I(intro.SpotX - _win.Size.X / 2, GroundY);
        _body.Wake();
        var saved = new ConfigFile();
        saved.Load(cfgPath);
        Check((bool)saved.GetValue("intro", "done", false) && !(bool)saved.GetValue("intro", "in_progress", true) && !IntroDirector.IsNeeded(cfgPath), "a finished intro is remembered and not shown again");

        // closed in the middle of it: the next run starts with disappointment
        var cfg = new ConfigFile();
        cfg.SetValue("intro", "done", false);
        cfg.SetValue("intro", "in_progress", true);
        cfg.Save(cfgPath);
        var again = new IntroDirector(_win, 0, _desk, _body, _sprite, bubble, () => Screen, text, cfgPath) { Pace = 0.15 };
        AddChild(again);
        again.Start();
        await WaitUntil(() => again.Crystal!.Ready, 6);
        for (var i = 0; i < again.Crystal!.ClicksNeeded; i++) again.Crystal!.Click();
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 6);
        await WaitUntil(() => text.BackDisappointed.Contains(bubble.Text), 6);
        Check(text.BackDisappointed.Contains(bubble.Text), "an intro closed early once: after the landing she starts with disappointment");
        again.Finished += () => finished = false;
        await WaitUntil(() => !finished, 30);
        intro.QueueFree();
        again.QueueFree();
        bubble.QueueFree();
        _body.WanderEnabled = false;
        DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(cfgPath));
    }


    // the claw line: she aims at a window's top edge, shoots, is reeled up and stands on it; a lost hold or a grab ends it cleanly
    async Task TestHook()
    {
        var G = BodyController.BodyState.Ground;
        var P = BodyController.BodyState.Perched;
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.WanderEnabled = false;
        _body.StowAfterHook = false;                                         // (putting the device back afterwards is TestPouch's)
        _win.Position = new Vector2I(1300, GroundY);
        _body.StartOnGround();
        await Delay(0.2);
        Check(_sprite.Rig is { HasHook: true }, "the claw line's art is loaded");

        var high = _desk.Open(new DesktopRect(500, 260, 600, 500));          // its top is 780 px above the ground: too high to hop onto
        var said = _body.HookTo(high);
        Check(_body.Hooking && _body.Pouching, "the claw line comes out of her pouch first");
        await WaitUntil(() => _sprite.Rig is { HookMode: true }, 6);
        Check(_body.Hooking && _sprite.Current.StartsWith("shootbody") && _sprite.Rig is { HookMode: true }, $"she raises the claw line and aims ({said}; {_sprite.Current})");
        await WaitUntil(() => _body.HookLineShowing && _sprite.Rig is { HookHeadOn: false }, 5);
        Check(_body.HookLineShowing && _sprite.Rig is { HookHeadOn: false }, "the claw flies off on its cord");
        var startY = _win.Position.Y;
        await WaitUntil(() => _sprite.Current.StartsWith("grab"), 5);
        Check(_sprite.Current.StartsWith("grab") && _body.State == BodyController.BodyState.Hopping, $"she hangs from the line while it reels her in ({_sprite.Current}, {_body.State})");
        await WaitUntil(() => _body.State == P, 10);
        await Delay(0.5);
        Check(_body.State == P && _body.Perch == high && _win.Position.Y < startY - 600, $"the line pulled her up onto the high window (is {_body.State}, y {_win.Position.Y})");
        Check(!_body.Hooking && !_body.HookLineShowing && _sprite.Swing == 0f && _sprite.Rig is { HookMode: false } && _sprite.Current == "idle",
            $"the line is put away and she stands as usual ({_sprite.Current})");
        Check(!_body.HookTo(high), "she does not hook the window she already stands on");

        // from one window's edge onto another one beside it (no higher), and then to a window on another monitor
        var side = _desk.Open(new DesktopRect(1250, 300, 500, 400));
        Check(_body.HookTo(side), "from a window she shoots sideways at another window");
        await WaitUntil(() => _body.State == P && _body.Perch == side, 10);
        await Delay(0.5);
        Check(_body.State == P && _body.Perch == side && !_body.Hooking, $"the line pulled her across onto the other window (is {_body.State})");
        var rightScreen = new Rect2I(1920, 0, 1920, 1040);
        _body.Screens = () => new[] { Screen, rightScreen };
        _body.UsableRect = () => (_win.Position.X + _win.Size.X / 2 >= rightScreen.Position.X) ? rightScreen : Screen;
        var far = _desk.Open(new DesktopRect(3100, 320, 600, 400));                 // more than 2600 px away: further than the line used to reach
        Check(_body.HookTo(far), "she shoots at a window on the other monitor");
        await WaitUntil(() => _body.State == P && _body.Perch == far, 10);
        await Delay(0.5);
        Check(_body.State == P && _body.Perch == far && _body.CentreX > rightScreen.Position.X, $"the line pulled her over to the other monitor's window (is {_body.State}, x {_body.CentreX})");
        _desk.Close(far);
        _desk.Close(side);
        await WaitUntil(() => _body.State == G, 6);
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;

        // the window goes away while she is in the air: the claw lets go and she falls
        _desk.Close(high);
        await WaitUntil(() => _body.State == G, 6);
        _win.Position = new Vector2I(1300, GroundY);
        var gone = _desk.Open(new DesktopRect(300, 260, 600, 500));
        _body.HookTo(gone);
        await WaitUntil(() => _body.State == BodyController.BodyState.Hopping, 6);
        Check(_body.Hooking && _body.State == BodyController.BodyState.Hopping, "second shot: she is in the air on the line");
        _desk.Close(gone);
        Check(!_body.Hooking && !_body.HookLineShowing && _body.State == BodyController.BodyState.Falling, $"the window closed: the claw lets go and she falls (is {_body.State})");
        await WaitUntil(() => _body.State == G, 6);
        Check(_body.State == G && _win.Position.Y == GroundY, "she lands on the ground");

        // the window closes while she is still aiming: she just lowers the device
        var early = _desk.Open(new DesktopRect(300, 260, 600, 500));
        _body.HookTo(early);
        Check(_body.Hooking, "third shot: she aims");
        _desk.Close(early);
        Check(!_body.Hooking && _body.State == G, "the window closed while she aimed: she stays on the ground");
        await WaitUntil(() => _sprite.Current == "idle", 5);
        Check(_sprite.Current == "idle" && _sprite.Rig is { HookMode: false }, $"she lowers the device and stands as usual ({_sprite.Current})");

        // picked up in mid-air: the line is gone at once
        var w = _desk.Open(new DesktopRect(300, 260, 600, 500));
        Check(_body.DebugHookClimb().StartsWith("she shoots"), "the debug button finds a window to hook");
        await WaitUntil(() => _body.State == BodyController.BodyState.Hopping, 6);
        _pointer = _win.Position + new Vector2I(100, 150);
        Button(true);
        Check(_body.State == BodyController.BodyState.Carried && !_body.Hooking && !_body.HookLineShowing, $"picked up while reeled in: the line is put away (is {_body.State})");
        await Delay(0.4);
        MovePointer(new Vector2I(1500, 700));
        await Delay(0.4);
        _desk.Close(w);
        Button(false);
        await WaitUntil(() => _body.State == G, 8);
        Check(_body.State == G, "put down again, she lands on the ground");
        await WaitUntil(() => _sprite.Current == "idle", 5);

        // the ceiling swing: no window needed. She hooks the top of the screen, is lifted off the ground, swings across and lands far away
        _win.Position = new Vector2I(200, GroundY);
        _body.StartOnGround();
        await Delay(0.2);
        Check(!_body.HookSwingTo(_body.CentreX + 200), "a short trip is not worth a swing");
        var fromX = _body.CentreX;
        var swing = _body.DebugHookSwing();
        await WaitUntil(() => _sprite.Rig is { HookMode: true }, 6);
        Check(_body.Hooking && _sprite.Current.StartsWith("shootbody"), $"she aims at the top of the screen ({swing}; {_sprite.Current})");
        await WaitUntil(() => _body.HookLineShowing && _sprite.Rig is { HookHeadOn: false }, 5);
        Check(_body.HookLineShowing, "the claw flies up to the top of the screen");
        var highest = _win.Position.Y;
        var lowest = _win.Position.Y;
        var swung = 0f;
        var until = Time.GetTicksMsec() + 20000;
        while (_body.Hooking && Time.GetTicksMsec() < until)
        {
            highest = Math.Min(highest, _win.Position.Y);
            lowest = Math.Max(lowest, _win.Position.Y);
            swung = Math.Max(swung, Math.Abs(_body.HookAngle));
            await Delay(0.02);
        }
        Check(highest < GroundY - 150 && lowest <= GroundY, $"she was lifted off the ground and never went under it (highest {GroundY - highest} px up, lowest {lowest - GroundY} px under)");
        Check(swung > 0.5f, $"her whole body turned to hang in line with the cord while she swung (up to {swung:0.00} rad)");
        await WaitUntil(() => _body.State == G && !_body.Tumbling, 15);
        await WaitUntil(() => _sprite.Current == "idle", 5);
        Check(_body.State == G && _win.Position.Y == GroundY && _body.CentreX > fromX + 700, $"she landed far across the screen (from {fromX} to {_body.CentreX})");
        Check(!_body.Hooking && !_body.HookLineShowing && _sprite.Swing == 0f && !_sprite.Tumbling && _body.HookAngle == 0f && _sprite.Current == "idle", $"the line is put away and she stands upright as usual ({_sprite.Current})");

        // and over to another monitor: the claw bites the ceiling beyond the border, she lands on the other screen
        var screen2 = new Rect2I(1920, 0, 1920, 1040);
        _body.Screens = () => new[] { Screen, screen2 };
        _body.UsableRect = () => (_win.Position.X + _win.Size.X / 2 >= screen2.Position.X) ? screen2 : Screen;
        _win.Position = new Vector2I(1300, GroundY);
        _body.StartOnGround();
        await Delay(0.2);
        var across = _body.DebugHookSwingAcross();
        Check(_body.Hooking, $"she aims for the other monitor ({across})");
        await WaitUntil(() => !_body.Hooking, 20);
        await WaitUntil(() => _body.State == G && !_body.Tumbling, 15);
        await WaitUntil(() => _sprite.Current == "idle", 5);
        Check(_body.State == G && _body.CentreX > screen2.Position.X && !_body.HookLineShowing, $"she swung over and landed on the other monitor (x {_body.CentreX})");
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;

        // from a window near the top of the screen there is no room to swing: the reel flings her along the cord instead
        _win.Position = new Vector2I(150, GroundY);
        _body.StartOnGround();
        var perch = _desk.Open(new DesktopRect(100, 260, 600, 500));
        Check(_body.PerchOn(perch, false) && _body.State == P, "she stands on a high window");
        var flungFrom = _body.CentreX;
        var fling = _body.DebugHookSwing();
        Check(_body.Hooking && fling.Contains("flung"), $"from a window she still shoots at the ceiling ({fling})");
        await WaitUntil(() => !_body.Hooking, 20);
        await WaitUntil(() => _body.State == G && !_body.Tumbling, 15);
        await WaitUntil(() => _sprite.Current == "idle", 5);
        Check(_body.State == G && _body.CentreX > flungFrom + 700 && !_body.HookLineShowing, $"she was flung far off her window and landed (from {flungFrom} to {_body.CentreX})");
        _desk.Close(perch);

        // thrown out past the top of the screen: she flies on up there, but her window never leaves the monitors (it came back as a white box)
        var bounds = Lily.Platform.OverlayWindow.DesktopBounds;
        Lily.Platform.OverlayWindow.DesktopBounds = () => new Rect2I(0, 0, 1920, 1080);     // as on a real desktop
        var hard = _body.HookSwingLength;
        _body.HookSwingLength = 0.25f;                                       // a short cord: she lets go high up
        _body.HookAimsLanding = false;                                       // (and not where it would be sensible)
        _win.Position = new Vector2I(200, GroundY);
        _body.StartOnGround();
        await Delay(0.2);
        var top = 0;
        var above = 0f;
        var jump = 0f;
        Vector2? was = null;
        var took = 0f;                                                       // the frame that moved her from there (this signal comes before the frame's own move)
        void Fly()
        {
            if (!_body.Hooking) { was = null; return; }
            top = Math.Min(top, _win.Position.Y);
            above = Math.Min(above, _win.Position.Y + _sprite.TumbleShift.Y);
            var mid = (Vector2)_win.Position + _sprite.TumbleShift;
            if (was is { } b && _sprite.Current == "fall") jump = Math.Max(jump, mid.DistanceTo(b) / Math.Max(0.004f, took));
            was = mid;
            took = (float)GetProcessDeltaTime();
        }
        GetTree().ProcessFrame += Fly;
        var thrown = _body.DebugHookSwing();
        await WaitUntil(() => !_body.Hooking, 20);
        GetTree().ProcessFrame -= Fly;
        await WaitUntil(() => _body.State == G && !_body.Tumbling, 15);
        await WaitUntil(() => _sprite.Current == "idle", 5);
        Check(top >= 0 && above < -60 && _body.State == G && _win.Position.Y == GroundY && _sprite.TumbleShift == Vector2.Zero,
            $"thrown out past the top of the screen her window stays on it and she comes back down (window at most {-top} px over the edge, she {-above:F0} px; {thrown})");
        Check(jump < 9000f, $"she does not jump to another place when she lets go (fastest {jump:F0} px/s)");
        _body.HookSwingLength = hard;
        _body.HookAimsLanding = true;
        Lily.Platform.OverlayWindow.DesktopBounds = bounds;

        // the getaway (she has stolen the pointer): by the line, far away, and the caller hears when she has arrived
        _win.Position = new Vector2I(300, GroundY);
        _body.StartOnGround();
        await Delay(0.2);
        var awayFrom = _body.CentreX;
        var arrived = false;
        Check(_body.HookAway(() => arrived = true) && _body.Hooking, "getaway: she takes the claw line");
        await WaitUntil(() => arrived, 20);
        await WaitUntil(() => (_body.State == G || _body.State == P) && !_body.Tumbling && !_body.Hooking, 15);
        Check(arrived && (_body.State == P || Math.Abs(_body.CentreX - awayFrom) > 700), $"getaway: she got up onto a window or far away, and said so (from {awayFrom} to {_body.CentreX}, {_body.State})");
        if (_body.State == P) { _body.DebugLeaveWindow(); await WaitUntil(() => _body.State == G, 6); }
        await WaitUntil(() => _sprite.Current == "idle", 5);
        _win.Position = new Vector2I(700, GroundY);
        _body.StartOnGround();
        _body.StowAfterHook = true;
    }

    // the pouch: things come out of it (small, growing) and go back in, facing either way; the claw line is stowed after a trip
    async Task TestPouch()
    {
        var P = BodyController.BodyState.Perched;
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.WanderEnabled = false;
        _win.Position = new Vector2I(1300, GroundY);
        _body.StartOnGround();
        await Delay(0.2);
        var rig = _sprite.Rig!;
        Check(rig.HasPouch && rig.HasPouchItem("bow") && rig.HasPouchItem("hook"), "the pouch poses are loaded for the bow and the claw line");

        foreach (var (item, right) in new[] { ("bow", true), ("bow", false), ("hook", true), ("hook", false) })
        {
            _pointer = new Vector2I(right ? 1900 : 300, 500);
            var said = _body.DebugPouch(item);
            Check(_body.Pouching && !_body.CanAct, $"{item}, facing {(right ? "right" : "left")}: she starts to take it out ({said})");
            var smallest = 9f;
            var behind = false;
            await WaitUntil(() =>
            {
                if (rig.PouchHold == item) { smallest = Math.Min(smallest, rig.PouchItemScale); behind |= rig.Back.GetChild<Sprite2D>(0).Visible; }
                return rig.PouchHold == item && rig.PouchItemScale > 0.99f;
            }, 8);
            Check(rig.PouchMode && rig.PouchHold == item && rig.PouchItemScale > 0.99f && smallest < 0.6f,
                $"it comes out small and grows to full size in her hand (smallest {smallest:0.00}, now {rig.PouchItemScale:0.00})");
            Check(_sprite.Current == (right ? "shootbodyp_side" : "shootbody_side") && rig.PouchInView == right && behind == !right,
                $"facing right the pouch is in view; facing left the item comes round from behind her ({_sprite.Current}, behind {behind})");
            await WaitUntil(() => !_body.Pouching && _sprite.Current == "idle", 10);
            Check(!_body.Pouching && _sprite.Current == "idle" && !rig.PouchMode && rig.PouchHold == "" && _body.CanAct,
                $"it is back in the pouch and she stands as usual ({_sprite.Current})");
        }

        // each arrow is fetched from the pouch by her draw hand while the bow stays out, then it is on the string
        Check(rig.HasArrowFetch, "the pouch poses are loaded for the arrow");
        foreach (var right in new[] { true, false })
        {
            _pointer = new Vector2I(right ? 1900 : 300, 500);
            var fired = 0;
            var shots = 0;
            var fetched = 0;
            var wasNocking = false;
            var bowOut = true;
            var early = false;
            var small = 9f;
            Check(_body.Shoot(() => _pointer, () => { fired++; early |= rig.Nocking; }, null, () => ++shots < 2), "she shoots twice in a row");
            await WaitUntil(() =>
            {
                if (rig.Nocking && !wasNocking) fetched++;
                wasNocking = rig.Nocking;
                if (rig.Nocking)
                {
                    bowOut &= !rig.PouchMode && rig.Front.Visible;
                    early |= rig.ArrowOn;
                    if (rig.PouchHold == "arrow") small = Math.Min(small, rig.PouchItemScale);
                }
                return fired >= 2;
            }, 20);
            Check(fired == 2 && fetched == 2 && bowOut && !early && small < 0.6f,
                $"facing {(right ? "right" : "left")}: an arrow is fetched for each shot, small at first, the bow stays out, no arrow on the string before ({fired} shots, {fetched} fetched, smallest {small:0.00})");
            await WaitUntil(() => _body.CanAct && _sprite.Current == "idle", 10);
            Check(!rig.Nocking && rig.PouchHold == "" && _sprite.Current == "idle", $"afterwards the bow is back in the pouch ({_sprite.Current})");
        }
        _body.DebugPouch("arrow");
        await WaitUntil(() => rig.Nocking, 8);
        Check(rig.Nocking && _body.Pouching, "debug: the bow comes out and an arrow is fetched");
        _body.BeginCarry();
        Check(!rig.Nocking && !_body.Pouching && rig.PouchHold == "", "picked up while fetching an arrow: it is forgotten");
        _body.EndCarry();
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground && _sprite.Current == "idle", 10);
        _win.Position = new Vector2I(1300, GroundY);
        _body.StartOnGround();
        await Delay(0.2);

        // a trip by the claw line: out of the pouch before, back into it after she has landed
        var high = _desk.Open(new DesktopRect(500, 260, 600, 500));
        Check(_body.HookTo(high) && _body.Pouching, "claw line: it comes out of the pouch before she aims");
        await WaitUntil(() => _body.State == P && _body.Pouching, 15);
        Check(_body.State == P && _body.Pouching, $"once she stands on the window she puts the device back ({_body.State})");
        await WaitUntil(() => !_body.Pouching && _sprite.Current == "idle", 10);
        Check(!_body.Pouching && _sprite.Current == "idle" && !rig.PouchMode, $"and stands as usual ({_sprite.Current})");

        // picked up while her hand is in the pouch: it ends at once
        _body.DebugPouch("bow");
        await WaitUntil(() => rig.PouchMode, 5);
        _body.BeginCarry();
        Check(!_body.Pouching && !rig.PouchMode && _body.State == BodyController.BodyState.Carried, $"picked up mid-rummage: the pouch is forgotten (is {_body.State})");
        _body.EndCarry();
        _desk.Close(high);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground && _sprite.Current == "idle", 10);
        _win.Position = new Vector2I(700, GroundY);
        _body.StartOnGround();
    }

    // digging: the pickaxe comes out of the pouch, every swing strikes the ground, something comes up, she shows it and says what
    // it is; a gem goes into her collection, junk is thrown away; her roaming starts it by chance, more often with a game in front
    async Task TestDig()
    {
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        _body.AbortWalk();
        _win.Position = new Vector2I(900, GroundY);
        _body.StartOnGround();
        await Delay(0.2);

        var finds = Finds.Load();
        var boxChance = finds.BoxChance;
        finds.BoxChance = 0;                              // (no loot boxes by chance in the digs below)
        int In(string category) => finds.All.Count(f => f.Category == category);
        Check(In("gem") >= 10 && In("junk") >= 2 && finds.Rarities.Count == 5 && finds.Categories.Count >= 4
            && finds.All.All(f => BodySprite.FindPicture(f.Id) != null && (f.Trivia.Length >= 2 || f.Say.Length >= 2)
                && finds.Categories.Any(c => c.Id == f.Category)),
            $"every find has a picture, a category and something to say ({finds.All.Count} finds, {In("gem")} gems, {In("junk")} junk)");
        Check(finds.All.Where(f => f.Junk).All(f => finds.KeepChance(f) < 0.4 && finds.Excitement(f) == 0) && finds.Excitement(finds.ById("diamond")!) == 4
            && finds.Excitement(finds.ById("quartz")!) == 0, "junk never excites her and is seldom kept; a diamond thrills her, a quartz crystal does not");
        var dice = new RandomNumberGenerator { Seed = 7 };
        var drawn = new int[finds.Rarities.Count];
        var lucky = new int[finds.Rarities.Count];
        int blocks = 0, favoured = 0;
        for (var i = 0; i < 4000; i++)
        {
            drawn[finds.Pick(dice.Randf)!.Rarity]++;
            lucky[finds.Pick(dice.Randf, luck: 3)!.Rarity]++;
        }
        for (var i = 0; i < 1000; i++)
        {
            if (finds.Pick(dice.Randf, category: "keepsake", rarity: 2)!.Id == "ore_block") blocks++;
            if (finds.Pick(dice.Randf, new[] { "ore_block" }, category: "keepsake", rarity: 2)!.Id == "ore_block") favoured++;
        }
        Check(drawn[0] > 4000 * 0.47 && drawn[0] < 4000 * 0.63 && drawn[0] > drawn[1] && drawn[1] > drawn[2] && drawn[2] > drawn[3] && drawn[3] > drawn[4]
            && drawn[4] > 10 && drawn[4] < 90, $"rarer things come up less often ({string.Join(" / ", drawn)} of 4000, common to legendary)");
        Check(lucky[0] < drawn[0] * 0.75 && lucky[4] > drawn[4], $"with luck the rare ones are likelier ({string.Join(" / ", lucky)})");
        Check(finds.Pick(dice.Randf, category: "junk", rarity: 4) is { Junk: true } && finds.Pick(dice.Randf, category: "no such thing") == null
            && finds.Pick(dice.Randf, category: "gem", rarity: 4) is { Gem: true, Rarity: 4 },
            "a rarity a category has nothing of falls back to the nearest it has; an empty category gives nothing");
        Check(favoured > blocks * 1.5, $"a game's own finds come up more often while it is in front ({favoured} against {blocks} of 1000)");
        var ruby = finds.ById("ruby")!;
        Check(finds.Line(ruby, 1, () => 0f).Contains("ruby") && finds.Line(ruby, 1, () => 0f).EndsWith(ruby.Trivia[0])
            && finds.Line(ruby, 2, () => 0f).Contains("2") && finds.Line(ruby, 2, () => 0f).EndsWith(ruby.Trivia[1]),
            $"a gem's line names it and tells a fact, a new one each time ({finds.Line(ruby, 2, () => 0f)})");
        Check(finds.RarityOf(ruby).Exclaim.Any(c => finds.Line(ruby, 1, () => 0f).StartsWith(c)) && !finds.Line(finds.ById("boot")!, 0, () => 0f).StartsWith("oh"),
            "a rare find gets a cry in front of the line, junk does not");
        Check(finds.GameFor("Minecraft 1.21", "javaw") != null && finds.GameFor("Budget.xlsx - Excel", "EXCEL") == null, "a game about digging is recognised");

        const string path = "user://collection_selftest.json";
        var collection = new Collection(path);
        collection.Clear();
        var state = new ContractState();                   // not signed: digging needs no contract
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => Screen);
        AddChild(bubble);
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { Finds = finds, Collection = collection };
        AddChild(brain);
        await Delay(0.1);
        _body.DigSpeed = 2;
        brain.DebugSetLevel(finds.MaxLevel);               // no new levels (and no celebrations) until the level checks at the end
        var rig = _sprite.Rig!;
        var swinger = _sprite.Swinger!;
        var strikes = 0;
        var struckAt = 0f;
        void OnStrike(int n) { strikes = n; struckAt = _sprite.SwingStrikeInWindow().Y; }
        _body.DigStruck += OnStrike;

        // a gem (the light show is counted from here: an earlier group in the same run may have had a burst of its own)
        var chips = _sprite.ChipsFlown;
        var fx = _sprite.Fx;
        var (glints, bursts, puffs) = (fx.Glints, fx.Bursts, fx.Puffs);
        var said = brain.DebugDig("ruby");
        Check(_body.Digging && !_body.CanAct, $"she starts to dig ({said})");
        bool PickOut() => rig.PouchHold == "pickaxe" || _sprite.Current.StartsWith("swingbody");     // (a slow frame can skip the pouch itself)
        await WaitUntil(PickOut, 8);
        Check(PickOut(), "the pickaxe comes out of her pouch");
        await WaitUntil(() => _sprite.Current.StartsWith("swingbody"), 8);
        Check(_sprite.Current.StartsWith("swingbody") && swinger.Visible && !rig.PouchMode, $"then she swings it with both hands ({_sprite.Current})");
        await WaitUntil(() => _sprite.FindShowing, 20);
        Check(strikes >= finds.Swings.Min + 1 && strikes <= finds.Swings.Max + 1 && _body.DigPaused && Math.Abs(struckAt - BodySprite.FeetY) <= 3f,
            $"{strikes} swings (one more for an epic find, with a pause before the last), the point meets the ground (row {struckAt:0.#}, her soles {BodySprite.FeetY})");
        Check(_sprite.FindShowing && _sprite.ChipsFlown > chips && brain.LastFind == null, "chips fly, and on the last strike something comes up out of the ground");
        Check(fx.Level == 3 && fx.AuraOn && fx.Alive && fx.Glints == glints + 1 && fx.Bursts == bursts + 1 && fx.Puffs == puffs,
            $"an epic find: a glint from the hole before the last swing, then it comes up glowing with a burst (level {fx.Level}, {fx.Glints - glints} glint, {fx.Bursts - bursts} burst)");
        await WaitUntil(() => brain.LastFind != null, 20);
        Check(fx.Bursts == bursts + 2 && fx.AuraOn, "and another burst as she holds it up");
        Check(brain.LastFind?.Id == "ruby" && _sprite.Current == "present" && !swinger.Visible && _sprite.FindShowing,
            $"the pickaxe is back in the pouch, she faces the front and raises her arms ({_sprite.Current})");
        var headTop = BodySprite.FeetY - BodySprite.Headroom;
        var findTop = _sprite.FindPosition.Y - _sprite.FindHalf.Y;
        Check(Math.Abs(_sprite.FindPosition.X - BodySprite.WindowSize.X / 2f) < 12 && _sprite.FindPosition.Y + _sprite.FindHalf.Y < headTop && findTop >= 0,
            $"the find floats over her head, inside her window (its top at {findTop:0}, her head's top at {headTop})");
        Check(bubble.BottomY <= _win.Position.Y + findTop - 2, $"her speech bubble sits above it (bubble ends at {bubble.BottomY - _win.Position.Y}, the find starts at {findTop:0})");
        Check(bubble.Showing && bubble.Text.Contains("ruby") && bubble.Text.EndsWith(ruby.Trivia[0]), $"she says what it is, with a fact about it ({bubble.Text})");
        Check(brain.Faces.FacesFor("dig_epic", "angelic").Contains(_body.FaceName), $"with the face for an epic find ({_body.FaceName})");
        await WaitUntil(() => _body.DigCheers >= 2 || !_body.Digging, 10);
        Check(_body.DigCheers == 2, $"and she bounces with joy, twice for an epic one ({_body.DigCheers})");
        Check(collection.Count("ruby") == 1 && new Collection(path).Count("ruby") == 1, "the ruby is in her collection, and saved");
        await WaitUntil(() => !_body.Digging, 30);
        Check(!_body.Digging && !_sprite.FindShowing && _body.CanAct && _sprite.Current == "idle", $"it goes into the pouch and she stands as usual ({_sprite.Current})");
        Check(!fx.AuraOn && !fx.Alive, "and the light show is over");
        bubble.Fade();

        // junk is thrown away, not kept
        brain.DebugDig("boot", false);
        await WaitUntil(() => brain.LastFind?.Id == "boot", 30);
        Check(brain.LastFind?.Id == "boot" && bubble.Text.Length > 0 && !bubble.Text.Contains("ruby"), $"junk: she says so ({bubble.Text})");
        Check(brain.Faces.FacesFor("dig_junk", "angelic").Contains(_body.FaceName) && _body.DigCheers == 0 && !_body.DigPaused, $"with a long face and no bouncing ({_body.FaceName})");
        await WaitUntil(() => !_body.Digging, 30);
        Check(!_body.Digging && !_sprite.FindShowing && collection.Count("boot") == 0 && collection.Total == 1, "an old boot is thrown away: the collection is unchanged");
        Check(fx.Puffs == puffs + 1 && fx.Bursts == bursts + 2 && fx.Level == 0, "junk comes up in a puff of dust, with no glow");
        bubble.Fade();

        // she judges for herself what is worth keeping
        var crate = finds.ById("crate")!;
        var bone = finds.ById("bone")!;
        Check(finds.KeepChance(ruby, 5) == 1 && finds.KeepChance(finds.ById("ore_block")!) is > 0.5 and < 1 && finds.KeepChance(finds.ById("dragon_toy")!) == 1 && finds.KeepChance(crate) < 0.5
            && finds.KeepChance(bone, 3) < finds.KeepChance(bone) && finds.KeepChance(finds.ById("boot")!, 0, "gremlin") > finds.KeepChance(finds.ById("boot")!),
            $"gems are always kept, a crate seldom, she tires of duplicates and a gremlin hoards (bone {finds.KeepChance(bone):0.##}, with three {finds.KeepChance(bone, 3):0.##})");
        Check(finds.VerdictLine(crate, false, 0, () => 0f) == crate.Tossed[0] && finds.VerdictLine(bone, false, 3, () => 0f).Contains("3")
            && finds.VerdictLine(finds.ById("skull")!, true, 0, () => 0f).Length > 0, "her verdict has its own words, and 'enough' for the third of a kind");
        brain.DebugDig("crate", true);
        await WaitUntil(() => brain.LastFind?.Id == "crate", 30);
        Check(brain.LastVerdict == null && collection.Count("crate") == 0, "a crate: she shows it and has not decided yet");
        await WaitUntil(() => _body.FaceName.Length > 0 && brain.Faces.FacesFor("dig_ponder", "angelic").Contains(_body.FaceName) && brain.LastFaceMoment.StartsWith("dig_ponder"), 20);
        Check(brain.LastFaceMoment.StartsWith("dig_ponder") && _sprite.FindShowing && bubble.Text.Length > 0 && brain.LastVerdict == null,
            $"then she looks it over ({bubble.Text}; {_body.FaceName})");
        await WaitUntil(() => brain.LastVerdict != null, 20);
        Check(brain.LastVerdict == true && bubble.Text == brain.LastVerdictLine && crate.Kept.Contains(bubble.Text) && collection.Count("crate") == 1
            && brain.LastFaceMoment.StartsWith("dig_keep") && _sprite.FindShowing, $"and says she keeps it ({bubble.Text})");
        await WaitUntil(() => !_body.Digging, 30);
        bubble.Fade();
        brain.DebugDig("skull", false);
        await WaitUntil(() => brain.LastVerdict == false && brain.LastFind?.Id == "skull", 40);
        Check(brain.LastVerdict == false && brain.LastFaceMoment.StartsWith("dig_toss") && bubble.Text == brain.LastVerdictLine && bubble.Text.Length > 0,
            $"a skull she does not want: she says so ({bubble.Text})");
        await WaitUntil(() => !_body.Digging, 30);
        Check(collection.Count("skull") == 0 && collection.Total == 2 && !_sprite.FindShowing, "and throws it away");
        collection.Clear();
        collection.Add("ruby");
        bubble.Fade();

        // the debug menu can ask for a rarity or a category
        Check(!_body.Digging && brain.DebugDig("nonsense").StartsWith("no find") && !_body.Digging, "an unknown name: she says so and does not dig");
        // (a quiet one, the dragon skull, gets no cry: any other)
        brain.DebugDig(finds.All.First(f => f is { Rarity: 4, Quiet: false, Made: false, Gift: false, Sky: false }).Id);
        await WaitUntil(() => brain.LastFind is { Rarity: 4 }, 40);
        Check(brain.LastFind is { Rarity: 4 } && finds.Rarities[4].Exclaim.Any(bubble.Text.StartsWith), $"asked for a legendary find: she gets one, with a cry ({brain.LastFind?.Id}: {bubble.Text})");
        await WaitUntil(() => !_body.Digging, 40);
        Check(_body.DigCheers == 4 && brain.CollectionSummary().Contains("1 legendary") && brain.CollectionSummary().Contains("1 epic"), $"four bounces, and the collection counts by rarity ({brain.CollectionSummary()})");
        bubble.Fade();

        // loot boxes: a coffer holds only gems, a chest anything else; the things come out one by one
        var coffer = finds.BoxById("coffer")!;
        var chest = finds.BoxById("chest")!;
        var lootDice = new RandomNumberGenerator { Seed = 11 };
        var gems = Enumerable.Range(0, 40).SelectMany(_ => finds.Loot(coffer, 2, lootDice.Randf)).ToList();
        var things = Enumerable.Range(0, 40).SelectMany(_ => finds.Loot(chest, 0, lootDice.Randf)).ToList();
        Check(boxChance is > 0 and < 0.3 && gems.All(f => f.Gem) && things.All(f => !f.Gem && !f.Junk) && things.Select(f => f.Category).Distinct().Count() >= 3,
            $"a crystal coffer holds only gems, a banded chest anything else but junk ({string.Join(", ", things.Select(f => f.Category).Distinct())})");
        var one = finds.Loot(coffer, 4, lootDice.Randf);
        Check(one.Count >= finds.BoxCount.Min + 2 && one.Count <= finds.BoxCount.Max + 2 && one[0] is { Gem: true, Rarity: 4 } && finds.Loot(chest, 0, lootDice.Randf).Count <= finds.BoxCount.Max,
            $"a legendary box holds more, and one thing of its own rarity ({string.Join(", ", one.Select(f => f.Id))})");
        Check(finds.All.All(f => finds.BoxById(f.Id) == null) && finds.Rarities.All(r => finds.Boxes.All(b =>
                BodySprite.FindPicture($"{b.Id}_{r.Id}") != null && BodySprite.FindPicture($"{b.Id}_{r.Id}_open") != null)),
            "every box has a closed and an open picture for every rarity");
        collection.Clear();
        var boxSaid = brain.DebugDigBox("coffer", "rare");
        Check(_body.Digging, $"she digs for a box ({boxSaid})");
        await WaitUntil(() => brain.LastBox != null, 40);
        Check(brain.LastBox?.Box.Id == "coffer" && brain.LastBox?.Rarity == 2 && _sprite.FindShowing && !_body.DigOpened && bubble.Text.Contains("coffer") && collection.Total == 0,
            $"a rare crystal coffer comes up and she shows it ({bubble.Text})");
        await WaitUntil(() => _body.DigOpened, 20);
        Check(_body.DigOpened && _body.DigLooted == 0, "it rattles and flies open");
        var lootCount = brain.LastBox?.Loot.Count ?? 0;
        await WaitUntil(() => _body.DigLooted == 1 && brain.LastFind != null, 20);
        Check(brain.LastFind?.Id == brain.LastBox?.Loot[0].Id && brain.LastFind is { Gem: true, Rarity: 2 } && collection.Total == 1 && bubble.Text == brain.LastFindLine,
            $"the first thing out is a rare gem, with its own line ({bubble.Text})");
        await WaitUntil(() => !_body.Digging, 60);
        Check(_body.DigLooted == lootCount && lootCount >= 3 && collection.Total == lootCount && !_sprite.FindShowing && _sprite.Current == "idle",
            $"all {lootCount} things come out one after the other and go into her collection ({brain.CollectionSummary()})");
        bubble.Fade();
        brain.DebugDigBox("chest", "common");
        await WaitUntil(() => _body.DigLooted >= 1, 60);
        _body.BeginCarry();
        Check(!_body.Digging && !_sprite.FindShowing && !fx.Alive, "picked up while she unpacks a chest: the rest is lost");
        _body.EndCarry();
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground && _sprite.Current == "idle", 10);
        Check(brain.DebugDigBox("barrel").StartsWith("no box"), "an unknown box: she says so");
        collection.Clear();
        collection.Add("ruby");
        collection.Add("ruby");
        strikes = 0;
        bubble.Fade();

        // picked up in mid-swing: everything is dropped
        brain.DebugDig("gem");
        await WaitUntil(() => _sprite.Current.StartsWith("swingbody") && strikes == 1, 10);
        strikes = 0;
        _body.BeginCarry();
        Check(!_body.Digging && !_sprite.FindShowing && !swinger.Visible && _body.State == BodyController.BodyState.Carried, $"picked up in mid-swing: the dig is forgotten (is {_body.State})");
        Check(!fx.AuraOn && !fx.Alive, "and nothing glows");
        _body.EndCarry();
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground && _sprite.Current == "idle", 10);
        Check(collection.Total == 2, "and nothing was found");

        // her roaming starts it by chance, with a pause between digs
        _body.AbortWalk();
        _body.DigChance = 1;
        _body.DigCooldown = 0;
        _body.DebugWander();
        Check(_body.Digging, "roaming: when the dice say so she digs on her own");
        await WaitUntil(() => !_body.Digging, 40);
        bubble.Fade();
        finds.BoxChance = 1;
        _body.DebugWander();
        await WaitUntil(() => brain.LastBox != null && _body.DigOpened, 40);
        Check(_body.DigOpened, $"and when the dice say so, what comes up is a loot box ({brain.LastBox?.Box.Id})");
        finds.BoxChance = 0;
        await WaitUntil(() => !_body.Digging, 40);
        bubble.Fade();
        _body.DigCooldown = 300;
        _body.DebugWander();
        Check(!_body.Digging, "but not again for a while");
        _body.AbortWalk();
        _body.DigChance = 0;

        // a game in front (Clause 4 only): she digs more often
        var game = _desk.Open(new DesktopRect(1500, 40, 300, 160));
        _desk.SetInfo(game, "Minecraft 1.21", "javaw");
        _desk.Focus(game);
        Check(_body.DigBoost == 1, "unsigned: the window in front makes no difference");
        state.Signed = true;
        state.Ticks["games"] = true;
        _desk.Focus(game);
        Check(_body.DigBoost > finds.GameBoost, $"with a digging game in front she digs much more often (x{_body.DigBoost})");
        _desk.SetInfo(game, "Library", "steam");
        _desk.Focus(game);
        Check(_body.DigBoost == finds.GameBoost, $"with any other game, somewhat more often (x{_body.DigBoost})");
        _desk.Close(game);

        // her digging level: experience for every dig, a celebration when a dig ends on a new level
        Check(finds.LevelFor(0) == 1 && finds.LevelFor(finds.XpFor(finds.MaxLevel)) == finds.MaxLevel && finds.LevelFor(1e12) == finds.MaxLevel
            && Math.Abs(finds.XpFor(92) / finds.XpAtMax - 0.5) < 0.001 && finds.XpFor(2) == 83 && finds.XpFor(99) == 13034431 && Enumerable.Range(2, finds.MaxLevel - 1).All(l => finds.XpFor(l) > finds.XpFor(l - 1)),
            $"levels: 1 with nothing, the highest at the top of the curve, each takes more than the last, the real table, and 92 is half of 99 ({finds.XpFor(92):0} of {finds.XpAtMax:0})");
        var dearest = finds.All.Max(f => finds.XpOf(f, true));
        Check(finds.XpFor(2) >= 5 * finds.XpOf(finds.All.First(f => !f.Junk && f.Rarity == 0))
            && Enumerable.Range(1, finds.MaxLevel - 2).All(l => finds.XpFor(l + 2) - finds.XpFor(l) > finds.All.Max(f => finds.XpOf(f, true, l))),
            $"the first level takes several ordinary digs, and no single find is worth two levels at any level (level 2 at {finds.XpFor(2):0}, the dearest find gives {dearest:0} at level 1)");
        var plain = finds.All.First(f => !f.Junk && f.Rarity == 0);
        Check(finds.XpOf(plain, false, 50) > 20 * finds.XpOf(plain) && finds.XpOf(plain, false, 98) > finds.XpOf(plain, false, 50)
            && Math.Abs(finds.DigsFor(1) - finds.DigsFirst) < 0.01 && Math.Abs(finds.DigsFor(finds.MaxLevel - 1) - finds.DigsLast) < 0.01
            && Math.Abs((finds.XpFor(41) - finds.XpFor(40)) / (finds.OrdinaryXp * finds.LevelFactor(40)) - finds.DigsFor(40)) < 0.01,
            $"finds give more as she levels, so a level takes its number of ordinary digs ({finds.XpOf(plain):0} at level 1, {finds.XpOf(plain, false, 50):0} at 50, {finds.XpOf(plain, false, 98):0} at 98; {finds.DigsFor(40):0} digs for level 40)");
        Check(finds.XpOf(ruby, true) > finds.XpOf(ruby) && finds.XpOf(finds.ById("boot")!) < finds.XpOf(finds.All.First(f => !f.Junk && f.Rarity == 0)),
            "a new kind of find is worth more than one she has, and junk less than anything else");
        Check(Enumerable.Range(1, 10).All(l => finds.XpFor(l + 2) - finds.XpFor(l + 1) > finds.XpFor(l + 1) - finds.XpFor(l)),
            $"the early levels grow by a step one can see ({string.Join(", ", Enumerable.Range(1, 5).Select(l => $"{finds.XpFor(l + 1) - finds.XpFor(l):0}"))})");
        Check(finds.XpOf(ruby) > finds.XpOf(finds.ById("boot")!) && finds.XpOf(finds.ById("boot")!) > 0, "a rarer find is worth more experience; junk the least, but something");
        const string oldPath = "user://collection_seed_selftest.json";
        using (var oldFile = FileAccess.Open(oldPath, FileAccess.ModeFlags.Write)) oldFile.StoreString("{\"found\":{\"ruby\":2}}");
        var old = new Collection(oldPath);
        var hadXp = old.HasXp;
        old.SeedXp(id => finds.ById(id) is { } f ? finds.XpOf(f) : 0);
        Check(!hadXp && old.Xp == 2 * finds.XpOf(ruby) && new Collection(oldPath).HasXp, $"a collection from before levels gets its experience from what she owns, once ({old.Xp:0})");
        old.Clear();
        await WaitUntil(() => !_body.Digging, 40);
        bubble.Fade();
        brain.DebugSetLevel(1);
        Check(brain.DigLevel == 1 && brain.FillLevel("level {dig_level}!") == "level 1!", "her level starts at 1 and fills into a line");
        var levelCheers = _body.LevelCheers;
        var commonFind = finds.All.First(f => !f.Junk && !f.Made && f.Rarity == 0);
        brain.DebugDig(commonFind.Id);
        await WaitUntil(() => collection.Xp > 0, 40);
        await WaitUntil(() => !_body.Digging, 40);
        Check(collection.Xp > 0 && brain.DigLevel == 1 && _body.LevelCheers == levelCheers && brain.LastXpGain == collection.Xp,
            $"one ordinary find does not make a level ({brain.LevelSummary()})");
        bubble.Fade();
        var before = finds.XpFor(2) - 1;
        collection.SetXp(before);
        var rubyGain = finds.XpOf(ruby, collection.Count("ruby") == 0);
        brain.DebugDig("ruby");
        await WaitUntil(() => collection.Xp > before, 40);
        Check(_body.Digging && Math.Abs(collection.Xp - before - rubyGain) < 0.01 && brain.DigLevel == 2 && _body.LevelCheers == levelCheers,
            $"the experience comes when she holds the find up; no celebration in the middle of the dig (level {brain.DigLevel})");
        await WaitUntil(() => !_body.Digging, 40);
        await Delay(0.1);
        Check(_body.LevelCheers == levelCheers + 1 && brain.LastLevelSaid == brain.DigLevel, $"the dig over, she celebrates the new level ({brain.LastLevelSaid})");
        Check(brain.Faces.FacesFor("dig_level", "angelic").Contains(_body.FaceName), $"with a face for it ({_body.FaceName})");
        await WaitUntil(() => bubble.Text == brain.LastLevelLine, 15);
        Check(bubble.Showing && bubble.Text == brain.LastLevelLine && bubble.Text.Contains(brain.DigLevel.ToString()) && !bubble.Text.Contains('{'),
            $"and says so once her line about the find has been read ({bubble.Text})");
        Check(Math.Abs(new Collection(path).Xp - collection.Xp) < 0.01 && brain.CollectionSummary().Contains($"digging level {brain.DigLevel}"), $"the experience is saved, and the summary names the level ({brain.LevelSummary()})");
        await Delay(1.5);
        brain.DebugSetLevel(9);
        var reached = brain.DebugAddXp();
        Check(brain.DigLevel == 10 && _body.LevelCheers == levelCheers + 2 && brain.LastLevelLine.Contains("double digits"), $"a milestone has its own line ({reached})");
        brain.DebugSetLevel(finds.MaxLevel);
        var top = brain.DebugAddXp(500);
        Check(brain.DigLevel == finds.MaxLevel && _body.LevelCheers == levelCheers + 2, $"at the top there is nothing more to celebrate ({top})");
        await Delay(1.2);
        Check(!_sprite.Fx.Alive, "and the light of the celebration has gone out");

        // her cube: three spares in, one better thing out
        await WaitUntil(() => !_body.Digging, 40);
        bubble.Fade();
        collection.Clear();
        brain.DebugSetLevel(finds.MaxLevel);
        var quartz = finds.ById("quartz")!;
        var boot = finds.ById("boot")!;
        var diamond = finds.All.First(f => !f.Junk && f.Rarity == finds.Rarities.Count - 1);
        Check(finds.CubeNeeds == 3 && finds.CubeKeep(quartz) == 8 && finds.CubeKeep(diamond) == 1 && finds.CanCube(quartz) && finds.CanCube(boot) && !finds.CanCube(diamond),
            "the cube's rules load: three go in, a stockpile is kept back by rarity, and the highest rarity cannot go in");
        Check(Enumerable.Range(0, 30).All(i => finds.CubeResult(quartz, () => i / 30f) is { } r && r.Rarity == quartz.Rarity + 1 && r.Category == quartz.Category)
            && Enumerable.Range(0, 30).All(i => finds.CubeResult(boot, () => i / 30f) is { Junk: false } r && r.Rarity == finds.CubeJunkTo)
            && finds.CubeResult(diamond, () => 0.5f) == null,
            "three of a find make one of the next rarity in its own category; three of the same junk make something ordinary that is not junk");
        for (var i = 0; i < 10; i++) collection.Add("quartz");
        Check(finds.Cubable(collection).Count == 0 && brain.DebugCube().StartsWith("nothing to cube") && !_body.Digging, $"with ten she has no spares: her stockpile of commons is eight ({brain.CubeSummary()})");
        collection.Add("quartz");
        Check(finds.Cubable(collection).Count == 1 && brain.CubeSummary().Contains("quartz"), $"with eleven she can ({brain.CubeSummary()})");
        Check(!collection.Take("quartz", 19) && collection.Count("quartz") == 11, "taking more than she has changes nothing");
        var cubeSaid = brain.DebugCube();
        Check(_body.Digging && _body.Cubing && _sprite.FindShowing && !_body.CanAct, $"she takes the cube out ({cubeSaid})");
        await WaitUntil(() => _sprite.Current.StartsWith("present"), 10);
        Check(_sprite.Current.StartsWith("present") && _body.DigStrikes == 0, $"and holds it up over her head, with no digging ({_sprite.Current})");
        await WaitUntil(() => _body.DigFed >= 1, 20);
        Check(collection.Count("quartz") == 11 && brain.LastCube == null, "while the things fly in her collection is still whole");
        await WaitUntil(() => _body.DigOpened, 20);
        Check(_body.DigFed == 3 && _body.DigOpened && !_sprite.FeedShowing, $"three things have gone in, and the cube opens ({_body.DigFed})");
        await WaitUntil(() => brain.LastCube != null, 20);
        var cubed = brain.LastCube;
        Check(cubed is { } c1 && c1.In.Id == "quartz" && c1.Count == 3 && c1.Out.Rarity == quartz.Rarity + 1 && collection.Count("quartz") == 8 && collection.Count(c1.Out.Id) == 1
            && new Collection(path).Count("quartz") == 8, $"one better thing comes out: three quartz are gone, the stockpile stays, the new thing is hers, and it is saved ({cubed?.Out.Name})");
        Check(bubble.Showing && bubble.Text == brain.LastFindLine && brain.LastFind?.Id == cubed?.Out.Id, $"she says what it is ({bubble.Text})");
        await WaitUntil(() => !_body.Digging, 40);
        Check(!_body.Digging && !_body.Cubing && !_sprite.FindShowing && _body.CanAct && _sprite.Current == "idle", $"then she stands as usual ({_sprite.Current})");
        Check(collection.Xp == finds.XpFor(finds.MaxLevel), "the cube gives no digging experience");
        // cut short before the new thing is out: nothing is lost
        brain.DebugCube("boot");
        var boots = collection.Count("boot");
        await WaitUntil(() => _body.DigFed >= 1, 20);
        _body.AbortWalk();
        Check(!_body.Digging && collection.Count("boot") == boots && boots == finds.CubeNeeds + finds.CubeKeep(boot), $"interrupted while the things fly in, she still has them all ({collection.Count("boot")})");
        await Delay(0.3);

        // forging: a weapon is made in the cube from a recipe of finds, once
        bubble.Fade();
        collection.Clear();
        brain.DebugSetLevel(finds.MaxLevel);
        var weapons = finds.All.Where(f => f.Category == "weapon").ToList();
        var forest = finds.ById("w_forest_sword")!;
        Check(weapons.Count >= 45 && weapons.All(w => (w.Starter ? w.Recipe == null : w.Recipe is { Count: > 0 } && w.Recipe.Keys.All(k => k != w.Id && finds.ById(k) != null))
                && BodySprite.FindPicture(w.Id) != null && w.Say.Length > 0),
            $"the weapons load: each has a picture, a line and, unless she starts with it, a recipe of things she can dig up ({weapons.Count})");
        var turn = 0;
        float Dice() => (++turn * 0.6180339f) % 1f;
        Check(Enumerable.Range(0, 300).All(_ => finds.Pick(Dice) is { Made: false })
            && Enumerable.Range(0, finds.Rarities.Count).All(r => Enumerable.Range(0, 40).All(_ => finds.Pick(Dice, rarity: r) is { Made: false }))
            && finds.Boxes.All(b => Enumerable.Range(0, 20).All(i => finds.Loot(b, i % finds.Rarities.Count, Dice).All(f => !f.Made)))
            && finds.All.Where(finds.CanCube).All(f => Enumerable.Range(0, 20).All(_ => finds.CubeResult(f, Dice) is null or { Made: false }))
            && weapons.All(w => !finds.CanCube(w)) && brain.DebugDig("weapon").StartsWith("no find"),
            "a weapon never comes out of the ground, a loot box or the cube's exchange, and cannot go into the cube");
        var core = finds.ById("apple_core")!;
        Check(finds.WantedForForge(core, collection) && !finds.WantedForForge(finds.ById("boot")!, collection), "junk that a weapon she lacks still needs is wanted");
        brain.DebugDig("apple_core");
        await WaitUntil(() => !_body.Digging, 60);
        Check(collection.Count("apple_core") == 1 && brain.LastVerdict == true, $"so she keeps an apple core she digs up ({collection.Count("apple_core")})");
        bubble.Fade();
        collection.Clear();
        brain.DebugSetLevel(finds.MaxLevel);
        foreach (var (id, n) in forest.Recipe!) for (var i = 0; i < n; i++) collection.Add(id);
        Check(finds.Forgeable(collection).Count == 0 && brain.DebugForge().StartsWith("she has made 0") && !_body.Digging,
            $"with just what the recipe takes she does not forge: she keeps one of everything ({brain.ForgeSummary()})");
        foreach (var id in forest.Recipe.Keys) collection.Add(id);
        Check(!finds.CanForge(forest, collection), "nor with one to spare: by herself she forges only from her stockpile");
        foreach (var id in forest.Recipe.Keys) collection.Take(id, 1);
        collection.SetSaved(forest.Id, true);
        Check(new Collection(path).IsSaved(forest.Id) && forest.Recipe.Keys.All(id => finds.Reserved(id, collection) == forest.Recipe[id]),
            "saving up for a weapon is kept, and speaks for its things");
        foreach (var id in forest.Recipe.Keys) collection.Add(id);
        Check(finds.Forgeable(collection).Count == 1 && finds.CanForge(forest, collection) && brain.ForgeSummary().Contains(forest.Name), $"saving up for it, one more of each is enough ({brain.ForgeSummary()})");
        var forgeSaid = brain.DebugForge();
        Check(_body.Digging && _body.Cubing && _sprite.FindShowing && !_body.CanAct, $"she takes the cube out to forge ({forgeSaid})");
        await WaitUntil(() => _body.DigFed >= 1, 20);
        Check(forest.Recipe.All(r => collection.Count(r.Key) == r.Value + 1) && brain.LastForge == null && !_sprite.FindBehind, "while the things fly in her collection is still whole");
        await WaitUntil(() => _body.DigOpened, 20);
        Check(_body.DigFed == forest.Recipe.Values.Sum(), $"everything in the recipe has gone in ({_body.DigFed})");
        await WaitUntil(() => brain.LastForge != null, 20);
        Check(brain.LastForge?.Id == forest.Id && collection.Count(forest.Id) == 1 && forest.Recipe.All(r => collection.Count(r.Key) == 1)
            && new Collection(path).Count(forest.Id) == 1, "the weapon comes out: the recipe's things are gone, one of each is kept, the weapon is hers, and it is saved");
        Check(_sprite.FindShowing && _sprite.FindBehind && !_sprite.FindHangShowing && _sprite.Current.StartsWith("present") && _body.FindLift > 0,
            $"she holds it up behind her raised hands ({_sprite.Current}, lift {_body.FindLift})");
        Check(bubble.Showing && bubble.Text == brain.LastFindLine && forest.Say.Any(l => bubble.Text.EndsWith(l)), $"and says its own line ({bubble.Text})");
        await WaitUntil(() => !_body.Digging, 40);
        Check(!_body.Digging && !_sprite.FindShowing && !_sprite.FindBehind && _body.CanAct && _sprite.Current == "idle", $"then she stands as usual ({_sprite.Current})");
        foreach (var (id, n) in forest.Recipe) for (var i = 0; i < n; i++) collection.Add(id);
        for (var i = 0; i < 6; i++) collection.Add(core.Id);      // (another weapon wants cores too: more than it can ask for)
        Check(!finds.CanForge(forest, collection) && finds.Forgeable(collection).Count == 0 && brain.DebugForge().StartsWith("she has made 1") && !_body.Digging
            && !finds.WantedForForge(core, collection),
            "each weapon is made once: with the things for it again she does not make another, and no longer hoards for it");
        collection.Clear();
        brain.GrantStarters();
        brain.GrantStarters();
        Check(finds.All.Count(f => f.Starter) == 11 && finds.All.Where(f => f.Starter).All(f => collection.Count(f.Id) == 1 && (_body.WieldClass(f.Id) != null || _body.IsShield(f.Id))) && collection.Total == 11,
            "her eleven training weapons are hers from the start, one of each");
        // an upgrade uses its weapons up, and they stay made
        var twin = finds.ById("w_key_twin")!;
        var white = finds.ById("w_key_white")!;
        var black = finds.ById("w_key_black")!;
        Check(twin.Recipe!.ContainsKey(white.Id) && twin.Recipe.ContainsKey(black.Id) && finds.All.Count(f => f.Recipe?.Keys.Any(k => finds.ById(k)!.Made) == true) >= 4,
            "some weapons are upgrades: their recipe takes other weapons");
        bubble.Fade();
        collection.Clear();
        collection.SetSaved(twin.Id, true);
        collection.Add(white.Id);
        collection.Add(black.Id);
        collection.Add("quartz");
        Check(!finds.CanForge(twin, collection), "an upgrade still keeps one of the ordinary things back");
        collection.Add("quartz");
        Check(finds.CanForge(twin, collection) && finds.ForgeMissing(twin, collection).Count == 0, "but the weapons themselves she does not keep back: the upgrade takes them");
        brain.DebugForge(twin.Id);
        await WaitUntil(() => brain.LastForge?.Id == twin.Id, 40);
        Check(collection.Count(twin.Id) == 1 && collection.Count(white.Id) == 0 && collection.Count(black.Id) == 0 && collection.Count("quartz") == 1,
            "the upgrade is hers and the two weapons are gone");
        collection.SetSaved(white.Id, true);
        foreach (var (id, n) in white.Recipe!) for (var i = 0; i < n + 1; i++) collection.Add(id);
        Check(finds.CanForge(white, collection) && finds.Forgeable(collection).Any(f => f.Id == white.Id),
            "a weapon that was used up in an upgrade can be made again");
        collection.Add(white.Id);
        Check(!finds.CanForge(white, collection) && finds.Forgeable(collection).All(f => f.Id != white.Id),
            "but never a second one while she has it");
        await WaitUntil(() => !_body.Digging, 40);
        bubble.Fade();
        brain.DebugForge("w_key_gold");
        await WaitUntil(() => brain.LastForge?.Id == "w_key_gold", 40);
        Check(_sprite.FindShowing && _sprite.FindBehind && _sprite.FindHangShowing, "a key sword comes out with its chain hanging from it");
        await WaitUntil(() => !_body.Digging, 40);
        // cut short before the weapon is out: nothing is lost
        bubble.Fade();
        brain.DebugForge("w_bone_blade");
        var bones = collection.Count("bone");
        await WaitUntil(() => _body.DigFed >= 1, 20);
        _body.AbortWalk();
        Check(!_body.Digging && collection.Count("bone") == bones && bones == finds.ForgeNeeds("w_bone_blade", finds.ById("bone")!, finds.ById("w_bone_blade")!.Recipe!["bone"], collection) && collection.Count("w_bone_blade") == 0 && !_sprite.FindShowing,
            $"interrupted while the things fly in, she has them all and no weapon ({collection.Count("bone")})");
        await Delay(0.3);
        collection.Clear();
        collection.Add(forest.Id);
        brain.DebugProp();
        Check(!_body.Propping, "a weapon is never the thing she takes out of her pouch to look at");
        await Delay(0.2);
        var inventory = string.Join(" | ", brain.CollectionSummary().Split((char)10));
        Check(weapons.Count(w => w.Great) == 38 && brain.CollectionSummary().Contains($"weapons (1): {forest.Name}") && brain.CollectionSummary().Contains("she has made 1 of"),
            $"the summary lists what she has by category, and thirty-eight weapons are of the great size ({inventory})");
        var greatSaid = brain.DebugForge("great");
        Check(_body.Cubing && weapons.Any(w => w.Great && greatSaid.Contains(w.Name)), $"the debug window can forge a random great weapon ({greatSaid})");
        _body.AbortWalk();
        await Delay(0.2);
        var smallHang = brain.DebugForge("small", true);
        Check(_body.Cubing && weapons.Any(w => !w.Great && _body.HangingFinds.Contains(w.Id) && smallHang.Contains(w.Name)), $"or a small one with something hanging from it ({smallHang})");
        _body.AbortWalk();
        await Delay(0.2);

        // a weapon wider than her own window is held up in the weapon's window instead
        var wideSaid = brain.DebugForge("w_key_cross");
        await WaitUntil(() => _body.AloftWide, 30);
        await Delay(0.3);
        var wideWin = _body.WeaponLine;
        var wideBox = wideWin == null ? default : new Rect2(wideWin.Position, wideWin.Size);
        Check(_body.AloftWide && wideWin is { Active: true } && wideWin.Corners().Length == 4 && wideWin.Corners().All(c => wideBox.Grow(1).HasPoint(c))
            && !_sprite.FindShowing && BodySprite.FindPicture("w_key_cross")!.GetSize().X * BodySprite.ArtScale > BodySprite.WindowSize.X - 24
            && _body.WieldClass("w_key_cross") == "great" && _body.WieldClass("w_evil_sword") == "great",
            $"the crossed key sword is too wide for her window: forged, it floats over her hands in the weapon's own window, all of it inside ({wideSaid})");
        await WaitUntil(() => !_body.Cubing, 40);
        Check(!_body.AloftWide && wideWin is { Active: false } && collection.Count("w_key_cross") == 1, "and afterwards the weapon's window is put away and she has the sword");
        collection.Take("w_key_cross", 1);
        await Delay(0.2);

        // what hangs from a weapon swings (HangChain): at rest nothing runs
        var chain = _sprite.FindHang;
        float Off() => Math.Abs(chain.Tip.X - chain.Anchor.X);
        _sprite.ShowFind(BodySprite.FindPicture("w_key_gold")!, new Vector2(150, 80));
        Check(_sprite.FindHangShowing && !chain.Swinging && Off() < 0.5f && chain.Tip.Y > chain.Anchor.Y + 20 && chain.Slack < 0.01f && chain.Reach > 30,
            $"a key sword's chain hangs straight down from the guard, and nothing runs while it is still (reach {chain.Reach})");
        Check(_sprite.ShakeHang() && chain.Swinging, "a push wakes it");
        var swung = 0f;
        var slack = 0f;
        for (var i = 0; i < 12; i++) { await Delay(0.03); swung = Math.Max(swung, Off()); slack = Math.Max(slack, chain.Slack); }
        Check(swung > 4 && slack < 0.1f, $"it swings out to the side and the links keep their length (swung {swung:0.0} px, slack {slack:0.000})");
        await WaitUntil(() => !chain.Swinging, 30);
        Check(!chain.Swinging && Off() < 2 && chain.Slack < 0.02f, $"then it comes to rest and stops running ({Off():0.00} px off)");
        _sprite.MoveFind(new Vector2(190, 80));
        await Delay(0.05);
        Check(chain.Swinging && Off() > 0.5f, $"moving the weapon sets it swinging again ({Off():0.0} px behind)");
        var inside = true;
        _sprite.MoveFind(new Vector2(40, 330));
        for (var i = 0; i < 10; i++) { await Delay(0.03); inside &= chain.Tip.Y <= BodySprite.WindowSize.Y && chain.Tip.X >= 0; }
        Check(inside, "near the window's edge it is kept inside the window");
        _sprite.ShowFind(BodySprite.FindPicture("w_water_sword")!, new Vector2(150, 80));
        Check(_sprite.FindHangShowing && _sprite.ShakeHang() && chain.Swinging, "the water sword's cloth hangs and swings too");
        _sprite.ShowFind(BodySprite.FindPicture("w_forest_sword")!, new Vector2(150, 80));
        Check(!_sprite.FindHangShowing && !chain.Swinging && !_sprite.ShakeHang(), "a weapon with nothing hanging runs nothing");
        _sprite.ShowFind(BodySprite.FindPicture("w_key_gold")!, new Vector2(150, 80));
        _sprite.ShakeHang();
        _sprite.HideFind();
        Check(!chain.Hanging && !chain.Swinging && !_sprite.FindShowing, "and when the weapon goes, so does what hangs from it");
        await Delay(0.1);

        // weapons in her hands: taken from behind her back, held by class, swung, put away (the weapon is in its own window)
        bubble.Fade();
        collection.Clear();
        _body.WieldSpeed = 5;
        Check(_sprite.Wielder != null && weapons.Where(w => w.Great).All(w => _body.WieldClass(w.Id) == "great")
            && weapons.Where(w => !w.Great && _body.WieldClass(w.Id) != null).All(w => _body.WieldClass(w.Id) is "one" or "two" or "gun" or "cast" or "play")
            && _body.WieldClass("w_key_gold") == "one" && _body.WieldClass("w_light_on") == "two" && _body.WieldClass("w_portal_gun") == "gun"
            && weapons.All(w => _body.WieldClass(w.Id) != null || _body.IsShield(w.Id)),
            "every weapon has a class (the hole gun and the junk flinger are guns): the great ones are great, a key sword is for one hand, the sword of light for two");
        Check(_body.WieldCarry("w_key_gold") == "relaxed" && _body.WieldCarry("w_slab_sword") == "shoulder_one" && _body.WieldStance("w_key_gold") == "low_one" && _body.WieldStance("w_slab_sword") == "low_guard"
            && _body.WieldCarry("w_long_katana") == "trail" && _body.WieldStance("w_long_katana") == "level" && _sprite.FrameCount("swingbody_side") == 8
            && _body.WieldAttacks("w_long_katana").Contains("sweep") && !_body.WieldAttacks("w_long_katana").Contains("heavy")
            && _body.WieldAttacks("w_key_gold").Contains("front_chop") && !_body.WieldAttacks("w_key_gold").Contains("jump_circle") && _body.WieldAttacks("w_slab_sword").SequenceEqual(new[] { "heavy", "jump_slash", "rising_cut", "jump_circle" })
            && weapons.Where(w => _body.WieldClass(w.Id) != null).All(w => _body.WieldAttacks(w.Id).Count > 0),
            $"each weapon has a carrying stance, a ready stance and its own attacks: a key sword in a relaxed arm then out ahead in a long guard held low (its wide guard keeps off her face), the very long sword trailing then level; eight body stills (the last one is the fishing seat) (katana: {_body.WieldCarry("w_long_katana")} / {_body.WieldStance("w_long_katana")}: {string.Join(", ", _body.WieldAttacks("w_long_katana"))})");
        Check(finds.ById("w_light_off") == null && _body.WieldAsleep("w_light_on") == "w_light_off" && BodySprite.FindPicture("w_light_off") != null
            && _body.WieldAsleep("w_key_gold") == null,
            "the sleeping sword of light is no weapon of its own: it is the sword of light's sleeping picture");
        Check(brain.DebugWield().StartsWith("she has not made") && !_body.Wielding,
            "with no weapon made she has nothing to practise with");
        collection.Add("w_key_gold");
        var wieldHomeX = _win.Position.X;                                         // (before she starts: held, she may already be on a step)
        _body.WieldSpeed = 2;                                                    // (slow enough to see all of the swing)
        var wieldSaid = brain.DebugWield("", "front_chop");                      // (a move that stays where she stands; the others may travel)
        Check(_body.Wielding && !_body.CanAct && !_body.IdleOnGround, $"with a key sword of her own she takes it out ({wieldSaid})");
        await WaitUntil(() => _body.WieldHeld, 20);
        var blade = _body.WeaponLine!;
        Check(_body.WieldHeld && blade.Active && Math.Abs(blade.Alpha - 1) < 0.01f && Math.Abs(blade.Scale - 1) < 0.01f && _sprite.Current.StartsWith("swingbody")
            && brain.LastWield?.Id == "w_key_gold" && bubble.Showing && bubble.Text == brain.LastWieldLine && blade.Chain.Hanging,
            $"she holds it at full size in the side view, says a line, and its chain hangs from it ({bubble.Text})");
        bool Inside() => blade.Corners().All(c => new Rect2(blade.Position, blade.Size).Grow(1).HasPoint(c));
        bool Shown() => !blade.Ready || blade.Corners().All(c => blade.Showing.Grow(1).HasPoint(c));
        var fits = true;
        var (shown, low, high, swung2) = (true, 9f, -9f, false);
        Check(finds.ById("w_key_gold")!.Spar!.Contains(brain.LastWieldLine)
            && weapons.Where(w => _body.WieldClass(w.Id) != null).All(w => w.Spar is { Length: > 0 } && w.SparAfter is { Length: > 0 } && !w.Spar.Concat(w.SparAfter).Any(l => l.Contains("{name}"))),
            $"what she says while practising is the weapon's own line, and every weapon she can swing has its own ('{brain.LastWieldLine}')");
        var (carried, readied) = (!_body.WieldReady, false);
        var stepped = 0f;
        for (var i = 0; i < 400 && _body.WieldHeld; i++)
        {
            await Delay(0.01);
            if (!blade.Active) break;
            fits &= Inside();
            shown &= Shown();
            low = Math.Min(low, blade.Angle);
            high = Math.Max(high, blade.Angle);
            swung2 |= blade.Chain.Swinging;
            readied |= _body.WieldReady;
            stepped = Math.Max(stepped, _body.WieldStep);
        }
        Check(carried && readied && !_body.WieldReady, "she carries it first, stands ready for the attacks, and carries it again before it goes away");
        Check(_body.WieldStrikes >= 1 && high - low > 1.5f && fits && shown && swung2,
            $"she swings it: it strikes, turns through a wide arc, stays inside its window and inside what the window shows, and the chain swings ({_body.WieldStrikes} strikes, {Mathf.RadToDeg(low):0} to {Mathf.RadToDeg(high):0} degrees, inside {fits}, shown {shown})");
        await WaitUntil(() => !_body.Wielding, 30);
        Check(!_body.Wielding && !blade.Active && blade.Size == new Vector2I(8, 8) && !blade.Chain.Hanging && _sprite.Current == "idle" && _body.CanAct,
            $"then it goes back behind her, its window is small and held again, and she stands as usual ({_sprite.Current})");
        Check(stepped > 6 && _win.Position.X == wieldHomeX, $"she steps forward into the cut and is back where she stood afterwards (stepped {stepped:0.0} art px, from {wieldHomeX} to {_win.Position.X})");
        _body.WieldSpeed = 5;
        bubble.Fade();
        var lightSaid = brain.DebugWield("w_light_on");
        await WaitUntil(() => _body.WieldHeld, 20);
        var (asleepFirst, asleepPicture) = (!_body.WieldAwake, blade.Picture);
        await WaitUntil(() => _body.WieldAwake || !_body.Wielding, 20);
        Check(asleepFirst && asleepPicture == BodySprite.FindPicture("w_light_off") && _body.WieldAwake && blade.Picture == BodySprite.FindPicture("w_light_on"),
            $"the sword of light comes out asleep and wakes in her hands ({lightSaid})");
        _body.AbortWalk();
        await Delay(0.2);
        bubble.Fade();
        var greatWield = brain.DebugWield("w_slab_sword", "heavy");
        fits = true;
        var slamLow = 0f;
        for (var i = 0; i < 600 && _body.Wielding && _body.WieldStrikes < 1; i++) { await Delay(0.01); if (blade.Active && blade.Ready) fits &= Inside(); }
        if (blade.Active) slamLow = blade.Corners().Max(c => c.Y);
        var (dust, pressed) = (blade.Dust, _sprite.Squash.Y);
        await Delay(0.05);
        pressed = Math.Min(pressed, _sprite.Squash.Y);
        Check(dust > 0 && pressed < 0.97f, $"where it lands dust flies up and she is pressed down for a moment ({dust} puffs, squash {pressed:0.00})");
        Check(_body.WieldStrikes == 1 && _body.WieldSwing == "heavy" && fits && slamLow > _win.Position.Y + BodySprite.FeetY - 6 && slamLow < _win.Position.Y + BodySprite.FeetY + 50,
            $"a great weapon gets one heavy swing that comes down on the ground, inside its window ({greatWield}; lowest corner of its picture {slamLow:0}, ground {_win.Position.Y + BodySprite.FeetY})");
        _body.AbortWalk();
        Check(!_body.Wielding && !blade.Active && !_body.WieldHeld, "interrupted, the weapon is gone at once");
        await Delay(0.3);
        // moves that leave the ground
        bubble.Fade();
        var (leapX, leapY) = (_win.Position.X, _win.Position.Y);
        var leapSaid = brain.DebugWield("w_key_gold", "front_circle");
        var (highest, rolled, trailed, leapFits) = (0f, 0f, 0, true);
        for (var i = 0; i < 900 && _body.Wielding; i++)
        {
            await Delay(0.01);
            highest = Math.Max(highest, _body.WieldUp);
            rolled = Math.Max(rolled, Math.Abs(_sprite.Roll));
            trailed = Math.Max(trailed, blade.Trail);
            if (blade.Active) leapFits &= Inside();
        }
        Check(highest > 30 && rolled > 2.5f && trailed > 0 && leapFits && !_sprite.Rolling && Math.Abs(_sprite.Roll) < 0.001f,
            $"jump and circle cut: she leaves the ground, rolls right round with the blade out, it leaves a trail and stays in its window ({leapSaid}; up {highest:0}, rolled {rolled:0.0} rad, trail {trailed}, inside {leapFits})");
        Check(!_body.Wielding && _win.Position.Y == leapY && Math.Abs(_win.Position.X - leapX) > 40 && _body.CanAct,
            $"she lands on the ground further on and stays there (moved {_win.Position.X - leapX} px)");
        await Delay(0.2);
        bubble.Fade();
        var greatLeap = brain.DebugWield("w_slab_sword", "jump_circle");
        var (greatHigh, greatRolled, greatFits) = (0f, 0f, true);
        for (var i = 0; i < 1500 && _body.Wielding; i++)
        {
            await Delay(0.01);
            greatHigh = Math.Max(greatHigh, _body.WieldUp);
            greatRolled = Math.Max(greatRolled, Math.Abs(_sprite.Roll));
            if (blade.Active) greatFits &= Inside();
        }
        Check(greatHigh > highest + 15 && greatRolled > 2.5f && greatFits && !_body.Wielding,
            $"a great weapon does it too, with a higher leap so the blade clears the ground, inside its window ({greatLeap}; up {greatHigh:0} against {highest:0})");
        Check(_body.WieldAttacks("w_slab_sword").Contains("rising_cut") && weapons.Where(w => _body.WieldClass(w.Id) is not (null or "gun" or "cast" or "play")).All(w => _body.WieldAttacks(w.Id).Any(a => a is "jump_circle" or "front_circle")),
            "every weapon she can swing can do the moves that leave the ground (a gun is aimed, it does not leap)");
        // the foam guns: a class of their own, aimed and fired: a dart leaves the muzzle on every shot
        var foam = new[] { "w_foam_pistol", "w_foam_burst", "w_foam_dmr", "w_foam_shotgun" };
        Check(foam.All(id => _body.WieldClass(id) == "gun" && _body.WieldStance(id) == "aim" && _body.WieldAttacks(id).Count == 2 && !_body.WieldAttacks(id).Contains("heavy")
            && finds.ById(id) is { Made: true, Spar.Length: > 0 }),
            "four foam guns (a revolver, a burst rifle, a marksman rifle and a pump shotgun) are forged weapons of the gun class, each with its own shots");
        // the hole gun and the junk flinger aim like the foam guns, but their shots fly straight and have their own ends
        Check(_body.WieldClass("w_portal_gun") == "gun" && _body.WieldClass("w_gravity_gun") == "gun" && _body.WieldStance("w_portal_gun") == "aim" && _body.WieldStance("w_gravity_gun") == "aim"
            && DartWindow.AmmoOf("w_portal_gun") == DartWindow.Ammo.Hole && DartWindow.AmmoOf("w_gravity_gun") == DartWindow.Ammo.Beam && DartWindow.AmmoOf("w_foam_pistol") == DartWindow.Ammo.Dart
            && Math.Abs(DartWindow.LaunchAngle(new Vector2(0, 500), new Vector2(400, 100), DartWindow.Ammo.Beam) - Mathf.Atan2(400f, 400f)) < 0.001f
            && DartWindow.LaunchAngle(new Vector2(0, 500), new Vector2(400, 100)) > Mathf.Atan2(400f, 400f),
            "the hole gun and the junk flinger are guns, aimed the way the foam ones are; an orb and a beam are aimed straight at it, a dart above it for the drop");
        bubble.Fade();
        _body.EnsureDarts();
        await Delay(0.6);
        var gunSaid = brain.DebugWield("w_foam_burst", "burst");
        var (gunDarts, gunShots, gunFits) = (0, 0, true);
        for (var i = 0; i < 1500 && _body.Wielding; i++)
        {
            await Delay(0.01);
            gunDarts = Math.Max(gunDarts, _body.DartsInFlight);
            gunShots = Math.Max(gunShots, _body.WieldStrikes);
            if (blade.Active) gunFits &= Inside();
        }
        Check(gunDarts == 3 && gunShots == 3 && gunFits && !_body.Wielding,
            $"a burst is three shots, a dart leaves the muzzle each time and stays inside the window ({gunSaid}; shots {gunShots}, most darts in the air {gunDarts})");
        await Delay(0.3);
        // the revolver's drum turns on and the shotgun's pump is racked, once with each shot, and both rest again afterwards
        foreach (var (id, move, shots) in new[] { ("w_foam_pistol", "double", 2), ("w_foam_shotgun", "pump", 1) })
        {
            bubble.Fade();
            brain.DebugWield(id, move);
            var (acts, seen, rested) = (0, new HashSet<int>(), false);
            for (var i = 0; i < 1500 && _body.Wielding; i++)
            {
                await Delay(0.005);
                if (!blade.Active) continue;
                acts = Math.Max(acts, blade.Acts);
                if (blade.WaveFrame >= 0) seen.Add(blade.WaveFrame);
                rested = blade.WaveFrame < 0 && blade.Picture == BodySprite.FindPicture(id);
            }
            Check(acts == shots && seen.Count >= 2 && rested, $"{id}: its moving part moves with each shot and comes to rest ({acts} of {shots}, {seen.Count} pictures, at rest {rested})");
            await Delay(0.3);
        }
        // the staffs and rods: aimed like a gun, a spell flies
        var casters = DartWindow.Spells.Keys.Where(id => !DartWindow.IsLightning(id)).ToArray();
        Check(casters.Length == 39 && casters.All(id => _body.WieldClass(id) == "cast" && (DartWindow.IsWand(id) || _body.WieldAttacks(id).SequenceEqual(new[] { "cast", "flourish", "prod" }))
            && DartWindow.AmmoOf(id) == DartWindow.Ammo.Spell && finds.ById(id) is { Made: true, Spar.Length: > 0 }),
            "nineteen staffs and rods and twenty wands are forged weapons that cast, each with its own lines");
        async Task<(int Darts, bool Off, bool Asleep, bool Awake, float Stretched)> Watch()
        {
            var (darts, off, asleep, awake, far) = (0, false, false, false, 0f);
            for (var i = 0; i < 1500 && _body.Wielding; i++)
            {
                await Delay(0.01);
                darts = Math.Max(darts, _body.DartsInFlight);
                off |= blade.Active && blade.OffShown;
                asleep |= _body.WieldHeld && !_body.WieldAwake;
                awake |= _body.WieldAwake;
                far = Math.Max(far, _body.WieldStretched);
            }
            return (darts, off, asleep, awake, far);
        }
        bubble.Fade();
        var castSaid = brain.DebugWield("w_fire_rod", "cast");
        var cast = await Watch();
        Check(cast.Darts >= 1 && !_body.Wielding, $"the fire rod casts a bolt ({castSaid}; most in the air {cast.Darts})");
        // the guitar: played, not swung; a bolt leaves its head on each strum
        bubble.Fade();
        var playSaid = brain.DebugWield("w_metal_guitar", "solo");
        var played = await Watch();
        Check(_body.WieldClass("w_metal_guitar") == "play" && _body.WieldAttacks("w_metal_guitar").SequenceEqual(new[] { "riff", "power_chord", "solo" })
            && finds.ById("w_metal_guitar") is { Made: true, Spar.Length: > 0 } && played.Darts >= 2 && !_body.Wielding,
            $"a solo on the guitar throws one bolt after another ({playSaid}; most in the air {played.Darts})");
        // the other instruments: played, not swung, and each sends its own kind of thing
        var instruments = DartWindow.Tunes.Keys.ToArray();
        Check(instruments.Length == 11 && instruments.All(id => _body.WieldClass(id) == "play" && _body.WieldAttacks(id).Count > 0
            && !_body.WieldAttacks(id).Contains("jump_circle") && finds.ById(id) is { Made: true, Spar.Length: > 0 }),
            "eleven more instruments are forged and played, each with its own lines");
        var silent = new List<string>();
        foreach (var id in instruments)
        {
            bubble.Fade();
            var tried = brain.DebugWield(id);
            var heard = await Watch();
            if (heard.Darts < 1 || _body.Wielding) silent.Add($"{id}: {tried}, {heard.Darts}");
        }
        Check(silent.Count == 0, $"every one of them sends something out ({string.Join("; ", silent)})");
        bubble.Fade();
        var clouds = _body.RainClouds;
        brain.DebugWield("w_ocarina", "storm");
        await Watch();
        Check(_body.RainClouds == clouds + 1, "the storm song calls one rain cloud");
        // the two blades: one in each hand, or joined into one long one
        bubble.Fade();
        brain.JoinedShape = false;
        var twoSaid = brain.DebugWield("w_angel_blades");
        var two = await Watch();
        bubble.Fade();
        brain.JoinedShape = true;
        var oneSaid = brain.DebugWield("w_angel_blades");
        var held = _body.WieldClass("w_angel_joined");
        var joined = await Watch();
        brain.JoinedShape = null;
        Check(two.Off && !joined.Off && held == "two" && twoSaid.Contains("(one") && oneSaid.Contains("(two") && finds.ById("w_angel_joined") == null,
            $"the angel blades come as two, one in each hand, or joined into one ({twoSaid} / {oneSaid})");
        bubble.Fade();
        brain.DebugWield("w_hidden_blade", "wrist_stab");
        var hidden = await Watch();
        Check(hidden.Asleep && hidden.Awake, "the hidden blade comes out drawn in and springs out in her hand");
        bubble.Fade();
        brain.DebugWield("w_stretch_pole", "spear_thrust");
        var pole = await Watch();
        Check(pole.Stretched > 20f, $"the pole shoots out on the thrust ({pole.Stretched:0} art px)");
        bubble.Fade();
        var wasPointer = _pointer;
        _pointer = _win.Position + new Vector2I(2000, -600);
        brain.DebugWield("w_glow_dagger", "stab");
        var dark = await Watch();
        bubble.Fade();
        _pointer = _win.Position + _win.Size / 2;
        brain.DebugWield("w_glow_dagger", "stab");
        var lit = await Watch();
        _pointer = wasPointer;
        Check(dark.Asleep && !dark.Awake && lit.Awake, "the little elven blade lights up only while the pointer is near");
        await Delay(0.3);
        _body.WieldSpeed = 1;

        _body.DigStruck -= OnStrike;
        _body.DigSpeed = 1;
        _body.DigCooldown = 300;
        collection.Clear();
        brain.QueueFree();
        bubble.QueueFree();
        await Delay(0.3);
        _body.AbortWalk();
        _win.Position = new Vector2I(700, GroundY);
        _body.StartOnGround();
    }

    // the set of seven orbs: all of them in the collection = a wish, and the nods' own lines
    async Task TestWish()
    {
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        _body.AbortWalk();
        _win.Position = new Vector2I(900, GroundY);
        _body.StartOnGround();
        await Delay(0.2);

        var finds = Finds.Load();
        var collection = new Collection("user://collection_wish_selftest.json");
        collection.Clear();
        var state = new ContractState();
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => Screen);
        AddChild(bubble);
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { Finds = finds, Collection = collection };
        AddChild(brain);
        await Delay(0.1);

        Check(finds.WishSet.Count == 7 && finds.WishSet.All(id => finds.ById(id) != null && BodySprite.FindPicture(id) != null)
            && finds.Wishes.Select(w => w.Id).SequenceEqual(new[] { "hoard", "power", "weapon", "halo", "wings" }), "wish: seven orbs with pictures and five wishes");
        var ball = finds.ById("capture_ball")!;
        Check(ball.Admire!.Contains(finds.AdmireLine(ball, 1, () => 0f)) && ball.Toss!.Contains(finds.TossLine(ball, 1, () => 0f)), "wish: a find with lines of its own uses them");

        var asked = 0;
        brain.OpenWish = () => { asked++; return true; };
        foreach (var id in finds.WishSet.Take(6)) collection.Add(id);
        Check(!brain.AskWish() && brain.MakeWish("hoard") == null && finds.WishMissing(collection).Single().Id == finds.WishSet[6], "wish: six orbs call no dragon");
        collection.Add(finds.WishSet[6]);
        Check(brain.AskWish() && asked == 1 && finds.WishSet.All(id => collection.Count(id) == 1), "wish: seven call the dragon, and nothing is used up before a wish is chosen");

        void Orbs() { foreach (var id in finds.WishSet) collection.Add(id); }
        var hoard = brain.MakeWish("hoard");
        Check(hoard is { Count: 8 } && hoard.All(f => f.Rarity >= 3 && !f.Made && !f.Junk && collection.Count(f.Id) == 1)
            && finds.WishSet.All(id => collection.Count(id) == 0), "wish: a hoard of eight epic and legendary things, and the orbs are gone");
        Orbs();
        var level = brain.DigLevel;
        brain.MakeWish("power");
        Check(brain.DigLevel == level + 10, $"wish: ten digging levels ({level} to {brain.DigLevel})");
        Orbs();
        var weapon = brain.MakeWish("weapon");
        Check(weapon is { Count: 1 } && weapon[0].Made && weapon[0].Rarity == 4 && collection.Count(weapon[0].Id) == 1, "wish: a legendary weapon she had not made");
        Orbs();
        brain.MakeWish("halo");
        await Delay(0.2);
        Check(_sprite.HaloShowing && collection.PerkOn("halo") && new Collection("user://collection_wish_selftest.json").PerkOn("halo")
            && finds.OpenWishes(collection).All(w => w.Id != "halo"), "wish: a halo, worn, saved, and not offered twice");

        Orbs();
        brain.MakeWish("wings");
        await Delay(0.3);
        Check(_sprite.WingsShowing && new Collection("user://collection_wish_selftest.json").PerkOn("wings")
            && finds.OpenWishes(collection).All(w => w.Id != "wings"), "wish: wings, worn, saved, and not offered twice");
        brain.SetCosmetic("wings", false);
        Check(!_sprite.WingsShowing, "wish: the wings can be taken off");

        // a cosmetic craft: made in her cube when asked
        bubble.Fade();
        var drake = finds.CosmeticById("wings_drake")!;
        Check(finds.Cosmetics.Count(c => c.Slot != Finds.ClothesSlot && !GearArt.IsSlot(c.Slot)) == 6 && finds.Cosmetics.All(c => (Brain.CosmeticArt(c.Id) ?? _body.ItemPicture(c.Id)) != null
                && (c.Recipe?.Keys.All(k => finds.ById(k) != null) ?? c.How.Length > 0)),
            "cosmetics: each has a picture and either a recipe of real finds or how it is got");
        Check(brain.AskMake("wings_drake") != null && brain.AskMake("wings") != null && !_body.Digging, "cosmetics: not made without the things, and a wish's gift never");
        foreach (var (id, n) in drake.Recipe!) for (var i = 0; i < n + 1; i++) collection.Add(id);
        collection.SetSaved(drake.Id, true);
        Check(finds.Cubable(collection).All(f => !drake.Recipe.ContainsKey(f.Id)), "cosmetics: what she is saving does not go into the cube");
        Check(brain.AskMake(drake.Id) == null && _body.Cubing, "cosmetics: asked, she takes the cube out");
        await WaitUntil(() => brain.LastMade != null, 40);
        Check(brain.LastMade?.Id == drake.Id && collection.PerkOn(drake.Id) && !collection.IsSaved(drake.Id) && drake.Recipe.Keys.All(id => collection.Count(id) == 1),
            "cosmetics: she comes out wearing them, the things are gone but one of each");
        await WaitUntil(() => !_body.Digging, 40);
        Check(_sprite.WingsShowing && _sprite.WingSet == drake.Id && !collection.PerkOn("wings"), "cosmetics: one pair of wings at a time");
        brain.SetCosmetic("wings", true);
        Check(_sprite.WingSet == "wings" && !collection.PerkOn(drake.Id), "cosmetics: changing back takes the others off");
        brain.SetCosmetic("wings", false);
        var window = new WishWindow();
        AddChild(window);
        window.Chosen = brain.MakeWish;
        Orbs();
        window.Open(Screen, finds.OpenWishes(collection), finds.WishSet.Select(BodySprite.FindPicture).ToArray());
        Check(window.Choices.Keys.SequenceEqual(new[] { "hoard", "power", "weapon" }), "wish: the dragon's scroll offers the wishes still open");
        window.Pick("hoard");
        Check(window.Choices.Count == 0 && finds.WishSet.All(id => collection.Count(id) == 0), "wish: choosing on the scroll grants it");
        window.QueueFree();
        _sprite.SetHalo(false);

        brain.QueueFree();
        bubble.QueueFree();
        collection.Clear();
    }

    // props: she takes a kept find out of her pouch, holds it up and says something, and puts it back
    async Task TestProps()
    {
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        _body.AbortWalk();
        _win.Position = new Vector2I(900, GroundY);
        _body.StartOnGround();
        await Delay(0.2);

        var finds = Finds.Load();
        var ruby = finds.ById("ruby")!;
        Check(finds.AdmireLine(ruby, 1, () => 0.4f).Length > 0 && Enumerable.Range(0, 20).All(i => !finds.AdmireLine(ruby, 1, () => i / 20f).Contains('{'))
            && Enumerable.Range(0, 20).Any(i => finds.AdmireLine(ruby, 3, () => i / 20f).Contains('3')),
            $"her lines for a thing from the pouch load from data and name it ({finds.AdmireLine(ruby, 3, () => 0.4f)})");
        Check(ruby.Trivia.Select((fact, i) => finds.FactLine(ruby, i, () => 0f).EndsWith(fact)).All(ok => ok) && !finds.FactLine(ruby, 0, () => 0.3f).Contains('{')
            && finds.FactLine(finds.ById("boot")!, 0, () => 0f) == "" && finds.ById("flint")!.Trivia.Length >= 2 && finds.ById("clay")!.Trivia.Length >= 2,
            $"looking at a kept thing she can tell its facts in turn ({finds.FactLine(ruby, 1, () => 0f)})");
        var collection = new Collection("user://collection_selftest.json");
        collection.Clear();
        var state = new ContractState();                   // not signed: this needs no contract either
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => Screen);
        AddChild(bubble);
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { Finds = finds, Collection = collection, ThrowChance = 0 };
        AddChild(brain);
        await Delay(0.1);
        _body.PropSpeed = 2;
        var rig = _sprite.Rig!;

        Check(brain.DebugProp().Contains("empty") && !_body.Propping, "an empty collection: she has nothing to take out");
        _body.PropChance = 1;
        _body.PropCooldown = 0;
        _body.DebugWander();
        Check(!_body.Propping, "nor does her roaming try");
        _body.AbortWalk();
        _body.PropChance = 0;
        await Delay(0.2);

        collection.Add("ruby");
        collection.Add("ruby");
        var answer = brain.DebugProp();
        Check(_body.Propping && !_body.CanAct, $"with a ruby kept she starts ({answer})");
        var smallest = 9f;
        await WaitUntil(() =>
        {
            if (rig.PouchHold == "thing") smallest = Math.Min(smallest, rig.PouchItemScale);
            return _body.PropHeldUp;
        }, 10);
        Check(_body.PropHeldUp && rig.PouchMode && rig.PouchHold == "thing" && rig.PouchItemScale > 0.99f && smallest < 0.6f && _sprite.Current.StartsWith("shootbody"),
            $"side view, the thing comes out small and ends full size on her hand (smallest {smallest:0.00}, {_sprite.Current})");
        Check(bubble.Showing && brain.LastProp?.Id == "ruby" && bubble.Text == brain.LastPropLine && bubble.Text.Length > 0 && !bubble.Text.Contains('{'),
            $"she says something about it ({bubble.Text})");
        await WaitUntil(() => !_body.Propping, 20);
        Check(!_body.Propping && !_body.Pouching && !rig.PouchMode && rig.PouchHold == "" && _sprite.Current == "idle" && _body.CanAct,
            $"it goes back in and she faces the front again ({_sprite.Current})");
        Check(collection.Count("ruby") == 2, "looking at it changes nothing in her collection");
        bubble.Fade();
        await Delay(0.3);

        // she throws it: it flies in its own window, bounces, lies still, and she walks over and pockets it
        Check(Enumerable.Range(0, 20).All(i => finds.TossLine(ruby, 2, () => i / 20f) is { Length: > 0 } t && !t.Contains('{')
            && finds.FetchedLine(ruby, 2, () => i / 20f) is { Length: > 0 } f && !f.Contains('{')), "her lines for throwing and fetching load from data");
        _body.ThrowWatchSeconds = 0.2;
        var startX = _win.Position.X;
        brain.DebugProp("ruby", true);
        await WaitUntil(() => _body.PropFlight is { Flying: true }, 15);
        var flight = _body.PropFlight;
        Check(flight is { Active: true, Flying: true } && _body.Propping && !_body.CanAct, "after the look she throws it: it flies in a window of its own");
        var tossLine = brain.LastPropLine;             // (said at once, or as soon as her line about the thing has been read)
        Check(tossLine.Length > 0 && (bubble.HasWaiting || bubble.Showing && bubble.Text == tossLine), $"she says something as it goes ({tossLine})");
        float highest = 1e9f, lowest = -1e9f;
        var inside = true;
        await WaitUntil(() =>
        {
            if (flight!.Flying)
            {
                highest = Math.Min(highest, flight.Thing.Y);
                lowest = Math.Max(lowest, flight.Thing.Y);
                inside &= new Rect2((Vector2)flight.Position, (Vector2)flight.Size).HasPoint(flight.Thing) && ((Rect2)(Rect2I)Screen).HasPoint(flight.Thing);
            }
            return flight.Resting;
        }, 15);
        var rest = flight!.Thing;
        Check(flight.Resting && flight.Bounces >= 2 && inside && highest < _win.Position.Y + BodySprite.FeetY - BodySprite.Headroom * 0.6f && lowest <= Screen.End.Y,
            $"it rises above her head, bounces ({flight.Bounces}) and comes to rest on the ground, always inside its window and the screen");
        Check(Math.Abs(rest.X - (startX + BodySprite.WindowSize.X / 2f)) > 80 && rest.Y > Screen.End.Y - 60, $"some way off, on the ground ({rest.X - startX - BodySprite.WindowSize.X / 2f:0} px away)");
        await WaitUntil(() => !_body.Propping, 30);
        Check(!_body.Propping && !flight.Active && _body.CanAct && _sprite.Current == "idle" && !rig.PouchMode
            && Math.Abs(_win.Position.X + BodySprite.WindowSize.X / 2f - rest.X) < 40 && _body.State == BodyController.BodyState.Ground,
            $"she walks over to it and it goes back into her pouch ({_win.Position.X + BodySprite.WindowSize.X / 2f - rest.X:0} px from where it lay)");
        await WaitUntil(() => bubble.Text == brain.LastPropLine, 10);
        Check(bubble.Text == brain.LastPropLine && bubble.Text != tossLine && collection.Count("ruby") == 2, $"with a word about it, and the collection as it was ({bubble.Text})");
        bubble.Fade();
        await Delay(0.3);

        // on a window she never throws; picked up in mid-flight, the thing is simply back in her pouch
        brain.DebugProp("ruby", true);
        await WaitUntil(() => _body.PropFlight is { Flying: true }, 15);
        _body.BeginCarry();
        Check(!_body.Propping && !flight.Active && !flight.Flying && _body.State == BodyController.BodyState.Carried, "picked up while it is in the air: the throw is forgotten");
        _body.EndCarry();
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground && _sprite.Current == "idle", 10);
        bubble.Fade();
        await Delay(0.3);

        // picked up while it is out
        brain.DebugProp("emerald");
        await WaitUntil(() => _body.PropHeldUp, 10);
        _body.BeginCarry();
        Check(!_body.Propping && !_body.PropHeldUp && !rig.PouchMode && _body.State == BodyController.BodyState.Carried, $"picked up while she holds it: it is put away at once (is {_body.State})");
        _body.EndCarry();
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground && _sprite.Current == "idle", 10);

        // her roaming starts it by chance, with a pause between looks
        bubble.Fade();
        await Delay(0.3);
        _body.AbortWalk();
        _body.PropChance = 1;
        _body.PropCooldown = 0;
        _body.DebugWander();
        Check(_body.Propping, "roaming: when the dice say so she takes something out on her own");
        await WaitUntil(() => !_body.Propping, 20);
        bubble.Fade();
        _body.PropCooldown = 240;
        _body.DebugWander();
        Check(!_body.Propping, "but not again for a while");
        _body.AbortWalk();
        _body.PropChance = 0;

        // the dice: listed under tools, next to each other, and the inventory can ask her to roll the one picked
        var inventory = new CharacterWindow(finds, collection) { Her = brain };
        AddChild(inventory);
        collection.Add("die_d20");
        inventory.Open(Screen);
        inventory.ShowTab("tool");
        var shelf = inventory.Slots.Select(s => s.Id).ToList();
        Check(string.Join(",", shelf.TakeLast(7)) == "die_d4,die_d6,die_d8,die_d10,die_d12,die_d20,die_d100" && finds.ById("die_d20")!.Category == "keepsake",
            $"the dice stand together among the tools, and are still dug up as keepsakes ({string.Join(", ", shelf)})");
        inventory.Select("die_d6");
        var none = inventory.RollShown;
        inventory.Select("frying_pan");
        Check(!none && !inventory.RollShown, "no 'Roll it' for a die she has not got, nor for the pan");
        inventory.Select("die_d20");
        Check(inventory.RollShown && inventory.RollText == "" && brain.AskRoll("die_d6") != null, "a die she has can be rolled");
        _body.BeginCarry();
        inventory.RollButton.EmitSignal(BaseButton.SignalName.Pressed);
        Check(!_body.Propping && inventory.RollText.Contains("ground"), $"held up in the air she says why not ({inventory.RollText})");
        _body.EndCarry();
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground && _sprite.Current == "idle", 10);
        bubble.Fade();
        var rolls = brain.Rolls;
        inventory.RollButton.EmitSignal(BaseButton.SignalName.Pressed);
        Check(_body.Propping && inventory.RollText.Contains("rolling"), $"on the ground she takes it out ({inventory.RollText})");
        await WaitUntil(() => brain.Rolls > rolls, 30);
        await Delay(0.4);
        Check(brain.LastDie?.Id == "die_d20" && brain.LastRoll is >= 1 and <= 20 && inventory.RollText == $"last roll: {brain.LastRoll}",
            $"it lands, and the number stands in the inventory too ({inventory.RollText})");
        await WaitUntil(() => !_body.Propping, 30);
        inventory.Close();
        inventory.QueueFree();
        bubble.Fade();

        _body.PropSpeed = 1;
        _body.ThrowWatchSeconds = 0.5;
        collection.Clear();
        brain.QueueFree();
        bubble.QueueFree();
        await Delay(0.3);
        _body.AbortWalk();
        _win.Position = new Vector2I(700, GroundY);
        _body.StartOnGround();
    }

    // tumble: thrown by a fast release, she turns, bounces, settles and stands up; the crystal sucks her in and lets her out
    async Task TestTumble()
    {
        _body.Screens = () => new[] { Screen };
        _body.WanderEnabled = false;
        _win.Position = new Vector2I(700, GroundY);
        _body.StartOnGround();
        await Delay(0.2);
        Check(BodySprite.TumbleHull.Length >= 3 && BodySprite.TumbleRadius > 20 && BodySprite.TumbleRadius < Math.Min(BodySprite.WindowSize.X, BodySprite.WindowSize.Y) / 2f - 4f,
            $"the window is big enough for her turning (radius {BodySprite.TumbleRadius:0} in a window {BodySprite.WindowSize})");

        // let go while the pointer moves fast
        _win.Position = new Vector2I(200, 250);
        _pointer = _win.Position + new Vector2I(100, 150);
        Button(true);
        await Delay(0.5);
        for (var i = 0; i < 24; i++)
        {
            MovePointer(_pointer + new Vector2I(50, -5));
            await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame);
        }
        Button(false);
        Check(_body.Tumbling && _body.State == BodyController.BodyState.Falling, $"released while moving fast: she is thrown and tumbles (tumbling {_body.Tumbling}, {_body.State})");
        var startX = _win.Position.X;
        var furthest = startX;
        var turned = 0f;
        var highest = _win.Position.Y;
        var bounced = false;
        var lastY = _win.Position.Y;
        var wasDown = false;
        var span = 0;
        var spriteStill = false;
        while (_body.Tumbling && span++ < 400)
        {
            await Delay(0.03);
            turned = Math.Max(turned, Math.Abs(_body.TumbleAngle));
            furthest = Math.Max(furthest, _win.Position.X);
            if (_win.Position.Y < lastY - 3 && wasDown) bounced = true;
            wasDown = _win.Position.Y > lastY;
            lastY = _win.Position.Y;
            if (_body.Tumbling && !_sprite.Tumbling) { spriteStill = true; break; }
        }
        Check(!spriteStill, "the sprite turns while she tumbles");
        Check(turned > 1.0f, $"she turned about her centre while thrown (up to {turned:0.0} rad)");
        Check(bounced, "she bounced off the ground");
        Check(furthest > startX + 100, $"she was thrown to the right (window x {startX} -> up to {furthest})");
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground && !_sprite.Tumbling, 8);
        Check(_body.State == BodyController.BodyState.Ground && !_sprite.Tumbling && !_body.Tumbling && _win.Position.Y == GroundY,
            $"she came to rest and stood up on the ground (state {_body.State}, window y {_win.Position.Y}, expected {GroundY})");
        Check(Math.Abs(_body.TumbleAngle) < 0.01f && _sprite.Current == "idle", $"upright again ({_body.TumbleAngle:0.00} rad, {_sprite.Current})");

        // thrown over a window: she lands on its top edge and stands on it
        var w = _desk.Open(new DesktopRect(800, 700, 600, 300));
        _win.Position = new Vector2I(950, 200);
        _body.StartOnGround();
        Check(_body.StartTumble(new Vector2(0, 100), 3f), "she is thrown straight down over a window");
        await WaitUntil(() => !_body.Tumbling && _body.State != BodyController.BodyState.Falling, 8);
        Check(_body.State == BodyController.BodyState.Perched && _body.Perch == w && _win.Position.Y == 700 - BodySprite.FeetY,
            $"she tumbled onto the window's top edge and stands on it (state {_body.State}, window y {_win.Position.Y}, expected {700 - BodySprite.FeetY})");
        _desk.Close(w);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 5);

        // a window hidden behind a bigger one in front is not in her way: she lands on the front one
        var back = _desk.Open(new DesktopRect(800, 700, 600, 300));
        var front = _desk.Open(new DesktopRect(700, 500, 800, 600));
        _desk.Focus(front);
        await Delay(0.2);
        _win.Position = new Vector2I(950, 100);
        _body.StartOnGround();
        _body.StartTumble(new Vector2(0, 100), 3f);
        await WaitUntil(() => !_body.Tumbling && _body.State != BodyController.BodyState.Falling, 8);
        Check(_body.Perch == front, $"she lands on the window in front, not the one hidden behind it (perch {_body.Perch.Value}, front {front.Value}, back {back.Value})");
        _desk.Close(front); _desk.Close(back);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 5);

        // picked up while she tumbles: the tumble ends, she hangs on as usual
        _win.Position = new Vector2I(700, 300);
        _body.StartTumble(new Vector2(300, -500), 8f);
        await Delay(0.2);
        _pointer = _win.Position + new Vector2I(100, 150);
        Button(true);
        Check(!_body.Tumbling && _body.State == BodyController.BodyState.Carried, "picked up in mid-tumble: she hangs on again");
        await Delay(0.5);
        Button(false);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 5);
        Check(_body.State == BodyController.BodyState.Ground && _win.Position.Y == GroundY, "and lands on the ground after she is put down");
    }

    async Task TestCrystal()
    {
        _body.Screens = () => new[] { Screen };
        _body.WanderEnabled = false;
        _win.Position = new Vector2I(500, GroundY);
        _body.StartOnGround();
        await Delay(0.2);
        var transit = new CrystalTransit(_win, 0, _desk, _body, _sprite, () => Screen, () => CrystalTint.Fallback) { Speed = 2f };
        AddChild(transit);

        // the tray's Quit asks for the crystal
        var asked = false;
        _tray.QuitVia = _ => asked = true;
        _tray.RequestQuit();
        _tray.QuitVia = null;
        Check(asked, "the tray's Quit goes through the crystal when there is one");

        // sucked in
        var quit = false;
        transit.SuckIn(() => quit = true);
        Check(transit.Busy && transit.Crystal != null, "a crystal opens for her");
        await WaitUntil(() => _body.Tumbling, 8);
        Check(_body.Tumbling, "she tumbles toward the crystal");
        Check(!_body.Grab() && _body.Tumbling && _body.InScene, "and cannot be picked up on the way (a scene)");
        _body.LetGo();
        var crystalAt = transit.Crystal!.CentrePoint;
        var smallest = 1f;
        var glow = 0f;
        var closest = float.MaxValue;
        var span = 0;
        while (!quit && span++ < 600)
        {
            await Delay(0.03);
            if (_sprite.Tumbling)
            {
                smallest = Math.Min(smallest, _sprite.TumbleScale);
                glow = Math.Max(glow, _sprite.TumbleGlow);
                var c = (Vector2)_win.Position + new Vector2(_win.Size.X / 2f, _win.Size.Y / 2f);
                closest = Math.Min(closest, c.DistanceTo(crystalAt));
            }
        }
        Check(smallest < 0.3f && glow > 0.8f, $"near the crystal she shrinks ({smallest:0.00}) and whitens ({glow:0.00})");
        Check(closest < 90f, $"she reached the crystal ({closest:0} px away)");
        Check(quit && _body.Asleep && !_desk.OverlayVisible && !transit.Busy && transit.Crystal == null && !_sprite.Tumbling,
            $"the crystal closed on her and then it was done (done {quit}, asleep {_body.Asleep}, visible {_desk.OverlayVisible}, busy {transit.Busy})");

        Check(!_body.InScene, "the scene is over with it");

        // out again
        var popped = false;
        transit.PopOut(() => popped = true);
        Check(_body.Asleep && !_desk.OverlayVisible, "while the crystal opens she is not on the screen");
        await WaitUntil(() => _body.Tumbling, 8);
        Check(_body.Tumbling && _desk.OverlayVisible && !_body.Asleep, "she shoots out of it");
        var first = _sprite.TumbleScale;
        var firstGlow = _sprite.TumbleGlow;
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground && !_body.Tumbling && !transit.Busy, 12);
        Check(first < 0.6f && firstGlow > 0.4f, $"she starts as a small white speck ({first:0.00}, glow {firstGlow:0.00})");
        Check(popped && !transit.Busy && transit.Crystal == null, "the crystal closed again behind her");
        Check(_body.State is BodyController.BodyState.Ground or BodyController.BodyState.Perched && !_sprite.Tumbling && _sprite.TumbleScale == 1f && (_body.State != BodyController.BodyState.Ground || _win.Position.Y == GroundY),
            $"she landed, got up and stands (on the ground or a window) at full size (state {_body.State}, y {_win.Position.Y})");
        transit.QueueFree();
        _body.WanderEnabled = false;
    }

    async Task TestContract()
    {
        var text = ContractText.Load();
        Check(text.Clauses.Count >= 8 && text.Clauses.Exists(c => c.Kind == "required") && text.Clauses.Exists(c => c.Kind == "choice"),
            $"the contract has its clauses ({text.Clauses.Count}), a required one and a choice");
        var path = "user://contract_selftest.json";
        var state = ContractState.LoadOrNew(text, path);
        Check(!state.Signed && !state.Allows("windows") && state.Choices["mischief"] == "cheeky", "a new contract: nothing optional is on, mischief starts at cheeky");
        state.Ticks["windows"] = true;
        state.Choices["mischief"] = "gremlin";
        state.Strokes.Add(new List<Vector2> { new(0.1f, 0.5f), new(0.4f, 0.3f), new(0.8f, 0.6f) });
        state.Signed = true;
        state.Save(path);
        var back = ContractState.LoadOrNew(text, path);
        Check(back.Signed && back.Allows("windows") && back.Choices["mischief"] == "gremlin" && back.Strokes.Count == 1 && back.Strokes[0].Count == 3
            && back.Strokes[0][2].DistanceTo(new Vector2(0.8f, 0.6f)) < 0.001f, "ticks, choice and signature survive saving and loading");
        state.Fields["town"] = "Oslo";
        state.Save(path);
        Check(ContractState.LoadOrNew(text, path).Field("town") == "Oslo", "the town survives saving and loading");

        // the naming clause: her word for the user (a written line) and for other people (a drop-down)
        var named = ContractState.LoadOrNew(text, "user://contract_names_selftest.json");
        var names = new Names(text, () => named);
        Check(names.You == "big one" && names.Other == "big one" && names.Others == "big ones" && names.YouIsDefault,
            $"names: nothing chosen, she says 'big one' and 'big ones' ({names.You} / {names.Others})");
        Check(names.Fill("{The_You} signs, says {the_You}. hey, {you}! {You}. one {other}, two {others}. {Others}!") == "The Big One signs, says the Big One. hey, big one! Big one. one other big one, two other big ones. Other big ones!",
            $"names: the tokens are filled in, the scroll's form with 'the' and capitals ({names.Fill("{The_You} / {the_You}")})");
        Check(names.Fill("{plain_other}/{plain_others}") == "big one/big ones", "names: the plain tokens never get 'other' in front");
        Check(names.SameWord, "names: by default the user and everybody else share a word (she remarks on it only when it is chosen)");
        named.Fields["you"] = "  ember {x}\n the   great ";
        named.Choices["others"] = "lord";
        Check(names.You == "ember x the great" && names.Fill("{The_You} signs. hi {you}. {others}!") == "Ember X The Great signs. hi ember x the great. lords!" && !names.SameWord && !names.YouIsDefault,
            $"names: a written name is tidied, gets no 'the', and the drop-down changes the others ({names.Fill("{The_You} / {others}")})");
        named.Fields["you"] = new string('a', 80);
        Check(names.You.Length == 24, $"names: an over-long name is cut ({names.You.Length})");
        named.Fields["you"] = "Hoard-Keeper";
        Check(names.Fill("{the_You}") == "the Hoard-Keeper", $"names: an offered word keeps its 'the' however it is capitalised ({names.Fill("{the_You}")})");
        named.Fields["you"] = "Mira";
        named.Save("user://contract_names_selftest.json");
        var namedBack = ContractState.LoadOrNew(text, "user://contract_names_selftest.json");
        Check(namedBack.Field("you") == "Mira" && namedBack.Choices["others"] == "lord", "names: both survive saving and loading");
        namedBack.Choices["others"] = "no such word";
        namedBack.Save("user://contract_names_selftest.json");
        Check(ContractState.LoadOrNew(text, "user://contract_names_selftest.json").Choices["others"] == "big", "names: an unknown saved word for the others falls back to the default");
        DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath("user://contract_names_selftest.json"));
        DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(path));

        var win = new ContractWindow(text, path, 1080);
        AddChild(win);
        var signed = false;
        var changed = "";
        win.SignedEvent += () => signed = true;
        win.ClauseChanged += id => changed = id;
        win.Open(Screen);
        await Delay(0.3);
        win.SetTick("games", true);
        win.SetChoice("mischief", "angelic");
        Check(changed == "mischief" && win.State.Allows("games") && win.State.Choices["mischief"] == "angelic", "the scroll records ticks and the mischief choice");
        var fieldDone = "";
        win.FieldChanged += id => fieldDone = id;
        win.SetTick("weather", true);
        win.SetField("town", "Bergen");
        Check(fieldDone == "town" && win.State.Field("town") == "Bergen" && ContractState.LoadOrNew(text, path).Field("town") == "Bergen", "the town written on the scroll is saved");
        var townLine = win.FindChildren("*", "LineEdit", true, false).OfType<LineEdit>().First(e => e.PlaceholderText == "a town is best, not a doorbell");
        win.SetFieldAuto("weather", false);
        Check(townLine.Editable && townLine.MouseFilter == Control.MouseFilterEnum.Stop && !win.State.Allows("town_auto"), "the town left to her unticked: the line can be written on");
        win.SetFieldAuto("weather", true);
        Check(!townLine.Editable && townLine.MouseFilter == Control.MouseFilterEnum.Ignore && win.State.Allows("town_auto") && changed == "town_auto"
            && ContractState.LoadOrNew(text, path).Allows("town_auto"), "the town left to her ticked: the line greys out, cannot be used, and the choice is saved");
        win.SetTick("weather", false);
        win.SetFieldAuto("weather", false);
        Check(!townLine.Editable, "the weather clause unticked: the line stays shut whatever the box says");
        win.SetTick("weather", true);
        Check(townLine.Editable, "the weather clause ticked again with the box off: the line opens");
        win.SetFieldAuto("weather", true);
        win.SetTick("weather", true);
        bool FoundSays(string part) => win.FindChildren("*", "Label", true, false).Any(n => n is Label { Visible: true } l && l.Text.Contains(part));
        win.ShowPlace("weather", new PlaceStatus(PlaceState.Found, "Autoville"));
        Check(!win.State.Signed && FoundSays("once the scroll is sealed"), "before sealing: the scroll says when the town will be looked for");
        win.SetFieldAuto("weather", false);
        Check(!FoundSays("Found: Autoville"), "the box unticked: the found town is hidden");
        win.SetFieldAuto("weather", true);
        bool Written(string part) => win.FindChildren("*", "Label", true, false).Any(n => n is Label l && l.Text.Contains(part));
        Check(Written("The Big One signs below") && Written("(\"the Big One\")"), "the scroll's own text starts with her default word for the user");
        win.SetField("you", "Mira");
        Check(fieldDone == "you" && win.Names.You == "Mira" && ContractState.LoadOrNew(text, path).Field("you") == "Mira", "a name written on the scroll is saved");
        Check(Written("Mira signs below") && Written("(\"Mira\")") && !Written("Big One"), "... and the scroll's text follows it");
        win.SetSelect("others", "master");
        Check(changed == "others" && win.Names.Others == "masters" && ContractState.LoadOrNew(text, path).Choices["others"] == "master", "the drop-down's word for other people is saved");
        win.Sign();
        Check(!signed, "she cannot sign an empty signature line");
        win.Pad.SetStrokes(new[] { new List<Vector2> { new(0.1f, 0.6f), new(0.3f, 0.3f), new(0.6f, 0.7f) } });
        win.Sign();
        Check(signed && win.State.Signed && win.Pad.Locked && ContractState.LoadOrNew(text, path).Signed, "signing seals the contract, locks the pad and saves it");
        win.Revise();
        Check(!win.State.Signed && !win.Pad.Locked && win.Pad.Strokes.Count == 0 && !ContractState.LoadOrNew(text, path).Signed && win.State.Allows("games") == text.Clauses.Find(c => c.Id == "games")!.Default,
            "revising tears up the signature, unlocks the pad and resets the choices");
        Check(win.State.Field("town") == "", "revising also wipes the town");
        Check(win.Names.You == "big one" && win.Names.Others == "big ones" && Written("The Big One signs below"), $"... and the names ({win.Names.You} / {win.Names.Others})");
        win.SetTick("windows", true);
        win.SetChoice("mischief", "gremlin");
        win.Pad.SetStrokes(new[] { new List<Vector2> { new(0.1f, 0.6f), new(0.3f, 0.3f) } });
        win.Close();
        await Delay(0.8);
        Check(!win.State.Allows("windows") && win.State.Choices["mischief"] == "cheeky" && win.Pad.Strokes.Count == 0 && !ContractState.LoadOrNew(text, path).Allows("windows"),
            "closing without signing resets the boxes, the choice and the signature line");
        // the debug menu's "clear the contract": everything blank, signed or not, and the saved file gone
        var cleared = false;
        win.Cleared += () => cleared = true;
        win.SetTick("weather", true);
        win.SetField("town", "Bergen");
        win.Pad.SetStrokes(new[] { new List<Vector2> { new(0.1f, 0.6f), new(0.3f, 0.3f), new(0.6f, 0.7f) } });
        win.Sign();
        Check(win.State.Signed && ContractState.Exists(path), "(a signed contract with a town, saved)");
        win.ClearAll();
        Check(cleared && !win.State.Signed && !win.State.Allows("weather") && win.State.Field("town") == "" && win.Pad.Strokes.Count == 0 && !win.Pad.Locked && !ContractState.Exists(path),
            "clearing wipes the signature, the boxes and the town and deletes the saved file");
        win.QueueFree();
        DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(path));
    }

    // 7: the tray menu: stay put, hide (off), show again
    async Task TestTray()
    {
        void Click(int item) => _tray.Menu.EmitSignal(PopupMenu.SignalName.IdPressed, item);
        int Index(int item) => _tray.Menu.GetItemIndex(item);

        // stay put: she is on the ground with wandering on, and must not walk any more
        _body.WanderPause = (0.1, 0.2);
        _tray.WanderWhenFree = true;
        _tray.SetStayPut(false);
        Click(AppTray.StayItem);
        Check(_tray.StayPut && _tray.Menu.IsItemChecked(Index(AppTray.StayItem)), "menu 'Stay put' is ticked");
        await WaitUntil(() => _sprite.Current == "idle", 20);
        var x = _win.Position.X;
        await Delay(1.5);
        Check(_sprite.Current == "idle" && _win.Position.X == x, $"staying put: she does not wander ({_sprite.Current}, moved {_win.Position.X - x})");
        var w = _desk.Open(new DesktopRect(500, 600, 600, 300));
        _desk.Focus(w);
        await WaitUntil(() => _body.State == BodyController.BodyState.Perched, 4);
        Check(_body.State == BodyController.BodyState.Perched, "staying put: she still hops onto the window in front");
        Click(AppTray.StayItem);
        Check(!_tray.StayPut && !_tray.Menu.IsItemChecked(Index(AppTray.StayItem)), "menu 'Stay put' is unticked again");
        await WaitUntil(IsWalking, 6);
        Check(IsWalking(), $"she wanders again ({_sprite.Current})");

        // hide: the window goes, nothing runs, desktop events are ignored
        Click(AppTray.HideItem);
        Check(_tray.Hidden && !_desk.OverlayVisible, $"menu 'Hide Lily': the window is hidden (visible: {_desk.OverlayVisible})");
        Check(_tray.Menu.GetItemText(Index(AppTray.HideItem)) == "Show Lily", "the menu now offers 'Show Lily'");
        var pos = _win.Position;
        var blinks = BodySprite.BlinkCount;
        _desk.Move(w, new DesktopRect(900, 400, 600, 300));
        var other = _desk.Open(new DesktopRect(100, 300, 500, 300));
        _desk.Focus(other);
        await Delay(2.5);
        Check(_win.Position == pos, $"hidden: she ignores the desktop and does not move ({_win.Position} vs {pos})");
        Check(!_sprite.Animating && BodySprite.BlinkCount == blinks, "hidden: no animation and no blinking");

        // show: she comes back and stands on the ground (visiting windows is opt-in and left to chance)
        Click(AppTray.HideItem);
        Check(!_tray.Hidden && _desk.OverlayVisible && _sprite.Animating, "menu 'Show Lily': she is back and animating");
        await Delay(0.3);
        Check(_body.State == BodyController.BodyState.Ground && _win.Position.Y == GroundY, $"shown again: she stands on the ground (state {_body.State}, window y {_win.Position.Y})");
        _tray.SetStayPut(true);
        _desk.Close(w);
        _desk.Close(other);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 4);
    }

    // 6: left alone, she blinks
    async Task TestBlink()
    {
        var before = BodySprite.BlinkCount;
        await WaitUntil(() => BodySprite.BlinkCount > before, 9);
        Check(BodySprite.BlinkCount > before, $"she blinked while standing ({BodySprite.BlinkCount} lid closes so far)");
    }
}
