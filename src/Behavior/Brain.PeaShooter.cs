using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// The pea shooter (an event plant; plants.json "shoot"). Grown, it turns its snout after the pointer and now and then shoots a burst of
/// peas at where it is; they are slow enough to dodge. A hit shakes loose a share of the Drack settled at the watering (Owed). It knocks
/// the pointer aside only where mischief may touch it (<see cref="StrayMayHit"/>); otherwise the pea just bursts there. It holds its
/// fire while the pointer lies still, with something full screen in front, or while the note is open. When it is out of peas its pod is
/// ripe, and she picks it: peas for her larder and the rest of the Drack, so dodging everything costs her nothing.
/// </summary>
public partial class Brain
{
    const float ShooterNeck = 36, MouthReach = 20;           // the middle of its head above the ground, and from there to its mouth (art px; lily_peashooter.py)
    const int ShooterUps = 7, ShooterLooks = 5;            // directions a side (-15 to 75 degrees), looks each
    enum Look { Rest, Bob, Blink, Puff, Shoot }
    /// <summary>A pointer that has not moved for so long (s) is left in peace.</summary>
    public double PeaStill { get; set; } = 45;

    readonly List<DartWindow> _peas = new();
    readonly RandomNumberGenerator _peaDice = new();
    Timer? _peaTick;
    int _peasShot, _peasHit, _burstLeft, _peaShare;
    float _peaClock, _peaWait, _shotAt = -1, _blinkNext;
    double _pointerStill, _shooterWaited, _sinceHit;
    bool _podRipe, _aimStale, _peaTeased;
    Vector2 _aim = Vector2.Right;                          // from its head to the pointer

    PlantData.ShootSpec? ShootCrop => PlantStage >= 0 ? PlantData.Crops.FirstOrDefault(c => c.Id == Crop)?.Shoot : null;
    bool Shooting => PlantStage == 3 && ShootCrop != null && !_podRipe && _peaTick != null;
    /// <summary>Peas shot, and how many of them hit, by the one that stands there (or the last one).</summary>
    public (int Shot, int Hit) PeaCount => (_peasShot, _peasHit);
    public bool PodRipe => _podRipe;
    /// <summary>The way it is looking (radians, screen angle).</summary>
    public float PeaAim => _aim.Angle();
    public IReadOnlyList<DartWindow> Peas => _peas;

    Owed.Prize ShootPrize(PlantData.ShootSpec spec) => new(Roll(spec.Pays), Stock: spec.Leaves);

    static Texture2D? ShooterPicture(int index) => BodySprite.Part($"peashooter_{index:00}.png");
    Vector2 ShooterHead => PlantFoot - new Vector2(0, ShooterNeck * BodySprite.ArtScale);

    void BeginShooting()
    {
        if (_peaTick == null)
        {
            AddChild(_peaTick = new Timer());
            _peaTick.Timeout += () => ShooterBeat((float)_peaTick.WaitTime);
        }
        while (_peas.Count < 4)
        {
            var pea = new DartWindow();
            AddChild(pea);
            pea.Prepare((Vector2I)PlantFoot);
            _peas.Add(pea);
        }
        (_peasShot, _peasHit, _burstLeft, _podRipe, _peaTeased) = (0, 0, 0, false, false);
        (_peaClock, _peaWait, _shotAt, _blinkNext) = (0, 2, -1, 1.5f);
        (_pointerStill, _shooterWaited, _sinceHit) = (PeaStill, 0, 99);      // (it waits for the pointer to move)
        _peaShare = (Owed.For(PlantScene)?.Copper ?? 0) / Math.Max(1, ShootCrop!.Peas);
        _aimStale = true;
        _sensor.PointerMoved -= OnPeaPointer;
        _sensor.PointerMoved += OnPeaPointer;
        SyncShooter();
        SayField("pea_up");
    }

    void OnPeaPointer()
    {
        _aimStale = true;
        if (_sinceHit > 0.6) _pointerStill = 0;            // (not the knock it gave the pointer itself)
    }

    /// <summary>It only moves while it is to be seen.</summary>
    void SyncShooter()
    {
        if (_peaTick == null) return;
        var on = PlantStage == 3 && ShootCrop != null && _plot?.Show.Out == true && !_body.Asleep;
        if (!on) { _peaTick.Stop(); return; }
        _aimStale = true;
        if (_peaTick.IsStopped()) _peaTick.Start(Effects.Light ? 0.16 : 0.1);
    }

