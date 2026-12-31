using System;
using System.Collections.Generic;
using System.Numerics;

namespace Lily.Body;

/// <summary>A flat piece of the desktop she can use: a segment A→B (desktop px) and the way it faces (a unit vector pointing away from the solid side).</summary>
public readonly record struct Surf(Vector2 A, Vector2 B, Vector2 N)
{
    /// <summary>Faces up: she can land on it and run along it (the floor, the top of a window).</summary>
    public bool Platform => N.Y < -0.7f;
    public Vector2 Closest(Vector2 p)
    {
        var ab = B - A;
        var len2 = ab.LengthSquared();
        var t = len2 < 1e-3f ? 0f : Math.Clamp(Vector2.Dot(p - A, ab) / len2, 0f, 1f);
        return A + ab * t;
    }
}

/// <summary>
/// How she fights the pointer with a blade: live, not played from key poses, and anywhere on her screen. Every frame she is told where the
/// pointer is, and she answers with where she is (her middle), how she is turned, and what to show (blade angle, arm, body still, roll), so
/// every attack is aimed at where the pointer is now.
/// She gets about by running along what she stands on (the floor, the top of a window), jumping off it and, once in the air, by pushing off
/// the air itself (the air walk), so no height is out of reach. And she uses surfaces: the walls and ceiling of her screen and the sides and
/// undersides of windows are somewhere she can put her feet (she turns to lie against them) and kick off from toward the pointer, which also
/// gives her air steps back. Between attacks she keeps the blade up and chains on from where it is; she never goes back to a stance.
/// No Godot types: the numbers can be simulated on their own (the body, <see cref="BodyController"/>, turns the answers into poses).
/// All lengths are desktop px (y grows downward), angles degrees: for the blade 0 = ahead of her, 90 = straight up, ±180 = behind.
/// </summary>
public sealed partial class Duel
{
    public enum Phase { Ready, Crouch, Windup, Strike, Follow, Cling, Fall }
    public enum Kind { Cut, Thrust, Spin }
    enum Prep { Jump, Step, Kick }

    /// <summary>
    /// What the weapon, she and her screen are like. Reach = shoulder to the blade's point at arm's length; Arm = shoulder to fist; Feet = how far her
    /// feet are below her middle; ShoulderFwd / ShoulderUp = where her shoulder is from her middle when she stands (ahead of it, above it);
    /// Bounds = the room she may be in (left, top, right, floor: where her feet stand on the floor).
    /// </summary>
    public sealed record Spec(float Reach, float Arm, float Weight, bool OneHanded, float Gravity, float JumpMax, float RunSpeed, float SpinClear,
        bool CanThrust, bool CanSpin, int Attacks, float Seconds, float Stance, float Feet, float ShoulderFwd, float ShoulderUp,
        float Left, float Top, float Right, float Floor, int AirSteps = 7);

    const float Rad = 180f / MathF.PI;
    const float Gain = 7f, Accel = 7000f;
    readonly Spec _s;
    readonly Func<float> _rng;
    readonly Surf[] _bounds;

    public Duel(Spec spec, Vector2 centre, bool right, Func<float>? rng = null)
    {
        _s = spec;
        Right = right;
        _rng = rng ?? new Random().NextSingle;
        Blade = spec.Stance;
        Arm = 1f;
        _gap = 0.1f;
        C = centre;
        _bounds = new[]
        {
            new Surf(new(spec.Left, spec.Floor), new(spec.Right, spec.Floor), new(0, -1)),            // the floor
            new Surf(new(spec.Left, spec.Top), new(spec.Left, spec.Floor), new(1, 0)),                // her screen's left edge
            new Surf(new(spec.Right, spec.Top), new(spec.Right, spec.Floor), new(-1, 0)),             // its right edge
            new Surf(new(spec.Left, spec.Top), new(spec.Right, spec.Top), new(0, 1)),                 // and the ceiling
        };
        Support = _bounds[0];
        Enter(Phase.Ready);
    }

    /// <summary>The windows (and anything else) she may use besides the room itself: set by whoever owns the desktop, as often as it changes.</summary>
    public IReadOnlyList<Surf> Surfaces { get; set; } = Array.Empty<Surf>();

