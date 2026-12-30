using System;
using System.Collections.Generic;
using System.Text.RegularExpressions;
using Godot;

namespace Lily.Body;

/// <summary>
/// Lily's animated pixel sprite. Frames are loaded from assets/sprites/lily/&lt;animation&gt;_&lt;NN&gt;.png and
/// timing from animations.json next to them, so adding an animation means adding files, not code.
/// The art walks toward the viewer's left; walking right mirrors it.
/// </summary>
public partial class BodySprite : Control
{
    const string SpriteDir = "res://assets/sprites/lily";
    static float PixelScale = 2f;

    /// <summary>
    /// Picks her size for a screen of this usable height (pixels): 2 screen pixels per art pixel from full HD up, then smaller in steps
    /// of a half on smaller screens (a laptop's 768 rows get 1.5). <paramref name="forced"/> (--pixel=) overrides it. Call before <see cref="Load"/>.
    /// </summary>
    public static void ChooseScale(int screenHeight, float? forced = null)
    {
        var scale = forced ?? (SavedSize is { } saved ? saved * 2f : Mathf.Round(Math.Clamp(screenHeight / 1080f * 2f, 1f, 2f) * 2f) / 2f);
        PixelScale = Math.Clamp(scale, 1f, 3f);
    }

    const string SizeFile = "user://settings.cfg";
    public const float MinSize = 0.5f, MaxSize = 1.5f;

    /// <summary>The size she was set to in the settings (1 = the default of 2 screen pixels per art pixel), or null: fit it to the screen.</summary>
    public static float? SavedSize
    {
        get
        {
            var cfg = new ConfigFile();
            return cfg.Load(SizeFile) == Error.Ok && cfg.HasSectionKey("display", "size") ? Math.Clamp((float)cfg.GetValue("display", "size").AsDouble(), MinSize, MaxSize) : null;
        }
    }

    /// <summary>Remembers her size (null: fit it to the screen). It is read when she starts.</summary>
    public static void SaveSize(float? size)
    {
        var cfg = new ConfigFile();
        cfg.Load(SizeFile);
        if (size is { } s) cfg.SetValue("display", "size", Math.Clamp(s, MinSize, MaxSize));
        else if (cfg.HasSectionKey("display", "size")) cfg.EraseSectionKey("display", "size");
        cfg.Save(SizeFile);
    }

    /// <summary>Her size against the default (1 at 2 screen pixels per art pixel): text boxes and the like follow it.</summary>
    public static float UiFactor => PixelScale / 2f;
    const int Margin = 36;      // transparent room around the frame (a stretched jump grows past the art)

    /// <summary>Window y of the soles. Set by <see cref="Load"/>.</summary>
    public static int FeetY { get; private set; } = 150;
    /// <summary>Window pixels from the soles up to the top of her head (tallest standing animation): the free space she needs above an edge.</summary>
    public static int Headroom { get; private set; } = 250;

    static readonly string[] StandingAnimations = { "idle", "walk_side", "walkp_side", "turn_l", "turn_r" };

    public static Vector2I WindowSize { get; private set; } = new(160, 160);

    /// <summary>Clickable silhouette in window coordinates (unflipped).</summary>
    public static Vector2[] Hitbox { get; private set; } = System.Array.Empty<Vector2>();

    /// <summary>Animations whose opaque pixels define the clickable area (the standing ones, not the arms-up poses).</summary>
    static readonly HashSet<string> HitboxAnimations = new() { "idle", "walk" };

    // Swing: while she hangs from the pointer her whole body turns about the gripping hand, like a pendulum. A shader rotates the
    // frame with nearest-pixel sampling, so the pixels stay hard-edged (but are not on the art's own grid while it is turned).
    const string SwingShader = @"
shader_type canvas_item;
uniform float angle = 0.0;
uniform vec2 pivot = vec2(0.0);
uniform float glow = 0.0;
void fragment() {
    vec2 size = 1.0 / TEXTURE_PIXEL_SIZE;
    vec2 d = floor(UV * size) + 0.5 - pivot;
    float c = cos(angle);
    float s = sin(angle);
    vec2 src = pivot + vec2(d.x * c - d.y * s, d.x * s + d.y * c);   // where this pixel comes from before the body was turned
    vec2 uv = src * TEXTURE_PIXEL_SIZE;
    vec4 px = (uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0) ? vec4(0.0) : texture(TEXTURE, uv);
    px.rgb = mix(px.rgb, vec3(1.0), glow);                              // whitened while she goes into / comes out of the crystal
    COLOR = px;
}";

    readonly Dictionary<string, float> _reach = new();                         // per animation: furthest pixel from the frame's middle (window px)
    readonly Dictionary<string, Vector2[]> _sweepPoints = new();              // a hanging animation's pixels (window px), turned to make its region
    readonly Dictionary<string, List<Vector2[]>> _frameSweep = new();         // each frame's pixels (frame px), for the region while an animation has just changed
    Vector2[] _lastRegion = System.Array.Empty<Vector2>();
    readonly Dictionary<string, Vector2> _pivots = new();                      // gripping hand of each hanging animation (frame px)
    readonly Dictionary<string, (float Min, float Max)> _swingLimits = new(); // angles (radians) that keep the body inside the window
    ShaderMaterial _swingMaterial = null!;
    ShaderMaterial _swingMaterialEyes = null!;

    /// <summary>The angle now shown, in radians; positive swings her feet out to the right of her hand.</summary>
    public float Swing { get; private set; }

    /// <summary>The angles the current animation can turn through without leaving the window; (0, 0) when it cannot swing.</summary>
    public (float Min, float Max) SwingRange => _swingLimits.TryGetValue(_sprite.Animation.ToString(), out var r) ? r : (0f, 0f);

    /// <summary>Turns the body about her hand (clamped to <see cref="SwingRange"/>); 0 stands it straight.</summary>
    public void SetSwing(float angle)
    {
        var (min, max) = SwingRange;
        Swing = Math.Clamp(angle, min, max);
        ApplyTurn();
        if (_pivots.ContainsKey(_sprite.Animation.ToString())) ApplyHitbox();
    }

    // Lean: a standing, front-facing pose turns about her soles (hiding at the side of a window and leaning out around its edge).
    float _lean;

    /// <summary>The lean now shown, in radians; positive leans her head to the left (as seen on the screen).</summary>
    public float Lean => _lean;

    /// <summary>The widest lean that keeps her inside the window.</summary>
    public const float MaxLean = 0.55f;

    Vector2 LeanPivot => new((WindowSize.X / 2f - Margin) / PixelScale, (FeetY - Margin) / (float)PixelScale);      // her soles (frame px)

    /// <summary>Turns the whole standing body about her soles (the pixel-sampling shader of the swing); 0 stands it straight.</summary>
    public void SetLean(float angle)
    {
        angle = Math.Clamp(angle, -MaxLean, MaxLean);
        if (Mathf.IsEqualApprox(angle, _lean)) return;
        _lean = angle;
        ApplyTurn();
        if (!_pivots.ContainsKey(_sprite.Animation.ToString())) ApplyHitbox();
    }

    Vector2[]? _eyeCentres;      // [left, right] eye centres in frame px, found from the idle blink overlay

    /// <summary>Window px (x) to frame px.</summary>
    public static float FrameX(float windowX) => (windowX - Margin) / PixelScale;

    void FindEyes()
    {
        if (_eyeCentres != null || !_eyeFrames.TryGetValue(("idle", "closed"), out var lids) || lids.Count == 0) return;
        var img = lids[System.Linq.Enumerable.First(lids.Keys)].GetImage();
        var cols = new List<int>();
        for (var x = 0; x < img.GetWidth(); x++)
            for (var y = 0; y < img.GetHeight(); y++) if (img.GetPixel(x, y).A > 0f) { cols.Add(x); break; }
        if (cols.Count < 2) return;
        var split = 1;
        var gap = 0;
        for (var i = 1; i < cols.Count; i++) if (cols[i] - cols[i - 1] > gap) { gap = cols[i] - cols[i - 1]; split = i; }
        Vector2 Centre(int from, int to)
        {
            double sy = 0; var n = 0;
            for (var x = cols[from]; x <= cols[to]; x++)
                for (var y = 0; y < img.GetHeight(); y++) if (img.GetPixel(x, y).A > 0f) { sy += y + 0.5; n++; }
            return new Vector2((cols[from] + cols[to] + 1) / 2f, n > 0 ? (float)(sy / n) : 0f);
        }
        _eyeCentres = new[] { Centre(0, split - 1), Centre(split, cols.Count - 1) };
    }

