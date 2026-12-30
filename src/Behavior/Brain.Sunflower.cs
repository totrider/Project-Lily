using System;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// The smiling sunflower (an event plant; plants.json "sun"). Grown, it sways and smiles, and every few seconds fills its cheeks and lets a
/// little sun go, which lands on the taskbar beside it. A sun lies there until the user clicks it or she gathers it
/// (BodyController.Gather.cs), and each gives its share of the Drack settled at the watering (Owed). When a few lie about it waits
/// with the next. The last one is big; then it yawns, hangs its head and leaves her its seeds.
/// </summary>
public partial class Brain
{
    const int SwayFrames = 8;
    const float HeadHigh = 50;                   // its face above the ground, art px (lily_sunflower.py)

    SunWindow? _suns;
    Timer? _nextSun;
    int _sunsGiven, _sunsCaught, _sunEarned;
    float _swayAt, _puffAt = -1, _blinkAt = 2;
    bool _sunThanked;

    public SunWindow? Suns => _suns;
    PlantData.SunSpec? SunCrop => PlantStage >= 0 ? PlantData.Crops.FirstOrDefault(c => c.Id == Crop)?.Sun : null;
    bool Shining => _suns is { InUse: true } && PlantStage == 3 && SunCrop != null;
    /// <summary>Suns given and caught by the flower that stands there (or the last one).</summary>
    public (int Given, int Caught) SunCount => (_sunsGiven, _sunsCaught);

    /// <summary>Gives the garden its suns (before <see cref="StartPlants"/>). Without them the sunflower never comes up.</summary>
    public void UseSuns(SunWindow suns)
    {
        _suns = suns;
        suns.Clicked += sun =>
        {
            if (!Shining) return;
            CatchSun(sun);
            if (!Shining || _sunThanked) return;
            _sunThanked = true;
            SayField("sun_click");
        };
        suns.Beat += SunBeat;
        _nextSun = new Timer { OneShot = true };
        _nextSun.Timeout += NextSun;
        AddChild(_nextSun);
    }

    Owed.Prize SunPrize(PlantData.SunSpec spec) => new(Roll(spec.Pays), Food: new[] { spec.Leaves });

    static Texture2D? SunnyPicture(int pose) => BodySprite.Part($"sunny_{pose:00}.png");

    void BeginShine(PlantData.SunSpec spec)
    {
        if (_suns == null) return;
        (_sunsGiven, _sunsCaught, _sunEarned, _sunThanked, _puffAt, _swayAt) = (0, 0, 0, false, -1, 0);
        _suns.Speed = _body.PlantSpeed;
        _suns.Begin(PlantFoot);
        SyncSuns();
        RaiseSuns();
        SayField("sun_up");
        WaitForSun(spec, 0.5);
    }

    void WaitForSun(PlantData.SunSpec spec, double times = 1) =>
        _nextSun!.Start(_rng.RandfRange((float)spec.Every.Min, (float)spec.Every.Max) * times / Math.Max(0.1f, _body.PlantSpeed));

    int SunsLying => _suns?.Suns.Count(s => s.Gone < 0) ?? 0;

    /// <summary>Time for the next: it fills its cheeks (the sun itself comes on the beat). Not while nobody can see it, or enough lie about.</summary>
    void NextSun()
    {
        if (SunCrop is not { } spec || !Shining || _sunsGiven >= spec.Suns || SunsLying >= spec.Lying || _puffAt >= 0) return;
        if (_plot?.Show.Out != true || _body.Asleep || Trip != Expedition.Home) { WaitForSun(spec); return; }
        _puffAt = 0;
    }

    /// <summary>The flower moves: swaying and blinking, or the few moments of letting a sun go.</summary>
    void SunBeat(float dt)
    {
        if (!Shining || _plot == null || SunCrop is not { } spec) return;
        int pose;
        if (_puffAt >= 0)
        {
            var before = _puffAt;
            _puffAt += dt;
            if (before < 0.75f && _puffAt >= 0.75f) GiveSun(spec);
            pose = _puffAt < 0.35f ? 16 : _puffAt < 0.75f ? 17 : _puffAt < 1.05f ? 18 : 19;
            if (_puffAt >= 1.9f) (_puffAt, _swayAt) = (-1, 0);
        }
        else
        {
            _swayAt += dt;
            pose = (int)(_swayAt * 5) % SwayFrames;
            if (_swayAt >= _blinkAt)
            {
                pose += SwayFrames;
                if (_swayAt >= _blinkAt + 0.18f) _blinkAt = _swayAt + _rng.RandfRange(1.5f, 5);
            }
        }
        if (_puffAt < 0 && _swayAt == 0) _blinkAt = _rng.RandfRange(1, 4);
        if (SunnyPicture(pose) is not { } picture || picture == _plot.Show.Plant) return;
        _plot.Show.Plant = picture;
        _plot.Redraw();
    }

