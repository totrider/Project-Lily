using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// The tiberium event (plants.json: the crops with a "field"; the story: Design/event-plants.md). The mound she has watered opens
/// into a pod, its roots spread and new pods come up where the taskbar is free, or it turns out to be a blossom tree whose spores
/// start them. At a set size it stops and waits. She breaks the pods from the outside in, the user's clicks shatter them too, and
/// each one gives its share of the Drack promised at the watering; the crystal, if there is one, comes with the last. The field
/// belongs to this file, FieldWindow only shows it.
/// </summary>
public partial class Brain
{
    FieldWindow? _field;
    int _fieldStep, _fieldEarned, _podsBroken;
    readonly Queue<(int Shape, float X)> _toCome = new();       // art px from the middle
    bool _clickThanked;
    bool _sown;                                                 // a meteor's: the others come from spores it flings out, not from its roots

    // where the others come up when there is room: shape, art px from the middle, in the order they appear
    static readonly (int, float)[] FieldPlan = { (3, 36), (1, -50), (2, 76), (4, -84), (5, 112) };
    static readonly (int, float)[] TreePlan = { (3, -46), (1, 52), (2, -80), (3, 88), (5, 122), (4, -114) };

    public FieldWindow? Field => _field;
    PlantData.FieldSpec? FieldCrop => PlantStage >= 0 ? PlantData.Crops.FirstOrDefault(c => c.Id == Crop)?.Field : null;
    /// <summary>The pods still standing.</summary>
    public IEnumerable<FieldWindow.Pod> Standing => _field?.Pods.Where(p => !p.Cut && !p.Gone && p.Step >= 0) ?? Enumerable.Empty<FieldWindow.Pod>();
    bool FieldUp => _field is { InUse: true, Leaving: false } && FieldCrop != null && PlantStage > 0;
    /// <summary>Something of what is in the ground shows and is free to be seen to.</summary>
    bool PatchOut => FieldUp ? Standing.Any(p => p.Out) : _plot?.Show.Out == true;

    /// <summary>Gives the garden its field window (before <see cref="StartPlants"/>). Without one the tiberium crops never come up.</summary>
    public void UseField(FieldWindow field)
    {
        _field = field;
        field.Clicked += OnPodClicked;
        field.Revealed += () => { if (_plot != null && FieldUp) { _plot.Show.Plant = null; _plot.Redraw(); } };     // the mound is the field's now
    }

    Owed.Prize FieldPrize(PlantData.FieldSpec spec) => new(Roll(spec.Pays),
        _rng.Randf() < spec.CrystalChance && Finds.ById(spec.Crystal) != null ? new[] { spec.Crystal } : null);

    void BeginField(PlantData.FieldSpec spec, bool sown = false)
    {
        if (_field == null) return;
        PlantStage = 1;
        _sown = sown;
        (_fieldStep, _fieldEarned, _podsBroken, _clickThanked) = (0, 0, 0, false);
        _toCome.Clear();
        foreach (var pod in (spec.Tree ? TreePlan : FieldPlan).Take(spec.Pods)) _toCome.Enqueue(pod);
        _field.Speed = _body.PlantSpeed;
        _field.Begin(spec.Kind, PlantFoot, _body.TaskbarDepth(PlantFoot));
        _field.Add(0, PlantFoot.X, 0);
        _field.Refresh();
        RaisePlot();
        if (!sown) NextFieldStep(spec);                          // (that one starts to grow when its stone breaks open: OpenField)
    }

    /// <summary>The stone a meteor's field came in has broken open: spores fly out of it, and from now on it all grows.</summary>
    void OpenField(PlantData.FieldSpec spec, Vector2 mouth)
    {
        if (_field == null || !_sown || PlantStage != 1 || _fieldStep > 0) return;
        FlingSpores(mouth, 3);
        NextFieldStep(spec);
    }

    void FlingSpores(Vector2 mouth, int count)
    {
        var places = new List<float>();
        while (places.Count < count && _toCome.Count > 0) if (Sprung(-1) is { } x) places.Add(x);
        _field!.Spew(mouth, places);
        SyncField();
    }

