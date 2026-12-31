using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// The dancing flower (an event plant; plants.json "groove"). It sways in its pot to a beat of its own, notes rising from it, and waits for company. She
/// dances beside it, or plays for it on an instrument she forged (BodyController.Dance.cs), verse by verse; every verse it lets go
/// of an even share of the Drack settled at the watering (Owed). Called away she comes back for the verses that are left. After the last it
/// bows, and is danced out.
/// </summary>
public partial class Brain
{
    const float GrooveHead = 54;                         // its face above the ground, art px (lily_dancing_flower.py)
    const float NoteLife = 1.5f;
    /// <summary>With an instrument of her own, how often she plays instead of dancing.</summary>
    public float GroovePlayChance { get; set; } = 0.5f;

    sealed class FlowerNote { public required Texture2D Picture; public Vector2 From; public float Age, Sway; }

    Timer? _grooveTick;
    readonly List<FlowerNote> _flowerNotes = new();
    float _grooveClock, _bowAt = -1;
    int _grooveLast = -1, _grooveSwing = -1;
    string? _grooveForce;                                // debug: "dance" or "play"
    Finds.Find? _grooveOn;

    /// <summary>Verses done by the one that stands there (or the last one).</summary>
    public int GrooveVerses { get; private set; }
    /// <summary>What she played for it; null = she danced.</summary>
    public Finds.Find? GrooveInstrument => _grooveOn;

    PlantData.GrooveSpec? GrooveCrop => PlantStage >= 0 ? PlantData.Crops.FirstOrDefault(c => c.Id == Crop)?.Groove : null;

    Owed.Prize GroovePrize(PlantData.GrooveSpec spec) => new(Roll(spec.Pays));

    List<Finds.Find> Instruments() => Finds.All.Where(f => f.Made && Collection.Count(f.Id) > 0 && _body.WieldClass(f.Id) == "play").ToList();

    void BeginGroove()
    {
        if (_grooveTick == null)
        {
            AddChild(_grooveTick = new Timer());
            _grooveTick.Timeout += () => GrooveBeat((float)_grooveTick.WaitTime);
        }
        (GrooveVerses, _grooveClock, _bowAt, _grooveLast, _grooveOn) = (0, 0, -1, -1, null);
        _flowerNotes.Clear();
        SyncGroove();
        SayPlant("groove_up");
    }

    /// <summary>It only moves while it is to be seen.</summary>
    void SyncGroove()
    {
        if (_grooveTick == null) return;
        if (GrooveCrop == null || PlantStage is not (3 or 4) || _plot?.Show.Out != true || _body.Asleep) { _grooveTick.Stop(); return; }
        var beat = _body.Dancing.Length > 0 ? 0.05 : Effects.Light ? 0.16 : 0.1;
        if (_grooveTick.IsStopped() || _grooveTick.WaitTime != beat) _grooveTick.Start(beat);
    }

    void GrooveBeat(float dt)
    {
        if (_plot == null || GrooveCrop == null || PlantStage is not (3 or 4)) { _grooveTick?.Stop(); return; }
        dt *= Math.Max(0.1f, _body.PlantSpeed);
        _grooveClock += dt;
        if (_body.Dancing == "play" && _body.WieldSwing.Length > 0 && _body.WieldSwingNo != _grooveSwing)
        {
            if (_grooveSwing >= 0) VerseDone();                            // (the next piece begins: the one before it is through)
            _grooveSwing = _body.WieldSwingNo;
        }
        int pose;
        if (_bowAt >= 0)
        {
            _bowAt += dt;
            pose = _bowAt is < 0.2f or (> 1.2f and < 1.4f) ? 16 : _bowAt < 1.2f ? 17 : _bowAt < 1.6f ? 0 : -1;
        }
        else if (_body.DanceStep is >= 0 and var hers) pose = hers;         // in step with her
        else
        {
            pose = (int)(_grooveClock * 10) % 16;
            if ((int)(_grooveClock * 10) / 16 % 3 != 2) pose %= 8;          // its leaves go up now and then
        }
        var picture = pose < 0 ? PlantPicture(4) : BodySprite.Part($"groove_{pose:00}.png");
        if (_bowAt < 0 && pose % 4 == 2 && pose != _grooveLast && (_body.Dancing.Length > 0 || pose % 8 == 2)) LetNoteGo();
        _grooveLast = pose;
        if (picture != null) _plot.Show.Plant = picture;
        MoveNotes(dt);
        _plot.Redraw();
        if (pose < 0 && _flowerNotes.Count == 0) _grooveTick!.Stop();       // danced out: nothing moves any more
    }

    void LetNoteGo()
    {
        if (_flowerNotes.Count >= Math.Max(1, Effects.Few(5)) || BodySprite.Part($"groove_note_{_rng.RandiRange(0, 3):00}.png") is not { } picture) return;
        var side = _rng.Randf() < 0.5f ? -1 : 1;
        _flowerNotes.Add(new FlowerNote { Picture = picture, From = PlantFoot + new Vector2(side * _rng.RandfRange(16, 24), -GrooveHead - 10) * BodySprite.ArtScale, Sway = _rng.RandfRange(0, 6) });
    }

