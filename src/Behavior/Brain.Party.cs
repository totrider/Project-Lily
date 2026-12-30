using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// Party days (assets/data/party.json): at New Year, Chinese New Year and on her birthday she reaches for what she has that fits (firework
/// arrows, the party popper trap) and pulls a hand-held party popper: one early, then only once in a while. The days are the
/// outfits' own, or seasons of references.json.
/// </summary>
public partial class Brain
{
    sealed record Occasion(string Outfit, Dictionary<string, double> Arrows, double SpecialArrowChance, Dictionary<string, double> Traps,
        double TrapChance, string[] Ready, string[] Pop,
        string[] Seasons, Color[] Colours);

    readonly List<Occasion> _occasions = new();
    PopperWindow? _popper;
    Timer? _partyTimer;
    (double Min, double Max) _firstMinutes = (1, 3), _partyMinutes = (30, 60);

    /// <summary>Minutes until she next thinks of a hand-held popper, as last set.</summary>
    public double PartyWaitMinutes { get; private set; }

    /// <summary>What she last said over a hand-held popper, and how many she has set off this run.</summary>
    public string LastPartyLine { get; private set; } = "";
    public int PoppersPulled { get; private set; }

    /// <summary>Loads the party days; <paramref name="popper"/> is where what comes out of the hand-held popper is drawn.</summary>
    public void StartParty(PopperWindow popper, string path = "res://assets/data/party.json")
    {
        _popper = popper;
        var parsed = Json.ParseString(FileAccess.GetFileAsString(path));
        if (parsed.VariantType != Variant.Type.Dictionary) { GD.PushWarning($"Lily: cannot read {path}"); return; }
        var d = parsed.AsGodotDictionary();
        (double, double) Span(string key, (double, double) fallback) =>
            d.ContainsKey(key) && d[key].AsGodotArray() is { Count: 2 } r ? (r[0].AsDouble(), r[1].AsDouble()) : fallback;
        _firstMinutes = Span("first_minutes", _firstMinutes);
        _partyMinutes = Span("every_minutes", _partyMinutes);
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
                _occasions.Add(new Occasion(o.ContainsKey("outfit") ? o["outfit"].AsString() : "", Weights("arrows"), Num("special_arrow_chance", 0), Weights("traps"),
                    Num("trap_chance", 1), Lines("ready"), Lines("pop"),
                    Lines("seasons"), Lines("colours").Select(c => new Color(c)).ToArray()));
            }
        _partyTimer = new Timer { OneShot = true };
        _partyTimer.Timeout += PartyTime;
        AddChild(_partyTimer);
        ScheduleParty(_firstMinutes);
    }

    /// <summary>The occasions of today (the outfit debug buttons' pretend day counts).</summary>
    IEnumerable<Occasion> PartyNow() => _occasions.Where(o => o.Seasons.Any(s => Refs.InSeason(s, _outfitDate ?? Now())) ||
        OutfitSeasonOn(o.Outfit) && Wardrobe?.Find(o.Outfit) is { } outfit && Outfits.DateCalls(outfit, _outfitDate ?? Now(), OutfitSignedOn()));

    /// <summary>True on a party day.</summary>
    public bool Partying => PartyNow().Any();

    double PartyArrowChance => SpecialArrowChance <= 0 ? SpecialArrowChance : PartyNow().Aggregate(SpecialArrowChance, (most, o) => Math.Max(most, o.SpecialArrowChance));
    double PartyArrowFavour(ArrowKind kind) => PartyNow().Aggregate(1.0, (most, o) => Math.Max(most, o.Arrows.GetValueOrDefault(kind.Id, 1)));
    double PartyTrapFavour(string id) => PartyNow().Aggregate(1.0, (most, o) => Math.Max(most, o.Traps.GetValueOrDefault(id, 1)));
    double PartyTrapChance => Math.Min(1, PartyNow().Aggregate(1.0, (most, o) => Math.Max(most, o.TrapChance)) * TrapChance);

    void ScheduleParty((double Min, double Max) span)
    {
        PartyWaitMinutes = _rng.RandfRange((float)span.Min, (float)span.Max);
        _partyTimer?.Start(PartyWaitMinutes * 60);
    }

    /// <summary>The party timer's turn. On an ordinary day it only looks again shortly, so the first popper of a party day
    /// comes early.</summary>
    public void PartyTime()
    {
        if (!Partying && !LunarFestival) { ScheduleParty(_firstMinutes); return; }
        if (EnvelopeDue) { _partyTimer?.Start(60); return; }                      // the red envelope comes first
        // not a good moment: try again shortly rather than skip a whole turn
        if (Active == null || _busy || _bubble.Showing || _sensor.IsFullscreen(_sensor.GetForeground()) || !(CookieTurn ? OfferCookie() : PullPopper())) { _partyTimer?.Start(60); return; }
        ScheduleParty(_partyMinutes);
    }

    /// <summary>
    /// She takes a party popper out of her pouch, points it at the middle of the screen she is on and pulls the string. On a day that is no party it is the New Year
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
        var screen = _body.UsableRect();
        var target = PopperWindow.PickTarget(_body.EyePoint, screen, _rng);
        return start(new BodyController.PropPlan(full, 1.6,
            Shown: () => Say(Line(occasion.Ready), "outfit"),
            Ended: done => { if (!done && !_popper.Fired) _popper.PutAway(); },           // cut short before she pulled it
            Popper: new BodyController.PopperShot(target, spent, 1.1, mouth => _popper.Load(mouth, target, screen), mouth =>
            {
                _popper.Fire(mouth, occasion.Colours);
                PoppersPulled++;
                Say(Line(occasion.Pop), "dig_legendary");
                Changed?.Invoke();
            })));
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
