using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// The bomb flower (an event plant; plants.json "bomb"). Ripe, its blossom nods until she plucks it (BodyController.Bomb.cs), finds that it
/// burns and throws it. Where it goes off, gems rain out of the ground (<see cref="BombWindow"/>): real ones for her collection and bits of
/// gem, each worth its share of the Drack, all of it settled at the watering (Owed). They lie there until she gathers them or the user
/// clicks them. A pointer too near the blast is knocked away, where mischief may touch it.
/// </summary>
public partial class Brain
{
    const float BlastReach = 76;                 // how near the pointer has to be to feel it, art px

    BombWindow? _bombs;
    Timer? _nodTick;
    float _nodAge;
    int _bombPhase;                              // 0 = in the ground, 1 = in her hands, 2 = on its way, 3 = the gems are out
    double _gemsTaken;
    bool _gemThanked;
    readonly List<string> _gemNames = new();
    int _gemEarned;

    public BombWindow? Bombs => _bombs;
    /// <summary>What has become of the bomb flower: "ground", "held", "thrown", "gems"; "" = there is none.</summary>
    public string BombPhase => BombCrop == null || PlantStage != 3 ? "" : new[] { "ground", "held", "thrown", "gems" }[_bombPhase];

    PlantData.BombSpec? BombCrop => PlantStage >= 0 ? PlantData.Crops.FirstOrDefault(c => c.Id == Crop)?.Bomb : null;
    bool GemsLie => BombCrop != null && PlantStage == 3 && _bombPhase == 3 && _bombs!.Gems.Any(g => g.Gone < 0 && g.Out);

    /// <summary>Gives the garden its bomb (before <see cref="StartPlants"/>). Without it the bomb flower never comes up.</summary>
    public void UseBombs(BombWindow bombs)
    {
        _bombs = bombs;
        bombs.Banged += OnBang;
        bombs.Clicked += gem =>
        {
            TakeGem(gem);
            if (_gemThanked || _bombPhase != 3) return;
            _gemThanked = true;
            SayField("bomb_click");
        };
        AddChild(_nodTick = new Timer());
        _nodTick.Timeout += NodBomb;
    }

    Owed.Prize BombPrize(PlantData.BombSpec spec)
    {
        var gems = new List<string>();
        for (var i = 0; i < spec.Gems; i++)
            if (Finds.Toward(Finds.Pick(_rng.Randf, category: "gem", luck: spec.Luck), Collection, _rng.Randf, new[] { "gem" }) is { } gem) gems.Add(gem.Id);
        return new Owed.Prize(Roll(spec.Pays), gems.ToArray());
    }

    void BeginBomb()
    {
        (_bombPhase, _nodAge, _gemsTaken, _gemThanked, _gemEarned) = (0, 0, 0, false, 0);
        _gemNames.Clear();
        SyncBomb();
        SayPlant("bomb_up");
    }

    void NodBomb()
    {
        if (_plot == null || BombPhase != "ground") { _nodTick?.Stop(); return; }
        if (_body.Bombing.Length > 0) return;                            // (she has hold of it)
        _nodAge += (float)_nodTick!.WaitTime;
        var nod = Mathf.RoundToInt(1.3f * Mathf.Sin(_nodAge * 2.1f) * Mathf.Sin(_nodAge * 0.43f));
        if (BodySprite.Part($"bombbit_ripe_{Math.Clamp(nod, -1, 1) + 1:00}.png") is not { } picture || picture == _plot.Show.Plant) return;
        _plot.Show.Plant = picture;
        _plot.Redraw();
    }

    /// <summary>It nods only while it is to be seen. She is hidden, or something full-screen is in front: once it is plucked, all of it is hers at once.</summary>
    void SyncBomb()
    {
        if (_bombs == null) return;
        if (_bombPhase > 0 && BombCrop != null && PlantStage == 3)
        {
            if (_body.Asleep || (_bombPhase > 1 && _sensor.IsFullscreen(_sensor.GetForeground()))) { FinishBomb(); return; }
            foreach (var gem in _bombs.Gems) gem.Out = _body.PlantSpotClear(new Vector2(gem.X, PlantFoot.Y), GemWidth);
            _bombs.Refresh();
        }
        if (BombPhase == "ground" && _plot?.Show.Out == true) { if (_nodTick!.IsStopped()) _nodTick.Start(0.25); }
        else _nodTick!.Stop();
    }

    static int GemWidth => Mathf.RoundToInt(16 * BodySprite.ArtScale);

    BodyController.BombPlan? PlanBomb()
    {
        if (BombCrop == null || _bombs is not { Loaded: true }) return null;
        return new BodyController.BombPlan(_bombs, BombAim, moment =>
        {
            switch (moment)
            {
                case "look":
                    RaiseBomb();
                    break;
                case "out":
                    _bombPhase = 1;
                    _nodTick!.Stop();
                    _fade!.Stop();
                    if (_plot != null) { _plot.Show.Plant = PlantPicture(4); _plot.Redraw(); }
                    RaiseBomb();
                    Changed?.Invoke();
                    break;
                case "proud":
                    SayPlant("bomb_proud");
                    Face("bomb_proud");
                    break;
                case "notice":
                    SayPlant("bomb_notice");
                    Face("bomb_notice");
                    break;
                case "throw":
                    _bombPhase = 2;
                    Face("bomb_duck");
                    break;
                case "over":
                    if (_bombPhase == 3) SayPlant("bomb_gems");
                    Face("bomb_gems");
                    break;
            }
        });
    }

