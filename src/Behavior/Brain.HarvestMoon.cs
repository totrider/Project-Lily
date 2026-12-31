using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// The harvest moon (an event patch; plants.json "moon"): its seeds shine. Once she has watered them a big moon climbs from behind the taskbar
/// (<see cref="HarvestMoonWindow"/>), and under it a whole row of ordinary crops grows, wherever the taskbar is free
/// (<see cref="CropRowWindow"/>). She goes along the row and brings it in, or the user clicks the plants. What they bear is settled at the
/// watering (Owed). After a while the moon goes down by itself; the crops wait for her. In the nights of a real full moon it is far likelier.
/// </summary>
public partial class Brain
{
    const float RowApart = 25;                   // art px from one plant to the next
    static readonly DateTime KnownFullMoon = new(2000, 1, 21, 4, 40, 0, DateTimeKind.Utc);

    HarvestMoonWindow? _moon;
    CropRowWindow? _row;
    Timer? _moonset;
    int _moonPicked;
    bool _moonClicked;

    /// <summary>What time it is for the moon (a test sets it).</summary>
    public Func<DateTime> MoonClock { get; set; } = () => DateTime.Now;
    PlantData.MoonSpec? MoonCrop => PlantStage >= 0 ? PlantData.Crops.FirstOrDefault(c => c.Id == Crop)?.Moon : null;
    /// <summary>The row is in the ground, growing or ripe.</summary>
    bool MoonRow => _row is { InUse: true } && MoonCrop != null && PlantStage is > 0 and < 4;
    bool RowWaits => MoonRow && PlantStage == 3 && _row!.Plants.Any(p => p.Ripe && p.Out);

    /// <summary>A night (18 to 6) within a day of the full moon in the sky.</summary>
    public static bool FullMoonNight(DateTime now)
    {
        if (now.Hour is >= 6 and < 18) return false;
        const double month = 29.530588;
        var age = ((now.ToUniversalTime() - KnownFullMoon).TotalDays % month + month) % month;
        return age < 1 || age > month - 1;
    }

    double ChanceOf(PlantData.Crop crop) => crop.Chance * (crop.Moon is { } moon && FullMoonNight(MoonClock()) ? moon.FullMoon : 1);

    /// <summary>Gives the garden its moon (before <see cref="StartPlants"/>). Without it the event never comes up.</summary>
    public void UseMoon(HarvestMoonWindow moon, CropRowWindow row)
    {
        (_moon, _row) = (moon, row);
        moon.Climbed += () => { if (MoonRow && PlantStage < 3) { row.Shine(moon.Climb); PlantStage = Math.Max(PlantStage, Math.Min(2, row.Plants.Max(p => p.Stage))); } };
        moon.Top += RowRipe;
        row.Clicked += plant =>
        {
            if (!MoonRow || PlantStage != 3) return;
            var first = !_moonClicked;
            _moonClicked = true;
            PickRow(plant);
            if (first && MoonRow) SayField("moon_click");
        };
        _moonset = new Timer { OneShot = true };
        _moonset.Timeout += MoonDown;
        AddChild(_moonset);
    }