    /// <summary>
    /// The smallest lean (radians, positive) that brings the eye nearest the edge past it: <paramref name="headLeft"/> = she leans to the left
    /// of the screen; <paramref name="edgeFrameX"/> = where the window's edge is, in frame px (see <see cref="FrameX"/>). At least half of that
    /// eye is then visible. Without eye art: a modest lean.
    /// </summary>
    public float MinLeanForEye(bool headLeft, float edgeFrameX)
    {
        FindEyes();
        if (_eyeCentres == null) return 0.25f;
        var eye = _eyeCentres[headLeft ? 0 : 1];
        for (var a = 0.02f; a <= MaxLean; a += 0.01f)
        {
            var q = Turned(eye, LeanPivot, headLeft ? a : -a);
            if (headLeft ? q.X <= edgeFrameX - 1f : q.X >= edgeFrameX + 1f) return a;
        }
        return MaxLean;
    }

    /// <summary>The shader shows the swing for the hanging animations and the lean for all others.</summary>
    void ApplyTurn()
    {
        var hanging = _pivots.TryGetValue(_sprite.Animation.ToString(), out var p);
        foreach (var m in new[] { _swingMaterial, _swingMaterialEyes })
        {
            m.SetShaderParameter("angle", hanging ? Swing : _lean);
            m.SetShaderParameter("pivot", hanging ? p : LeanPivot);
        }
        PlaceWings();
    }

    /// <summary>Squash (sy &lt; 1, sx &gt; 1) and stretch (sy &gt; 1, sx &lt; 1) about her soles, centred on the window. (1, 1) = normal.</summary>
    public void SetSquash(float sx, float sy)
    {
        var changed = Squash != new Vector2(sx, sy);
        Squash = new Vector2(sx, sy);
        var feet = new Vector2(WindowSize.X / 2f, FeetY);
        var home = new Vector2(Margin, Margin);
        var pos = feet + (home - feet) * Squash;
        var scale = new Vector2(PixelScale * sx, PixelScale * sy);
        if (Tumbling) return;                              // the tumble places and scales the sprite itself
        _sprite.Position = pos; _sprite.Scale = scale;
        _eyes.Position = pos; _eyes.Scale = scale;
        _faceSprite.Position = pos; _faceSprite.Scale = scale;
        SyncRig();
        if (changed) ApplyHitbox();                        // the visible region follows the squashed body, or the window would cut it off
    }

    public Vector2 Squash { get; private set; } = Vector2.One;

    // ---- Tumbling: the whole sprite turns about the middle of the window (rigid body, see BodyController.Tumble) -------------------
    // The window cannot turn, so the sprite turns inside it. The frame's middle is the window's middle, and the "fall" pose never
    // reaches further from it than TumbleRadius, so the window is big enough as it is; the click-through region is a circle around the
    // middle (a turning body needs no new region on every frame, and the region acts before the picture).

    /// <summary>The convex outline of the "fall" pose, in window pixels from the window's middle: the body that bounces about.</summary>
    public static Vector2[] TumbleHull { get; private set; } = System.Array.Empty<Vector2>();
    /// <summary>The furthest the tumbling body reaches from the window's middle (window pixels).</summary>
    public static float TumbleRadius { get; private set; } = 100f;

    public bool Tumbling { get; private set; }
    Sprite2D _halo = null!;
    float _tumbleGlow, _tumbleScale = 1f;

    /// <summary>Turns the body about the window's middle by <paramref name="angle"/> (radians, clockwise), at <paramref name="scale"/> of its size, whitened by <paramref name="glow"/> (0..1).</summary>
    public void SetTumble(float angle, float scale, float glow, Vector2 shift = default)
    {
        _hangOn = false;                                    // a plain turn: the arms of a hanging pose go with the body (see SetHang)
        var moved = shift != _tumbleShift;
        _tumbleShift = shift;
        TurnBody(angle, scale, glow);
        if (Tumbling && (moved || _regionDeferred)) ApplyHitbox();      // the region follows the body (the window itself has not been redrawn, only moved)
    }

    /// <summary>How far the window had to be slid back onto the monitors while she tumbles: the body is drawn that far from the window's middle.</summary>
    Vector2 _tumbleShift;
    Vector2 _shiftSeen;                                     // the shift the click-through circle was last made for

    void TurnBody(float angle, float scale, float glow)
    {
        if (!Tumbling)
        {
            Tumbling = true;
            _sprite.Centered = true;
            _eyes.Centered = true;
            _faceSprite.Centered = true;
            ApplyHitboxAfterDraw();                         // the circle replaces the region once the picture has had time to follow
        }
        var centre = new Vector2(WindowSize.X / 2f, WindowSize.Y / 2f) + _tumbleShift;
        var s = new Vector2(PixelScale * scale, PixelScale * scale);
        foreach (var n in new Node2D[] { _sprite, _eyes, _faceSprite }) { n.Position = centre; n.Rotation = angle; n.Scale = s; }
        _halo.Position = centre;
        _tumbleGlow = glow;
        _tumbleScale = scale;
        foreach (var m in new[] { _swingMaterial, _swingMaterialEyes }) m.SetShaderParameter("glow", glow);
        _halo.Visible = glow > 0.01f;
        _halo.Modulate = new Color(1, 1, 1, Mathf.Clamp(glow, 0f, 1f) * 0.9f);
        var haloRadius = Mathf.Min(TumbleRegionRadius, TumbleRadius * 1.25f * Mathf.Max(scale, 0.35f));
        _halo.Scale = Vector2.One * (haloRadius * 2f / 128f);
        SyncRig();
    }

    public float TumbleGlow => _tumbleGlow;
    public float TumbleScale => _tumbleScale;

    /// <summary>Radius of the circle that is the region while she tumbles: the body and the glow around it, inside the window.</summary>
    public static float TumbleRegionRadius => Mathf.Min(Mathf.Min(WindowSize.X, WindowSize.Y) / 2f - 2f, TumbleRadius * 1.25f + RegionPad);

    /// <summary>Back to standing orientation and size, no glow.</summary>
    public void EndTumble()
    {
        _hangOn = false;
        if (!Tumbling) return;
        Tumbling = false;
        _tumbleShift = Vector2.Zero;
        _shiftSeen = Vector2.Zero;
        _sprite.Centered = false;
        _eyes.Centered = false;
        _faceSprite.Centered = false;
        _sprite.Rotation = 0; _eyes.Rotation = 0; _faceSprite.Rotation = 0;
        _tumbleGlow = 0; _tumbleScale = 1f;
        foreach (var m in new[] { _swingMaterial, _swingMaterialEyes }) m.SetShaderParameter("glow", 0f);
        _halo.Visible = false;
        var sq = Squash;
        Squash = new Vector2(-1, -1);                       // force SetSquash to lay the sprite out again
        SetSquash(sq.X, sq.Y);
        ApplyHitboxAfterDraw();
    }

    /// <summary>True from the first <see cref="SetRoll"/> that turns her until <see cref="EndRoll"/>: the region is the tumble's circle meanwhile.</summary>
    public bool Rolling { get; private set; }
    /// <summary>How far she is turned by <see cref="SetRoll"/> right now (radians).</summary>
    public float Roll { get; private set; }

