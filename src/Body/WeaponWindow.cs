using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// The weapon in her hands, outside her own window (a great sword's arc is far bigger than that): the weapon's picture turned
/// about her fist, what hangs from it (<see cref="HangChain"/>), and her near arm once more on top, so that her hand lies over
/// the grip. One click-through window in front of her; she stands still while she holds a weapon, so the two cannot drift apart.
/// It follows the window region rule exactly like the claw line's window (see HookWindow): shown once, tiny, and never hidden;
/// held (a tiny region) while unused and after every move or resize; drawn empty a few frames before anything is let through;
/// and what is let through is a box around the weapon as it is now and as it was a frame ago, never the whole window.
/// </summary>
public partial class WeaponWindow : OverlayWindow
{
    const float Pad = 28f;

    readonly Node2D _content = new() { Visible = false };
    readonly Node2D _frame = new();               // her frame's pixels (as drawn facing left), mirrored with her
    readonly Sprite2D _weapon, _upper, _fore;
    readonly HangChain _chain;
    bool _hasPose, _hangs, _floating;
    Vector2 _grip, _hangAt;
    Rect2 _box, _before;

    public WeaponWindow(float pixel)
    {
        AddChild(_content);
        _content.AddChild(_frame);
        Sprite2D Part() { var s = new Sprite2D { Centered = false, TextureFilter = CanvasItem.TextureFilterEnum.Nearest }; _frame.AddChild(s); return s; }
        _off = Part();                            // (the far hand's weapon: under the near one)
        _offFist = Part();
        _shield = Part();                         // (on her far arm: in front of her, behind the weapon and the near arm)
        _shield.Visible = false;
        _weapon = Part();
        Sprite2D Piece() { var s = new Sprite2D { Centered = false, TextureFilter = CanvasItem.TextureFilterEnum.Nearest, RegionEnabled = true, Visible = false }; _weapon.AddChild(s); return s; }
        _shaft = Piece();                          // a stretched end: the shaft drawn out, and the cap at its new end
        _cap = Piece();
        _weapon.AddChild(Eye);                     // (a living weapon's: over its picture)
        _weapon.AddChild(Light);                   // (a folding sword of light: instead of its picture)
        Eye.Swung = () => TrailOn;
        Eye.Out = () => Active && _hasPose && Alpha > 0.99f;
        _chain = new HangChain { Pixel = pixel, Visible = false };
        _content.AddChild(_chain);                // in the window's own pixels: it hangs down whichever way she faces
        var arms = _arms = new Node2D();
        _content.AddChild(arms);                  // over the weapon and what hangs from it
        _dust.Pixel = pixel;
        _dust.Moved = ApplyRegion;
        _content.AddChild(_dust);
        _trail.Moved = ApplyRegion;
        _shots.Moved = ApplyRegion;
        _content.AddChild(_shots);
        _content.AddChild(_trail);
        _content.MoveChild(_trail, 0);            // under the weapon
        _armFrame = new Node2D();
        arms.AddChild(_armFrame);
        _upper = new Sprite2D { Centered = false, TextureFilter = CanvasItem.TextureFilterEnum.Nearest };
        _fore = new Sprite2D { Centered = false, TextureFilter = CanvasItem.TextureFilterEnum.Nearest };
        _armFrame.AddChild(_upper);
        _armFrame.AddChild(_fore);
        _held = new Sprite2D { Centered = false, TextureFilter = CanvasItem.TextureFilterEnum.Nearest, Visible = false };
        _armFrame.AddChild(_held);
        _fist = new Sprite2D { Centered = false, TextureFilter = CanvasItem.TextureFilterEnum.Nearest };
        _armFrame.AddChild(_fist);            // over the forearm's own hand: the fist turns with the grip, not with the forearm
    }

    /// <summary>From the pixels of the weapon's picture to this window's.</summary>
    public Transform2D WeaponPlace => _weapon.GetGlobalTransform().TranslatedLocal(_weapon.Offset);

    /// <summary>The eye of a weapon that is alive (<see cref="SetEye"/>).</summary>
    public WeaponEye Eye { get; } = new();

    /// <summary>The weapon now out has an eye (null = it has none): its sheet, where a cell lies on the weapon's picture and a cell's size.</summary>
    public void SetEye(Texture2D? sheet, Vector2 at = default, Vector2 cell = default, bool hunting = false)
    {
        if (sheet == null) Eye.Rest();
        else Eye.Wake(sheet, cell, at - _grip, hunting);
    }

    /// <summary>The moving parts of a sword of light that folds open: while they show, the weapon's own picture does not.</summary>
    public LightBlade Light { get; } = new();
    /// <summary>How much further than the weapon its light reaches now (an art): what is hit, and the smear it leaves.</summary>
    public float BladeReach { get; set; } = 1f;

    /// <summary>It wakes: from now on <paramref name="picture"/> is the weapon, drawn piece by piece.</summary>
    public void WakeLight(Texture2D picture, Vector2 grip, Texture2D sheet, Vector2 cell, Vector2 at, float fps, string[] arts, bool whole, float speed, bool lit = false)
    {
        if (!Active) return;
        if (!lit) Swap(picture, grip, flash: false);
        Light.Wake(sheet, cell, at, fps, arts, whole, speed, lit);
        _weapon.SelfModulate = Colors.Transparent;                         // (its children still show)
    }