    /// <summary>Where it is to land: well away from her and from its leaves, on her screen, and if it can be where nothing is in the way.</summary>
    float BombAim()
    {
        var art = BodySprite.ArtScale;
        var screen = _body.UsableRect();
        var (her, room) = (_body.CentreX, 60 * art);
        var spots = new List<float>();
        for (var far = 112; far <= 190; far += 13)
            foreach (var side in new[] { -1, 1 })
            {
                var x = her + side * far * art;
                if (x > screen.Position.X + room && x < screen.End.X - room && Math.Abs(x - PlantFoot.X) > 74 * art) spots.Add(x);
            }
        // (a screen too narrow for that: as far off as it goes)
        if (spots.Count == 0) return her - screen.Position.X > screen.End.X - her ? screen.Position.X + room : screen.End.X - room;
        var clear = spots.Where(x => _body.FieldSpotClear(new Vector2(x, PlantFoot.Y), Mathf.RoundToInt(90 * art), PlantFoot)).ToList();
        if (clear.Count > 0) spots = clear;
        return spots[_rng.RandiRange(0, spots.Count - 1)];
    }

    void OnBang(Vector2 at)
    {
        if (BombCrop is not { } spec || PlantStage != 3 || _bombs == null) return;
        _bombPhase = 3;
        _gemsTaken = 0;
        _body.BombOver();
        // the pointer: only where a practice blow may touch it, and only if it is in the way
        var pointer = (Vector2)_body.Pointer();
        var from = pointer - (at - new Vector2(0, 16 * BodySprite.ArtScale));
        if (from.Length() < BlastReach * BodySprite.ArtScale && StrayMayHit())
            Flick((from.LengthSquared() < 1 ? Vector2.Up : from.Normalized() + new Vector2(0, -0.35f)).Normalized(), spec.Flick);
        // what was in the ground: bits of gem, and the real ones among them
        var finds = (Owed.For(PlantScene)?.Finds ?? Array.Empty<string>()).Select(id => (Picture: BodySprite.FindPicture(id), Find: id)).Where(g => g.Picture != null);
        var rain = Enumerable.Range(0, spec.Shards).Select(i => (Picture: BombWindow.Shard(i + (int)(_rng.Randi() % 4)), Find: "")).Where(g => g.Picture != null).Concat(finds).OrderBy(_ => _rng.Randf()).ToList();
        var places = GemPlaces(at.X, rain.Count);
        for (var i = 0; i < rain.Count; i++) _bombs.Rain(rain[i].Picture!, rain[i].Find, places[i], 0.1f + 0.05f * i);
        if (rain.Count == 0) { FinishBomb(); return; }
        SyncBomb();
        RaiseBomb();
        Changed?.Invoke();
    }

    /// <summary>Places to either side of the crater, a gem's width apart, the clear ones first.</summary>
    float[] GemPlaces(float middle, int count)
    {
        var art = BodySprite.ArtScale;
        var screen = _body.UsableRect();
        var all = Enumerable.Range(0, 5).SelectMany(i => new[] { -1, 1 }.Select(side => middle + side * (18 + 14 * i + _rng.RandfRange(-2, 2)) * art))
            .Where(x => x > screen.Position.X + 8 * art && x < screen.End.X - 8 * art).OrderBy(_ => _rng.Randf()).ToList();
        all = all.OrderBy(x => _body.PlantSpotClear(new Vector2(x, PlantFoot.Y), GemWidth) ? 0 : 1).ToList();
        while (all.Count < count) all.Add(middle + _rng.RandfRange(-14, 14) * art);
        return all.Take(count).ToArray();
    }

    /// <summary>She was called away. Still in the ground, it waits for her; out of her hands before she could throw it, it drops and goes off all the same.</summary>
    void BombEnded(bool done)
    {
        if (BombCrop == null || PlantStage != 3 || _bombs == null) return;
        if (_bombPhase == 0)
        {
            _bombs.PutAway();
            if (_plot != null && !done) { (_plot.Show.Plant, _plot.Show.PlantSquash) = (PlantPicture(3), Vector2.One); _plot.Redraw(); }
        }
        else if (_bombPhase == 1)
        {
            if (_body.Asleep) { FinishBomb(); return; }
            _bombPhase = 2;
            _bombs.Throw(_bombs.Bomb.X + (_bombs.Bomb.X > PlantFoot.X ? 24 : -24) * BodySprite.ArtScale);
        }
        else if (done && GemsLie)                                        // she can hardly wait
            GetTree().CreateTimer(0.4).Timeout += () => { if (GemsLie && !_busy) BeginTend(); };
    }