    bool MayShoot => Trip == Expedition.Home && !_body.Listening && !PointerGrabbed && !PointerStuck && !CordOut && _pointerStill < PeaStill
        && !_sensor.IsFullscreen(_sensor.GetForeground());

    void ShooterBeat(float dt)
    {
        if (_plot == null || ShootCrop is not { } spec || PlantStage != 3) { _peaTick?.Stop(); return; }
        dt *= Math.Max(0.1f, _body.PlantSpeed);
        _peaClock += dt;
        var look = (int)(_peaClock / 0.5f) % 2 == 0 ? Look.Rest : Look.Bob;
        if (_peaClock >= _blinkNext)
        {
            look = Look.Blink;
            if (_peaClock >= _blinkNext + 0.18f) _blinkNext = _peaClock + _peaDice.RandfRange(1.5f, 5);
        }
        if (_podRipe) { ShowShooter(ShooterPicture((ShooterUps * 2 + 1) * ShooterLooks + (int)look)); return; }

        _pointerStill += dt;
        _sinceHit += dt;
        _shooterWaited += dt;
        if (_aimStale)
        {
            _aimStale = false;
            var p = _body.Pointer();
            _aim = new Vector2(p.X, p.Y) - ShooterHead;
            if (_aim.LengthSquared() < 1) _aim = Vector2.Up;
        }
        if (_shotAt >= 0)
        {
            var before = _shotAt;
            _shotAt += dt;
            if (before < 0.3f && _shotAt >= 0.3f) ShootPea(spec);
            look = _shotAt < 0.3f ? Look.Puff : Look.Shoot;
            if (_shotAt >= 0.5f) _shotAt = --_burstLeft > 0 && _peasShot < spec.Peas ? 0.1f : -1;
            if (_shotAt < 0) _peaWait = _peaDice.RandfRange((float)spec.Every.Min, (float)spec.Every.Max);
        }
        else if (_peasShot >= spec.Peas || _shooterWaited > spec.Patience)
        {
            if (!_peas.Any(p => p.Busy)) { RipenPod(); return; }                      // (the last one is still in the air)
        }
        else if ((_peaWait -= dt) <= 0 && MayShoot) (_burstLeft, _shotAt) = (_peaDice.RandiRange(spec.Burst.Least, spec.Burst.Most), 0);
        ShowShooter(ShooterPicture(ShooterFacing(_aim) * ShooterLooks + (int)look));
    }

    void ShowShooter(Texture2D? picture)
    {
        if (_plot == null || picture == null || picture == _plot.Show.Plant) return;
        _plot.Show.Plant = picture;
        _plot.Redraw();
    }

    /// <summary>Which of its drawn directions fits: 0-6 to the right (-15 to 75 degrees up), 7-13 to the left, 14 straight up.</summary>
    static int ShooterFacing(Vector2 aim)
    {
        var up = Mathf.RadToDeg(Mathf.Atan2(-aim.Y, Math.Abs(aim.X)));
        return up > 82 ? ShooterUps * 2 : Math.Clamp(Mathf.RoundToInt((up + 15) / 15), 0, ShooterUps - 1) + (aim.X < 0 ? ShooterUps : 0);
    }

