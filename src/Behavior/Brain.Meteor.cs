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

    /// <summary><see cref="Crop"/>: it seeds this tiberium field (plants.json); "" = it is cracked open. <see cref="Night"/>: the hours it comes in, null = any.</summary>
    public sealed record Kind(string Id, double Weight, (int Least, int Most) Pays, string[] Finds, int Gems, double Luck, int Strikes, string Crop, (int From, int To)? Night)
    {
        public bool At(int hour) => Night is not { } n || (n.From <= n.To ? hour >= n.From && hour < n.To : hour >= n.From || hour < n.To);
    }

    public (double Min, double Max) Every = (5400, 10800);
    public double Retry = 120, Present = 300, Fetch = 10, Move = 60, Cool = 9;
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
        foreach (var v in d["kinds"].AsGodotArray())
        {
            var k = v.AsGodotDictionary();
            (int, int) Pair(string key) { var a = k[key].AsGodotArray(); return (a[0].AsInt32(), a[1].AsInt32()); }
            data.Kinds.Add(new Kind(k["id"].AsString(), k["weight"].AsDouble(), k.ContainsKey("pays") ? Pair("pays") : (0, 0),
                k.ContainsKey("finds") ? k["finds"].AsGodotArray().Select(x => x.AsString()).ToArray() : Array.Empty<string>(),
                k.ContainsKey("gems") ? k["gems"].AsInt32() : 0, k.ContainsKey("luck") ? k["luck"].AsDouble() : 1, k.ContainsKey("strikes") ? k["strikes"].AsInt32() : 0,
                k.ContainsKey("crop") ? k["crop"].AsString() : "", k.ContainsKey("night") ? Pair("night") : null));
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
    int _meteorBlows, _meteorEarned;
    double _meteorTaken;
    Vector2 _meteorFoot;
    readonly List<string> _meteorNames = new();

    public MeteorData MeteorData { get; set; } = MeteorData.Load();
    /// <summary>The one that is here; null = none.</summary>
    public MeteorData.Kind? Meteor { get; private set; }
    /// <summary>"" (none), "coming", "hot", "cool", "hatching" (tiberium), "open", "done" (what is left of it fades).</summary>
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

    bool MeteorCan(MeteorData.Kind k) => _meteor!.Has(k.Id) && _sky!.Has(k.Id)
        && (k.Crop.Length == 0 || (_plantsOn && _plot != null && _field != null && PlantData.Crops.Any(c => c.Id == k.Crop && c.Field != null)));

    MeteorData.Kind? RollMeteor()
    {
        var hour = MeteorHour();
        var kinds = MeteorData.Kinds.Where(k => k.At(hour) && MeteorCan(k)).ToList();
        var roll = _rng.Randf() * kinds.Sum(k => k.Weight);
        return kinds.FirstOrDefault(k => (roll -= k.Weight) <= 0) ?? kinds.LastOrDefault();
    }

    /// <summary>Why none can come down just now; "" = it can.</summary>
    string MeteorWaits => _meteor == null ? "no meteors in this mode"
        : MeteorPhase.Length > 0 ? "there is one already"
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

    int MeteorWidth => Mathf.RoundToInt(MeteorWindow.Wide * BodySprite.ArtScale);

    /// <summary>Beside her, not on her, where the taskbar is free. Null = nowhere.</summary>
    Vector2? MeteorSpot()
    {
        var art = BodySprite.ArtScale;
        var screen = _body.UsableRect();
        var spots = new List<Vector2>();
        for (var far = 100; far <= 190; far += 10)
            foreach (var side in new[] { -1, 1 })
            {
                var at = new Vector2(_body.CentreX + side * far * art, screen.End.Y);
                if (screen.HasPoint(new Vector2I((int)at.X, screen.End.Y - 1)) && _body.FieldSpotClear(at, MeteorWidth, at)) spots.Add(at);
            }
        return spots.Count == 0 ? null : spots[_rng.RandiRange(0, spots.Count - 1)];
    }

    /// <summary>The place in the sky it comes from: high up, from beyond where it lands if there is room, so that it does not pass over her.</summary>
    Vector2 MeteorSource(Vector2 foot)
    {
        var art = BodySprite.ArtScale;
        var screen = _body.UsableRect();
        var side = foot.X > _body.CentreX ? 1 : -1;
        var high = Math.Max(120 * art, screen.Size.Y - (MeteorSky.Lying + 26) * art);
        float Room(int s) => (s > 0 ? screen.End.X - foot.X : foot.X - screen.Position.X) - 30 * art;
        if (Room(side) < high * MeteorSky.Slant && Room(-side) > Room(side)) side = -side;
        var aside = Math.Min(high * MeteorSky.Slant, Math.Max(20 * art, Room(side)));      // (a narrow screen: it appears lower down)
        high = aside / MeteorSky.Slant;
        return new Vector2(foot.X + side * aside, foot.Y - MeteorSky.Lying * art - high);
    }

    Owed.Prize MeteorPrize(MeteorData.Kind kind)
    {
        if (PlantData.Crops.FirstOrDefault(c => c.Id == kind.Crop)?.Field is { } field) return FieldPrize(field);
        var finds = kind.Finds.Where(id => Finds.ById(id) != null).ToList();
        for (var i = 0; i < kind.Gems; i++)
            if (Finds.Toward(Finds.Pick(_rng.Randf, category: "gem", luck: kind.Luck), Collection, _rng.Randf, new[] { "gem" }) is { } gem) finds.Add(gem.Id);
        return new Owed.Prize(Roll(kind.Pays), finds.ToArray());
    }

    bool MeteorComes(MeteorData.Kind kind)
    {
        if (MeteorSpot() is not { } foot) return false;
        if (!_body.Watch(new BodyController.WatchPlan(foot.X, 36, moment =>
            {
                if (moment != "touch") return;
                SayMeteor("hot");
                Face("meteor_hot");
            },
            done =>
            {
                if (MeteorPhase == "coming") _meteorWatched = false;     // it comes down without her
                if (done && MeteorPhase == "cool") BeginMeteor();
            }))) return false;
        HandOverLate(MeteorScene);                                       // (left over from before a restart)
        Owed.Promise(MeteorScene, MeteorPrize(kind));
        (Meteor, MeteorPhase, _meteorFoot) = (kind, "coming", foot);
        (_meteorBlows, _meteorEarned, _meteorTaken, _meteorThanked, _meteorWatched) = (0, 0, 0, false, true);
        _meteorNames.Clear();
        _meteorDue!.Stop();
        var speed = Math.Max(0.1f, _body.PlantSpeed);
        (_meteor!.Speed, _meteor.CoolSeconds, _sky!.Speed) = (speed, (float)MeteorData.Cool, speed);
        _meteor.Begin(kind.Id, foot);
        _sky.Begin(kind.Id, MeteorSource(foot), foot);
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
        SayMeteor("land");
        Changed?.Invoke();
    }

    void OnMeteorCooled()
    {
        if (MeteorPhase != "hot" || Meteor is not { } kind) return;
        if (kind.Crop.Length > 0) { Hatch(0); return; }
        MeteorPhase = "cool";
        Changed?.Invoke();
        if (!_busy) BeginMeteor();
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

    /// <summary>It bursts, and what was in it takes root right there: from here on it is a tiberium field like any other.</summary>
    void SeedField()
    {
        if (Meteor is not { } kind || Owed.For(MeteorScene) is not { } prize) return;
        if (PlantStage >= 0 || _plot == null || PlantData.Crops.FirstOrDefault(c => c.Id == kind.Crop)?.Field is not { } field) { CutMeteor(); return; }
        HandOverLate(PlantScene);
        Owed.Promise(PlantScene, prize);
        Owed.Settle(MeteorScene);
        _meteor!.Burst();
        (Crop, PlantStage) = (kind.Crop, 0);
        if (PlantPicture(0) is { } seeds) PlacePatch(_meteorFoot, seeds);
        _sprout!.Stop();
        BeginField(field);
        SyncPlants();
        EndMeteor(3);
    }

    // ---- cracking it -----------------------------------------------------------------------------

    bool BeginMeteor()
    {
        if (_meteor is not { Out: true } || Meteor is not { } kind) return false;
        if (MeteorPhase == "open") return BeginHaul();
        if (MeteorPhase != "cool") return false;
        MoodTick();
        var again = _meteorBlows > 0;
        if (!_body.ChopField(new BodyController.ChopPlan(
            () => MeteorPhase == "cool" ? new BodyController.ChopTarget(_meteorFoot.X, 17 * BodySprite.ArtScale, Math.Max(1, kind.Strikes - _meteorBlows), _body.CentreX < _meteorFoot.X, () => MeteorPhase == "cool") : null,
            _ => HitMeteor(),
            done => { SyncMeteor(); if (done && MeteorPhase == "open") BeginHaul(); }))) return false;
        SayMeteor(again ? "back" : "crack");
        return true;
    }

    /// <summary>One blow, hers or the user's: its share of the Drack, and the last one opens it. False if there is nothing to hit.</summary>
    bool HitMeteor()
    {
        if (MeteorPhase != "cool" || Meteor is not { } kind || _meteor == null) return false;
        var left = Math.Max(1, kind.Strikes - _meteorBlows);
        _meteorBlows++;
        if (Owed.For(MeteorScene) is { } prize)
        {
            var share = prize.Copper / left;
            Owed.Promise(MeteorScene, prize with { Copper = prize.Copper - share });     // (saved before it is paid: never twice)
            _meteorEarned += share;
            Pay(share, "meteor", _meteorFoot - new Vector2(0, 30 * BodySprite.ArtScale));
        }
        if (left > 1) { _meteor.Crack(Math.Clamp(Mathf.CeilToInt(_meteorBlows * 4f / kind.Strikes), 1, 3)); return true; }
        MeteorPhase = "open";
        _meteor.Crack(4);
        var finds = (Owed.For(MeteorScene)?.Finds ?? Array.Empty<string>()).Where(id => BodySprite.FindPicture(id) != null).ToList();
        if (finds.Count == 0) { FinishMeteor(); return true; }
        var places = LootPlaces(finds.Count);
        for (var i = 0; i < finds.Count; i++) _meteor.Spill(BodySprite.FindPicture(finds[i])!, finds[i], places[i], 0.15f + 0.3f * i);
        Changed?.Invoke();
        return true;
    }

    /// <summary>Beside the crater: the side she is on first, places nothing covers before the others.</summary>
    float[] LootPlaces(int count)
    {
        var art = BodySprite.ArtScale;
        var screen = _body.UsableRect();
        var side = _body.CentreX < _meteorFoot.X ? -1 : 1;
        var all = new[] { 52, -54, 70, -72, 86, -88 }.Select(d => _meteorFoot.X + side * d * art).Where(x => x > screen.Position.X + 12 * art && x < screen.End.X - 12 * art)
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
    }

    void EndMeteor(double seconds)
    {
        MeteorPhase = "done";
        _meteorCare!.Stop();
        NextMeteor();
        Changed?.Invoke();
        void Clear()
        {
            if (MeteorPhase != "done") return;
            (MeteorPhase, Meteor) = ("", null);
            if (seconds > 0) _meteor?.Leave();
        }
        if (seconds > 0) { GetTree().CreateTimer(seconds / Math.Max(0.1f, _body.PlantSpeed)).Timeout += Clear; return; }
        _meteor?.PutAway();
        _sky?.PutAway();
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
    }

    /// <summary>Now and then while it is here: down from a window for it; and when its place stays taken, it is simply hers.</summary>
    void CareForMeteor()
    {
        if (!MeteorHere) { _meteorCare!.Stop(); return; }
        SyncMeteor();
        if (!MeteorHere || MeteorPhase == "coming") return;
        if (!_meteor!.Out)
        {
            if (!_body.Planting && (_meteorTaken += MeteorData.Fetch) >= MeteorData.Move) CutMeteor();
            return;
        }
        _meteorTaken = 0;
        if (MeteorPhase is "cool" or "open" && _body.State == BodyController.BodyState.Perched && _body.CanAct && !_busy) _body.DropDown(_ => { });
    }

    /// <summary>On a pause: from another monitor she goes back to it.</summary>
    bool ReturnToMeteor()
    {
        if (MeteorPhase is not ("cool" or "open") || !_body.IdleOnGround) return false;
        bool Holds(Rect2I r) => _meteorFoot.X >= r.Position.X && _meteorFoot.X < r.End.X;
        if (Holds(_body.UsableRect())) return false;
        foreach (var screen in _body.Screens()) if (Holds(screen)) return _body.CrossToScreen(screen, 1.6f, () => { });
        return false;
    }

    void RaiseMeteor()
    {
        void Up(Window w) => _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, w.GetWindowId()));
        if (_meteor is { InUse: true }) Up(_meteor);
        if (_sky is { InUse: true }) Up(_sky);
    }

    void SayMeteor(string moment, string thing = "")
    {
        if (_body.Asleep || _body.Napping || Trip != Expedition.Home) return;
        var lines = (Meteor is { } kind ? MeteorData.Lines.GetValueOrDefault($"{moment}_{kind.Id}") : null) ?? MeteorData.Lines.GetValueOrDefault(moment);
        if (lines is not { Length: > 0 }) return;
        SayAfter((MomentLine("meteor_" + moment) ?? lines[_rng.RandiRange(0, lines.Length - 1)]).Replace("{thing}", thing), 5);
    }

    /// <summary>For the debug window.</summary>
    public string MeteorSummary() => MeteorPhase.Length == 0
        ? $"none here; meteors are {(_meteorsOn ? "on" : "off (settings)")}, {(_meteorWanted ? "one is due on her next pause" : $"the next is due in {(_meteorDue?.TimeLeft ?? 0) / 60:0} min")}; just now: {(MeteorWaits is { Length: > 0 } why ? why : "it could come")}"
        : $"{Meteor?.Id}: {MeteorPhase}, {_meteorBlows} blows{(_meteor!.Out ? "" : " (hidden: something has the spot)")}; still owed: {Drack.Words(Owed.For(MeteorScene)?.Copper ?? 0)}, {string.Join(", ", Owed.For(MeteorScene)?.Finds ?? Array.Empty<string>())}";

    /// <summary>Debug: one comes down now. "" = her own dice.</summary>
    public string DebugMeteor(string id = "")
    {
        if (_meteor == null) return "no meteors in this mode";
        if (MeteorPhase == "done") EndMeteor(0);
        if (PlantStage >= 0 && !MeteorHere) ClearPlant("");
        if (MeteorWaits is { Length: > 0 } why) return why;
        var kind = id.Length > 0 ? MeteorData.Kinds.FirstOrDefault(k => k.Id == id) : RollMeteor();
        if (kind == null || !MeteorCan(kind)) return "that kind cannot come (pictures missing, or plants are switched off)";
        return MeteorComes(kind) ? $"look up: {kind.Id}" : "no room beside her, or she is on the move (the taskbar may still be being looked at: press again)";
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
