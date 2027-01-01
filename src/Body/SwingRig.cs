using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Body;

/// <summary>
/// Her two arms and a two-handed tool, turned at run time (the bow's arm pictures; art and numbers by Art/Pipeline/lily_swing.py,
/// animations.json "swing_rig"). The body is the "swingbody" still frames without arms (upright to crouched). A pose says which body
/// frame shows, where the hand at the haft's end is, the tool's angle, and how far along the haft the other hand holds it; both arms are
/// found by two-bone inverse kinematics. A swing is a list of key poses with times, drawn up for one tool; <see cref="Fitted"/> makes it
/// right for any other. What strikes is one marked point of the tool, its tip, never the picture's box: whatever is drawn beyond the
/// tip just goes into the ground. Another tool is another picture with a grip and a tip: nothing here is about pickaxes. All positions are frame pixels as drawn facing left; the body sprite mirrors the two layers for facing right.
/// </summary>
public sealed partial class SwingRig
{
    public Node2D Back { get; } = new();
    public Node2D Front { get; } = new();

    /// <summary>Body frame, the end hand's place (frame px), the tool's angle (radians, clockwise) and the other hand's distance along the haft (px).</summary>
    /// <summary>Free = the other hand is not on the haft at all: it hangs at her side (<see cref="FreeHand"/> from the far shoulder).</summary>
    /// <summary>FreeAt = where it hangs instead of <see cref="FreeHand"/> (zero = there).</summary>
    public readonly record struct Pose(int Frame, Vector2 Grip, float Angle, float Slide, bool Free = false, Vector2 FreeAt = default, bool Flip = false);
    /// <summary>A pose to reach, the seconds it takes from the pose before, how the move eases, and whether the tool strikes on arriving.</summary>
    public sealed record Key(Pose Pose, float Seconds, string Ease, bool Hit);
    /// <summary>A swing: the tool it is for, the pose she carries it in, and the keys of one swing (which may repeat).</summary>
    public sealed record Swing(string Tool, Pose Ready, Key[] Keys);

    sealed record Tool(Texture2D Picture, Vector2 Grip, Vector2 Strike, PickLook? Look = null, Texture2D? Fist = null);

    readonly Sprite2D _farUpper, _farFore, _nearUpper, _nearFore, _tool, _fist;
    const float WristRow = 15f;                                              // her forearm picture up to the wrist: a closed fist goes on there
    readonly Vector2[] _shoulders;
    readonly Vector2 _farShoulder;
    readonly float _upper, _fore;
    readonly Dictionary<string, Tool> _tools = new();
    readonly Dictionary<string, Swing> _swings = new();
    Tool? _held;

    public bool Loaded { get; }
    /// <summary>The row her soles stand on (frame px): where a strike lands.</summary>
    public float GroundRow { get; }
    public IReadOnlyDictionary<string, Swing> Swings => _swings;
    /// <summary>Where the tool's strike point is (frame px, facing left) after <see cref="Apply"/>.</summary>
    public Vector2 StrikePoint { get; private set; }
    public Pose Current { get; private set; }

    /// <summary>The tools she can swing: name, picture, and where her end hand grips it (picture px).</summary>
    public IEnumerable<(string Name, Texture2D Picture, Vector2 Grip)> Tools
    {
        get { foreach (var (name, t) in _tools) yield return (name, t.Picture, t.Grip); }
    }

    public bool Visible
    {
        get => Back.Visible;
        set { Back.Visible = value; Front.Visible = value; }
    }

