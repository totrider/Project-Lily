using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// The hoard thief (assets/data/thief.json): a magpie (<see cref="CritterWindow"/>) swoops in, snatches one of her finds, lands a little
/// way off and runs for it.
/// She gives chase, and the user can help with a click on the bird. While it is about she starts nothing of her own. The thing
/// leaves her collection only if the bird gets away over the edge, so anything that cuts the visit short costs nothing. Needs no
/// contract: it looks at nothing of the user's. While she has an acorn in her larder it is now and then a squirrel instead
/// ('squirrel' in the data), on foot, and the acorn is all it wants.
/// </summary>
public partial class Brain
{
    CritterWindow? _critter;
    Timer? _thiefCheck, _thiefTick;
    readonly Dictionary<string, string[]> _thiefLines = new();
    string _thiefKind = "magpie";
    float _thiefRunMin = 1.9f, _thiefRunMax = 2.4f, _thiefChase = 3f;
    double _thiefPeck = 0.8, _thiefDone = -1e9;
    bool _chasingThief, _thiefSwing;
    readonly Dictionary<string, string[]> _squirrelLines = new();
    readonly Dictionary<string, double> _squirrelDrops = new();
    int _thiefWay = 1;                  // which way it flies past her, and runs: +1 right

    /// <summary>What a beaten bird may leave behind, by weight: ids of finds, or of ingredients to cook with.</summary>
    public Dictionary<string, double> ThiefDrops { get; } = new();
    public double ThiefChance { get; set; } = 0.03;
    public double ThiefCooldown { get; set; } = 2400;
    /// <summary>With an acorn in her larder: the chance that the thief is the squirrel.</summary>
    public double SquirrelChance { get; set; } = 0.25;
    /// <summary>The thief about now, or the last one, is the squirrel.</summary>
    public bool ThiefIsSquirrel { get; private set; }
    const string Squirrel = "squirrel";
    /// <summary>What the bird is after or has in its beak (null: no thief about).</summary>
    public Finds.Find? ThiefLoot { get; private set; }
    /// <summary>How the last visit ended: "caught" (by her), "helped" (by the user), "blocked" (by her shield), "lost"; "" before any.</summary>
    public string LastThief { get; private set; } = "";
    public string LastThiefLine { get; private set; } = "";
    /// <summary>What the last beaten bird left behind ("" before any).</summary>
    public string LastThiefDrop { get; private set; } = "";

    /// <summary>Gives her a bird to chase; without this none comes.</summary>
    public void StartThief(CritterWindow window, string path = "res://assets/data/thief.json")
    {
        _critter = window;
        var parsed = Json.ParseString(FileAccess.GetFileAsString(path));
        if (parsed.VariantType != Variant.Type.Dictionary) { GD.PushWarning($"Lily: cannot read {path}"); return; }
        var d = parsed.AsGodotDictionary();
        double Num(string key, double fallback) => d.ContainsKey(key) ? d[key].AsDouble() : fallback;
        var check = Num("check_seconds", 60);
        ThiefChance = Num("chance", ThiefChance);
        ThiefCooldown = Num("cooldown", ThiefCooldown);
        _thiefPeck = Num("peck_seconds", _thiefPeck);
        if (d.ContainsKey("run_speed"))                      // a range: each bird has its own pace
        {
            var run = d["run_speed"].AsGodotArray();
            (_thiefRunMin, _thiefRunMax) = ((float)run[0].AsDouble(), (float)run[1].AsDouble());
        }
        _thiefChase = (float)Num("chase_speed", _thiefChase);
        if (d.ContainsKey("kind")) _thiefKind = d["kind"].AsString();
        if (d.ContainsKey("drops"))
            foreach (var (k, v) in d["drops"].AsGodotDictionary())
                ThiefDrops[k.AsString()] = v.AsDouble();
        static void Lines(Godot.Collections.Dictionary from, Dictionary<string, string[]> into)
        {
            foreach (var (k, v) in from["say"].AsGodotDictionary())
                into[k.AsString()] = v.AsGodotArray().Select(x => x.AsString()).ToArray();
        }
        if (d.ContainsKey("say")) Lines(d, _thiefLines);
        if (d.ContainsKey(Squirrel))
        {
            var it = d[Squirrel].AsGodotDictionary();
            SquirrelChance = it["chance"].AsDouble();
            Lines(it, _squirrelLines);
            foreach (var (k, v) in it["drops"].AsGodotDictionary()) _squirrelDrops[k.AsString()] = v.AsDouble();
        }
        _thiefCheck = new Timer { WaitTime = check, Autostart = true };
        _thiefCheck.Timeout += OnThiefCheck;
        AddChild(_thiefCheck);
        _body.Occupied = () => ThiefLoot != null;           // no sit, dive or stroll of her own while her thing is being taken
        _thiefTick = new Timer { WaitTime = 0.2 };
        _thiefTick.Timeout += ThiefStep;
        AddChild(_thiefTick);
        window.Swooped += OnThiefSwooped;
        window.Landed += OnThiefLanded;
        window.Reached += OnThiefEscaped;
        window.Clicked += () => { if (_critter!.Carrying) ThiefBeaten("helped"); };      // nothing to drop before the snatch
    }

