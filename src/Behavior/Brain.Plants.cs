using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>What sprouts on the taskbar and how long it lasts (assets/data/plants.json, which explains the numbers).</summary>
public sealed class PlantData
{
    public const string Path = "res://assets/data/plants.json";
    /// <summary>The find she needs (finds.json).</summary>
    public const string Can = "watering_can";

    /// <summary><see cref="Gives"/>: "" = an ingredient, "food" = straight into her stash, "find" = a gem.</summary>
    public sealed record Crop(string Id, double Weight, string Name = "", string Gives = "");

    public readonly List<Crop> Crops = new();
    public readonly Dictionary<string, string[]> Lines = new();
    public (double Min, double Max) Every = (900, 1800);
    public double Retry = 60, Patch = 180, Ripe = 120, Grow = 5;

    public static PlantData Load(string path = Path)
    {
        var data = new PlantData();
        var parsed = Json.ParseString(FileAccess.GetFileAsString(path));
        if (parsed.VariantType != Variant.Type.Dictionary) { GD.PushWarning($"Lily: cannot read {path}"); return data; }
        var d = parsed.AsGodotDictionary();
        double Num(string key, double fallback) => d.ContainsKey(key) ? d[key].AsDouble() : fallback;
        if (d.ContainsKey("every")) { var a = d["every"].AsGodotArray(); data.Every = (a[0].AsDouble(), a[1].AsDouble()); }
        data.Retry = Num("retry", data.Retry);
        data.Patch = Num("patch", data.Patch);
        data.Ripe = Num("ripe", data.Ripe);
        data.Grow = Num("grow", data.Grow);
        foreach (var v in d.ContainsKey("crops") ? d["crops"].AsGodotArray() : new Godot.Collections.Array())
        {
            var c = v.AsGodotDictionary();
            data.Crops.Add(new Crop(c["id"].AsString(), c.ContainsKey("weight") ? c["weight"].AsDouble() : 1,
                c.ContainsKey("name") ? c["name"].AsString() : "", c.ContainsKey("gives") ? c["gives"].AsString() : ""));
        }
        foreach (var (k, v) in d.ContainsKey("say") ? d["say"].AsGodotDictionary() : new Godot.Collections.Dictionary())
            data.Lines[k.AsString()] = v.AsGodotArray().Select(x => x.AsString()).ToArray();
        return data;
    }
}

/// <summary>
/// Taskbar plants (assets/data/plants.json): with the watering can she forged, now and then a seed patch appears on an empty
/// stretch of the taskbar. She walks over and waters it (BodyController.Plant.cs), it grows in front of her and she picks it;
/// the crop goes into her larder. The patch lives here, on its own timers: disturbed, she can come back for it. It is shown
/// only where it is in nobody's way. Needs no contract; the settings sheet can switch it off.
/// </summary>
public partial class Brain
{
    public const int PlantWidth = 48;                // px of taskbar a patch takes, at her usual size

    PlantWindow? _plot;
    Timer? _sprout, _fade, _grow, _raisePlot, _fetchRipe, _clearSoil;
    string _plantSettings = "";
    bool _plantsOn = true;

    public PlantData PlantData { get; set; } = PlantData.Load();
    /// <summary>The crop in the ground; "" = no patch.</summary>
    public string Crop { get; private set; } = "";
    /// <summary>0 = seeds, 1 and 2 = growing, 3 = ripe, 4 = picked; -1 = no patch.</summary>
    public int PlantStage { get; private set; } = -1;
    /// <summary>How the last patch ended: "picked", "faded"; "" before any.</summary>
    public string LastPlant { get; private set; } = "";
    /// <summary>The middle of the patch's bottom edge (desktop px).</summary>
    public Vector2 PlantFoot { get; private set; }
    public bool PlantsOn => _plantsOn;

    int PatchWidth => Mathf.RoundToInt(PlantWidth * BodySprite.UiFactor);

    /// <summary>Gives her a taskbar to garden on (after <see cref="StartCooking"/>).</summary>
    public void StartPlants(PlantWindow plot, string settingsFile)
    {
        _plot = plot;
        _plantSettings = settingsFile;
        if (settingsFile.Length > 0)
        {
            var saved = new ConfigFile();
            saved.Load(settingsFile);
            _plantsOn = (bool)saved.GetValue("plants", "on", true);
        }
        _body.UsePlot(plot);
        _body.PlantOnWander = () => PlantWaiting && !_busy && BeginTend();
        Timer OneShot(Action then)
        {
            var timer = new Timer { OneShot = true };
            timer.Timeout += then;
            AddChild(timer);
            return timer;
        }
        _sprout = OneShot(() => Sprout());
        _fade = OneShot(FadePlant);
        _grow = OneShot(GrowOn);
        _raisePlot = OneShot(() => SyncPlants());
        _fetchRipe = OneShot(FetchRipe);
        _clearSoil = OneShot(() => ClearPlant(LastPlant));
        _sensor.ForegroundChanged += OnPlantForeground;
        NextSprout();
    }

    void ExitPlants()
    {
        if (_plot == null) return;
        _sensor.ForegroundChanged -= OnPlantForeground;
        _body.PlantOnWander = null;
        _plot = null;
    }

