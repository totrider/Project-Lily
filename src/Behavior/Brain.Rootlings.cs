using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// The rootlings (an event plant; plants.json "crew"): a row of sprigs with a little root person under each. She plucks them one after the
/// other, whistles, leads them a stretch and sends them off (BodyController.Lead.cs); they come home with a find for her collection each, in a
/// party of three and one of two, and then all five with a big coin (<see cref="CrewWindow"/>). All of it is settled at the watering (Owed). They toss it to her: a find she catches over her
/// head and shows, the coin goes straight into her pouch. Is she not there to catch it, they lay it down, and she picks it up later or the user clicks it; then they dig themselves in again. Once they are out they need nobody: called away, she finds it all lying there.
/// </summary>
public partial class Brain
{
    CrewWindow? _crew;
    int _crewPhase;                              // 0 = in the ground (some of them, or all), 1 = all out and at her heels, 2 = sent off
    int _crewDue, _crewEarned;                   // how many loads are still to be taken
    double _crewTaken, _crewIdle;
    bool _crewClicked, _crewPoked, _crewSeen;
    readonly List<string> _crewBrought = new();

    public CrewWindow? Crew => _crew;
    /// <summary>What the rootlings are at: "ground", "follow", "fetch"; "" = there are none.</summary>
    public string CrewPhase => CrewCrop == null || PlantStage != 3 ? "" : new[] { "ground", "follow", "fetch" }[_crewPhase];

    PlantData.CrewSpec? CrewCrop => PlantStage >= 0 ? PlantData.Crops.FirstOrDefault(c => c.Id == Crop)?.Crew : null;
    bool CrewUp => CrewCrop != null && PlantStage == 3 && _crew != null;
    bool CrewPlucked => CrewUp && (_crewPhase > 0 || _crew!.Crew.Any(k => k.Out));
    bool LoadsLie => CrewUp && _crew!.Loads.Any(l => l.Here && l.Out);
    /// <summary>They want her: at her heels with nobody to lead them, or home with something.</summary>
    bool CrewWaits => CrewUp && (_crewPhase == 1 || LoadsLie);

    /// <summary>Gives the garden its rootlings (before <see cref="StartPlants"/>). Without them they never come up.</summary>
    public void UseCrew(CrewWindow crew)
    {
        _crew = crew;
        crew.Catcher = OfferLoad;
        crew.Returning += load =>
        {
            // the first thing they come home with, and the coin
            if (load.Find.Length == 0) SayField("crew_coin");
            else if (!_crewSeen) { _crewSeen = true; SayField("crew_home"); }
        };
        crew.Delivered += _ => { SyncCrew(); if (_crewPhase == 2) CrewHome(); };
        crew.Clicked += load =>
        {
            TakeLoad(load);
            if (_crewClicked || !CrewUp) return;
            _crewClicked = true;
            SayField("crew_click");
        };
        crew.Poked += _ =>
        {
            if (_crewPoked) return;
            _crewPoked = true;
            SayField("crew_poke");
        };
    }

    Owed.Prize CrewPrize(PlantData.CrewSpec spec)
    {
        var finds = new List<string>();
        for (var i = 0; i < 2; i++)
        {
            var kind = spec.Gifts[_rng.RandiRange(0, spec.Gifts.Length - 1)];
            if (Finds.Toward(Finds.Pick(_rng.Randf, category: kind, luck: spec.Luck), Collection, _rng.Randf, spec.Gifts) is { } find) finds.Add(find.Id);
        }
        return new Owed.Prize(Roll(spec.Pays), finds.ToArray());
    }

    void BeginCrew()
    {
        (_crewPhase, _crewDue, _crewEarned, _crewTaken, _crewIdle, _crewClicked, _crewPoked, _crewSeen) = (0, 0, 0, 0, 0, false, false, false);
        _crewBrought.Clear();
        PlaceCrew();
        SayPlant("crew_up");
    }

    /// <summary>The row, at the plant's place: their window draws the sprigs, the plant's own shows the bare earth.</summary>
    void PlaceCrew()
    {
        if (!CrewUp || _plot == null) return;
        var screen = _body.UsableRect();
        foreach (var other in _body.Screens()) if (PlantFoot.X >= other.Position.X && PlantFoot.X < other.End.X) screen = other;
        _plot.Show.Plant = PlantPicture(4);
        _plot.Redraw();
        _crew!.Speed = Math.Max(0.1f, _body.PlantSpeed);
        _crew.Ripen = (float)CrewCrop!.Ripen;
        _crew.Begin(PlantFoot, screen.Position.X, screen.End.X);
        _crew.Leader = () => _body.Asleep || _body.CentreX < screen.Position.X || _body.CentreX >= screen.End.X ? null : _body.CentreX;
        SyncCrew();
    }

