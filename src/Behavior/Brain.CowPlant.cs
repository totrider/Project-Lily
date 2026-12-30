using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// The cow plant (an event plant of the taskbar garden; plants.json "cow"). Watered, it grows up and holds out a slice of cake
/// on its tongue. She goes for it, and it swallows her: a scene (BodyController.Swallow.cs), in which she cannot be picked up. After a
/// while it spits her out; a click on the plant, or an attempt to pick her up, makes that sooner. Then it always hands over
/// something it swallowed long before her, settled when it was watered (Owed), licks its lips and wilts.
/// </summary>
public partial class Brain
{
    CowPlant? _cow;
    Timer? _cowNext;
    bool _cowInside, _cowGives, _knockSaid;

    /// <summary>Clicks and tugs since she was swallowed.</summary>
    public int CowKnocks { get; private set; }
    /// <summary>What it last gave her, in words.</summary>
    public string LastCowGift { get; private set; } = "";

    PlantData.CowSpec? CowCrop => PlantStage >= 0 ? PlantData.Crops.FirstOrDefault(c => c.Id == Crop)?.Cow : null;
    bool CowUp => _cow is { InUse: true, Leaving: false } && CowCrop != null && PlantStage > 0;

    /// <summary>Gives the garden its cow plant (before <see cref="StartPlants"/>). Without one it never comes up.</summary>
    public void UseCow(CowPlant cow)
    {
        _cow = cow;
        cow.Clicked += KnockCow;
        cow.Revealed += () =>
        {
            if (_plot != null && CowUp && !_cowGives) { _plot.Show.Plant = null; _plot.Redraw(); }      // the mound is its own now
            RaisePlot();
        };
        _cowNext = new Timer { OneShot = true };
        _cowNext.Timeout += CowGoesOn;
        AddChild(_cowNext);
        _body.TumbleEnded += OnCowTumbleEnded;
    }

    void ExitCow()
    {
        if (_cow != null) _body.TumbleEnded -= OnCowTumbleEnded;
    }

    /// <summary>What it swallowed before her: a proper find (never junk), a little Drack, and now and then the cake after all.</summary>
    Owed.Prize CowPrize(PlantData.CowSpec spec)
    {
        var kind = spec.Gifts[_rng.RandiRange(0, spec.Gifts.Length - 1)];
        var gift = Finds.Toward(Finds.Pick(_rng.Randf, category: kind, luck: spec.Luck), Collection, _rng.Randf, spec.Gifts);
        return new Owed.Prize(Roll(spec.Pays), gift == null ? null : new[] { gift.Id }, null,
            _rng.Randf() < spec.CakeChance && FoodData.ById("cake") != null ? new[] { "cake" } : null);
    }

    /// <summary>It holds its cake to the side she is on, if she has room to stand there.</summary>
    bool CowFacesRight(Vector2 foot)
    {
        var wide = BodySprite.WindowSize.X;
        var reach = _cow!.CakeReach;
        var hers = _body.HeadPoint.X > foot.X;
        bool Room(bool right) => _body.RoomToStand(foot, right ? foot.X + reach - wide * 0.25f : foot.X - reach - wide * 0.75f);
        return Room(hers) || !Room(!hers) ? hers : !hers;
    }

    void BeginCow()
    {
        if (_cow == null) return;
        PlantStage = 1;
        (_cowInside, _cowGives, LastCowGift) = (false, false, "");
        _cow.Speed = _body.PlantSpeed;
        _cow.Begin(PlantFoot, CowFacesRight(PlantFoot), "bud");
        _cow.Pop(0.3f);
        _grow!.Start(PlantData.Grow / 2 / Math.Max(0.1f, _body.PlantSpeed));
    }

    /// <summary>It has come to its next stage (from <see cref="GrowOn"/>).</summary>
    void GrowCow()
    {
        if (!CowUp) return;
        if (PlantStage == 2) { _cow!.Play("shut"); _cow.Pop(0.45f); SayPlant("cow_grow"); }
        if (PlantStage == 3) { _cow!.Play("offer"); SayPlant("cow_bait"); Changed?.Invoke(); }
    }

