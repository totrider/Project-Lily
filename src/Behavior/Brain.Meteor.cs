using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>What comes down from the sky, and how often (assets/data/meteors.json, which explains the numbers).</summary>
public sealed class MeteorData
{
    public const string Path = "res://assets/data/meteors.json";

    /// <summary><see cref="Crop"/>: it seeds this tiberium field (plants.json); "" = it is cracked open. <see cref="Night"/>: the hours it comes in, null = any.
    /// <see cref="Egg"/>: it opens by itself (Brain.Egg.cs), <see cref="Poke"/> = copper for a click on what was in it. <see cref="Maybe"/>: a find and its chance.
    /// <see cref="Pieces"/>: space junk, one of these (Brain.Junk.cs).
    /// <see cref="Babies"/>: a dinosaur's egg is in it (Brain.Dino.cs), with one of these; <see cref="Gifts"/> = the kinds of thing it brings her.</summary>
    public sealed record Kind(string Id, double Weight, (int Least, int Most) Pays, string[] Finds, int Gems, double Luck, int Strikes, string Crop, (int From, int To)? Night, bool Egg, (int Least, int Most) Poke, (string Find, double Chance)[] Maybe,
        (string Id, double Weight)[] Babies, string[] Gifts, Piece[] Pieces)
    {
        public bool At(int hour) => Night is not { } n || (n.From <= n.To ? hour >= n.From && hour < n.To : hour >= n.From || hour < n.To);
    }

    /// <summary>One of the things that fall out of orbit: <see cref="Keep"/> = what it is known for (one of these), <see cref="Also"/> = one find of each of these categories.</summary>
    public sealed record Piece(string Id, double Weight, string[] Keep, string[] Also, double Luck);

    public (double Min, double Max) Every = (5400, 10800);
    public double Retry = 120, Present = 300, Fetch = 10, Move = 60, Cool = 9;
    public (int Least, int Most) Beside = (100, 240);
    public float Elsewhere = 0.35f;
    public double Saving = 2;
    public int Pokes = 3;
    /// <summary>Space junk: the chance of a second one of what a piece is known for; clicks until the slab goes without her.</summary>
    public float Again = 0.25f;
    public int Knocks = 4;
    /// <summary>The dinosaur's egg: seconds of sitting until it hatches, what a click is worth, how often it is looked at; how long the baby stays (s).</summary>
    public double Warm = 45, WarmClick = 4, Tick = 1;
    public (double Min, double Max) Follow = (150, 270);
    public List<Kind> Kinds { get; } = new();
    public Dictionary<string, string[]> Lines { get; } = new();

    public static MeteorData Load(string path = Path)
    {
        var data = new MeteorData();
        var parsed = Json.ParseString(FileAccess.GetFileAsString(path));
        if (parsed.VariantType != Variant.Type.Dictionary) { GD.PushError($"Lily: cannot read {path}"); return data; }
        var d = parsed.AsGodotDictionary();
        var every = d["every_minutes"].AsGodotArray();
        data.Every = (every[0].AsDouble() * 60, every[1].AsDouble() * 60);
        (data.Retry, data.Present, data.Fetch, data.Move, data.Cool) = (d["retry_seconds"].AsDouble(), d["present_seconds"].AsDouble(), d["fetch"].AsDouble(), d["move"].AsDouble(), d["cool"].AsDouble());
        var beside = d["beside"].AsGodotArray();
        data.Beside = (beside[0].AsInt32(), beside[1].AsInt32());
        data.Elsewhere = d["elsewhere"].AsSingle();
        data.Saving = d["saving"].AsDouble();
        data.Pokes = d["pokes"].AsInt32();
        (data.Again, data.Knocks) = (d["again"].AsSingle(), d["knocks"].AsInt32());
        (data.Warm, data.WarmClick) = (d["warm_seconds"].AsDouble(), d["warm_click"].AsDouble());
        var follow = d["follow_seconds"].AsGodotArray();
        data.Follow = (follow[0].AsDouble(), follow[1].AsDouble());
        foreach (var v in d["kinds"].AsGodotArray())
        {
            var k = v.AsGodotDictionary();
            (int, int) Pair(string key) { var a = k[key].AsGodotArray(); return (a[0].AsInt32(), a[1].AsInt32()); }
            data.Kinds.Add(new Kind(k["id"].AsString(), k["weight"].AsDouble(), k.ContainsKey("pays") ? Pair("pays") : (0, 0),
                k.ContainsKey("finds") ? k["finds"].AsGodotArray().Select(x => x.AsString()).ToArray() : Array.Empty<string>(),
                k.ContainsKey("gems") ? k["gems"].AsInt32() : 0, k.ContainsKey("luck") ? k["luck"].AsDouble() : 1, k.ContainsKey("strikes") ? k["strikes"].AsInt32() : 0,
                k.ContainsKey("crop") ? k["crop"].AsString() : "", k.ContainsKey("night") ? Pair("night") : null,
                k.ContainsKey("egg") && k["egg"].AsBool(), k.ContainsKey("poke") ? Pair("poke") : (0, 0),
                k.ContainsKey("maybe") ? k["maybe"].AsGodotDictionary().Select(m => (m.Key.AsString(), m.Value.AsDouble())).ToArray() : Array.Empty<(string, double)>(),
                k.ContainsKey("babies") ? k["babies"].AsGodotDictionary().Select(m => (m.Key.AsString(), m.Value.AsDouble())).ToArray() : Array.Empty<(string, double)>(),
                k.ContainsKey("gifts") ? k["gifts"].AsGodotArray().Select(x => x.AsString()).ToArray() : Array.Empty<string>(),
                k.ContainsKey("pieces") ? k["pieces"].AsGodotArray().Select(x => x.AsGodotDictionary()).Select(x =>
                {
                    string[] Names(string key) => x.ContainsKey(key) ? x[key].AsGodotArray().Select(n => n.AsString()).ToArray() : Array.Empty<string>();
                    return new Piece(x["id"].AsString(), x["weight"].AsDouble(), Names("keep"), Names("also"), x.ContainsKey("luck") ? x["luck"].AsDouble() : 1);
                }).ToArray() : Array.Empty<Piece>()));
        }
        foreach (var (moment, lines) in d["say"].AsGodotDictionary()) data.Lines[moment.AsString()] = lines.AsGodotArray().Select(x => x.AsString()).ToArray();
        return data;
    }
}

