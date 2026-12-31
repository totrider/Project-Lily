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

    /// <summary><see cref="Gives"/>: "" = an ingredient, "food" = straight into her stash, "find" = a gem.
    /// An <see cref="Event"/> plant comes up by its own <see cref="Chance"/> per patch, not by weight.</summary>
    public sealed record Crop(string Id, double Weight, string Name = "", string Gives = "", bool Event = false, double Chance = 0, FieldSpec? Field = null, CowSpec? Cow = null, PullSpec? Pull = null, SunSpec? Sun = null, ShootSpec? Shoot = null, BeanSpec? Bean = null, PipeSpec? Pipe = null, GrooveSpec? Groove = null, DozeSpec? Doze = null, BlowSpec? Blow = null, BombSpec? Bomb = null, CrewSpec? Crew = null, MoonSpec? Moon = null);

    /// <summary>A crop that spreads (Brain.Tiberium.cs): its colour, whether a blossom tree seeds it, how many pods come besides the first, seconds
    /// between two steps of growth, the Drack it gives in all and the chance of a crystal on top.</summary>
    public sealed record FieldSpec(string Kind, bool Tree, int Pods, double Step, (int Least, int Most) Pays, string Crystal, double CrystalChance);

    /// <summary>A crop that swallows her (Brain.CowPlant.cs): seconds she is in there, seconds a knock takes off that, the Drack and the categories of
    /// find it gives, how much luck goes into the find, and the chance of the cake on top.</summary>
    public sealed record CowSpec((double Min, double Max) Inside, double Knock, (int Least, int Most) Pays, string[] Gifts, double Luck, double CakeChance);

    /// <summary>A crop that screams when it is pulled (Brain.Mandrake.cs): the find it leaves her, the Drack under it, and the clothes that keep the scream out.</summary>
    public sealed record PullSpec(string Find, (int Least, int Most) Pays, string[] Muffs);

    /// <summary>A crop that gives little suns (Brain.Sunflower.cs): how many, seconds between two, how many may lie about at once, the Drack they come
    /// to together, how many times an ordinary sun the last, big one is worth, and the food it leaves when it is through.</summary>
    public sealed record SunSpec(int Suns, (double Min, double Max) Every, int Lying, (int Least, int Most) Pays, int Big, string Leaves);

    /// <summary>A crop that shoots peas at the pointer (Brain.PeaShooter.cs): how many, seconds between two bursts, how many in one, how hard
    /// a pea knocks the pointer (1 = an arrow), the seconds after which it gives up waiting, the Drack they come to together, and the ingredients it leaves.</summary>
    public sealed record ShootSpec(int Peas, (double Min, double Max) Every, (int Least, int Most) Burst, float Flick, double Patience, (int Least, int Most) Pays, string[] Leaves);

    /// <summary>A crop she climbs (Brain.Beanstalk.cs): seconds she is up in the cloud, the Drack and the categories of find she brings down, how
    /// much luck goes into the find, and the chance that it is the egg instead.</summary>
    public sealed record BeanSpec((double Min, double Max) Aloft, (int Least, int Most) Pays, string[] Gifts, double Luck, string Egg, double EggChance);

    /// <summary>A crop that snaps at her (Brain.PipePlant.cs): how many bonks on the head it takes, the Drack they shake out of its pipe
    /// together, and the ingredients one of which the pipe was hiding.</summary>
    public sealed record PipeSpec(int Bonks, (int Least, int Most) Pays, string[] Hides);

    /// <summary>A crop that dances (Brain.Groove.cs): how many verses it wants, and the Drack it lets go of in all, an even share a verse.</summary>
    public sealed record GrooveSpec(int Verses, (int Least, int Most) Pays);

    /// <summary>A crop that puts her to sleep (Brain.Poppies.cs): for how long (s), and the Drack she finds in her blanket afterwards.</summary>
    public sealed record DozeSpec((int Least, int Most) Seconds, (int Least, int Most) Pays);

    /// <summary>A crop she blows bare (Brain.Dandelion.cs): in how many breaths, how many seeds that is, and the Drack they come to together.</summary>
    public sealed record BlowSpec(int Puffs, int Seeds, (int Least, int Most) Pays);

    /// <summary>A crop that goes off (Brain.Bomb.cs): how many gems for her collection the blast throws up and how much rarer than a dig they are,
    /// how many bits of gem besides, the Drack those come to together, and how hard it knocks a pointer that is too near (1 = an arrow).</summary>
    public sealed record BombSpec(int Gems, double Luck, int Shards, (int Least, int Most) Pays, float Flick);

    /// <summary>A crop that gets up and works (Brain.Rootlings.cs): the categories of the two finds they bring and how much luck goes into them,
    /// the Drack the big coin is worth, and the seconds in the ground from leaf to bud and from bud to flower.</summary>
    public sealed record CrewSpec(string[] Gifts, double Luck, (int Least, int Most) Pays, double Ripen);

    /// <summary>A crop that brings the moon up (Brain.HarvestMoon.cs): how many plants grow under it, how many each bears, the seconds it takes to
    /// climb and stays up there, and how many times likelier it is in the nights of a real full moon.</summary>
    public sealed record MoonSpec(int Plants, (int Least, int Most) Bears, double Rise, double Stays, double FullMoon);

    public readonly List<Crop> Crops = new();
    public readonly Dictionary<string, string[]> Lines = new();
    public (double Min, double Max) Every = (900, 1800);
    public double Retry = 60, Patch = 180, Ripe = 120, Grow = 5, Fetch = 10, Move = 60;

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
        data.Fetch = Num("fetch", data.Fetch);
        data.Move = Num("move", data.Move);
        foreach (var v in d.ContainsKey("crops") ? d["crops"].AsGodotArray() : new Godot.Collections.Array())
        {
            var c = v.AsGodotDictionary();
            data.Crops.Add(new Crop(c["id"].AsString(), c.ContainsKey("weight") ? c["weight"].AsDouble() : 1,
                c.ContainsKey("name") ? c["name"].AsString() : "", c.ContainsKey("gives") ? c["gives"].AsString() : "",
                c.ContainsKey("event") && c["event"].AsBool(), c.ContainsKey("chance") ? c["chance"].AsDouble() : 0,
                c.ContainsKey("field") ? ReadField(c["field"].AsGodotDictionary()) : null,
                c.ContainsKey("cow") ? ReadCow(c["cow"].AsGodotDictionary()) : null,
                c.ContainsKey("pull") ? ReadPull(c["pull"].AsGodotDictionary()) : null,
                c.ContainsKey("sun") ? ReadSun(c["sun"].AsGodotDictionary()) : null,
                c.ContainsKey("shoot") ? ReadShoot(c["shoot"].AsGodotDictionary()) : null,
                c.ContainsKey("bean") ? ReadBean(c["bean"].AsGodotDictionary()) : null,
                c.ContainsKey("pipe") ? ReadPipe(c["pipe"].AsGodotDictionary()) : null,
                c.ContainsKey("groove") ? ReadGroove(c["groove"].AsGodotDictionary()) : null,
                c.ContainsKey("doze") ? ReadDoze(c["doze"].AsGodotDictionary()) : null,
                c.ContainsKey("blow") ? ReadBlow(c["blow"].AsGodotDictionary()) : null,
                c.ContainsKey("bomb") ? ReadBomb(c["bomb"].AsGodotDictionary()) : null,
                c.ContainsKey("crew") ? ReadCrew(c["crew"].AsGodotDictionary()) : null,
                c.ContainsKey("moon") ? ReadMoon(c["moon"].AsGodotDictionary()) : null));
        }
        foreach (var (k, v) in d.ContainsKey("say") ? d["say"].AsGodotDictionary() : new Godot.Collections.Dictionary())
            data.Lines[k.AsString()] = v.AsGodotArray().Select(x => x.AsString()).ToArray();
        return data;
    }

    static CowSpec ReadCow(Godot.Collections.Dictionary c)
    {
        var (inside, pays) = (c["inside"].AsGodotArray(), c["pays"].AsGodotArray());
        return new CowSpec((inside[0].AsDouble(), inside[1].AsDouble()), c["knock"].AsDouble(), (pays[0].AsInt32(), pays[1].AsInt32()),
            c["gifts"].AsGodotArray().Select(x => x.AsString()).ToArray(), c["luck"].AsDouble(), c["cake_chance"].AsDouble());
    }

    static PullSpec ReadPull(Godot.Collections.Dictionary p)
    {
        var pays = p["pays"].AsGodotArray();
        return new PullSpec(p["find"].AsString(), (pays[0].AsInt32(), pays[1].AsInt32()), p["muffs"].AsGodotArray().Select(x => x.AsString()).ToArray());
    }

    static SunSpec ReadSun(Godot.Collections.Dictionary s)
    {
        var (every, pays) = (s["every"].AsGodotArray(), s["pays"].AsGodotArray());
        return new SunSpec(s["suns"].AsInt32(), (every[0].AsDouble(), every[1].AsDouble()), s["lying"].AsInt32(), (pays[0].AsInt32(), pays[1].AsInt32()),
            s["big"].AsInt32(), s["leaves"].AsString());
    }

    static ShootSpec ReadShoot(Godot.Collections.Dictionary s)
    {
        var (every, burst, pays) = (s["every"].AsGodotArray(), s["burst"].AsGodotArray(), s["pays"].AsGodotArray());
        return new ShootSpec(s["peas"].AsInt32(), (every[0].AsDouble(), every[1].AsDouble()), (burst[0].AsInt32(), burst[1].AsInt32()), s["flick"].AsSingle(),
            s["patience"].AsDouble(), (pays[0].AsInt32(), pays[1].AsInt32()), s["leaves"].AsGodotArray().Select(x => x.AsString()).ToArray());
    }

    static BeanSpec ReadBean(Godot.Collections.Dictionary b)
    {
        var (aloft, pays) = (b["aloft"].AsGodotArray(), b["pays"].AsGodotArray());
        return new BeanSpec((aloft[0].AsDouble(), aloft[1].AsDouble()), (pays[0].AsInt32(), pays[1].AsInt32()),
            b["gifts"].AsGodotArray().Select(x => x.AsString()).ToArray(), b["luck"].AsDouble(), b["egg"].AsString(), b["egg_chance"].AsDouble());
    }

    static DozeSpec ReadDoze(Godot.Collections.Dictionary z)
    {
        var (seconds, pays) = (z["seconds"].AsGodotArray(), z["pays"].AsGodotArray());
        return new DozeSpec((seconds[0].AsInt32(), seconds[1].AsInt32()), (pays[0].AsInt32(), pays[1].AsInt32()));
    }

    static BlowSpec ReadBlow(Godot.Collections.Dictionary b)
    {
        var pays = b["pays"].AsGodotArray();
        return new BlowSpec(b["puffs"].AsInt32(), b["seeds"].AsInt32(), (pays[0].AsInt32(), pays[1].AsInt32()));
    }

    static CrewSpec ReadCrew(Godot.Collections.Dictionary c)
    {
        var pays = c["pays"].AsGodotArray();
        return new CrewSpec(c["gifts"].AsGodotArray().Select(g => g.AsString()).ToArray(), c["luck"].AsDouble(), (pays[0].AsInt32(), pays[1].AsInt32()), c["ripen"].AsDouble());
    }

    static MoonSpec ReadMoon(Godot.Collections.Dictionary m)
    {
        var bears = m["bears"].AsGodotArray();
        return new MoonSpec(m["plants"].AsInt32(), (bears[0].AsInt32(), bears[1].AsInt32()), m["rise"].AsDouble(), m["stays"].AsDouble(), m["full_moon"].AsDouble());
    }

    static BombSpec ReadBomb(Godot.Collections.Dictionary b)
    {
        var pays = b["pays"].AsGodotArray();
        return new BombSpec(b["gems"].AsInt32(), b["luck"].AsDouble(), b["shards"].AsInt32(), (pays[0].AsInt32(), pays[1].AsInt32()), b["flick"].AsSingle());
    }

    static GrooveSpec ReadGroove(Godot.Collections.Dictionary g)
    {
        var pays = g["pays"].AsGodotArray();
        return new GrooveSpec(g["verses"].AsInt32(), (pays[0].AsInt32(), pays[1].AsInt32()));
    }

    static PipeSpec ReadPipe(Godot.Collections.Dictionary p)
    {
        var pays = p["pays"].AsGodotArray();
        return new PipeSpec(p["bonks"].AsInt32(), (pays[0].AsInt32(), pays[1].AsInt32()), p["hides"].AsGodotArray().Select(x => x.AsString()).ToArray());
    }

    static FieldSpec ReadField(Godot.Collections.Dictionary f)
    {
        var pays = f["pays"].AsGodotArray();
        return new FieldSpec(f["kind"].AsString(), f["tree"].AsBool(), f["pods"].AsInt32(), f["step"].AsDouble(), (pays[0].AsInt32(), pays[1].AsInt32()),
            f["crystal"].AsString(), f["crystal_chance"].AsDouble());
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
            LoadWish(saved);
        }
        _body.UsePlot(plot);
        _body.PlantOnWander = () => PlantWaiting && !_busy && (BeginTend() || ReturnToPlant());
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
        EndShooting();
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
    bool PlantWaiting => _plot != null && PlantStage is 0 or 3 && (PatchOut || GemsLie || CrewWaits || RowWaits);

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
        if (MeteorHere || WalkerHere) { NextSprout(PlantData.Retry); return false; }      // (one thing at a time)
        if (Collection.Count(PlantData.Can) == 0 || PlantData.Crops.Count == 0 || _body.Asleep) { NextSprout(); return false; }
        if (_body.PlantSpot(PatchWidth, _rng.Randf) is not { } foot) { NextSprout(PlantData.Retry); return false; }
        Crop = forced.Length > 0 ? forced : RollCrop();
        if (PlantPicture(0) is not { } seeds) { Crop = ""; return false; }
        PlantStage = 0;
        PlacePatch(foot, seeds);
        if (forced.Length == 0 && _wished && EventPlant) { SetWish(false); SayField("dandy_true"); }
        _sprout!.Stop();
        _fade!.Start(PlantData.Patch);
        return true;
    }

    string RollCrop()
    {
        var events = PlantData.Crops.Where(c => c.Event && (c.Field == null || _field != null) && (c.Cow == null || _cow is { Loaded: true }) && (c.Sun == null || _suns != null) && (c.Bean == null || StalkReady) && (c.Pipe == null || PipeWeapons().Count > 0) && (c.Blow == null || (_seeds != null && !_wished)) && (c.Bomb == null || _bombs is { Loaded: true }) && (c.Crew == null || _crew is { Loaded: true }) && (c.Moon == null || _moon is { Loaded: true })).ToList();
        var chance = _rng.Randf() * (_wished ? (float)events.Sum(ChanceOf) : 1);      // (a dandelion's wish: one of them for sure)
        foreach (var e in events)
            if ((chance -= (float)ChanceOf(e)) < 0) return e.Id;
        if (_wished && events.Count > 0) return events[^1].Id;
        // what she has little of is likelier, so that with many crops a recipe still fills up
        double Weight(PlantData.Crop c) => c.Gives.Length > 0 ? c.Weight : c.Weight / (1 + Pantry.Stock(c.Id));
        var crops = PlantData.Crops.Where(c => !c.Event).ToList();
        var roll = _rng.Randf() * crops.Sum(Weight);
        return (crops.FirstOrDefault(c => (roll -= Weight(c)) <= 0) ?? crops[^1]).Id;
    }

    void PlacePatch(Vector2 foot, Texture2D picture)
    {
        if (_plot == null) return;
        PlantFoot = foot;
        var wide = BodySprite.WindowSize.X * 2 + 200;
        var high = BodySprite.WindowSize.Y + 60;
        if (PullCrop != null || BombCrop != null) high = Math.Max(high, BodyController.PullHeight);
        var top = (int)foot.Y - high;
        var scene = _plot.Show;
        (scene.Plant, scene.PlantFoot, scene.PlantSquash, scene.Out) = (picture, PlantFoot, Vector2.One, true);
        _plot.Begin(new Rect2I((int)foot.X - wide / 2, top, wide, (int)foot.Y - top));
        RaisePlot();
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
        if (MoonCrop is { } moon) { BeginMoon(moon); return; }
        PromisePlant();
        if (FieldCrop is { } field) { BeginField(field); return; }
        if (CowCrop != null) { BeginCow(); return; }
        _grow!.Start(PlantData.Grow / 3 / Math.Max(0.1f, _body.PlantSpeed));
    }

    void GrowOn()
    {
        if (PlantStage is < 0 or > 2) return;
        if (FieldCrop is { } field) { GrowField(field); return; }
        SetPlantStage(PlantStage + 1);
        if (CowCrop != null) GrowCow();
        if (PlantStage == 1 && _body.Planting) SayPlant("grow");          // she is standing there watching
        if (PlantStage < 3) { _grow!.Start(PlantData.Grow / 3 / Math.Max(0.1f, _body.PlantSpeed)); return; }
        _fade!.Start(PlantData.Ripe);
        _takenFor = 0;
        _fetchRipe!.Start(PlantData.Fetch / 2);
        if (SunCrop is { } sun) BeginShine(sun);
        if (ShootCrop != null) BeginShooting();
        if (BeanCrop != null) SayPlant("bean_up");
        if (PipeCrop != null) BeginPipe();
        if (GrooveCrop != null) BeginGroove();
        if (DozeCrop != null) BeginPoppies();
        if (BlowCrop != null) BeginDandelion();
        if (BombCrop != null) BeginBomb();
        if (CrewCrop != null) BeginCrew();
    }

    const string PlantScene = "plant";           // what it owes her is kept under this name (Owed)
    double _takenFor;                            // seconds an event plant's spot has been taken

    bool EventPlant => PlantStage >= 0 && PlantData.Crops.Any(c => c.Id == Crop && c.Event);

    /// <summary>An event plant is watered: what it will give her is settled now, whatever becomes of the plant.</summary>
    void PromisePlant()
    {
        if (!EventPlant) return;
        if (FieldCrop is { } field)
        {
            HandOverLate(PlantScene);
            Owed.Promise(PlantScene, FieldPrize(field));
            return;
        }
        if ((CowCrop is { } cow ? CowPrize(cow) : PullCrop is { } pull ? PullPrize(pull) : SunCrop is { } sun ? SunPrize(sun) : ShootCrop is { } shoot ? ShootPrize(shoot) : BeanCrop is { } bean ? BeanPrize(bean) : PipeCrop is { } pipe ? PipePrize(pipe) : GrooveCrop is { } groove ? GroovePrize(groove) : DozeCrop is { } doze ? DozePrize(doze) : BlowCrop is { } blow ? BlowPrize(blow) : BombCrop is { } bomb ? BombPrize(bomb) : CrewCrop is { } crew ? CrewPrize(crew) : null) is { } prize)
        {
            HandOverLate(PlantScene);
            Owed.Promise(PlantScene, prize);
            return;
        }
        var gem = Finds.Toward(Finds.Pick(_rng.Randf, category: "gem", luck: 4), Collection, _rng.Randf, new[] { "gem" });
        if (gem == null) return;
        HandOverLate(PlantScene);                      // (left over from before a restart)
        Owed.Promise(PlantScene, new Owed.Prize(Finds: new[] { gem.Id }));
    }

    /// <summary>A started event plant is hers to finish: when its place stays taken it finds another.</summary>
    void KeepEventPlant()
    {
        if (_plot == null || _body.Planting || Trip != Expedition.Home || _body.Asleep) return;
        if (BombCrop != null && _bombPhase > 0) { KeepGems(); return; }
        if (CrewPlucked) { KeepCrew(); return; }
        if (MoonRow) { KeepRow(); return; }
        if (_plot.Show.Out) { _takenFor = 0; return; }
        if ((_takenFor += PlantData.Fetch) < PlantData.Move || _body.PlantSpot(PatchWidth, _rng.Randf) is not { } foot) return;
        if (CowUp) { MoveCow(foot); _takenFor = 0; return; }
        if (PlantPicture(PlantStage) is not { } picture) return;
        PlacePatch(foot, picture);
        MoveSuns();
        SyncShooter();
        SyncPipe();
        SyncGroove();
        SyncPoppies();
        SyncDandelion();
        SyncBomb();
        MoveCrew();
        _takenFor = 0;
    }

    /// <summary>On a pause: from another monitor she goes back to an event plant she has begun.</summary>
    bool ReturnToPlant()
    {
        if (!EventPlant || PlantStage == 0 || (BlowCrop is { } blow && _puffs >= blow.Puffs) || (BombCrop != null && _bombPhase == 2) || (CrewPlucked && !CrewWaits && _crewPhase > 0) || !_body.IdleOnGround) return false;
        bool Holds(Rect2I r) => PlantFoot.X >= r.Position.X && PlantFoot.X < r.End.X;
        if (Holds(_body.UsableRect())) return false;
        foreach (var screen in _body.Screens()) if (Holds(screen)) return _body.CrossToScreen(screen, 1.6f, () => { });
        return false;
    }

    /// <summary>Ripe and she is up on a window: she comes down for it.</summary>
    void FetchRipe()
    {
        if (PlantStage != 3) return;
        if (_body.State == BodyController.BodyState.Perched && _body.CanAct && !_busy && PatchOut) _body.DropDown(_ => { });
        else if (FieldUp) KeepField();
        else if (EventPlant) { KeepEventPlant(); KeepSuns(); }
        _fetchRipe!.Start(PlantData.Fetch);
    }

    Texture2D? PickPlant()
    {
        if (PlantStage != 3) return null;
        if (ShootCrop is { } shoot) return PickPod(shoot);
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
                picture = Owed.For(PlantScene)?.Finds.FirstOrDefault() is { } gem ? BodySprite.FindPicture(gem) : null;
                if (picture != null) { name = HandOver(PlantScene) ?? name; moment = "golden"; }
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
        if (_body.State == BodyController.BodyState.Carried) { _fade!.Start(10); return; }      // or put down
        if (EventPlant && PlantStage > 0) return;                                      // begun, it waits for as long as it takes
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
        if (PlantStage is > 0 and < 4 && EventPlant) HandOverLate(PlantScene);
        PlantStage = -1;
        Crop = "";
        if (how.Length > 0) LastPlant = how;
        _plot?.PutAway();
        _field?.Leave();
        EndCow();
        EndShine();
        EndShooting();
        EndPipe();
        EndGroove();
        EndPoppies();
        EndDandelion();
        EndBombs();
        EndCrew();
        EndMoon();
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
        SyncField();
        SyncCow();
        SyncSuns();
        SyncShooter();
        SyncPipe();
        SyncGroove();
        SyncPoppies();
        SyncDandelion();
        SyncBomb();
        SyncCrew();
        SyncMoon();
        if (PatchOut || GemsLie || CrewPlucked || MoonRow) RaisePlot();
    }

    void RaisePlot()
    {
        if (_pipeFight) return;                    // (her weapon is in front of it)
        RaiseMoon();                               // (behind her and all the rest)
        RaiseField();
        RaiseCow();
        RaiseSuns();
        RaiseStalk();
        RaiseSeeds();
        if (_plot != null) _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, _plot.GetWindowId()));
        RaiseCrew();
        RaiseRow();
        RaiseMeteor();                             // (a field grows up out of the stone it came in)
        RaiseBomb();                               // (the bomb in her hands is in front of all of it)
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
        if (FieldCrop != null && PlantStage == 3) return BeginChop();
        if (CowCrop != null && PlantStage == 3) return BeginCake();
        if (SunCrop != null && PlantStage == 3) return BeginGather();
        if (BeanCrop is { } bean && PlantStage == 3) return BeginClimb(bean);
        if (PipeCrop is { } pipe && PlantStage == 3) return BeginBonk(pipe);
        if (GrooveCrop is { } groove && PlantStage == 3) return BeginDance(groove);
        if (DozeCrop is { } doze && PlantStage == 3) return BeginDoze(doze);
        if (BlowCrop is { } blow && PlantStage == 3) return BeginBlow(blow);
        if (BombCrop != null && PlantStage == 3 && _bombPhase > 0) return BeginGems();
        if (CrewCrop != null && PlantStage == 3) return BeginRootlings();
        if (MoonCrop != null && PlantStage == 3) return BeginRow();
        if (ShootCrop != null && PlantStage == 3 && !_podRipe) return false;            // (it is still shooting)
        var ripe = PlantStage == 3;
        var planted = Crop;
        MoodTick();
        if (!_body.TendPlant(new BodyController.TendPlan(PlantFoot,
                () => PlantStage == 3,
                () => Crop == planted && PlantStage is >= 0 and <= 3 && ((FieldCrop == null && CowCrop == null && SunCrop == null && BeanCrop == null && PipeCrop == null && GrooveCrop == null && DozeCrop == null && BlowCrop == null && CrewCrop == null && MoonCrop == null && (ShootCrop == null || _podRipe)) || PlantStage == 0),      // (a field takes its time: she does not stand and wait)
                WaterPlant,
                PickPlant,
                Watering: () => SayPlant("water"),
                Ended: done => { PullEnded(done); BombEnded(done); SyncPlants(); if (done) Changed?.Invoke(); }, Pull: PlanPull(), Bomb: PlanBomb()))) return false;
        SayPlant(ripe ? "back" : "notice");
        return true;
    }

    /// <summary>For the debug window.</summary>
    public string PlantSummary()
    {
        var can = Collection.Count(PlantData.Can) > 0 ? "yes" : "no (she forges it from two tin cans and a bent nail)";
        var patch = PlantStage < 0 ? "no patch" : $"{Crop}, stage {PlantStage}{(PatchOut ? "" : " (hidden: something has the spot)")}{FieldSummary()}{CowSummary()}{SunSummary()}{ShooterSummary()}{StalkSummary()}{PipeSummary()}{GrooveSummary()}{DozeSummary()}{DandelionSummary()}{BombSummary()}{CrewSummary()}{MoonSummary()}";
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

    /// <summary>Debug: how often event plants come up, without planting anything.</summary>
    public string DebugPlantDice()
    {
        var events = Enumerable.Range(0, 50).Select(_ => RollCrop()).Where(id => PlantData.Crops.First(c => c.Id == id).Event).ToList();
        return $"{events.Count} of 50 patches would be event plants{(events.Count > 0 ? $" ({string.Join(", ", events)})" : "")}";
    }

    /// <summary>Debug: she sees to the patch now.</summary>
    public string DebugTend()
    {
        if (PlantStage is not (0 or 3)) return "no patch that wants her";
        return BeginTend() ? "off she goes" : "she cannot right now (on the ground, on the patch's screen, doing nothing else)";
    }
}
