using System;
using System.Linq;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

/// <summary>
/// Her bow arm, draw arm and bow, turned at run time instead of drawn in advance. The still body without arms is an ordinary
/// animation frame; this rig lays separate parts over it (art by Art/Pipeline/lily_bow.py, numbers in animations.json "bow_rig"):
///   the bow arm: upper arm and forearm, straight, turned about her shoulder to point along the aim, the bow held in its hand;
///   the draw arm: upper arm and forearm found by two-bone inverse kinematics so the hand sits on the string, bending at the elbow;
///   the string: drawn lines; the nocked arrow: the same picture that flies (plain, or the magic one), sitting on the string.
/// All positions are in the animation frame's own pixels, as drawn facing left; the body sprite mirrors the two layers for facing right.
/// <see cref="Back"/> goes behind the body (the far arm), <see cref="Front"/> in front of it.
/// </summary>
public sealed partial class BowRig
{
    public Node2D Back { get; } = new();
    public Node2D Front { get; } = new();

    readonly Sprite2D _farUpper, _farFore, _nearUpper, _nearFore, _bow;

    /// <summary>The arm pieces and their files, for the clothes on them.</summary>
    public (Sprite2D Sprite, string File)[] Arms => new[]
    {
        (_farUpper, "bowpart_upperfar_00.png"), (_farFore, "bowpart_forefar_00.png"),
        (_nearUpper, "bowpart_uppernear_00.png"), (_nearFore, "bowpart_forenear_00.png"),
    };
    readonly Lines _lines = new();
    Vector2 _nearShoulder, _farShoulder;
    float _upper, _fore, _hand, _half, _bulge, _drawLen;

    /// <summary>Aim elevation in radians (up is positive); how far behind the grip the string is and how far behind it the draw hand is (px).
    /// The hand follows the string while she draws; after the release the string is forward again while the hand is still back.</summary>
    public float Aim { get; set; }
    public float Pull { get; set; }
    public float HandBack { get; set; }
    public bool ArrowOn { get; set; } = true;
    /// <summary>One kind of arrow's pictures (pointing right; more than one = frames that twinkle in flight), where the string
    /// holds it in them and how far its tip is from there.</summary>
    public sealed record ArrowArt(Texture2D[] Frames, Vector2 Nock, float Length)
    {
        public Vector2 Tip => Nock + new Vector2(Length, 0);
        /// <summary>Sparkle colours, pale to deep, for arrows put together in the game (<see cref="StrapOn"/>: the strapped thing's own colours).</summary>
        public Color[]? Tones { get; init; }
    }

    /// <summary>Every kind of arrow by its id ("plain", "magic", ...; animations.json "bow_rig" / "arrows"): the flying arrow uses the same pictures.</summary>
    public IReadOnlyDictionary<string, ArrowArt> Arrows => _arrows;
    readonly Dictionary<string, ArrowArt> _arrows = new();
    /// <summary>The kind of arrow on the string (an unknown one shows the plain arrow).</summary>
    public string ArrowKind { get; set; } = "plain";
    ArrowArt? ArrowNow => _arrows.GetValueOrDefault(ArrowKind) ?? _arrows.GetValueOrDefault("plain");

    int _seat = 22;
    Texture2D? _strap;