    public SwingRig(string dir, Godot.Collections.Dictionary bow, Godot.Collections.Dictionary cfg)
    {
        static Vector2 V(Variant v) { var a = v.AsGodotArray(); return new Vector2((float)a[0].AsDouble(), (float)a[1].AsDouble()); }
        Sprite2D Part(string? file, Vector2 pivot, Node parent)
        {
            var s = new Sprite2D
            {
                Texture = file != null && ResourceLoader.Exists($"{dir}/{file}") ? GD.Load<Texture2D>($"{dir}/{file}") : null,
                Centered = false,
                Offset = -pivot,                                             // the turning point sits at the node's origin
                TextureFilter = CanvasItem.TextureFilterEnum.Nearest,
            };
            parent.AddChild(s);
            return s;
        }
        var piv = bow["pivots"].AsGodotDictionary();
        _farUpper = Part("bowpart_upperfar_00.png", V(piv["upperfar"]), Back);
        _farFore = Part("bowpart_forefar_00.png", V(piv["forefar"]), Back);
        _tool = Part(null, Vector2.Zero, Front);                             // under her near arm: the hand closes over the haft
        _nearUpper = Part("bowpart_uppernear_00.png", V(piv["uppernear"]), Front);
        _nearFore = Part("bowpart_forenear_00.png", V(piv["forenear"]), Front);
        _fist = Part(null, new Vector2(3.5f, 3.5f), Front);

        var sh = cfg["shoulders"].AsGodotArray();
        _shoulders = new Vector2[sh.Count];
        for (var i = 0; i < sh.Count; i++) _shoulders[i] = V(sh[i]);
        _farShoulder = V(cfg["far_shoulder"]);
        _upper = (float)cfg["upper"].AsDouble();
        _fore = (float)(cfg["fore"].AsDouble() + cfg["hand"].AsDouble());    // to the middle of the hand: that is what holds the haft
        GroundRow = (float)cfg["ground"].AsDouble();

        foreach (var (name, v) in cfg["tools"].AsGodotDictionary())
        {
            var t = v.AsGodotDictionary();
            var file = $"{dir}/{t["file"].AsString()}";
            if (ResourceLoader.Exists(file)) _tools[name.AsString()] = new Tool(GD.Load<Texture2D>(file), V(t["grip"]), V(t["strike"]));
        }
        static Pose P(Godot.Collections.Dictionary d) =>
            new((int)d["frame"].AsDouble(), V(d["grip"]), Mathf.DegToRad((float)d["angle"].AsDouble()), (float)d["slide"].AsDouble());
        foreach (var (name, v) in cfg["swings"].AsGodotDictionary())
        {
            var s = v.AsGodotDictionary();
            var keys = new List<Key>();
            foreach (var k in s["keys"].AsGodotArray())
            {
                var d = k.AsGodotDictionary();
                keys.Add(new Key(P(d), (float)d["seconds"].AsDouble(), d["ease"].AsString(), d["hit"].AsBool()));
            }
            if (_tools.ContainsKey(s["tool"].AsString()) && keys.Count > 0)
                _swings[name.AsString()] = new Swing(s["tool"].AsString(), P(s["ready"].AsGodotDictionary()), keys.ToArray());
        }
        Visible = false;
        Loaded = _nearUpper.Texture != null && _shoulders.Length > 0 && _swings.Count > 0;
    }

    /// <summary>Where the far hand hangs when a pose leaves it free, from the far shoulder (frame px).</summary>
    public Vector2 FreeHand { get; set; } = new(2.5f, 20f);
    /// <summary>The near shoulder of a body still (frame px, facing left).</summary>
    public Vector2 Shoulder(int frame) => _shoulders[Math.Clamp(frame, 0, _shoulders.Length - 1)];
    /// <summary>Her far shoulder in a body still (frame px, facing left).</summary>
    public Vector2 FarShoulder(int frame) => Shoulder(frame) + _farShoulder;
    /// <summary>Her near arm as placed by the last <see cref="Apply"/> (for the weapon window, which draws it once more over the grip).</summary>
    /// <summary>The arm pieces and their files, for the clothes on them.</summary>
    public (Sprite2D Sprite, string File)[] Arms => new[]
    {
        (_farUpper, "bowpart_upperfar_00.png"), (_farFore, "bowpart_forefar_00.png"),
        (_nearUpper, "bowpart_uppernear_00.png"), (_nearFore, "bowpart_forenear_00.png"),
    };