    void GiveSun(PlantData.SunSpec spec)
    {
        _sunsGiven++;
        var big = _sunsGiven == spec.Suns;
        _suns!.Throw(PlantFoot - new Vector2(0, HeadHigh * BodySprite.ArtScale), SunSpot(big), big);
        if (big) SayField("sun_big");
        else if (SunsLying < spec.Lying) WaitForSun(spec);           // (else it goes on when one is caught)
    }

    /// <summary>A free place beside the flower, not on another sun. Places are a sun's width apart, so that one side alone (at the edge of
    /// the screen) has room for all that may lie there; where it is tight, the clear place furthest from the others; none at all = in front.</summary>
    float SunSpot(bool big)
    {
        var art = BodySprite.ArtScale;
        var half = big ? 14 : 9;
        var clear = new System.Collections.Generic.List<(float X, float Room)>();
        foreach (var side in new[] { -1, 1 })
            for (var i = 0; i < 4; i++)
            {
                var x = PlantFoot.X + side * (39 + 22 * i + _rng.RandfRange(-0.4f, 0.4f)) * art;
                if (!_body.FieldSpotClear(new Vector2(x, PlantFoot.Y), SunWidth(half), PlantFoot)) continue;
                clear.Add((x, _suns!.Suns.Where(s => s.Gone < 0).Select(s => Math.Abs(s.X - x) / art - s.Half - half).DefaultIfEmpty(999).Min()));
            }
        if (clear.Count == 0) return PlantFoot.X + _rng.RandfRange(-14, 14) * art;
        var free = clear.Where(c => c.Room >= 2).ToList();
        return free.Count > 0 ? free[_rng.RandiRange(0, free.Count - 1)].X : clear.MaxBy(c => c.Room).X;
    }

    static int SunWidth(int half) => Mathf.RoundToInt(half * 2 * BodySprite.ArtScale);

    void SyncSuns()
    {
        if (_suns is not { InUse: true }) return;
        foreach (var sun in _suns.Suns) sun.Out = !_body.Asleep && _body.PlantSpotClear(new Vector2(sun.X, PlantFoot.Y), SunWidth(sun.Half));
        _suns.Awake = PlantStage == 3 && !_body.Asleep && _plot?.Show.Out == true;
    }

    /// <summary>A sun whose place stays taken rolls to another.</summary>
    void KeepSuns()
    {
        if (!Shining || _body.Planting || _body.Asleep || Trip != Expedition.Home || _plot?.Show.Out != true) return;
        SyncSuns();
        foreach (var sun in _suns!.Suns.Where(s => s.Gone < 0))
        {
            sun.Taken = sun.Out ? 0 : sun.Taken + PlantData.Fetch;
            if (sun.Taken >= PlantData.Move) (sun.X, sun.Taken) = (SunSpot(sun.Big), 0);
        }
        SyncSuns();
    }

    /// <summary>The flower has come up elsewhere: its suns are there with it.</summary>
    void MoveSuns()
    {
        if (!Shining) return;
        var suns = _suns!.Suns.Where(s => s.Gone < 0).ToList();
        _suns.Suns.Clear();
        foreach (var sun in suns)
        {
            (sun.X, sun.Fly, sun.Taken) = (SunSpot(sun.Big), 1, 0);
            _suns.Suns.Add(sun);
        }
        _suns.Begin(PlantFoot);
        SyncSuns();
        RaiseSuns();
    }

    /// <summary>She goes round and gathers what lies there.</summary>
    bool BeginGather()
    {
        SunWindow.Sun? at = null;
        if (!Shining || SunsLying == 0) return false;
        MoodTick();
        if (!_body.Gather(new BodyController.GatherPlan(
            () =>
            {
                at = Shining ? _suns!.Suns.Where(s => s.Gone < 0 && s.Out).OrderBy(s => Math.Abs(s.X - _body.CentreX)).FirstOrDefault() : null;
                return at is { } sun ? new BodyController.GatherTarget(sun.X, () => sun.Lies, () => Shining && sun.Gone < 0 && sun.Out) : null;
            },
            () => { if (at is { } sun) CatchSun(sun); },
            done => { SyncPlants(); if (done) Changed?.Invoke(); }))) return false;
        if (_sunsCaught == 0) SayPlant("sun_gather");
        return true;
    }

