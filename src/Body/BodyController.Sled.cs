using System;
using Godot;
using Lily.Platform;

namespace Lily.Body;

// Thrown hard, she may come down on one of her shields and slide on it, standing, instead of tumbling (whether and on which: SledPick, set by
// Brain.ShieldExtras.cs). The first touch of a throw flicks her up and round onto her feet; from there she slides, slower and slower. Off the
// end of a window she sails on and comes down on what is below, still on it; the edge of the desktop sends her back. A step per frame only
// while it lasts; a grab or anything else ends it at once (StopTween).
public partial class BodyController
{
    /// <summary>Asked at the first touch of a throw that is fast enough: the shield she lands on, or null = she tumbles.</summary>
    public Func<string?>? SledPick { get; set; }
    /// <summary>The least sideways speed (px/s) for it, the fastest she slides, and how fast she loses speed (px/s each second).</summary>
    public float SledMinSpeed { get; set; } = 700f;
    public float SledMaxSpeed { get; set; } = 1500f;
    public float SledFriction { get; set; } = 620f;
    public bool Sledding => _sledding;
    /// <summary>The last throw ended on a shield (still true while <see cref="TumbleEnded"/> is raised).</summary>
    public bool RodeSled { get; private set; }
    /// <summary>How far the last ride went, desktop px.</summary>
    public float SledDistance { get; private set; }
    /// <summary>She has her feet on it ("on"), bounced off the desktop's edge ("bump"), or stepped off at the end ("off").</summary>
    public event Action<string>? SledMoment;

    const double SledFlick = 0.28;                                       // seconds from the touch until she stands on it
    static readonly Vector2 SledNear = new(-17, 1), SledFar = new(15, -7);
    const int SledStill = 6;                                             // lily_swing's deep crouch (as drawn by lily_sled.py)

    bool _sledding, _sledAsked, _sledUp;
    Texture2D? _sledFlat;
    float _sledX, _sledY, _sledFromY, _sledV, _sledVy, _sledTurn, _sledDust;     // _sledX/_sledY = her window's place
    double _sledTime;
    WindowId _sledOn = WindowId.None;
    SledTrail? _sledTrail;
    public SledTrail? SledDust => _sledTrail;

    /// <summary>How much higher she stands on it.</summary>
    float SledLift => _sledFlat == null ? 0 : (_sledFlat.GetHeight() - 3) * BodySprite.ArtScale;

    /// <summary>The first touch of a throw (from TumbleStep): true if she goes on riding a shield.</summary>
    bool TrySled(float surface, WindowId onto)
    {
        if (_sledAsked || _tumbleMode != TumbleMode.Free) return false;
        _sledAsked = true;                                               // one chance per throw
        var (v, angle, centre) = (_tVel.X, Mathf.Wrap(_tAngle, -Mathf.Pi, Mathf.Pi), _tPos);
        if (Math.Abs(v) < SledMinSpeed * K || SledPick?.Invoke() is not { } id || ShieldFlat(id) is not { } flat
            || _sprite.Swinger is not { Loaded: true } swinger || !_sprite.HasAnimation("swingbody_side") || _sprite.FrameCount("swingbody_side") <= SledStill) return false;

        StopTween();                                                     // the tumble is over; she is still in the air
        _sledding = true;
        _sledUp = true;
        _sledFlat = flat;
        _sledOn = onto;
        _sledV = Math.Sign(v) * Math.Min(Math.Abs(v), SledMaxSpeed * K);
        _sledVy = 0;
        _sledTime = 0;
        _sledDust = 0;
        SledDistance = 0;
        _sledTurn = angle;
        (_sledX, _sledFromY) = (centre.X - _win.Size.X / 2f, centre.Y - _win.Size.Y / 2f);
        _sledY = SledRest(surface);
        FacingRight = v > 0;
        _sprite.Face(FacingRight);
        _sprite.Play(SwingBody(FacingRight));
        swinger.HoldNothing();
        SledPose(0);
        SledPlace(_sledFromY);
        _sprite.SetRoll(_sledTurn == 0 ? 0.01f : _sledTurn);

        if (_sledTrail == null)
        {
            _sledTrail = new SledTrail();
            AddChild(_sledTrail);
            _sledTrail.Open(_win.Position);
        }
        var reach = (int)(_sledV * _sledV / (2 * SledFriction * K)) + 200;
        var high = (int)(34 * BodySprite.ArtScale);
        var from = (int)centre.X;
        _sledTrail.Begin(new Rect2I(v > 0 ? from - 120 : from - reach, (int)surface - high, reach + 120, high + 2));
        SetProcess(true);
        return true;
    }

