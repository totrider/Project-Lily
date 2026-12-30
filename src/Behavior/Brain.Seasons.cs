using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Behavior;

/// <summary>
/// The switches for special days (settings sheet, tab 'Seasons'; the list is assets/data/seasons.json): one for all of them and one for
/// each. A day switched off is an ordinary day: no clothes, lines, pranks, presents or songs of it. Clothes put on by hand stay on, and
/// a debug button's pretend season does not ask. Saved in user://settings.cfg [seasons].
/// </summary>
public partial class Brain
{
    /// <summary>A special day as the user sees it: what it covers, and the one it belongs under (or "").</summary>
    public sealed record SeasonalEvent(string Id, string Name, string Note, string Under, string[] Seasons, string[] Outfits);

    string? _seasonFile;
    readonly HashSet<string> _eventsOff = new();

    public IReadOnlyList<SeasonalEvent> Events { get; private set; } = Array.Empty<SeasonalEvent>();
    /// <summary>The switch for all of them.</summary>
    public bool EventsOn { get; private set; } = true;

    /// <summary>Reads the list and the user's choices, and keeps them in this file (null: in memory only).</summary>
    public void StartSeasons(string? settingsFile, string path = "res://assets/data/seasons.json")
    {
        _seasonFile = settingsFile;
        if (Json.ParseString(FileAccess.GetFileAsString(path)) is { VariantType: Variant.Type.Dictionary } parsed)
            Events = parsed.AsGodotDictionary()["events"].AsGodotArray().Select(v =>
            {
                var d = v.AsGodotDictionary();
                string Text(string key) => d.ContainsKey(key) ? d[key].AsString() : "";
                string[] List(string key) => d.ContainsKey(key) ? d[key].AsGodotArray().Select(x => x.AsString()).ToArray() : Array.Empty<string>();
                return new SeasonalEvent(Text("id"), Text("name"), Text("note"), Text("under"), List("seasons"), List("outfits"));
            }).ToList();
        var cfg = new ConfigFile();
        EventsOn = true;
        _eventsOff.Clear();
        if (settingsFile != null && cfg.Load(settingsFile) == Error.Ok)
        {
            EventsOn = cfg.GetValue("seasons", "all", true).AsBool();
            _eventsOff.UnionWith(cfg.GetValue("seasons", "off", Array.Empty<string>()).AsStringArray());
        }
        Refs.SeasonAllowed = SeasonOn;
    }

    /// <summary>Its own tick on the settings sheet, whatever the ones above it say.</summary>
    public bool EventTicked(string id) => !_eventsOff.Contains(id);

    /// <summary>May this special day be celebrated? (One that is not in the list always may.)</summary>
    public bool EventOn(string id) => Events.FirstOrDefault(e => e.Id == id) is not { } day
        || EventsOn && EventTicked(id) && (day.Under.Length == 0 || EventOn(day.Under));

    bool SeasonOn(string season) => Events.Where(e => e.Seasons.Contains(season)).All(e => EventOn(e.Id));
    bool OutfitSeasonOn(string outfit) => Events.Where(e => e.Outfits.Contains(outfit)).All(e => EventOn(e.Id));

    /// <summary>The outfits she may not put on by herself: those the wardrobe says no to, and those of a day that is switched off.</summary>
    HashSet<string> OutfitsNotNow() => _outfitsOff.Concat(Events.SelectMany(e => e.Outfits).Where(o => !OutfitSeasonOn(o))).ToHashSet();

    /// <summary>Is it only the settings sheet that keeps her from wearing this by herself?</summary>
    public bool OutfitSeasonOff(string outfit) => !OutfitSeasonOn(outfit);

    public void SetEventsOn(bool on) { EventsOn = on; SeasonsChanged(); }

    public void SetEventOn(string id, bool on)
    {
        if (on) _eventsOff.Remove(id); else _eventsOff.Add(id);
        SeasonsChanged();
    }

    void SeasonsChanged()
    {
        if (_seasonFile != null)
        {
            var cfg = new ConfigFile();
            cfg.Load(_seasonFile);
            cfg.SetValue("seasons", "all", EventsOn);
            cfg.SetValue("seasons", "off", _eventsOff.OrderBy(x => x, StringComparer.Ordinal).ToArray());
            cfg.Save(_seasonFile);
        }
        if (Wardrobe != null)
        {
            ChangeOutfit(WantedOutfit(), true);
            OutfitChoiceChanged?.Invoke();
        }
        Changed?.Invoke();                              // (the presents on the ground follow)
    }
}