/// <summary>
/// Meteors (an event of its own; Design/meteors.md). A light in the sky, then something comes down beside her (<see cref="MeteorSky"/>) and lies
/// glowing in its crater (<see cref="MeteorWindow"/>). Once it has cooled she cracks it with her pickaxe, or the user clicks it open; a tiberium
/// one bursts by itself and seeds a field where it lies (Brain.Tiberium.cs takes over). What it gives is settled when the light appears (Owed).
/// Not a scene: picked up or called away, it waits for her. Hidden, or something full-screen in front: all of it is hers at once.
/// </summary>
public partial class Brain
{
    const string MeteorScene = "meteor";
    const float MeteorReach = 80;                // how near the pointer has to be to feel the strike, art px
    const float MeteorFlick = 1.2f;

    MeteorWindow? _meteor;
    MeteorSky? _sky;
    Timer? _meteorDue, _meteorCare;
    string _meteorSettings = "";
    bool _meteorsOn = true, _meteorWanted, _meteorThanked, _meteorWatched;
    bool _meteorFar;                             // it comes down on another monitor than hers
    int _meteorBlows, _meteorEarned, _meteorRun;
    double _meteorTaken;
    Vector2 _meteorFoot;
    readonly List<string> _meteorNames = new();

    public MeteorData MeteorData { get; set; } = MeteorData.Load();
    /// <summary>The one that is here; null = none.</summary>
    public MeteorData.Kind? Meteor { get; private set; }
    /// <summary>"" (none), "coming", "hot", "cool", "hatching" (tiberium), "opening" (the leathery egg), "staring" (the slab), "dino" (<see cref="DinoPhase"/>), "open", "done" (what is left of it fades).</summary>
    public string MeteorPhase { get; private set; } = "";
    public bool MeteorHere => MeteorPhase is not ("" or "done");
    public bool MeteorsOn => _meteorsOn;
    /// <summary>The hour of day (a test sets it).</summary>
    public Func<int> MeteorHour { get; set; } = () => DateTime.Now.Hour;

    /// <summary>Gives her a sky (after <see cref="StartPlants"/>).</summary>
    public void UseMeteors(MeteorWindow rock, MeteorSky sky, string settingsFile)
    {
        (_meteor, _sky, _meteorSettings) = (rock, sky, settingsFile);
        if (settingsFile.Length > 0)
        {
            var saved = new ConfigFile();
            saved.Load(settingsFile);
            _meteorsOn = (bool)saved.GetValue("meteors", "on", true);
        }
        sky.Falls += () => { if (MeteorPhase == "coming") { _body.MeteorFalls(); if (_meteorWatched) Face("meteor_fall"); } };
        sky.Struck += OnMeteorStruck;
        rock.Cooled += OnMeteorCooled;
        rock.RockClicked += () =>
        {
            if (!HitMeteor() || _meteorThanked) return;
            _meteorThanked = true;
            SayMeteor("click");
        };
        rock.LootClicked += loot =>
        {
            if (MeteorPhase != "open") return;
            var last = _meteor.Lying.Count(l => l.Gone < 0) <= 1;
            TakeFromMeteor(loot, false);
            if (!last) SayMeteor("caught");
        };
        AddChild(_meteorDue = new Timer { OneShot = true });
        _meteorDue.Timeout += () =>
        {
            _meteorWanted = true;                                       // on her next pause
            _meteorDue.Start(MeteorData.Retry);
        };
        AddChild(_meteorCare = new Timer());
        _meteorCare.Timeout += CareForMeteor;
        _body.MeteorOnWander = OnMeteorPause;
        _sensor.ForegroundChanged += OnMeteorForeground;
        NextMeteor();
    }