    /// <summary>
    /// Turns her whole standing figure about the window's middle: the body, the lids and face, and the arm rigs with what they
    /// hold (the tumble turns only the body picture; this is for a roll in the air with a weapon out). Call it after
    /// <see cref="SetSquash"/> and the pose; 0 = upright. The region becomes the tumble's circle until <see cref="EndRoll"/>.
    /// </summary>
    public void SetRoll(float angle)
    {
        if (Tumbling) return;
        if (!Rolling && Mathf.Abs(angle) > 0.001f)
        {
            Rolling = true;
            ApplyHitboxAfterDraw();                         // the circle replaces the outline once the picture has had time to follow
        }
        if (!Rolling) return;
        var sq = Squash;
        Squash = new Vector2(-1, -1);
        SetSquash(sq.X, sq.Y);                              // everything back where it stands, then turned
        Roll = angle;
        var c = new Vector2(WindowSize.X / 2f, WindowSize.Y / 2f);
        foreach (var n in new Node2D?[] { _sprite, _eyes, _faceSprite, Rig?.Back, Rig?.Front, Swinger?.Back, Swinger?.Front })
        {
            if (n == null) continue;
            n.Position = c + (n.Position - c).Rotated(angle);
            n.Rotation = angle;
        }
        PlaceWings();
    }

    /// <summary>Upright again, and her own outline is the region again.</summary>
    public void EndRoll()
    {
        if (!Rolling) return;
        SetRoll(0f);
        Rolling = false;
        Roll = 0f;
        ApplyHitbox();
    }

    Vector2[] TumbleCircle()
    {
        var c = new Vector2(WindowSize.X / 2f, WindowSize.Y / 2f) + (Tumbling ? _tumbleShift : Vector2.Zero);
        var r = Mathf.Min(Mathf.Min(WindowSize.X, WindowSize.Y) / 2f - 2f,
            Mathf.Max(TumbleRegionRadius, (_reach.TryGetValue(_sprite.Animation.ToString(), out var reach) ? reach : 0f) + RegionPad));
        var pts = new Vector2[28];
        for (var i = 0; i < pts.Length; i++) pts[i] = c + new Vector2(Mathf.Cos(i * Mathf.Tau / pts.Length), Mathf.Sin(i * Mathf.Tau / pts.Length)) * r;
        return pts;
    }

    /// <summary>In the armless side view what she holds is in her near hand (she is tossing it), not in the far one.</summary>
    public bool HoldsNear { get; set; }

    /// <summary>
    /// Where the hand that can hold the pointer is in the window right now: the walk's arm swing (mirrored when she faces right), the free
    /// arm while she hangs by the other, her far hand while she aims, a raised hand while she falls (turned with her). False for animations
    /// without hand data.
    /// </summary>
    public bool TryGetHand(out Vector2 inWindow)
    {
        inWindow = Vector2.Zero;
        var name = _sprite.Animation.ToString();
        if (FreeArm(name) is { } arm)
        {
            inWindow = FrameNow(arm.Shoulder) + ((FreeHandTip - arm.Pivot) * _sprite.Scale).Rotated(FreeArmAngle(arm));
            return true;
        }
        if (name.StartsWith("shootbody") && Rig is { Loaded: true } rig) { inWindow = RigPointInWindow(HoldsNear ? rig.NearHand : rig.FarHand); return true; }
        if (!_hands.TryGetValue(name, out var list) || list.Length == 0) return false;
        var p = list[Math.Clamp(_sprite.Frame, 0, list.Length - 1)];
        if (_sprite.Centered) { inWindow = FrameNow(p); return true; }      // falling or tumbling: the picture is turned about its middle
        var w = _sprite.Position + p * _sprite.Scale;
        inWindow = _sprite.FlipH && IsSide(name) ? new Vector2(WindowSize.X - w.X, w.Y) : w;
        return true;
    }

    /// <summary>The bow arm, draw arm and bow (null if the art has none). Visible only while a "shootbody" animation plays.</summary>
    public BowRig? Rig { get; private set; }

    /// <summary>Her arms and a two-handed tool (null if the art has none). Visible only while a "swingbody" animation plays.</summary>
    public SwingRig? Swinger { get; private set; }
    /// <summary>How the weapons she forges are held and swung (data; the arms are the swing rig's).</summary>
    public WieldRig? Wielder { get; private set; }

    /// <summary>Lays the rigs' layers over the sprite the same way the sprite itself is placed (position, scale, mirrored for facing right).</summary>
    public void SyncRig()
    {
        PlaceHalo();
        LayoutHang();
        PlaceWings();
        if (Rig == null && Swinger == null) return;
        var name = _sprite.Animation.ToString();
        if (Rig != null) Rig.Visible = name.StartsWith("shootbody");
        if (Swinger != null) Swinger.Visible = name.StartsWith("swingbody");
        var s = _sprite.Scale;
        var mirrored = _sprite.FlipH && IsSide(name);
        var w = _sprite.SpriteFrames.GetFrameTexture(name, 0).GetWidth();
        foreach (var layer in new[] { Rig?.Back, Rig?.Front, Swinger?.Back, Swinger?.Front })
        {
            if (layer == null) continue;
            layer.Scale = new Vector2(mirrored ? -s.X : s.X, s.Y);
            layer.Position = new Vector2(_sprite.Position.X + (mirrored ? w * s.X : 0f), _sprite.Position.Y);
        }
    }

    /// <summary>Shows one swing pose: the body frame it asks for (the animation stands still on it) and the arms and tool.</summary>
    public void ShowSwing(SwingRig.Pose pose)
    {
        if (Swinger == null) return;
        var name = _sprite.Animation.ToString();
        if (name.StartsWith("swingbody"))
        {
            _sprite.Pause();
            _sprite.Frame = Math.Clamp(pose.Frame, 0, _sprite.SpriteFrames.GetFrameCount(name) - 1);
        }
        Swinger.Apply(pose);
    }

    /// <summary>A point of the frame (frame px, facing left) in window pixels, unsquashed.</summary>
    public static Vector2 FrameToWindow(Vector2 framePoint) => framePoint * PixelScale + new Vector2(Margin, Margin);

    /// <summary>The row of the frame that touches the ground (frame px).</summary>
    public float FeetRow => (FeetY - Margin) / (float)PixelScale;

    /// <summary>Where the arrow's head is in the window (the rig must be updated first).</summary>
    public Vector2 RigArrowTipInWindow() => Rig == null ? Vector2.Zero : Rig.Front.Position + Rig.Front.Scale * Rig.ArrowTip;

    /// <summary>A point of the rig (frame pixels, as drawn facing left) in the window, mirrored with her.</summary>
    public Vector2 RigPointInWindow(Vector2 framePoint) => Rig == null ? Vector2.Zero : Rig.Front.Position + Rig.Front.Scale * framePoint;

    /// <summary>Screen pixels per art pixel, and where the art lives, for windows that draw her things beside her (the claw line).</summary>
    public static float ArtScale => PixelScale;
    public static string ArtDir => SpriteDir;

    static Vector2 Turned(Vector2 p, Vector2 pivot, float angle)
    {
        var d = p - pivot;
        return pivot + new Vector2(d.X * Mathf.Cos(angle) + d.Y * Mathf.Sin(angle), -d.X * Mathf.Sin(angle) + d.Y * Mathf.Cos(angle));
    }

    readonly Dictionary<string, Vector2I> _anchors = new();
    readonly Dictionary<string, Vector2[]> _hands = new();       // per frame: where the near hand's tip is (frame pixels, facing left)
    readonly Dictionary<string, Vector2[]> _hulls = new();
    readonly Dictionary<string, Vector2> _holds = new();        // where a pose holds something up (frame px), animations.json "hold"
    bool _backwards;                                            // a one-shot animation is playing backwards

    /// <summary>Where, in window pixels, a pose holds something up (the middle of its bottom edge), from animations.json "hold".</summary>
    public bool TryGetHold(string animation, out Vector2 inWindow)
    {
        inWindow = _holds.TryGetValue(animation, out var p) ? FrameToWindow(p) : Vector2.Zero;
        return _holds.ContainsKey(animation);
    }
    AnimatedSprite2D _sprite = null!;

    readonly Dictionary<string, float> _speeds = new();
    readonly Dictionary<string, int> _turnFrames = new();