    /// <summary>Watered: the moon comes up, and what will grow is settled.</summary>
    void BeginMoon(PlantData.MoonSpec spec)
    {
        var art = BodySprite.ArtScale;
        var width = Mathf.RoundToInt(22 * art);
        var places = new List<float> { PlantFoot.X };
        for (var i = 1; i <= 14 && places.Count < spec.Plants; i++)
            foreach (var side in _rng.Randf() < 0.5f ? new[] { -1, 1 } : new[] { 1, -1 })
            {
                var x = PlantFoot.X + side * i * RowApart * art;
                if (places.Count < spec.Plants && _body.FieldSpotClear(new Vector2(x, PlantFoot.Y), width, PlantFoot)) places.Add(x);
            }
        places.Sort();
        // every plant another crop, what she has little of first in line; where only a few fit, each bears more
        var crops = PlantData.Crops.Where(c => !c.Event && c.Gives.Length == 0).ToList();
        var middle = (places[0] + places[^1]) / 2;
        var far = Math.Max(1, (places[^1] - places[0]) / 2);
        var plants = new List<CropRowWindow.Plant>();
        var least = Mathf.CeilToInt(spec.Plants / (float)places.Count);
        foreach (var x in places)
        {
            double Weight(PlantData.Crop c) => plants.Any(p => p.Id == c.Id) ? 0 : c.Weight / (1 + Pantry.Stock(c.Id));
            var roll = _rng.Randf() * crops.Sum(Weight);
            var crop = crops.Where(c => Weight(c) > 0).FirstOrDefault(c => (roll -= Weight(c)) <= 0) ?? crops[_rng.RandiRange(0, crops.Count - 1)];
            plants.Add(new CropRowWindow.Plant { Id = crop.Id, X = x, Count = Math.Max(least, _rng.RandiRange(spec.Bears.Least, spec.Bears.Most)), Late = Math.Abs(x - middle) / far });
        }
        HandOverLate(PlantScene);                      // (left over from before a restart)
        Owed.Promise(PlantScene, new Owed.Prize(Stock: plants.SelectMany(p => Enumerable.Repeat(p.Id, p.Count)).ToArray()));
        (PlantStage, _moonPicked, _moonClicked) = (1, 0, false);
        if (_plot != null) { _plot.Show.Plant = null; _plot.Redraw(); }       // (the row draws all of them)
        var speed = Math.Max(0.1f, _body.PlantSpeed);
        (_row!.Speed, _moon!.Speed) = (speed, speed);
        _row.Begin(plants, PlantFoot.Y);
        _row.Moonlit = true;
        _moon.Rise(new Vector2(middle, PlantFoot.Y), (float)spec.Rise, _body.CentreX > middle ? 1 : -1);      // from the side she is not on
        SyncMoon();
        RaisePlot();
        SayPlant(FullMoonNight(MoonClock()) ? "moon_real" : "moon_up", "", "moon_up");
        Changed?.Invoke();
    }

    /// <summary>The moon is at its highest: all of them are ripe, and she goes for them.</summary>
    void RowRipe()
    {
        if (!MoonRow || PlantStage == 3) return;
        _row!.Shine(1);
        PlantStage = 3;
        _fetchRipe!.Start(PlantData.Fetch);
        _moonset!.Start(MoonCrop!.Stays / Math.Max(0.1f, _body.PlantSpeed));
        SyncPlants();
        if (!MoonRow) return;
        SayField("moon_ripe");
        var wait = 1.6 / Math.Max(0.1f, _body.PlantSpeed);
        GetTree().CreateTimer(wait).Timeout += () => { if (RowWaits && !_busy) BeginRow(); };       // (busy: on one of her pauses)
        Changed?.Invoke();
    }

    void MoonDown()
    {
        _moon?.Set();
        if (_row != null) _row.Moonlit = false;
    }

    /// <summary>She goes along the row, from the end that is nearer to her.</summary>
    bool BeginRow()
    {
        if (!RowWaits) return false;
        CropRowWindow.Plant? at = null;
        var row = _row!.Plants.OrderBy(p => p.X).ToList();
        if (Math.Abs(row[^1].X - _body.CentreX) < Math.Abs(row[0].X - _body.CentreX)) row.Reverse();
        MoodTick();
        if (!_body.Gather(new BodyController.GatherPlan(
            () =>
            {
                at = RowWaits ? row.FirstOrDefault(p => p.Ripe && p.Out) : null;
                return at is { } plant ? new BodyController.GatherTarget(plant.X, () => true, () => MoonRow && plant.Ripe && plant.Out) : null;
            },
            () => { if (at is { } plant) PickRow(plant); },
            done => { SyncPlants(); if (done) Changed?.Invoke(); }))) return false;
        if (_moonPicked == 0) SayPlant("moon_gather", "", "moon_gather");
        return true;
    }

    /// <summary>One plant of the row is hers; the last one ends it.</summary>
    void PickRow(CropRowWindow.Plant plant)
    {
        if (!MoonRow || PlantStage != 3 || !plant.Ripe) return;
        var from = new Vector2(plant.X, PlantFoot.Y - 40 * BodySprite.ArtScale);
        _row!.Pick(plant, BodySprite.Part($"ingredient_{plant.Id}_00.png"), () => _body.Asleep ? from : _body.PouchPlace);
        if (Owed.For(PlantScene) is { } prize)
        {
            var left = prize.Stock.ToList();
            var got = 0;
            while (got < plant.Count && left.Remove(plant.Id)) got++;
            Owed.Promise(PlantScene, prize with { Stock = left.ToArray() });      // (saved before it is given: never twice)
            for (var i = 0; i < got; i++) Pantry.AddStock(plant.Id);
            _moonPicked += got;
        }
        Practise(Skills.Scavenging, "harvest");
        if (_row.Plants.All(p => p.Stage == 4)) FinishRow(); else Changed?.Invoke();
    }