    // ---- What she shows now ---------------------------------------------------------------------------------------------
    public Phase Now { get; private set; }
    public Kind Move { get; private set; } = Kind.Cut;
    public bool Right { get; private set; }
    /// <summary>Her middle (desktop px) and her speed.</summary>
    public Vector2 C { get; private set; }
    public Vector2 V { get; private set; }
    /// <summary>The surface she stands on (null in the air).</summary>
    public Surf? Support { get; private set; }
    public bool Grounded => Support != null;
    /// <summary>How high her feet are above the floor (px).</summary>
    public float Up => Math.Max(0f, _s.Floor - (C.Y + _s.Feet));
    /// <summary>How she is turned to lie against a wall or the ceiling (degrees, 0 = upright), and her spin in an attack (degrees, forward).</summary>
    public float Tilt { get; private set; }
    public float Roll { get; private set; }
    public float Blade { get; private set; }
    public float Arm { get; private set; }
    /// <summary>How far the pose is her own (1) and not the stance (0).</summary>
    public float Mix { get; private set; }
    public float Bob { get; private set; }
    public int Frame { get; private set; } = -1;
    /// <summary>True while the blade is swung hard (it may hit; it leaves its smear).</summary>
    public bool Trail { get; private set; }
    /// <summary>True while she crouches to push off (the body is pressed down).</summary>
    public bool Crouching => Now is Phase.Crouch or Phase.Cling;
    public bool Done { get; private set; }
    public int Swings { get; private set; }
    public bool Started { get; private set; }
    public bool Landed { get; private set; }
    public float LandHard { get; private set; }
    public bool Turned { get; private set; }
    /// <summary>True for the frame she pushes off (the ground, the air or a surface); the other two say which, and the push-off's place.</summary>
    public bool Stepped { get; private set; }
    public bool SteppedInAir { get; private set; }
    public bool KickedOff { get; private set; }
    public Vector2 StepAt { get; private set; }
    public int AirSteps { get; private set; }
    public int Kicks { get; private set; }
    public int Clings { get; private set; }
    public int Landings { get; private set; }
    public int Jumps { get; private set; }
    public float Bearing { get; private set; }
    public float Elapsed { get; private set; }
    /// <summary>The surface she lies against while she clings (for the self-test).</summary>
    public Surf? Clinging { get; private set; }

    float _t, _bv, _flipAt = -1f, _span, _sweep = 1f, _lastSweep, _bobT, _gap = 0.1f, _stepCool, _airTime, _kickCool;
    bool _wantSpin, _wantThrust, _leapSpin, _varied, _wantKick, _toFloor;
    Kind? _lastMove;
    Prep _prep;
    Surf? _kickSurf;
    int _stepsUsed;
    Vector2 _kickGoal, _prepGoal;
    float Dir => Right ? 1f : -1f;
    float Heavy => _s.Weight;
    float R => _s.Reach;
    Vector2 Shoulder => C + new Vector2(Dir * _s.ShoulderFwd, -_s.ShoulderUp);
    Vector2 Feet => C + new Vector2(0f, _s.Feet);

    void Enter(Phase p)
    {
        Now = p;
        _t = 0;
        if (p == Phase.Ready)
        {
            _leapSpin = _rng() < 0.45f;
            _wantSpin = _s.CanSpin && _rng() < 0.2f;
            _wantThrust = _s.CanThrust && _rng() < 0.35f;
            _varied = _rng() < 0.8f;                                      // (most of the time not the same move twice running)
            _wantKick = _rng() < 0.55f;                                    // (and now and then she would rather come off a wall)
        }
    }

    /// <summary>
    /// Drives the blade's angle toward <paramref name="target"/> like a spring that can only turn so fast: it picks up speed, keeps its
    /// momentum and eases in (a heavy weapon is softer and slower), so one move runs on into the next without a snap.
    /// </summary>
    void Drive(float target, float stiff, float vmax, float dt, float damp = 1f)
    {
        var a = stiff * (target - Blade) - 2f * MathF.Sqrt(stiff) * damp * _bv;
        _bv = Math.Clamp(_bv + a * dt, -vmax, vmax);
        Blade += _bv * dt;
    }

    static float Smooth(float p) { p = Math.Clamp(p, 0f, 1f); return p * p * p * (p * (p * 6f - 15f) + 10f); }

    // ---- Where she wants to be ------------------------------------------------------------------------------------------------