    bool BeginGems()
    {
        if (!GemsLie) return false;
        BombWindow.Gem? at = null;
        MoodTick();
        return _body.Gather(new BodyController.GatherPlan(
            () =>
            {
                at = GemsLie ? _bombs!.Gems.Where(g => g.Gone < 0 && g.Out).OrderBy(g => Math.Abs(g.X - _body.CentreX)).First() : null;
                return at is { } gem ? new BodyController.GatherTarget(gem.X, () => gem.Lies, () => GemsLie && gem.Gone < 0 && gem.Out) : null;
            },
            () => { if (at is { } gem) TakeGem(gem); },
            done => { SyncPlants(); if (done) Changed?.Invoke(); }));
    }

    /// <summary>A gem is hers: a real one goes into her collection, a bit gives its share. The last one of all ends it.</summary>
    void TakeGem(BombWindow.Gem gem)
    {
        if (BombPhase != "gems" || gem.Gone >= 0) return;
        var at = _bombs!.Place(gem);
        _bombs.Take(gem);
        if (Owed.For(PlantScene) is { } prize)
        {
            if (gem.Find.Length > 0)
            {
                var left = prize.Finds.ToList();
                if (left.Remove(gem.Find))
                {
                    Owed.Promise(PlantScene, prize with { Finds = left.ToArray() });      // (saved before it is given: never twice)
                    Collection.Add(gem.Find);
                    if (Finds.ById(gem.Find) is { } find) _gemNames.Add($"{find.A} {find.Name}".Trim());
                    Face("dig_keep");
                }
            }
            else
            {
                var share = prize.Copper / (_bombs.Gems.Count(g => g.Gone < 0 && g.Find.Length == 0) + 1);
                Owed.Promise(PlantScene, prize with { Copper = prize.Copper - share });
                _gemEarned += share;
                Pay(share, "bomb flower", at);
            }
        }
        if (_bombs.Gems.All(g => g.Gone >= 0)) FinishBomb();
        else Changed?.Invoke();
    }

    /// <summary>All is gathered, or it was cut short: whatever is still owed is hers now.</summary>
    void FinishBomb()
    {
        var early = Owed.For(PlantScene) is { } prize && (prize.Copper > 0 || prize.Finds.Length > 0);
        if (early) HandOverLate(PlantScene); else HandOver(PlantScene);
        _fade!.Stop();
        _fetchRipe!.Stop();
        _nodTick!.Stop();
        PlantStage = 4;
        if (early) _bombs!.PutAway();                                    // (else the crater stays as long as the leaves)
        Practise(Skills.Scavenging, "harvest");
        LastPlant = "picked";
        _clearSoil!.Start(9 / Math.Max(0.1f, _body.PlantSpeed));
        if (_gemEarned > 0) _gemNames.Add(Drack.Words(_gemEarned));
        if (!early && !_body.Asleep)
            SayPlant("bomb_done", _gemNames.Count > 1 ? string.Join(", ", _gemNames.Take(_gemNames.Count - 1)) + " and " + _gemNames[^1] : string.Join("", _gemNames), "dig_keep");
        Changed?.Invoke();
    }

    /// <summary>The gems' place stays taken: after a while they are simply hers.</summary>
    void KeepGems()
    {
        if (_bombPhase != 3 || _bombs == null) return;
        SyncBomb();
        if (PlantStage != 3) return;
        _gemsTaken = _bombs.Gems.Any(g => g.Gone < 0 && !g.Out) ? _gemsTaken + PlantData.Fetch : 0;
        if (_gemsTaken < PlantData.Move) return;
        _gemsTaken = 0;
        foreach (var gem in _bombs.Gems.Where(g => g.Gone < 0 && !g.Out).ToList()) if (PlantStage == 3) TakeGem(gem);
    }

    void EndBombs()
    {
        _nodTick?.Stop();
        _bombPhase = 0;
        _bombs?.PutAway();
    }

    void RaiseBomb()
    {
        if (_bombs is { InUse: true }) _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, _bombs.GetWindowId()));
    }

    string BombSummary() => BombPhase is not { Length: > 0 } phase ? "" : phase == "gems"
        ? $"; {_bombs!.Gems.Count(g => g.Gone < 0)} gems lie there, {Drack.Words(Owed.For(PlantScene)?.Copper ?? 0)} among them" : $"; the bomb: {phase}";

    /// <summary>Debug: it is ripe now, and off she goes (unless <paramref name="go"/> is false).</summary>
    public string DebugBomb(bool go)
    {
        if (_bombs == null) return "no bombs in this mode";
        if (BombCrop == null && DebugSprout("bomb_flower") is var said && BombCrop == null) return said;
        if (PlantStage == 0) WaterPlant();
        while (PlantStage is >= 0 and < 3) GrowOn();
        _grow!.Stop();
        if (PlantStage != 3) return "it has gone off already";
        if (!go) return $"it nods{BombSummary()}";
        return BeginTend() ? "off she goes" : "she cannot right now (on the ground, on its screen, doing nothing else, or it is about to go off)";
    }
}