    string ThiefLine(string moment, string drop = "nothing")
    {
        if (!(ThiefIsSquirrel ? _squirrelLines : _thiefLines).TryGetValue(moment, out var lines) || lines.Length == 0) return "";
        return lines[_rng.RandiRange(0, lines.Length - 1)].Replace("{name}", ThiefLoot?.Name ?? "thing")
            .Replace("{drop}", drop);
    }

    /// <summary>What a magpie would go for: a spare of anything she did not make, else something of little worth.</summary>
    Finds.Find? ThiefPick()
    {
        var owned = Finds.All.Where(f => !f.Made && Collection.Count(f.Id) > 0 && BodySprite.FindPicture(f.Id) != null).ToList();
        var pool = owned.Where(f => Collection.Count(f.Id) > 1).ToList();
        if (pool.Count == 0) pool = owned.Where(f => f.Rarity <= 1).ToList();
        return pool.Count == 0 ? null : pool[_rng.RandiRange(0, pool.Count - 1)];
    }

    void OnThiefCheck()
    {
        if (ThiefLoot != null || Seconds() - _thiefDone < ThiefCooldown || _rng.Randf() >= ThiefChance) return;
        if (_busy || _bubble.Showing || Unwrapping || !_body.IdleOnGround || _body.Digging || _sensor.IsFullscreen(_sensor.GetForeground())) return;
        BeginThief();
    }

