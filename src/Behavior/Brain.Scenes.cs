using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Behavior;

/// <summary>
/// The mind's side of scenes (BodyController.Scene.cs): the user's tick, what she says when she is tugged at in one, and the
/// rewards a scene owes her (<see cref="Owed"/>).
/// </summary>
public partial class Brain
{
    string _sceneSettings = "";
    double _busyAt = -1e9;
    Timer? _payLate;

    public Owed Owed { get; set; } = new("");
    /// <summary>Seconds after the start before she finds what an unfinished scene still owed her.</summary>
    public double PayLateDelay { get; set; } = 25;
    /// <summary>What was last handed over outside its scene; "" = nothing yet.</summary>
    public string LastOwed { get; private set; } = "";

    public void StartScenes(Owed owed, string settingsFile)
    {
        Owed = owed;
        _sceneSettings = settingsFile;
        if (settingsFile.Length > 0)
        {
            var saved = new ConfigFile();
            saved.Load(settingsFile);
            _body.GrabInScenes = (bool)saved.GetValue("body", "grab_in_scenes", false);
        }
        _body.SceneTugged += OnSceneTugged;
        if (owed.Scenes.Count == 0) return;
        _payLate = new Timer { OneShot = true };
        _payLate.Timeout += PayLate;
        AddChild(_payLate);
        _payLate.Start(PayLateDelay);
    }

    void ExitScenes() => _body.SceneTugged -= OnSceneTugged;

    /// <summary>The settings sheet's tick: a grab ends a scene instead of being refused.</summary>
    public void SetGrabInScenes(bool on)
    {
        _body.GrabInScenes = on;
        if (_sceneSettings.Length == 0) return;
        var saved = new ConfigFile();
        saved.Load(_sceneSettings);
        saved.SetValue("body", "grab_in_scenes", on);
        saved.Save(_sceneSettings);
    }

    void OnSceneTugged()
    {
        Face("busy");
        if (Active == null || _bubble.Showing || Seconds() - _busyAt < 6) return;        // (a line still being read, her letter say, is not cut off)
        if (Say(_remarks.HandledSay.GetValueOrDefault("busy") ?? Array.Empty<string>(), turn: Turn.Now)) _busyAt = Seconds();
    }

    /// <summary>Everything the scene owes her is hers now. Its name, for a line; null = it owed nothing.</summary>
    string? HandOver(string scene)
    {
        if (Owed.For(scene) is not { } prize) return null;
        foreach (var id in prize.Finds) Collection.Add(id);
        foreach (var id in prize.Stock) Pantry.AddStock(id);
        foreach (var id in prize.Food) Pantry.Add(id);
        Owed.Settle(scene);
        Pay(prize.Copper, scene);
        var names = prize.Finds.Select(id => Finds.ById(id)).Where(f => f != null).Select(f => $"{f!.A} {f.Name}".Trim())
            .Concat(prize.Stock.Select(id => CookingData.ById(id)?.Name ?? id))
            .Concat(prize.Food.Select(id => FoodData.ById(id)?.Name ?? id)).ToList();
        if (prize.Copper > 0) names.Add(Drack.Words(prize.Copper));
        Changed?.Invoke();
        return names.Count switch { 0 => "", 1 => names[0], _ => string.Join(", ", names.Take(names.Count - 1)) + " and " + names[^1] };
    }

    /// <summary>The scene ended without handing over its reward: she gets it all the same.</summary>
    void HandOverLate(string scene)
    {
        if (HandOver(scene) is not { Length: > 0 } what) return;
        LastOwed = what;
        if (Active != null && _remarks.HandledSay.GetValueOrDefault("owed") is { Length: > 0 } lines)
            SayAfter(lines[_rng.RandiRange(0, lines.Length - 1)].Replace("{thing}", what), 12);
    }

    void PayLate()
    {
        // (one that has begun again since the start pays for itself)
        foreach (var scene in Owed.Scenes.Where(s => !(s == PlantScene && PlantStage > 0) && !(s == MeteorScene && MeteorHere) && !(s == WalkerScene && WalkerHere)).ToList()) HandOverLate(scene);
    }
}