    /// <summary>All of it is in, or it was cut short: what is still owed is hers now. The moon goes down.</summary>
    void FinishRow()
    {
        var early = Owed.For(PlantScene) is { Stock.Length: > 0 };
        if (early) HandOverLate(PlantScene); else HandOver(PlantScene);
        _fade!.Stop();
        _fetchRipe!.Stop();
        _moonset!.Stop();
        PlantStage = 4;
        LastPlant = "picked";
        var speed = Math.Max(0.1f, _body.PlantSpeed);
        if (early) { _moon!.PutAway(); _row!.PutAway(); }
        else
        {
            MoonDown();
            GetTree().CreateTimer(5 / speed).Timeout += () => { if (MoonCrop != null && PlantStage == 4) _row!.Leave(); };
            SayPlant("moon_done", _moonPicked.ToString(), "moon_done");
        }
        _clearSoil!.Start(8 / speed);
        Changed?.Invoke();
    }

    /// <summary>What stands where something else is now does not show. She is hidden, or something full-screen is in front: all of it is hers at once.</summary>
    void SyncMoon()
    {
        if (PlantStage == 4 && _body.Asleep && MoonCrop != null) { _moon?.PutAway(); _row?.PutAway(); }
        if (!MoonRow) return;
        if (_body.Asleep || _sensor.IsFullscreen(_sensor.GetForeground())) { FinishRow(); return; }
        var width = Mathf.RoundToInt(20 * BodySprite.ArtScale);
        foreach (var plant in _row!.Plants) plant.Out = _body.PlantSpotClear(new Vector2(plant.X, PlantFoot.Y), width);
        _row.Refresh();
    }

    /// <summary>Now and then: a ripe plant whose place stays taken is simply hers.</summary>
    void KeepRow()
    {
        SyncMoon();
        if (!MoonRow || PlantStage != 3) return;
        foreach (var plant in _row!.Plants.Where(p => p.Ripe).ToList())
        {
            plant.Taken = plant.Out ? 0 : plant.Taken + PlantData.Fetch;
            if (plant.Taken >= PlantData.Move) PickRow(plant);
        }
    }

    void EndMoon()
    {
        _moonset?.Stop();
        _moon?.PutAway();
        _row?.PutAway();
    }

    /// <summary>The moon behind her, the row in front.</summary>
    void RaiseMoon()
    {
        if (_moon is not { InUse: true }) return;
        _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, _moon.GetWindowId()));
        _body.StandInFront();
    }

    void RaiseRow()
    {
        if (_row is { InUse: true }) _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, _row.GetWindowId()));
    }

    string MoonSummary() => !MoonRow ? "" : $"; harvest moon: {_moon!.State}, {_row!.Plants.Count(p => p.Stage < 4)} of {_row.Plants.Count} plants still stand ({string.Join(", ", _row.Plants.Select(p => $"{p.Id} x{p.Count}"))})";

    /// <summary>Debug: its patch, watered at once: the moon comes up.</summary>
    public string DebugMoon()
    {
        if (_moon == null) return "no moon in this mode";
        if (MoonCrop == null && DebugSprout("harvest_moon") is var said && MoonCrop == null) return said;
        if (PlantStage == 0) WaterPlant();
        return MoonRow ? $"up it comes{MoonSummary()}" : "it has been brought in already";
    }

    /// <summary>Debug: when the real one is full.</summary>
    public string DebugFullMoon()
    {
        var now = MoonClock();
        for (var h = 0; h < 24 * 31; h++)
            if (FullMoonNight(now.AddHours(h))) return h == 0 ? "tonight is a real full moon: the harvest moon is far likelier" : $"the next night of a full moon begins {now.AddHours(h):ddd d MMM, HH}:00";
        return "no full moon within a month?";
    }
}