    void NextFieldStep(PlantData.FieldSpec spec) => _grow!.Start(spec.Step / Math.Max(0.1f, _body.PlantSpeed));

    /// <summary>One step of growth for everything that stands, and now and then something new.</summary>
    void GrowField(PlantData.FieldSpec spec)
    {
        if (_field == null || PlantStage != 1) return;
        _fieldStep++;
        var heart = _field.Pods[0];
        foreach (var pod in _field.Pods.Where(p => !p.IsTree && p.Step < FieldArt.Full)) pod.Step++;
        if (spec.Tree)
        {
            if (!heart.IsTree && heart.Step >= 2)
            {
                heart.Step = 0;                               // no pod after all: earth heaves, and a tree comes up through it
                _field.MakeTree(heart);
                SayField("tib_tree");
            }
            else if (heart.IsTree && heart.Rise < 1) heart.Rise = Math.Min(1, heart.Rise + 0.25f);
            else if (heart.IsTree && _fieldStep % 4 == 0 && _toCome.Count > 0) _field.Puff(new[] { Sprung(-1), Sprung(-1) }.OfType<float>().ToList());
        }
        else if (_sown)
        {
            // a second handful a little later, out of the heart of it
            if (_fieldStep == 2 && _toCome.Count > 0) { FlingSpores(PlantFoot - new Vector2(0, 24 * BodySprite.ArtScale), _toCome.Count); SayField("tib_spread"); }
        }
        else if (_fieldStep >= 5 && _fieldStep % 5 == 0 && _toCome.Count > 0)
        {
            Sprung(0);
            if (_fieldStep == 5) SayField("tib_spread");
        }
        SyncField();
        if (_toCome.Count > 0 || !_field.Pods.All(p => p.Grown)) { NextFieldStep(spec); return; }
        PlantStage = 3;
        _field.Clickable = true;
        _takenFor = 0;
        SayField("tib_ripe");
        _fetchRipe!.Start(PlantData.Fetch / 2);
        Changed?.Invoke();
    }

    /// <summary>The next pod comes up as near to its planned place as the taskbar allows. Its place (desktop x), or null if there is none.</summary>
    float? Sprung(int step)
    {
        if (_field == null || !_toCome.TryDequeue(out var next)) return null;
        if (RoomFor(next.Shape, next.X) is not { } x) return null;
        _field.Add(next.Shape, x, step);
        return x;
    }

    float? RoomFor(int shape, float wanted)
    {
        var art = BodySprite.ArtScale;
        var half = FieldArt.Shapes[shape].Half;
        const float reach = 124;                              // art px: as far as the field window goes
        for (var off = 0; off < 250; off += 4)
            foreach (var at in new[] { wanted + off, wanted - off })
            {
                if (Math.Abs(at) > reach) continue;
                var x = PlantFoot.X + at * art;
                if (_field!.Pods.Any(p => !p.Gone && Math.Abs(p.X - x) < (p.Half + half + 3) * art)) continue;
                if (_body.FieldSpotClear(new Vector2(x, PlantFoot.Y), PodWidth(half), PlantFoot)) return x;
            }
        return null;
    }

    static int PodWidth(int half) => Mathf.RoundToInt((half * 2 + 6) * BodySprite.ArtScale);

    void SayField(string moment)
    {
        if (!_body.Asleep && Trip == Expedition.Home && !_body.Napping) SayPlant(moment);
    }

    /// <summary>Which pods show: the ones nothing has come over.</summary>
    void SyncField()
    {
        if (_field is not { InUse: true }) return;
        foreach (var pod in _field.Pods)
            pod.Out = !_body.Asleep && _body.PlantSpotClear(new Vector2(pod.X, PlantFoot.Y), PodWidth(pod.Half));
        _field.Refresh();
    }

