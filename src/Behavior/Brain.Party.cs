using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// Party days (assets/data/party.json): at New Year and on her birthday she reaches for what she has that fits (firework
/// arrows, the party popper trap) and now and then pulls a hand-held party popper. The days are the outfits' own.
/// </summary>
public partial class Brain
{
    sealed record Occasion(string Outfit, Dictionary<string, double> Arrows, double SpecialArrowChance, Dictionary<string, double> Traps,
        double TrapChance, string[] Ready, string[] Pop);

    readonly List<Occasion> _occasions = new();
    TrapWindow? _popper;
    Timer? _partyTimer;
    (double Min, double Max) _partyMinutes = (5, 12);

    /// <summary>What she last said over a hand-held popper, and how many she has set off this run.</summary>
    public string LastPartyLine { get; private set; } = "";
    public int PoppersPulled { get; private set; }

    /// <summary>Loads the party days; <paramref name="popper"/> is where the hand-held popper's confetti is drawn.</summary>
    public void StartParty(TrapWindow popper, string path = "res://assets/data/party.json")
    {
        _popper = popper;
        var parsed = Json.ParseString(FileAccess.GetFileAsString(path));
        if (parsed.VariantType != Variant.Type.Dictionary) { GD.PushWarning($"Lily: cannot read {path}"); return; }
        var d = parsed.AsGodotDictionary();
        if (d.ContainsKey("every_minutes") && d["every_minutes"].AsGodotArray() is { Count: 2 } range)
            _partyMinutes = (range[0].AsDouble(), range[1].AsDouble());
        _occasions.Clear();
        if (d.ContainsKey("occasions"))
            foreach (var v in d["occasions"].AsGodotArray())
            {
                var o = v.AsGodotDictionary();
                string[] Lines(string key) => o.ContainsKey(key) ? o[key].AsGodotArray().Select(x => x.AsString()).ToArray() : Array.Empty<string>();
                double Num(string key, double fallback) => o.ContainsKey(key) ? o[key].AsDouble() : fallback;
                Dictionary<string, double> Weights(string key) => o.ContainsKey(key)
                    ? o[key].AsGodotDictionary().ToDictionary(p => p.Key.AsString(), p => p.Value.AsDouble())
                    : new Dictionary<string, double>();
                _occasions.Add(new Occasion(o["outfit"].AsString(), Weights("arrows"), Num("special_arrow_chance", 0), Weights("traps"),
                    Num("trap_chance", 1), Lines("ready"), Lines("pop")));
            }
        _partyTimer = new Timer { OneShot = true };
        _partyTimer.Timeout += PartyTime;
        AddChild(_partyTimer);
        ScheduleParty();
    }

    /// <summary>The occasions of today (the outfit debug buttons' pretend day counts).</summary>
    IEnumerable<Occasion> PartyNow() => _occasions.Where(o =>
        Wardrobe?.Find(o.Outfit) is { } outfit && Outfits.DateCalls(outfit, _outfitDate ?? Now(), OutfitSignedOn()));

    /// <summary>True on a party day.</summary>
    public bool Partying => PartyNow().Any();

    double PartyArrowChance => SpecialArrowChance <= 0 ? SpecialArrowChance : PartyNow().Aggregate(SpecialArrowChance, (most, o) => Math.Max(most, o.SpecialArrowChance));
    double PartyArrowFavour(ArrowKind kind) => PartyNow().Aggregate(1.0, (most, o) => Math.Max(most, o.Arrows.GetValueOrDefault(kind.Id, 1)));
    double PartyTrapFavour(string id) => PartyNow().Aggregate(1.0, (most, o) => Math.Max(most, o.Traps.GetValueOrDefault(id, 1)));
    double PartyTrapChance => Math.Min(1, PartyNow().Aggregate(1.0, (most, o) => Math.Max(most, o.TrapChance)) * TrapChance);

    void ScheduleParty() => _partyTimer?.Start(_rng.RandfRange((float)_partyMinutes.Min, (float)_partyMinutes.Max) * 60);

    void PartyTime()
    {
        if (!Partying) { ScheduleParty(); return; }
        // not a good moment: try again shortly rather than skip a whole turn
        if (Active == null || _busy || _bubble.Showing || _sensor.IsFullscreen(_sensor.GetForeground()) || !PullPopper()) { _partyTimer?.Start(60); return; }
        ScheduleParty();
    }

    /// <summary>
    /// She takes a party popper out of her pouch, holds it up and pulls the string. On a day that is no party it is the New Year
    /// lines. False when she cannot just now.
    /// </summary>
    public bool PullPopper() => PopperWith(_body.ShowProp);

    bool PopperWith(Func<BodyController.PropPlan, bool> start)
    {
        if (_popper == null || _occasions.Count == 0 || _body.Asleep) return false;
        var occasion = PartyNow().FirstOrDefault() ?? _occasions[^1];
        if (BodySprite.TrapPicture("handpopper") is not { } full || BodySprite.TrapPicture("handpopper", 1) is not { } spent) return false;
        string Line(string[] lines) => lines.Length == 0 ? "" : lines[_rng.RandiRange(0, lines.Length - 1)];
        void Say(string line, string face)
        {
            LastPartyLine = line;
            if (!_body.Asleep) SayWithFace(line, face);
        }
        return start(new BodyController.PropPlan(full, 1.6,
            Shown: () => Say(Line(occasion.Ready), "outfit"),
            Spent: spent, PopAfter: 1.4,
            Popped: mouth =>
            {
                _popper.Pop(mouth, _body.UsableRect().End.Y);
                PoppersPulled++;
                Say(Line(occasion.Pop), "dig_legendary");
                Changed?.Invoke();
            }));
    }

    // ---- debug ----

    /// <summary>Debug: she pulls a party popper now, whatever the day.</summary>
    public string DebugPopper()
    {
        var said = "no party poppers in this mode";
        PopperWith(plan => { said = _body.DebugShowProp(plan); return true; });
        return said;
    }
}
