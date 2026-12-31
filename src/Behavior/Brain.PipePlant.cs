using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// The piranha plant (an event plant; plants.json "pipe"). A pipe pushes up out of the ground, and in it lives a plant with teeth: it comes up, chomps
/// at nothing and ducks down again. When she comes near it snaps at her, so she takes out one of the weapons she forged and bonks it on
/// the head every time it lunges (BodyController.Bonk.cs), a scene from there. Each bonk shakes coins out of the pipe; after the last it hangs over
/// the rim, and the rest of the Drack and what the pipe was hiding are hers. All of it is settled at the watering (Owed).
/// Comes up only once she has a weapon to hit it with.
/// </summary>
public partial class Brain
{
    const float PipeMouth = 23, LungeAhead = 20, LungeHigh = 51;       // art px (lily_piranha.py)
    const string PipeLent = "w_wood_hammer";             // for the debug button, if she has nothing of her own
    enum Pipe { In, Rise, Up, Sink, Lunge, Struck, Beaten }
    enum Snout { Rise1, Rise2, Rise3, Shut, Half, Open, Reach, Gape, Snap, Struck, Pressed, Beaten1, Beaten2 }      // the order of the pictures, a side

    Timer? _pipeTick;
    Pipe _pipe;
    float _pipeClock, _pipeWait;                         // seconds in this mood, and how long it stays in or up
    int _pipeSide = 1, _pipeSwing = -1, _pipeHit = -1;   // the way it looks; the swing it last answered, and the last one that landed
    bool _pipeFight;                                     // she has her weapon out
    Finds.Find? _pipeWeapon;

    /// <summary>How often she has hit it, by the one that stands there (or the last one).</summary>
    public int PipeBonks { get; private set; }
    /// <summary>How many of them the blade itself did, on its way through its head (the rest land at the end of the blow).</summary>
    public int PipeMet { get; private set; }
    /// <summary>How the last one went: "beaten" or "cut"; "" before any.</summary>
    public string LastPipe { get; private set; } = "";
    /// <summary>What it is doing, for the self-test and the debug window.</summary>
    public string PipeMood => PipeUp ? _pipe.ToString().ToLowerInvariant() : "";
    public Finds.Find? PipeWeapon => _pipeWeapon;

    PlantData.PipeSpec? PipeCrop => PlantStage >= 0 ? PlantData.Crops.FirstOrDefault(c => c.Id == Crop)?.Pipe : null;
    bool PipeUp => PipeCrop != null && PlantStage is 3 or 4;

    Owed.Prize PipePrize(PlantData.PipeSpec spec) => new(Roll(spec.Pays), Stock: new[] { spec.Hides[_rng.RandiRange(0, spec.Hides.Length - 1)] });

    /// <summary>What of her own she could hit it with.</summary>
    List<Finds.Find> PipeWeapons() => Finds.All.Where(f => f.Made && Collection.Count(f.Id) > 0 && !_body.IsShield(f.Id) && PipeBlows(f.Id).Blows.Length > 0).ToList();

    /// <summary>The attacks of a weapon that meet its head as it lunges, and how far from the pipe (art px) she stands for them.</summary>
    public (string[] Blows, float Distance) PipeBlows(string weapon)
    {
        var (blows, distance) = _body.WieldBlows(weapon, LungeHigh, 9, 36, 92);
        return (blows, distance + LungeAhead);
    }

    Vector2 PipeRim => PlantFoot - new Vector2(0, PipeMouth * BodySprite.ArtScale);
    Vector2 PipeHead => PlantFoot + new Vector2(_pipeSide * LungeAhead, -LungeHigh) * BodySprite.ArtScale;

    void BeginPipe()
    {
        if (_pipeTick == null)
        {
            AddChild(_pipeTick = new Timer());
            _pipeTick.Timeout += () => PipeBeat((float)_pipeTick.WaitTime);
        }
        (PipeBonks, PipeMet, _pipeFight) = (0, 0, false);
        PipeTurn(Pipe.In, 0.6f);
        SyncPipe();
        SayPlant("pipe_up");
    }

