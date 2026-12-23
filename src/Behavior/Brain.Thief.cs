using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// The hoard thief (assets/data/thief.json): a magpie (<see cref="CritterWindow"/>) flies in and makes off with one of her finds.
/// She gives chase, and the user can help with a click on the bird. The thing leaves her collection only if the bird gets away
/// over the edge, so anything that cuts the visit short costs nothing. Needs no contract: it looks at nothing of the user's.
/// </summary>
public partial class Brain
{
    CritterWindow? _critter;
    Timer? _thiefCheck, _thiefTick;
    readonly Dictionary<string, string[]> _thiefLines = new();
    string _thiefKind = "magpie", _thiefBonus = "grey_feather";
    float _thiefRun = 1.9f, _thiefChase = 3f;
    double _thiefPeck = 2.5, _thiefDone = -1e9;
    bool _chasingThief, _thiefSwing;

    public double ThiefChance { get; set; } = 0.03;
    public double ThiefCooldown { get; set; } = 2400;
    /// <summary>What the bird is after or has in its beak (null: no thief about).</summary>
    public Finds.Find? ThiefLoot { get; private set; }
    /// <summary>How the last visit ended: "caught" (by her), "helped" (by the user), "lost"; "" before any.</summary>
    public string LastThief { get; private set; } = "";
    public string LastThiefLine { get; private set; } = "";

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
        _thiefRun = (float)Num("run_speed", _thiefRun);
        _thiefChase = (float)Num("chase_speed", _thiefChase);
        if (d.ContainsKey("kind")) _thiefKind = d["kind"].AsString();
        if (d.ContainsKey("bonus")) _thiefBonus = d["bonus"].AsString();
        if (d.ContainsKey("say"))
            foreach (var (k, v) in d["say"].AsGodotDictionary())
                _thiefLines[k.AsString()] = v.AsGodotArray().Select(x => x.AsString()).ToArray();
        _thiefCheck = new Timer { WaitTime = check, Autostart = true };
        _thiefCheck.Timeout += OnThiefCheck;
        AddChild(_thiefCheck);
        _thiefTick = new Timer { WaitTime = 0.2 };
        _thiefTick.Timeout += ThiefStep;
        AddChild(_thiefTick);
        window.Landed += OnThiefLanded;
        window.Reached += OnThiefEscaped;
        window.Clicked += () => ThiefBeaten("helped");
    }

    string ThiefLine(string moment)
    {
        if (!_thiefLines.TryGetValue(moment, out var lines) || lines.Length == 0) return "";
        return lines[_rng.RandiRange(0, lines.Length - 1)].Replace("{name}", ThiefLoot?.Name ?? "thing");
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

    bool BeginThief()
    {
        if (_critter == null || ThiefLoot != null || _critter.Now != CritterWindow.Doing.Away || ThiefPick() is not { } loot) return false;
        var room = _body.UsableRect();
        var side = _rng.Randf() < 0.5f ? -1 : 1;
        float left = room.Position.X + 60, right = room.End.X - 60;
        var x = _body.CentreX + side * _rng.RandfRange(260, 560);
        if (x < left || x > right) x = _body.CentreX - side * _rng.RandfRange(260, 560);
        x = Math.Clamp(x, left, right);
        var from = new Vector2(x < _body.CentreX ? room.Position.X : room.End.X, room.End.Y - 110 * BodySprite.ArtScale);
        if (!_critter.Enter(_thiefKind, room, from, x, room.End.Y)) return false;
        ThiefLoot = loot;
        _chasingThief = false;
        _thiefTick!.Start();
        return true;
    }

    async void OnThiefLanded()
    {
        if (ThiefLoot == null) return;
        _critter!.Peck();
        SayWithFace(ThiefLine("spot"), "dig_ponder");
        var loot = ThiefLoot;
        await ToSignal(GetTree().CreateTimer(_thiefPeck), SceneTreeTimer.SignalName.Timeout);
        if (ThiefLoot != loot || _critter.Now != CritterWindow.Doing.Pecking) return;      // shooed meanwhile
        _critter.Carry(BodySprite.FindPicture(loot.Id)!);
        // away from her to that edge of her screen; with the edge too near for a chase, past her to the other one
        var room = _body.UsableRect();
        float left = room.Position.X + 20, right = room.End.X - 20;
        var x = _critter.Feet.X < _body.CentreX ? left : right;
        if (Math.Abs(x - _critter.Feet.X) < room.Size.X * 0.3f) x = x == left ? right : left;
        _critter.Run(x, _body.WalkPixelsPerSecond * _thiefRun);
        SayWithFace(LastThiefLine = ThiefLine("chase"), "dig_junk");
    }

    float ThiefReach => 62 * BodySprite.ArtScale;

    /// <summary>While the bird is about: once it runs, she is after it whenever she is free to be.</summary>
    void ThiefStep()
    {
        if (ThiefLoot == null || _critter == null) { _thiefTick?.Stop(); return; }
        if (_body.Asleep) { EndThief(); _critter.PutAway(); return; }
        if (_critter.Now != CritterWindow.Doing.Running || _chasingThief || _busy) return;
        if (_body.State == BodyController.BodyState.Perched) { _body.Fall(); return; }
        _chasingThief = _body.Chase(() => ThiefLoot != null ? (int)_critter.Feet.X : _body.CentreX, ThiefReach * 0.8, 30, _ =>
        {
            if (ThiefLoot != null && Math.Abs(_body.CentreX - _critter.Feet.X) <= ThiefReach) ThiefBeaten("caught");
        }, arrived =>
        {
            _chasingThief = false;
            if (arrived && ThiefLoot != null && Math.Abs(_body.CentreX - _critter.Feet.X) <= ThiefReach) ThiefBeaten("caught");
        }, false, _thiefChase);
    }

    /// <summary>The bird is seen off before it got away: it drops the thing, and a feather stays behind.</summary>
    void ThiefBeaten(string by)
    {
        if (ThiefLoot == null || _critter == null) return;
        var line = ThiefLine(by);
        _critter.Drop();
        _critter.FlyOff();
        LastThief = by;
        EndThief();
        if (Finds.ById(_thiefBonus) != null) Collection.Add(_thiefBonus);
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
        Collection.Take(loot.Id, 1);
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

    /// <summary>Debug: the magpie comes now.</summary>
    public string DebugThief()
    {
        if (_critter == null) return "no thief in this mode";
        if (ThiefLoot != null) return "it is here already";
        if (_body.Asleep) return "she is hidden";
        if (ThiefPick() == null) return "she has nothing a magpie would want: it takes spares, or common and uncommon things";
        return BeginThief() ? $"a magpie is coming for the {ThiefLoot!.Name}" : "it is still leaving: try again in a moment";
    }
}