    /// <summary>The highest surface she can stand on under <paramref name="x"/> at or below <paramref name="y"/> (the y it is at).</summary>
    float FloorBelow(float x, float y)
    {
        var best = _s.Floor;
        foreach (var s in Surfaces)
            if (s.Platform && x >= s.A.X && x <= s.B.X && s.A.Y >= y && s.A.Y < best) best = s.A.Y;
        return best;
    }

    /// <summary>The place for her middle from where an attack of this kind on the pointer reaches it: beside it, at the distance the blade reaches.</summary>
    Vector2 AttackPos(Kind k, Vector2 pointer)
    {
        var r = (k == Kind.Spin ? 0.62f : k == Kind.Thrust ? 0.85f : 0.6f) * R;
        float y;
        if (k == Kind.Spin)
        {
            y = pointer.Y;                                               // the circle of the blade is centred on her middle: level with the pointer...
            var low = FloorBelow(pointer.X, pointer.Y) - _s.Feet - _s.SpinClear;
            y = Math.Min(y, low);                                         // ...and her feet clear of what is under her
        }
        else if (Grounded) y = C.Y;                                      // on the ground she can only come at it from where she stands
        else y = pointer.Y + 0.12f * R + _s.ShoulderUp;                  // in the air: her shoulder a little below the pointer, for a cut that rises
        var dy = k == Kind.Spin ? pointer.Y - y : Math.Clamp(pointer.Y - (y - _s.ShoulderUp), -0.9f * r, 0.9f * r);
        dy = Math.Clamp(dy, -0.9f * r, 0.9f * r);
        var dx = MathF.Sqrt(Math.Max(r * r - dy * dy, 0.02f * R * R));
        var x = pointer.X - Dir * (dx + (k == Kind.Spin ? 0f : Dir * _s.ShoulderFwd * 0f));
        return new Vector2(Math.Clamp(x, _s.Left + _s.Feet, _s.Right - _s.Feet), Math.Clamp(y, _s.Top + _s.Feet, _s.Floor - _s.Feet));
    }

    Kind Pick(Vector2 pointer, float dist)
    {
        var above = Shoulder.Y - pointer.Y;
        Kind k;
        if (Uses("cyclone") && _s.CanSpin) return Kind.Spin;
        if (Uses("buster")) return Kind.Cut;
        if (_wantSpin) k = Kind.Spin;
        else if (above > 0.55f * R && _s.CanSpin && _leapSpin) k = Kind.Spin;           // far up: a spin where she gets to
        else if (MathF.Abs(Bearing) > 110f && _s.CanSpin && dist < R) k = Kind.Spin;      // behind her: round she goes
        else if (_wantThrust && MathF.Abs(Bearing) < 30f) k = Kind.Thrust;
        else k = Kind.Cut;
        if (_varied && _lastMove == k)                                    // not the same move twice running, when there is another
            k = k switch
            {
                Kind.Cut => _s.CanThrust && MathF.Abs(Bearing) < 30f ? Kind.Thrust : Kind.Cut,
                Kind.Thrust => Kind.Cut,
                _ => Kind.Cut,
            };
        return k;
    }

    // ---- The frame --------------------------------------------------------------------------------------------------------------