    /// <summary>It has folded shut: the sleeping picture again.</summary>
    public void RestLight(Texture2D asleep, Vector2 grip)
    {
        Light.Rest();
        Swap(asleep, grip, flash: false);
    }

    readonly Node2D _armFrame, _arms;
    readonly Sprite2D _fist;
    readonly Sprite2D _off, _offFist, _shaft, _cap;
    readonly Sprite2D _held, _shield;
    int _capLength;
    float _stretch;

    /// <summary>The length (art px) of the end that can stretch (0 = it cannot), set as the weapon comes out.</summary>
    public int CapLength { set { _capLength = value; if (value == 0) _stretch = 0; } }
    /// <summary>How far the end is stretched out past its ordinary place (art px).</summary>
    public float Stretch { get => _stretch; set => _stretch = _capLength > 0 ? Math.Max(0f, value) : 0f; }
    /// <summary>True while a second weapon shows in her far hand (for the self-test).</summary>
    public bool OffShown => _off.Visible;
    /// <summary>The colour of the flash at a muzzle: a foam gun's, or a spell's.</summary>
    public Color FlashColour { set => _shots.Colour = value; }
    /// <summary>The second weapon of a pair: where her far hand is (frame px) and its angle (radians); null = none.</summary>
    public (Vector2 Hand, float Angle)? Off { private get; set; }

    /// <summary>The shield on her far arm: where that hand is (frame px) and its tilt (radians); null = none.</summary>
    public (Vector2 Hand, float Angle)? ShieldAt { private get; set; }
    /// <summary>True while a shield shows, and where its middle is (desktop px).</summary>
    public bool ShieldShown => _shield.Visible && Active;
    public Vector2 ShieldMiddle => _shield.Texture == null ? default
        : (Vector2)Position + _frame.Transform * (_shield.Transform * (_shield.Offset + _shield.Texture.GetSize() / 2f));

    /// <summary>The box round the whole shield as it is held now, in the window's own pixels (for the self-test).</summary>
    public Rect2 ShieldBox
    {
        get
        {
            if (_shield.Texture == null) return default;
            var t = _frame.Transform * _shield.Transform;
            var size = _shield.Texture.GetSize();
            var box = new Rect2(t * _shield.Offset, Vector2.Zero);
            foreach (var c in new[] { new Vector2(size.X, 0), size, new Vector2(0, size.Y) }) box = box.Expand(t * (c + _shield.Offset));
            return box;
        }
    }

    /// <summary>The shield she carries this time (null = none) and where her hand is behind it.</summary>
    public void SetShield(Texture2D? picture, Vector2 grip)
    {
        _shield.Texture = picture;
        _shield.Offset = -grip;
        if (picture == null) ShieldAt = null;
    }

    /// <summary>Her fist's picture and its middle (once).</summary>
    /// <summary>It is worn on her arm: the arm goes into it, so it is drawn over the arm (else her hand lies over the grip).</summary>
    public bool Worn
    {
        get => _arms.GetIndex() < _frame.GetIndex();
        set { if (value != Worn) _content.MoveChild(_arms, value ? _frame.GetIndex() : _chain.GetIndex()); }
    }
    /// <summary>False for a weapon worn over the hand: no fist is drawn on top of it.</summary>
    public bool FistShown { set => _fist.Visible = value; }
    /// <summary>Where a set-down instrument stands (her frame's pixels), or null while it is in her hand.</summary>
    public Vector2? Planted { get; set; }
    Vector2 _plantAt;
    float _plant;
    /// <summary>How far onto its standing place the instrument is, 0 to 1 (for the self-test).</summary>
    public float PlantShare => _plant;

    /// <summary>A weapon planted in the ground: where its grip point stays (desktop px) and its angle (radians, as drawn facing left), while
    /// her hand is off it; null = it is on her hand.</summary>
    public (Vector2 At, float Angle)? Stuck { get; set; }
    /// <summary>Where the weapon's grip point is now and its angle: what <see cref="Stuck"/> is given as she lets go.</summary>
    public (Vector2 At, float Angle) PlaceNow => ((Vector2)Position + _frame.Transform * _weapon.Position, _weapon.Rotation);
    /// <summary>The foot of its pole (desktop px): the end behind her hand.</summary>
    public Vector2 Foot => _weapon.Texture == null ? default
        : (Vector2)Position + _frame.Transform * (_weapon.Transform * new Vector2(_weapon.Texture.GetSize().X - _grip.X, 0f));

    Texture2D? _calm;
    AtlasTexture? _waving;
    int _waves;
    float _waveFps;
    ulong _waveFrom;
    /// <summary>How strongly its banner blows: 0 = still, else a row of the sheet it was given (<see cref="SetWave"/>).</summary>
    public int Wave { get; set; }
    /// <summary>Which picture of the wave shows, or -1 while the banner is still.</summary>
    public int WaveFrame { get; private set; } = -1;

