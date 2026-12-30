using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

// The hanging rig. While she hangs (held by the pointer, on the claw line) the body frames are drawn upright and without arms; the
// arms are pictures of their own (hangpart_*), and three things turn separately:
//   swing  : everything about the grip (the pointer, the device), the pendulum the controller runs
//   dangle : the body under the arms, about the shoulder(s); `rest` is the angle it hangs at by itself (the one-handed hang)
//   limp   : the arm that holds nothing, a pendulum of its own from its shoulder
// Angles are radians, clockwise on screen. Nothing is skewed: whole pictures are turned. The body is turned about the middle of
// the window (see SetTumble: the window's region is then a circle and need not follow the turn), and the arms are laid out from
// where that puts the shoulders, so the grip moves about in the window: the controller asks HangGrip and moves the window.
// The numbers come from animations.json "hang_rig" (lily_anim.py); the review strip (lily_dangle.py) uses the same maths.
public partial class BodySprite
{
    sealed class HangArm
    {
        public Sprite2D Sprite = null!;
        public string Part = "", Mode = "";
        public Vector2 Pivot, Shoulder;
        public float Follow;
    }

    sealed class HangPose
    {
        public Vector2 Grip, Pivot;
        public float Rest, Lo, Hi, Reach;
        public int StartFrom;
        public float[] RestIn = Array.Empty<float>();
        public readonly List<HangArm> Arms = new();
    }

    readonly Dictionary<string, HangPose> _hangPoses = new();       // by loop animation: "grab1", "grab2"
    readonly Node2D _hangBack = new(), _hangFront = new();
    bool _hangOn;
    float _hangSwing, _hangDangle, _hangLimp;
    Vector2 _hangGrip;

    /// <summary>Reads "hang_rig" and makes the arm sprites (not yet in the tree).</summary>
    void ReadHang(Godot.Collections.Dictionary config)
    {
        if (!config.ContainsKey("hang_rig")) return;
        static Vector2 V(Variant v) { var a = v.AsGodotArray(); return new Vector2((float)a[0].AsDouble(), (float)a[1].AsDouble()); }
        foreach (var (key, value) in config["hang_rig"].AsGodotDictionary())
        {
            if (value.VariantType != Variant.Type.Dictionary) continue;
            var d = value.AsGodotDictionary();
            if (!d.ContainsKey("arms")) continue;                // ("boxes" is the art script's own)
            var lim = d["limit"].AsGodotArray();
            var pose = new HangPose
            {
                Grip = V(d["grip"]), Pivot = V(d["pivot"]), Rest = (float)d["rest"].AsDouble(),
                Lo = (float)lim[0].AsDouble(), Hi = (float)lim[1].AsDouble(), Reach = (float)d["reach"].AsDouble(),
                StartFrom = (int)d["start_from"].AsDouble(),
            };
            var restIn = d["rest_in"].AsGodotArray();
            pose.RestIn = new float[restIn.Count];
            for (var i = 0; i < restIn.Count; i++) pose.RestIn[i] = (float)restIn[i].AsDouble();
            var complete = true;
            foreach (var av in d["arms"].AsGodotArray())
            {
                var a = av.AsGodotDictionary();
                var arm = new HangArm
                {
                    Part = a["part"].AsString(), Mode = a["mode"].AsString(), Pivot = V(a["pivot"]),
                    Shoulder = a.ContainsKey("shoulder") ? V(a["shoulder"]) : Vector2.Zero,
                    Follow = a.ContainsKey("follow") ? (float)a["follow"].AsDouble() : 0f,
                };
                var file = $"{arm.Part}_00.png";
                if (!ResourceLoader.Exists($"{SpriteDir}/{file}")) { complete = false; break; }
                arm.Sprite = new Sprite2D
                {
                    Texture = GD.Load<Texture2D>($"{SpriteDir}/{file}"), Centered = false, Offset = -arm.Pivot,
                    TextureFilter = TextureFilterEnum.Nearest, Visible = false,
                };
                (a.ContainsKey("front") && a["front"].AsBool() ? _hangFront : _hangBack).AddChild(arm.Sprite);
                pose.Arms.Add(arm);
            }
            if (complete) _hangPoses[key.AsString()] = pose;
        }
    }