    void PipeTurn(Pipe mood, float wait = 0)
    {
        (_pipe, _pipeClock, _pipeWait) = (mood, 0, wait);
        ShowPipe();
    }

    /// <summary>It only moves while it is to be seen.</summary>
    void SyncPipe()
    {
        if (_pipeTick == null) return;
        if (!PipeUp || _plot?.Show.Out != true || _body.Asleep) { _pipeTick.Stop(); return; }
        var beat = _pipeFight ? 0.04 : Effects.Light ? 0.16 : 0.1;
        ShowPipe();                                        // (a new place, or a new stage, brought its own picture)
        if (_pipeTick.IsStopped() || _pipeTick.WaitTime != beat) _pipeTick.Start(beat);
    }

    void PipeBeat(float dt)
    {
        if (_plot == null || !PipeUp) { _pipeTick?.Stop(); return; }
        _pipeClock += dt * Math.Max(0.1f, _body.PlantSpeed);
        if (_pipe != Pipe.Beaten && _pipe != Pipe.Struck) _pipeSide = _body.CentreX < PlantFoot.X ? -1 : 1;
        if (PipeAnswers()) return;
        switch (_pipe)
        {
            case Pipe.In when _pipeClock > _pipeWait: PipeTurn(Pipe.Rise); break;
            case Pipe.Rise when _pipeClock > 0.3f: PipeTurn(Pipe.Up, _rng.RandfRange(2.5f, 5)); break;
            case Pipe.Up when !_pipeFight && _body.Bonking != "snapped" && _pipeClock > _pipeWait: PipeTurn(Pipe.Sink); break;
            case Pipe.Sink when _pipeClock > 0.3f: PipeTurn(Pipe.In, _rng.RandfRange(1.5f, 4)); break;
            case Pipe.Lunge when !_pipeFight && _pipeClock > 0.8f: PipeTurn(Pipe.Up, 3); break;
            case Pipe.Struck when _pipeClock > 0.45f:
                if (PlantStage == 4) PipeTurn(Pipe.Beaten); else PipeTurn(Pipe.In, 0.2f);
                break;
            default: ShowPipe(); break;
        }
    }

    /// <summary>She draws back for a blow, and it goes for her.</summary>
    bool PipeAnswers()
    {
        if (!_pipeFight || PlantStage != 3 || _body.WieldSwing.Length == 0 || _body.WieldSwingNo == _pipeSwing) return false;
        _pipeSwing = _body.WieldSwingNo;
        PipeTurn(Pipe.Lunge);
        return true;
    }

    void ShowPipe()
    {
        if (_plot?.Show.Plant == null || !PipeUp) return;
        var t = _pipeClock;
        Snout? look = _pipe switch
        {
            Pipe.In => null,
            Pipe.Rise => t < 0.1f ? Snout.Rise1 : t < 0.2f ? Snout.Rise2 : Snout.Rise3,
            Pipe.Sink => t < 0.1f ? Snout.Rise3 : t < 0.2f ? Snout.Rise2 : Snout.Rise1,
            Pipe.Up => (t % 1.7f) switch { < 0.8f => Snout.Shut, < 0.9f => Snout.Half, < 1.1f => Snout.Open, < 1.2f => Snout.Shut, < 1.4f => Snout.Open, < 1.5f => Snout.Half, _ => Snout.Shut },
            Pipe.Lunge when _pipeFight => t < 0.08f ? Snout.Reach : Snout.Gape,
            Pipe.Lunge => t < 0.08f ? Snout.Reach : t < 0.24f ? Snout.Gape : t < 0.6f ? Snout.Snap : Snout.Reach,
            Pipe.Struck => t < 0.18f ? Snout.Struck : Snout.Pressed,
            _ => (int)(t / 0.35f) % 2 == 0 ? Snout.Beaten1 : Snout.Beaten2,
        };
        var index = look is { } l ? 1 + (_pipeSide > 0 ? 13 : 0) + (int)l : 0;
        if (BodySprite.Part($"piranha_{index:00}.png") is not { } picture || picture == _plot.Show.Plant) return;
        _plot.Show.Plant = picture;
        _plot.Redraw();
    }