    bool _burns;
    ulong _burnt;
    /// <summary>How long its rockets go on roaring after the fast part of a swing (it is over in a blink), and then take to die down, seconds.</summary>
    public float BurnOn { get; set; } = 0.2f;
    public float BurnOut { get; set; } = 0.3f;

    bool _acts;
    ulong _acted;
    /// <summary>How often its moving part has moved (a drum turned, a pump racked): once with each shot.</summary>
    public int Acts { get; private set; }

    /// <summary>The pictures of a gun's moving part: they play once from the start with each <see cref="Fire"/>, then it rests in its own picture.</summary>
    public void SetAct(Texture2D? sheet, int frames, float fps)
    {
        SetWave(sheet, frames, fps);
        (_acts, _acted, Acts) = (sheet != null, 0, 0);
    }

    /// <summary>The pictures of its banner in the wind (null = it has none). burns = they are its rockets instead: lit by a fast swing, by themselves.</summary>
    public void SetWave(Texture2D? sheet, int frames, float fps, bool burns = false)
    {
        _calm = _weapon.Texture;
        (_burns, _burnt) = (burns && sheet != null, 0);
        _acts = false;
        (Wave, WaveFrame, _waves, _waveFps) = (0, -1, Math.Max(1, frames), fps);
        _waving = sheet == null || _calm == null ? null : new AtlasTexture { Atlas = sheet, Region = new Rect2(Vector2.Zero, _calm.GetSize()) };
    }

    // The picture of this moment: the wave goes by the clock, and starts at its beginning.
    void Blow()
    {
        if (_waving == null) return;
        if (_burns)
        {
            var at = Time.GetTicksMsec();
            if (TrailOn) _burnt = at;
            var since = (at - _burnt) / 1000f;
            Wave = _burnt == 0 || since >= BurnOn + BurnOut ? 0 : since < BurnOn ? 1 : 2;
        }
        var fps = _acts ? _waveFps * (float)Engine.TimeScale : _waveFps;       // (a shot's moving part keeps step with her arms)
        if (_acts) Wave = _acted != 0 && (Time.GetTicksMsec() - _acted) / 1000f * fps < _waves ? 1 : 0;
        if (Wave <= 0)
        {
            if (WaveFrame >= 0) _weapon.Texture = _calm;
            WaveFrame = -1;
            return;
        }
        var now = Time.GetTicksMsec();
        if (WaveFrame < 0) _waveFrom = now;
        WaveFrame = (int)((now - _waveFrom) / 1000f * fps) % _waves;
        var size = _calm!.GetSize();
        _waving.Region = new Rect2(new Vector2(WaveFrame * size.X, (Wave - 1) * size.Y), size);
        _weapon.Texture = _waving;
    }

    /// <summary>What her near hand holds while the instrument stands by itself (the triangle's beater).</summary>
    public void SetHeld(Texture2D? picture, Vector2 grip)
    {
        _held.Texture = picture;
        _held.Offset = -grip;
    }

    public void SetFist(Texture2D? picture, Vector2 pivot)
    {
        _fist.Texture = _offFist.Texture = picture;
        _fist.Offset = _offFist.Offset = -pivot;
    }
    readonly DustPuffs _dust = new();
    readonly SlashTrail _trail = new();
    readonly FoamShots _shots = new();

    /// <summary>A shot: where it leaves the gun and the way it goes (desktop px; the direction is a unit vector).</summary>
    public readonly record struct Shot(Vector2 At, Vector2 Dir);

    /// <summary>
    /// A gun's muzzle, where <paramref name="muzzle"/> is its place in the weapon's picture: the point and the way it points, as the weapon is
    /// held now. A flash shows at it (<paramref name="pixel"/> = desktop px per art px); the dart is the caller's.
    /// </summary>
    public Shot Fire(Vector2 muzzle, float pixel)
    {
        var shot = MuzzleNow(muzzle);
        if (!Active) return shot;
        if (_acts) (_acted, WaveFrame, Acts) = (Time.GetTicksMsec(), -1, Acts + 1);
        var o = (Vector2)Position;
        _shots.Fire(shot.At - o, shot.Dir, pixel);
        ApplyRegion();
        return shot;
    }

    /// <summary>The muzzle's place and direction now.</summary>
    public Shot MuzzleNow(Vector2 muzzle)
    {
        var at = (Vector2)Position + _frame.Transform * (_weapon.Position + (muzzle - _grip).Rotated(_weapon.Rotation) * _weapon.Scale.X);
        var dir = (_frame.Transform.BasisXform(Vector2.Left.Rotated(_weapon.Rotation))).Normalized();
        return new Shot(at, dir);
    }

    /// <summary>True while the weapon leaves a fading smear behind its point (a fast cut).</summary>
    public bool TrailOn { get; set; }
    /// <summary>How many pieces of the smear are showing (for the self-test).</summary>
    public int Trail => _trail.Count;
    Tween? _flash;

    /// <summary>How many dust puffs are in the air (for the self-test).</summary>
    public int Dust => _dust.Count;
    /// <summary>The find id of the picture the weapon shows now is not known here: this counts the swaps (asleep / awake).</summary>
    public int Swaps { get; private set; }
    public Texture2D? Picture => _weapon.Texture;