    /// <summary>
    /// An arrow with one of her finds for a head, put together here from the find's own picture: the headless shaft
    /// ("gemshaft", with a brass cup at column 'seat'), the find turned to point forward and set into the cup, and the cord
    /// lashing drawn over its back end where it lies on something. Made once per find and kept as arrow "gem_&lt;id&gt;"; its
    /// sparkle colours are taken from the find's pixels. So a new find needs no arrow picture. Null without the shaft's art.
    /// </summary>
    public ArrowArt? StrapOn(string id, Texture2D thing)
    {
        var key = "gem_" + id;
        if (_arrows.TryGetValue(key, out var have)) return have;
        if (!_arrows.TryGetValue("gemshaft", out var shaft)) return null;
        var g = thing.GetImage();
        var s = shaft.Frames[0].GetImage();
        if (g == null || s == null || g.IsEmpty() || s.IsEmpty()) return null;
        g = (Image)g.Duplicate();
        g.Convert(Image.Format.Rgba8);
        s.Convert(Image.Format.Rgba8);
        g.Rotate90(ClockDirection.Clockwise);                            // its top leads
        var used = g.GetUsedRect();
        if (used.Size.X <= 0 || used.Size.Y <= 0) return null;
        var h = Math.Max(s.GetHeight(), used.Size.Y) + 2;
        var w = Math.Max(_seat + used.Size.X + 1, s.GetWidth());
        var mid = h / 2;
        var top = mid - (int)shaft.Nock.Y;                               // the shaft's own row on the middle row
        var c = Image.CreateEmpty(w, h, false, Image.Format.Rgba8);
        c.BlitRect(s, new Rect2I(0, 0, s.GetWidth(), s.GetHeight()), new Vector2I(0, top));
        var at = new Vector2I(_seat, mid - used.Size.Y / 2);
        var tones = new List<Color>();
        for (var y = 0; y < used.Size.Y; y++)
            for (var x = 0; x < used.Size.X; x++)
            {
                var p = g.GetPixel(used.Position.X + x, used.Position.Y + y);
                if (p.A < 0.5f) continue;
                c.SetPixel(at.X + x, at.Y + y, p);
                tones.Add(p);
            }
        if (_strap?.GetImage() is { } strap && !strap.IsEmpty())
        {
            var so = new Vector2I(_seat, mid - strap.GetHeight() / 2);
            for (var y = 0; y < strap.GetHeight(); y++)
                for (var x = 0; x < strap.GetWidth(); x++)
                {
                    int cx = so.X + x, cy = so.Y + y;
                    if (cx < 0 || cy < 0 || cx >= w || cy >= h) continue;
                    var p = strap.GetPixel(x, y);
                    if (p.A > 0.5f && c.GetPixel(cx, cy).A > 0.5f) c.SetPixel(cx, cy, p);
                }
        }
        // its sparkles: white, then the find's own light, middle and deep colours (its dark outline left out)
        tones.Sort((a, b) => b.Luminance.CompareTo(a.Luminance));
        Color At(float f) => tones.Count == 0 ? Colors.White : tones[Math.Clamp((int)(f * tones.Count), 0, tones.Count - 1)];
        var art = new ArrowArt(new Texture2D[] { ImageTexture.CreateFromImage(c) }, new Vector2(shaft.Nock.X, top + shaft.Nock.Y), _seat + used.Size.X - shaft.Nock.X)
        { Tones = new[] { Colors.White, At(0.12f), At(0.4f), At(0.68f) } };
        _arrows[key] = art;
        return art;
    }

    readonly Sprite2D _arrow = new() { Centered = false, TextureFilter = CanvasItem.TextureFilterEnum.Nearest, Visible = false };
    /// <summary>How far the string travels at full draw (px).</summary>
    public float DrawLength => _drawLen;

    /// <summary>Where the arrow's head is, in frame pixels (facing left), after <see cref="Update"/>.</summary>
    public Vector2 ArrowTip { get; private set; }

    public bool Visible
    {
        get => Back.Visible;
        set { Back.Visible = value; Front.Visible = value; }
    }

    public bool Loaded { get; }

    public BowRig(string dir, Godot.Collections.Dictionary cfg)
    {
        Sprite2D Part(string file, Godot.Collections.Dictionary pivots, string key, Node parent)
        {
            var a = pivots[key].AsGodotArray();
            var s = new Sprite2D
            {
                Texture = GD.Load<Texture2D>($"{dir}/{file}"),
                Centered = false,
                Offset = -new Vector2((float)a[0].AsDouble(), (float)a[1].AsDouble()),      // the turning point sits at the node's origin
                TextureFilter = CanvasItem.TextureFilterEnum.Nearest,
            };
            parent.AddChild(s);
            return s;
        }
        Vector2 V(string k) { var a = cfg[k].AsGodotArray(); return new Vector2((float)a[0].AsDouble(), (float)a[1].AsDouble()); }
        float N(string k) => (float)cfg[k].AsDouble();
        var piv = cfg["pivots"].AsGodotDictionary();
        _nearShoulder = V("near_shoulder"); _farShoulder = V("far_shoulder");
        _upper = N("upper"); _fore = N("fore"); _hand = N("hand"); _half = N("bow_half"); _bulge = N("bulge"); _drawLen = N("draw_len");
        _farUpper = Part("bowpart_upperfar_00.png", piv, "upperfar", Back);
        _farFore = Part("bowpart_forefar_00.png", piv, "forefar", Back);
        _bow = Part("bowpart_bow_00.png", piv, "bow", Front);
        _nearUpper = Part("bowpart_uppernear_00.png", piv, "uppernear", Front);
        _nearFore = Part("bowpart_forenear_00.png", piv, "forenear", Front);
        Front.AddChild(_lines);
        if (cfg.ContainsKey("arrows"))
            foreach (var (id, v) in cfg["arrows"].AsGodotDictionary())
            {
                var e = v.AsGodotDictionary();
                var frames = new List<Texture2D>();
                for (var i = 0; i < (int)e["frames"].AsDouble() && ResourceLoader.Exists($"{dir}/bowarrow_{id}_{i:00}.png"); i++)
                    frames.Add(GD.Load<Texture2D>($"{dir}/bowarrow_{id}_{i:00}.png"));
                var nock = e["nock"].AsGodotArray();
                if (frames.Count > 0) _arrows[id.AsString()] = new ArrowArt(frames.ToArray(), new Vector2((float)nock[0].AsDouble(), (float)nock[1].AsDouble()), (float)e["len"].AsDouble())
;
                if (e.ContainsKey("seat")) _seat = (int)e["seat"].AsDouble();
            }
        if (ResourceLoader.Exists($"{dir}/bowpart_gemstrap_00.png")) _strap = GD.Load<Texture2D>($"{dir}/bowpart_gemstrap_00.png");
        Front.AddChild(_arrow);                                              // over her hand and the bow
        Visible = false;
        Loaded = _bow.Texture != null && _nearUpper.Texture != null;
    }