    float SledRest(float surface) => surface - BodySprite.FeetY - SledLift;

    void SledPlace(float y) => _win.Position = new Vector2I(Mathf.RoundToInt(_sledX), Mathf.RoundToInt(y));

    /// <summary>Arms out for balance, waving the more the faster she goes.</summary>
    void SledPose(float wave)
    {
        if (_sprite.Swinger is not { } swinger) return;
        var s = swinger.Shoulder(SledStill);
        var w = Mathf.Sin((float)_sledTime * 13f) * wave;
        _sprite.ShowSwing(new SwingRig.Pose(SledStill, s + SledNear + new Vector2(0, 5 * w), 0, 0, true, SledFar + new Vector2(0, -6 * w)));
    }

    void SledShow()
    {
        if (_sprite.Swinger is not { } swinger || _sledFlat == null) return;
        // its middle under her feet: 3 art px behind her near shoulder as she faces left
        var x = BodySprite.FrameToWindow(new Vector2(swinger.Shoulder(SledStill).X + 3, 0)).X;
        if (FacingRight) x = BodySprite.WindowSize.X - x;
        _sprite.ShowCover(_sledFlat, new Vector2(x, BodySprite.FeetY + SledLift - _sledFlat.GetHeight() * BodySprite.ArtScale / 2f), FacingRight);
    }

    void SledStep(double delta)
    {
        var dt = (float)Math.Clamp(delta, 0.001, 0.04);
        if (State != BodyState.Falling || Asleep) { EndSled(); return; }
        _sledTime += dt;
        SledMove(_sledV * dt);
        if (_sledUp)                                                     // flicked up off the ground and round onto her feet
        {
            var f = Mathf.Clamp((float)(_sledTime / SledFlick), 0f, 1f);
            SledPlace(Mathf.Lerp(_sledFromY, _sledY, f) - Mathf.Sin(f * Mathf.Pi) * 44f * K);
            _sprite.SetRoll(_sledTurn * (1f - f) * (1f - f));
            if (f < 1f) return;
            _sledUp = false;
            _sprite.EndRoll();
            SledShow();
            SledLand();
            SledMoment?.Invoke("on");
            return;
        }

        var x = SledCentre;
        var surface = (float)ScreenAtX((int)x).End.Y;
        if (!_sledOn.IsNone)
        {
            if (_sensor.TryGetBounds(_sledOn, out var r) && x >= r.X && x <= r.Right && _sensor.IsTopEdgeVisible(_sledOn, (int)x)) surface = r.Y;
            else _sledOn = WindowId.None;                                // off its end, or it is gone from under her
        }
        var rest = SledRest(surface);
        if (_sledY < rest - 1f)                                          // in the air: down to the ground or the first top edge on the way
        {
            _sledVy += TumbleGravity * K * dt;
            var next = _sledY + _sledVy * dt;
            foreach (var id in _sensor.StandableWindows(PerchMinTopY))
            {
                if (!_sensor.TryGetBounds(id, out var r) || x < r.X || x > r.Right || r.Y >= surface) continue;
                var there = SledRest(r.Y);
                if (there < _sledY - 1f || there > next || !_sensor.IsTopEdgeVisible(id, (int)x)) continue;
                (rest, surface, _sledOn) = (there, r.Y, id);
            }
            _sledY = Math.Min(next, rest);
            if (_sledY >= rest) { _sledVy = 0; SledLand(); }
        }
        else
        {
            _sledY = rest;
            _sledV = Mathf.MoveToward(_sledV, 0, SledFriction * K * dt);
            _sledDust -= Math.Abs(_sledV) * dt;
            if (_sledDust <= 0)
            {
                _sledDust = 38 * K;
                _sledTrail?.Puff(new Vector2(x - Math.Sign(_sledV) * 20 * BodySprite.ArtScale, surface - 2), Math.Abs(_sledV) / (SledMaxSpeed * K) * 0.35f, -Math.Sign(_sledV));
            }
            if (Math.Abs(_sledV) < 40f * K) { SledOff(surface); return; }
        }
        SledPlace(_sledY);
        SledPose(Mathf.Clamp(Math.Abs(_sledV) / (SledMaxSpeed * K), 0.15f, 1f));
    }