    /// <summary>A sun is caught and gives its share (the big one several); the last one of all ends it.</summary>
    void CatchSun(SunWindow.Sun sun)
    {
        if (!Shining || sun.Gone >= 0 || SunCrop is not { } spec) return;
        var at = _suns!.Place(sun);
        _suns.Burst(sun);
        _sunsCaught++;
        if (Owed.For(PlantScene) is { } prize)
        {
            // what is still to come counts too: the ordinary ones one share each, the big one more
            var worth = sun.Big ? spec.Big : 1;
            var bigCaught = sun.Big || (_sunsGiven == spec.Suns && !_suns.Suns.Any(s => s.Big && s.Gone < 0));
            var left = spec.Suns - _sunsCaught + (bigCaught ? 0 : spec.Big - 1);
            var share = left == 0 ? prize.Copper : prize.Copper * worth / (left + worth);
            Owed.Promise(PlantScene, prize with { Copper = prize.Copper - share });      // (saved before it is paid: never twice)
            _sunEarned += share;
            Pay(share, "sunflower", at);
        }
        if (_sunsCaught >= spec.Suns) FinishShine();
        else if (_nextSun!.IsStopped() && _puffAt < 0 && _sunsGiven < spec.Suns) WaitForSun(spec);
    }

    /// <summary>All its suns are given: a yawn, and it hangs its head. Its seeds are hers.</summary>
    void FinishShine()
    {
        HandOver(PlantScene);
        _nextSun!.Stop();
        _fade!.Stop();
        _fetchRipe!.Stop();
        PlantStage = 4;
        SyncSuns();
        Practise(Skills.Scavenging, "harvest");
        LastPlant = "picked";
        if (_plot != null) { _plot.Show.Plant = SunnyPicture(20); _plot.Redraw(); }
        var speed = Math.Max(0.1f, _body.PlantSpeed);
        var nod = CreateTween();
        nod.TweenInterval(1.3 / speed);
        nod.TweenCallback(Callable.From(() => { if (SunCrop != null && PlantStage == 4) SetPlantStage(4); }));
        _clearSoil!.Start(9 / speed);
        if (!_body.Asleep) SayPlant("sun_done", Drack.Words(_sunEarned), "dig_keep");
        Changed?.Invoke();
    }

    void EndShine()
    {
        _nextSun?.Stop();
        _puffAt = -1;
        _suns?.PutAway();
    }

    void RaiseSuns()
    {
        if (_suns is { InUse: true }) _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, _suns.GetWindowId()));
    }

    string SunSummary() => Shining ? $"; {_sunsGiven} of {SunCrop!.Suns} suns given, {_sunsCaught} caught, {Drack.Words(Owed.For(PlantScene)?.Copper ?? 0)} still to come" : "";

    /// <summary>Debug: full grown now.</summary>
    public string DebugShine()
    {
        if (_suns == null) return "no suns in this mode";
        if (SunCrop == null && DebugSprout("smiling_sunflower") is var said && SunCrop == null) return said;
        if (PlantStage == 0) WaterPlant();
        while (PlantStage is >= 0 and < 3) GrowOn();
        _grow!.Stop();
        return Shining ? $"it shines{SunSummary()}" : "it has given all its suns";
    }

    /// <summary>Debug: the next sun, however many lie about.</summary>
    public string DebugSun()
    {
        if (!Shining || SunCrop is not { } spec) return "no sunflower that is full grown: press the button above first";
        if (_sunsGiven >= spec.Suns) return "it has none left: catch those that lie there";
        _nextSun!.Stop();
        if (_puffAt < 0) _puffAt = 0;
        return "it fills its cheeks";
    }

    /// <summary>Debug: as if the user had clicked a sun.</summary>
    public string DebugCatchSun()
    {
        if (!Shining || _suns!.Suns.FirstOrDefault(s => s.Gone < 0 && s.Out) is not { } sun) return "no sun lies there";
        _suns.Click(_suns.Place(sun));
        return $"caught: +{Drack.Words(LastCoins)}{SunSummary()}";
    }
}