    /// <summary>The same weapon with another picture (a sword that wakes or falls asleep), with a flash of light.</summary>
    public void Swap(Texture2D picture, Vector2 grip, bool flash = true)
    {
        if (!Active) return;
        _weapon.Texture = picture;
        if (_waving != null) (_calm, WaveFrame) = (picture, -1);
        _weapon.Offset = -grip;
        _grip = grip;
        Swaps++;
        _flash?.Kill();
        if (!flash) { _weapon.SelfModulate = Colors.White; return; }
        _weapon.SelfModulate = new Color(3f, 3f, 3f);
        _flash = CreateTween();
        _flash.TweenProperty(_weapon, "self_modulate", Colors.White, 0.35);
    }

    /// <summary>Dust thrown up where a heavy weapon lands: at the lowest point of the weapon (or of what hangs from a flail) as it is now. strength 0..1.</summary>
    public void Thump(float strength, bool foot = false)
    {
        if (!Active || strength <= 0) return;
        var o = (Vector2)Position;
        var low = foot ? Foot - o : Flail && _chain.Hanging ? _chain.Bottom : Corners().OrderByDescending(c => c.Y).FirstOrDefault() - o;       // (what hangs from a flail lands, not its rod)
        _dust.Burst(low, strength, _frame.Scale.X < 0 ? 1f : -1f);
        ApplyRegion();
    }

    /// <summary>A puff of dust at a place on the desktop (her feet pushing off the air or the ground), thrown out to both sides. strength 0..1.</summary>
    public void Puff(Vector2 at, float strength)
    {
        if (!Active || strength <= 0) return;
        _dust.Burst(at - (Vector2)Position, strength, GD.Randf() < 0.5f ? 1f : -1f);
        ApplyRegion();
    }

    /// <summary>The weapon as a line from her fist to its point (desktop px).</summary>
    public readonly record struct Blade(Vector2 Fist, Vector2 Tip);
    /// <summary>Where the blade is now and where it was a frame ago (the same while it is not swung fast): what a hit is tested against.</summary>
    public Blade Edge { get; private set; }
    public Blade Before { get; private set; }
    bool _hasBlade;

    /// <summary>A flail: what hits is what hangs from it (from where it is fastened to its far end), not the weapon, and it goes on hitting for a
    /// moment after the swing itself has stopped, while it still whips round.</summary>
    public bool Flail { get; set; }
    /// <summary>How long after a swing a flail's beads still count, seconds, and how fast (desktop px/s) their end must be going.</summary>
    public float LashSeconds { get; set; } = 0.28f;
    public float LashSpeed { get; set; } = 350f;
    ulong _lashAt, _lashFrom;
    /// <summary>True while the weapon can hit: during a fast swing, and for a flail while its beads whip on.</summary>
    public bool Sweeping => TrailOn || _lashing;
    bool _lashing;

    /// <summary>The flail's beads as a line, desktop px: never longer than they are (a fast swing stretches the string for a frame or two).</summary>
    Blade Beads()
    {
        var o = (Vector2)Position;
        var (from, to) = (_chain.Anchor, _chain.Tip);
        return new Blade(o + from, o + from + (to - from).LimitLength(_chain.Reach));
    }

    /// <summary>True from <see cref="Begin"/> to <see cref="End"/>.</summary>
    public bool Active { get; private set; }
    /// <summary>True once the window has drawn itself empty at its new place and lets the weapon through.</summary>
    public bool Ready { get; private set; }
    /// <summary>What hangs from the weapon (for the self-test).</summary>
    public HangChain Chain => _chain;
    /// <summary>The weapon's angle (radians, as drawn facing left), how see-through and how big it is right now.</summary>
    public float Angle => _weapon.Rotation;
    public float Alpha => _weapon.Modulate.A;
    public float Scale => _weapon.Scale.X;
    /// <summary>The box (desktop px) that is let through right now; empty while held.</summary>
    public Rect2 Showing { get; private set; }
    /// <summary>The weapon's four corners, desktop px (for the self-test: all of it must lie inside the window).</summary>
    public Vector2[] Corners()
    {
        if (_weapon.Texture == null) return Array.Empty<Vector2>();
        var size = _weapon.Texture.GetSize();
        var t = _frame.Transform * _weapon.Transform;
        var o = (Vector2)Position;
        return new[] { o + t * (-_grip), o + t * (new Vector2(size.X, 0) - _grip), o + t * (size - _grip), o + t * (new Vector2(0, size.Y) - _grip) };
    }

    protected override void Hold()
    {
        Showing = default;
        base.Hold();
    }

    /// <summary>
    /// Puts the window over <paramref name="box"/> (desktop px; everything until <see cref="End"/> must lie inside it) and takes
    /// a weapon: its picture, where her fist closes round it, and what hangs from it (null = nothing). It shows a few drawn
    /// frames later.
    /// </summary>
    public async void Begin(Rect2I box, Texture2D picture, Vector2 grip, (Texture2D Charm, Vector2 At, Vector2 Top, int Links, string Kind, Color[] Tones)? hang)
    {
        var generation = Restart();
        Active = true;
        Ready = false;
        _hasPose = false;
        _hasBlade = false;
        Hold();
        _content.Visible = false;
        _weapon.Texture = picture;
        _weapon.Offset = -grip;
        _grip = grip;
        _chain.Clear();
        _hangs = hang != null;
        box = Fit(box);
        if (hang is { } h)
        {
            _hangAt = h.At + new Vector2(0.5f, 0.5f);
            _chain.Bounds = new Rect2(Vector2.Zero, box.Size);
            _chain.Hang(h.Charm, h.Links, h.Kind, h.Tones, h.Top, Vector2.Zero);
            _chain.Visible = false;                                       // placed with the first pose
        }
        Position = box.Position;
        Size = box.Size;
        if (!await Settle(generation)) return;
        Ready = true;
        _content.Visible = _hasPose;
        ApplyRegion();
    }

