using System;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// The dandelion (an event plant; plants.json "blow"). Its clock sways until she comes and blows it bare in a few breaths
/// (BodyController.Blow.cs). The seeds ride the wind (<see cref="SeedWindow"/>), some to the pointer, which they cling to until it is shaken;
/// each gives its share of the Drack settled at the watering (Owed) where it ends. The last one is golden: it stands for the wish. A wish
/// makes the next patch an event plant for sure, never another dandelion; it is hers from the watering on and kept between runs.
/// </summary>
public partial class Brain
{
    const int ClockHigh = 58, ClockLeans = 5;    // its middle above the ground, art px; pictures from left to right (lily_dandelion.py)

    SeedWindow? _seeds;
    Timer? _clockTick;
    int _puffs, _seedsDone, _seedEarned;
    float _clockAge, _windFor;
    int _windDir;
    bool _wished, _clungSaid;

    public SeedWindow? Seeds => _seeds;
    /// <summary>Breaths it has had, and seeds that have come to rest.</summary>
    public (int Puffs, int Done) DandelionCount => (_puffs, _seedsDone);
    /// <summary>The next patch is an event plant for sure.</summary>
    public bool Wished => _wished;

    PlantData.BlowSpec? BlowCrop => PlantStage >= 0 ? PlantData.Crops.FirstOrDefault(c => c.Id == Crop)?.Blow : null;

    Owed.Prize BlowPrize(PlantData.BlowSpec spec)
    {
        SetWish(true);
        return new(Roll(spec.Pays));
    }

    /// <summary>Gives the garden its wind (before <see cref="StartPlants"/>). Without it the dandelion never comes up.</summary>
    public void UseSeeds(SeedWindow seeds)
    {
        _seeds = seeds;
        seeds.Pointer = () => _body.Pointer();
        seeds.Ended += SeedDown;
        seeds.Clung += () =>
        {
            if (_clungSaid) return;
            _clungSaid = true;
            SayField("dandy_cling");
        };
        AddChild(_clockTick = new Timer());
        _clockTick.Timeout += () => ClockBeat((float)_clockTick.WaitTime);
    }

    void LoadWish(ConfigFile saved) => _wished = (bool)saved.GetValue("plants", "wish", false);

    void SetWish(bool on)
    {
        if (_wished == on) return;
        _wished = on;
        if (_plantSettings.Length == 0) return;
        var saved = new ConfigFile();
        saved.Load(_plantSettings);
        saved.SetValue("plants", "wish", on);
        saved.Save(_plantSettings);
    }

    void BeginDandelion()
    {
        (_puffs, _seedsDone, _seedEarned, _clockAge, _windFor, _clungSaid) = (0, 0, 0, 0, 0, false);
        SyncDandelion();
        SayPlant("dandy_up");
    }

    /// <summary>It only sways while it is to be seen. She is hidden, or something full-screen is in front: whatever flies is hers at once.</summary>
    void SyncDandelion()
    {
        if (_clockTick == null) return;
        var here = BlowCrop != null && PlantStage == 3;
        if (here && _seeds is { InUse: true } && (_body.Asleep || _sensor.IsFullscreen(_sensor.GetForeground())))
        {
            _seeds.Settled();
            _seeds.PutAway();
            here = PlantStage == 3;
        }
        if (!here || _plot?.Show.Out != true) { _clockTick.Stop(); return; }
        if (_clockTick.IsStopped()) _clockTick.Start(Effects.Light ? 0.16 : 0.1);
    }

    void ClockBeat(float dt)
    {
        if (_plot == null || BlowCrop is not { } spec || PlantStage != 3) { _clockTick?.Stop(); return; }
        dt *= Math.Max(0.1f, _body.PlantSpeed);
        (_clockAge, _windFor) = (_clockAge + dt, _windFor - dt);
        var lean = _windFor > 0 ? _windDir * (_windFor > 0.25f ? 2 : 1) : Mathf.RoundToInt(1.2f * Mathf.Sin(_clockAge * 1.3f) * (0.7f + 0.3f * Mathf.Sin(_clockAge * 0.37f)));
        ShowClock(spec, lean);
    }

    void ShowClock(PlantData.BlowSpec spec, int lean)
    {
        var bare = Math.Min(3, Mathf.CeilToInt(3f * _puffs / spec.Puffs));
        if (_plot == null || BodySprite.Part($"clock_{bare}{lean + ClockLeans / 2}.png") is not { } picture || picture == _plot.Show.Plant) return;
        _plot.Show.Plant = picture;
        _plot.Redraw();
    }