    void ExitMeteors()
    {
        if (_meteor == null) return;
        _sensor.ForegroundChanged -= OnMeteorForeground;
        _body.MeteorOnWander = null;
        _meteor = null;
    }

    /// <summary>The settings sheet's tick.</summary>
    public void SetMeteorsOn(bool on)
    {
        _meteorsOn = on;
        if (_meteorSettings.Length > 0)
        {
            var saved = new ConfigFile();
            saved.Load(_meteorSettings);
            saved.SetValue("meteors", "on", on);
            saved.Save(_meteorSettings);
        }
        if (_meteor == null) return;
        if (!on) CutMeteor();
        NextMeteor();
    }

    void NextMeteor()
    {
        _meteorWanted = false;
        _meteorDue?.Stop();
        if (_meteorsOn) _meteorDue?.Start(_rng.RandfRange((float)MeteorData.Every.Min, (float)MeteorData.Every.Max));
    }

    // ---- it comes --------------------------------------------------------------------------------

    bool MeteorCan(MeteorData.Kind k) => _meteor!.Has(k.Id) && _sky!.Has(k.Id) && (!k.Egg || _leaper?.Has() == true) && DinoCan(k) && JunkCan(k)
        && (k.Crop.Length == 0 || (_plantsOn && _plot != null && _field != null && PlantData.Crops.Any(c => c.Id == k.Crop && c.Field != null)));

    MeteorData.Kind? RollMeteor()
    {
        var hour = MeteorHour();
        var kinds = MeteorData.Kinds.Where(k => k.At(hour) && MeteorCan(k)).ToList();
        // digging never brings up what only falls from the sky, so while she saves up for something that takes it, its meteor is likelier
        var lacks = Finds.Goals(Collection).SelectMany(g => Finds.StillToFind(g, Collection)).Where(m => m.Thing.Sky).Select(m => m.Thing.Id).ToHashSet();
        double Weight(MeteorData.Kind k) => k.Weight * (k.Finds.Any(lacks.Contains) ? MeteorData.Saving : 1);
        var roll = _rng.Randf() * kinds.Sum(Weight);
        return kinds.FirstOrDefault(k => (roll -= Weight(k)) <= 0) ?? kinds.LastOrDefault();
    }

    /// <summary>Why none can come down just now; "" = it can.</summary>
    string MeteorWaits => _meteor == null ? "no meteors in this mode"
        : MeteorPhase.Length > 0 ? "there is one already"
        : WalkerHere ? "the walking machine is here"
        : PlantStage >= 0 ? "something is in the ground on the taskbar"
        : Trip != Expedition.Home ? "she is not home"
        : ShopHere ? "the shop is here"
        : _busy || _body.StayingNear || !_body.IdleOnGround ? "she is not free (on the ground, doing nothing else)"
        : _body.Asleep || _sensor.IsFullscreen(_sensor.GetForeground()) ? "she is hidden, or something full-screen is in front" : "";

    bool OnMeteorPause()
    {
        if (_busy) return false;
        if (MeteorHere) return BeginMeteor() || ReturnToMeteor();
        if (!_meteorWanted || !_meteorsOn || (IdleFor?.Invoke() ?? 0) >= MeteorData.Present) return false;
        if (MeteorWaits.Length > 0) return false;
        _meteorWanted = false;                                           // (the timer asks again after a while)
        return RollMeteor() is { } kind && MeteorComes(kind);
    }

    int MeteorWidth => WidthOf(Meteor);
    static int WidthOf(MeteorData.Kind? kind) => Mathf.RoundToInt((kind is { Pieces.Length: > 0 } ? JunkArt.Wide - 16 : MeteorWindow.Wide) * BodySprite.ArtScale);

    /// <summary>Beside her, not on her, or anywhere on another monitor, where the taskbar is free. Null = nowhere.</summary>
    Vector2? MeteorSpot(bool elsewhere, MeteorData.Kind kind)
    {
        var art = BodySprite.ArtScale;
        var screen = _body.UsableRect();
        var spots = new List<Vector2>();
        var wide = WidthOf(kind);
        if (elsewhere)
        {
            foreach (var other in _body.Screens().Where(s => s.Position != screen.Position))
                for (var x = other.Position.X + 60 * art; x < other.End.X - 60 * art; x += 24 * art)
                    if (new Vector2(x, other.End.Y) is var at && _body.FieldSpotClear(at, wide, at)) spots.Add(at);
        }
        else for (var far = MeteorData.Beside.Least; far <= MeteorData.Beside.Most; far += 10)
            foreach (var side in new[] { -1, 1 })
            {
                var at = new Vector2(_body.CentreX + side * far * art, screen.End.Y);
                if (screen.HasPoint(new Vector2I((int)at.X, screen.End.Y - 1)) && _body.FieldSpotClear(at, wide, at)) spots.Add(at);
            }
        if (kind.Egg) spots.RemoveAll(at => EggSide(at) == 0);
        if (kind.Babies.Length > 0 || kind.Pieces.Length > 0) spots.RemoveAll(at => BroodSide(at) == 0);
        return spots.Count == 0 ? null : spots[_rng.RandiRange(0, spots.Count - 1)];
    }

