using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Body;

// She teaches a snapping plant some manners (Brain.PipePlant.cs runs it). She walks up to it, it snaps at her and she hops back: so far she
// can be picked up as ever. From there it is a scene: she takes out a weapon she forged (Wield, with a plan the Brain made), strikes as often as
// the plan says, puts it away, and it is over.
public partial class BodyController
{
    /// <summary>
    /// <see cref="Foot"/> = the middle of the plant's bottom edge, <see cref="There"/> = it still waits. <see cref="Distance"/> = how far from it
    /// (desktop px) she fights. <see cref="Moment"/>: "snap" (she is within its reach), "draw" (the scene begins). <see cref="Ended"/>(false) = cut short.
    /// </summary>
    public sealed record BonkPlan(Vector2 Foot, Func<bool> There, float Distance, Action<string> Moment, WieldPlan Weapon, Action<bool> Ended);

    BonkPlan? _bonk;

    /// <summary>What she is doing at the snapping plant: "", "walk", "snapped" or "fight".</summary>
    public string Bonking { get; private set; } = "";

    const float SnapBack = 18;                // art px she hops back when it snaps at her

    /// <summary>
    /// The attacks a weapon has that hit something in front of her while she stays where she stands, level or from above, and the distance
    /// (art px) from her middle at which the most of them do. <paramref name="high"/> = the thing's middle above the ground, <paramref name="radius"/>
    /// = how near the blade must pass; between <paramref name="least"/> and <paramref name="most"/> away. Worked out from the attacks
    /// themselves, so a new weapon needs nothing. Empty: none, or it is a gun, a spell or an instrument.
    /// </summary>
    public (string[] Blows, float Distance) WieldBlows(string id, float high, float radius, float least, float most)
    {
        if (_sprite.Wielder is not { } data || _sprite.Swinger is not { } rig || WieldClass(id) is not ("one" or "two" or "great")
            || !data.Weapons.TryGetValue(id, out var weapon) || !data.Stances.TryGetValue(weapon.Stance, out var stance)) return (Array.Empty<string>(), 0);
        var paths = new List<(string Name, List<(Vector2 Fist, Vector2 Tip)> Path)>();
        foreach (var name in weapon.Attacks)
        {
            if (!data.Attacks.TryGetValue(name, out var keys) || keys.Any(k => k.Up > 0 || k.Fwd != 0 || k.Roll != 0) || keys.FirstOrDefault(k => k.Hit) is not { } hit
                || !(hit.Of == "slam" || hit.Of == null && hit.Angle is >= -45 and <= 30)) continue;
            var path = new List<(Vector2, Vector2)>();
            var from = data.HoldOf(weapon, stance);
            foreach (var key in keys)
            {
                var to = data.HoldOf(weapon, key);
                if (key.Hit || key.Arc)
                    for (var i = 0; i <= 24; i++)
                    {
                        var hold = WieldRig.Blend(from, to, i / 24f, key.Ease, key.Arc);
                        var fist = rig.Shoulder(hold.Frame) + hold.At - new Vector2(hold.Step, 0);
                        path.Add((fist, fist + new Vector2(-weapon.Grip.X, 0).Rotated(Mathf.DegToRad(hold.Angle))));
                    }
                from = to;
            }
            paths.Add((name, path));
        }
        // (the pictures face left: ahead of her is toward 0)
        string[] At(float distance)
        {
            var thing = new Vector2(_sprite.FrameSize.X / 2f - distance, _sprite.FeetRow - high);
            return paths.Where(p => p.Path.Any(e => Geometry2D.GetClosestPointToSegment(thing, e.Fist, e.Tip).DistanceTo(thing) <= radius)).Select(p => p.Name).ToArray();
        }
        var liked = (weapon.Grip.X + WieldArmReach) * 0.75f;               // the outer part of the blade, not the grip
        var best = (Blows: Array.Empty<string>(), Distance: 0f);
        for (var d = least; d <= most; d += 2)
            if (At(d) is { } blows && (blows.Length > best.Blows.Length || blows.Length == best.Blows.Length && Math.Abs(d - liked) < Math.Abs(best.Distance - liked)))
                best = (blows, d);
        return best.Blows.Length > 0 ? best : (best.Blows, 0);
    }

    /// <summary>She goes at it. False if she cannot right now.</summary>
    public bool BonkPlant(BonkPlan plan)
    {
        var usable = UsableRect();
        var art = BodySprite.ArtScale;
        var wide = BodySprite.WindowSize.X;
        if (!IdleOnGround || _chaseActive || _leapActive || _tumbleActive || _walking || _turning || _sit != null
            || plan.Foot.X < usable.Position.X || plan.Foot.X >= usable.End.X) return false;
        float Beside(int side) => plan.Foot.X + side * plan.Distance - wide / 2f;
        var side = CentreX < plan.Foot.X ? -1 : 1;
        if (!RoomToStand(plan.Foot, Beside(side))) side = -side;
        int Inside(float x) => Math.Clamp((int)x, usable.Position.X, Math.Max(usable.Position.X, usable.End.X - wide));
        var stand = Inside(Beside(side));
        var near = Inside(stand - side * SnapBack * art);

        StopTween();
        _wander.Stop();
        _planting = true;
        _bonk = plan;
        Bonking = "walk";
        var speed = Math.Max(0.1f, PlantSpeed);
        bool Live() => _bonk == plan;

        void Arrive(int waits)
        {
            if (!Live() || State != BodyState.Ground) return;
            _wander.Stop();
            if (_turning && waits > 0) { GetTree().CreateTimer(0.1).Timeout += () => Arrive(waits - 1); return; }
            if (!plan.There()) { EndBonk(false); UpdateAnimation(); ScheduleWander(); return; }
            Bonking = "snapped";
            plan.Moment("snap");
            _tween = CreateTween();
            _tween.TweenInterval(0.28 / speed);
            _tween.TweenMethod(Callable.From<float>(f =>
            {
                if (Live()) _win.Position = new Vector2I(Mathf.RoundToInt(Mathf.Lerp(near, stand, f)), GroundY() - Mathf.RoundToInt(13 * art * Mathf.Sin(f * Mathf.Pi)));
            }), 0f, 1f, 0.32 / speed);
            _tween.TweenInterval(0.8 / speed);                            // the cheek of it
            _tween.TweenCallback(Callable.From(Draw));
        }

        void Draw()
        {
            if (!Live()) return;
            _planting = false;                                            // (from here it is the weapon's doing; Wield asks for idle hands)
            var fight = plan.Weapon with
            {
                Toward = () => (Vector2I)plan.Foot,
                Ended = done => { if (Live()) { if (done) EndScene(); EndBonk(done); } },
            };
            if (!plan.There() || !Wield(fight) || !BeginScene(new Scene("piranha plant", 60 / Math.Max(0.1, WieldSpeed) + 20, Cut: () => EndBonk(false))))
            {
                StopTween();
                EndBonk(false);
                UpdateAnimation();
                ScheduleWander();
                return;
            }
            Bonking = "fight";
            plan.Moment("draw");
        }

        if (Math.Abs(_win.Position.X - near) < 8) Arrive(0);
        else
            WalkWithTurn(near > _win.Position.X, _win.Position.X, near, usable.Position.X, usable.End.X - _win.Size.X, x =>
            {
                if (State == BodyState.Ground) _win.Position = new Vector2I(x, _win.Position.Y);
            }, () => Arrive(20));
        return true;
    }

    void EndBonk(bool done)
    {
        if (_bonk is not { } plan) return;
        _bonk = null;
        _planting = false;
        Bonking = "";
        plan.Ended(done);
    }
}
