using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// Expeditions (assets/data/expedition.json): while the user is away she walks off the screen and leaves a signpost; when they
/// are back she comes home with a sack of finds and a tall tale. All it knows of the user is how long since the last input
/// (<see cref="IdleFor"/>), so it needs no contract. Nothing is saved: quitting while she is out costs nothing.
/// </summary>
public partial class Brain
{
    public enum Expedition { Home, Leaving, Out, Returning }

    SignWindow? _sign;
    Timer? _expeditionCheck;
    readonly Dictionary<string, string[]> _expeditionLines = new();
    string[] _places = { "somewhere far" };
    double _awaySeconds = 1200, _expeditionCooldown = 7200, _returnSeconds = 4, _perItemSeconds = 1800;
    double _expeditionDone = -1e9, _longestAway, _backSince = -1;
    int _maxHaul = 5;
    bool _sentByDebug;
    string _place = "";

    public Expedition Trip { get; private set; } = Expedition.Home;
    /// <summary>Seconds since the user last touched mouse or keyboard; without this she never sets out by herself.</summary>
    public Func<double>? IdleFor { get; set; }
    /// <summary>Takes her window off the screen (true) and puts it back (false).</summary>
    public Action<bool>? Vanish { get; set; }
    /// <summary>What the last trip brought home.</summary>
    public IReadOnlyList<Finds.Find> LastHaul { get; private set; } = Array.Empty<Finds.Find>();
    public string LastExpeditionLine { get; private set; } = "";

    public void StartExpeditions(SignWindow sign, string path = "res://assets/data/expedition.json")
    {
        _sign = sign;
        var parsed = Json.ParseString(FileAccess.GetFileAsString(path));
        if (parsed.VariantType != Variant.Type.Dictionary) { GD.PushWarning($"Lily: cannot read {path}"); return; }
        var d = parsed.AsGodotDictionary();
        double Num(string key, double fallback) => d.ContainsKey(key) ? d[key].AsDouble() : fallback;
        var check = Num("check_seconds", 5);
        _awaySeconds = Num("away_seconds", _awaySeconds);
        _expeditionCooldown = Num("cooldown", _expeditionCooldown);
        _returnSeconds = Num("return_seconds", _returnSeconds);
        _perItemSeconds = Num("per_item_seconds", _perItemSeconds);
        _maxHaul = (int)Num("max_items", _maxHaul);
        if (d.ContainsKey("places")) _places = d["places"].AsGodotArray().Select(x => x.AsString()).ToArray();
        if (d.ContainsKey("say"))
            foreach (var (k, v) in d["say"].AsGodotDictionary())
                _expeditionLines[k.AsString()] = v.AsGodotArray().Select(x => x.AsString()).ToArray();
        _expeditionCheck = new Timer { WaitTime = check, Autostart = true };
        _expeditionCheck.Timeout += OnExpeditionCheck;
        AddChild(_expeditionCheck);
        sign.Clicked += ComeHome;
    }

    string ExpeditionLine(string moment)
    {
        if (!_expeditionLines.TryGetValue(moment, out var lines) || lines.Length == 0) return "";
        return lines[_rng.RandiRange(0, lines.Length - 1)].Replace("{place}", _place);
    }

    bool FreeToLeave => !_body.Asleep && !_busy && !_bubble.Showing && !Unwrapping && ThiefLoot == null && _body.IdleOnGround && !_body.Digging && !_body.Wielding
        && !StreamerOn && !_sensor.IsFullscreen(_sensor.GetForeground());

    void OnExpeditionCheck()
    {
        var idle = IdleFor?.Invoke() ?? 0;
        switch (Trip)
        {
            case Expedition.Home:
                if (idle >= _awaySeconds && Seconds() - _expeditionDone >= _expeditionCooldown && FreeToLeave) SetOut(false);
                break;
            case Expedition.Out:
                _longestAway = Math.Max(_longestAway, idle);
                var back = _sentByDebug || idle < Math.Min(_awaySeconds, 30);
                if (!back) _backSince = -1;
                else if (_backSince < 0) _backSince = Seconds();
                else if (Seconds() - _backSince >= _returnSeconds) ComeHome();
                break;
        }
    }

    /// <summary>Off she goes: to the nearer edge of her screen, and then she is gone.</summary>
    bool SetOut(bool debug)
    {
        var room = _body.UsableRect();
        var x = _body.CentreX < room.Position.X + room.Size.X / 2 ? room.Position.X : room.End.X;
        if (!_body.Chase(() => x, 4, 60, null, LeftTheScreen, false, 1.3f)) return false;
        Trip = Expedition.Leaving;
        _sentByDebug = debug;
        _longestAway = debug ? 0 : IdleFor?.Invoke() ?? 0;
        _backSince = -1;
        _place = _places[_rng.RandiRange(0, _places.Length - 1)];
        SayWithFace(LastExpeditionLine = ExpeditionLine("leave"), "dig_keep");
        return true;
    }