    /// <summary>
    /// The way it comes: one of the angles it is drawn at, from either side, followed back up as far as there is any monitor to see it on. So
    /// it starts at the upper edge of a screen, or comes across from the one beside it. Not straight through her.
    /// </summary>
    (Vector2 From, int Angle) MeteorPath(Vector2 foot)
    {
        var art = BodySprite.ArtScale;
        var monitors = _body.Monitors();
        var home = monitors.FirstOrDefault(m => foot.X >= m.Position.X && foot.X < m.End.X, _body.UsableRect());
        var end = foot - new Vector2(0, MeteorSky.Lying * art);
        var her = new Vector2(_body.CentreX, _body.WindowPosition.Y + BodySprite.FeetY - 45 * art);
        var edge = (int)(27 * art);
        var ways = new List<(Vector2 From, int Angle, float Weight)>();
        (Vector2, int)? steep = null;
        for (var n = 0; n < MeteorSky.Angles.Length; n++)
            foreach (var side in new[] { -1, 1 })
            {
                var a = Mathf.DegToRad(MeteorSky.Angles[n]);
                var back = new Vector2(side * Mathf.Sin(a), -Mathf.Cos(a));
                var far = 0f;
                for (var s = 60 * art; s < 1700 * art; s += 6 * art)
                    if (monitors.Any(m => m.Grow(-edge).HasPoint((Vector2I)(end + back * s)))) far = s;
                if (far <= 0) continue;
                var from = end + back * far;
                if (n == 0 && (steep == null || side == Math.Sign(foot.X - her.X))) steep = (from, n);
                var along = Math.Clamp((her - end).Dot(back), 0, far);
                if ((end + back * along).DistanceTo(her) < 58 * art || foot.Y - from.Y < home.Size.Y * 0.55f) continue;
                ways.Add((from, n, home.HasPoint((Vector2I)from) ? 1 : 1.6f));
            }
        var roll = _rng.Randf() * ways.Sum(w => w.Weight);
        foreach (var way in ways) if ((roll -= way.Weight) <= 0) return (way.From, way.Angle);
        return steep ?? (end - new Vector2(0, 300 * art), 0);
    }

    Owed.Prize MeteorPrize(MeteorData.Kind kind)
    {
        if (PlantData.Crops.FirstOrDefault(c => c.Id == kind.Crop)?.Field is { } field) return FieldPrize(field);
        var finds = kind.Finds.Where(id => Finds.ById(id) != null).ToList();
        for (var i = 0; i < kind.Gems; i++)
            if (Finds.Toward(Finds.Pick(_rng.Randf, category: "gem", luck: kind.Luck), Collection, _rng.Randf, new[] { "gem" }) is { } gem) finds.Add(gem.Id);
        if (kind.Babies.Length > 0) finds.AddRange(DinoFinds(kind));
        finds.AddRange(JunkFinds(kind));
        foreach (var (find, chance) in kind.Maybe) if (_rng.Randf() < chance && Finds.ById(find) != null) finds.Add(find);
        return new Owed.Prize(Roll(kind.Pays), finds.ToArray());
    }

    bool MeteorComes(MeteorData.Kind kind, bool? elsewhere = null)
    {
        var far = elsewhere ?? (_body.Screens().Count > 1 && _rng.Randf() < MeteorData.Elsewhere);
        if (MeteorSpot(far, kind) is not { } foot)
        {
            if (elsewhere != null || !far || MeteorSpot(far = false, kind) is not { } near) return false;
            foot = near;
        }
        var run = ++_meteorRun;
        kind = PickJunk(kind);
        if (!_body.Watch(new BodyController.WatchPlan(foot.X, JunkEdge(_body.CentreX < foot.X ? -1 : 1, 22) + 14, moment =>
            {
                if (moment != "touch") return;
                SayMeteor("hot");
                Face("meteor_hot");
            },
            done =>
            {
                if (MeteorPhase == "coming") _meteorWatched = false;     // it comes down without her
                if (done && run == _meteorRun) GoToMeteor();
            }, far))) { Junk = ""; return false; }
        HandOverLate(MeteorScene);                                       // (left over from before a restart)
        Owed.Promise(MeteorScene, MeteorPrize(kind));
        (Meteor, MeteorPhase, _meteorFoot) = (kind, "coming", foot);
        _meteorFar = far;
        (_meteorBlows, _meteorEarned, _meteorTaken, _meteorThanked, _meteorWatched) = (0, 0, 0, false, true);
        _meteorNames.Clear();
        _meteorDue!.Stop();
        var speed = Math.Max(0.1f, _body.PlantSpeed);
        (_meteor!.Speed, _meteor.CoolSeconds, _sky!.Speed) = (speed, (float)MeteorData.Cool, speed);
        var (from, angle) = MeteorPath(foot);
        _sky.Begin(kind.Id, from, foot, angle);
        if (kind.Egg) _meteor.EggSide = _eggSide = EggSide(foot);
        _meteor.Begin(kind.Id, foot, MeteorSky.SignSeconds + _sky.FallSeconds);
        RaiseMeteor();
        _meteorCare!.Start(MeteorData.Fetch / speed);
        SayMeteor("see");
        Face("meteor_see");
        Changed?.Invoke();
        return true;
    }