    /// <summary>
    /// The field is hers to finish, whatever comes over it: a pod whose place stays taken goes (its share is with the others), and
    /// when nothing of the field can show, it comes up in another place.
    /// </summary>
    void KeepField()
    {
        if (_field == null || _body.Planting || Trip != Expedition.Home || _body.Asleep) return;
        SyncField();
        var pods = Standing.ToList();
        foreach (var pod in pods) pod.Taken = pod.Out ? 0 : pod.Taken + PlantData.Fetch;
        if (pods.Any(p => p.Out))
        {
            foreach (var pod in pods.Where(p => p.Taken >= PlantData.Move)) pod.Gone = true;
            _field.Refresh();
            return;
        }
        if (pods.Any(p => p.Taken < PlantData.Move) || _body.PlantSpot(PatchWidth, _rng.Randf) is not { } foot) return;
        var moved = foot.X - PlantFoot.X;
        PlantFoot = foot;
        foreach (var pod in pods) (pod.X, pod.Taken) = (pod.X + moved, 0);
        foreach (var pod in _field.Pods.Where(p => p.Cut)) pod.Gone = true;
        foreach (var pod in pods.Where(p => !_body.FieldSpotClear(new Vector2(p.X, foot.Y), PodWidth(p.Half), foot)).ToList())
            pod.Gone = pods.Count(p => !p.Gone) > 1;
        _field.Move(foot, _body.TaskbarDepth(foot));
        SyncField();
        RaisePlot();
    }

    // ---- the harvest ---------------------------------------------------------------------------

    /// <summary>From the outside in, beginning at the end nearer to her; the heart of the field last.</summary>
    FieldWindow.Pod? NextPod()
    {
        var pods = Standing.Where(p => p.Grown && p.Out).ToList();
        if (pods.Count == 0) return null;
        var heart = _field!.Pods[0];
        var others = pods.Where(p => p != heart).OrderBy(p => p.X).ToList();
        if (others.Count == 0) return heart;
        return Math.Abs(others[0].X - _body.CentreX) <= Math.Abs(others[^1].X - _body.CentreX) ? others[0] : others[^1];
    }

    bool BeginChop()
    {
        FieldWindow.Pod? at = null;
        MoodTick();
        if (!_body.ChopField(new BodyController.ChopPlan(
            () =>
            {
                at = PlantStage == 3 ? NextPod() : null;
                if (at is not { } pod) return null;
                return new BodyController.ChopTarget(pod.X, pod.Half * BodySprite.ArtScale, pod.IsTree ? 5 : pod.Half > 13 ? 3 : 2,
                    pod == _field!.Pods[0] ? _body.CentreX < pod.X : pod.X < PlantFoot.X, () => PlantStage == 3 && !pod.Cut && !pod.Gone);
            },
            breaks => { if (at is { } pod) { if (breaks) BreakPod(pod, true); else _field!.Chip(pod, false); } },
            done => { SyncPlants(); if (done) Changed?.Invoke(); }))) return false;
        SayPlant("tib_chop");
        return true;
    }

    void OnPodClicked(FieldWindow.Pod pod)
    {
        if (PlantStage != 3) return;
        BreakPod(pod, false);
        if (PlantStage != 3 || _clickThanked) return;
        _clickThanked = true;
        SayField("tib_click");
    }

    /// <summary>A pod breaks and gives its share; with the last one comes whatever else was promised.</summary>
    void BreakPod(FieldWindow.Pod pod, bool byHer)
    {
        if (_field == null || PlantStage != 3 || pod.Cut || pod.Gone) return;
        var left = Standing.Count();
        pod.Cut = true;
        _podsBroken++;
        _field.Chip(pod, true);
        _field.Refresh();
        if (Owed.For(PlantScene) is { } prize)
        {
            var share = left <= 1 ? prize.Copper : prize.Copper / left;
            Owed.Promise(PlantScene, prize with { Copper = prize.Copper - share });      // (saved before it is paid: never twice)
            _fieldEarned += share;
            Pay(share, "tiberium", new Vector2(pod.X, PlantFoot.Y - 20 * BodySprite.ArtScale));
        }
        if (left <= 1) FinishField(pod, byHer);
    }