    // ---- The claw line: held in the bow arm's hand instead of the bow (art by Art/Pipeline/lily_hook.py, numbers in "hook_rig") ----

    Sprite2D? _hookReady, _hookBody;
    Vector2 _hookGrip, _hookMuzzle, _hookTip, _hookHeadBack;
    bool _hookMode, _hookHeadOn = true;

    public bool HasHook => _hookReady?.Texture != null && _hookBody?.Texture != null && HookHead != null && HookHeadOpen != null;

    /// <summary>The device without its head, and the head closed (in flight) and open (biting): pictures pointing left, for the cord's window.</summary>
    public Texture2D? HookBody => _hookBody?.Texture;
    public Texture2D? HookHead { get; private set; }
    public Texture2D? HookHeadOpen { get; private set; }
    /// <summary>In the pictures' own pixels: where her hand grips the device, where the cord leaves it, the head's tip and the head's cord end.</summary>
    public Vector2 HookGripPivot => _hookGrip;
    public Vector2 HookMuzzlePivot => _hookMuzzle;
    public Vector2 HookTipPivot => _hookTip;
    public Vector2 HookHeadBackPivot => _hookHeadBack;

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

    public void LoadHook(string dir, Godot.Collections.Dictionary cfg)
    {
        Vector2 V(string k) { var a = cfg[k].AsGodotArray(); return new Vector2((float)a[0].AsDouble(), (float)a[1].AsDouble()); }
        _hookGrip = V("grip"); _hookMuzzle = V("muzzle"); _hookTip = V("tip"); _hookHeadBack = V("head_back");
        Sprite2D Part(string file)
        {
            var s = new Sprite2D
            {
                Texture = ResourceLoader.Exists($"{dir}/{file}") ? GD.Load<Texture2D>($"{dir}/{file}") : null,
                Centered = false,
                Offset = -_hookGrip,
                TextureFilter = CanvasItem.TextureFilterEnum.Nearest,
                Visible = false,
            };
            Front.AddChild(s);
            Front.MoveChild(s, 0);                                           // under her arm: the hand closes over the grip
            return s;
        }
        _hookReady = Part("hookpart_ready_00.png");
        _hookBody = Part("hookpart_body_00.png");
        HookHead = ResourceLoader.Exists($"{dir}/hookpart_head_00.png") ? GD.Load<Texture2D>($"{dir}/hookpart_head_00.png") : null;
        HookHeadOpen = ResourceLoader.Exists($"{dir}/hookpart_headopen_00.png") ? GD.Load<Texture2D>($"{dir}/hookpart_headopen_00.png") : null;
    }

    void ShowHook()
    {
        _bow.Visible = !_hookMode;
        _lines.Visible = !_hookMode;
        if (_hookMode) _arrow.Visible = false;
        if (_hookReady != null) _hookReady.Visible = _hookMode && _hookHeadOn;
        if (_hookBody != null) _hookBody.Visible = _hookMode && !_hookHeadOn;
    }

