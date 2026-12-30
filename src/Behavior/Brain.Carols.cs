using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// December humming (assets/data/carols.json): now and then she hums a snippet of an old carol to herself (once the contract
/// is signed, whatever the mischief choice). Only on the days of its season by <see cref="Now"/>: 1 to 25 December.
/// </summary>
public partial class Brain
{
    Timer? _carolTimer;
    (double Min, double Max) _carolMinutes = (8, 18);
    (int From, int To) _carolDays = (1201, 1225);              // month * 100 + day

    /// <summary>What she hums.</summary>
    public IReadOnlyList<string> Carols { get; private set; } = Array.Empty<string>();

    /// <summary>The snippet she hummed last.</summary>
    public string LastCarol { get; private set; } = "";

    /// <summary>Loads the snippets and starts humming by herself (call once she is in the tree).</summary>
    public void StartCarols(string path = "res://assets/data/carols.json")
    {
        using (var f = FileAccess.Open(path, FileAccess.ModeFlags.Read))
            if (f != null && Json.ParseString(f.GetAsText()).AsGodotDictionary() is { } d)
            {
                if (d.ContainsKey("every_minutes") && d["every_minutes"].AsGodotArray() is { Count: 2 } range)
                    _carolMinutes = (range[0].AsDouble(), range[1].AsDouble());
                if (d.ContainsKey("from") && d.ContainsKey("to") && Outfits.Day(d["from"].AsString()) is { } from && Outfits.Day(d["to"].AsString()) is { } to)
                    _carolDays = (from, to);
                if (d.ContainsKey("snippets"))
                    Carols = d["snippets"].AsGodotArray().Select(v => v.AsString()).ToList();
            }
        _carolTimer = new Timer { OneShot = true };
        _carolTimer.Timeout += CarolTime;
        AddChild(_carolTimer);
        ScheduleCarol();
    }

    void ScheduleCarol() => _carolTimer?.Start(_rng.RandfRange((float)_carolMinutes.Min, (float)_carolMinutes.Max) * 60);

    /// <summary>Is it the time of year for them (and may she, by the settings)?</summary>
    public bool CarolDay => Now() is var now && now.Month * 100 + now.Day is var day && day >= _carolDays.From && day <= _carolDays.To && EventOn("carols");

    void CarolTime()
    {
        if (!CarolDay) { ScheduleCarol(); return; }
        var front = _sensor.GetForeground();
        // not a good moment: try again shortly rather than skip a whole turn
        if (Active == null || _busy || _bubble.Showing || _body.Tumbling || _body.State == BodyController.BodyState.Carried
            || _sensor.IsFullscreen(front) || !HumCarol()) { _carolTimer?.Start(60); return; }
        ScheduleCarol();
    }

    /// <summary>
    /// Hums a snippet, never the same one twice in a row, whatever the month. False when she cannot just now (asleep, the note
    /// open ...) or has none.
    /// </summary>
    public bool HumCarol()
    {
        if (WrappingUp || _body.Asleep || _body.Listening || _body.Napping || Carols.Count == 0) return false;
        var choices = Carols.Where(c => c != LastCarol).ToList();
        if (choices.Count > 0) LastCarol = choices[_rng.RandiRange(0, choices.Count - 1)];
        _bubble.Say(LastCarol, 4.0);
        Face("humming");
        return true;
    }
}
