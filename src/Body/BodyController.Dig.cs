using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

// Digging: on the ground she turns to the side, takes her pickaxe out of the pouch, swings it a few times (the swing rig,
// SwingRig.cs: the point meets the ground on every strike and chips fly), and on the last strike something comes up out of the
// ground. She puts the pickaxe away, turns to the front, the find rises beside her head while she says what it is, and then it
// goes into her pouch or is thrown away. What comes up and what she says is the caller's (the Brain, from assets/data/finds.json):
// this file is the moves. Every interruption (a grab, a fall, hiding her) ends it at once through StopTween.
public partial class BodyController
{
    /// <summary>
    /// One dig: how many swings, what comes up (null = nothing), whether she keeps it, how long she shows it (seconds);
    /// <see cref="Shown"/> is called when she holds it up, <see cref="Ended"/> when the dig is over (true) or was cut short (false).
    /// <see cref="Excitement"/> 0-4 = how thrilled she is with it: from 1 a little bounce when she holds it up, from 2 she stops
    /// for a moment before the last swing (she has seen something), from 3 she bounces again while she shows it, at 4 four times.
    /// </summary>
    /// With <see cref="PonderSeconds"/> she looks the find over after showing it (<see cref="Pondering"/> is called), then
    /// <see cref="Judged"/> is called and she goes on holding it for <see cref="VerdictSeconds"/> while she says what she decided.
    public sealed record DigPlan(int Swings, Texture2D? Find, bool Keep, double HoldSeconds, Action? Shown = null, Action<bool>? Ended = null, int Excitement = 0,
        double PonderSeconds = 0, Action? Pondering = null, double VerdictSeconds = 0, Action? Judged = null, Color Glow = default, bool Dust = false,
        IReadOnlyList<DigItem>? Loot = null, Texture2D? Opened = null, Action? Opening = null, Action? Emptied = null,
        IReadOnlyList<Texture2D>? Feed = null, bool Quiet = false, double OpeningSeconds = 0,
        Action? Unearthed = null, DigLock Lock = DigLock.None, ChestCurse? Curse = null);

    /// <summary>From when on it is a scene, to the end of it: her last swing, the moment she holds the thing up, or the opening of the box
    /// (her cube: the first thing that goes in). <see cref="DigPlan.Unearthed"/> = the last strike has brought the find up.</summary>
    public enum DigLock { None, LastSwing, Shown, Opening }

    void LockDig(DigPlan plan, DigLock at)
    {
        if (plan.Lock != at || !_digging || _dig != plan) return;
        var seconds = plan.HoldSeconds + plan.PonderSeconds + plan.VerdictSeconds + plan.OpeningSeconds + (plan.Feed?.Count ?? 0) * 0.5;
        foreach (var item in plan.Loot ?? Array.Empty<DigItem>()) seconds += item.HoldSeconds + 1;
        BeginScene(new Scene(DigSceneName, (seconds + (plan.Curse?.Seconds ?? 0)) / Math.Max(0.1f, DigSpeed) + 30,
            plan.Curse == null ? null : pressed => { if (pressed && !TouchChest()) Bounce(); }));
    }

    const string DigSceneName = "dig";

    /// <summary>
    /// One thing out of a loot box (<see cref="DigPlan.Loot"/>: the find is the closed box, <see cref="DigPlan.Opened"/> its open
    /// picture): after she has shown the box it rattles (<see cref="DigPlan.Opening"/>), opens, and the things come out one by
    /// one, each held up for its seconds (<see cref="Shown"/>) and pocketed; <see cref="DigPlan.Emptied"/> after the last.
    /// </summary>
    /// <see cref="DigPlan.OpeningSeconds"/> = how much longer she holds it between Opening and the rattle, for a line to be read.
    /// With <see cref="DigPlan.Feed"/> (her cube) those things first fly out of her pouch into the box, one after the other.
    /// <see cref="Aloft"/> = a thing too big to float over her hands (a weapon she forged): it is held up behind her raised
    /// hands and head, and afterwards goes down behind her back instead of into the pouch.
    public sealed record DigItem(Texture2D Picture, double HoldSeconds, Action? Shown, Color Glow, int Excitement, bool Aloft = false);

    bool _digging;
    DigPlan? _dig;
    Tween? _findTween;
    Vector2 _struckAt;
    double _lastDig = -1e9;