    /// <summary>Radius around the near shoulder that the arm, bow and string can reach (frame pixels): the window must show all of it.</summary>
    public float Reach => _upper + _fore + _hand + Math.Max(_half + 5f, (_arrows.Count > 0 ? _arrows.Values.Max(a => a.Length) : 0f) + 2f);
    public Vector2 NearShoulder => _nearShoulder;
    /// <summary>The palm of her near hand, likewise (as the pouch poses place it).</summary>
    public Vector2 NearHand => _nearFore.Position + new Vector2(-Mathf.Sin(_nearFore.Rotation), Mathf.Cos(_nearFore.Rotation)) * (_fore + _hand);
    /// <summary>Where the far (draw) hand is, in frame pixels (facing left), as its arm is posed now.</summary>
    public Vector2 FarHand => _farFore.Position + new Vector2(-Mathf.Sin(_farFore.Rotation), Mathf.Cos(_farFore.Rotation)) * (_fore + 1f);
    /// <summary>Where her bow hand holds the bow, in frame pixels (facing left), after <see cref="Update"/>.</summary>
    public Vector2 Grip { get; private set; }

    /// <summary>Places every part for the current <see cref="Aim"/>, <see cref="Draw"/> and <see cref="StringBack"/>.</summary>
    public void Update()
    {
        var u = new Vector2(-Mathf.Cos(Aim), -Mathf.Sin(Aim));                 // forward and up (she faces left)
        var a = Mathf.Pi / 2 + Aim;                                             // the bow arm's angle, as the art's arm_joints measures it
        var elbow = _nearShoulder + u * _upper;
        var wrist = elbow + u * _fore;
        var grip = wrist + u * _hand;
        Grip = grip;
        Put(_nearUpper, _nearShoulder, a);
        Put(_nearFore, elbow, a);
        Put(_bow, grip, Aim);
        if (_hookReady != null && _hookBody != null)
        {
            Put(_hookReady, grip, Aim);
            Put(_hookBody, grip, Aim);
            HookMuzzle = grip + u * (_hookGrip.X - _hookMuzzle.X);
            HookTip = grip + u * (_hookGrip.X - _hookTip.X);
        }

        var nock = grip - u * Pull;
        var (fe, up, fo) = TwoBone(_farShoulder, grip - u * HandBack);
        Put(_farUpper, _farShoulder, up);
        Put(_farFore, fe, fo);

        var upv = new Vector2(u.Y, -u.X);
        if (upv.Y > 0) upv = -upv;
        var top = grip + upv * _half;
        var bot = grip - upv * _half;
        var art = ArrowNow;
        ArrowTip = art == null ? grip + u * (_bulge + 6f) : nock + u * art.Length;
        _arrow.Visible = ArrowOn && !_hookMode && art != null;
        if (art != null && _arrow.Visible)
        {
            _arrow.Texture = art.Frames[0];
            _arrow.Offset = -art.Nock;                                       // its place on the string sits at the node's origin
            _arrow.Position = nock;
            _arrow.Rotation = u.Angle();                                     // the picture points right
        }
        _lines.Set(top, nock, bot);
    }

    static void Put(Sprite2D s, Vector2 at, float rotation)
    {
        s.Position = at;
        s.Rotation = rotation;
    }

    /// <summary>Two-bone inverse kinematics: the elbow (behind her and a little up) and the angles of upper arm and forearm.</summary>
    (Vector2 Elbow, float Upper, float Fore) TwoBone(Vector2 shoulder, Vector2 target)
    {
        var d0 = target - shoulder;
        var d = Mathf.Clamp(d0.Length(), 3f, _upper + _fore - 0.3f);
        var dir = d0.Length() > 0.001f ? d0.Normalized() : Vector2.Left;
        var a = (d * d + _upper * _upper - _fore * _fore) / (2 * d);
        var h = Mathf.Sqrt(Mathf.Max(_upper * _upper - a * a, 0f));
        var c1 = shoulder + dir * a + new Vector2(-dir.Y, dir.X) * h;
        var c2 = shoulder + dir * a - new Vector2(-dir.Y, dir.X) * h;
        float Score(Vector2 c) => c.X - c.Y * 0.3f;
        var elbow = Score(c1) >= Score(c2) ? c1 : c2;
        var wrist = shoulder + dir * d;
        var upper = Mathf.Atan2(-(elbow.X - shoulder.X), elbow.Y - shoulder.Y);
        var fore = Mathf.Atan2(-(wrist.X - elbow.X), wrist.Y - elbow.Y);
        return (elbow, upper, fore);
    }

    /// <summary>The string, drawn as one-pixel lines in frame pixels.</summary>
    sealed partial class Lines : Node2D
    {
        Vector2 _top, _nock, _bot;
        static readonly Color StringColor = new("ece2cf");

        public void Set(Vector2 top, Vector2 nock, Vector2 bot)
        {
            _top = top; _nock = nock; _bot = bot;
            QueueRedraw();
        }

        public override void _Draw()
        {
            DrawLine(_top, _nock, StringColor, 1f);
            DrawLine(_nock, _bot, StringColor, 1f);
        }
    }
}