    void LeftTheScreen(bool arrived)
    {
        if (Trip != Expedition.Leaving) return;
        // at the edge the chase's goal is clamped half a window short of it, so "arrived" is not asked of it
        var room = _body.UsableRect();
        var nearest = Math.Min(_body.CentreX - room.Position.X, room.End.X - _body.CentreX);
        if (!arrived && nearest > BodySprite.WindowSize.X) { Trip = Expedition.Home; return; }      // stopped on the way
        Trip = Expedition.Out;
        _bubble.Fade();
        Vanish?.Invoke(true);
        _body.Sleep();
        _sign?.Stand(new Vector2I(_body.CentreX, room.End.Y));
    }

    /// <summary>She walks back in with the sack.</summary>
    void ComeHome()
    {
        if (Trip != Expedition.Out) return;
        Trip = Expedition.Returning;
        _sign?.PutAway();
        Vanish?.Invoke(false);
        _body.Wake();
        var room = _body.UsableRect();
        var inward = _body.CentreX < room.Position.X + room.Size.X / 2 ? 1 : -1;
        var x = _body.CentreX + inward * (int)(130 * BodySprite.ArtScale);
        if (!_body.Chase(() => x, 8, 30, null, _ => Unpack(), false, 1.3f)) Unpack();
    }

    /// <summary>One find, and one more for every stretch the user was away.</summary>
    List<Finds.Find> Haul()
    {
        var count = Math.Clamp(1 + (int)(_longestAway / _perItemSeconds), 1, _maxHaul);
        var pool = Finds.All.Where(f => !f.Made && BodySprite.FindPicture(f.Id) != null).ToList();
        var haul = new List<Finds.Find>();
        while (haul.Count < count && pool.Count > 0)
        {
            // each step rarer is a good deal less likely
            var total = pool.Sum(f => Math.Pow(0.4, f.Rarity));
            var roll = _rng.Randf() * total;
            var pick = pool.FirstOrDefault(f => (roll -= Math.Pow(0.4, f.Rarity)) <= 0) ?? pool[^1];
            haul.Add(pick);
        }
        return haul.OrderBy(f => f.Rarity).ToList();
    }

    void Unpack()
    {
        if (Trip != Expedition.Returning) return;
        Trip = Expedition.Home;
        _expeditionDone = Seconds();
        var haul = Haul();
        if (haul.Count == 0) return;
        LastHaul = haul;
        var taken = false;
        void Take()
        {
            if (taken) return;
            taken = true;
            foreach (var f in haul) Collection.Add(f.Id);
            Changed?.Invoke();
        }
        var tale = LastExpeditionLine = ExpeditionLine("tale");
        var items = haul.Select(f =>
        {
            var said = $"{f.Name}!";
            return new BodyController.DigItem(BodySprite.FindPicture(f.Id)!, 1.6, () =>
            {
                _bubble.Say(said, 1.4, _body.FindLift);
                Face($"dig_{Finds.RarityOf(f).Id}");
            }, Finds.RarityOf(f).Colour, Finds.Excitement(f));
        }).ToList();
        var closed = BodySprite.ExpeditionPicture("sack");
        var back = ExpeditionLine("back");
        var started = closed != null && _body.Unwrap(new BodyController.DigPlan(0, closed, true, 0.9,
            Excitement: 1,
            Glow: Finds.LevelColour,
            Loot: items,
            Opened: BodySprite.ExpeditionPicture("sack_open"),
            Shown: () => { if (back.Length > 0) _bubble.Say(back, 2.5, _body.FindLift); },
            Opening: () => { Take(); Face("dig_ponder"); },
            Emptied: () => SayWithFace(tale + " " + ExpeditionLine("done"), "dig_keep"),
            Ended: _ => Take()));
        if (started) return;
        Take();
        SayWithFace(back + " " + tale, "dig_keep");
    }

    /// <summary>The trip is off: the user has hidden her, or shown her again.</summary>
    public void CancelExpedition()
    {
        if (Trip == Expedition.Home) return;
        Trip = Expedition.Home;
        _expeditionDone = Seconds();
        _sign?.PutAway();
    }

    // ---- debug ----

    /// <summary>Debug: she sets out now, and comes back by herself a little later with <paramref name="hours"/> of haul.</summary>
    public string DebugExpedition(double hours = 0)
    {
        if (_sign == null) return "no expeditions in this mode";
        if (Trip == Expedition.Out) { ComeHome(); return "she is coming home"; }
        if (Trip != Expedition.Home) return "she is on her way already";
        if (!_body.IdleOnGround) return "she has to be standing idle on the ground";
        if (!SetOut(true)) return "she cannot set out just now";
        _longestAway = hours * 3600;
        return "she is off; she comes back by herself, or press again / click the sign";
    }
}