    // Blinking. Eye overlays (eye-<animation>-<half|closed>_NN.png) hold only the pixels that differ from the open-eyed
    // frame; they are laid over the body. A one-shot timer steps through each blink, so nothing runs between blinks.
    record EyeProfile(string Rest, float Min, float Max, float Double, float Slow, float Peek);
    readonly Dictionary<string, EyeProfile> _eyeProfiles = new();
    readonly Dictionary<(string Animation, string State), SortedDictionary<int, Texture2D>> _eyeFrames = new();
    readonly Queue<(string State, float Seconds)> _eyeSteps = new();
    Sprite2D _eyes = null!;
    Timer _eyeTimer = null!;
    string _eyeState = "open";

    /// <summary>Lid state shown right now: "open", "half" or "closed".</summary>
    public string EyeState => _eyeState;

    /// <summary>How many times the lids have closed since the start (for the self-test).</summary>
    public static int BlinkCount { get; private set; }

    public bool HasAnimation(string name) => _sprite.SpriteFrames.HasAnimation(name);

    /// <summary>The animation that is playing (a plain-faced twin counts as the animation it stands in for, see PlayingRaw).</summary>
    public string Current => Logical(_sprite.Animation.ToString());

    /// <summary>For the motion recorder: what the sprite node shows right now, tab-separated (see <see cref="DebugStateColumns"/>).</summary>
    public string DebugState => $"{_sprite.Animation}	{_sprite.Frame}	{(_sprite.FlipH ? 1 : 0)}	{_sprite.Position.X:0.##}	{_sprite.Position.Y:0.##}	{_sprite.Scale.X:0.###}	{_sprite.Scale.Y:0.###}	{_sprite.Rotation:0.###}	{_sprite.SpeedScale:0.##}	{Swing:0.###}";
    public const string DebugStateColumns = "anim	frame	flip	sprite_x	sprite_y	scale_x	scale_y	rot	playback	swing";

    /// <summary>True while a side view is mirrored to face right.</summary>
    public bool FacingRight => _sprite.FlipH;

    /// <summary>Direction she was last told to travel (even while a front-facing animation plays).</summary>
    public bool WantsRight => _faceRight;

    /// <summary>True if blink overlays exist for this animation and lid state ("half" or "closed").</summary>
    public bool HasLids(string animation, string state) => _eyeFrames.ContainsKey((animation, state));

    /// <summary>
    /// Ground speed (window px/s) at which the animation's feet do not slide, from animations.json "speed"; the walk
    /// cycle's stride and timing fix it. Falls back to <paramref name="fallback"/>.
    /// </summary>
    public float SpeedOf(string animation, float fallback) => _speeds.TryGetValue(animation, out var s) ? s : fallback;

    /// <summary>Where, in window pixels, a pose holds something (the cursor), from animations.json "anchor".</summary>
    public bool TryGetAnchor(string animation, out Vector2I anchor) => _anchors.TryGetValue(animation, out anchor);

    /// <summary>Reads all frames and computes window size, feet line and hitbox. Call before adding to the tree.</summary>
    public void Load()
    {
        var frames = new SpriteFrames();
        frames.RemoveAnimation("default");

        var config = Json.ParseString(FileAccess.GetFileAsString($"{SpriteDir}/animations.json")).AsGodotDictionary();
        var byAnimation = new SortedDictionary<string, SortedDictionary<int, Texture2D>>();
        var pattern = new Regex(@"^(?<anim>[A-Za-z0-9_]+)_(?<n>\d+)\.png$");
        var eyePattern = new Regex(@"^eye-(?<anim>[A-Za-z0-9_]+)-(?<state>[a-z]+)_(?<n>\d+)\.png$");
        foreach (var file in DirAccess.GetFilesAt(SpriteDir))
        {
            var e = eyePattern.Match(file);
            if (e.Success)
            {
                var key = (e.Groups["anim"].Value, e.Groups["state"].Value);
                if (!_eyeFrames.TryGetValue(key, out var lids)) _eyeFrames[key] = lids = new();
                lids[int.Parse(e.Groups["n"].Value)] = GD.Load<Texture2D>($"{SpriteDir}/{file}");
                if (!_ownEyes.TryGetValue(key, out var ownLids)) _ownEyes[key] = ownLids = new();
                ownLids[int.Parse(e.Groups["n"].Value)] = (file, lids[int.Parse(e.Groups["n"].Value)]);
                continue;
            }
            var m = pattern.Match(file);
            if (!m.Success || m.Groups["anim"].Value.StartsWith("bowpart") || m.Groups["anim"].Value.StartsWith("hangpart") || m.Groups["anim"].Value.StartsWith("hookpart") || m.Groups["anim"].Value.StartsWith("swingtool") || m.Groups["anim"].Value.StartsWith("pouchpart") || m.Groups["anim"].Value.StartsWith("find_") || m.Groups["anim"].Value.StartsWith("napplush_")) continue;      // (the rig loads its own parts)
            var anim = m.Groups["anim"].Value;
            if (!byAnimation.TryGetValue(anim, out var list)) byAnimation[anim] = list = new();
            list[int.Parse(m.Groups["n"].Value)] = GD.Load<Texture2D>($"{SpriteDir}/{anim}_{m.Groups["n"].Value}.png");
            if (!_ownFrames.TryGetValue(anim, out var own)) _ownFrames[anim] = own = new();
            own[int.Parse(m.Groups["n"].Value)] = (file, list[int.Parse(m.Groups["n"].Value)]);
        }

        if (config.ContainsKey("swing_rig") && config.ContainsKey("bow_rig"))
        {
            var swinger = new SwingRig(SpriteDir, config["bow_rig"].AsGodotDictionary(), config["swing_rig"].AsGodotDictionary());
            if (swinger.Loaded) Swinger = swinger;
        }

        var size = Vector2I.Zero;
        foreach (var (anim, list) in byAnimation)
        {
            frames.AddAnimation(anim);
            var cfg = config.ContainsKey(anim) ? config[anim].AsGodotDictionary() : new Godot.Collections.Dictionary();
            frames.SetAnimationSpeed(anim, cfg.ContainsKey("fps") ? (float)cfg["fps"].AsDouble() : 8f);
            frames.SetAnimationLoop(anim, !cfg.ContainsKey("loop") || cfg["loop"].AsBool());
            if (cfg.ContainsKey("speed")) _speeds[anim] = (float)cfg["speed"].AsDouble();
            if (cfg.ContainsKey("turn_frame")) _turnFrames[anim] = (int)cfg["turn_frame"].AsDouble();
            if (cfg.ContainsKey("eyes"))
            {
                var eyes = cfg["eyes"].AsGodotDictionary();
                float Num(string k, float fallback) => eyes.ContainsKey(k) ? (float)eyes[k].AsDouble() : fallback;
                _eyeProfiles[anim] = new EyeProfile(eyes.ContainsKey("rest") ? eyes["rest"].AsString() : "open",
                    Num("min", 2.5f), Num("max", 6f), Num("double", 0f), Num("slow", 0f), Num("peek", 0f));
            }
            if (cfg.ContainsKey("hands"))
            {
                var hs = cfg["hands"].AsGodotArray();
                var arr = new Vector2[hs.Count];
                for (var i = 0; i < hs.Count; i++) { var a = hs[i].AsGodotArray(); arr[i] = new Vector2((float)a[0].AsDouble(), (float)a[1].AsDouble()); }
                _hands[anim] = arr;
            }
            if (cfg.ContainsKey("zzz"))
            {
                var a = cfg["zzz"].AsGodotArray();
                _zzzAt[anim] = new Vector2((float)a[0].AsDouble(), (float)a[1].AsDouble());
            }
            if (cfg.ContainsKey("plush")) ReadNapPlush(cfg["plush"].AsGodotDictionary());
            if (cfg.ContainsKey("hold"))
            {
                var a = cfg["hold"].AsGodotArray();
                _holds[anim] = new Vector2((float)a[0].AsDouble(), (float)a[1].AsDouble());
            }
            if (cfg.ContainsKey("anchor"))
            {
                var a = cfg["anchor"].AsGodotArray();
                _pivots[anim] = new Vector2((float)a[0].AsDouble(), (float)a[1].AsDouble());
                _anchors[anim] = new Vector2I(Margin + Mathf.RoundToInt(a[0].AsDouble() * PixelScale), Margin + Mathf.RoundToInt(a[1].AsDouble() * PixelScale));
            }
            var durations = cfg.ContainsKey("durations") ? cfg["durations"].AsGodotArray() : null;     // relative frame lengths
            var frameNo = 0;
            foreach (var tex in list.Values)
            {
                frames.AddFrame(anim, tex, durations != null && frameNo < durations.Count ? (float)durations[frameNo].AsDouble() : 1f);
                frameNo++;
                size = new Vector2I(Mathf.Max(size.X, tex.GetWidth()), Mathf.Max(size.Y, tex.GetHeight()));
            }
        }
        _frames = frames;
        _config = config;
        _frameSize = size;

        WindowSize = new Vector2I(Mathf.RoundToInt(size.X * PixelScale) + 2 * Margin, Mathf.RoundToInt(size.Y * PixelScale) + 2 * Margin);
        // The row that touches the ground or a window's top edge: the last pixel row (the outline under the soles), unless the
        // art says otherwise ("feet_row": sitting frames hang their legs below it).
        FeetY = Margin + Mathf.RoundToInt((config.ContainsKey("feet_row") ? (int)config["feet_row"].AsDouble() : size.Y - 1) * PixelScale);
        ReadHang(config);
        Measure();

        _sprite = new AnimatedSprite2D
        {
            SpriteFrames = frames,
            Centered = false,
            Position = new Vector2(Margin, Margin),
            Scale = new Vector2(PixelScale, PixelScale),
            TextureFilter = TextureFilterEnum.Nearest,
        };
        if (config.ContainsKey("bow_rig"))
        {
            Rig = new BowRig(SpriteDir, config["bow_rig"].AsGodotDictionary());
            if (config.ContainsKey("hook_rig")) Rig.LoadHook(SpriteDir, config["hook_rig"].AsGodotDictionary());
            if (config.ContainsKey("pouch_rig")) Rig.LoadPouch(SpriteDir, config["pouch_rig"].AsGodotDictionary());
            if (Swinger != null) foreach (var (tool, picture, grip) in Swinger.Tools) Rig.AddPouchItem(tool, picture, grip);
            AddChild(Rig.Back);                                            // the far arm goes behind the body...
        }
        if (Swinger != null) AddChild(Swinger.Back);
        var haloGradient = new Gradient();
        haloGradient.SetColor(0, new Color(1, 1, 1, 1f));
        haloGradient.SetColor(1, new Color(1, 1, 1, 0f));
        _halo = new Sprite2D
        {
            Texture = new GradientTexture2D { Gradient = haloGradient, Fill = GradientTexture2D.FillEnum.Radial, FillFrom = new Vector2(0.5f, 0.5f), FillTo = new Vector2(1f, 0.5f), Width = 128, Height = 128 },
            Centered = true,
            Position = new Vector2(WindowSize.X / 2f, WindowSize.Y / 2f),
            Visible = false,
        };
        AddChild(_halo);                                                   // the glow goes behind the body
        AddChild(_hangBack);                                               // the arms she hangs by pass behind her
        AddChild(_sprite);
        _sprite.AnimationFinished += () =>
        {
            var done = _onDone;
            _onDone = null;
            done?.Invoke();
        };
        _eyes = new Sprite2D
        {
            Centered = false,
            Position = new Vector2(Margin, Margin),
            Scale = new Vector2(PixelScale, PixelScale),
            TextureFilter = TextureFilterEnum.Nearest,
            Visible = false,
        };
        AddChild(_eyes);
        LoadFaces(config);                                                 // the face goes over the lids, under what she holds
        AddChild(_hangFront);                                              // a limp arm hangs in front of her body
        if (Rig != null) AddChild(Rig.Front);                              // ...the near arm and the bow in front of it
        if (Swinger != null) AddChild(Swinger.Front);
        LoadDig();                                                         // what she digs up goes over everything
        LoadNap();
        ReadHangs(config);
        if (config.ContainsKey("wield_rig")) Wielder = new WieldRig(config["wield_rig"].AsGodotDictionary());
        if (Swinger != null && Wielder != null) Swinger.FreeHand = Wielder.FreeHand;
        var shader = new Shader { Code = SwingShader };
        _swingMaterial = new ShaderMaterial { Shader = shader };
        _swingMaterialEyes = new ShaderMaterial { Shader = shader };
        _sprite.Material = _swingMaterial;
        _eyes.Material = _swingMaterialEyes;
        _faceSprite.Material = _swingMaterialEyes;                        // same size, same turn
        _eyeTimer = new Timer { OneShot = true };
        AddChild(_eyeTimer);
    }