    /// <param name="squirrel">Which of the two it is; null = her larder and the dice say.</param>
    bool BeginThief(bool? squirrel = null)
    {
        if (_critter == null || ThiefLoot != null || _critter.Now != CritterWindow.Doing.Away) return false;
        var hasAcorn = Pantry.Stock(Acorn) > 0 && CookingData.ById(Acorn) != null;
        var furry = hasAcorn && (squirrel ?? _rng.Randf() < SquirrelChance);
        // the acorn is no find: it goes about under a find's name only while it is being carried off
        var loot = furry ? new Finds.Find(Acorn, "acorn", "an", "", 0, 1, false, 1, Array.Empty<string>(), Array.Empty<string>(), Array.Empty<string>(), Array.Empty<string>()) : ThiefPick();
        if (loot == null) return false;
        var kind = furry ? Squirrel : _thiefKind;
        var room = _body.UsableRect();
        // past her towards the side with more room, so there is ground to run over afterwards
        _thiefWay = _body.CentreX < room.Position.X + room.Size.X / 2 ? 1 : -1;
        var art = BodySprite.ArtScale;
        var from = new Vector2(Math.Clamp(_body.CentreX - _thiefWay * 520, room.Position.X, room.End.X), furry ? room.End.Y : room.End.Y - 110 * art);
        // the snatch is at her side, about where she keeps her things, wherever she has got to by then: its bill goes there
        var beak = CritterWindow.BeakOf(kind, "fly2");
        if (!_critter.Swoop(kind, room, from, () => new Vector2(_body.CentreX - _thiefWay * (beak.X - 2) * art, room.End.Y - (26 + beak.Y) * art), room.End.Y, furry)) return false;
        ThiefIsSquirrel = furry;
        // in front of her: a click meant for the bird at her side must not pick her up
        _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, _critter.GetWindowId()));
        ThiefLoot = loot;
        _chasingThief = false;
        _thiefTick!.Start();
        SayWithFace(ThiefLine("spot"), "dig_ponder");
        return true;
    }

    void OnThiefSwooped()
    {
        if (ThiefLoot == null || ShieldFromThief()) return;
        _critter!.Carry((ThiefIsSquirrel ? BodySprite.Part($"ingredient_{Acorn}_00.png") : BodySprite.FindPicture(ThiefLoot.Id))!);
        var room = _body.UsableRect();
        _critter.Hop(Math.Clamp(_body.CentreX + _thiefWay * 150 * BodySprite.ArtScale, room.Position.X + 40, room.End.X - 40));
        SayWithFace(LastThiefLine = ThiefLine("chase"), "dig_junk");
    }

    async void OnThiefLanded()
    {
        if (ThiefLoot == null) return;
        _critter!.Peck();
        var loot = ThiefLoot;
        await ToSignal(GetTree().CreateTimer(_thiefPeck), SceneTreeTimer.SignalName.Timeout);
        if (ThiefLoot != loot || _critter.Now != CritterWindow.Doing.Pecking) return;      // shooed meanwhile
        // on foot, on the way it was going; with that edge too near for a chase, back past her to the other one
        var room = _body.UsableRect();
        float left = room.Position.X + 20, right = room.End.X - 20;
        var x = _thiefWay > 0 ? right : left;
        if (Math.Abs(x - _critter.Feet.X) < room.Size.X * 0.3f) x = x == left ? right : left;
        _critter.Run(x, _body.WalkPixelsPerSecond * _rng.RandfRange(_thiefRunMin, _thiefRunMax));
    }

    float ThiefReach => 62 * BodySprite.ArtScale;

    /// <summary>While the bird is about: once it runs, she is after it whenever she is free to be.</summary>
    void ThiefStep()
    {
        if (ThiefLoot == null || _critter == null) { _thiefTick?.Stop(); return; }
        if (_body.Asleep) { EndThief(); _critter.PutAway(); return; }
        if (!_body.IsChasing) _chasingThief = false;        // (a chase that was cut off, by being picked up say, never reports back)
        if (_critter.Now != CritterWindow.Doing.Running || _chasingThief || _busy) return;
        if (_body.State == BodyController.BodyState.Perched) { _body.Fall(); return; }
        if (_body.Tumbling) return;                         // a chase would stand her up in mid tumble
        _chasingThief = _body.Chase(() => ThiefLoot != null ? (int)_critter.Feet.X : _body.CentreX, ThiefReach * 0.8, 30, _ =>
        {
            if (ThiefLoot != null && Math.Abs(_body.CentreX - _critter.Feet.X) <= ThiefReach) ThiefBeaten("caught");
        }, arrived =>
        {
            _chasingThief = false;
            if (arrived && ThiefLoot != null && Math.Abs(_body.CentreX - _critter.Feet.X) <= ThiefReach) ThiefBeaten("caught");
        }, false, _thiefChase);
    }

    /// <summary>One of the things a magpie has about it, the likelier the heavier its weight: its id, what she calls it, and
    /// whether it goes to her ingredients and not her collection. Null = it has nothing.</summary>
    (string Id, string Phrase, bool Cooks)? ThiefDrop()
    {
        var pool = new List<((string Id, string Phrase, bool Cooks) Thing, double Weight)>();
        foreach (var (id, weight) in ThiefIsSquirrel ? _squirrelDrops : ThiefDrops)
        {
            if (weight <= 0) continue;
            if (Finds.ById(id) is { } find) pool.Add(((id, $"{find.A} {find.Name}", false), weight));
            else if (CookingData.ById(id) is { } ingredient) pool.Add(((id, ingredient.A, true), weight));
        }
        if (pool.Count == 0) return null;
        var roll = _rng.Randf() * pool.Sum(e => e.Weight);
        foreach (var (thing, weight) in pool)
            if ((roll -= weight) <= 0) return thing;
        return pool[^1].Thing;
    }

    /// <summary>The bird is seen off before it got away: it drops the thing, and something of its own stays behind.</summary>
    void ThiefBeaten(string by)
    {
        if (ThiefLoot == null || _critter == null) return;
        var drop = ThiefDrop();
        var line = ThiefLine(by, drop?.Phrase ?? "nothing");
        _critter.Drop();
        _critter.FlyOff();
        LastThief = by;
        EndThief();
        if (drop is { Cooks: true } egg) Pantry.AddStock(egg.Id);
        else if (drop is { } thing) Collection.Add(thing.Id);
        LastThiefDrop = drop?.Id ?? "";
        SayWithFace(LastThiefLine = line, "dig_keep");
        Changed?.Invoke();
        if (by == "caught") _thiefSwing = true;
        if (_thiefSwing) SwingAfterThief();
    }

    /// <summary>Victory: a moment later she takes out one of her weapons and shows the empty sky what for (if she has made one).</summary>
    async void SwingAfterThief()
    {
        _thiefSwing = false;
        await ToSignal(GetTree().CreateTimer(1.8), SceneTreeTimer.SignalName.Timeout);
        if (!IsInsideTree() || !_body.IdleOnGround || _busy) return;
        if (!BeginWield(null, _body.Wield)) _body.LevelUp(Finds.LevelColour, 2, 2);
    }

    void OnThiefEscaped()
    {
        if (ThiefLoot is not { } loot || _critter == null) return;
        var line = ThiefLine("lost");
        _critter.FlyOff();
        LastThief = "lost";
        if (ThiefIsSquirrel) Pantry.TakeStock(Acorn);
        else Collection.Take(loot.Id, 1);
        EndThief();
        SayWithFace(LastThiefLine = line, "dig_toss");
        Changed?.Invoke();
    }

    void EndThief()
    {
        ThiefLoot = null;
        _thiefDone = Seconds();
        _thiefTick?.Stop();
    }

    // ---- debug ----

    /// <summary>Debug: the squirrel comes now; she is given an acorn if she has none.</summary>
    public string DebugSquirrel()
    {
        if (_critter == null) return "no thief in this mode";
        if (ThiefLoot != null) return "something is after her things already";
        if (_body.Asleep) return "she is hidden";
        if (Pantry.Stock(Acorn) == 0) Pantry.AddStock(Acorn);
        return BeginThief(true) ? "a squirrel is coming for the acorn" : "the last one is still leaving: try again in a moment";
    }

    /// <summary>Debug: the magpie comes now.</summary>
    public string DebugThief()
    {
        if (_critter == null) return "no thief in this mode";
        if (ThiefLoot != null) return "it is here already";
        if (_body.Asleep) return "she is hidden";
        if (ThiefPick() == null) return "she has nothing a magpie would want: it takes spares, or common and uncommon things";
        return BeginThief(false) ? $"a magpie is coming for the {ThiefLoot!.Name}" : "it is still leaving: try again in a moment";
    }
}