    public Sprite2D NearUpper => _nearUpper;
    public Sprite2D NearFore => _nearFore;
    /// <summary>Where her near hand really is after <see cref="Apply"/> (frame px): the pose's grip, or as near to it as her arm reaches.</summary>
    public Vector2 Hand { get; private set; }
    /// <summary>Where her far hand really is after <see cref="Apply"/> (frame px).</summary>
    public Vector2 FarHand { get; private set; }
    /// <summary>False = her near arm is not drawn here (the weapon window draws it, over the grip: one arm, one place).</summary>
    public bool NearArmShown
    {
        get => _nearUpper.Visible;
        set { _nearUpper.Visible = value; _nearFore.Visible = value; }
    }

    /// <summary>Her hands hold nothing this rig draws (a weapon: it is drawn in its own window); the arms still follow the poses.</summary>
    public void HoldNothing()
    {
        Worn = false;
        _held?.Look?.Rest();
        _held = null;
        _tool.Texture = null;
        Close(null);
    }

    /// <summary>Her near hand closed round what she holds (the fist's picture, its middle on the grip), or open as drawn (null).</summary>
    void Close(Texture2D? fist)
    {
        _fist.Texture = fist;
        _nearFore.RegionEnabled = fist != null;                              // (the open hand would reach past the grip)
        if (fist != null && _nearFore.Texture != null) _nearFore.RegionRect = new Rect2(0, 0, _nearFore.Texture.GetSize().X, WristRow);
    }

    /// <summary>A tool that is not in the swing data (the frying pan, another pickaxe): its picture, where her fist closes round it and,
    /// for one that strikes, its tip (picture px); fist = her hand is drawn closed round it.</summary>
    public void AddTool(string name, Texture2D picture, Vector2 grip, Vector2? tip = null, Texture2D? fist = null) =>
        _tools[name] = new Tool(picture, grip, tip ?? grip, null, fist);

    /// <summary>
    /// A swing made right for a tool: on a strike her hand goes up or down until the tool's tip is on the ground row; if her arm
    /// cannot get there, the tool is tilted as little as it takes. What comes right after the strike moves along, and in every
    /// other pose the tip stays clear of the ground.
    /// </summary>
    public Swing Fitted(Swing swing, string tool)
    {
        if (!_tools.TryGetValue(tool, out var t)) return swing;
        const float Clear = 1.5f;                                            // how far above the ground the tip stays between strikes
        var toTip = t.Strike - t.Grip;
        var reach = _upper + _fore - 0.8f;
        var keys = new Key[swing.Keys.Length];
        var (moved, tilted) = (Vector2.Zero, 0f);                            // what the last strike changed
        for (var i = 0; i < keys.Length; i++)
        {
            var key = swing.Keys[i];
            var p = key.Pose;
            if (key.Hit)
            {
                var best = p;
                var least = float.MaxValue;
                for (var n = 0; n <= 100 && least > 0f; n++)                 // 0, -1, 1, -2, 2 ... degrees
                {
                    var angle = p.Angle + Mathf.DegToRad((n + 1) / 2 * (n % 2 == 1 ? -1 : 1));
                    var tip = toTip.Rotated(angle);
                    if (tip.X >= 0f) continue;                               // (never turned back under her)
                    var grip = new Vector2(p.Grip.X, GroundRow + 0.5f - tip.Y);
                    var short_ = Math.Max(0f, grip.DistanceTo(Shoulder(p.Frame)) - reach);
                    if (short_ < least) { least = short_; best = p with { Grip = grip, Angle = angle }; }
                }
                (moved, tilted) = (best.Grip - p.Grip, best.Angle - p.Angle);
                p = best;
            }
            else
            {
                var after = i > 0 && swing.Keys[i - 1].Hit;
                if (after) p = p with { Grip = p.Grip + moved, Angle = p.Angle + tilted };
                var under = p.Grip.Y + toTip.Rotated(p.Angle).Y - (GroundRow - Clear);
                if (under > 0f) p = p with { Grip = p.Grip - new Vector2(0, under) };
            }
            keys[i] = key with { Pose = p };
        }
        return swing with { Tool = tool, Keys = keys };
    }