    /// <summary>The arm parts in the clothes she wears now (an outfit has its own where they differ).</summary>
    void DressHang()
    {
        foreach (var pose in _hangPoses.Values)
            foreach (var arm in pose.Arms) arm.Sprite.Texture = Dressed($"{arm.Part}_00.png", GD.Load<Texture2D>($"{SpriteDir}/{arm.Part}_00.png"));
    }

    HangPose? HangPoseOf(string animation) =>
        _hangPoses.TryGetValue(animation.EndsWith("_start") ? animation[..^"_start".Length] : animation, out var p) ? p : null;

    /// <summary>The frame showing has no arms drawn in: the rig's arms are shown.</summary>
    bool HangRigged(HangPose pose, string animation) => !animation.EndsWith("_start") || _sprite.Frame >= pose.StartFrom;

    /// <summary>How much of the rest angle the frame showing has (it comes in over the last frames of the reach).</summary>
    float HangRestShare(HangPose pose, string animation) =>
        !animation.EndsWith("_start") ? 1f : pose.RestIn.Length == 0 ? 0f : pose.RestIn[Math.Clamp(_sprite.Frame, 0, pose.RestIn.Length - 1)];

    /// <summary>True while the animation showing is one the rig draws arms for (for the self-test).</summary>
    public bool HangArmsShowing
    {
        get
        {
            var name = _sprite.Animation.ToString();
            return HangPoseOf(name) is { } pose && HangRigged(pose, name) && pose.Arms.Count > 0 && pose.Arms[0].Sprite.Visible;
        }
    }

    /// <summary>How far the body may dangle under the arms in the pose showing (radians, clockwise); (0, 0) without a rig.</summary>
    public (float Lo, float Hi) DangleRange => HangPoseOf(_sprite.Animation.ToString()) is { } pose ? (pose.Lo, pose.Hi) : (0f, 0f);

    /// <summary>The angle the body picture is turned by right now (radians, clockwise).</summary>
    public float HangBodyAngle => _sprite.Rotation;

    /// <summary>The dangle and the limp arm's swing now shown.</summary>
    public float HangDangle => _hangOn ? _hangDangle : 0f;
    public float HangLimp => _hangOn ? _hangLimp : 0f;

    /// <summary>
    /// Where the gripping hand is in the window right now (window px): the point the caller puts on the pointer or the device.
    /// Without a rig for the pose showing: its "anchor", turned with the body.
    /// </summary>
    public Vector2 HangGrip
    {
        get
        {
            LayoutHang();
            return _hangGrip;
        }
    }

    /// <summary>
    /// She hangs: everything swings by <paramref name="swing"/> about the grip, the body dangles by <paramref name="dangle"/> more
    /// under the arms (on top of the pose's own rest angle; kept inside <see cref="DangleRange"/>), the limp arm by
    /// <paramref name="limp"/>. Like <see cref="SetTumble"/> (which it uses) this turns the body about the window's middle; ask
    /// <see cref="HangGrip"/> afterwards and move the window. <see cref="EndTumble"/> ends it.
    /// </summary>
    public void SetHang(float swing, float dangle, float limp, Vector2 shift = default, bool measure = false)
    {
        var name = _sprite.Animation.ToString();
        _hangSwing = swing;
        _hangLimp = limp;
        if (HangPoseOf(name) is not { } pose)
        {
            SetTumble(swing, 1f, 0f, shift);
            return;
        }
        _hangDangle = Math.Clamp(dangle, pose.Lo, pose.Hi);
        _tumbleShift = shift;                               // the window was slid back onto the monitors: the picture is drawn that far from the middle
        TurnBody(swing + pose.Rest * HangRestShare(pose, name) + _hangDangle, 1f, 0f);
        if (!measure && shift != _shiftSeen)                // "measure": only to learn where the grip lands; the circle follows the final placement
        {
            _shiftSeen = shift;
            if (Tumbling && !_regionDeferred) ApplyHitbox();
        }
        _hangOn = true;
        LayoutHang();
        if (!measure && _regionDeferred) ApplyHitbox();     // until the circle takes over, the region goes where the picture goes
    }

    /// <summary>The palm of the free (limp) arm, in its part's own pixels: what she holds in that hand is held here.</summary>
    static readonly Vector2 FreeHandTip = new(3.5f, 37f);

    HangArm? FreeArm(string animation) => HangPoseOf(animation)?.Arms.Find(a => a.Mode == "limp");
    float FreeArmAngle(HangArm arm) => _sprite.Rotation * arm.Follow + (_hangOn ? _hangLimp : 0f);