    void OnMeteorStruck()
    {
        if (MeteorPhase != "coming" || _meteor == null) return;
        MeteorPhase = "hot";
        _meteor.Land();
        _body.MeteorStruck();
        // the pointer: only where a practice blow may touch it, and only if it is in the way
        var from = (Vector2)_body.Pointer() - (_meteorFoot - new Vector2(0, 16 * BodySprite.ArtScale));
        if (from.Length() < MeteorReach * BodySprite.ArtScale && StrayMayHit())
            Flick((from.LengthSquared() < 1 ? Vector2.Up : from.Normalized() + new Vector2(0, -0.35f)).Normalized(), MeteorFlick);
        SyncMeteor();
        if (!MeteorHere) return;
        RaiseMeteor();
        Face("meteor_land");
        SayMeteor(_meteorFar ? "land_far" : "land");
        Changed?.Invoke();
    }

    void OnMeteorCooled()
    {
        if (MeteorPhase != "hot" || Meteor is not { } kind) return;
        if (kind.Crop.Length > 0) { Hatch(0); return; }
        MeteorPhase = "cool";
        Changed?.Invoke();
        GoToMeteor();
    }

    // ---- a tiberium one hatches ------------------------------------------------------------------

    void Hatch(int stage)
    {
        if (Meteor == null || _meteor == null || (MeteorPhase != "hot" && MeteorPhase != "hatching")) return;
        if (stage == 0) { MeteorPhase = "hatching"; SayMeteor("seed"); Face("meteor_seed"); }
        else _meteor.Crack(stage);
        GetTree().CreateTimer((stage == 0 ? 0.5 : 0.75) / Math.Max(0.1f, _body.PlantSpeed)).Timeout += () =>
        {
            if (MeteorPhase != "hatching") return;
            if (stage < 3) Hatch(stage + 1); else SeedField();
        };
    }

    /// <summary>
    /// What is in it takes root: out through the stone, over the rim, down into the taskbar. Then the stone breaks open and flings out spores;
    /// from here on it is a tiberium field like any other, and its middle grows up out of the shell until that falls to pieces.
    /// </summary>
    void SeedField()
    {
        if (Meteor is not { } kind || Owed.For(MeteorScene) is not { } prize) return;
        if (PlantStage >= 0 || _plot == null || PlantData.Crops.FirstOrDefault(c => c.Id == kind.Crop)?.Field is not { } field) { CutMeteor(); return; }
        HandOverLate(PlantScene);
        Owed.Promise(PlantScene, prize);
        Owed.Settle(MeteorScene);
        (Crop, PlantStage) = (kind.Crop, 0);
        if (PlantPicture(0) is { } seeds) PlacePatch(_meteorFoot, seeds);
        _sprout!.Stop();
        BeginField(field, true);
        SyncPlants();
        _meteor!.TakeRoot();
        var run = _meteorRun;
        void Later(double seconds, Action then) => GetTree().CreateTimer(seconds / Math.Max(0.1f, _body.PlantSpeed)).Timeout += () => { if (run == _meteorRun) then(); };
        for (var i = 0; i < 4; i++)
        {
            var deep = i;
            Later(0.9 + 0.55 * i, () => { if (_sown && PlantStage == 1 && _field is { InUse: true }) { _field.Pods[0].Roots = deep; _field.Refresh(); } });
        }
        Later(3.0, () =>
        {
            if (MeteorPhase == "done") { _meteor!.Crack(4); SayMeteor("spores"); }
            if (_sown && (PlantStage is 1 or 2 or 3) && _field is { InUse: true, Pods.Count: > 0 }) _field.KeepRoots(_field.Pods[0], _meteor!.GrownRoots);
            OpenField(field, _meteorFoot - new Vector2(0, 26 * BodySprite.ArtScale));      // (it opens whether the stone still shows or not)
        });
        Later(3.0 + field.Step * 2.3, () => _meteor!.Burst());
        EndMeteor(3.6 + field.Step * 2.3);
    }

    // ---- cracking it -----------------------------------------------------------------------------

    bool BeginMeteor()
    {
        if (MeteorPhase == "dino") return BeginDino();
        if (_meteor is not { Out: true } || Meteor is not { } kind) return false;
        if (MeteorPhase == "open") return BeginHaul();
        if (MeteorPhase != "cool") return false;
        if (kind.Egg) return BeginEgg();
        if (JunkFirst(out var began)) return began;
        MoodTick();
        var again = _meteorBlows > 0;
        if (!_body.ChopField(new BodyController.ChopPlan(
            () => MeteorPhase == "cool" ? new BodyController.ChopTarget(_meteorFoot.X, (Junk.Length > 0 ? (JunkEdge(MeteorSide, 0) - 12) / 0.45f : 17) * BodySprite.ArtScale, Math.Max(1, kind.Strikes - _meteorBlows), _body.CentreX < _meteorFoot.X, () => MeteorPhase == "cool") : null,
            _ => HitMeteor(),
            done => { SyncMeteor(); if (done && MeteorPhase == "open") BeginHaul(); if (done && MeteorPhase == "dino") GoToMeteor(); }))) return false;
        SayMeteor(again ? "back" : "crack");
        return true;
    }

