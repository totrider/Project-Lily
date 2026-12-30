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
    // target practice: set up, shot at, packed away; the ring decides the pay; her level the aim; interruptions; where it may stand
    async Task TestTarget()
    {
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://target_selftest_contract.json");      // (unsigned: it needs no contract)
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0 };
        AddChild(brain);
        brain.Skills = new Skills("user://target_selftest_skills.json");
        brain.Skills.Set(Skills.Combat, 0);
        brain.Skills.Set(Skills.Scavenging, 0);
        brain.Drack = new Drack("user://target_selftest_drack.json");
        var target = new TargetWindow();
        AddChild(target);
        target.Open(Screen.Position);
        brain.StartTarget(target);
        _body.TargetOnWander = null;
        var data = brain.TargetData;
        void Stand(int x)
        {
            _body.AbortWalk();
            _win.Position = new Vector2I(x, GroundY);
            _body.StartOnGround();
        }

        Check(data.Pays.Length == 6 && data.Arrows.Keys.All(id => brain.Arrows.Get(id) is { Flick: >= 0, Teleport: 0, Stick: 0, Gems: false })
            && new[] { "start", "gold", "edge", "miss", "great", "good", "poor" }.All(m => data.Lines[m].Length > 0) && BodySprite.Part("target_00.png") != null,
            "the target's data holds together");
        Check(TargetData.RingAt(0) == 5 && TargetData.RingAt(0.99) == 1 && TargetData.RingAt(1.1) == 0 && TargetData.RingAt(1.5) == -1 && data.Pays.Zip(data.Pays.Skip(1)).All(p => p.First < p.Second),
            "the nearer the middle, the higher the ring and the more it pays");
        (double Score, double Gold) Aim(int level)
        {
            brain.Skills.Set(Skills.Combat, brain.Finds.XpFor(level));
            var rings = Enumerable.Range(0, 4000).Select(_ => TargetData.RingAt(brain.TargetScatter().Length())).ToList();
            return (rings.Count(r => r > 0) / 4000.0, rings.Count(r => r == 5) / 4000.0);
        }
        var (novice, master) = (Aim(1), Aim(99));
        brain.Skills.Set(Skills.Combat, 0);
        Check(novice.Score is > 0.45 and < 0.75 && novice.Gold < 0.1 && master.Score > 0.97 && master.Gold is > 0.25 and < 0.5,
            $"her aim gets better with her combat level (scores {novice.Score:P0} to {master.Score:P0}, gold {novice.Gold:P0} to {master.Gold:P0})");

        // a whole go, every arrow in the gold
        Stand(900);
        await Delay(0.3);
        data.Arrows = new() { ["plain"] = 1 };
        var purse = brain.Drack.Purse;
        var cursor = _desk.Cursor;
        var said = brain.DebugTarget(5);
        Check(_body.AtTarget && !_body.IdleOnGround && !_body.CanAct, $"she sets off ({said})");
        await WaitUntil(() => _body.Shooting, 30);
        var level = _body.BowGrip.Y;
        var up = target.Standing;
        await WaitUntil(() => brain.TargetScore.Count >= 2, 30);
        Check(up && target.Arrows >= 2 && _body.AtTarget, $"the target stands and the arrows stick in it ({target.Arrows})");
        Check(Math.Abs(_body.BowGrip.Y - target.Bull.Y) < 8 * BodySprite.ArtScale, $"the gold is level with her bow ({_body.BowGrip.Y:F0} and {target.Bull.Y:F0}; {level:F0} at first)");
        await WaitUntil(() => !_body.AtTarget, 40);
        await Delay(0.4);
        var n = brain.TargetScore.Count;
        Check(n >= data.Shots.Min && n <= data.Shots.Max && brain.TargetScore.All(r => r == 5) && brain.TargetEarned == n * data.Pays[5] + data.AllHit && brain.Drack.Purse - purse >= brain.TargetEarned,
            $"every gold pays, and a full score a little more ({n} arrows, {brain.TargetEarned} copper)");
        Check(!target.Standing && _body.IdleOnGround && _desk.Cursor == cursor && brain.SkillXp(Skills.Combat) > 0, "then it is packed away, the pointer was left alone, and she has learned something");

        // misses pay nothing; the special arrows go off
        Stand(900);
        purse = brain.Drack.Purse;
        brain.DebugTarget(-1);
        await WaitUntil(() => !_body.AtTarget, 60);
        Check(brain.TargetScore.Count >= data.Shots.Min && brain.TargetScore.All(r => r == -1) && brain.TargetEarned == 0 && brain.Drack.Purse == purse, "misses pay nothing");
        Stand(900);
        data.Arrows = new() { ["coin"] = 1 };
        brain.DebugTarget(3);
        await WaitUntil(() => brain.TargetEarned > 0, 60);
        Check(target.Arrows == 0 && brain.Arrow is { Bursting: true } && brain.TargetEarned == (int)(data.Pays[3] * data.CoinArrow), $"the coin arrow bursts on it and pays more ({brain.TargetEarned})");

        // picked up in the middle: all of it goes away
        Button(true);
        await Delay(0.4);
        Check(!_body.AtTarget && !_body.Shooting, "picked up: the practice is over");
        await WaitUntil(() => !target.Standing, 5);
        Check(!target.Standing, "and the target is gone");
        Button(false);
        await WaitUntil(() => _body.IdleOnGround, 15);

        // no room: hemmed in on both sides
        Stand(900);
        await Delay(0.2);
        _body.UsableRect = () => new Rect2I(800, 0, 500, Screen.Size.Y);
        Check(!_body.PractiseShooting(new BodyController.TargetPlan(400, () => { }, () => false)) && !_body.AtTarget, "without room for the target she leaves it");
        _body.UsableRect = () => Screen;

        brain.QueueFree();
        target.QueueFree();
        bubble.QueueFree();
    }
}
