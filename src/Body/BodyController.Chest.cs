using System;
using Godot;

namespace Lily.Body;

// A chest from the pond: set down beside her at the end of the fishing (BodyController.Fish.cs), it rises into her hands and opens like
// any loot box (Present, BodyController.Dig.cs). Some are cursed and make trouble over her head first, and the user can help:
//   sorrow: it weeps; stroke it with the pointer (or pat it with clicks) until it is comforted. Left alone she nearly slips in its tears.
//   rage:   it gets hotter; every click throws water on it. Too late, and it goes off: she is thrown, and what is in it flies about.
//   tipsy:  it sings and she sways with it; a click only makes it hiccup.
// It is a scene while it lasts, so a press on her or on the chest is no grab.
public partial class BodyController
{
    /// <summary>
    /// A chest's curse. <see cref="On"/> = its picture while it is at it; <see cref="Seconds"/> = how long it would go on. <see cref="Moment"/> is told
    /// "begin", "help" (each touch), "better" (the user has settled it), "alone" (nobody did) and "blast". <see cref="Better"/> gives what is in it on top when
    /// it was settled; <see cref="Blast"/> takes over what is in it as it goes off, there (desktop px).
    /// </summary>
    public sealed record ChestCurse(string Kind, Texture2D On, double Seconds, Action<string> Moment, Func<DigItem?> Better, Action<Vector2>? Blast = null);

    sealed class Haunting
    {
        public required DigPlan Plan;
        public required ChestCurse Curse;
        public required Texture2D Quiet;
        public Vector2 Show, At;
        public float Level, Next, Hiccup = 1.2f, Shake;     // Level: 0..1, how comforted or how hot it is
        public bool Showing, Over, Slipping;
        public Vector2 Pointer;
        public required Action<DigItem?> Then;
    }

    Haunting? _haunt;
    DigPlan? _dueChest;                                  // out of the water, not in her hands yet: it is hers whatever happens

    /// <summary>What the cursed chest over her head is up to: "sorrow", "rage", "tipsy"; "" = nothing.</summary>
    public string ChestCursed => _haunt?.Curse.Kind ?? "";
    /// <summary>How comforted (sorrow) or how hot (rage) it is, 0..1.</summary>
    public float ChestLevel => _haunt?.Level ?? 0f;
    /// <summary>The middle of the chest over her head, desktop px.</summary>
    public Vector2 ChestAt => (Vector2)_win.Position + _sprite.FindPosition;

    const float StrokeEnough = 420f;                     // px of stroking that comfort it
    const float RageStart = 0.3f, RageRise = 0.085f, RageDouse = 0.17f;

    /// <summary>The chest standing beside her (it shows already) rises into her hands. False if she cannot right now.</summary>
    bool OpenCaught(DigPlan plan, Vector2 at, bool right)
    {
        if (!IdleOnGround || plan.Find == null || plan.Loot is not { Count: > 0 }) return false;
        StopTween();
        _wander.Stop();
        _digging = true;
        _dig = plan;
        (DigStrikes, DigCheers, DigPaused, DigOpened, DigLooted, DigFed) = (0, 0, false, false, 0, 0);
        _sprite.SetFindFx(plan.Glow, plan.Excitement);
        _sprite.ShowFind(plan.Find, at);
        _sprite.FindRegion(at, at);
        Present(plan, right);
        return true;
    }

    void Haunt(DigPlan plan, ChestCurse curse, Vector2 show, float bob, Action<DigItem?> then)
    {
        var speed = Math.Max(0.1f, DigSpeed);
        var fx = _sprite.Chest;
        fx.Clear();
        fx.Speed = speed;
        fx.Ground = new Vector2(BodySprite.WindowSize.X / 2f, BodySprite.FeetY);
        var h = _haunt = new Haunting { Plan = plan, Curse = curse, Quiet = plan.Find!, Show = show, At = show, Then = then, Pointer = Pointer(), Level = curse.Kind == "rage" ? RageStart : 0f };
        // room for it to sway, and all the way down to her feet for what falls
        var side = curse.Kind == "tipsy" ? 100f : 26f;
        _sprite.FindRegion(show + new Vector2(-side, -bob - 24), new Vector2(show.X + side, BodySprite.FeetY - _sprite.FindHalf.Y));
        if (curse.Kind == "sorrow") _sensor.PointerMoved += StrokeChest;
        curse.Moment("begin");
        var last = 0f;
        _tween = CreateTween();
        _tween.TweenMethod(Callable.From<float>(t =>
        {
            if (_haunt != h || h.Over) return;
            var dt = t - last;
            last = t;
            HauntStep(h, t, dt);
        }), 0f, (float)curse.Seconds, curse.Seconds / speed);
        _tween.Finished += () => { if (_haunt == h && !h.Over) HauntOver(h, false); };
    }