    /// <summary>One blow, hers or the user's: its share of the Drack, and the last one opens it. False if there is nothing to hit.</summary>
    bool HitMeteor()
    {
        if (MeteorPhase is not ("cool" or "staring") || Meteor is not { } kind || _meteor == null) return false;
        if (PokeJunk()) return true;
        if (MeteorPhase != "cool") return false;
        _meteor.Fling = -MeteorSide;
        var left = Math.Max(1, kind.Strikes - _meteorBlows);
        _meteorBlows++;
        if (kind.Egg) { if (left > 1) _meteor.KnockEgg(); else OpenEgg(); return true; }
        if (Owed.For(MeteorScene) is { } prize)
        {
            var share = prize.Copper / left;
            Owed.Promise(MeteorScene, prize with { Copper = prize.Copper - share });     // (saved before it is paid: never twice)
            _meteorEarned += share;
            Pay(share, "meteor", _meteorFoot - new Vector2(0, 30 * BodySprite.ArtScale));
        }
        if (left > 1) { _meteor.Crack(Math.Clamp(Mathf.CeilToInt(_meteorBlows * 4f / kind.Strikes), 1, 3)); return true; }
        if (kind.Babies.Length > 0) { BeginNest(); return true; }
        MeteorPhase = "open";
        _meteor.Crack(4);
        SpillMeteor();
        return true;
    }

    /// <summary>What was in it hops out beside it.</summary>
    void SpillMeteor()
    {
        var finds = (Owed.For(MeteorScene)?.Finds ?? Array.Empty<string>()).Where(id => BodySprite.FindPicture(id) != null).ToList();
        if (finds.Count == 0) { FinishMeteor(); return; }
        var places = LootPlaces(finds.Count);
        for (var i = 0; i < finds.Count; i++) _meteor!.Spill(BodySprite.FindPicture(finds[i])!, finds[i], places[i], 0.15f + 0.3f * i);
        Changed?.Invoke();
    }

    /// <summary>Beside the crater: the side she is on first, places nothing covers before the others.</summary>
    float[] LootPlaces(int count)
    {
        var art = BodySprite.ArtScale;
        var screen = _body.UsableRect();
        var side = _body.CentreX < _meteorFoot.X ? -1 : 1;
        var all = new[] { 52, -54, 70, -72, 86, -88 }.Select(d => side * d).Select(d => _meteorFoot.X + (d + Math.Sign(d) * Math.Max(0, JunkEdge(Math.Sign(d), 0) + 16 - 52)) * art).Where(x => x > screen.Position.X + 12 * art && x < screen.End.X - 12 * art)
            .OrderBy(x => _body.PlantSpotClear(new Vector2(x, _meteorFoot.Y), GemWidth) ? 0 : 1).ToList();
        while (all.Count < count) all.Add(_meteorFoot.X);
        return all.Take(count).ToArray();
    }

    bool BeginHaul()
    {
        if (MeteorPhase != "open" || _meteor == null) return false;
        MeteorWindow.Loot? at = null;
        return _body.Haul(new BodyController.HaulPlan(
            () =>
            {
                at = MeteorPhase == "open" ? _meteor.Lying.Where(l => l.Gone < 0 && l.To == null).OrderBy(l => Math.Abs(l.X - _body.CentreX)).FirstOrDefault() : null;
                return at is { } loot ? new BodyController.GatherTarget(loot.X, () => loot.Lies, () => MeteorPhase == "open" && loot.Gone < 0) : null;
            },
            () => at is { } loot && OfferLoot(loot),
            done => { if (!done) _meteor?.Drop(); SyncMeteor(); if (done) Changed?.Invoke(); }));
    }

    /// <summary>Up it goes into her hands; she shows it round and puts it away.</summary>
    bool OfferLoot(MeteorWindow.Loot loot)
    {
        if (!loot.Lies || Finds.ById(loot.Find) is not { } find) return false;
        _meteor!.Throw(loot, _body.Reach(loot.Picture), () =>
        {
            var tier = Finds.RarityOf(find);
            _body.Caught(loot.Picture, tier.Colour, tier.Excitement, () =>
            {
                var line = Finds.Line(find, Collection.Count(find.Id) + 1, _rng.Randf);
                TakeFromMeteor(loot, true);
                Face($"dig_{tier.Id}");
                if (line.Length == 0 || _body.Asleep) return 2.2;
                var seconds = SpeechBubble.ReadTime(line) + 0.3;
                _bubble.Say(line, seconds, _body.FindLift);
                return seconds;
            });
        });
        return true;
    }