    bool BeginBonk(PlantData.PipeSpec spec)
    {
        if (_plot == null || _pipeTick == null) return false;
        var mine = PipeWeapons();
        if (mine.Count > 1) mine.RemoveAll(f => f.Id == _pipeWeapon?.Id);           // not the same one twice running
        var weapon = mine.Count > 0 ? mine[_rng.RandiRange(0, mine.Count - 1)] : Finds.ById(PipeLent);
        if (weapon == null || PipeBlows(weapon.Id) is not { Blows.Length: > 0 } way || BodySprite.FindPicture(weapon.Id) is not { } picture) return false;
        var swings = Enumerable.Range(0, spec.Bonks).Select(i => way.Blows[_rng.RandiRange(0, way.Blows.Length - 1)]).ToList();
        var asleep = _body.WieldAsleep(weapon.Id) is { } sleeping ? BodySprite.FindPicture(sleeping) : null;
        var art = BodySprite.ArtScale;
        MoodTick();
        var fight = new BodyController.WieldPlan(weapon.Id, picture, swings, 1.4, Asleep: asleep,
            Shown: () => SayPlant("pipe_draw", weapon.Name),
            Struck: _ => Bonk(false),                                                      // (a blow never misses: at the latest here it lands)
            Swept: (now, before) => { PipeAnswers(); if (_pipe == Pipe.Lunge && BladeMeets(now, before, PipeHead, 13 * art)) Bonk(true); });
        return _body.BonkPlant(new BodyController.BonkPlan(PlantFoot, () => PipeCrop != null && PlantStage == 3 && _plot?.Show.Out == true, way.Distance * art, moment =>
        {
            if (moment == "snap")
            {
                _pipeSide = _body.CentreX < PlantFoot.X ? -1 : 1;
                PipeTurn(Pipe.Lunge);
                SayPlant("pipe_snap", face: "pipe_snap");
                return;
            }
            _pipeWeapon = weapon;
            (_pipeFight, _pipeSwing, _pipeHit) = (true, _body.WieldSwingNo, _body.WieldSwingNo);
            _fetchRipe!.Stop();
            SyncPipe();
        }, fight, PipeEnded));
    }

    /// <summary>Has the blade come within <paramref name="radius"/> of a place on its way since the last frame?</summary>
    static bool BladeMeets(WeaponWindow.Blade now, WeaponWindow.Blade before, Vector2 at, float radius)
    {
        for (var i = 0; i <= 4; i++)
            if (Geometry2D.GetClosestPointToSegment(at, before.Fist.Lerp(now.Fist, i / 4f), before.Tip.Lerp(now.Tip, i / 4f)).DistanceTo(at) <= radius) return true;
        return false;
    }

    /// <summary>Right on the head, once a swing: a share of the coins comes out of the pipe, with the last bonk all that is left.</summary>
    void Bonk(bool met)
    {
        if (!_pipeFight || PlantStage != 3 || PipeCrop is not { } spec || _body.WieldSwingNo == _pipeHit) return;
        _pipeHit = _pipeSwing = _body.WieldSwingNo;
        PipeBonks++;
        if (met) PipeMet++;
        var last = PipeBonks >= spec.Bonks;
        if (Owed.For(PlantScene) is { Copper: > 0 } prize)
        {
            var share = last ? prize.Copper : Math.Max(1, prize.Copper / (spec.Bonks - PipeBonks + 2));
            Owed.Promise(PlantScene, prize with { Copper = prize.Copper - share });      // (saved before it is paid: never twice)
            Pay(share, "pipe", PipeRim);
        }
        if (last)
        {
            PlantStage = 4;
            _fade!.Stop();
            LastPlant = "picked";
            LastPipe = "beaten";
            SayPlant("pipe_beaten", face: "pipe_beaten");
            Changed?.Invoke();
        }
        else if (PipeBonks == 1) SayPlant("pipe_bonk");
        PipeTurn(Pipe.Struck);
    }