    /// <summary>One frame: where the pointer is now.</summary>
    public void Step(float dt, Vector2 pointer)
    {
        dt = Math.Clamp(dt, 0.001f, 0.05f);
        Elapsed += dt;
        WatchPointer(dt, pointer);
        if (Quick > 1f) dt = Math.Min(dt * Quick, 0.05f);
        _t += dt;
        _stepCool = Math.Max(0f, _stepCool - dt);
        _kickCool = Math.Max(0f, _kickCool - dt);
        Started = Landed = Turned = Stepped = KickedOff = false;
        var sh = Shoulder;
        var d = pointer - sh;
        Bearing = MathF.Atan2(-d.Y, d.X * Dir) * Rad;
        var dist = d.Length();
        var dxf = d.X * Dir;
        Bob = 0f;
        Mix = Math.Min(1f, Mix + (Now == Phase.Ready ? 7f : 14f) * dt);
        var heavyK = 1f - 0.5f * Heavy;                                   // a heavy weapon turns softer
        if (Now != Phase.Cling) Tilt = LerpDeg(Tilt, 0f, 1f - MathF.Exp(-16f * dt));         // upright again, quickly, once she is off the wall

        switch (Now)
        {
            case Phase.Ready:
            {
                Trail = false;
                Roll = 0f;
                Frame = -1;
                Arm = Math.Min(1f, Arm + 8f * dt);
                // between attacks the blade stays up and loosely on the pointer (never back in a stance), so the next attack starts from here
                Drive(Math.Clamp(0.5f * Bearing + 0.5f * _s.Stance, -40f, 110f), 220f * heavyK, 600f, dt);
                var kind = Pick(pointer, dist);
                if (Elapsed - _flipAt > 0.3f && dxf < -0.2f * R && _kickSurf == null)          // the pointer is behind her: she turns to it
                {
                    Right = !Right;
                    V = new Vector2(V.X * 0.2f, V.Y);
                    _flipAt = Elapsed;
                    Turned = true;
                    _turns.Enqueue(Elapsed);
                    break;
                }
                var over = Elapsed > _s.Seconds || Swings >= _s.Attacks;
                if (over)
                {
                    if (Support is { } here && here.A.Y == _s.Floor && here.Platform && Math.Abs(here.A.X - _s.Left) < 0.5f) { Done = true; break; }       // (down on the floor)
                    _toFloor = true;                                      // she comes down to the floor first, then it is over
                    Enter(Phase.Fall);
                    break;
                }
                var goal = _kickSurf != null ? _kickGoal : AttackPos(kind, pointer);
                // the moment to go: the pointer is where the blade will reach it
                var go = _kickSurf == null && kind switch
                {
                    Kind.Cut => dist <= 0.92f * R && dist >= 0.2f * R && dxf > -0.1f * R,
                    Kind.Thrust => dist <= 0.97f * R && dist >= 0.3f * R && MathF.Abs(Bearing) < 35f,
                    _ => dist <= 0.8f * R * (Art?.Reach ?? 1f) && Math.Abs(C.Y - pointer.Y) < 0.3f * R * (Art?.Reach ?? 1f) && (!Grounded || _s.SpinClear <= 2f),
                };
                Locomote(dt, goal, kind, pointer);
                if (Now != Phase.Ready || _t < _gap || Art != null && _charge > 0f) break;
                if (!go && !(_t > _gap + 1.6f && dist < 1.3f * R && Elapsed - _flipAt > 0.3f)) break;
                Move = kind;
                // one cut runs on into the next: from a blade that is high, a cut down; from a low one, a cut up (else they alternate)
                var diff = Blade - Bearing;
                _sweep = diff > 12f ? -1f : diff < -12f ? 1f : _lastSweep != 0f ? -_lastSweep : Bearing > 20f ? 1f : -1f;
                Begin(Move == Kind.Spin ? Phase.Strike : Phase.Windup);
                break;
            }
            case Phase.Crouch:
            {
                Trail = false;
                Frame = 2;
                Drive(40f, 500f * heavyK, 700f, dt);
                if (!Grounded) V = V * MathF.Exp(-9f * dt);                // (a step in the air: she tucks up where she is for a moment)
                C += V * dt;
                if (_t < (Grounded ? 0.09f : 0.05f) + 0.05f * Heavy) break;
                Push(pointer);
                break;
            }
            case Phase.Windup:
            {
                Trail = false;
                Track(dt, AttackPos(Move, pointer), 1f);
                var wind = Move == Kind.Thrust ? Bearing : _sweep > 0 ? Bearing - 65f : Bearing + 80f;      // up-cuts start low, down-cuts high
                Drive(Math.Clamp(wind, -120f, 200f), (Move == Kind.Thrust ? 900f : 1100f) * heavyK, 1400f * heavyK, dt, 0.85f);
                Arm = Move == Kind.Thrust ? Math.Max(0.35f, Arm - 6f * dt) : Math.Min(1f, Arm + 8f * dt);
                Frame = Move == Kind.Thrust ? 3 : -1;
                if (_t >= _span) Begin(Phase.Strike);
                break;
            }
            case Phase.Strike:
            {
                Trail = true;
                if (Move == Kind.Spin)
                {
                    var time = 0.26f + 0.16f * Heavy;
                    Roll = 360f * Smooth(_t / time);                       // eased in and out: a heavy blade has to be got round
                    Drive(5f, 400f * heavyK, 900f, dt);
                    Arm = Math.Min(1f, Arm + 8f * dt);
                    Frame = 3;
                    Track(dt, AttackPos(Kind.Spin, pointer), 1.4f);
                    if (_t >= time) { Roll = 0f; Enter(Phase.Follow); }
                    break;
                }
                if (Move == Kind.Thrust)
                {
                    Arm = Math.Min(1f, Arm + 14f * dt);
                    Drive(Bearing, 1800f * heavyK, 1800f, dt);
                    Frame = 4;
                    Track(dt, AttackPos(Kind.Thrust, pointer), 2.2f);
                    if (_t >= 0.17f) Enter(Phase.Follow);
                    break;
                }
                Frame = -1;
                var target = Math.Clamp(Bearing + _sweep * 28f, -120f, 200f);
                Drive(target, 2600f * heavyK, 2600f - 1000f * Heavy, dt, 0.9f);
                Track(dt, AttackPos(Kind.Cut, pointer), 2.2f);
                if (_t >= 0.04f && _sweep * (Blade - target) >= -10f || _t > 0.4f) Enter(Phase.Follow);
                break;
            }
            case Phase.Follow:
            {
                Trail = _t < 0.03f;
                Frame = Move == Kind.Spin ? 3 : -1;
                Drive(Blade + _sweep * 10f, 300f * heavyK, 900f, dt);      // the blade runs on a little and settles
                Track(dt, AttackPos(Move == Kind.Spin ? Kind.Spin : Kind.Cut, pointer), 1f);
                if (_t >= 0.04f + 0.07f * Heavy)
                {
                    AttackOver();
                    Trail = false;
                    _lastMove = Move;
                    _lastSweep = Move is Kind.Cut ? _sweep : 0f;
                    _gap = 0.03f + 0.09f * Heavy;
                    Enter(Phase.Ready);                                    // (in the air she stays up there: the air walk)
                }
                break;
            }
            case Phase.Cling:
            {
                Trail = false;
                Frame = 2;
                V = Vector2.Zero;
                Drive(40f, 500f * heavyK, 700f, dt);
                var s = Clinging!.Value;
                var onIt = s.Closest(C);
                C = Vector2.Lerp(C, onIt + s.N * _s.Feet, 1f - MathF.Exp(-26f * dt));       // her feet on it, her body turned to lie against it (she glides in)
                Tilt = LerpDeg(Tilt, MathF.Atan2(s.N.X, -s.N.Y) * Rad, 1f - MathF.Exp(-22f * dt));
                if (_t < 0.1f + 0.05f * Heavy) break;
                Push(pointer);
                break;
            }
            case Phase.Fall:
            {
                Trail = false;
                Frame = -1;
                Roll = 0f;
                Drive(Math.Clamp(0.5f * Bearing + 0.5f * _s.Stance, -40f, 110f), 220f * heavyK, 600f, dt);
                var wantX = Math.Clamp(Gain * 0.5f * (AttackPos(Kind.Cut, pointer).X - C.X), -_s.RunSpeed, _s.RunSpeed);
                V = new Vector2(V.X + Math.Clamp(wantX - V.X, -2500f * dt, 2500f * dt), V.Y);
                Fly(dt, 1f);
                break;
            }
        }
    }

