using System;
using Godot;

namespace Lily.Body;

// Sushi with a sword that is far too long for it (cooking.json 'show' on a blade; what else she cuts rolls with is in
// BodyController.Camp.cs). The roll lies ready on the stump. She stands, the sword low behind her; one draw, over her head and
// down onto the stump; nothing happens. Only when the sword is away does the roll notice, and falls into neat pieces. The
// sword is drawn by the weapon window (WeaponWindow), like when she practises with it.
public partial class BodyController
{
    bool _showing;

    /// <summary>False if she cannot hold that sword (then she cuts the roll the ordinary way).</summary>
    bool BeginShow(CookPlan plan, CampKit kit, SwingRig swinger, bool right, float speed)
    {
        if (_sprite.Wielder is not { } data || !data.Weapons.TryGetValue(kit.Show, out var weapon) || kit.Pictures.Count < 5 || kit.Knife == null) return false;
        var go = new CookSteps(this, plan, right, speed);
        var foot = go.At(new Vector2(StumpX, 0)) with { Y = BodySprite.FeetY };
        var roll = foot - new Vector2(0, RollAbove * K);
        Texture2D Loose(int i) => right ? CampArt.Mirrored($"{kit.Id} {i}", kit.Pictures[i]) : kit.Pictures[i];
        var window = WeaponWin();

        // where the sword goes, from her shoulder: behind her back, low behind her, round over her head, level on the stump
        var sheath = data.HoldOf(weapon, data.Sheath);
        var low = data.HoldOf(weapon, data.Stances[weapon.Carry]);
        var coil = low with { Frame = 5, At = new Vector2(15, 16), Angle = low.Angle - 12f };
        var over = coil with { At = new Vector2(6, -21), Angle = 150f };
        var up = over with { Frame = 3, At = new Vector2(-9, -19), Angle = 96f };
        var down = up with { Frame = 4, At = new Vector2(-21, -3), Angle = 30f };
        var end = down with { Frame = CookFrame, At = new Vector2(-12, 18.5f), Angle = -11f };
        void Pose(WieldRig.Hold hold, float alpha = 1f, float size = 1f)
        {
            _sprite.ShowSwing(data.PoseOf(swinger, hold));
            swinger.NearArmShown = !window.Ready;                            // (the sword's window draws that arm, over the grip)
            window.Set((Vector2)_win.Position + swinger.Front.Position, swinger.Front.Scale, swinger, alpha, size);
        }
        void Sweep(WieldRig.Hold a, WieldRig.Hold b, double seconds, string ease, bool arc = true) =>
            go.During(seconds, f => Pose(WieldRig.Blend(a, b, f, ease, arc)));

        swinger.HoldNothing();
        _sprite.ShowSwing(KnifeUp);
        go.Room(foot + new Vector2(-CampReach, -8), roll + new Vector2(CampReach, -34f * K));
        _sprite.SetFindBehind(true);
        _sprite.ShowFire(kit.Pictures[0], foot, behind: true);
        plan.Started?.Invoke();
        go.Begin();
        go.Wait(1.4);
        go.Feed(() => roll, last => { if (last) _sprite.TurnFind(Loose(1), roll); });
        go.Move(KnifeUp, KnifeDown, 0.2, "out");                             // she pats it into place
        go.Move(KnifeDown, KnifeUp, 0.25, "out");
        go.Wait(0.6);
        go.Do(() =>
        {
            _showing = true;
            var size = kit.Knife.GetSize();
            var reach = Mathf.CeilToInt((Math.Max(weapon.Grip.X, size.X - weapon.Grip.X) + size.Y / 2f + 34f) * BodySprite.ArtScale);
            var shoulder = (Vector2I)((Vector2)_win.Position + swinger.Front.Position + swinger.Front.Scale * swinger.Shoulder(0)).Round();
            window.CapLength = 0;
            window.Off = null;
            window.Planted = null;
            window.SetShield(null, default);
            window.SetHeld(null, default);
            window.Flail = false;
            window.Begin(new Rect2I(shoulder - new Vector2I(reach, reach), new Vector2I(reach * 2, reach * 2)), kit.Knife, weapon.Grip, _sprite.HangOf(kit.Show));
            window.FistShown = !weapon.Bare;
            window.Worn = false;
            _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, window.GetWindowId()));
            Pose(sheath, 0f, 0.4f);
        });
        go.Wait(0.2);                                                        // (its window needs a few frames)
        go.During(0.5, f => Pose(WieldRig.Blend(sheath, low, f, "out"), f, Mathf.Lerp(0.4f, 1f, f)));
        go.Do(() => { CampStage = "draw"; plan.Moment?.Invoke("stand"); });
        go.During(1.9, _ => Pose(low));                                      // quite still
        Sweep(low, coil, 0.35, "out");
        go.Wait(0.25);
        go.Do(() => window.TrailOn = true);
        Sweep(coil, over, 0.12, "in");
        Sweep(over, up, 0.05, "linear");
        Sweep(up, down, 0.05, "linear");
        Sweep(down, end, 0.05, "linear");
        go.Do(() => { window.TrailOn = false; Pose(end); CampStage = "still"; });
        go.Wait(0.9);
        go.Do(() => plan.Moment?.Invoke("wait"));
        go.Wait(0.7);
        Sweep(end, up, 0.55, "in");
        Sweep(up, low, 0.55, "out");
        go.During(0.35, f => Pose(WieldRig.Blend(low, sheath, f, "in"), 1f - f, Mathf.Lerp(1f, 0.4f, f)));
        go.Do(() => { SheatheShow(); _sprite.ShowSwing(KnifeUp); });
        go.Wait(0.5);
        go.Do(() => _sprite.TurnFind(Loose(4), roll));                       // two hairlines of light
        go.Wait(0.45);
        go.Do(() => { CookFlips = 1; CampStage = "cut"; _sprite.Chips(roll, 3); });
        go.During(0.2, f => _sprite.TurnFind(Loose(2), roll - new Vector2(0, Mathf.Sin(f * Mathf.Pi) * 4f * K)));
        go.Do(() => plan.Moment?.Invoke("fell"));
        go.Wait(2.2);
        go.Do(() => CampStage = "");
        go.Finish();
        return true;
    }

    /// <summary>The long sword is gone from her hands (also when the show is cut short).</summary>
    void SheatheShow()
    {
        if (!_showing) return;
        _showing = false;
        if (_weaponWin != null) { _weaponWin.TrailOn = false; _weaponWin.End(); }
        if (_sprite.Swinger != null) _sprite.Swinger.NearArmShown = true;
    }
}