    SpriteFrames _frames = null!;
    Godot.Collections.Dictionary _config = null!;
    Vector2I _frameSize;

    /// <summary>
    /// Works out everything that depends on the pictures themselves: each animation's outline (the window's region), how far it
    /// reaches, how far a hanging pose can turn, the headroom she needs and the body that tumbles. Run again when she changes clothes
    /// (a hat makes her taller and wider).
    /// </summary>
    void Measure()
    {
        var frames = _frames;
        var config = _config;
        var size = _frameSize;
        var points = new List<Vector2>();
        var topRow = int.MaxValue;
        foreach (var name in frames.GetAnimationNames())
        {
            var anim = name.ToString();
            var animPoints = new List<Vector2>();
            var framePoints = new List<Vector2>();
            var perFrame = new List<Vector2[]>();
            for (var f = 0; f < frames.GetFrameCount(anim); f++)
            {
                var tex = frames.GetFrameTexture(anim, f);
                var img = tex.GetImage();
                var thisFrame = new List<Vector2>();
                if (Array.IndexOf(StandingAnimations, anim) >= 0)
                {
                    var top = 0;                                      // first row with an opaque pixel
                    for (; top < img.GetHeight(); top++)
                    {
                        var any = false;
                        for (var x = 0; x < img.GetWidth() && !any; x++) any = img.GetPixel(x, top).A > 0.5f;
                        if (any) break;
                    }
                    topRow = Math.Min(topRow, top);
                }
                for (var y = 0; y < img.GetHeight(); y += 2)
                    for (var x = 0; x < img.GetWidth(); x += 2)
                        if (img.GetPixel(x, y).A > 0.5f)
                        {
                            animPoints.Add(new Vector2(x * PixelScale + Margin, y * PixelScale + Margin));
                            thisFrame.Add(new Vector2(x + 0.5f, y + 0.5f));
                            framePoints.Add(new Vector2(x + 0.5f, y + 0.5f));
                        }
                perFrame.Add(thisFrame.ToArray());
            }
            if (HangPoseOf(anim) is { } hangPose)
            {
                // the arms she hangs by are separate pictures that turn about her shoulders: room for them in every region
                var ring = new Vector2[24];
                for (var k = 0; k < ring.Length; k++)
                    ring[k] = hangPose.Pivot + new Vector2(Mathf.Cos(k * Mathf.Tau / ring.Length), Mathf.Sin(k * Mathf.Tau / ring.Length)) * hangPose.Reach;
                foreach (var q in ring) animPoints.Add(new Vector2(q.X * PixelScale + Margin, q.Y * PixelScale + Margin));
                framePoints.AddRange(ring);
                for (var f = 0; f < perFrame.Count; f++)
                {
                    var with = new List<Vector2>(perFrame[f]);
                    with.AddRange(ring);
                    perFrame[f] = with.ToArray();
                }
            }
            _frameSweep[anim] = perFrame;
            _frameOutlines.Clear();
            {
                // how far the pose reaches from the frame's middle (window px): the circle region while she turns must cover it
                var mid = new Vector2(size.X / 2f, size.Y / 2f);
                var far = 0f;
                foreach (var pt in framePoints) far = Mathf.Max(far, (pt - mid).Length() * PixelScale);
                _reach[anim] = far;
            }
            // The click-through region is also what the window shows: anything outside it is cut off. So every
            // animation gets its own region covering all of its frames.
            if (_pivots.TryGetValue(anim, out var pivot) && framePoints.Count > 0)
            {
                // the largest turns either way that keep every point of every frame inside the frame, and the region they sweep
                var w = size.X;
                var h = size.Y;
                bool Fits(float angle)
                {
                    foreach (var pt in framePoints)
                    {
                        var q = Turned(pt, pivot, angle);
                        if (q.X < 1.5f || q.X > w - 1.5f || q.Y < 1.5f || q.Y > h - 1.5f) return false;
                    }
                    return true;
                }
                float Reach(float sign)
                {
                    float lo = 0, hi = 1.0f;
                    for (var i = 0; i < 14; i++)
                    {
                        var mid = (lo + hi) / 2;
                        if (Fits(sign * mid)) lo = mid; else hi = mid;
                    }
                    return sign * lo;
                }
                var range = (Min: Reach(-1), Max: Reach(1));
                _swingLimits[anim] = range;
                _sweepPoints[anim] = animPoints.ToArray();      // the click-through region follows the turn (see ApplyHitbox)
            }
            if (anim.StartsWith("shootbody") && config.ContainsKey("bow_rig"))
            {
                // the arms and the bow turn through a circle around her shoulder: the window must show all of it
                var rc = config["bow_rig"].AsGodotDictionary();
                var s = rc["near_shoulder"].AsGodotArray();
                var arm = (float)(rc["upper"].AsDouble() + rc["fore"].AsDouble() + rc["hand"].AsDouble());
                var reach = arm + (float)rc["bow_half"].AsDouble() + 5f;                    // the bow's tips curl a little past the string's ends
                if (rc.ContainsKey("arrows"))                                               // the arrow on the string reaches further than the bow
                    foreach (var (_, a) in rc["arrows"].AsGodotDictionary())
                        reach = Math.Max(reach, arm + (float)a.AsGodotDictionary()["len"].AsDouble() + 2f);
                if (config.ContainsKey("hook_rig"))
                {
                    // the claw line is held out further than the bow: from her grip to the tip of its head
                    var hc = config["hook_rig"].AsGodotDictionary();
                    var hookLength = (float)(hc["grip"].AsGodotArray()[0].AsDouble() - hc["tip"].AsGodotArray()[0].AsDouble());
                    reach = Math.Max(reach, (float)(rc["upper"].AsDouble() + rc["fore"].AsDouble() + rc["hand"].AsDouble()) + hookLength + 3f);
                }
                if (Swinger != null && config.ContainsKey("pouch_rig"))
                {
                    // a swing tool comes out of the pouch too and is longer than the bow: the pose its fetch ends in, held out
                    var items = config["pouch_rig"].AsGodotDictionary()["items"].AsGodotDictionary();
                    foreach (var (tool, picture, grip) in Swinger.Tools)
                    {
                        if (!items.ContainsKey(tool)) continue;
                        var keys = items[tool].AsGodotDictionary()["left"].AsGodotArray();
                        var last = keys[keys.Count - 1].AsGodotDictionary();
                        var at = last["near"].AsGodotArray();
                        var hand = new Vector2((float)at[0].AsDouble(), (float)at[1].AsDouble());
                        var turn = Mathf.DegToRad((float)last["angle"].AsDouble());
                        var sz = picture.GetSize();
                        foreach (var c in new[] { Vector2.Zero, new Vector2(sz.X, 0), sz, new Vector2(0, sz.Y) })
                        {
                            var q = hand + (c - grip).Rotated(turn);
                            animPoints.Add(new Vector2(q.X * PixelScale + Margin, q.Y * PixelScale + Margin));
                        }
                    }
                }
                for (var k = 0; k < 32; k++)
                {
                    var ang = k * Mathf.Tau / 32f;
                    animPoints.Add(new Vector2(((float)s[0].AsDouble() + reach * Mathf.Cos(ang)) * PixelScale + Margin, ((float)s[1].AsDouble() + reach * Mathf.Sin(ang)) * PixelScale + Margin));
                }
            }
            if (anim.StartsWith("swingbody") && Swinger != null)
                foreach (var q in Swinger.SweepPoints())                                   // the tool swings far outside the body
                    animPoints.Add(new Vector2(q.X * PixelScale + Margin, q.Y * PixelScale + Margin));
            _hulls[anim] = Geometry2D.ConvexHull(animPoints.ToArray());
            if (HitboxAnimations.Contains(anim)) points.AddRange(animPoints);
        }

        Headroom = FeetY - (Margin + Mathf.RoundToInt(Math.Min(topRow, size.Y) * PixelScale));
        Hitbox = Geometry2D.ConvexHull(points.ToArray());
        ComputeTumbleHull(frames, size);
    }