    /// <summary>One of the things in it is hers. The last one ends it.</summary>
    void TakeFromMeteor(MeteorWindow.Loot loot, bool caught)
    {
        if (MeteorPhase != "open" || loot.Gone >= 0) return;
        if (!caught) _meteor!.Take(loot);
        if (Owed.For(MeteorScene) is { } prize)
        {
            var left = prize.Finds.ToList();
            if (left.Remove(loot.Find))
            {
                Owed.Promise(MeteorScene, prize with { Finds = left.ToArray() });
                Collection.Add(loot.Find);
                if (Finds.ById(loot.Find) is { } find) _meteorNames.Add($"{find.A} {find.Name}".Trim());
                if (!caught) Face("dig_keep");
            }
        }
        if (!_meteor!.Lying.Any(l => l.Gone < 0 && l != loot)) FinishMeteor();
        else Changed?.Invoke();
    }

    /// <summary>All of it is hers; what is left of the rock lies there a little longer.</summary>
    void FinishMeteor()
    {
        HandOver(MeteorScene);                                           // (whatever had no picture to hop out)
        Practise(Skills.Scavenging, "harvest");
        if (_meteorEarned > 0) _meteorNames.Add(Drack.Words(_meteorEarned));
        SayMeteor("done", _meteorNames.Count > 1 ? string.Join(", ", _meteorNames.Take(_meteorNames.Count - 1)) + " and " + _meteorNames[^1] : string.Join("", _meteorNames));
        EndMeteor(7);
    }

    /// <summary>Cut short: whatever it still owes her is hers now, and it is gone.</summary>
    void CutMeteor()
    {
        if (MeteorPhase.Length == 0) return;
        if (MeteorHere) HandOverLate(MeteorScene);
        EndMeteor(0);
        _body.MeteorGone();
        _body.PeerOver(false);
        if (Junk.Length > 0) _body.BroodOver();
    }

    void EndMeteor(double seconds)
    {
        var run = _meteorRun;
        MeteorPhase = "done";
        _meteorCare!.Stop();
        NextMeteor();
        Changed?.Invoke();
        void Clear()
        {
            if (MeteorPhase != "done" || run != _meteorRun) return;
            (MeteorPhase, Meteor, Junk) = ("", null, "");
            if (seconds > 0) { _meteor?.Leave(); _leaper?.Leave(); }
        }
        if (seconds > 0) { GetTree().CreateTimer(seconds / Math.Max(0.1f, _body.PlantSpeed)).Timeout += Clear; return; }
        _meteor?.PutAway();
        _sky?.PutAway();
        _leaper?.PutAway();
        EndDino();
        Clear();
    }

    // ---- while it is here ------------------------------------------------------------------------

    void OnMeteorForeground(Platform.WindowId id)
    {
        if (MeteorPhase.Length == 0) return;
        SyncMeteor();
        RaiseMeteor();
    }

    /// <summary>She was hidden, something full-screen came, something is in its place now.</summary>
    public void SyncMeteor()
    {
        if (_meteor == null || MeteorPhase.Length == 0) return;
        if (_body.Asleep || _sensor.IsFullscreen(_sensor.GetForeground())) { CutMeteor(); return; }
        _meteor.Out = _body.PlantSpotClear(_meteorFoot, MeteorWidth);
        _meteor.Refresh();
        if (_nest != null) _nest.Out = _meteor.Out || DinoPhase is "sit" or "hatch";
    }

    /// <summary>Now and then while it is here: down from a window for it; and when its place stays taken, it is simply hers.</summary>
    void CareForMeteor()
    {
        if (!MeteorHere) { _meteorCare!.Stop(); return; }
        SyncMeteor();
        if (!MeteorHere || MeteorPhase == "coming") return;
        if (MeteorPhase == "dino" && DinoPhase is not ("egg" or "shell"))    // it is with her, wherever that is
        {
            if (DinoPhase == "gift" && _body.State == BodyController.BodyState.Perched && _body.CanAct && !_busy) _body.DropDown(_ => { });
            else if (DinoPhase == "gift" && !_body.Planting) GoToMeteor();
            return;
        }
        if (!_meteor!.Out)
        {
            if (!_body.Planting && (_meteorTaken += MeteorData.Fetch) >= MeteorData.Move) { if (DinoPhase == "shell") ShellTaken(false); else CutMeteor(); }
            return;
        }
        _meteorTaken = 0;
        if (MeteorPhase is "cool" or "open" or "dino" && _body.State == BodyController.BodyState.Perched && _body.CanAct && !_busy) _body.DropDown(_ => { });
    }