    void HauntStep(Haunting h, float t, float dt)
    {
        var fx = _sprite.Chest;
        var shake = Vector2.Zero;
        var art = BodySprite.ArtScale;
        void Mood(bool on)
        {
            if (h.Showing == on) return;
            h.Showing = on;
            _sprite.TurnFind(on ? h.Curse.On : h.Quiet, h.At);
        }
        h.Next -= dt;
        switch (h.Curse.Kind)
        {
            case "sorrow":
                Mood(t > 0.5f);
                shake = new Vector2(Mathf.Round(Mathf.Sin(t * 19f)) * (1f - h.Level), 0);                       // it sobs
                if (h.Showing && h.Next <= 0)
                {
                    h.Next = Mathf.Lerp(0.13f, 0.5f, h.Level);
                    fx.Tear(h.At + new Vector2((GD.Randf() < 0.5f ? -10 : 10) * art, 14 * art));
                }
                fx.SetPuddle(Math.Min(1f, t / (float)h.Curse.Seconds * 1.2f));
                break;
            case "rage":
                h.Level += RageRise * dt;
                if (h.Level >= 1f) { HauntBlast(h); return; }
                Mood(h.Level > 0.5f);
                shake = new Vector2(Mathf.Sin(t * 47f), Mathf.Sin(t * 61f)) * (0.5f + 4.5f * h.Level * h.Level);
                if (h.Next <= 0)
                {
                    h.Next = Mathf.Lerp(0.3f, 0.05f, h.Level);
                    fx.Ember(h.At + new Vector2((float)GD.RandRange(-18, 18), (float)GD.RandRange(-14, 8)) * art);
                }
                break;
            case "tipsy":
                Mood(true);
                var lean = Mathf.Sin(t * 2.3f) * 0.17f * Math.Min(1f, t) * Math.Min(1f, ((float)h.Curse.Seconds - t) * 1.5f);
                Sway(h, lean);
                if (h.Next <= 0)
                {
                    h.Next = 0.42f;
                    var to = GD.Randf() < 0.5f ? -1 : 1;
                    var from = h.At + new Vector2(to * 20, (float)GD.RandRange(-8, 6)) * art;
                    if (GD.Randf() < 0.6f) fx.Note(from, to); else fx.Bubble(from, to);
                }
                if ((h.Hiccup -= dt) <= 0) { h.Hiccup = (float)GD.RandRange(1.1, 2.0); LandSquash(0.35f); }
                break;
        }
        if (h.Curse.Kind != "tipsy") h.At = h.Show;
        if ((h.Shake = Math.Max(0, h.Shake - dt * 4f)) > 0) shake += new Vector2(0, h.Shake * 5f);             // (a splash or a pat)
        _sprite.MoveFind(h.At + shake + new Vector2(0, Mathf.Sin(t * Mathf.Tau * 0.6f) * 3f));
    }

    /// <summary>She leans about her soles, and what she holds goes with her hands.</summary>
    void Sway(Haunting h, float lean)
    {
        _sprite.SetLean(lean);
        var high = BodySprite.FeetY - h.Show.Y;
        h.At = h.Show + new Vector2(-Mathf.Sin(lean) * high, (1f - Mathf.Cos(lean)) * high);
    }

    void StrokeChest()
    {
        if (_haunt is not { Over: false } h) return;
        var now = (Vector2)Pointer();
        var by = Math.Min(60f, now.DistanceTo(h.Pointer));
        h.Pointer = now;
        var from = (now - ChestAt).Abs();
        var half = _sprite.FindHalf + new Vector2(12, 12);
        if (from.X <= half.X && from.Y <= half.Y) Comfort(h, by / StrokeEnough);
    }

