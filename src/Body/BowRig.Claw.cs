using System;
using Godot;

namespace Lily.Body;

// The claw line in the bow arm's hand instead of the bow: put together from its parts (GearArt.ClawLine). Once the hook is shot off
// the device is shown without it; hook and cord are then drawn by HookWindow.
public sealed partial class BowRig
{
    Sprite2D? _hookReady, _hookBody;
    GearArt.ClawLine? _claw;
    bool _hookMode, _hookHeadOn = true;

    public bool HasHook => _claw != null;
    /// <summary>The claw line she has now.</summary>
    public GearArt.ClawLine? Claw => _claw;

    /// <summary>She holds the claw line instead of the bow (no string, no arrow).</summary>
    public bool HookMode
    {
        get => _hookMode;
        set { _hookMode = value; ShowHook(); }
    }

    /// <summary>False once the head has been shot off: the device is shown without it.</summary>
    public bool HookHeadOn
    {
        get => _hookHeadOn;
        set { _hookHeadOn = value; ShowHook(); }
    }

    /// <summary>Where the cord leaves the device and where the tip of its head is, in frame pixels (facing left), after <see cref="Update"/>.</summary>
    public Vector2 HookMuzzle { get; private set; }
    public Vector2 HookTip { get; private set; }

    /// <summary>Gives her another claw line. Not while she has it out (BodyController.WearClaw waits for that).</summary>
    public void SetClaw(GearArt.ClawLine claw)
    {
        _claw = claw;
        Sprite2D Layer()
        {
            var s = new Sprite2D { Centered = false, TextureFilter = CanvasItem.TextureFilterEnum.Nearest, Visible = false };
            Front.AddChild(s);
            Front.MoveChild(s, 0);                                           // under her arm: the hand closes over the grip
            return s;
        }
        foreach (var (sprite, hook) in new[] { (_hookReady ??= Layer(), true), (_hookBody ??= Layer(), false) })
        {
            var (picture, grip) = claw.Still(hook);
            sprite.Texture = picture;
            sprite.Offset = -grip;
        }
    }

    void ShowHook()
    {
        BowShown = !_hookMode && !_pouchMode;
        if (_hookMode) _arrow.Visible = false;
        if (_hookReady != null) _hookReady.Visible = _hookMode && _hookHeadOn;
        if (_hookBody != null) _hookBody.Visible = _hookMode && !_hookHeadOn;
        GearSeen();
    }

    /// <summary>How far (art px) the hook is out in the wardrobe's preview, by the frame of its loop: held ready, shot, reeled back in. Less than 0 = in the barrel.</summary>
    public static float PreviewShot(int frame) => frame switch
    {
        < 7 => -1f, < 10 => (frame - 6) * PreviewOut / 3f, < 18 => PreviewOut, < 23 => PreviewOut * (23 - frame) / 6f, _ => -1f,
    };
    const float PreviewOut = 26f;

    /// <summary>
    /// Her shooting <paramref name="claw"/>, as a picture for each frame of a loop (for the wardrobe); see <see cref="Aiming"/> for the rest.
    /// In performance mode the hook just stays out, so that every part is seen.
    /// </summary>
    public Func<int, GearArt.Canvas> Shooting(GearArt.ClawLine claw, Texture2D body, int left, Func<string, Texture2D> arms)
    {
        var u = Vector2.Left;
        var reach = _upper + _fore + _hand;
        var ahead = Math.Max(0, Mathf.CeilToInt(claw.ToTip + PreviewOut + 4f - (_nearShoulder.X - reach + left)));
        var off = new Vector2(left + ahead, 0);
        var grip = _nearShoulder + u * reach + off;
        var under = new GearArt.Canvas((int)body.GetSize().X + ahead, (int)body.GetSize().Y);
        var (fe, fu, ff) = TwoBone(_farShoulder + off, grip - u * 2f);
        under.Stamp(arms("bowpart_upperfar_00.png"), -_farUpper.Offset, _farShoulder + off, fu);
        under.Stamp(arms("bowpart_forefar_00.png"), -_farFore.Offset, fe, ff);
        under.Stamp(body, Vector2.Zero, new Vector2(ahead, 0));
        Texture2D upper = arms("bowpart_uppernear_00.png"), fore = arms("bowpart_forenear_00.png");
        return frame =>
        {
            var c = under.Copy();
            claw.Stamp(c, grip, 0f, Effects.Light ? PreviewOut : PreviewShot(frame), Effects.Light ? 0 : frame);
            c.Stamp(upper, -_nearUpper.Offset, _nearShoulder + off, Mathf.Pi / 2);
            c.Stamp(fore, -_nearFore.Offset, _nearShoulder + u * _upper + off, Mathf.Pi / 2);
            return c;
        };
    }
}