    /// <summary>How long the free arm is, shoulder to palm (window px); 0 if the pose showing has none.</summary>
    public float FreeArmLength => FreeArm(_sprite.Animation.ToString()) is { } arm ? ((FreeHandTip - arm.Pivot) * PixelScale).Length() : 0f;

    /// <summary>The free arm's shoulder in the window right now.</summary>
    public Vector2 FreeShoulder => FreeArm(_sprite.Animation.ToString()) is { } arm ? FrameNow(arm.Shoulder) : new Vector2(WindowSize.X / 2f, WindowSize.Y / 2f);

    /// <summary>The swing of the free arm (see <see cref="SetHang"/>) that points it at a place in the window.</summary>
    public float FreeArmToward(Vector2 inWindow)
    {
        if (FreeArm(_sprite.Animation.ToString()) is not { } arm) return 0f;
        var to = inWindow - FrameNow(arm.Shoulder);
        return Mathf.Wrap(to.Angle() - (FreeHandTip - arm.Pivot).Angle() - _sprite.Rotation * arm.Follow, -Mathf.Pi, Mathf.Pi);
    }

    /// <summary>
    /// For planning a swing: in the hanging loop <paramref name="animation"/>, with everything swung by <paramref name="swing"/> and no
    /// dangle, where the free arm's shoulder is from the gripping hand (window px), and how long that arm is. False without such an arm.
    /// </summary>
    public bool TryFreeReach(string animation, float swing, out Vector2 fromGrip, out float arm)
    {
        fromGrip = default; arm = 0f;
        if (HangPoseOf(animation) is not { } pose || FreeArm(animation) is not { } a) return false;
        fromGrip = ((pose.Pivot - pose.Grip) * PixelScale).Rotated(swing) + ((a.Shoulder - pose.Pivot) * PixelScale).Rotated(swing + pose.Rest);
        arm = ((FreeHandTip - a.Pivot) * PixelScale).Length();
        return true;
    }

    /// <summary>A point of the frame (frame px) in the window, as the body picture is placed, turned and scaled right now.</summary>
    Vector2 FrameNow(Vector2 p)
    {
        var local = (p - (_sprite.Centered ? (Vector2)_frameSize / 2f : Vector2.Zero)) * _sprite.Scale;
        return _sprite.Position + local.Rotated(_sprite.Rotation);
    }

    /// <summary>Puts the arms where the body's shoulders and the grip are now. Runs whenever the body picture is placed or changes frame.</summary>
    void LayoutHang()
    {
        var name = _sprite.Animation.ToString();
        var pose = HangPoseOf(name);
        foreach (var other in _hangPoses.Values)
            if (other != pose) foreach (var arm in other.Arms) arm.Sprite.Visible = false;
        if (pose == null)
        {
            _hangGrip = _pivots.TryGetValue(name, out var anchor) ? FrameNow(anchor) : new Vector2(WindowSize.X / 2f, WindowSize.Y / 2f);
            return;
        }
        var scale = _sprite.Scale;
        var body = _sprite.Rotation;
        // not told how she hangs (a pose shown by itself, a leap): the body is as it is, the arms take up the pose's rest angle
        var swing = _hangOn ? _hangSwing : body - pose.Rest * HangRestShare(pose, name);
        var pivotAt = FrameNow(pose.Pivot);
        _hangGrip = pivotAt - ((pose.Pivot - pose.Grip) * scale).Rotated(swing);
        var rigged = HangRigged(pose, name);
        foreach (var arm in pose.Arms)
        {
            var s = arm.Sprite;
            s.Visible = rigged;
            if (!rigged) continue;
            s.Scale = scale;
            switch (arm.Mode)
            {
                case "aim":
                {
                    var was = (arm.Shoulder - pose.Grip) * scale;
                    var now = FrameNow(arm.Shoulder) - _hangGrip;
                    s.Position = _hangGrip;
                    s.Rotation = Mathf.Atan2(now.Y, now.X) - Mathf.Atan2(was.Y, was.X);
                    break;
                }
                case "limp":
                    s.Position = FrameNow(arm.Shoulder);
                    s.Rotation = FreeArmAngle(arm);
                    break;
                default:
                    s.Position = _hangGrip;
                    s.Rotation = swing;
                    break;
            }
        }
    }
}
