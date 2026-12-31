using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// The sleepy poppies (an event plant; plants.json "doze"). They breathe slowly and let a golden dust go. She smells them, sways, and naps
/// beside them (BodyController.Doze.cs) with a dream over her head; when she wakes by herself her blanket is full of coins, settled at the
/// watering (Owed). Woken early she gets nothing yet: they wait, and she comes back to sleep the rest. Then only their seed heads are left.
/// </summary>
public partial class Brain
{
    const float DustLife = 3.2f, DreamSeconds = 7f, DreamFade = 0.6f;

    sealed class Dust { public required Texture2D Picture; public Vector2 From; public float Age, Sway, Pull; }

    Timer? _poppyTick;
    readonly List<Dust> _dust = new();
    float _poppyClock, _dustWait, _dreamAt = -1;
    Texture2D? _dreamOf;

    /// <summary>What she dreams of right now (a find's id); "" = nothing.</summary>
    public string Dream { get; private set; } = "";

    PlantData.DozeSpec? DozeCrop => PlantStage >= 0 ? PlantData.Crops.FirstOrDefault(c => c.Id == Crop)?.Doze : null;

    Owed.Prize DozePrize(PlantData.DozeSpec spec) => new(Roll(spec.Pays));

    void BeginPoppies()
    {
        if (_poppyTick == null)
        {
            AddChild(_poppyTick = new Timer());
            _poppyTick.Timeout += () => PoppyBeat((float)_poppyTick.WaitTime);
        }
        (_poppyClock, _dustWait) = (0, 1);
        ClearDream();
        _dust.Clear();
        if (_plot != null) (_plot.Show.NotesWide, _plot.Show.NotesHigh) = (100, 112);      // (as far as the dream over her head)
        SyncPoppies();
        SayPlant("poppy_up");
    }

    /// <summary>They only move while they are to be seen.</summary>
    void SyncPoppies()
    {
        if (_poppyTick == null) return;
        if (DozeCrop == null || PlantStage != 3 || _plot?.Show.Out != true || _body.Asleep) { _poppyTick.Stop(); return; }
        if (_poppyTick.IsStopped()) _poppyTick.Start(Effects.Light ? 0.16 : 0.1);
    }

    void PoppyBeat(float dt)
    {
        if (_plot == null || DozeCrop == null || PlantStage != 3) { _poppyTick?.Stop(); return; }
        dt *= Math.Max(0.1f, _body.PlantSpeed);
        _poppyClock += dt;
        if (BodySprite.Part($"drowse_{(int)(_poppyClock * 1.8f) % 8:00}.png") is { } picture) _plot.Show.Plant = picture;
        var shown = _plot.Show.Notes;
        shown.Clear();
        MoveDust(dt, shown);
        if (_body.Dozing == "sleep" && _body.NapAsleep) DreamOn(dt, shown);
        else if (_dreamAt >= 0) ClearDream();
        _plot.Redraw();
    }

    /// <summary>It rises and sinks again; with her near it drifts over to her nose.</summary>
    void MoveDust(float dt, List<(Texture2D Picture, Vector2 At, float Alpha)> shown)
    {
        var art = BodySprite.ArtScale;
        var near = _body.Dozing is "sniff" or "sway";
        if ((_dustWait -= dt) <= 0 && _dust.Count < Math.Max(2, Effects.Few(near ? 16 : 7)) && BodySprite.Part($"drowse_dust_{_rng.RandiRange(0, 2):00}.png") is { } picture)
        {
            _dustWait = near ? 0.12f : _rng.RandfRange(0.3f, 0.7f);
            var head = _rng.RandiRange(0, 2);                                // (lily_poppies.py, FLOWERS)
            var from = new[] { new Vector2(-20, -37), new Vector2(19, -32), new Vector2(1, -50) }[head];
            _dust.Add(new Dust { Picture = picture, From = PlantFoot + (from + new Vector2(_rng.RandfRange(-6, 6), 0)) * art, Sway = _rng.RandfRange(0, 6), Pull = near ? 1 : 0 });
        }
        _dust.RemoveAll(d => (d.Age += dt) >= DustLife);
        foreach (var d in _dust)
        {
            var t = d.Age / DustLife;
            var at = d.From + new Vector2(4 * Mathf.Sin(d.Age * 2.2f + d.Sway) + 7 * Mathf.Sin(d.Sway) * t, -22 * Mathf.Sin(t * 2.4f)) * art;
            if (d.Pull > 0) at = at.Lerp(new Vector2(_body.CentreX, PlantFoot.Y - 78 * art), t * t);
            shown.Add((d.Picture, at, Math.Min(1, Math.Min(t * 6, (1 - t) * 3))));
        }
    }