    /// <summary>
    /// Shows the weapon as the swing rig holds it now: <paramref name="origin"/> and <paramref name="scale"/> take her frame's
    /// pixels to the desktop (scale.X below zero = she faces right). <paramref name="alpha"/> and <paramref name="size"/> are
    /// for the weapon coming out from behind her back.
    /// </summary>
    public void Set(Vector2 origin, Vector2 scale, SwingRig rig, float alpha = 1f, float size = 1f, float rotation = 0f)
    {
        if (!Active) return;
        _floating = false;
        _armFrame.Visible = true;
        _frame.Position = _armFrame.Position = origin - (Vector2)Position;
        _frame.Scale = _armFrame.Scale = scale;
        _frame.Rotation = _armFrame.Rotation = rotation;          // her whole figure is turned (a roll in the air)
        var pose = rig.Current with { Grip = rig.Hand };                 // on her hand, where the arm really ends
        // a set-down instrument slides off her hand to its place, and back onto it afterwards
        if (Planted is { } spot) _plantAt = spot;
        _plant = Mathf.MoveToward(_plant, Planted != null ? 1f : 0f, 0.2f);
        _weapon.Position = pose.Grip.Lerp(_plantAt, _plant);
        _weapon.Rotation = Mathf.LerpAngle(pose.Angle, 0f, _plant);
        if (Stuck is { } stood)
        {
            _weapon.Position = _frame.Transform.AffineInverse() * (stood.At - (Vector2)Position);
            _weapon.Rotation = stood.Angle;
        }
        Blow();
        _weapon.Scale = Vector2.One * size;
        _weapon.Modulate = new Color(1, 1, 1, alpha);
        Copy(_upper, rig.NearUpper);
        Copy(_fore, rig.NearFore);
        _fist.Position = pose.Grip;
        _fist.Rotation = Mathf.LerpAngle(pose.Angle, 0f, _plant);
        _held.Visible = _held.Texture != null && _plant > 0.5f;
        _held.Position = pose.Grip;
        _off.Visible = _offFist.Visible = Off != null;
        if (Off is { } off)
        {
            _off.Texture = _weapon.Texture;
            _off.Offset = _weapon.Offset;
            _off.Position = _offFist.Position = off.Hand;
            _off.Rotation = _offFist.Rotation = off.Angle;
            _off.Scale = _weapon.Scale;
            _off.Modulate = _weapon.Modulate;
            _off.SelfModulate = _weapon.SelfModulate;
        }
        _shield.Visible = _shield.Texture != null && ShieldAt != null;
        if (ShieldAt is { } arm)
        {
            _shield.Position = arm.Hand;
            _shield.Rotation = arm.Angle;
            _shield.Scale = _weapon.Scale;
            _shield.Modulate = _weapon.Modulate;
        }
        _shaft.Visible = _cap.Visible = _stretch > 0.5f;
        if (_cap.Visible)
        {
            var h = _weapon.Texture!.GetSize().Y;
            _cap.Texture = _shaft.Texture = _weapon.Texture;
            _cap.RegionRect = new Rect2(0, 0, _capLength, h);
            _cap.Position = new Vector2(-_grip.X - _stretch, -_grip.Y);
            _shaft.RegionRect = new Rect2(_capLength, 0, 1, h);
            _shaft.Position = new Vector2(-_grip.X + _capLength - _stretch, -_grip.Y);
            _shaft.Scale = new Vector2(_stretch, 1f);
        }
        if (_hangs)
        {
            var anchor = _frame.Transform * (pose.Grip + (_hangAt - _grip).Rotated(pose.Angle) * size);
            if (!_hasPose) _chain.Hang2(anchor);
            _chain.Visible = true;
            _chain.Follow(anchor, size, alpha);
        }
        {
            var along = new Vector2(-_grip.X * BladeReach - _stretch, 0).Rotated(pose.Angle) * size;      // from her fist to the weapon's point
            var now = new Blade((Vector2)Position + _frame.Transform * pose.Grip, (Vector2)Position + _frame.Transform * (pose.Grip + along));
            if (Flail && _hangs)
            {
                now = Beads();
                var at = Time.GetTicksUsec();
                if (TrailOn) _lashFrom = at;
                var speed = _hasBlade && at > _lashAt ? now.Tip.DistanceTo(Edge.Tip) / ((at - _lashAt) / 1e6f) : 0f;
                _lashAt = at;
                _lashing = !TrailOn && _lashFrom > 0 && at - _lashFrom < LashSeconds * 1e6f && speed >= LashSpeed;
            }
            Before = _hasBlade && Sweeping ? Edge : now;                           // the blade's last place: a fast swing is swept from there
            Edge = now;
            _hasBlade = true;
        }
        if (Flail && Sweeping && alpha > 0.99f)
            _trail.Add(Edge.Tip - (Vector2)Position, Edge.Fist - (Vector2)Position);                   // (the smear is the beads')
        else if (TrailOn && !Flail && alpha > 0.99f)
        {
            var along = new Vector2(-_grip.X * BladeReach, 0).Rotated(pose.Angle) * size;      // from her fist to the weapon's point
            _trail.Add(_frame.Transform * (pose.Grip + along), _frame.Transform * (pose.Grip + along * 0.45f));
        }
        else _trail.Break();
        _hasPose = true;
        _content.Visible = Ready;
        ApplyRegion();
    }