    float SledCentre => _sledX + _win.Size.X / 2f;

    /// <summary>Along the ground; the outer edge of all the monitors, and a step in the ground between two of them, send her back.</summary>
    void SledMove(float dx)
    {
        var half = _win.Size.X / 2f;
        var (minX, maxX) = (int.MaxValue, int.MinValue);
        foreach (var sc in Screens()) { minX = Math.Min(minX, sc.Position.X); maxX = Math.Max(maxX, sc.End.X); }
        var next = _sledX + dx;
        var step = !_sledUp && _sledOn.IsNone && ScreenAtX((int)(next + half)).End.Y < ScreenAtX((int)SledCentre).End.Y && _sledY >= SledRest(ScreenAtX((int)SledCentre).End.Y) - 1f;
        if (minX < maxX && (dx < 0 && next < minX || dx > 0 && next > maxX - _win.Size.X) || step)
        {
            _sledV *= -0.45f;
            if (!_sledUp) { LandSquash(0.5f); SledMoment?.Invoke("bump"); }
            return;                                                      // (she goes on backwards: that is what a bump does)
        }
        _sledX = next;
        SledDistance += Math.Abs(dx);
    }

    void SledLand()
    {
        LandSquash(0.7f);
        _sledTrail?.Puff(new Vector2(SledCentre, _sledY + BodySprite.FeetY + SledLift - 2), 0.5f, -Math.Sign(_sledV));
    }

    /// <summary>It has come to a stop: it goes into her pouch and she is on her feet again.</summary>
    void SledOff(float surface)
    {
        var onto = _sledOn;
        var lift = SledLift;
        var at = _sprite.CoverBox.GetCenter();
        _sledV = 0;
        SledPlace(_sledY);
        _sledding = false;                                               // (no more steps; EndCover hides the shield if this is cut short)
        _tween = CreateTween();
        _coverTween = _tween;
        _tween.TweenInterval(0.25);
        _tween.TweenMethod(Callable.From<float>(f =>
        {
            _sprite.MoveCover(at.Lerp(Pocket, f), 1f - 0.7f * f);
            SledPlace(_sledY + lift * f);
        }), 0f, 1f, 0.22);
        _tween.TweenCallback(Callable.From(() =>
        {
            _coverTween = null;
            _tween = null;
            _sprite.HideCover();
            _sledFlat = null;
            if (onto.IsNone || !_sensor.IsStandable(onto, PerchMinTopY))
            {
                if (onto.IsNone) { StartOnGround(); LandSquash(0.5f); Landed?.Invoke(); } else { SetState(BodyState.Ground); Fall(); }
            }
            else { SetState(BodyState.Ground); PerchOn(onto, false); }
            RodeSled = true;
            SledMoment?.Invoke("off");
            TumbleEnded?.Invoke();
            RodeSled = false;
        }));
    }

    void EndSled()
    {
        if (_sledFlat == null) return;
        _sledding = false;
        _sledFlat = null;
        _sprite.EndRoll();
        _sprite.HideCover();
    }

    /// <summary>Debug: thrown sideways, hard enough for a ride, toward the side with more room.</summary>
    public string DebugSled()
    {
        if (!DebugReady(out var why)) return why;
        var room = UsableRect();
        var side = CentreX < room.Position.X + room.Size.X / 2 ? 1 : -1;
        return StartTumble(new Vector2(side * 1300f * K, -500f * K), side * 5f) ? "thrown: she lands on her shield and slides" : "she cannot be thrown right now";
    }
}