    /// <summary>It has been planted somewhere else (none of them is out yet).</summary>
    void MoveCrew() { if (CrewUp && !CrewPlucked) PlaceCrew(); }

    /// <summary>She is hidden, or something full-screen is in front: once one of them is out, all of it is hers at once.</summary>
    void SyncCrew()
    {
        if (PlantStage == 4 && _body.Asleep) _crew?.PutAway();             // (on their way home)
        if (!CrewUp || !_crew!.InUse) return;
        if (CrewPlucked && (_body.Asleep || _sensor.IsFullscreen(_sensor.GetForeground()))) { FinishCrew(); return; }
        _crew.RowOut = _plot?.Show.Out == true;
        foreach (var load in _crew.Loads.Where(l => l.Lies)) load.Out = _body.PlantSpotClear(new Vector2(load.X, PlantFoot.Y), GemWidth);
        _crew.Refresh();
    }

    bool BeginRootlings()
    {
        if (!CrewUp) return false;
        if (_crew!.Crew.Any(k => k.Doing == CrewWindow.Doing.Planted)) return BeginPluck();
        AllPlucked();
        if (_crewPhase == 1) return BeginLead();
        return LoadsLie && BeginLoads();
    }

    bool BeginPluck()
    {
        CrewWindow.Kin? at = null;
        MoodTick();
        // from the end of the row that is nearer to her
        var row = _crew!.Crew.OrderBy(k => k.X).ToList();
        if (Math.Abs(row[^1].X - _body.CentreX) < Math.Abs(row[0].X - _body.CentreX)) row.Reverse();
        if (!_body.Gather(new BodyController.GatherPlan(
            () =>
            {
                at = CrewUp && _crewPhase == 0 ? row.FirstOrDefault(k => k.Doing == CrewWindow.Doing.Planted) : null;
                return at is { } kin ? new BodyController.GatherTarget(kin.X, () => true, () => CrewUp && kin.Doing == CrewWindow.Doing.Planted) : null;
            },
            () =>
            {
                if (at is not { } kin || !CrewUp) return;
                var first = !CrewPlucked;
                _crew.Pluck(kin);
                if (first) { SayPlant("crew_pluck"); Face("crew_pluck"); }
                AllPlucked();
            },
            done =>
            {
                SyncPlants();
                if (!done) return;
                Changed?.Invoke();
                if (_crewPhase == 1) GetTree().CreateTimer(0.7 / Math.Max(0.1f, _body.PlantSpeed)).Timeout += () => { if (CrewUp && _crewPhase == 1 && !_busy) BeginLead(); };
            }))) return false;
        if (!CrewPlucked) SayPlant("back");
        return true;
    }

    void AllPlucked()
    {
        if (_crewPhase > 0 || _crew!.Crew.Any(k => k.Doing == CrewWindow.Doing.Planted)) return;
        (_crewPhase, _crewIdle) = (1, 0);
        _fade!.Stop();
    }

    bool BeginLead() => _body.Lead(new BodyController.LeadPlan(moment =>
    {
        switch (moment)
        {
            case "whistle":
                SayPlant("crew_whistle");
                Face("crew_whistle");
                break;
            case "march":
                Face("crew_march");
                break;
            case "send":
                SendCrew();
                SayPlant("crew_send");
                Face("crew_send");
                break;
        }
    },
    () => !CrewUp || (_crew!.Hauls.Count == 0 && _crewDue <= _crew.Loads.Count(l => l.Here)),
    done => { if (!done) _crew?.Miss(); SyncPlants(); if (done && LoadsLie && !_busy) BeginRootlings(); }));