    bool BeginBlow(PlantData.BlowSpec spec)
    {
        if (_seeds == null || _plot == null || _puffs >= spec.Puffs) return false;      // (the seeds are off: nothing left for her to do)
        MoodTick();
        return _body.BlowAt(new BodyController.BlowPlan(PlantFoot, () => BlowCrop != null && PlantStage == 3 && _puffs < spec.Puffs && _plot?.Show.Out == true,
            (mouth, dir) => Puff(spec, mouth, dir), moment =>
            {
                if (moment == "ready")
                {
                    OpenSky();
                    if (_puffs == 0) SayPlant("dandy_ready");
                }
                else if (moment == "watch") SayPlant("dandy_watch", face: "dandy_watch");
                else Face("dandy_" + moment);
            }, _ => { SyncPlants(); Changed?.Invoke(); }));
    }

    void OpenSky()
    {
        if (_seeds == null) return;
        var screen = _body.UsableRect();
        _seeds.Speed = _body.PlantSpeed;
        _seeds.Begin(new Rect2I(screen.Position, new Vector2I(screen.Size.X, (int)PlantFoot.Y - screen.Position.Y)));
        RaiseSeeds();
    }

    void Puff(PlantData.BlowSpec spec, Vector2 mouth, int dir)
    {
        if (_seeds == null || BlowCrop == null || _puffs >= spec.Puffs) return;
        OpenSky();
        var before = spec.Seeds * _puffs / spec.Puffs;
        _puffs++;
        (_windFor, _windDir) = (1.0f, dir);
        ShowClock(spec, dir * 2);
        _seeds.Blow(mouth, PlantFoot - new Vector2(-dir * 4, ClockHigh) * BodySprite.ArtScale, dir, spec.Seeds * _puffs / spec.Puffs - before, _puffs == spec.Puffs);
    }

    /// <summary>A seed has come to rest and gives its share; the last one of all ends it.</summary>
    void SeedDown(SeedWindow.Seed seed, bool shaken)
    {
        if (BlowCrop is not { } spec || PlantStage != 3 || seed.Kind == SeedWindow.Kind.Far) return;
        _seedsDone++;
        if (seed.Kind == SeedWindow.Kind.Wish) SayField("dandy_wish");
        if (Owed.For(PlantScene) is { } prize)
        {
            var share = prize.Copper / Math.Max(1, spec.Seeds - _seedsDone + 1);
            Owed.Promise(PlantScene, prize with { Copper = prize.Copper - share });      // (saved before it is paid: never twice)
            _seedEarned += share;
            Pay(share, "dandelion", seed.At);
        }
        if (_seedsDone >= spec.Seeds) FinishDandelion();
    }

    void FinishDandelion()
    {
        HandOver(PlantScene);
        _fade!.Stop();
        _fetchRipe!.Stop();
        _clockTick?.Stop();
        Practise(Skills.Scavenging, "harvest");
        LastPlant = "picked";
        SetPlantStage(4);
        _clearSoil!.Start(9 / Math.Max(0.1f, _body.PlantSpeed));
        if (!_body.Asleep) SayPlant("dandy_done", Drack.Words(_seedEarned), "dig_keep");
        Changed?.Invoke();
    }

    void EndDandelion()
    {
        _clockTick?.Stop();
        _seeds?.PutAway();
    }

    void RaiseSeeds()
    {
        if (_seeds is { InUse: true }) _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, _seeds.GetWindowId()));
    }

    string DandelionSummary() => (_wished ? "; a wish is waiting: the next patch is an event plant" : "") + (BlowCrop is not { } spec || PlantStage < 3 ? ""
        : $"; {(_body.Blowing.Length > 0 ? _body.Blowing : "waiting")}, {_puffs} of {spec.Puffs} breaths, {_seedsDone} of {spec.Seeds} seeds down, {_seeds?.Clinging ?? 0} on the pointer, {Drack.Words(Owed.For(PlantScene)?.Copper ?? 0)} to come");

    /// <summary>Debug: its clock is full now, and off she goes (unless <paramref name="go"/> is false).</summary>
    public string DebugDandelion(bool go)
    {
        if (_seeds == null) return "no wind in this mode";
        if (BlowCrop == null && DebugSprout("dandelion") is var said && BlowCrop == null) return said;
        if (PlantStage == 0) WaterPlant();
        while (PlantStage is >= 0 and < 3) GrowOn();
        _grow!.Stop();
        if (PlantStage != 3) return "it is bare already";
        if (!go) return $"it sways{DandelionSummary()}";
        return BeginTend() ? "off she goes" : "it is ready, but she cannot right now (on the ground, on its screen, doing nothing else, seeds still on it)";
    }
}