    // ---- Moving about -----------------------------------------------------------------------------------------------------------

    /// <summary>
    /// Gets her toward <paramref name="goal"/> (a place for her middle): she runs along what she stands on, jumps off it when the goal is above or
    /// beyond its edge, pushes off the air when she is up there and the goal is far, and, when she has no more air steps (or fancies it), goes to a
    /// surface to kick off from.
    /// </summary>
    void Locomote(float dt, Vector2 goal, Kind kind, Vector2 pointer)
    {
        var toGoal = goal - C;
        if (_kickSurf is { } ks)                                          // on her way to a surface: it may have moved
        {
            var on = ks.Closest(C);
            _kickGoal = on + ks.N * _s.Feet;
            goal = _kickGoal;
            toGoal = goal - C;
            if (toGoal.Length() < 42f) { Cling(ks, on); return; }
        }
        if (Grounded)
        {
            var s = Support!.Value;
            var want = Math.Clamp(Gain * toGoal.X, -_s.RunSpeed, _s.RunSpeed);
            // the goal is far below and she is on a window: she walks off the nearer end
            var stepOff = s != _bounds[0] && toGoal.Y > 0.45f * R && _kickSurf == null;
            if (stepOff)
            {
                var ex = C.X - s.A.X < s.B.X - C.X ? s.A.X - 30f : s.B.X + 30f;
                want = Math.Clamp(Gain * (ex - C.X), -_s.RunSpeed, _s.RunSpeed);
            }
            V = new Vector2(V.X + Math.Clamp(want - V.X, -Accel * dt, Accel * dt), 0f);
            var nx = C.X + V.X * dt;
            var edge = nx < s.A.X || nx > s.B.X;
            if (stepOff && edge) { C = new Vector2(nx, C.Y); Support = null; _stepCool = 0.1f; return; }          // (off the edge: she falls)
            nx = Math.Clamp(nx, Math.Max(s.A.X, _s.Left + _s.Feet), Math.Min(s.B.X, _s.Right - _s.Feet));
            C = new Vector2(nx, C.Y);
            _bobT += dt * 16f;
            Bob = MathF.Abs(MathF.Sin(_bobT)) * 7f * Math.Min(1f, MathF.Abs(V.X) / (0.5f * _s.RunSpeed));
            var rise = Shoulder.Y - pointer.Y;                              // how far above her shoulder the pointer is
            var above = C.Y - goal.Y;                                      // how far above her the goal is
            var wantUp = _kickSurf == null && rise > 0.5f * R || above > 0.25f * R || kind == Kind.Spin && _kickSurf == null && _s.SpinClear > 2f && above > 8f;
            var beyond = edge && MathF.Abs(toGoal.X) > 0.3f * R;          // the goal is past the edge of what she stands on
            var jumpGoal = _kickSurf == null && rise > 0.5f * R ? new Vector2(goal.X, Math.Min(goal.Y, pointer.Y + 0.12f * R + _s.ShoulderUp)) : goal;
            if ((wantUp || beyond) && _stepCool <= 0f) { Prepare(Prep.Jump, jumpGoal); return; }
            if (_kickSurf == null && _wantKick && toGoal.Length() > 1.0f * R && _kickCool <= 0f && PickKick(goal, pointer)) { Prepare(Prep.Jump, _kickGoal); }
            return;
        }
        // in the air: a little air control, a gentle fall, and a push off the air when the goal is far
        _airTime += dt;
        var air = Math.Clamp(Gain * 0.6f * toGoal.X, -1.4f * _s.RunSpeed, 1.4f * _s.RunSpeed);
        V = new Vector2(V.X + Math.Clamp(air - V.X, -2500f * dt, 2500f * dt), V.Y);
        var steps = _s.AirSteps - _stepsUsed;
        Fly(dt, steps > 0 ? 0.3f : 1f);
        if (steps > 0 && _kickSurf == null && MathF.Abs(toGoal.Y) < 0.7f * R)                    // she can still push off the air: she keeps about the height the goal asks for (it is hers to hold: the air walk)
            V = new Vector2(V.X, V.Y + Math.Clamp(26f * toGoal.Y - 8f * V.Y - _s.Gravity * 0.3f * 0.5f, -3500f, 3500f) * dt);
        if (Now != Phase.Ready || Grounded) return;
        _bobT += dt * 16f;
        Bob = MathF.Abs(MathF.Sin(_bobT)) * 5f * Math.Min(1f, MathF.Abs(V.X) / (0.5f * _s.RunSpeed));
        var far = toGoal.Length() > 0.35f * R;
        var higher = toGoal.Y < -0.12f * R;
        var lower = toGoal.Y > 0.5f * R;
        if (_stepCool > 0f || !far || !(higher || toGoal.Length() > 1.2f * R || lower && V.Y < 200f)) return;
        if (_kickSurf == null && (steps <= 0 || _wantKick && toGoal.Length() > 1.0f * R) && _kickCool <= 0f && PickKick(goal, pointer)) { goal = _kickGoal; }
        if (steps <= 0 && _kickSurf == null) return;                       // nothing to push off: she falls
        Prepare(Prep.Step, goal);
    }