    /// <summary>Where a swing's tool comes down (frame px, facing left).</summary>
    public Vector2 StrikeOf(Swing swing)
    {
        var tool = _tools[swing.Tool];
        var hit = swing.Keys.FirstOrDefault(k => k.Hit)?.Pose ?? swing.Ready;
        return hit.Grip + (tool.Strike - tool.Grip).Rotated(hit.Angle);
    }

    /// <summary>Puts a tool in her hands (by its name in "tools"). False if there is no such tool.</summary>
    public bool Hold(string tool)
    {
        if (!_tools.TryGetValue(tool, out var t)) return false;
        if (_held != t) _held?.Look?.Rest();
        _held = t;
        _tool.Texture = t.Look == null ? t.Picture : null;                   // (a pickaxe of parts draws itself)
        t.Look?.Take();
        Close(t.Fist);
        _tool.Offset = -t.Grip;
        return true;
    }

    /// <summary>The pose between two poses: <paramref name="f"/> 0..1, eased "in" (starts slowly), "out" (ends slowly) or evenly.</summary>
    public static Pose Blend(Pose a, Pose b, float f, string ease = "linear")
    {
        f = Mathf.Clamp(f, 0f, 1f);
        var e = ease == "in" ? f * f : ease == "out" ? 1f - (1f - f) * (1f - f) : f;
        return new Pose(f >= 0.5f ? b.Frame : a.Frame, a.Grip.Lerp(b.Grip, e), Mathf.Lerp(a.Angle, b.Angle, e), Mathf.Lerp(a.Slide, b.Slide, e), f >= 0.5f ? b.Free : a.Free, f >= 0.5f ? b.FreeAt : a.FreeAt, f >= 0.5f ? b.Flip : a.Flip);
    }

    /// <summary>Places the tool and both arms for a pose.</summary>
    public void Apply(Pose p)
    {
        if (Worn) p = p with { Grip = WornHand(_shoulders[Math.Clamp(p.Frame, 0, _shoulders.Length - 1)], p) };
        Current = p;
        var near = _shoulders[Math.Clamp(p.Frame, 0, _shoulders.Length - 1)];
        var along = Vector2.Left.Rotated(p.Angle);                           // from the haft's end toward the head
        // what she holds sits on her hand, where the arm really ends: a pose that asks for more than her reach must not pull
        // the grip out of her fist
        var d0 = p.Grip - near;
        var hand = !Worn && d0.Length() > _upper + _fore - 0.3f ? near + d0.Normalized() * (_upper + _fore - 0.3f) : p.Grip;
        Hand = hand;
        Put(_tool, hand, p.Angle);
        Put(_fist, hand, p.Angle);
        var (ne, nu, nf) = TwoBone(near, hand, p.Flip);
        if (Worn) (ne, nu, nf) = WornArm(near, hand, p.Angle);
        Put(_nearUpper, near, nu);
        Put(_nearFore, ne, nf);
        var far = near + _farShoulder;
        var other = p.Free ? far + (p.FreeAt == default ? FreeHand : p.FreeAt) : hand + along * p.Slide;
        var reach = other - far;
        FarHand = reach.Length() > _upper + _fore - 0.3f ? far + reach.Normalized() * (_upper + _fore - 0.3f) : other;
        var (fe, fu, ff) = TwoBone(far, other);
        Put(_farUpper, far, fu);
        Put(_farFore, fe, ff);
        if (_held != null) StrikePoint = hand + (_held.Strike - _held.Grip).Rotated(p.Angle);
    }

    /// <summary>What she has is worn over her near hand (a saw), not held: there is no wrist to turn, so her forearm always points where it points.</summary>
    public bool Worn { get; set; }
    static readonly (float Least, float Most) WornBend = (Mathf.DegToRad(8f), Mathf.DegToRad(140f));     // what an elbow can do (Art/Pipeline/lily_wield.py, WORN_BEND)