    /// <summary>It is over. Called away before she had her weapon out, it simply waits on; after that all of it is hers all the same.</summary>
    void PipeEnded(bool done)
    {
        var fought = _pipeFight;
        _pipeFight = false;
        if (!fought || !PipeUp) { SyncPlants(); return; }
        _fade!.Stop();
        PlantStage = 4;
        if (done && Owed.For(PlantScene)?.Stock.FirstOrDefault() is { } hidden)
        {
            Practise(Skills.Combat, "practice");
            Practise(Skills.Scavenging, "harvest");
            var name = HandOver(PlantScene) ?? "";
            SayPlant("pipe_done", name, "dig_keep");
            OutOfThePipe(BodySprite.Part($"ingredient_{hidden}_00.png"));
        }
        else
        {
            if (LastPipe != "beaten" || PipeBonks < PipeCrop!.Bonks) (LastPipe, LastPlant) = ("cut", "picked");
            if (_pipe != Pipe.Beaten && _pipe != Pipe.Struck) PipeTurn(Pipe.In, 99);          // it has had enough as well
            HandOverLate(PlantScene);
        }
        _clearSoil!.Start(6);
        SyncPlants();
        Changed?.Invoke();
    }

    /// <summary>What it was hiding hops out of the pipe and over to her.</summary>
    void OutOfThePipe(Texture2D? picture)
    {
        if (_plot is not { InUse: true } plot || picture == null || !plot.Show.Out) return;
        var scene = plot.Show;
        var from = PipeRim;
        var to = (Vector2)_body.HeadPoint + new Vector2(0, BodySprite.WindowSize.Y * 0.4f);
        (scene.Crop, scene.CropAt, scene.CropScale) = (picture, from, 0);
        var fly = CreateTween();
        fly.TweenMethod(Callable.From<float>(t =>
        {
            if (scene.Crop != picture) return;
            scene.CropAt = from.Lerp(to, t) - new Vector2(0, 90 * BodySprite.UiFactor * Mathf.Sin(t * Mathf.Pi));
            scene.CropScale = Math.Min(1, t * 4) * Math.Min(1, (1 - t) * 6);
            plot.Redraw();
        }), 0f, 1f, 0.8 / Math.Max(0.1f, _body.PlantSpeed));
        fly.TweenCallback(Callable.From(() => { if (scene.Crop == picture) { scene.Crop = null; plot.Redraw(); } }));
    }

    void EndPipe()
    {
        _pipeTick?.Stop();
        _pipeFight = false;
    }

    string PipeSummary() => PipeCrop is not { } spec || !PipeUp ? ""
        : $"; it is {PipeMood}, {PipeBonks} of {spec.Bonks} bonks{(_body.Bonking.Length > 0 ? $" ({_body.Bonking}{(_pipeFight ? $", with the {_pipeWeapon?.Name}" : "")})" : "")}, {Drack.Words(Owed.For(PlantScene)?.Copper ?? 0)} still in the pipe";

    /// <summary>Debug: full grown now; <paramref name="fight"/>: and off she goes.</summary>
    public string DebugPiranha(bool fight)
    {
        if (PipeCrop == null && DebugSprout("piranha") is var said && PipeCrop == null) return said;
        if (PlantStage == 0) WaterPlant();
        while (PlantStage is >= 0 and < 3) GrowOn();
        _grow!.Stop();
        if (PlantStage != 3) return "it has had its lesson already";
        if (!fight) return $"it stands there{PipeSummary()}";
        return BeginTend() ? "off she goes" : "it is ready, but she cannot right now (on the ground, on its screen, doing nothing else)";
    }
}