    /// <summary>The body that tumbles is the "fall" pose (the sprite's frame is centred on the window): its outline, relative to the middle.</summary>
    static void ComputeTumbleHull(SpriteFrames frames, Vector2I size)
    {
        var anim = frames.HasAnimation("fall") ? "fall" : "idle";
        var pts = new List<Vector2>();
        for (var f = 0; f < frames.GetFrameCount(anim); f++)
        {
            var img = frames.GetFrameTexture(anim, f).GetImage();
            for (var y = 0; y < img.GetHeight(); y += 2)
                for (var x = 0; x < img.GetWidth(); x += 2)
                    if (img.GetPixel(x, y).A > 0.5f)
                        pts.Add(new Vector2(x + 0.5f - img.GetWidth() / 2f, y + 0.5f - img.GetHeight() / 2f) * PixelScale);
        }
        TumbleHull = Geometry2D.ConvexHull(pts.ToArray());
        var r = 0f;
        foreach (var p in TumbleHull) r = Mathf.Max(r, p.Length());
        TumbleRadius = r;
    }

    public override void _Ready()
    {
        Position = Vector2.Zero;
        Size = WindowSize; // parent is a plain Node, so anchors would have nothing to resolve against
        MouseFilter = MouseFilterEnum.Stop;
        _sprite.AnimationFinished += () =>
        {
            var name = _sprite.Animation.ToString();
            if (name.EndsWith("_start") && !_backwards) Play(name[..^"_start".Length]);   // the reach finishes, then she hangs on
        };
        _sprite.FrameChanged += ShowEyes;
        _sprite.FrameChanged += () => { if (_hangOn) SetHang(_hangSwing, _hangDangle, _hangLimp, _tumbleShift, true); else LayoutHang(); };
        _sprite.FrameChanged += () => { if (_regionDeferred) ApplyHitbox(); };
        _eyeTimer.Timeout += NextEyeStep;
        Play("idle");
        ApplyHitbox();
    }

    /// <summary>Starts the blinking that belongs to the animation now playing (none for animations without an "eyes" entry).</summary>
    void RestartEyes()
    {
        _eyeSteps.Clear();
        _eyeTimer.Stop();
        if (LidsPaused) _eyeState = "open";                 // a face with eyes of its own: no lids, no blinking
        else if (_eyeProfiles.TryGetValue(_sprite.Animation.ToString(), out var p))
        {
            _eyeState = p.Rest;
            _eyeTimer.Start(GD.RandRange(p.Min, p.Max));
        }
        else _eyeState = "open";
        ShowEyes();
    }

    /// <summary>Timer tick: show the next lid position of the blink in progress, or plan a new blink.</summary>
    void NextEyeStep()
    {
        if (!_eyeProfiles.TryGetValue(_sprite.Animation.ToString(), out var p)) return;
        if (_eyeSteps.Count == 0) PlanBlink(p);
        var (state, seconds) = _eyeSteps.Dequeue();
        _eyeState = state;
        if (state == "closed") BlinkCount++;
        ShowEyes();
        _eyeTimer.Start(seconds);
    }

    void PlanBlink(EyeProfile p)
    {
        var pause = (float)GD.RandRange(p.Min, p.Max);
        if (p.Rest == "half")
        {
            // Lowered lids (hanging on): now and then she opens her eyes wide for a moment, otherwise she squeezes them shut.
            if (GD.Randf() < p.Peek)
                _eyeSteps.Enqueue(("open", (float)GD.RandRange(0.6, 1.4)));
            else
            {
                _eyeSteps.Enqueue(("closed", 0.12f));
                if (GD.Randf() < p.Double) { _eyeSteps.Enqueue(("half", 0.12f)); _eyeSteps.Enqueue(("closed", 0.12f)); }
            }
        }
        else if (GD.Randf() < p.Slow)
        {
            // a slow, sleepy blink
            _eyeSteps.Enqueue(("half", 0.14f)); _eyeSteps.Enqueue(("closed", 0.32f)); _eyeSteps.Enqueue(("half", 0.16f));
        }
        else
        {
            var blinks = GD.Randf() < p.Double ? 2 : 1;
            for (var i = 0; i < blinks; i++)
            {
                _eyeSteps.Enqueue(("half", 0.05f)); _eyeSteps.Enqueue(("closed", 0.08f)); _eyeSteps.Enqueue(("half", 0.06f));
                if (i + 1 < blinks) _eyeSteps.Enqueue((p.Rest, 0.12f));
            }
        }
        _eyeSteps.Enqueue((p.Rest, pause));
    }