    /// <summary>True from the turn to the side until the find is put away.</summary>
    public bool Digging => _digging;
    /// <summary>How many times the pickaxe has struck in the dig going on (or the last one).</summary>
    public int DigStrikes { get; private set; }
    /// <summary>While she holds a find up over her head: how far it reaches above the top of her head (window px); 0 otherwise.</summary>
    public int FindLift { get; private set; }
    /// <summary>How often she has bounced with joy over the find of the dig going on (or the last one).</summary>
    public int DigCheers { get; private set; }
    /// <summary>True if she stopped to look before the last swing of the dig going on (or the last one).</summary>
    public bool DigPaused { get; private set; }
    /// <summary>True once the loot box of the dig going on (or the last one) is open, and how many things have come out of it.</summary>
    public bool DigOpened { get; private set; }
    public int DigLooted { get; private set; }
    /// <summary>How many things have gone into her cube in the run going on (or the last one).</summary>
    public int DigFed { get; private set; }
    /// <summary>True while what she is doing is the cube, not a dig.</summary>
    public bool Cubing { get; private set; }
    /// <summary>Each strike of the pickaxe (its number, from 1).</summary>
    public event Action<int>? DigStruck;

    /// <summary>Chance that a pause on the ground becomes a dig, how long she leaves it between digs (seconds), and what multiplies the chance (a game about digging in front).</summary>
    public double DigChance { get; set; } = 0.06;
    public double DigCooldown { get; set; } = 300;
    public double DigBoost { get; set; } = 1;
    /// <summary>Asked when the dice say "dig": the Brain picks what comes up and calls <see cref="Dig"/>; true if she started.</summary>
    public Func<bool>? DigOnWander { get; set; }
    /// <summary>Playback speed of the whole dig (1 = as designed; the self-test speeds it up).</summary>
    public float DigSpeed { get; set; } = 1f;

    bool DigDue => DigOnWander != null && Time.GetTicksMsec() / 1000.0 - _lastDig >= DigCooldown;

    string SwingBody(bool right) => right && _sprite.HasAnimation("swingbodyp_side") ? "swingbodyp_side" : "swingbody_side";

    /// <summary>She digs where she stands (on the ground only). False if she cannot right now or has no swing art.</summary>
    public bool Dig(DigPlan plan)
    {
        if (!IdleOnGround || _digging || _chaseActive || _leapActive || _tumbleActive
            || _sprite.Swinger is not { Loaded: true } swinger || !swinger.Swings.TryGetValue("dig", out var swing)
            || !_sprite.HasAnimation("swingbody_side")) return false;
        TakePick();                                                          // (another one, if she was given it during the last dig)
        swing = swinger.Fitted(swing, swing.Tool);
        StopTween();
        _wander.Stop();
        _digging = true;
        _dig = plan;
        DigStrikes = 0;
        DigCheers = 0;
        DigPaused = false;
        DigOpened = false;
        DigLooted = 0;
        DigFed = 0;
        Cubing = false;
        _lastDig = Time.GetTicksMsec() / 1000.0;
        var speed = Math.Max(0.1f, DigSpeed);
        var right = GD.Randf() < 0.5f;
        var rig = _sprite.Rig;
        var fromPouch = rig is { HasPouch: true } && rig.HasPouchItem(swing.Tool) && _sprite.HasAnimation("shootbody_side");
        var aim = fromPouch ? rig!.ReadyAim(swing.Tool) : 0f;
        // the pose the pickaxe comes out of the pouch in (held out by the end of its haft), or the carried pose without a pouch
        var start = fromPouch ? new SwingRig.Pose(0, rig!.ReadyGrip(aim), aim, 0f) : swing.Ready;

        void Begin()
        {
            if (!_digging || _dig != plan) return;
            FacingRight = right;
            _sprite.Face(right);
            _sprite.Play(SwingBody(right));
            swinger.Hold(swing.Tool);
            _sprite.ShowSwing(start);
            if (rig != null) rig.PouchMode = false;                          // the swing rig holds it from here
            _tween = CreateTween();
            var from = start;
            var swings = Math.Max(1, plan.Swings);
            for (var n = 1; n <= swings; n++)
            {
                var number = n;
                var first = true;
                if (n == swings) _tween.TweenCallback(Callable.From(() => LockDig(plan, DigLock.LastSwing)));
                for (var i = 0; i < swing.Keys.Length; i++)
                {
                    var a = from;
                    var k = swing.Keys[i];
                    var (phase, lifts) = (SwingRig.PhaseOf(swing.Keys, i), i == 0);
                    var seconds = (first && n == 1 ? Math.Max(k.Seconds, 0.24f) : k.Seconds) / speed;     // the first lift comes from further away
                    _tween.TweenMethod(Callable.From<float>(f =>
                    {
                        _sprite.ShowSwing(SwingRig.Blend(a, k.Pose, f, k.Ease));
                        swinger.Look?.Go(phase, f, lifts);
                    }), 0f, 1f, seconds);
                    if (k.Hit) _tween.TweenCallback(Callable.From(() => Strike(plan, number, number == swings)));
                    from = k.Pose;
                    first = false;
                }
                _tween.TweenCallback(Callable.From(() => swinger.Look?.Go("", 1f)));
                if (n == swings - 1 && plan.Excitement >= 2)
                {
                    // something glints down there: she stops, looks, and then gives it one more
                    _tween.TweenCallback(Callable.From(() =>
                    {
                        DigPaused = true;
                        _sprite.Fx.Glint(_struckAt, plan.Glow, plan.Excitement);        // in the colour of what is down there
                    }));
                    _tween.TweenInterval((0.35 + 0.12 * plan.Excitement) / speed);
                }
                else if (n < swings) _tween.TweenInterval(GD.RandRange(0.04, 0.22) / speed);        // she is not a machine
            }
            var end = from;
            _tween.TweenInterval(0.3 / speed);                                                  // she looks at what came up
            _tween.TweenMethod(Callable.From<float>(f => _sprite.ShowSwing(SwingRig.Blend(end, start, f, "out"))), 0f, 1f, 0.22 / speed);
            _tween.Finished += PutAway;
        }

        void PutAway()
        {
            if (!_digging || _dig != plan) return;
            if (!fromPouch) { Turn(right, true, () => Present(plan, right)); return; }
            _sprite.Play(ShootBody(right));
            PutBack(swing.Tool, right, aim, speed, () => Turn(right, true, () => Present(plan, right)));
        }

        if (fromPouch) TakeOut(swing.Tool, right, () => aim, speed, Begin);
        else Turn(right, false, Begin);
        return true;
    }