    /// <summary>The settings sheet's tick.</summary>
    public void SetPlantsOn(bool on)
    {
        _plantsOn = on;
        if (_plantSettings.Length > 0)
        {
            var saved = new ConfigFile();
            saved.Load(_plantSettings);
            saved.SetValue("plants", "on", on);
            saved.Save(_plantSettings);
        }
        if (_plot == null) return;
        if (!on) { _sprout!.Stop(); ClearPlant(""); _sprout.Stop(); }
        else NextSprout();
    }

    /// <summary>A patch that wants her: unwatered or ripe, and showing.</summary>
    bool PlantWaiting => _plot != null && PlantStage is 0 or 3 && _plot.Show.Out;

    void NextSprout(double seconds = -1)
    {
        if (_sprout == null || !_plantsOn) return;
        _sprout.Start(seconds > 0 ? seconds : _rng.RandfRange((float)PlantData.Every.Min, (float)PlantData.Every.Max));
    }

    Texture2D? PlantPicture(int stage) => BodySprite.Part($"plant_{Crop}_{stage:00}.png");

    /// <summary>A seed patch appears, if she has the can and there is room. <paramref name="forced"/>: a crop the debug window asks for.</summary>
    bool Sprout(string forced = "")
    {
        if (_plot == null || !_plantsOn || PlantStage >= 0) return false;
        if (Collection.Count(PlantData.Can) == 0 || PlantData.Crops.Count == 0 || _body.Asleep) { NextSprout(); return false; }
        if (_body.PlantSpot(PatchWidth, _rng.Randf) is not { } foot) { NextSprout(PlantData.Retry); return false; }
        // what she has little of is likelier, so that with many crops a recipe still fills up
        double Weight(PlantData.Crop c) => c.Gives.Length > 0 ? c.Weight : c.Weight / (1 + Pantry.Stock(c.Id));
        var roll = _rng.Randf() * PlantData.Crops.Sum(Weight);
        Crop = forced.Length > 0 ? forced : (PlantData.Crops.FirstOrDefault(c => (roll -= Weight(c)) <= 0) ?? PlantData.Crops[^1]).Id;
        if (PlantPicture(0) is not { } seeds) { Crop = ""; return false; }
        PlantStage = 0;
        PlantFoot = foot;
        var wide = BodySprite.WindowSize.X * 2 + 200;
        var top = (int)foot.Y - BodySprite.WindowSize.Y - 60;
        var scene = _plot.Show;
        (scene.Plant, scene.PlantFoot, scene.PlantSquash, scene.Out) = (seeds, PlantFoot, Vector2.One, true);
        _plot.Begin(new Rect2I((int)foot.X - wide / 2, top, wide, (int)foot.Y - top));
        RaisePlot();
        _sprout!.Stop();
        _fade!.Start(PlantData.Patch);
        return true;
    }

    void SetPlantStage(int stage)
    {
        PlantStage = stage;
        if (_plot == null || PlantPicture(stage) is not { } picture) return;
        _plot.Show.Plant = picture;
        // a new stage pops up and settles
        var pop = CreateTween();
        pop.TweenMethod(Callable.From<float>(t =>
        {
            if (_plot == null) return;
            var s = Mathf.Sin(t * Mathf.Pi) * (1f - t * 0.4f);
            _plot.Show.PlantSquash = new Vector2(1f - 0.12f * s, 1f + 0.2f * s);
            _plot.Redraw();
        }), 0f, 1f, 0.3 / Math.Max(0.1f, _body.PlantSpeed));
    }

    /// <summary>Watered: it grows by itself from here, whether or not she stays to watch.</summary>
    void WaterPlant()
    {
        if (PlantStage != 0) return;
        _fade!.Stop();
        _grow!.Start(PlantData.Grow / 3 / Math.Max(0.1f, _body.PlantSpeed));
    }

    void GrowOn()
    {
        if (PlantStage is < 0 or > 2) return;
        SetPlantStage(PlantStage + 1);
        if (PlantStage == 1 && _body.Planting) SayPlant("grow");          // she is standing there watching
        if (PlantStage < 3) { _grow!.Start(PlantData.Grow / 3 / Math.Max(0.1f, _body.PlantSpeed)); return; }
        _fade!.Start(PlantData.Ripe);
        _fetchRipe!.Start(5);
    }

    /// <summary>Ripe and she is up on a window: she comes down for it.</summary>
    void FetchRipe()
    {
        if (PlantStage != 3) return;
        if (_body.State == BodyController.BodyState.Perched && _body.CanAct && !_busy && _plot?.Show.Out == true) _body.DropDown(_ => { });
        _fetchRipe!.Start(10);
    }

