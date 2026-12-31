using System;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// What a gun does to the pointer it hits (the shots themselves: DartWindow; the aiming is the foam guns' own, BodyController.Wield):
/// a foam dart knocks it away a little; the hole gun's orb drops it through a hole and it comes out of another somewhere else on its
/// screen (the portal arrow's trick); the junk flinger's beam picks it up, holds it in the air ahead of her for a moment and hurls it away.
/// </summary>
public partial class Brain
{
    /// <summary>How long the junk flinger lifts the pointer, holds it, and how far it throws it (times <see cref="FlickPixels"/>).</summary>
    public float GrabLiftSeconds { get; set; } = 0.45f;
    public float GrabHoldSeconds { get; set; } = 0.8f;
    public float GrabThrow { get; set; } = 3.2f;
    /// <summary>How often the junk flinger has picked the pointer up, and how often a hole gun has sent it through (for the self-test).</summary>
    public int GrabsDone { get; private set; }
    public int HolesOpened { get; private set; }
    /// <summary>True from the beam's catch until the pointer is let go.</summary>
    public bool PointerGrabbed { get; private set; }

    void InitHoles() => _body.HoleOnWander = () => HoleTripNow("", false).StartsWith("she takes");
    void ExitHoles() => _body.HoleOnWander = null;

    /// <summary>
    /// The hole gun as a way about: she takes it out, shoots a hole ahead of her and one at a window's ledge or the floor of another
    /// monitor (<paramref name="kind"/> "ledge", "monitor" or "" for either), and goes through. <paramref name="lend"/>: even if she has not made the gun.
    /// Returns what happened, in words.
    /// </summary>
    public string HoleTripNow(string kind, bool lend)
    {
        if (Finds.ById("w_portal_gun") is not { } weapon) return "there is no hole gun";
        if (!lend && Collection.Count(weapon.Id) == 0) return "she has not made the hole gun";
        if (lend && _body.State == BodyController.BodyState.Perched && !_busy)      // (a ledge trip leaves her up on a window: down first, then again)
        {
            var again = kind;
            if (_body.DropDown(ok => { if (ok) HoleTripNow(again, true); })) return "she climbs down first, then takes out the hole gun";
        }
        if (_body.Asleep || _busy || _melee || CordOut || PointerStuck || !_body.IdleOnGround || _bubble.Showing && !lend) return "she is busy";
        if (BodySprite.FindPicture(weapon.Id) is not { } picture) return "she has no picture of it";
        if (_body.ChooseHoleTrip(kind) is not { } trip)
            return kind switch { "monitor" => "there is no other monitor to go to", "ledge" => "no window ledge she could shoot a hole onto from here", "floor" => "no room along the floor to go anywhere", "wall" => "the screen's sides are too close", _ => "nowhere to go by hole from here" };
        var line = Finds.TripLine(weapon, _rng.Randf);
        var seconds = 1.0 + line.Length * 0.045;
        var plan = _body.HolePlan(trip, weapon.Id, picture, seconds,
            shown: () =>
            {
                LastWield = weapon;
                LastWieldLine = line;
                if (line.Length > 0) _bubble.Say(line, seconds + 0.6);
            },
            arrived: () =>
            {
                var after = Finds.TripAfterLine(weapon, _rng.Randf);
                SayAfter(after);
                Face("dig_keep");
            });
        return _body.Wield(plan) ? $"she takes out the hole gun and shoots a way to {trip.Where switch { "ledge" => "a window ledge", "monitor" => "another monitor", "wall" => "the side of the screen", _ => "further along the floor" }}" : "she cannot hold it right now";
    }

    void GunHit(Finds.Find weapon, Vector2 at, Vector2 dir)
    {
        switch (DartWindow.AmmoOf(weapon.Id))
        {
            case DartWindow.Ammo.Hole: HoleGunHit(at, dir); break;
            case DartWindow.Ammo.Beam: GravityGrab(dir); break;
            default:
                if (SpellHit(dir, 1f)) break;
                Flick(dir, MeleeFlick * (DartWindow.IsWand(weapon.Id) ? 0.4f : 0.6f) + MeleeFlickWeight * _body.WieldWeight(weapon.Id)); break;
        }
    }

    /// <summary>The orb hit: a hole opens where the pointer is (sparkles), and the pointer comes out of the other one.</summary>
    void HoleGunHit(Vector2 at, Vector2 dir)
    {
        if (Arrows.Get("portal") is not { } kind) return;
        HolesOpened++;
        if (kind.Burst is { } fx)
        {
            var enter = MoreArrow(1);
            _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, enter.GetWindowId()));
            enter.BurstAt(at, dir, fx);
        }
        HopPointer(kind.Teleport, kind.BurstOut ?? kind.Burst, dir);
    }

    /// <summary>The beam hit: the pointer is lifted to a place in the air ahead of her, hangs there wobbling, and is thrown away from her.</summary>
    void GravityGrab(Vector2 dir)
    {
        var p = _body.Pointer();
        var from = new Vector2(p.X, p.Y);
        var side = _body.FacingRight ? 1f : -1f;
        var ui = BodySprite.UiFactor;
        var rect = _body.UsableRect();
        foreach (var sc in _body.Screens()) if (sc.HasPoint(p)) rect = sc;
        var hold = _body.WieldShoulder + new Vector2(side * 90f * ui, -70f * ui);       // in the air in front of her gun
        hold = new Vector2(Mathf.Clamp(hold.X, rect.Position.X + 24, rect.End.X - 25), Mathf.Clamp(hold.Y, rect.Position.Y + 24, rect.End.Y - 25));
        var throwDir = new Vector2(side * Math.Max(0.5f, Math.Abs(dir.X)), -0.35f).Normalized();
        GrabsDone++;
        PointerGrabbed = true;
        _flick?.Kill();
        _flick = CreateTween();
        _flick.TweenMethod(Callable.From<float>(t =>
        {
            var q = from.Lerp(hold, t);
            _sensor.MoveCursor((int)q.X, (int)q.Y);
        }), 0f, 1f, GrabLiftSeconds).SetTrans(Tween.TransitionType.Cubic).SetEase(Tween.EaseType.Out);
        _flick.TweenMethod(Callable.From<float>(t =>                                      // held: a little shaking about the spot
        {
            var wobble = new Vector2(Mathf.Cos(t * Mathf.Tau * 2.5f), Mathf.Sin(t * Mathf.Tau * 3.3f)) * 6f * ui * (1f - 0.3f * t);
            var q = hold + wobble;
            _sensor.MoveCursor((int)q.X, (int)q.Y);
        }), 0f, 1f, GrabHoldSeconds);
        _flick.TweenCallback(Callable.From(() =>
        {
            PointerGrabbed = false;
            Callable.From(() => Flick(throwDir, GrabThrow)).CallDeferred();                // (not from inside this tween's own step)
        }));
    }
}