    void MoveNotes(float dt)
    {
        var shown = _plot!.Show.Notes;
        shown.Clear();
        _flowerNotes.RemoveAll(n => (n.Age += dt) >= NoteLife);
        foreach (var n in _flowerNotes)
            shown.Add((n.Picture, n.From + new Vector2(3 * Mathf.Sin(n.Age * 5 + n.Sway), -26 * n.Age / NoteLife) * BodySprite.ArtScale, Math.Min(1, (NoteLife - n.Age) * 3)));
    }

    bool BeginDance(PlantData.GrooveSpec spec)
    {
        if (_plot == null || _grooveTick == null) return false;
        var left = Math.Max(1, spec.Verses - GrooveVerses);
        var mine = Instruments();
        if (_grooveForce == "play" && mine.Count == 0 && Finds.ById("w_ocarina") is { } lent) mine.Add(lent);
        Finds.Find? on = null;
        BodyController.WieldPlan? play = null;
        if (mine.Count > 0 && (_grooveForce == "play" || _grooveForce == null && _rng.Randf() < GroovePlayChance))
        {
            on = mine[_rng.RandiRange(0, mine.Count - 1)];
            // (no storm over a flower that is having a good time)
            var tunes = _body.WieldAttacks(on.Id).Where(a => a != "storm").ToArray();
            if (tunes.Length > 0 && BodySprite.FindPicture(on.Id) is { } picture)
                play = new BodyController.WieldPlan(on.Id, picture, Enumerable.Range(0, left).Select(i => tunes[i % tunes.Length]).ToList(), 0.8);
            else on = null;
        }
        MoodTick();
        if (!_body.DanceBy(new BodyController.DancePlan(PlantFoot, () => GrooveCrop != null && PlantStage == 3 && _plot?.Show.Out == true, left, moment =>
        {
            if (moment == "start")
            {
                (_grooveOn, _grooveSwing) = (on, -1);
                SyncGroove();
                SayPlant(on == null ? "groove_dance" : "groove_play", on?.Name ?? "");
            }
            else if (moment == "verse") VerseDone();
        }, play, DanceEnded))) return false;
        _grooveForce = null;
        return true;
    }

    /// <summary>One verse is through: its share of the Drack jumps off the flower. With the last one it takes its bow.</summary>
    void VerseDone()
    {
        if (GrooveCrop is not { } spec || PlantStage != 3 || GrooveVerses >= spec.Verses) return;
        var left = spec.Verses - GrooveVerses++;
        if (Owed.For(PlantScene) is { Copper: > 0 } prize)
        {
            var share = left <= 1 ? prize.Copper : prize.Copper / left;
            Owed.Promise(PlantScene, prize with { Copper = prize.Copper - share });      // (saved before it is paid: never twice)
            Pay(share, "groove", PlantFoot - new Vector2(0, GrooveHead * BodySprite.ArtScale));
        }
        if (left > 1) return;
        HandOver(PlantScene);
        PlantStage = 4;
        _bowAt = 0;
        _fade!.Stop();
        LastPlant = "picked";
        Practise(Skills.Scavenging, "harvest");
        SayPlant("groove_done", face: "groove_done");
        Changed?.Invoke();
    }

    void DanceEnded(bool done)
    {
        if (done && _body.Dancing.Length == 0 && _grooveOn != null) while (PlantStage == 3 && GrooveCrop is { } spec && GrooveVerses < spec.Verses) VerseDone();      // (the last piece has no next one)
        if (PlantStage == 4 && GrooveCrop != null) _clearSoil!.Start(6);
        SyncPlants();
        Changed?.Invoke();
    }

    void EndGroove()
    {
        _grooveTick?.Stop();
        _flowerNotes.Clear();
        _plot?.Show.Notes.Clear();
    }

    string GrooveSummary() => GrooveCrop is not { } spec || PlantStage < 3 ? ""
        : $"; {GrooveVerses} of {spec.Verses} verses{(_body.Dancing.Length > 0 ? $" ({_body.Dancing}{(_grooveOn != null ? $", on the {_grooveOn.Name}" : "")})" : "")}, {Drack.Words(Owed.For(PlantScene)?.Copper ?? 0)} to come";

    /// <summary>Debug: full grown now; <paramref name="how"/> "dance" or "play" = and off she goes, "" = it is only let stand there.</summary>
    public string DebugGroove(string how)
    {
        if (GrooveCrop == null && DebugSprout("dancing_flower") is var said && GrooveCrop == null) return said;
        if (PlantStage == 0) WaterPlant();
        while (PlantStage is >= 0 and < 3) GrowOn();
        _grow!.Stop();
        if (PlantStage != 3) return "it is danced out already";
        if (how.Length == 0) return $"it sways{GrooveSummary()}";
        _grooveForce = how;
        return BeginTend() ? "off she goes" : "it is ready, but she cannot right now (on the ground, on its screen, doing nothing else)";
    }
}