    /// <summary>Its place stayed taken: it comes up in another one, cake and all.</summary>
    void MoveCow(Vector2 foot)
    {
        PlantFoot = foot;
        _cow!.Begin(foot, CowFacesRight(foot), PlantStage == 3 ? "offer" : "shut");
        SyncPlants();
    }

    bool BeginCake()
    {
        if (_cow is not { } cow || !CowUp || CowCrop is not { } spec || !cow.Loaded) return false;
        MoodTick();
        return _body.TakeCake(new BodyController.SwallowPlan(cow.Cake, !cow.FacesRight,
            There: () => CowUp && PlantStage == 3 && cow.Out,
            Reached: () => cow.Play("snatch"),
            Lunge: () =>
            {
                _cowInside = true;
                (CowKnocks, _knockSaid) = (0, false);
                cow.Play("lunge");
                RaisePlot();
                return cow.Belly;
            },
            Gulped: () =>
            {
                cow.Play("gulp");
                cow.Shake(1);
                cow.Clickable = true;
                _cowNext!.Start(_rng.RandfRange((float)spec.Inside.Min, (float)spec.Inside.Max) / Math.Max(0.1f, _body.PlantSpeed));
                SayPlant("cow_in");
                Changed?.Invoke();
            },
            Tug: KnockCow,
            Longest: spec.Inside.Max + 20,
            Ended: done => { if (!done) CowInterrupted(); }));
    }

    /// <summary>She was called away: from its mouth (it holds out its cake again) or out of its belly (it pays and wilts).</summary>
    void CowInterrupted()
    {
        if (_cow == null) return;
        if (!_cowInside)
        {
            if (CowUp && PlantStage == 3 && _cow.Doing is not ("bait" or "offer")) _cow.Play("offer");
            SyncPlants();
            return;
        }
        _cowInside = false;
        _cowNext!.Stop();
        ClearPlant("cut");
    }

    /// <summary>A knock on the plant while she is in there: it feels less and less like keeping her.</summary>
    void KnockCow()
    {
        if (!_cowInside || !_body.Swallowed || _cow is not { } cow || CowCrop is not { } spec) return;
        CowKnocks++;
        cow.Shake(3);
        if (cow.Doing is "puff" or "puffed") return;                              // it is about to anyway
        var left = _cowNext!.TimeLeft - spec.Knock / Math.Max(0.1f, _body.PlantSpeed);
        _cowNext.Start(Math.Max(0.05, left));
        if (_knockSaid) return;
        _knockSaid = true;
        SayPlant("cow_knock");
    }

    void CowGoesOn()
    {
        if (_cow is not { } cow) return;
        if (_cowGives)
        {
            if (_body.Tumbling) _cowNext!.Start(1);                               // still rolling
            else CowGives();
            return;
        }
        if (!_cowInside) return;
        if (cow.Doing is not ("puff" or "puffed")) cow.Play("puff", CowSpits);
    }

    void CowSpits()
    {
        if (!_cowInside || _cow is not { } cow) return;
        (_cowInside, _cowGives) = (false, true);
        cow.Clickable = false;
        cow.Play("spit");
        var out_ = cow.FacesRight ? 1 : -1;
        if (!_body.SpitOut(cow.Lips, new Vector2(out_ * _rng.RandfRange(520, 760), -_rng.RandfRange(620, 820)) * BodySprite.UiFactor)) { _cowGives = false; ClearPlant("cut"); return; }
        PlantStage = 4;
        LastPlant = "swallowed";
        _fade!.Stop();
        _fetchRipe!.Stop();
        _cowNext!.Start(8);                    // (in case she is caught in the air and never comes to rest)
    }

    void OnCowTumbleEnded()
    {
        if (_cowGives) _cowNext!.Start(0.9 / Math.Max(0.1f, _body.PlantSpeed));
    }