    /// <summary>Puts the lid overlay for the current animation frame over the body (nothing when the eyes are open).</summary>
    void ShowEyes()
    {
        Texture2D? tex = null;
        if (_eyeState != "open" && _eyeFrames.TryGetValue((_sprite.Animation.ToString(), _eyeState), out var lids))
            lids.TryGetValue(_sprite.Frame, out tex);
        _eyes.Texture = tex;
        _eyes.FlipH = _sprite.FlipH;
        _eyes.Visible = tex != null;
        ShowFace();
    }

    /// <summary>Stops the animation and the blinking (she is hidden), so nothing runs until <see cref="Resume"/>.</summary>
    public void Pause()
    {
        _sprite.Pause();
        _eyeTimer.Stop();
        _eyeSteps.Clear();
    }

    /// <summary>Holds the current frame (a pose in mid-air); the next Play() carries on.</summary>
    public void Freeze() => _sprite.Pause();

    public void Resume()
    {
        _sprite.Play();
        RestartEyes();
    }

    /// <summary>True while the animation runs (false while she is hidden).</summary>
    public bool Animating => _sprite.IsPlaying();

    bool _faceRight;

    /// <summary>Side-view animations (named *_side) are drawn facing left and mirrored to face right.</summary>
    /// <summary>Playback speed of every animation (1 = as drawn): she hurries by playing the walk faster.</summary>
    public void SetPlaybackScale(float scale) { _playbackScale = scale; _sprite.SpeedScale = scale; }
    float _playbackScale = 1f;

    /// <summary>A side-view animation (walk, turn pose...) is showing.</summary>
    public bool IsSideAnimation => IsSide(_sprite.Animation.ToString());

    static bool IsSide(string animation) => animation.EndsWith("_side");

    /// <summary>Length in seconds of an animation played once at normal speed (its frame lengths over its fps).</summary>
    public double AnimationSeconds(string animation)
    {
        if (!HasAnimation(animation)) return 0;
        var frames = _sprite.SpriteFrames;
        double total = 0;
        for (var i = 0; i < frames.GetFrameCount(animation); i++) total += frames.GetFrameDuration(animation, i);
        return total / frames.GetAnimationSpeed(animation);
    }

    /// <summary>The frame of a walk that looks most like the last pose of the turn (the walk starts and ends there).</summary>
    public int TurnFrame(string animation) => _turnFrames.TryGetValue(animation, out var f) ? f : 0;

    /// <summary>Plays an animation starting at <paramref name="frame"/>.</summary>
    public void PlayFrom(string animation, int frame)
    {
        Play(animation);
        if (_sprite.Animation == animation)
            _sprite.SetFrameAndProgress(Math.Clamp(frame, 0, _sprite.SpriteFrames.GetFrameCount(animation) - 1), 0f);
        RestartEyes();
    }

    Action? _onDone;

    /// <summary>
    /// Plays a one-shot animation (a turn) forwards or backwards, at <paramref name="speedScale"/>, and calls
    /// <paramref name="done"/> when it has run to its end. Any other Play() cancels the callback.
    /// </summary>
    public void PlayOnce(string animation, bool backwards, Action done, float speedScale = 1f)
    {
        _onDone = null;
        _sprite.FlipH = false;
        _eyes.Visible = false;
        _sprite.SpeedScale = speedScale;
        _onDone = done;
        _backwards = backwards;
        if (backwards) _sprite.PlayBackwards(animation); else _sprite.Play(animation);
        SyncRig();
        SetSwing(0);
        RestartEyes();
        ApplyHitboxAfterDraw();
    }

    public void Play(string animation)
    {
        animation = WithFace(animation);
        if (!HasAnimation(animation) || _sprite.Animation == animation && _sprite.IsPlaying()) return;
        _onDone = null;
        _backwards = false;
        _sprite.SpeedScale = _playbackScale;
        _sprite.FlipH = _faceRight && IsSide(animation);
        _sprite.Play(animation);
        SyncRig();
        SetSwing(_pivots.ContainsKey(animation) ? Swing : 0);      // hanging animations keep the lean they had
        RestartEyes();
        ApplyHitboxAfterDraw();
    }

    /// <summary>
    /// Direction of travel. Only the side-view animations are mirrored (the front-facing art is not symmetric: tail,
    /// pouch), so this takes effect while a side animation plays.
    /// </summary>
    public void Face(bool right)
    {
        _faceRight = right;
        var name = _sprite.Animation.ToString();
        if (!IsSide(name)) return;
        _sprite.FlipH = right;
        _eyes.FlipH = right;
        SyncRig();
        ApplyHitbox();
    }

    /// <summary>
    /// Clickable AND visible region of the animation that is playing (the window shows only what is inside it): the
    /// standing hull for idle and walk, each other animation's own hull, mirrored when a side view faces right.
    /// </summary>
    bool _holdRegion;

    /// <summary>
    /// While held, the window's visible region is a tiny triangle. A window shown with its real region first flashes that region
    /// as a white shape before the first transparent frame arrives, so the real region is applied a few frames after showing it.
    /// </summary>
    public void HoldRegion() { _holdRegion = true; ApplyHitbox(); }

    public void ReleaseRegion() { _holdRegion = false; ApplyHitbox(); }

    /// <summary>The outline is sampled every other art pixel, so it can sit a few pixels inside the real edge: grow it a little.</summary>
    const float RegionPad = 6f;
    const float SwingLead = 0.15f;

    static Vector2[] Padded(Vector2[] hull, float pad)
    {
        if (hull.Length < 3) return hull;
        var c = Vector2.Zero;
        foreach (var p in hull) c += p;
        c /= hull.Length;
        var grown = new Vector2[hull.Length];
        for (var i = 0; i < hull.Length; i++)
        {
            var d = hull[i] - c;
            grown[i] = hull[i] + (d.Length() > 0.001f ? d.Normalized() * pad : Vector2.Zero);
        }
        return grown;
    }

    // When the animation changes, the window's new region is applied only after the new picture has been drawn a few times. The region
    // acts at once, the picture a frame or more later; the part of the window the new region reveals can still hold what the window
    // showed earlier (old poses: pieces of arms, a hand, a white box), the same trouble as the white shape at start-up. Until then the
    // old region stays.
    bool _regionDeferred;
    int _regionGeneration;
    const int RegionDelayFrames = 3;

    /// <summary>For the self-test: without a screen nothing is ever drawn, so the wait counts the program's frames instead.</summary>
    public bool RegionByProcessFrames;