    /// <summary>
    /// Shows the weapon by itself, lying level with its picture's middle at <paramref name="middle"/> (desktop px), no arm:
    /// a weapon too wide for her own window, held up over her hands when it comes out of the cube. <paramref name="pixel"/> =
    /// desktop px per art px.
    /// </summary>
    public void Float(Vector2 middle, float pixel, float size = 1f, float alpha = 1f)
    {
        if (!Active || _weapon.Texture == null) return;
        _floating = true;
        _armFrame.Visible = false;
        _shield.Visible = false;
        _off.Visible = _offFist.Visible = _shaft.Visible = _cap.Visible = false;
        _frame.Position = middle - (Vector2)Position;
        _frame.Scale = Vector2.One * pixel;
        _frame.Rotation = 0f;
        _weapon.Position = -(_weapon.Texture.GetSize() / 2f - _grip) * size;
        _weapon.Rotation = 0f;
        _weapon.Scale = Vector2.One * size;
        _weapon.Modulate = new Color(1, 1, 1, alpha);
        if (_hangs)
        {
            var anchor = _frame.Transform * (_weapon.Position + (_hangAt - _grip) * size);
            if (!_hasPose) _chain.Hang2(anchor);
            _chain.Visible = true;
            _chain.Follow(anchor, size, alpha);
        }
        _trail.Break();
        _hasPose = true;
        _content.Visible = Ready;
        ApplyRegion();
    }

    static void Copy(Sprite2D to, Sprite2D from)
    {
        to.Texture = from.Texture;
        to.Offset = from.Offset;
        to.Position = from.Position;
        to.Rotation = from.Rotation;
        to.Modulate = Colors.White;                                       // her near arm is drawn here only while the weapon is out (BodyController hides her own)
    }

    /// <summary>Lets through a box around the weapon, what hangs from it and her arm, as they are now and were a frame ago.</summary>
    void ApplyRegion()
    {
        if (!Ready || !_hasPose) return;
        var o = (Vector2)Position;
        var box = new Rect2(_frame.Transform * _weapon.Position, Vector2.Zero);
        if (_held.Visible && _held.Texture != null)
        {
            var reach = _held.Texture.GetSize().X;
            foreach (var x in new[] { -reach, reach }) box = box.Expand(_frame.Transform * (_held.Position + new Vector2(x, 0)));
        }
        foreach (var c in Corners()) box = box.Expand(c - o);
        if (_off.Visible && _off.Texture != null)
        {
            var size = _off.Texture.GetSize();
            var t = _frame.Transform * _off.Transform;
            foreach (var c in new[] { Vector2.Zero, new Vector2(size.X, 0), size, new Vector2(0, size.Y) }) box = box.Expand(t * (c - _grip));
        }
        if (_shield.Visible && _shield.Texture != null)
        {
            var size = _shield.Texture.GetSize();
            var t = _frame.Transform * _shield.Transform;
            foreach (var c in new[] { Vector2.Zero, new Vector2(size.X, 0), size, new Vector2(0, size.Y) }) box = box.Expand(t * (c + _shield.Offset));
        }
        if (_cap.Visible)
        {
            var t = _frame.Transform * _weapon.Transform;
            foreach (var y in new[] { -_grip.Y, _weapon.Texture!.GetSize().Y - _grip.Y }) box = box.Expand(t * new Vector2(-_grip.X - _stretch, y));
        }
        if (!_floating) box = box.Expand(_frame.Transform * _upper.Position);
        if (_hangs)
        {
            var reach = _chain.Reach + 8;
            box = box.Expand(_chain.Anchor - Vector2.One * reach).Expand(_chain.Anchor + Vector2.One * reach);
        }
        if (_dust.Alive) box = box.Merge(_dust.Box);
        if (_trail.Alive) box = box.Merge(_trail.Box);
        if (_shots.Alive) box = box.Merge(_shots.Box);
        box = box.Grow(Pad);
        var both = _before.Size.X > 0 ? box.Merge(_before) : box;
        _before = box;
        both = both.Intersection(new Rect2(Vector2.Zero, Size));
        if (both.Size.X < 2 || both.Size.Y < 2) return;
        Showing = new Rect2(both.Position + o, both.Size);
        DisplayServer.WindowSetMousePassthrough(new[] { both.Position, new Vector2(both.End.X, both.Position.Y), both.End, new Vector2(both.Position.X, both.End.Y) }, GetWindowId());
    }