    void ShootPea(PlantData.ShootSpec spec)
    {
        if (_peas.FirstOrDefault(p => !p.Busy && p.Prepared) is not { } pea) return;      // (all in the air: this one stays in)
        var p = _body.Pointer();
        _aim = new Vector2(p.X, p.Y) - ShooterHead;
        // no lower than it can point its snout
        var up = Math.Max(Mathf.DegToRad(-15), Mathf.Atan2(-_aim.Y, Math.Abs(_aim.X)));
        var dir = new Vector2((_aim.X < 0 ? -1 : 1) * Mathf.Cos(up), -Mathf.Sin(up));
        var hit = false;
        if (!pea.Launch(ShooterHead + dir * MouthReach * BodySprite.ArtScale, dir, ScreensBounds(), () => (Vector2)_body.Pointer(), 14f * BodySprite.UiFactor,
            (at, way) => { hit = true; PeaLanded(at, way, spec); }, DartWindow.Ammo.Pea)) return;
        _peasShot++;
        _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, pea.GetWindowId()));
        if (_peaTeased || _peasShot != 5) return;
        // five shot and none has hit: she has noticed
        GetTree().CreateTimer(1.6 / Math.Max(0.1f, _body.PlantSpeed)).Timeout += () => { if (!hit && Shooting && _peasHit == 0) { _peaTeased = true; SayField("pea_miss"); } };
    }

    void PeaLanded(Vector2 at, Vector2 way, PlantData.ShootSpec spec)
    {
        if (!Shooting) return;                             // (it was cleared away while the pea flew: all is paid)
        _peasHit++;
        _sinceHit = 0;
        if (spec.Flick > 0 && StrayMayHit()) Flick(way, spec.Flick);
        if (Owed.For(PlantScene) is { } prize && _peaShare > 0 && prize.Copper >= _peaShare)
        {
            Owed.Promise(PlantScene, prize with { Copper = prize.Copper - _peaShare });      // (saved before it is paid: never twice)
            Pay(_peaShare, "pea", at);
        }
        if (_peasHit != 1) return;
        Face("pea_hit");
        SayField("pea_hit");
    }

    void RipenPod()
    {
        _podRipe = true;
        _peaClock = 0;
        _blinkNext = 1;
        SayField("pea_ripe");
        _fetchRipe!.Start(PlantData.Fetch / 2);
        Changed?.Invoke();
    }

    /// <summary>She picks the pod: the peas in it, and what no hit has shaken loose.</summary>
    Texture2D? PickPod(PlantData.ShootSpec spec)
    {
        if (!_podRipe || BodySprite.Part($"ingredient_{spec.Leaves[0]}_00.png") is not { } picture) return null;
        var name = HandOver(PlantScene) ?? CookingData.ById(spec.Leaves[0])?.Name ?? "peas";
        _fade!.Stop();
        _fetchRipe!.Stop();
        Practise(Skills.Scavenging, "harvest");
        LastPlant = "picked";
        EndShooting();
        SetPlantStage(4);
        _clearSoil!.Start(9 / Math.Max(0.1f, _body.PlantSpeed));
        SayPlant("pea_done", name, "dig_keep");
        Changed?.Invoke();
        return picture;
    }

    void EndShooting()
    {
        _sensor.PointerMoved -= OnPeaPointer;
        _peaTick?.Stop();
        _shotAt = -1;
        _podRipe = false;
    }

    string ShooterSummary() => ShootCrop is not { } spec || PlantStage != 3 ? ""
        : _podRipe ? "; its pod is ripe" : $"; {_peasShot} of {spec.Peas} peas shot, {_peasHit} hit{(MayShoot ? "" : _pointerStill >= PeaStill ? "; it waits for the pointer to move" : "; it holds its fire")}{(StrayMayHit() ? "" : "; its peas do not move the pointer (no mischief now)")}, {Drack.Words(Owed.For(PlantScene)?.Copper ?? 0)} still to come";

    /// <summary>Debug: full grown now.</summary>
    public string DebugPeaShooter()
    {
        if (ShootCrop == null && DebugSprout("pea_shooter") is var said && ShootCrop == null) return said;
        if (PlantStage == 0) WaterPlant();
        while (PlantStage is >= 0 and < 3) GrowOn();
        _grow!.Stop();
        return PlantStage == 3 ? $"it stands there{ShooterSummary()}" : "it is asleep already";
    }

    /// <summary>Debug: three peas now, whatever it is waiting for.</summary>
    public string DebugPeaBurst()
    {
        if (!Shooting || ShootCrop is not { } spec) return "no pea shooter that is full grown and has peas left: press the button above first";
        if (_peasShot >= spec.Peas) return "it has no peas left";
        if (_shotAt < 0) (_burstLeft, _shotAt) = (3, 0);
        return "it puffs up its cheeks";
    }

    /// <summary>Debug: out of peas, for the harvest.</summary>
    public string DebugPeaRipe()
    {
        var said = DebugPeaShooter();
        if (!Shooting) return said;
        RipenPod();
        return BeginTend() ? "its pod is ripe: off she goes" : "its pod is ripe; she comes when she can";
    }
}