    void FinishField(FieldWindow.Pod pod, bool byHer)
    {
        var crystal = Owed.For(PlantScene)?.Finds.FirstOrDefault();
        var name = HandOver(PlantScene) ?? "";
        _field!.Clickable = false;
        PlantStage = 4;
        _fetchRipe!.Stop();
        Practise(Skills.Scavenging, "harvest");
        LastPlant = "picked";
        _clearSoil!.Start(6 / Math.Max(0.1f, _body.PlantSpeed));
        if (crystal != null && byHer && BodySprite.FindPicture(crystal) is { } picture) FlyToPouch(picture, new Vector2(pod.X, PlantFoot.Y - 24 * BodySprite.ArtScale));
        if (_body.Asleep) return;
        SayPlant(crystal != null ? "tib_crystal" : "tib_done", crystal != null ? name : Drack.Words(_fieldEarned), crystal != null ? "dig_keep" : "");
    }

    /// <summary>The crystal springs out of the last pod, hangs in the air for a moment and goes into her pouch.</summary>
    void FlyToPouch(Texture2D picture, Vector2 from)
    {
        if (_plot is not { InUse: true } plot) return;
        var art = BodySprite.ArtScale;
        var speed = Math.Max(0.1f, _body.PlantSpeed);
        var up = from - new Vector2(0, 34 * art);
        (plot.Show.Crop, plot.Show.CropAt, plot.Show.CropScale) = (picture, from, 1);
        var fly = CreateTween();
        void Step(float seconds, Action<float> to) => fly.TweenMethod(Callable.From<float>(f => { if (plot.Show.Crop == picture) { to(f); plot.Redraw(); } }), 0f, 1f, seconds / speed);
        Step(0.35f, f => plot.Show.CropAt = from.Lerp(up, Mathf.Sin(f * Mathf.Pi / 2)));
        Step(1.1f, f => plot.Show.CropAt = up + new Vector2(0, 2 * art * Mathf.Sin(f * Mathf.Tau)));
        Step(0.4f, f =>
        {
            plot.Show.CropAt = up.Lerp((Vector2)_body.WindowPosition + new Vector2(BodySprite.WindowSize.X / 2f, BodySprite.FeetY - 38 * art), f);
            plot.Show.CropScale = 1 - 0.7f * f;
        });
        fly.TweenCallback(Callable.From(() => { if (plot.Show.Crop == picture) { plot.Show.Crop = null; plot.Redraw(); } }));
    }

    void RaiseField()
    {
        if (_field is not { InUse: true }) return;
        _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, _field.GetWindowId()));
        _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, _field.RootsId));
    }

    string FieldSummary() => FieldUp ? $"; field: {Standing.Count()} pods standing ({string.Join(", ", _field!.Pods.Select(p => p.IsTree ? $"tree {p.Rise:0.0#}" : p.Cut ? "cut" : p.Gone ? "gone" : p.Step.ToString()))}), {_toCome.Count} to come, {Drack.Words(Owed.For(PlantScene)?.Copper ?? 0)} left in it" : "";

    /// <summary>Debug: the field at its full size now.</summary>
    public string DebugGrowField()
    {
        if (FieldCrop is not { } spec || _field == null) return "no tiberium in the ground: press one of the tiberium patches first";
        if (PlantStage == 0) { _fade!.Stop(); PromisePlant(); BeginField(spec); }
        for (var i = 0; i < 80 && PlantStage == 1; i++) GrowField(spec);
        foreach (var pod in _field.Pods.Where(p => p.IsTree)) _field.Finish(pod);
        return $"full grown{FieldSummary()}";
    }

    /// <summary>Debug: as if the user had clicked a crystal.</summary>
    public string DebugShatter()
    {
        if (PlantStage != 3 || !FieldUp || NextPod() is not { } pod) return "no field that is full grown and showing";
        OnPodClicked(pod);
        return $"it shatters: +{Drack.Words(LastCoins)}{FieldSummary()}";
    }
}