    /// <summary>On a pause: from another monitor she goes back to it.</summary>
    /// <summary>She goes at it, or over to where it is. In the middle of a turn or a step she cannot start yet: asked again for a few seconds.</summary>
    void GoToMeteor(int tries = 12)
    {
        if (!MeteorHere || MeteorPhase is not ("hot" or "cool" or "open" or "dino") || tries <= 0) return;
        if (!_busy && (BeginMeteor() || ReturnToMeteor())) return;
        var run = _meteorRun;
        GetTree().CreateTimer(0.4 / Math.Max(0.1f, _body.PlantSpeed)).Timeout += () => { if (run == _meteorRun && !_body.Planting && IsInstanceValid(this)) GoToMeteor(tries - 1); };
    }

    bool ReturnToMeteor()
    {
        if (!MeteorHere || MeteorPhase == "coming" || !_body.IdleOnGround || (MeteorPhase == "dino" && DinoPhase is not ("egg" or "shell"))) return false;
        bool Holds(Rect2I r) => _meteorFoot.X >= r.Position.X && _meteorFoot.X < r.End.X;
        if (Holds(_body.UsableRect())) return false;
        foreach (var screen in _body.Screens()) if (Holds(screen)) return _body.CrossToScreen(screen, 1.6f, () => GoToMeteor());
        return false;
    }

    void RaiseMeteor()
    {
        void Up(Window w) => _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, w.GetWindowId()));
        if (_meteor is { InUse: true }) Up(_meteor);
        if (_sky is { InUse: true }) Up(_sky);
        if (_leaper is { InUse: true }) Up(_leaper);
        if (_nest is { InUse: true }) Up(_nest);
        if (_body.Brooding.Length > 0) _body.RaiseSelf();
    }

    void SayMeteor(string moment, string thing = "")
    {
        if (_body.Asleep || _body.Napping || Trip != Expedition.Home) return;
        var lines = (Junk.Length > 0 ? MeteorData.Lines.GetValueOrDefault($"{moment}_{Junk}") : null) ?? (Meteor is { } kind ? MeteorData.Lines.GetValueOrDefault($"{moment}_{kind.Id}") : null) ?? MeteorData.Lines.GetValueOrDefault(moment);
        if (lines is not { Length: > 0 }) return;
        SayAfter((MomentLine("meteor_" + moment) ?? lines[_rng.RandiRange(0, lines.Length - 1)]).Replace("{thing}", thing), 5);
    }

    /// <summary>For the debug window.</summary>
    public string MeteorSummary() => MeteorPhase.Length == 0
        ? $"none here; meteors are {(_meteorsOn ? "on" : "off (settings)")}, {(_meteorWanted ? "one is due on her next pause" : $"the next is due in {(_meteorDue?.TimeLeft ?? 0) / 60:0} min")}; just now: {(MeteorWaits is { Length: > 0 } why ? why : "it could come")}"
        : $"{Meteor?.Id}{(Junk.Length > 0 ? $" ({Junk})" : "")}: {MeteorPhase}{(DinoPhase.Length > 0 ? $" ({Dino}, {DinoPhase}, warmth {DinoWarmth:0} of {MeteorData.Warm:0})" : "")}, {_meteorBlows} blows{(_meteor!.Out ? "" : " (hidden: something has the spot)")}; still owed: {Drack.Words(Owed.For(MeteorScene)?.Copper ?? 0)}, {string.Join(", ", Owed.For(MeteorScene)?.Finds ?? Array.Empty<string>())}";

    /// <summary>Debug: one comes down now. "" = her own dice.</summary>
    public string DebugMeteor(string id = "", bool? elsewhere = null)
    {
        if (_meteor == null) return "no meteors in this mode";
        if (MeteorPhase == "done") EndMeteor(0);
        if (PlantStage >= 0 && !MeteorHere) ClearPlant("");
        if (MeteorWaits is { Length: > 0 } why) return why;
        var kind = id.Length > 0 ? MeteorData.Kinds.FirstOrDefault(k => k.Id == id) : RollMeteor();
        if (kind == null || !MeteorCan(kind)) return "that kind cannot come (pictures missing, or plants are switched off)";
        if (elsewhere == true && _body.Screens().Count < 2) return "only one monitor";
        return MeteorComes(kind, elsewhere) ? $"look up: {kind.Id}{(Junk.Length > 0 ? $" ({Junk})" : "")}, {MeteorSky.Angles[_sky!.Angle]} degrees off straight down, {(int)_sky.From.DistanceTo(_meteorFoot)} px to go{(_meteorFar ? ", onto another monitor" : "")}" : "no room beside her, or she is on the move (the taskbar may still be being looked at: press again)";
    }

    /// <summary>Debug: as if the user had clicked the rock.</summary>
    public string DebugHitMeteor() => MeteorPhase == "hot" ? "still too hot" : HitMeteor() ? MeteorSummary() : "no rock to hit";

    /// <summary>Debug: what would come, without anything coming.</summary>
    public string DebugMeteorDice()
    {
        if (_meteor == null) return "no meteors in this mode";
        var rolls = Enumerable.Range(0, 100).Select(_ => RollMeteor()?.Id ?? "nothing").GroupBy(id => id).OrderByDescending(g => g.Count());
        return $"of 100 at this hour: {string.Join(", ", rolls.Select(g => $"{g.Count()} {g.Key}"))}";
    }
}
