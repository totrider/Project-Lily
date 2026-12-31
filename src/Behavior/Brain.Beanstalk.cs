using System;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// The beanstalk (an event plant; plants.json "bean"). Magic beans grow into a plant wound up like a spring. When she touches it, it shoots up
/// into a cloud at the top of the screen, and she climbs it (BodyController.Climb.cs), looks round up there and slides down with a
/// treasure, now and then the golden egg; settled at the watering (Owed). Then it withers. From the touch on it is a scene.
/// </summary>
public partial class Brain
{
    Beanstalk? _stalk;
    bool _sprung;

    /// <summary>How the last climb went: "treasure", "egg" or "cut"; "" before any.</summary>
    public string LastClimb { get; private set; } = "";
    public Beanstalk? Stalk => _stalk;
    PlantData.BeanSpec? BeanCrop => PlantStage >= 0 ? PlantData.Crops.FirstOrDefault(c => c.Id == Crop)?.Bean : null;
    bool StalkReady => _stalk is { Loaded: true } && _body.HasClimb;

    /// <summary>Gives the garden its beanstalk (before <see cref="StartPlants"/>). Without it the magic beans never come up.</summary>
    public void UseStalk(Beanstalk stalk) => _stalk = stalk;

    /// <summary>Debug and self-test: the egg for certain or never; null = the dice.</summary>
    public bool? EggOverride { get; set; }

    Owed.Prize BeanPrize(PlantData.BeanSpec spec)
    {
        var pays = Roll(spec.Pays);
        if (Finds.ById(spec.Egg) != null && (EggOverride ?? _rng.Randf() < spec.EggChance)) return new(pays, new[] { spec.Egg });
        var kind = spec.Gifts[_rng.RandiRange(0, spec.Gifts.Length - 1)];
        var gift = Finds.Toward(Finds.Pick(_rng.Randf, category: kind, luck: spec.Luck), Collection, _rng.Randf, spec.Gifts);
        return new(pays, gift == null ? Array.Empty<string>() : new[] { gift.Id });
    }

    bool BeginClimb(PlantData.BeanSpec spec)
    {
        if (_stalk is not { } stalk || _plot == null) return false;
        stalk.PutAway();
        stalk.Speed = _body.PlantSpeed;
        _sprung = false;
        var egg = false;
        MoodTick();
        stalk.StandAt(PlantFoot);
        return _body.ClimbStalk(new BodyController.ClimbPlan(stalk, () => BeanCrop != null && PlantStage == 3 && _plot?.Show.Out == true, moment =>
        {
            switch (moment)
            {
                case "touch":
                    SayPlant("bean_touch");
                    break;
                case "sprung":                                       // the stalk stands where the coiled plant was
                    _sprung = true;
                    _fade!.Stop();
                    _fetchRipe!.Stop();
                    PlantStage = 4;
                    if (_plot != null) { _plot.Show.Plant = null; _plot.Redraw(); }
                    RaiseStalk();
                    Face("bean_tall");
                    Changed?.Invoke();
                    break;
                case "climb":
                    SayPlant("bean_climb");
                    RaiseStalk();
                    break;
                case "top":
                    SayPlant("bean_top");
                    break;
                case "down":
                    SayPlant("bean_down");
                    break;
                case "landed":
                    return Owed.For(PlantScene)?.Finds.FirstOrDefault() is { } id ? BodySprite.FindPicture(id) : null;
                case "kept":
                    egg = Owed.For(PlantScene)?.Finds.Contains(spec.Egg) == true;
                    Practise(Skills.Scavenging, "harvest");
                    LastPlant = "picked";
                    LastClimb = egg ? "egg" : "treasure";
                    SayPlant(egg ? "bean_egg" : "bean_kept", HandOver(PlantScene) ?? "", egg ? "bean_egg" : "dig_keep");
                    Changed?.Invoke();
                    break;
                case "wither":
                    SetPlantStage(4);                                 // what is left of it shows once the stalk has gone down
                    stalk.Leave();
                    break;
            }
            return null;
        }, _rng.RandfRange((float)spec.Aloft.Min, (float)spec.Aloft.Max), ClimbEnded));
    }

    /// <summary>It is over. Called away before the plant sprang, it simply waits on; after that what she went for is hers all the same.</summary>
    void ClimbEnded(bool done)
    {
        if (!_sprung) { SyncPlants(); return; }
        _sprung = false;
        if (!done)
        {
            if (Owed.For(PlantScene) != null) LastClimb = "cut";
            if (PlantStage == 4) SetPlantStage(4);
            HandOverLate(PlantScene);
        }
        _clearSoil!.Start(5);
        SyncPlants();
        if (done) Changed?.Invoke();
    }

    /// <summary>From the back: the stalk, she, the cloud.</summary>
    void RaiseStalk()
    {
        if (_stalk is not { InUse: true } stalk) return;
        void Raise(int window) => _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, window));
        Raise(stalk.BackId);
        if (_body.Climbing.Length > 0) _body.RaiseSelf();
        Raise(stalk.FrontId);
    }

    string StalkSummary() => _stalk is { InUse: true } s ? $"; beanstalk: {(s.Leaving ? "withering" : s.Up ? "up" : "growing")}, she: {(_body.Climbing.Length > 0 ? _body.Climbing : "not on it")}" : "";

    /// <summary>Debug: full grown now and she goes up; <paramref name="egg"/>: with or without the golden egg.</summary>
    public string DebugBeanstalk(bool? egg)
    {
        if (!StalkReady) return "no beanstalk in this mode (or its art is missing)";
        EggOverride = egg;
        if (BeanCrop == null && DebugSprout("beanstalk") is var said && BeanCrop == null) return said;
        if (PlantStage == 0) WaterPlant();
        while (PlantStage is >= 0 and < 3) GrowOn();
        EggOverride = null;
        if (PlantStage != 3) return "it has sprung already";
        return BeginTend() ? "up she goes" : "it is ready, but she cannot right now (on the ground, on its screen, doing nothing else)";
    }

    /// <summary>Debug: as if the user pulled at her on the stalk.</summary>
    public string DebugStalkTug()
    {
        if (_stalk is not { Up: true } || !_body.InScene) return "she is not on a beanstalk";
        _body.Grab();
        _body.LetGo();
        return "the stalk sways, she hangs on";
    }
}