    Texture2D? PickPlant()
    {
        if (PlantStage != 3) return null;
        var crop = PlantData.Crops.FirstOrDefault(c => c.Id == Crop);
        var name = CookingData.ById(Crop)?.Name ?? crop?.Name ?? Crop;
        Texture2D? picture;
        var moment = "pick";
        switch (crop?.Gives)
        {
            case "food":
                picture = BodySprite.FoodPicture("sunflower_seeds");
                if (picture != null) Pantry.Add("sunflower_seeds");
                break;
            case "find":
                var gem = Finds.Toward(Finds.Pick(_rng.Randf, category: "gem", luck: 4), Collection, _rng.Randf, new[] { "gem" });
                picture = gem == null ? null : BodySprite.FindPicture(gem.Id);
                if (picture != null) { Collection.Add(gem!.Id); name = $"{gem.A} {gem.Name}".Trim(); moment = "golden"; }
                break;
            default:
                picture = BodySprite.Part($"ingredient_{Crop}_00.png");
                if (picture != null) Pantry.AddStock(Crop);
                break;
        }
        if (picture == null) return null;
        _fade!.Stop();
        _fetchRipe!.Stop();
        Practise(Skills.Scavenging, "harvest");
        LastPlant = "picked";
        SetPlantStage(4);
        _clearSoil!.Start(6);
        SayPlant(moment, name, "dig_keep");
        Changed?.Invoke();
        return picture;
    }

    void FadePlant()
    {
        if (Trip == Expedition.Out) { _fade!.Start(10); return; }                      // it keeps until she is back
        if (_body.Planting && PlantStage is 0 or 3) { _fade!.Start(10); return; }      // she is on her way: it waits
        ClearPlant("faded");
    }

    void ClearPlant(string how)
    {
        if (PlantStage < 0) return;
        _fade!.Stop();
        _grow!.Stop();
        _fetchRipe!.Stop();
        _clearSoil!.Stop();
        PlantStage = -1;
        Crop = "";
        if (how.Length > 0) LastPlant = how;
        _plot?.PutAway();
        NextSprout();
    }

    void OnPlantForeground(Lily.Platform.WindowId id)
    {
        if (PlantStage < 0) return;
        SyncPlants();
        _raisePlot!.Start(0.4);                   // and once more when the shell has reacted to the same event
    }

    /// <summary>Shows or hides the patch by what is in its place now (the front window changed, a button came, she was hidden).</summary>
    public void SyncPlants()
    {
        if (_plot == null || PlantStage < 0) return;
        _plot.Show.Out = !_body.Asleep && _body.PlantSpotClear(PlantFoot, PatchWidth);
        _plot.Redraw();
        if (_plot.Show.Out) RaisePlot();
    }

    void RaisePlot()
    {
        if (_plot != null) _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, _plot.GetWindowId()));
    }

    void SayPlant(string moment, string crop = "", string face = "")
    {
        if (PlantData.Lines.GetValueOrDefault(moment) is not { Length: > 0 } lines) return;
        // picked: a crop with nods of its own (plant_potato) uses those, any other the general ones (plant_pick)
        var on = moment is "pick" or "golden" && Refs.Has("plant_" + Crop) ? "plant_" + Crop : "plant_" + moment;
        SayAfter((MomentLine(on) ?? lines[_rng.RandiRange(0, lines.Length - 1)]).Replace("{crop}", crop), 5);
        if (face.Length > 0) Face(face);
    }

    bool BeginTend()
    {
        var ripe = PlantStage == 3;
        var planted = Crop;
        MoodTick();
        if (!_body.TendPlant(new BodyController.TendPlan(PlantFoot,
                () => PlantStage == 3,
                () => Crop == planted && PlantStage is >= 0 and <= 3,
                WaterPlant,
                PickPlant,
                Watering: () => SayPlant("water"),
                Ended: done => { SyncPlants(); if (done) Changed?.Invoke(); }))) return false;
        SayPlant(ripe ? "back" : "notice");
        return true;
    }

    /// <summary>For the debug window.</summary>
    public string PlantSummary()
    {
        var can = Collection.Count(PlantData.Can) > 0 ? "yes" : "no (she forges it from two tin cans and a bent nail)";
        var patch = PlantStage < 0 ? "no patch" : $"{Crop}, stage {PlantStage}{(_plot?.Show.Out == true ? "" : " (hidden: something has the spot)")}";
        var larder = string.Join(", ", PlantData.Crops.Where(c => c.Gives.Length == 0).Select(c => $"{c.Id} {Pantry.Stock(c.Id)}"));
        return $"watering can: {can}; {patch}; {larder}; plants are {(_plantsOn ? "on" : "off (settings)")}";
    }

    /// <summary>Debug: a patch now (she is given the can if she lacks it). <paramref name="forced"/>: which crop.</summary>
    public string DebugSprout(string forced = "")
    {
        if (_plot == null) return "no plants in this mode";
        if (!_plantsOn) return "plants are switched off on the settings sheet";
        if (Collection.Count(PlantData.Can) == 0) Collection.Add(PlantData.Can);
        ClearPlant("");
        return Sprout(forced) ? $"a {Crop} patch is on the taskbar" : "no room for a patch (or the taskbar is still being looked at: press again)";
    }

    /// <summary>Debug: she sees to the patch now.</summary>
    public string DebugTend()
    {
        if (PlantStage is not (0 or 3)) return "no patch that wants her";
        return BeginTend() ? "off she goes" : "she cannot right now (on the ground, on the patch's screen, doing nothing else)";
    }
}