    /// <summary>A cloud over her head, each dream another thing she would like to find.</summary>
    void DreamOn(float dt, List<(Texture2D Picture, Vector2 At, float Alpha)> shown)
    {
        _dreamAt += dt + (_dreamAt < 0 ? 1 : 0);
        if (_dreamAt >= DreamSeconds) { _dreamAt = 0; (_dreamOf, Dream) = (null, ""); }
        if (_dreamOf == null) (_dreamOf, Dream) = PickDream();
        if (_dreamOf == null || BodySprite.Part("drowse_dream_00.png") is not { } cloud) return;
        var art = BodySprite.ArtScale;
        var alpha = Math.Clamp(Math.Min(_dreamAt, DreamSeconds - _dreamAt) / DreamFade, 0, 1);
        Vector2 Over(float x, float up) => new(_body.CentreX + x * art, PlantFoot.Y - (up + Mathf.Sin(_poppyClock * 1.1f)) * art);
        if (BodySprite.Part("drowse_dream_02.png") is { } small) shown.Add((small, Over(-17, 50), Math.Min(1, alpha * 2)));
        if (BodySprite.Part("drowse_dream_01.png") is { } big) shown.Add((big, Over(-15, 62), Math.Min(1, alpha * 1.4f)));
        shown.Add((cloud, Over(-4, 90), alpha));
        shown.Add((_dreamOf, Over(-4, 90), alpha));
    }

    /// <summary>What she saves up for, now and then; else anything nice small enough for the cloud.</summary>
    (Texture2D? Picture, string Id) PickDream()
    {
        static bool Fits(Texture2D? p) => p != null && p.GetWidth() <= 28 && p.GetHeight() <= 22;
        var saved = Collection.Saved.Where(id => Fits(BodySprite.FindPicture(id))).ToList();
        var pool = saved.Count > 0 && _rng.Randf() < 0.5f ? saved
            : Finds.All.Where(f => !f.Made && f.Category is "gem" or "treasure" or "plush" or "keepsake" && Fits(BodySprite.FindPicture(f.Id))).Select(f => f.Id).ToList();
        if (pool.Count == 0) return (null, "");
        var pick = pool[_rng.RandiRange(0, pool.Count - 1)];
        return (BodySprite.FindPicture(pick), pick);
    }

    void ClearDream() => (_dreamAt, _dreamOf, Dream) = (-1, null, "");

    bool BeginDoze(PlantData.DozeSpec spec)
    {
        if (_plot == null || _poppyTick == null) return false;
        MoodTick();
        return _body.DozeBy(new BodyController.DozePlan(PlantFoot, () => DozeCrop != null && PlantStage == 3 && _plot?.Show.Out == true,
            _rng.RandfRange(spec.Seconds.Least, spec.Seconds.Most), moment =>
            {
                if (moment == "sleep") return;                               // (nobody talks in her sleep)
                SayPlant("poppy_" + moment, face: "poppy_" + moment);
            }, DozeEnded));
    }

    /// <summary>A nap has ended by itself. True = it was the poppies': the coins and the words are theirs, not an ordinary nap's.</summary>
    bool PoppiesWoke()
    {
        if (_body.Dozing != "sleep" || DozeCrop == null || PlantStage != 3) return false;
        _napCoinsSure = false;
        LastNapMoment = "poppies";
        ClearDream();
        var copper = Owed.For(PlantScene)?.Copper ?? 0;
        var at = _body.BlanketTop;
        Owed.Settle(PlantScene);                                             // (written off first: never paid twice)
        Pay(copper, "poppies", at);
        Practise(Skills.Scavenging, "harvest");
        LastPlant = "picked";
        EndPoppies();
        _fade!.Stop();
        SetPlantStage(4);
        _clearSoil!.Start(10);
        GetTree().CreateTimer(NapWakeDelay * (Pace > 0 ? Pace : 1)).Timeout += () =>
        {
            if (_body.Napping || _body.Listening || _body.Asleep || _body.State == BodyController.BodyState.Carried) return;
            SayPlant("poppy_wake", face: "poppy_wake");
        };
        Changed?.Invoke();
        return true;
    }

    void DozeEnded(bool done)
    {
        ClearDream();
        SyncPlants();
        Changed?.Invoke();
    }

    void EndPoppies()
    {
        _poppyTick?.Stop();
        _dust.Clear();
        ClearDream();
        if (_plot == null) return;
        _plot.Show.Notes.Clear();
        (_plot.Show.NotesWide, _plot.Show.NotesHigh) = (34, 100);
    }

    string DozeSummary() => DozeCrop == null || PlantStage < 3 ? ""
        : $"; {(_body.Dozing.Length > 0 ? _body.Dozing : "waiting")}{(Dream.Length > 0 ? $", dreaming of {Finds.ById(Dream)?.Name}" : "")}, {Drack.Words(Owed.For(PlantScene)?.Copper ?? 0)} to come";

    /// <summary>Debug: in full bloom now, and off she goes (unless <paramref name="go"/> is false).</summary>
    public string DebugPoppies(bool go)
    {
        if (DozeCrop == null && DebugSprout("poppies") is var said && DozeCrop == null) return said;
        if (PlantStage == 0) WaterPlant();
        while (PlantStage is >= 0 and < 3) GrowOn();
        _grow!.Stop();
        if (PlantStage != 3) return "they are over already";
        if (!go) return $"they breathe{DozeSummary()}";
        return BeginTend() ? "off she goes" : "they are ready, but she cannot right now (on the ground, on their screen, doing nothing else)";
    }
}