    /// <summary>The weapon is put away: held again, drawn empty, and small (it stays shown).</summary>
    public void End()
    {
        Cancel();
        Active = false;
        Ready = false;
        _hasPose = false;
        _floating = false;
        _armFrame.Visible = true;
        _before = default;
        _chain.Clear();
        Off = null;
        SetShield(null, default);
        _shield.Visible = false;
        Planted = null;
        Stuck = null;
        _waving = null;
        _burns = _acts = false;
        Eye.Rest();
        Light.Rest();
        BladeReach = 1f;
        (Wave, WaveFrame) = (0, -1);
        _plant = 0f;
        _held.Texture = null;
        _held.Visible = false;
        _stretch = 0f;
        _off.Visible = _offFist.Visible = _shaft.Visible = _cap.Visible = false;
        _dust.Clear();
        _trail.Clear();
        _shots.Clear();
        TrailOn = _lashing = false;
        _lashFrom = 0;
        _flash?.Kill();
        _weapon.SelfModulate = Colors.White;
        _content.Visible = false;
        if (!Visible) return;
        Hold();
        Size = IdleSize;
    }
}

/// <summary>
/// Puffs of dust where a heavy weapon lands (in the weapon's window, drawn in code as art pixels). They fly out low to both
/// sides, more ahead of her than behind, slow down, rise a little and fade. A frame step runs only while a puff is alive.
/// </summary>
public partial class DustPuffs : Node2D
{
    struct Puff { public Vector2 At, V; public float Age, Life, Size; public Color Tone; }
    static readonly Color[] Tones = { new("d9c7a3"), new("b8a27c"), new("8f7c5e"), new("efe4c8") };
    readonly List<Puff> _puffs = new();

    public float Pixel { get; set; } = 2;
    public Action? Moved { get; set; }
    public bool Alive => _puffs.Count > 0;
    public int Count => _puffs.Count;
    /// <summary>The box the puffs are in (the window's pixels).</summary>
    public Rect2 Box { get; private set; }

    public DustPuffs() => SetProcess(false);

    public void Burst(Vector2 at, float strength, float ahead)
    {
        var n = Effects.Few(Mathf.RoundToInt(6 + 12 * strength));
        for (var i = 0; i < n; i++)
        {
            var side = GD.Randf() < 0.65f ? ahead : -ahead;
            _puffs.Add(new Puff
            {
                At = at + new Vector2((float)GD.RandRange(-4.0, 4.0), (float)GD.RandRange(-3.0, 0.0)),
                V = new Vector2(side * (float)GD.RandRange(40.0, 230.0) * (0.5f + strength), -(float)GD.RandRange(20.0, 150.0) * (0.4f + strength)),
                Life = (float)GD.RandRange(0.3, 0.75), Size = GD.Randf() < 0.4f ? 2 : 1, Tone = Tones[GD.Randi() % Tones.Length],
            });
        }
        Measure();
        SetProcess(true);
        QueueRedraw();
    }

    public void Clear()
    {
        _puffs.Clear();
        Box = default;
        SetProcess(false);
        QueueRedraw();
    }

    void Measure()
    {
        if (_puffs.Count == 0) { Box = default; return; }
        var box = new Rect2(_puffs[0].At, Vector2.Zero);
        foreach (var p in _puffs) box = box.Expand(p.At);
        Box = box.Grow(Pixel * 3 + 10);                                  // with room for a frame of movement
    }

    public override void _Process(double delta)
    {
        var dt = (float)delta;
        for (var i = _puffs.Count - 1; i >= 0; i--)
        {
            var p = _puffs[i];
            p.Age += dt;
            if (p.Age >= p.Life) { _puffs.RemoveAt(i); continue; }
            p.V = new Vector2(p.V.X * Mathf.Pow(0.02f, dt), p.V.Y * Mathf.Pow(0.05f, dt) + 60f * dt);
            p.At += p.V * dt;
            _puffs[i] = p;
        }
        Measure();
        if (_puffs.Count == 0) SetProcess(false);
        Moved?.Invoke();
        QueueRedraw();
    }

    public override void _Draw()
    {
        foreach (var p in _puffs)
        {
            var s = p.Size * Pixel;
            var at = (p.At / Pixel).Floor() * Pixel;
            DrawRect(new Rect2(at, new Vector2(s, s)), new Color(p.Tone, Mathf.Clamp(1.4f * (1f - p.Age / p.Life), 0f, 1f)));
        }
    }
}

/// <summary>
/// The flash at a foam gun's muzzle when it fires (in the weapon's window, drawn in code as art pixels). The dart itself is a window of
/// its own (<see cref="DartWindow"/>). A frame step runs only while a flash is alive.
/// </summary>
public partial class FoamShots : Node2D
{
    const float FlashLife = 0.09f;
    struct Flash { public Vector2 At, Dir; public float Age, Px; }
    readonly List<Flash> _flashes = new();

    public Action? Moved { get; set; }
    public bool Alive => _flashes.Count > 0;
    public Rect2 Box { get; private set; }
    /// <summary>The flash's outer colour.</summary>
    public Color Colour { get; set; } = new(1f, 0.86f, 0.4f);