    /// <summary>Off they go: three for one thing and two for the other, to either side; when both are home, all five for the coin.</summary>
    void SendCrew()
    {
        if (!CrewUp || _crewPhase == 2 || CrewCrop == null) return;
        _crewPhase = 2;
        _crewIdle = 0;
        var finds = (Owed.For(PlantScene)?.Finds ?? Array.Empty<string>()).Where(id => BodySprite.FindPicture(id) != null).Take(2).ToList();
        _crewDue = finds.Count + 1;
        var places = LoadPlaces(_crewDue);
        var parties = new[] { new[] { 1, 2, 3 }, new[] { 0, 4 } };
        var side = _rng.Randf() < 0.5f ? -1 : 1;
        for (var i = 0; i < finds.Count; i++, side = -side)
            _crew!.Send(_crew.Crew.Where(k => parties[i].Contains(k.Kind)), new CrewWindow.Load { Picture = BodySprite.FindPicture(finds[i])!, Find = finds[i] }, places[i], side);
        _crewCoinAt = places[^1];
        _crewCoin = true;
        if (finds.Count == 0) CrewHome();
    }

    float _crewCoinAt;
    bool _crewCoin;                              // the big coin is still to be fetched

    void CrewHome()
    {
        if (!CrewUp || _crew!.Hauls.Count > 0) return;
        if (!_crewCoin) return;
        _crewCoin = false;
        var screen = _body.UsableRect();
        GetTree().CreateTimer(1.8 / Math.Max(0.1f, _body.PlantSpeed)).Timeout += () =>
        {
            if (!CrewUp || _crewPhase != 2 || CrewWindow.Coin is not { } coin) return;
            _crew.Send(_crew.Crew, new CrewWindow.Load { Picture = coin }, _crewCoinAt, _crewCoinAt - screen.Position.X < screen.End.X - _crewCoinAt ? -1 : 1);
        };
    }

    /// <summary>Places round her for what they bring, clear ones first, the last one for the coin.</summary>
    float[] LoadPlaces(int count)
    {
        var art = BodySprite.ArtScale;
        var screen = _body.UsableRect();
        var all = new[] { 34, -34, 58, -58, 82, -82, 106, -106 }.Select(d => _body.CentreX + (d + _rng.RandfRange(-3, 3)) * art)
            .Where(x => x > screen.Position.X + 14 * art && x < screen.End.X - 14 * art)
            .OrderBy(x => _body.PlantSpotClear(new Vector2(x, PlantFoot.Y), GemWidth) ? 0 : 1).ToList();
        while (all.Count < count) all.Add(Math.Clamp(_body.CentreX, screen.Position.X + 14 * art, screen.End.X - 14 * art));
        return all.Take(count).ToArray();
    }

    bool BeginLoads()
    {
        CrewWindow.Load? at = null;
        MoodTick();
        return _body.Gather(new BodyController.GatherPlan(
            () =>
            {
                at = LoadsLie ? _crew!.Loads.Where(l => l.Here && l.Out).OrderBy(l => Math.Abs(l.X - _body.CentreX)).First() : null;
                return at is { } load ? new BodyController.GatherTarget(load.X, () => load.Up <= 0, () => LoadsLie && load.Here && load.Out) : null;
            },
            () => { if (at is { } load) TakeLoad(load); },
            done => { SyncPlants(); if (done) Changed?.Invoke(); }));
    }

    /// <summary>They are home with something: is she there to catch it? (CrewWindow.Catcher)</summary>
    int OfferLoad(CrewWindow.Load load)
    {
        if (!CrewUp || _crewPhase != 2 || _body.ReadyToCatch is var ready && ready < 2) return CrewUp ? _body.ReadyToCatch : 0;
        var find = load.Find.Length > 0 ? Finds.ById(load.Find) : null;
        _crew!.Throw(load, _body.Reach(find == null ? null : load.Picture), find == null ? 0.35f : 1f, () =>
        {
            if (find == null) { _body.CaughtCoin(); TakeLoad(load, true); return; }
            var tier = Finds.RarityOf(find);
            _body.Caught(load.Picture, tier.Colour, tier.Excitement, () =>
            {
                var line = Finds.Line(find, Collection.Count(find.Id) + 1, _rng.Randf);
                TakeLoad(load, true);
                Face($"dig_{tier.Id}");
                if (line.Length == 0 || _body.Asleep) return 2.2;
                var seconds = SpeechBubble.ReadTime(line) + 0.3;
                _bubble.Say(line, seconds, _body.FindLift);
                return seconds;
            });
        });
        return 2;
    }