    /// <summary>A surface worth kicking off from on the way to <paramref name="goal"/>: one she can reach that faces the way she wants to go.</summary>
    bool PickKick(Vector2 goal, Vector2 pointer)
    {
        Surf? best = null;
        var bestScore = float.MaxValue;
        var onward = (pointer - C).Length();
        void Consider(Surf s)
        {
            if (s.Platform) return;
            var p = s.Closest(C);
            var to = pointer - p;
            if (to.Length() < 1f || Vector2.Dot(Vector2.Normalize(to), s.N) < 0.2f) return;        // it must face where she is going (she can push away from it that way)
            var there = (p + s.N * _s.Feet - C).Length();
            if (there > 700f || there < 70f) return;
            var score = there + 0.7f * to.Length();
            if (to.Length() > onward + 0.2f * R || score >= bestScore) return;
            best = s;
            bestScore = score;
        }
        foreach (var s in _bounds) Consider(s);
        foreach (var s in Surfaces) Consider(s);
        if (best is not { } pick) { _kickCool = 0.6f; return false; }
        _kickSurf = pick;
        _kickGoal = pick.Closest(C) + pick.N * _s.Feet;
        return true;
    }

    void Prepare(Prep what, Vector2 goal)
    {
        _prep = what;
        _prepGoal = goal;
        Enter(Phase.Crouch);
    }

