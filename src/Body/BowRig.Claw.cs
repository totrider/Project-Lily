using System;
using Godot;

namespace Lily.Body;

// The claw line in the bow arm's hand instead of the bow: put together from its parts (GearArt.ClawLine). Once the hook is shot off
// the device is shown without it; hook and cord are then drawn by HookWindow.
public sealed partial class BowRig
{
    ClawLook? _look;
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
        if (_look == null)
        {
            Front.AddChild(_look = new ClawLook { TextureFilter = CanvasItem.TextureFilterEnum.Nearest, Visible = false });
            Front.MoveChild(_look, 0);                                       // under her arm: the hand closes over the grip
        }
        _look.Claw = claw;
        _look.QueueRedraw();
    }

    /// <summary>What the device in her hand is doing (its moving parts follow it); given every frame while she holds it.</summary>
    public GearArt.ClawMoment ClawMoment
    {
        get => _look?.Moment ?? new();
        set { if (_look != null && _look.Moment != value) { _look.Moment = value; _look.QueueRedraw(); } }
    }

    void ShowHook()
    {
        BowShown = !_hookMode && !_pouchMode;
        if (_hookMode) _arrow.Visible = false;
        if (_look != null)
        {
            _look.Visible = _hookMode;
            _look.Hook = _hookHeadOn;
            _look.QueueRedraw();
        }
        GearSeen();
    }

    /// <summary>The device in her hand: the node's origin is the middle of her hand, it points left.</summary>
    sealed partial class ClawLook : Node2D
    {
        public GearArt.ClawLine? Claw;
        public GearArt.ClawMoment Moment = new();
        public bool Hook = true;
        public override void _Draw() => Claw?.Draw(this, Hook, Moment);
    }

    /// <summary>The wardrobe's loop: held ready, aimed, shot, holding on, reeled back in.</summary>
    public const int PreviewFrames = 48;
    const float PreviewOut = 26f;

    /// <summary>How far (art px) the hook is out in that loop (less than 0: in the barrel), and what moment it is.</summary>
    public static (float Out, GearArt.ClawMoment Moment) PreviewShot(int frame)
    {
        const int aim = 8, shot = 14, bite = 18, reel = 38, home = 44;
        var t = GearArt.FrameSeconds;
        var far = frame < shot || frame >= home ? -1f : frame < bite ? (frame - shot + 1) * PreviewOut / (bite - shot) : frame < reel ? PreviewOut : PreviewOut * (home - frame) / (home - reel + 1);
        return (far, new GearArt.ClawMoment(frame * t, frame is >= aim and < shot ? (frame - aim) / (float)(shot - 1 - aim) : -1f,
            far < 0f ? -1f : (frame - shot) * t, far < 0f || frame < bite ? -1f : (frame - bite) * t, Math.Max(0f, far)));
    }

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
            var (far, moment) = Effects.Light ? (PreviewOut, new GearArt.ClawMoment(Flown: 0f, Bitten: 0f, Still: true)) : PreviewShot(frame);
            claw.Stamp(c, grip, 0f, far, moment, Effects.Light ? 0 : frame);
            c.Stamp(upper, -_nearUpper.Offset, _nearShoulder + off, Mathf.Pi / 2);
            c.Stamp(fore, -_nearFore.Offset, _nearShoulder + u * _upper + off, Mathf.Pi / 2);
            return c;
        };
    }
}