    public FoamShots() => SetProcess(false);

    /// <summary>A flash at <paramref name="at"/> (window px) the way <paramref name="dir"/> points; <paramref name="pixel"/> = desktop px per art px.</summary>
    public void Fire(Vector2 at, Vector2 dir, float pixel)
    {
        _flashes.Add(new Flash { At = at, Dir = dir, Px = pixel });
        Measure();
        SetProcess(true);
        QueueRedraw();
    }

    public void Clear()
    {
        _flashes.Clear();
        Box = default;
        SetProcess(false);
        QueueRedraw();
    }

    void Measure()
    {
        Rect2? box = null;
        foreach (var f in _flashes) { var r = new Rect2(f.At, Vector2.Zero).Grow(10 * f.Px); box = box?.Merge(r) ?? r; }
        Box = box ?? default;
    }

    public override void _Process(double delta)
    {
        for (var i = _flashes.Count - 1; i >= 0; i--)
        {
            var f = _flashes[i];
            f.Age += (float)delta;
            if (f.Age >= FlashLife) _flashes.RemoveAt(i);
            else _flashes[i] = f;
        }
        Measure();
        if (!Alive) SetProcess(false);
        Moved?.Invoke();
        QueueRedraw();
    }

    public override void _Draw()
    {
        foreach (var f in _flashes)
        {
            var k = 1f - f.Age / FlashLife;
            var side = new Vector2(-f.Dir.Y, f.Dir.X);
            var tip = f.At + f.Dir * (7f + 6f * k) * f.Px;
            DrawColoredPolygon(new[] { f.At + side * 3.5f * f.Px, tip, f.At - side * 3.5f * f.Px, f.At - f.Dir * 2f * f.Px }, new Color(Colour, 0.9f * k));
            DrawColoredPolygon(new[] { f.At + side * 1.6f * f.Px, f.At + f.Dir * (4f + 3f * k) * f.Px, f.At - side * 1.6f * f.Px }, new Color(1f, 1f, 0.9f, k));
        }
    }
}

/// <summary>
/// The smear a fast cut leaves: the strip the outer half of the blade has just swept, fading within a moment (in the weapon's
/// window). A frame step runs only while a piece of it is alive.
/// </summary>
public partial class SlashTrail : Node2D
{
    const float Life = 0.14f;
    struct Piece { public Vector2 Tip, Mid; public float Age; public bool Start; }
    readonly List<Piece> _pieces = new();
    bool _broken = true;

    public Action? Moved { get; set; }
    public bool Alive => _pieces.Count > 0;
    public int Count => _pieces.Count;
    public Rect2 Box { get; private set; }

    public SlashTrail() => SetProcess(false);

    /// <summary>The blade's point and its middle now (the window's pixels).</summary>
    public void Add(Vector2 tip, Vector2 mid)
    {
        if (!_broken && _pieces.Count > 0 && _pieces[^1].Tip.DistanceTo(tip) < 1.5f) return;
        _pieces.Add(new Piece { Tip = tip, Mid = mid, Start = _broken });
        _broken = false;
        Measure();
        SetProcess(true);
        QueueRedraw();
    }

    /// <summary>The next piece does not join the last (the cut is over).</summary>
    public void Break() => _broken = true;

    public void Clear()
    {
        _pieces.Clear();
        _broken = true;
        Box = default;
        SetProcess(false);
        QueueRedraw();
    }

    void Measure()
    {
        if (_pieces.Count == 0) { Box = default; return; }
        var box = new Rect2(_pieces[0].Tip, Vector2.Zero);
        foreach (var p in _pieces) box = box.Expand(p.Tip).Expand(p.Mid);
        Box = box.Grow(6);
    }

    public override void _Process(double delta)
    {
        for (var i = _pieces.Count - 1; i >= 0; i--)
        {
            var p = _pieces[i];
            p.Age += (float)delta;
            _pieces[i] = p;
        }
        while (_pieces.Count > 0 && _pieces[0].Age >= Life)
        {
            _pieces.RemoveAt(0);
            if (_pieces.Count > 0) { var p = _pieces[0]; p.Start = true; _pieces[0] = p; }
        }
        Measure();
        if (_pieces.Count == 0) SetProcess(false);
        Moved?.Invoke();
        QueueRedraw();
    }

    public override void _Draw()
    {
        for (var i = 1; i < _pieces.Count; i++)
        {
            var (a, b) = (_pieces[i - 1], _pieces[i]);
            if (b.Start) continue;
            Color C(float age, float strength) => new(1f, 1f, 1f, Mathf.Clamp(1f - age / Life, 0f, 1f) * strength);
            var uv = new[] { Vector2.Zero, Vector2.Zero, Vector2.Zero };
            DrawPrimitive(new[] { a.Tip, b.Tip, b.Mid }, new[] { C(a.Age, 0.75f), C(b.Age, 0.75f), C(b.Age, 0.1f) }, uv);
            DrawPrimitive(new[] { a.Tip, b.Mid, a.Mid }, new[] { C(a.Age, 0.75f), C(b.Age, 0.1f), C(a.Age, 0.1f) }, uv);
        }
    }
}