    void Comfort(Haunting h, float by)
    {
        var was = (int)(h.Level * 5);
        h.Level = Math.Min(1f, h.Level + by);
        if ((int)(h.Level * 5) > was) { _sprite.Chest.Heart(h.At + new Vector2((float)GD.RandRange(-16, 16), -12) * BodySprite.ArtScale); h.Curse.Moment("help"); }
        if (h.Level >= 1f) HauntOver(h, true);
    }

    /// <summary>A click on her or on the chest while it is at it (the debug window and the test do the same). False = no cursed chest there.</summary>
    public bool TouchChest()
    {
        if (_haunt is not { Over: false } h) return false;
        h.Shake = 1f;
        switch (h.Curse.Kind)
        {
            case "sorrow":
                Comfort(h, 0.21f);
                break;
            case "rage":
                _sprite.Chest.Douse(h.At);
                h.Level -= RageDouse;
                h.Curse.Moment("help");
                if (h.Level <= 0f) { h.Level = 0f; HauntOver(h, true); }
                break;
            default:
                h.Hiccup = 0;
                foreach (var to in new[] { -1, 1 }) _sprite.Chest.Bubble(h.At + new Vector2(to * 18, -4) * BodySprite.ArtScale, to);
                h.Curse.Moment("help");
                break;
        }
        return true;
    }

    /// <summary>It has calmed down, by the user's doing or by itself: now it opens.</summary>
    void HauntOver(Haunting h, bool helped)
    {
        if (h.Over) return;
        h.Over = true;
        var fx = _sprite.Chest;
        var speed = Math.Max(0.1f, DigSpeed);
        var wet = h.Curse.Kind == "sorrow" && !helped;
        _tween?.Kill();
        _sprite.TurnFind(h.Quiet, h.Show);
        var more = helped ? h.Curse.Better() : null;
        h.Curse.Moment(helped ? "better" : "alone");
        if (helped)
            for (var i = 0; i < 6; i++)
            {
                var at = h.Show + new Vector2((float)GD.RandRange(-20, 20), (float)GD.RandRange(-14, 6)) * BodySprite.ArtScale;
                if (h.Curse.Kind == "rage") fx.Puff(at); else fx.Heart(at);
            }
        _tween = CreateTween();
        if (wet)
        {
            // one foot goes from under her in the puddle, and she only just keeps hold of it
            h.Slipping = true;
            fx.Splash(fx.Ground, 16, 90);
            _tween.TweenMethod(Callable.From<float>(t =>
            {
                if (_haunt != h) return;
                Sway(h, 0.36f * Mathf.Sin(t * 10f) * Mathf.Exp(-t * 2.4f));
                _sprite.MoveFind(h.At + new Vector2(0, -26f * Math.Max(0f, Mathf.Sin(t * 5f)) * Mathf.Exp(-t * 2f)));
                fx.SetPuddle(1f - t / 1.6f);
            }), 0f, 1.6f, 1.6 / speed);
        }
        _tween.TweenMethod(Callable.From<float>(t => { if (_haunt == h) _sprite.MoveFind(h.Show + new Vector2(0, Mathf.Sin(t * Mathf.Tau * 0.6f) * 3f)); }), 0f, 1.8f, 1.8 / speed);
        _tween.Finished += () =>
        {
            if (_haunt != h) return;
            EndHaunt();
            _sprite.FindRegion(h.Show + new Vector2(0, -6), h.Show + new Vector2(0, 6));
            h.Then(more);
        };
    }

    /// <summary>It goes off over her head: what is in it is the caller's to scatter, and she is thrown clear.</summary>
    void HauntBlast(Haunting h)
    {
        h.Over = true;
        _tween?.Kill();
        var at = (Vector2)_win.Position + h.Show;
        var plan = h.Plan;
        EndHaunt();
        _digging = false;
        _dig = null;
        FindLift = 0;
        if (SceneName == DigSceneName) EndScene();
        _findTween?.Kill();
        _sprite.HideFind();
        UpdateAnimation();
        h.Curse.Blast?.Invoke(at);
        plan.Ended?.Invoke(true);
        h.Curse.Moment("blast");
        var side = GD.Randf() < 0.5f ? -1 : 1;
        if (!StartTumble(new Vector2(side * 420f, -560f), side * 7f)) ScheduleWander();
    }

    void EndHaunt()
    {
        if (_haunt == null) return;
        _haunt = null;
        _sensor.PointerMoved -= StrokeChest;
        _sprite.SetLean(0f);
        _sprite.Chest.Clear();
    }
}