    /// <summary>The point bites: chips fly; on the last strike the find jumps out of the ground and comes to rest on it.</summary>
    void Strike(DigPlan plan, int number, bool last)
    {
        if (!_digging || _dig != plan) return;
        DigStrikes = number;
        var at = _sprite.SwingStrikeInWindow();
        _sprite.Chips(at, last ? 9 : 5);
        if (_sprite.Swinger?.Look is { } look)
        {
            look.Struck();
            _sprite.SprayFrom(look.Pick.Left.Id, at);
        }
        _struckAt = at;
        DigStruck?.Invoke(number);
        if (!last || plan.Find == null) return;
        plan.Unearthed?.Invoke();
        var half = plan.Find.GetSize() * BodySprite.ArtScale / 2f;
        var rest = new Vector2(Mathf.Clamp(at.X, half.X + 4, BodySprite.WindowSize.X - half.X - 4), BodySprite.FeetY - half.Y);
        var top = rest + new Vector2(0, -34f * K);
        _sprite.SetFindFx(plan.Glow, plan.Excitement);
        _sprite.ShowFind(plan.Find, rest + new Vector2(0, half.Y), 0.3f);
        if (plan.Dust) _sprite.Fx.Dust(at);
        else _sprite.Fx.Burst(rest, plan.Glow, plan.Excitement);
        _sprite.FindRegion(top, rest + new Vector2(0, half.Y));
        var speed = Math.Max(0.1f, DigSpeed);
        _findTween?.Kill();
        _findTween = CreateTween();
        _findTween.TweenMethod(Callable.From<float>(f => _sprite.MoveFind((rest + new Vector2(0, half.Y)).Lerp(top, f), Mathf.Lerp(0.3f, 1f, f))), 0f, 1f, 0.16 / speed)
            .SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.Out);
        _findTween.TweenMethod(Callable.From<float>(f => _sprite.MoveFind(top.Lerp(rest, f))), 0f, 1f, 0.14 / speed)
            .SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.In);
    }

    /// <summary>
    /// She faces the front again and raises both arms over her head: the find rises from the ground to just above her open hands
    /// and bobs there while she talks about it (<see cref="DigPlan.Shown"/>); then her arms come down and it shrinks into her
    /// pouch, or is tossed away and fades. (Without the arms-up art it floats beside her head.)
    /// </summary>
    void Present(DigPlan plan, bool right)
    {
        if (!_digging || _dig != plan) return;
        if (plan.Find == null || !_sprite.FindShowing) { _sprite.Play("idle"); FinishDig(plan); return; }
        var hands = Vector2.Zero;
        var arms = _sprite.HasAnimation("present_start") && _sprite.TryGetHold("present", out hands);
        _sprite.Play(arms ? "present_start" : "idle");                      // (the raise runs on into the "present" loop by itself)
        _findTween?.Kill();
        var speed = Math.Max(0.1f, DigSpeed);
        var side = right ? 1f : -1f;
        var centre = BodySprite.WindowSize.X / 2f;
        var from = _sprite.FindPosition;
        var half = _sprite.FindHalf;
        float bob = 3f * K;
        var show = arms
            ? new Vector2(hands.X, Math.Max(half.Y + bob + 4, hands.Y - half.Y - 4))                     // floating just above her hands
            : new Vector2(Mathf.Clamp(centre + side * 98f, half.X + 10, BodySprite.WindowSize.X - half.X - 10),
                Math.Max(half.Y + 12, BodySprite.FeetY - BodySprite.Headroom * 0.74f));
        // how far it reaches above the top of her head: her speech bubble sits above that
        FindLift = Math.Abs(show.X - centre) < 60 ? Math.Max(0, Mathf.CeilToInt(BodySprite.FeetY - BodySprite.Headroom - (show.Y - half.Y - bob)) + 8) : 0;
        void ArmsDown()
        {
            if (arms && _digging && _dig == plan) _sprite.PlayOnce("present_start", true, () => { if (_digging && _dig == plan) _sprite.Play("idle"); }, speed);
        }
        _sprite.FindRegion(from, show + new Vector2(0, -bob));
        _tween = CreateTween();
        _tween.TweenMethod(Callable.From<float>(f => _sprite.MoveFind(from.Lerp(show, f))), 0f, 1f, 0.4 / speed)
            .SetTrans(Tween.TransitionType.Back).SetEase(Tween.EaseType.Out);
        _tween.TweenCallback(Callable.From(() =>
        {
            _sprite.FindRegion(show + new Vector2(0, -bob), show + new Vector2(0, bob));        // (smaller: applied at once)
            LockDig(plan, DigLock.Shown);
            plan.Shown?.Invoke();
            Cheer(plan);
            if (plan.Excitement >= 2) _sprite.Fx.Burst(show, plan.Glow, plan.Excitement);      // ta-da
        }));
        var hold = Math.Max(0.2, plan.HoldSeconds);
        _tween.TweenMethod(Callable.From<float>(t => _sprite.MoveFind(show + new Vector2(0, Mathf.Sin(t * Mathf.Tau * 0.6f) * bob))), 0f, (float)hold, hold / speed);
        if (plan.Loot is { Count: > 0 } inside)
        {
            if (plan.Curse is { } curse)
                _tween.Finished += () =>
                {
                    if (!_digging || _dig != plan) return;
                    Haunt(plan, curse, show, bob, more => { _tween = CreateTween(); Open(more == null ? inside : new List<DigItem>(inside) { more }); });
                };
            else Open(inside);
            return;
        }
        void Open(IReadOnlyList<DigItem> loot)
        {
            // a loot box: it rattles, flies open, and what is in it comes out one thing at a time, each straight into her pouch
            bool Live() => _digging && _dig == plan;
            var pocket = new Vector2(centre - 22f * K, BodySprite.FeetY - 76f * K);
            _tween.TweenCallback(Callable.From(() => LockDig(plan, DigLock.Opening)));
            if (plan.Feed is { Count: > 0 } feed)
            {
                // her cube: the things come out of the pouch and drop into it, one after the other
                _tween.TweenCallback(Callable.From(() => { if (Live()) _sprite.FindRegion(show + new Vector2(0, -bob), pocket); }));
                _tween.TweenInterval(0.12 / speed);
                foreach (var thing in feed)
                {
                    var picture = thing;
                    _tween.TweenMethod(Callable.From<float>(f =>
                    {
                        if (!Live()) return;
                        _sprite.MoveFeed(picture, pocket.Lerp(show, f) + new Vector2(0, -Mathf.Sin(f * Mathf.Pi) * 26f), Mathf.Lerp(0.25f, 0.6f, Mathf.Sin(f * Mathf.Pi)), 1f);
                    }), 0f, 1f, 0.34 / speed).SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.InOut);
                    _tween.TweenCallback(Callable.From(() =>
                    {
                        if (!Live()) return;
                        _sprite.MoveFeed(null, show);
                        _sprite.Fx.Glint(show, plan.Glow, 2);
                        DigFed++;
                        LandSquash(0.2f);
                    }));
                    _tween.TweenInterval(0.14 / speed);
                }
            }
            _tween.TweenCallback(Callable.From(() => { if (Live()) plan.Opening?.Invoke(); }));
            if (plan.OpeningSeconds > 0) _tween.TweenInterval(plan.OpeningSeconds / speed);
            _tween.TweenMethod(Callable.From<float>(f => _sprite.MoveFind(show + new Vector2(Mathf.Sin(f * Mathf.Tau * 5f) * 3f, 0))), 0f, 1f, 0.6 / speed);
            _tween.TweenCallback(Callable.From(() =>
            {
                if (!Live()) return;
                DigOpened = true;
                if (plan.Opened != null) _sprite.ShowFind(plan.Opened, show);
                _sprite.Fx.Burst(show, plan.Glow, Math.Max(2, plan.Excitement));
                LandSquash(0.5f);
            }));
            _tween.TweenInterval(0.55 / speed);
            foreach (var item in loot)
            {
                var it = item;
                var seconds = Math.Max(0.2, it.HoldSeconds);
                if (it.Aloft && arms && it.Picture.GetSize().X * BodySprite.ArtScale > BodySprite.WindowSize.X - WideMargin)
                {
                    // too wide for her own window: it floats over her raised hands in the weapon's window
                    var size = it.Picture.GetSize() * BodySprite.ArtScale;
                    var over = new Vector2(hands.X, hands.Y - size.Y / 2f - 6f * K);          // its middle, in her window's px
                    var into = new Vector2(centre, BodySprite.FeetY - 84f * K);
                    var hang = BodySprite.FindIdOf(it.Picture) is { } id ? _sprite.HangOf(id) : null;
                    var drop = hang is { } h ? (h.Links * 2 + h.Charm.GetSize().Y) * BodySprite.ArtScale + 16f * K : 0f;
                    void Place(Vector2 at, float scale, float alpha) => _weaponWin?.Float((Vector2)_win.Position + at, BodySprite.ArtScale, scale, alpha);
                    _tween.TweenCallback(Callable.From(() =>
                    {
                        if (!Live()) return;
                        _sprite.HideFind();                                             // the cube's picture goes; the weapon is in its own window
                        var window = WeaponWin();
                        var corner = (Vector2)_win.Position + over - size / 2f - new Vector2(40, 40 + bob);
                        window.Begin(new Rect2I((Vector2I)corner.Floor(), (Vector2I)(new Vector2(size.X + 80, into.Y - (over.Y - size.Y / 2f) + 80 + bob + drop)).Ceil()),
                            it.Picture, it.Picture.GetSize() / 2f, hang);
                        GiveEye(window, BodySprite.FindIdOf(it.Picture) is { } alive ? _sprite.Wielder?.Weapons.GetValueOrDefault(alive) : null);
                        _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, window.GetWindowId()));
                        AloftWide = true;
                        Place(over, 0.3f, 1f);
                        window.Chain.Kick(new Vector2(310f, -160f));                // its chain flicks as it comes out
                        _sprite.SetFindFx(it.Glow, it.Excitement);
                        _sprite.Fx.Burst(new Vector2(hands.X, Math.Max(8f, hands.Y - 8f * K)), it.Glow, Math.Max(1, it.Excitement));
                        FindLift = Math.Max(0, Mathf.CeilToInt(BodySprite.FeetY - BodySprite.Headroom - (over.Y - size.Y / 2f - bob)) + 8);
                        DigLooted++;
                        it.Shown?.Invoke();
                        LandSquash(0.6f);
                    }));
                    _tween.TweenMethod(Callable.From<float>(f => Place(over, Mathf.Lerp(0.3f, 1f, f), 1f)), 0f, 1f, 0.22 / speed)
                        .SetTrans(Tween.TransitionType.Back).SetEase(Tween.EaseType.Out);
                    _tween.TweenMethod(Callable.From<float>(t => Place(over + new Vector2(0, Mathf.Sin(t * Mathf.Tau * 0.6f) * bob), 1f, 1f)), 0f, (float)seconds, seconds / speed);
                    // down to her, growing smaller and fading
                    _tween.TweenMethod(Callable.From<float>(f => Place(over.Lerp(into, f), Mathf.Lerp(1f, 0.4f, f), Mathf.Clamp(2f * (1f - f), 0f, 1f))), 0f, 1f, 0.36 / speed)
                        .SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.In);
                    _tween.TweenCallback(Callable.From(() =>
                    {
                        if (!Live()) return;
                        _weaponWin?.End();
                        AloftWide = false;
                        LandSquash(0.25f);
                    }));
                    continue;
                }
                if (it.Aloft && arms)
                {
                    // held up behind her hands: its middle on the line of her hands, as high as the window allows
                    var itHalf = it.Picture.GetSize() * BodySprite.ArtScale / 2f;
                    var up = new Vector2(hands.X, Math.Max(itHalf.Y + bob + 2, hands.Y - 8f * K));
                    var back = new Vector2(centre, BodySprite.FeetY - 84f * K);
                    _tween.TweenCallback(Callable.From(() =>
                    {
                        if (!Live()) return;
                        _sprite.SetFindFx(it.Glow, it.Excitement);
                        _sprite.SetFindBehind(true);
                        _sprite.ShowFind(it.Picture, up, 0.3f);
                        _sprite.FindRegion(up + new Vector2(0, -bob), back);
                        _sprite.ShakeHang(0.6f);                            // its chain flicks as it comes out
                        _sprite.Fx.Burst(up, it.Glow, Math.Max(1, it.Excitement));
                        FindLift = Math.Max(0, Mathf.CeilToInt(BodySprite.FeetY - BodySprite.Headroom - (up.Y - itHalf.Y - bob)) + 8);
                        DigLooted++;
                        it.Shown?.Invoke();
                        LandSquash(0.6f);
                    }));
                    _tween.TweenMethod(Callable.From<float>(f => _sprite.MoveFind(up, Mathf.Lerp(0.3f, 1f, f))), 0f, 1f, 0.22 / speed)
                        .SetTrans(Tween.TransitionType.Back).SetEase(Tween.EaseType.Out);
                    _tween.TweenMethod(Callable.From<float>(t => _sprite.MoveFind(up + new Vector2(0, Mathf.Sin(t * Mathf.Tau * 0.6f) * bob))), 0f, (float)seconds, seconds / speed);
                    // down behind her back, growing smaller and fading
                    _tween.TweenMethod(Callable.From<float>(f => _sprite.MoveFind(up.Lerp(back, f), Mathf.Lerp(1f, 0.4f, f), Mathf.Clamp(2f * (1f - f), 0f, 1f))), 0f, 1f, 0.36 / speed)
                        .SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.In);
                    _tween.TweenCallback(Callable.From(() => { if (Live()) LandSquash(0.25f); }));
                    continue;
                }
                _tween.TweenCallback(Callable.From(() =>
                {
                    if (!Live()) return;
                    _sprite.SetFindFx(it.Glow, it.Excitement);
                    _sprite.SetFindBehind(false);
                    _sprite.ShowFind(it.Picture, show, 0.3f);
                    _sprite.FindRegion(show + new Vector2(0, -bob), pocket);
                    _sprite.Fx.Burst(show, it.Glow, Math.Max(1, it.Excitement));
                    DigLooted++;
                    it.Shown?.Invoke();
                }));
                _tween.TweenMethod(Callable.From<float>(f => _sprite.MoveFind(show, Mathf.Lerp(0.3f, 1f, f))), 0f, 1f, 0.18 / speed)
                    .SetTrans(Tween.TransitionType.Back).SetEase(Tween.EaseType.Out);
                _tween.TweenMethod(Callable.From<float>(t => _sprite.MoveFind(show + new Vector2(0, Mathf.Sin(t * Mathf.Tau * 0.6f) * bob))), 0f, (float)seconds, seconds / speed);
                _tween.TweenMethod(Callable.From<float>(f => _sprite.MoveFind(show.Lerp(pocket, f) + new Vector2(0, -Mathf.Sin(f * Mathf.Pi) * 14f), Mathf.Lerp(1f, 0.2f, f))), 0f, 1f, 0.3 / speed)
                    .SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.In);
                _tween.TweenCallback(Callable.From(() => { if (Live()) LandSquash(0.25f); }));
            }
            _tween.TweenCallback(Callable.From(() => { if (!Live()) return; _sprite.HideFind(); ArmsDown(); plan.Emptied?.Invoke(); }));
            _tween.TweenInterval(0.35 / speed);
            _tween.Finished += () => FinishDig(plan);
        }
        if (plan.PonderSeconds > 0)
        {
            // she makes up her mind: a look, then the verdict, the find still floating over her hands
            var at = (float)hold;
            void Bob(double seconds) { var a = at; at += (float)seconds; _tween!.TweenMethod(Callable.From<float>(t => _sprite.MoveFind(show + new Vector2(0, Mathf.Sin(t * Mathf.Tau * 0.6f) * bob))), a, at, seconds / speed); }
            _tween.TweenCallback(Callable.From(() => { if (_digging && _dig == plan) plan.Pondering?.Invoke(); }));
            Bob(plan.PonderSeconds);
            _tween.TweenCallback(Callable.From(() => { if (_digging && _dig == plan) { plan.Judged?.Invoke(); if (plan.Keep) LandSquash(0.4f); } }));
            Bob(Math.Max(0.1, plan.VerdictSeconds));
        }
        if (plan.Keep)
        {
            // into the pouch on her right hip (the viewer's left when she faces the front)
            var hip = new Vector2(centre - 22f * K, BodySprite.FeetY - 76f * K);
            _tween.TweenCallback(Callable.From(() => { _sprite.FindRegion(show, hip); ArmsDown(); }));
            _tween.TweenMethod(Callable.From<float>(f => _sprite.MoveFind(show.Lerp(hip, f) + new Vector2(0, -Mathf.Sin(f * Mathf.Pi) * 14f), Mathf.Lerp(1f, 0.2f, f))), 0f, 1f, 0.38 / speed)
                .SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.In);
            _tween.TweenCallback(Callable.From(() => { _sprite.HideFind(); LandSquash(0.35f); }));
            _tween.TweenInterval(0.3 / speed);
        }
        else
        {
            // not worth keeping: tossed over to the side, falling and fading
            var land = new Vector2(Mathf.Clamp(show.X + side * 34f, half.X + 2, BodySprite.WindowSize.X - half.X - 2), BodySprite.FeetY - half.Y);
            var peak = 46f;
            if (arms) land = new Vector2(Mathf.Clamp(show.X + side * 100f, half.X + 2, BodySprite.WindowSize.X - half.X - 2), land.Y);     // thrown clear of her
            if (arms) peak = Math.Min(peak, show.Y - half.Y - 2);                                    // (it is already near the window's top)
            _tween.TweenCallback(Callable.From(() => { _sprite.FindRegion(show + new Vector2(0, -peak), land); ArmsDown(); }));
            _tween.TweenMethod(Callable.From<float>(f =>
                _sprite.MoveFind(new Vector2(Mathf.Lerp(show.X, land.X, f), Mathf.Lerp(show.Y, land.Y, f * f) - Mathf.Sin(f * Mathf.Pi) * peak * (1f - f * 0.5f)),
                    1f, Mathf.Clamp(2.2f * (1f - f), 0f, 1f))), 0f, 1f, 0.6 / speed);
        }
        _tween.Finished += () => FinishDig(plan);
    }

    /// <summary>
    /// She bounces with joy over what she holds up: once for a find a little out of the ordinary, more often and harder the
    /// rarer it is (squash and stretch about her soles, so her window stays where it is).
    /// </summary>
    void Cheer(DigPlan plan)
    {
        if (plan.Quiet || plan.Excitement < 1 || !_digging || _dig != plan) return;      // some finds she is hushed over
        var times = plan.Excitement switch { 1 or 2 => 1, 3 => 2, _ => 4 };
        var strength = 0.3f + 0.17f * plan.Excitement;
        var speed = Math.Max(0.1f, DigSpeed);
        var gap = Math.Min(0.5, Math.Max(0.2, plan.HoldSeconds) / (times + 1));
        _findTween?.Kill();
        _findTween = CreateTween();
        for (var i = 0; i < times; i++)
        {
            if (i > 0) _findTween.TweenInterval(gap / speed);
            _findTween.TweenCallback(Callable.From(() =>
            {
                if (!_digging || _dig != plan) return;
                DigCheers++;
                LandSquash(strength);
            }));
        }
    }

    /// <summary>Chance per pause that she uses her cube, the seconds between uses, and who decides what goes in (the Brain).</summary>
    public double CubeChance { get; set; } = 0.05;
    public double CubeCooldown { get; set; } = 400;
    public Func<bool>? CubeOnWander { get; set; }
    double _lastCube = -1e9;

    bool CubeOnPause() => CubeOnWander != null && Time.GetTicksMsec() / 1000.0 - _lastCube >= CubeCooldown && GD.Randf() < CubeChance && CubeOnWander();

    /// <summary>
    /// Her cube (on the ground, standing idle): it comes out of her pouch (<see cref="DigPlan.Find"/> = the closed cube), she
    /// holds it up, the things of <see cref="DigPlan.Feed"/> fly in, it rattles and opens (<see cref="DigPlan.Opened"/>) and what
    /// it made comes out (<see cref="DigPlan.Loot"/>), exactly like a loot box. No pickaxe, no digging.
    /// </summary>
    public bool Cube(DigPlan plan)
    {
        if (!IdleOnGround || _digging || _chaseActive || _leapActive || _tumbleActive || plan.Find == null || plan.Loot is not { Count: > 0 }) return false;
        StopTween();
        _wander.Stop();
        _digging = true;
        Cubing = true;
        _dig = plan;
        DigStrikes = 0;
        DigCheers = 0;
        DigPaused = false;
        DigOpened = false;
        DigLooted = 0;
        DigFed = 0;
        _lastCube = Time.GetTicksMsec() / 1000.0;
        var hip = new Vector2(BodySprite.WindowSize.X / 2f - 22f * K, BodySprite.FeetY - 76f * K);
        _sprite.SetFindFx(plan.Glow, plan.Excitement);
        _sprite.ShowFind(plan.Find, hip, 0.25f);
        _sprite.FindRegion(hip, hip);
        Present(plan, false);
        return true;
    }

    /// <summary>The user asked for it: a stroll is cut short for it, anything bigger she is doing is left alone.</summary>
    public bool AskedCube(DigPlan plan)
    {
        if (!CanAct || _chaseActive || _leapActive || _tumbleActive) return false;
        if (_walking || _turning) { StopTween(); UpdateAnimation(); }
        return Cube(plan);
    }

    /// <summary>The finds that have something hanging from them (chains, cords, cloth).</summary>
    public IReadOnlyCollection<string> HangingFinds => _sprite.HangIds;

    /// <summary>Debug: a push for whatever hangs from the thing she is showing.</summary>
    public string DebugShakeChain() => _sprite.ShakeHang() ? "the chain gets a push"
        : "nothing is hanging right now: it only shows while she holds up a weapon that has a chain, a cord or a cloth";

    /// <summary>Debug: she uses her cube now, whatever the dice and the cooldown say.</summary>
    public string DebugCube(DigPlan plan)
    {
        if (!DebugReady(out var why)) return why;
        if (State != BodyState.Ground) { Fall(); return "she is on a window: she climbs down first, press again"; }
        return Cube(plan) ? "she takes out her cube" : "she cannot use the cube right now";
    }

    /// <summary>How often she has celebrated a new digging level (for the self-test).</summary>
    public int LevelCheers { get; private set; }

    /// <summary>
    /// A new digging level: a burst of light around her and <paramref name="bounces"/> bounces on the spot. Only while she
    /// stands idle (right after a dig); otherwise nothing shows.
    /// </summary>
    public bool LevelUp(Color colour, int strength, int bounces)
    {
        if (Asleep || _digging || State is not (BodyState.Ground or BodyState.Perched) || _walking || _turning || _hiding || _sit != null) return false;
        LevelCheers++;
        _sprite.CheerBurst(new Vector2(BodySprite.WindowSize.X / 2f, BodySprite.FeetY - BodySprite.Headroom * 0.55f), colour, strength);
        _findTween?.Kill();
        _findTween = CreateTween();
        for (var i = 0; i < bounces; i++)
        {
            if (i > 0) _findTween.TweenInterval(0.28);
            _findTween.TweenCallback(Callable.From(() => { if (!_digging && !_walking && !_turning) LandSquash(0.6f); }));
        }
        return true;
    }

    void FinishDig(DigPlan plan)
    {
        if (!_digging || _dig != plan) return;
        _digging = false;
        Cubing = false;
        _dig = null;
        FindLift = 0;
        if (SceneName == DigSceneName) EndScene();
        _findTween?.Kill();
        _sprite.HideFind();
        UpdateAnimation();
        ScheduleWander();
        plan.Ended?.Invoke(true);
    }

    /// <summary>Ends a dig at once (called for every interruption, through StopTween): the find is gone, the pickaxe forgotten.</summary>
    /// <summary>A forged weapon is wider than her window less this margin: it is held up in the weapon's own window.</summary>
    const float WideMargin = 24f;
    /// <summary>True while such a weapon floats over her hands in the weapon's window.</summary>
    public bool AloftWide { get; private set; }

    void EndDig()
    {
        if (!_digging) return;
        _digging = false;
        Cubing = false;
        var plan = _dig;
        _dig = null;
        FindLift = 0;
        EndHaunt();
        _findTween?.Kill();
        _findTween = null;
        _sprite.HideFind();
        _sprite.Swinger?.Look?.Rest();
        _sprite.Spray?.Clear();
        if (AloftWide) { _weaponWin?.End(); AloftWide = false; }
        plan?.Ended?.Invoke(false);
    }

    /// <summary>Debug: she digs now, whatever the dice and the cooldown say.</summary>
    public string DebugDig(DigPlan plan)
    {
        if (!DebugReady(out var why)) return why;
        if (State != BodyState.Ground) { Fall(); return "she is on a window: she climbs down first, press again"; }
        return Dig(plan) ? "she takes out her pickaxe and digs" : "she cannot dig right now (or the swing art is missing)";
    }
}