    /// <summary>What they brought is hers: a find goes into her collection, the coin is the Drack. The last thing of all ends it.</summary>
    void TakeLoad(CrewWindow.Load load, bool caught = false)
    {
        if (!CrewUp || _crewPhase != 2 || !(caught || load.Here)) return;
        var at = new Vector2(load.X, PlantFoot.Y - (load.Up + 10) * BodySprite.ArtScale);
        if (!caught) _crew!.Take(load);
        _crewDue--;
        if (Owed.For(PlantScene) is { } prize)
        {
            if (load.Find.Length == 0)
            {
                Owed.Promise(PlantScene, prize with { Copper = 0 });      // (saved before it is given: never twice)
                _crewEarned = prize.Copper;
                Pay(prize.Copper, "rootlings", at);
            }
            else
            {
                var left = prize.Finds.ToList();
                if (left.Remove(load.Find))
                {
                    Owed.Promise(PlantScene, prize with { Finds = left.ToArray() });
                    Collection.Add(load.Find);
                    if (Finds.ById(load.Find) is { } find) _crewBrought.Add($"{find.A} {find.Name}".Trim());
                    if (!caught) Face("dig_keep");
                }
            }
        }
        if (_crewDue <= 0) FinishCrew();
        else Changed?.Invoke();
    }

    /// <summary>All is hers, or it was cut short: whatever is still owed is paid now. They cheer, wave and dig themselves in.</summary>
    void FinishCrew()
    {
        var early = Owed.For(PlantScene) is { } prize && (prize.Copper > 0 || prize.Finds.Length > 0);
        if (early) HandOverLate(PlantScene); else HandOver(PlantScene);
        _fade!.Stop();
        _fetchRipe!.Stop();
        PlantStage = 4;
        _crewCoin = false;
        if (early) _crew!.PutAway(); else _crew!.Leave();
        Practise(Skills.Scavenging, "harvest");
        LastPlant = "picked";
        _clearSoil!.Start(9 / Math.Max(0.1f, _body.PlantSpeed));
        if (_crewEarned > 0) _crewBrought.Add(Drack.Words(_crewEarned));
        if (!early && !_body.Asleep)
            SayPlant("crew_bye", _crewBrought.Count > 1 ? string.Join(", ", _crewBrought.Take(_crewBrought.Count - 1)) + " and " + _crewBrought[^1] : string.Join("", _crewBrought), "crew_bye");
        Changed?.Invoke();
    }

    /// <summary>Now and then: nobody comes for them. Those still in the ground under something climb out by themselves, those without a leader go
    /// by themselves, and what lies where something else is now is simply hers.</summary>
    void KeepCrew()
    {
        SyncCrew();
        if (!CrewUp) return;
        _crewIdle += PlantData.Fetch;
        if (_crewPhase == 0 && _crewIdle >= PlantData.Move && _plot?.Show.Out == false)
        {
            foreach (var kin in _crew!.Crew.Where(k => k.Doing == CrewWindow.Doing.Planted).ToList()) _crew.Pluck(kin);
            AllPlucked();
        }
        else if (_crewPhase == 1 && _crewIdle >= PlantData.Move * 3) SendCrew();
        _crewTaken = _crew!.Loads.Any(l => l.Here && !l.Out) ? _crewTaken + PlantData.Fetch : 0;
        if (_crewTaken < PlantData.Move) return;
        _crewTaken = 0;
        foreach (var load in _crew.Loads.Where(l => l.Here && !l.Out).ToList()) TakeLoad(load);
    }

    void EndCrew()
    {
        _crewPhase = 0;
        _crewCoin = false;
        _crew?.PutAway();
    }

    void RaiseCrew()
    {
        if (_crew is { InUse: true }) _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, _crew.GetWindowId()));
    }

    string CrewSummary() => CrewPhase is not { Length: > 0 } phase ? ""
        : $"; the rootlings: {phase}, {_crew!.Crew.Count(k => k.Doing == CrewWindow.Doing.Planted)} still in the ground, {_crew.Loads.Count(l => l.Here)} things brought";

    /// <summary>Debug: full grown now, and off she goes (unless <paramref name="go"/> is false).</summary>
    public string DebugCrew(bool go)
    {
        if (_crew == null) return "no rootlings in this mode";
        if (CrewCrop == null && DebugSprout("rootlings") is var said && CrewCrop == null) return said;
        if (PlantStage == 0) WaterPlant();
        while (PlantStage is >= 0 and < 3) GrowOn();
        _grow!.Stop();
        if (PlantStage != 3) return "they have gone home already";
        if (!go) return $"their sprigs sway{CrewSummary()}";
        return BeginTend() ? "off she goes" : "she cannot right now (on the ground, on their screen, doing nothing else, or they are away fetching)";
    }
}