    /// <summary>Where her hand is with the forearm in line with the weapon: as near to where the pose wants it as her elbow allows.</summary>
    Vector2 WornHand(Vector2 near, Pose p)
    {
        var along = Vector2.Left.Rotated(p.Angle);
        var bend = Mathf.Wrap(p.Angle - Vector2.Left.AngleTo(p.Grip - along * _fore - near), -Mathf.Pi, Mathf.Pi);
        var (lo, hi) = WornBend;
        if (bend < lo || bend > hi) bend = Mathf.Abs(Mathf.AngleDifference(bend, lo)) <= Mathf.Abs(Mathf.AngleDifference(bend, hi)) ? lo : hi;
        return near + Vector2.Left.Rotated(p.Angle - bend) * _upper + along * _fore;
    }

    (Vector2 Elbow, float Upper, float Fore) WornArm(Vector2 near, Vector2 hand, float angle)
    {
        var elbow = hand - Vector2.Left.Rotated(angle) * _fore;
        return (elbow, Vector2.Down.AngleTo(elbow - near), angle + Mathf.Pi / 2f);
    }

    static void Put(Sprite2D s, Vector2 at, float rotation)
    {
        s.Position = at;
        s.Rotation = rotation;
    }

    /// <summary>Two-bone inverse kinematics; the elbow always bends the same way (down and back when the hand is low, forward when it is raised).</summary>
    (Vector2 Elbow, float Upper, float Fore) TwoBone(Vector2 shoulder, Vector2 target, bool flip = false)
    {
        var d0 = target - shoulder;
        var d = Mathf.Clamp(d0.Length(), 3f, _upper + _fore - 0.3f);
        var dir = d0.Length() > 0.001f ? d0.Normalized() : Vector2.Left;
        var a = (d * d + _upper * _upper - _fore * _fore) / (2 * d);
        var h = Mathf.Sqrt(Mathf.Max(_upper * _upper - a * a, 0f));
        var elbow = shoulder + dir * a + new Vector2(dir.Y, -dir.X) * (flip ? -h : h);       // flip = the elbow bends the other way
        var wrist = shoulder + dir * d;
        return (elbow, Mathf.Atan2(-(elbow.X - shoulder.X), elbow.Y - shoulder.Y), Mathf.Atan2(-(wrist.X - elbow.X), wrist.Y - elbow.Y));
    }

    /// <summary>
    /// Every place the tools and hands get to in any swing (frame px, facing left): the window must show all of it. Sampled along the
    /// swings, with the move from the carried pose and the move from the last key back to the first.
    /// </summary>
    public List<Vector2> SweepPoints()
    {
        var pts = new List<Vector2>();
        foreach (var drawn in _swings.Values)
        {
            var s = Fitted(drawn, drawn.Tool);
            var t = _tools[s.Tool];
            var size = t.Picture.GetSize();
            var corners = t.Look?.Pick.Corners().ToArray() ?? new[] { -t.Grip, new Vector2(size.X, 0) - t.Grip, size - t.Grip, new Vector2(0, size.Y) - t.Grip };
            void Add(Pose p)
            {
                foreach (var c in corners) pts.Add(p.Grip + c.Rotated(p.Angle));
                for (var k = 0; k < 8; k++) pts.Add(p.Grip + Vector2.Right.Rotated(k * Mathf.Tau / 8f) * 10f);      // her hand
            }
            var from = s.Ready;
            for (var round = 0; round < 2; round++)
                foreach (var key in s.Keys)
                {
                    for (var i = 0; i <= 6; i++) Add(Blend(from, key.Pose, i / 6f, key.Ease));
                    from = key.Pose;
                    if (!key.Hit || t.Look == null || round > 0) continue;
                    var at = key.Pose.Grip + (t.Strike - t.Grip).Rotated(key.Pose.Angle);                // what flies up where it bites
                    pts.Add(at + new Vector2(-SprayReach.X, 0)); pts.Add(at + new Vector2(SprayReach.X, 0));
                    pts.Add(at + new Vector2(-SprayReach.X, -SprayReach.Y)); pts.Add(at + new Vector2(SprayReach.X, -SprayReach.Y));
                }
        }
        return pts;
    }
}
