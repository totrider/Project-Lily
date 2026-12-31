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
    // what her shields do outside a fight: over her head, in the way of a boomerang and of the birds, and under her feet
    async Task TestShieldExtras()
    {
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        const string havePath = "user://shieldextras_selftest_collection.json", pantryPath = "user://shieldextras_selftest_pantry.json";
        foreach (var path in new[] { havePath, pantryPath })
            if (FileAccess.FileExists(path)) DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(path));
        var have = new Collection(havePath);
        var pantry = new Pantry(pantryPath);
        var state = new ContractState { Signed = true };
        state.Choices["mischief"] = "cheeky";
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => Screen);
        AddChild(bubble);
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { Collection = have, Pantry = pantry, UrgeScale = 0, RemarkChance = 0 };
        AddChild(brain);
        var trap = new TrapWindow();
        AddChild(trap);
        trap.Open(Screen.Position);
        brain.StartTraps(trap);
        var bird = new CritterWindow();
        AddChild(bird);
        bird.Open(Screen.Position);
        brain.StartThief(bird);
        var gull = new CritterWindow();
        AddChild(gull);
        gull.Open(Screen.Position);
        brain.StartFood(gull);

        async Task Reset(int x = 900)
        {
            await WaitUntil(() => bird.Now == CritterWindow.Doing.Away && gull.Now == CritterWindow.Doing.Away && _body.State == BodyController.BodyState.Ground && !_body.Covering, 20);
            _body.AbortWalk();
            _win.Position = new Vector2I(x, GroundY);
            _body.StartOnGround();
            bubble.Fade();
            await Delay(0.3);
        }
        bool Inside() => new Rect2(Vector2.Zero, BodySprite.WindowSize).Encloses(_sprite.CoverBox);

        var shields = brain.Finds.All.Where(f => _body.IsShield(f.Id)).Select(f => f.Id).ToList();
        Check(shields.Count == 12 && shields.All(id => BodySprite.Part($"wieldpart_flat{id[1..]}_00.png") != null), $"every shield has a picture lying flat ({shields.Count})");

        // every shield fits in her window, over her head and beside her
        await Reset();
        var cut = "";
        foreach (var id in shields)
        {
            if (!_body.CoverOver(id, 5)) cut += $" {id} not held";
            await Delay(0.3);
            if (!_body.Covering || !_sprite.CoverShowing || !Inside() || _body.CanAct || _sprite.Current is not ("present" or "present_start")) cut += $" {id} over";
            if (!_body.CoverBeside(id, 1, 60, 5)) cut += $" {id} not beside";
            await Delay(0.3);
            if (!Inside()) cut += $" {id} beside";
        }
        _body.AbortWalk();
        Check(cut == "", $"each is held up with both hands and none of it is cut off ({cut})");
        _body.BeginCarry();
        Check(!_body.Covering && !_sprite.CoverShowing, "a grab takes it down at once");
        _body.EndCarry();
        await Reset();

        // her own trap: without a shield she is caught, with one she is not
        have.Clear();
        Brain.ShieldLuck = 100;
        var rect = new DesktopRect(Screen.Position.X + 300, Screen.End.Y - 400, 700, 300);
        var window = _desk.Open(rect);
        async Task Rig(string kind)
        {
            await Reset();
            _win.Position = new Vector2I(rect.X + 200, GroundY);
            _body.PerchOn(window, false);
            await Delay(0.3);
            brain.DebugTrap(kind);
            await WaitUntil(() => brain.TrapArmed && _body.State == BodyController.BodyState.Perched, 15);
            await WaitUntil(() => _body.State == BodyController.BodyState.Ground || _body.CanAct, 10);
            if (_body.State != BodyController.BodyState.Perched) { _body.AbortWalk(); _win.Position = new Vector2I(rect.X + 200, GroundY); _body.PerchOn(window, false); await Delay(0.2); }
        }
        await Rig("bucket");
        rect = rect with { X = rect.X + 60 };
        _desk.Move(window, rect);
        await Delay(0.05);
        Check(brain.LastTrapCaughtHer == true && _body.Tumbling && !_body.Covering, $"no shield: her bucket lands on her ({brain.LastTrapCaughtHer})");
        have.Add("w_steel_shield");
        await Delay(1.5);
        await Rig("balloon");
        var hits = _body.CoverHits;
        rect = rect with { X = rect.X + 60 };
        _desk.Move(window, rect);
        await Delay(0.05);
        Check(brain.LastTrapCaughtHer == false && _body.Covering && !_body.Tumbling && brain.LastShieldEvent == "cover", $"with one her balloon lands on it ({brain.LastTrapCaughtHer}, {brain.LastShieldEvent})");
        await WaitUntil(() => _body.CoverHits > hits, 5);
        await WaitUntil(() => bubble.Text == brain.LastShieldLine, 5);
        Check(_body.CoverHits == hits + 1 && bubble.Text == brain.LastShieldLine && !bubble.Text.Contains('{'), $"and she is smug about it (\"{bubble.Text}\")");
        await WaitUntil(() => !_body.Covering, 10);
        Check(_body.State == BodyController.BodyState.Perched && !_sprite.CoverShowing && _sprite.Current == "idle" && _body.CanAct, $"then it is away and she stands where she stood ({_body.State}, {_sprite.Current})");
        _desk.Close(window);
        await Delay(0.8);
        await Reset();
        hits = _body.CoverHits;
        var said = brain.DebugShieldUse("cover");
        await WaitUntil(() => _body.CoverHits > hits, 5);
        Check(_body.CoverHits > hits, $"debug: a pie onto it ({said})");

        // the magpie flies into it
        await WaitUntil(() => !_body.Covering, 10);
        await Reset();
        have.Add("ruby"); have.Add("ruby");
        var count = have.Total;
        said = brain.DebugThief();
        await WaitUntil(() => brain.LastThief == "blocked", 15);
        var beside = _body.Covering && Inside();
        await WaitUntil(() => bird.Now == CritterWindow.Doing.Leaving, 5);
        Check(brain.LastThief == "blocked" && beside && have.Total == count && brain.ThiefLoot == null && bird.Now == CritterWindow.Doing.Leaving, $"the magpie meets the shield and goes away with nothing ({said}; {brain.LastThief}, {bird.Now})");

        // the gull: once its patience is out
        await Reset();
        said = brain.DebugShieldUse("gull");
        await WaitUntil(() => brain.LastGull == "blocked", 40);
        Check(brain.LastGull == "blocked" && _body.Covering && _sprite.CoverShowing && Inside(), $"the gull goes for the fries and meets the shield ({said}; {brain.LastGull})");
        await WaitUntil(() => _body.IdleOnGround, 30);
        Check(pantry.Count("fries") == 1 && have.Count("grey_feather") == 0, $"the fries are hers; the feather is only for whoever clicks ({pantry.Count("fries")})");

        // the boomerang that comes home to her
        await Reset(700);
        _pointer = new Vector2I(1500, 500);
        _desk.MoveCursor(1500, 500);
        await Delay(0.2);
        brain.FarShotChance = 0;
        hits = _body.CoverHits;
        said = brain.DebugShieldUse("return");
        await WaitUntil(() => brain.LastArrowEvent == "blocked", 40);
        Check(brain.LastArrowEvent == "blocked" && _body.CoverHits > hits && _desk.Cursor == (1500, 500), $"her boomerang comes home and clangs off the shield ({said}; {brain.LastArrowEvent})");
        await WaitUntil(() => _body.IdleOnGround && brain.ArrowsFlying == 0, 20);

        // thrown hard: she lands on it and slides
        await Reset(300);
        var ends = 0;
        void Ended() => ends++;
        _body.TumbleEnded += Ended;
        var from = _body.CentreX;
        _body.StartTumble(new Vector2(1300, -500), 5);
        await WaitUntil(() => _body.Sledding, 8);
        var rode = _body.Sledding;
        await WaitUntil(() => _sprite.CoverShowing, 5);
        var (feet, insideAll, upright) = (0, true, true);
        for (var i = 0; i < 2000 && _body.Sledding; i++)
        {
            insideAll &= Inside();
            upright &= !_sprite.Rolling;
            feet = _win.Position.Y + (int)_sprite.CoverBox.End.Y;
            await Delay(0.01);
        }
        await WaitUntil(() => ends > 0, 5);
        await Delay(0.2);
        Check(rode && upright && insideAll && Math.Abs(feet - Screen.End.Y) <= 3 && _body.SledDistance > 300 && _body.CentreX > from + 400,
            $"thrown hard she slides on it, upright, along the ground (rode {rode}, her own pick {_body.SledPick?.Target == brain}, a shield {have.Count("w_steel_shield")}, {_body.SledDistance:0} px, its bottom at {feet} of {Screen.End.Y}, inside {insideAll})");
        Check(ends == 1 && _body.State == BodyController.BodyState.Ground && _win.Position.Y == GroundY && !_sprite.CoverShowing && _body.CanAct && brain.LastShieldEvent == "sled" && !brain.LastFaceMoment.StartsWith("tumble_end"),
            $"at the end she steps off, on her feet and not dizzy ({ends}, {_body.State}, {brain.LastFaceMoment})");

        // the edge of the desktop sends her back; a gentle throw is a tumble as before; a grab ends the ride
        await Reset(Screen.End.X - 500);
        _body.StartTumble(new Vector2(1500, -300), 5);
        await WaitUntil(() => _body.Sledding, 8);
        await WaitUntil(() => !_body.Sledding && _body.State == BodyController.BodyState.Ground, 15);
        Check(_win.Position.X + BodySprite.WindowSize.X <= Screen.End.X && _body.State == BodyController.BodyState.Ground, $"at the edge of the screen she bounces back ({_win.Position.X})");
        await Reset(900);
        _body.StartTumble(new Vector2(300, -300), 3);
        var slid = false;
        for (var i = 0; i < 1500 && _body.State == BodyController.BodyState.Falling; i++) { slid |= _body.Sledding; await Delay(0.01); }
        Check(!slid, "a gentle throw is only a tumble");
        await Reset(300);
        _body.StartTumble(new Vector2(1300, -500), 5);
        await WaitUntil(() => _body.Sledding && _sprite.CoverShowing, 8);
        _body.BeginCarry();
        await Delay(0.1);
        Check(!_body.Sledding && !_sprite.CoverShowing && !_sprite.Rolling && _body.State == BodyController.BodyState.Carried, "picked up in the middle of it, the shield is gone");
        _body.EndCarry();
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 8);

        // off the end of a window she sails on and comes down on the ground, still on it
        await Reset(420);
        rect = new DesktopRect(Screen.Position.X + 200, Screen.End.Y - 420, 700, 300);
        window = _desk.Open(rect);
        _body.PerchOn(window, false);
        await Delay(0.3);
        _body.StartTumble(new Vector2(1400, -250), 4);
        await WaitUntil(() => _body.Sledding, 8);
        var onWindow = _win.Position.Y < GroundY - 200;
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 15);
        Check(onWindow && _win.Position.Y == GroundY && _body.CentreX > rect.Right, $"off the end of a window she sails on and slides to a stop below ({onWindow}, {_body.CentreX} past {rect.Right})");
        _desk.Close(window);

        _body.TumbleEnded -= Ended;
        Brain.ShieldLuck = 0;
        await Reset();
        brain.QueueFree();
        bubble.QueueFree();
        trap.QueueFree();
        bird.QueueFree();
        gull.QueueFree();
        await Delay(0.3);
    }
}