    async void ApplyHitboxAfterDraw()
    {
        var generation = ++_regionGeneration;
        _regionDeferred = true;
        for (var i = 0; i < RegionDelayFrames; i++)
        {
            if (RegionByProcessFrames) await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame);
            else await ToSignal(RenderingServer.Singleton, RenderingServer.SignalName.FramePostDraw);
            if (generation != _regionGeneration || !IsInsideTree()) return;       // a newer change restarts the wait
        }
        _regionDeferred = false;
        _placedBefore = System.Array.Empty<Vector2>();
        ApplyHitbox();
    }

    void ApplyHitbox()
    {
        if (_holdRegion)
        {
            DisplayServer.WindowSetMousePassthrough(new[] { new Vector2(0, 0), new Vector2(2, 0), new Vector2(0, 2) });
            return;
        }
        if (Tumbling || Rolling)
        {
            if (_regionDeferred) { CoverTurned(); return; }
            _lastRegion = TumbleCircle();
            SetRegion(_lastRegion);
            return;
        }
        if (_regionDeferred)
        {
            // The new animation's full region waits until it has been drawn. Meanwhile the region is the old one plus the outline of
            // the frame showing now (that is where the new picture is), so an arm of the new pose is never cut off.
            var cur = _sprite.Animation.ToString();
            if (_lastRegion.Length < 3 || !_frameSweep.TryGetValue(cur, out var perFrame) || perFrame.Count == 0) return;
            var hanging = _pivots.TryGetValue(cur, out var pv);
            var frame = Math.Clamp(_sprite.Frame, 0, perFrame.Count - 1);
            var both = new List<Vector2>(_lastRegion);
            var mirror = _sprite.FlipH && IsSide(cur);
            foreach (var a in hanging ? new[] { Swing - 0.05f, Swing + 0.05f } : new[] { 0f })
                foreach (var pt in perFrame[frame])
                {
                    var q = hanging ? Turned(pt, pv, a) : pt;
                    var w = new Vector2(q.X * PixelScale + Margin, q.Y * PixelScale + Margin);
                    both.Add(mirror ? new Vector2(WindowSize.X - w.X, w.Y) : w);
                }
            SetRegion(Padded(Geometry2D.ConvexHull(both.ToArray()), RegionPad));
            return;
        }
        var name = _sprite.Animation.ToString();
        var hull = !HitboxAnimations.Contains(name) && _hulls.TryGetValue(name, out var h) ? h : Hitbox;
        var faceCorners = FaceCorners();
        if (_sweepPoints.TryGetValue(name, out var pixels) && _pivots.TryGetValue(name, out var pivot))
        {
            if (faceCorners.Length > 0) { var all = new List<Vector2>(pixels); all.AddRange(faceCorners); pixels = all.ToArray(); }
            // Only the region the body occupies now plus a margin of turn either way (the region changes at once, the picture a
            // frame later, so a fast swing would be cut off with a small one): a region as wide as the whole swing flashed white
            // at its edges the first time she was grabbed.
            var turned = new List<Vector2>(pixels.Length * 3);
            foreach (var a in new[] { Swing - SwingLead, Swing, Swing + SwingLead })
                foreach (var pt in pixels)
                {
                    var q = Turned(new Vector2((pt.X - Margin) / PixelScale, (pt.Y - Margin) / PixelScale), pivot, a);
                    turned.Add(new Vector2(q.X * PixelScale + Margin, q.Y * PixelScale + Margin));
                }
            hull = Geometry2D.ConvexHull(turned.ToArray());
        }
        else if (faceCorners.Length > 0)
        {
            var all = new List<Vector2>(hull);
            all.AddRange(faceCorners);
            hull = Geometry2D.ConvexHull(all.ToArray());
        }
        if (Squash != Vector2.One)
        {
            var feet = new Vector2(WindowSize.X / 2f, FeetY);                      // squash and stretch are about the soles
            var scaled = new Vector2[hull.Length];
            for (var i = 0; i < hull.Length; i++) scaled[i] = feet + (hull[i] - feet) * Squash;
            hull = scaled;
        }
        if (_lean != 0f && !_pivots.ContainsKey(name) && hull.Length >= 3)
        {
            // leaning: the region covers the body turned about her soles, a little ahead of the picture
            var pivotFrame = LeanPivot;
            var turned = new List<Vector2>(hull.Length * 3);
            foreach (var a in new[] { _lean - SwingLead, _lean, _lean + SwingLead })
                foreach (var pt in hull)
                {
                    var q = Turned(new Vector2((pt.X - Margin) / PixelScale, (pt.Y - Margin) / PixelScale), pivotFrame, a);
                    turned.Add(new Vector2(q.X * PixelScale + Margin, q.Y * PixelScale + Margin));
                }
            hull = Geometry2D.ConvexHull(turned.ToArray());
        }
        hull = Padded(hull, RegionPad);
        if (_sprite.FlipH && IsSide(name))
        {
            var mirrored = new Vector2[hull.Length];
            for (var i = 0; i < hull.Length; i++) mirrored[i] = new Vector2(WindowSize.X - hull[i].X, hull[i].Y);
            hull = mirrored;
        }
        if (HaloCorners() is { Length: > 0 } ring)
        {
            var all = new List<Vector2>(hull);                              // the halo over her head
            all.AddRange(ring);
            hull = Geometry2D.ConvexHull(all.ToArray());
        }
        if (_findRegion.Length > 0)
        {
            var all = new List<Vector2>(hull);                              // what she dug up, beside her (window px, never mirrored)
            all.AddRange(_findRegion);
            hull = Geometry2D.ConvexHull(all.ToArray());
        }
        if (_zzzRegion.Length > 0)
        {
            var all = new List<Vector2>(hull);                              // the Zzz over her head while she naps
            all.AddRange(_zzzRegion);
            hull = Geometry2D.ConvexHull(all.ToArray());
        }
        if (_wholeWindow) hull = new[] { Vector2.Zero, new Vector2(WindowSize.X, 0), WindowSize, new Vector2(0, WindowSize.Y) };
        _lastRegion = hull;
        SetRegion(hull);
    }

    Vector2[] _placedBefore = System.Array.Empty<Vector2>();
    readonly Dictionary<(string Animation, int Frame), Vector2[]> _frameOutlines = new();     // frame px; made when first needed

    /// <summary>
    /// While the turning circle waits for the picture to catch up, the region is the old one plus the pixels of the body where it
    /// is placed now (and where it was just before: the screen may still show that). Without this she was cut off for those
    /// frames, most of her legs when she was picked up off the bottom of the screen and the window had to be slid back.
    /// </summary>
    void CoverTurned()
    {
        var anim = _sprite.Animation.ToString();
        if (_lastRegion.Length < 3 || !_frameSweep.TryGetValue(anim, out var perFrame) || perFrame.Count == 0) return;
        var frame = Math.Clamp(_sprite.Frame, 0, perFrame.Count - 1);
        if (!_frameOutlines.TryGetValue((anim, frame), out var outline))
            _frameOutlines[(anim, frame)] = outline = Geometry2D.ConvexHull(perFrame[frame]);
        var now = new Vector2[outline.Length];                  // (the outline only: this runs on every movement)
        for (var i = 0; i < outline.Length; i++) now[i] = FrameNow(outline[i]);
        var both = new List<Vector2>(_lastRegion);
        both.AddRange(_placedBefore);
        both.AddRange(now);
        _placedBefore = now;
        SetRegion(Padded(Geometry2D.ConvexHull(both.ToArray()), RegionPad));
    }

    Vector2[] _shownRegion = System.Array.Empty<Vector2>();

    /// <summary>Sets what the window shows and can be clicked.</summary>
    void SetRegion(Vector2[] region)
    {
        if (region.Length >= 3 && WingCorners() is { Length: > 0 } wings)
        {
            var all = new List<Vector2>(region);                           // her wings reach well past her
            all.AddRange(wings);
            region = Geometry2D.ConvexHull(all.ToArray());
        }
        _shownRegion = region;
        DisplayServer.WindowSetMousePassthrough(region);
    }


    /// <summary>Where the pixels of the body picture showing are in the window (every other one; for the self-test).</summary>
    public Vector2[] BodyPoints
    {
        get
        {
            if (!_frameSweep.TryGetValue(_sprite.Animation.ToString(), out var perFrame) || perFrame.Count == 0) return System.Array.Empty<Vector2>();
            var points = perFrame[Math.Clamp(_sprite.Frame, 0, perFrame.Count - 1)];
            var at = new Vector2[points.Length];
            for (var i = 0; i < points.Length; i++) at[i] = FrameNow(points[i]);
            return at;
        }
    }

    /// <summary>How many of these window points lie outside the window's region, 0 to 1: that part is cut off (for the self-test).</summary>
    public float CutOff(Vector2[] points)
    {
        if (_shownRegion.Length < 3 || points.Length == 0) return 0f;
        var outside = 0;
        foreach (var p in points) if (!Geometry2D.IsPointInPolygon(p, _shownRegion)) outside++;
        return outside / (float)points.Length;
    }
}