    /// <summary>She is on her feet again: up comes something it has had in there for longer.</summary>
    void CowGives()
    {
        _cowGives = false;
        if (_cow is not { InUse: true } cow || _plot == null) { HandOverLate(PlantScene); return; }
        var picture = Owed.For(PlantScene)?.Finds.FirstOrDefault() is { } id ? BodySprite.FindPicture(id) : null;
        var speed = Math.Max(0.1f, _body.PlantSpeed);
        cow.Play("burp");
        LastCowGift = HandOver(PlantScene) ?? "";
        Practise(Skills.Scavenging, "harvest");
        SayPlant("cow_gift", LastCowGift, "dig_keep");
        _clearSoil!.Start(9 / speed);
        Changed?.Invoke();
        if (picture == null || !cow.Out) return;

        // it flies over to her, if she is near enough
        var from = cow.Lips;
        var to = (Vector2)_body.HeadPoint + new Vector2(0, BodySprite.WindowSize.Y * 0.4f);
        if (from.DistanceTo(to) > 1100) to = new Vector2(from.X + (cow.FacesRight ? 60 : -60), PlantFoot.Y - 20);
        var min = new Vector2(Math.Min(from.X, to.X), Math.Min(from.Y, to.Y) - 170) - Vector2.One * 60;
        var max = new Vector2(Math.Max(from.X, to.X), PlantFoot.Y - 60) + Vector2.One * 60;
        var scene = _plot.Show;
        (scene.Plant, scene.Crop, scene.CropAt, scene.CropScale, scene.Out) = (null, picture, from, 0, true);
        _plot.Begin(new Rect2I((Vector2I)min, (Vector2I)(max - min)));
        var fly = CreateTween();
        fly.TweenInterval(0.3 / speed);
        fly.TweenMethod(Callable.From<float>(t =>
        {
            if (_plot == null || scene.Crop != picture) return;
            scene.CropAt = from.Lerp(to, t) - new Vector2(0, 150 * Mathf.Sin(t * Mathf.Pi));
            scene.CropScale = Math.Min(1, t * 4) * Math.Min(1, (1 - t) * 6);
            _plot.Redraw();
        }), 0f, 1f, 0.8 / speed);
        fly.TweenCallback(Callable.From(() =>
        {
            if (_plot == null || scene.Crop != picture) return;
            scene.Crop = null;
            _plot.Redraw();
        }));
    }

    /// <summary>The garden is cleared: nobody stays in there.</summary>
    void EndCow()
    {
        if (_cow is not { InUse: true } cow) return;
        _cowNext!.Stop();
        _cowGives = false;
        if (_cowInside)
        {
            _cowInside = false;
            if (!_body.Asleep) _body.SpitOut(cow.Lips, new Vector2(cow.FacesRight ? 500 : -500, -600) * BodySprite.UiFactor);
        }
        cow.Leave();
    }

    void SyncCow()
    {
        if (_cow is not { InUse: true, Leaving: false } cow) return;
        cow.Out = !_body.Asleep && _body.PlantSpotClear(PlantFoot, PatchWidth);
        if (_cowInside && !cow.Out && _body.Swallowed && cow.Doing is not ("puff" or "puffed")) _cowNext!.Start(0.05);      // no keeping her in there unseen
    }

    /// <summary>From the back: the plant, she, its jaws.</summary>
    void RaiseCow()
    {
        if (_cow is not { InUse: true } cow) return;
        void Raise(int window) => _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, window));
        Raise(cow.BackId);
        if (_cowInside || _body.Planting) _body.RaiseSelf();
        Raise(cow.FrontId);
    }

    string CowSummary() => CowUp ? $"; cow plant: {_cow!.Doing}, faces {(_cow.FacesRight ? "right" : "left")}{(_cowInside ? $", she is inside ({_cowNext!.TimeLeft:0.0} s more, {CowKnocks} knocks)" : "")}" : "";

    /// <summary>Debug: the cow plant full grown now, with its cake out.</summary>
    public string DebugGrowCow()
    {
        if (_cow == null) return "no cow plant in this mode";
        if (CowCrop == null && DebugSprout("cow_plant") is var said && CowCrop == null) return said;
        if (PlantStage == 0) WaterPlant();
        while (PlantStage is 1 or 2) GrowOn();
        return PlantStage == 3 ? "it holds out its cake; 'See to the patch now' sends her" : "it is past that";
    }

    /// <summary>Debug: as if the user had clicked the plant.</summary>
    public string DebugKnock()
    {
        if (!_cowInside || !_body.Swallowed) return "nobody is in there";
        KnockCow();
        return $"knock {CowKnocks}{CowSummary()}";
    }
}