    /// <summary>She pushes off (end of the crouch, or of a cling): the ground, the air or a surface, toward where she wants to be.</summary>
    void Push(Vector2 pointer)
    {
        var goal = _kickSurf != null && Now != Phase.Cling ? _kickGoal : _prepGoal;
        var wasGrounded = Grounded;
        Stepped = true;
        SteppedInAir = !wasGrounded;
        StepAt = Feet;
        if (Now == Phase.Cling)
        {
            var s = Clinging!.Value;
            var aim = AttackPos(Kind.Cut, pointer);
            var dir = aim - C;
            dir = dir.LengthSquared() < 1f ? s.N : Vector2.Normalize(dir);
            if (Vector2.Dot(dir, s.N) < 0.35f) dir = Vector2.Normalize(dir + s.N * 0.8f);          // (she cannot push into the wall)
            V = dir * (1000f + 150f * (1f - Heavy));
            Clinging = null;
            _kickSurf = null;
            _kickCool = 0.8f;
            _stepsUsed = 0;                                               // a surface gives the air steps back
            Kicks++;
            KickedOff = true;
            Support = null;
            _stepCool = 0.2f;
            Tilt = Tilt;
        }
        else if (_prep == Prep.Jump)
        {
            var rise = Math.Max(C.Y - goal.Y, 0f);
            var h = Math.Clamp(rise * 1.05f, 0.3f * R, _s.JumpMax * Leap);
            V = new Vector2(Math.Clamp((goal.X - C.X) * 2.5f, -1.6f * _s.RunSpeed, 1.6f * _s.RunSpeed), -MathF.Sqrt(2f * _s.Gravity * h));
            Support = null;
            Jumps++;
            _stepCool = 0.25f;
        }
        else
        {
            var to = goal - C;
            var dir = to.LengthSquared() < 1f ? new Vector2(0, -1) : Vector2.Normalize(to);
            V = dir * Math.Clamp(to.Length() * 4f, 550f, 1150f);
            _stepsUsed++;
            AirSteps++;
            _stepCool = 0.17f;
        }
        Enter(Phase.Ready);
        _gap = 0.02f;
    }

    void Cling(Surf s, Vector2 on)
    {
        Clinging = s;
        Clings++;
        V = Vector2.Zero;
        Support = null;
        Enter(Phase.Cling);
        _kickGoal = on + s.N * _s.Feet;
    }

    /// <summary>
    /// In an attack she keeps with her goal: on the ground along it (faster in a lunge), in the air in both ways (she hangs there for the cut).
    /// </summary>
    void Track(float dt, Vector2 goal, float lunge)
    {
        if (Grounded)
        {
            var s = Support!.Value;
            var want = Math.Clamp(Gain * (goal.X - C.X), -_s.RunSpeed * lunge, _s.RunSpeed * lunge);
            if (lunge > 1.5f && Math.Abs(goal.X - C.X) > 0.1f * R) want = Math.Sign(goal.X - C.X) * _s.RunSpeed * lunge;
            V = new Vector2(V.X + Math.Clamp(want - V.X, -Accel * dt, Accel * dt), 0f);
            var nx = Math.Clamp(C.X + V.X * dt, Math.Max(s.A.X, _s.Left + _s.Feet), Math.Min(s.B.X, _s.Right - _s.Feet));
            C = new Vector2(nx, C.Y);
            return;
        }
        // a spring to the goal, strong enough to cancel gravity: she hangs where the pointer wants her
        var a = new Vector2(Math.Clamp(500f * (goal.X - C.X) - 44f * V.X, -9000f, 9000f), Math.Clamp(500f * (goal.Y - C.Y) - 44f * V.Y, -11000f, 11000f));
        V += a * dt;
        Advance(dt);
    }

