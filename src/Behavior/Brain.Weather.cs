using System;
using Godot;
using Lily.Weather;

namespace Lily.Behavior;

/// <summary>Clause 6: she asks the sky once in a while (a one-shot timer, no polling) and comments when it changes.</summary>
public partial class Brain
{
    /// <summary>The weather service; null (or a town left empty) means she never asks anything.</summary>
    public IWeatherService? Weather { get; set; }
    /// <summary>How long between questions to the weather service (seconds).</summary>
    public double WeatherInterval { get; set; } = 1800;
    /// <summary>Quietest she stays between weather remarks (seconds).</summary>
    public double WeatherCooldown { get; set; } = 3 * 3600;
    /// <summary>What she last made of the sky ("" = not asked yet this run).</summary>
    public string LastSky { get; private set; } = "";
    /// <summary>The temperature of the last answer (degrees C; null = not asked yet this run).</summary>
    public double? LastTempC { get; private set; }
    /// <summary>The sea's temperature of the last answer (null: not asked, or the town is not by the sea).</summary>
    public double? LastSeaC { get; private set; }

    Timer _weatherTimer = null!;
    double _lastWeatherRemark = -1e9;
    int _weatherRound;                 // a newer question makes older answers still on their way obsolete

    void InitWeather()
    {
        _weatherTimer = new Timer { OneShot = true };
        AddChild(_weatherTimer);
        _weatherTimer.Timeout += () => AskSky();
    }

    /// <summary>The contract or the town changed: start, restart or stop asking to match. Nothing is asked unless Clause 6 is ticked, signed and a town is written.</summary>
    public void RefreshWeather()
    {
        var town = Weather != null && Active is { } c && c.Allows("weather") ? c.Field("town") : "";
        if (town == _askedTown) return;              // nothing about the weather question changed (another box was ticked)
        _askedTown = town;
        _weatherRound++;
        _weatherTimer.Stop();
        LastSky = "";
        LastTempC = null;
        LastSeaC = null;
        _weatherAsked = true;
        CheckOutfit();                               // no sky any more: a weather outfit comes off
        if (town.Length > 0) AskSky();
    }

    string _askedTown = "";

    async void AskSky()
    {
        var round = _weatherRound;
        if (Weather == null || Active is not { } c || !c.Allows("weather")) return;
        var town = c.Field("town");
        if (town.Length == 0) return;
        var report = await Weather.GetAsync(town);
        if (!IsInsideTree() || round != _weatherRound) return;
        _weatherTimer.Start(report == null ? WeatherInterval / 2 : WeatherInterval);    // after a failure, try again sooner
        if (report is not { } r) { Decide($"weather in {town}: no answer"); return; }

        var sky = SkyKind.Category(r);
        var changed = sky != LastSky;
        LastSky = sky;
        LastTempC = r.TempC;
        LastSeaC = r.SeaC;
        _weatherAsked = true;
        CheckOutfit();                               // rain cloak on, or off again
        Decide($"weather in {r.Place}: {sky}, {r.TempC:0} degrees");
        var now = Seconds();
        if (!changed || sky == "cloudy" || now - _lastWeatherRemark < WeatherCooldown) return;
        if (!_remarks.WeatherSay.TryGetValue(sky, out var lines) || lines.Length == 0) return;
        if (StreamerOn) return;                      // the line would name the town: not in front of an audience
        _lastWeatherRemark = now;
        Say(lines, r.Place, $"{r.TempC:0}");
        Face($"weather.{sky}");
    }
}