    /// <summary>The air: gravity (a fraction of it while she can still push off), then wherever she lands.</summary>
    void Fly(float dt, float gravity)
    {
        V = new Vector2(V.X, V.Y + _s.Gravity * gravity * dt);
        if (Math.Abs(V.X) > 2200f) V = new Vector2(Math.Sign(V.X) * 2200f, V.Y);
        Advance(dt);
    }

    /// <summary>Carries her on by her speed: she lands on what she falls onto, and her room stops her (hard against a wall or the ceiling she clings to it).</summary>
    void Advance(float dt)
    {
        var before = Feet;
        C += V * dt;
        var f = _s.Feet;
        // the room
        if (C.X < _s.Left + f) { C = new Vector2(_s.Left + f, C.Y); if (V.X < -250f && Now == Phase.Ready && _kickCool <= 0f) { Cling(_bounds[1], new Vector2(_s.Left, C.Y)); return; } V = new Vector2(Math.Max(V.X, 0f), V.Y); }
        if (C.X > _s.Right - f) { C = new Vector2(_s.Right - f, C.Y); if (V.X > 250f && Now == Phase.Ready && _kickCool <= 0f) { Cling(_bounds[2], new Vector2(_s.Right, C.Y)); return; } V = new Vector2(Math.Min(V.X, 0f), V.Y); }
        if (C.Y < _s.Top + f) { C = new Vector2(C.X, _s.Top + f); if (V.Y < -250f && Now == Phase.Ready && _kickCool <= 0f) { Cling(_bounds[3], new Vector2(C.X, _s.Top)); return; } V = new Vector2(V.X, Math.Max(V.Y, 0f)); }
        // landing: from above, onto the floor or the top of a window
        if (V.Y < 0f) return;
        var after = Feet;
        Surf? hit = null;
        foreach (var s in Candidates())
        {
            if (!s.Platform || after.X < s.A.X || after.X > s.B.X) continue;
            if (_toFloor && s != _bounds[0]) continue;
            if (before.Y > s.A.Y + 2f || after.Y < s.A.Y) continue;
            if (hit == null || s.A.Y < hit.Value.A.Y) hit = s;
        }
        if (hit is not { } land) return;
        var hard = Math.Clamp(V.Y / 1500f, 0.25f, 1f) * (0.45f + 0.55f * Heavy);
        C = new Vector2(C.X, land.A.Y - f);
        V = new Vector2(V.X * 0.5f, 0f);
        Support = land;
        _stepsUsed = 0;
        _airTime = 0f;
        if (hard > 0.3f || Now == Phase.Fall)
        {
            LandHard = hard;
            Landed = true;
            Landings++;
            _gap = 0.08f + 0.1f * Heavy;
        }
        if (Now == Phase.Fall) Enter(Phase.Ready);
    }

    IEnumerable<Surf> Candidates()
    {
        yield return _bounds[0];
        foreach (var s in Surfaces) yield return s;
    }

    /// <summary>An attack begins its next phase; the first of an attack counts it.</summary>
    void Begin(Phase p)
    {
        if (p is Phase.Windup or Phase.Strike && Now is not Phase.Windup)
        {
            Swings++;
            Started = true;
        }
        // a blade that is nearly where the windup wants it needs less time to get there
        _span = Move == Kind.Thrust ? 0.1f : (0.06f + 0.1f * Heavy) * Math.Clamp(MathF.Abs((_sweep > 0 ? Bearing - 65f : Bearing + 80f) - Blade) / 110f, 0.4f, 1f);
        Enter(p);
    }

    static float LerpDeg(float a, float b, float t)
    {
        var d = (b - a) % 360f;
        if (d > 180f) d -= 360f;
        if (d < -180f) d += 360f;
        return a + d * t;
    }
}
