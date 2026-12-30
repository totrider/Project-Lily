using System;
using System.Collections.Generic;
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

    /// <summary>How the look for the place is going (looking, found where, no such place, no answer), for the scroll to show.</summary>
    public event Action<PlaceStatus>? PlaceChecked;

    Timer _weatherTimer = null!;
    double _lastWeatherRemark = -1e9;
    int _weatherRound;                 // a newer question makes older answers still on their way obsolete

    void InitWeather()
    {
        _weatherTimer = new Timer { OneShot = true };
        AddChild(_weatherTimer);
        _weatherTimer.Timeout += () => AskSky();
        _remarkTimer = new Timer { OneShot = true };
        AddChild(_remarkTimer);
        _remarkTimer.Timeout += TryWeatherRemark;
        _slotTimer = new Timer { OneShot = true };
        AddChild(_slotTimer);
        _slotTimer.Timeout += () => { AskSky(); ScheduleSlot(); };
    }

    /// <summary>Where she asks about: "" = nothing (not ticked / not signed / no town), "@auto" = the town is left to her (found from the network address), else the town written.</summary>
    const string AutoPlace = "@auto";

    /// <summary>Quietest she stays between remarks when the sky turns wet (seconds): rain and snow are worth saying sooner than a change in temperature.</summary>
    public double WeatherWetCooldown { get; set; } = 1800;

    /// <summary>The contract or the town changed: start, restart or stop asking to match. Nothing is asked unless Clause 6 is ticked, signed, and either the town is left to her or one is written.</summary>
    public void RefreshWeather()
    {
        var place = "";
        if (Weather != null && Active is { } c && c.Allows("weather"))
            place = c.Allows("town_auto") ? AutoPlace : c.Field("town");
        if (place == _askedTown) return;             // nothing about the weather question changed (another box was ticked)
        _askedTown = place;
        PlaceChecked?.Invoke(new PlaceStatus(PlaceState.None));
        _weatherRound++;
        _weatherTimer.Stop();
        _remarkTimer.Stop();
        _saidSky = ""; _saidBand = ""; _lastReport = null; _slotSaid = DateTime.MinValue;
        _lastWeatherRemark = -1e9;                   // a new town or a new contract: she says her first words about its sky at once
        LastSky = "";
        LastBand = "";
        LastTempC = null;
        LastSeaC = null;
        _weatherAsked = true;
        CheckOutfit();                               // no sky any more: a weather outfit comes off
        ScheduleSlot();
        if (place.Length > 0) AskSky();
    }

    string _askedTown = "";

    /// <summary>How warm it was at the last answer (freezing, cold, cool, mild, warm, hot; "" = not asked yet).</summary>
    public string LastBand { get; private set; } = "";

    async void AskSky()
    {
        var round = _weatherRound;
        if (Weather == null || Active is not { } c || !c.Allows("weather")) return;
        var auto = c.Allows("town_auto");
        var town = auto ? "" : c.Field("town");
        if (!auto && town.Length == 0) return;
        if (_lastReport == null) PlaceChecked?.Invoke(new PlaceStatus(PlaceState.Checking));
        var report = auto ? await Weather.GetHereAsync() : await Weather.GetAsync(town);
        if (!IsInsideTree() || round != _weatherRound) return;
        _weatherTimer.Start(report == null ? WeatherInterval / 2 : WeatherInterval);    // after a failure, try again sooner
        if (report is not { } r)
        {
            if (_lastReport == null) PlaceChecked?.Invoke(new PlaceStatus(!auto && Weather.Unknown(town) ? PlaceState.Unknown : PlaceState.Offline));
            Decide($"weather in {(auto ? "the detected area" : town)}: no answer");
            return;
        }

        var sky = SkyKind.Category(r);
        var band = SkyKind.TempBand(r.TempC);
        PlaceChecked?.Invoke(new PlaceStatus(PlaceState.Found, r.Where.Length > 0 ? r.Where : r.Place, r.Country));
        LastSky = sky;
        LastBand = band;
        LastTempC = r.TempC;
        LastSeaC = r.SeaC;
        _lastReport = r;
        _lastReportAt = Seconds();
        _weatherAsked = true;
        CheckOutfit();                               // rain cloak on, or off again
        Decide($"weather in {r.Place}: {sky}, {r.TempC:0} degrees ({band})");
        TryWeatherRemark();
    }

    // What she last actually SAID about the sky. A change is measured against this, not against the last answer, so a remark that
    // could not be made yet (quiet time, asleep, mid-conversation, streamer mode) stays owed until it is made.
    string _saidSky = "", _saidBand = "";
    WeatherReport? _lastReport;
    double _lastReportAt;
    Timer _remarkTimer = null!, _slotTimer = null!;
    DateTime _slotSaid = DateTime.MinValue;       // the start of the last time-of-day slot she gave her update for

    /// <summary>Seconds to wait before trying again when she could not speak (asleep, in a conversation, closing words).</summary>
    public double WeatherRetry { get; set; } = 20;
    /// <summary>Seconds before she looks again whether she has finished what she was saying or doing.</summary>
    public double WeatherBusyRetry { get; set; } = 3;

    /// <summary>The hours of the day (local clock) her scheduled sky updates begin: morning, midday, evening, night.</summary>
    public int[] WeatherSlotHours { get; set; } = { 7, 12, 18, 22 };
    static readonly string[] SlotNames = { "morning", "midday", "evening", "night" };
    /// <summary>Quietest she stays after another weather remark before a scheduled update (seconds): the two would be the same news twice.</summary>
    public double WeatherSlotGap { get; set; } = 1200;
    /// <summary>A report older than this is not spoken from: she waits for a fresh answer (seconds).</summary>
    public double WeatherStale { get; set; } = 7200;

    /// <summary>The part of the day it is: the latest slot that has begun (the night slot runs past midnight until the morning one).</summary>
    (string Name, DateTime Start) CurrentSlot(DateTime now)
    {
        for (var i = SlotNames.Length - 1; i >= 0; i--)
        {
            var start = now.Date.AddHours(WeatherSlotHours[i]);
            if (start <= now) return (SlotNames[i], start);
        }
        return (SlotNames[^1], now.Date.AddDays(-1).AddHours(WeatherSlotHours[^1]));
    }

    DateTime NextSlotStart(DateTime now)
    {
        foreach (var h in WeatherSlotHours)
            if (now.Date.AddHours(h) > now) return now.Date.AddHours(h);
        return now.Date.AddDays(1).AddHours(WeatherSlotHours[0]);
    }

    /// <summary>Wakes her (asks the sky afresh) when the next part of the day begins, by the system clock.</summary>
    void ScheduleSlot()
    {
        _slotTimer.Stop();
        if (_askedTown.Length == 0) return;
        _slotTimer.Start(Math.Max(1, (NextSlotStart(Now()) - Now()).TotalSeconds + 1));
    }

    /// <summary>Says the owed weather remark if it is time and she can; otherwise tries again as soon as it can work (never dropped).</summary>
    void TryWeatherRemark()
    {
        _remarkTimer.Stop();
        if (_lastReport is not { } r || LastSky.Length == 0) return;
        if (Seconds() - _lastReportAt > WeatherStale) return;                      // too old to speak from: the next answer calls this again
        var (slot, slotStart) = CurrentSlot(Now());
        var slotOwed = _slotSaid != slotStart;                                     // the update for this part of the day is not given yet
        var changed = LastSky != _saidSky || LastBand != _saidBand;
        if (!slotOwed && !changed) return;                                         // nothing owed
        var since = Seconds() - _lastWeatherRemark;
        var wetStarted = LastSky is "rain" or "snow" or "storm" && LastSky != _saidSky;
        var wait = (slotOwed ? WeatherSlotGap : wetStarted ? Math.Min(WeatherWetCooldown, WeatherCooldown) : WeatherCooldown) - since;
        if (wait > 0) { _remarkTimer.Start(wait + 0.05); return; }                // the quiet time is not over: speak the moment it is
        if (StreamerOn) { _remarkTimer.Start(WeatherRetry); return; }              // the line would name the town: not in front of an audience
        if (_bubble.Showing || _bubble.HasWaiting || Performing) { _remarkTimer.Start(WeatherBusyRetry); return; }      // it never cuts into what she is saying or doing
        var line = WeatherLine(LastSky, LastBand, r);
        if (slotOwed && line != null)
            line = (_remarks.WeatherSlot.TryGetValue(slot, out var intro) && intro.Length > 0 ? intro[_rng.RandiRange(0, intro.Length - 1)] + " " : "") + line;
        if (line == null) { _saidSky = LastSky; _saidBand = LastBand; if (slotOwed) _slotSaid = slotStart; return; }    // nothing to say about this one
        if (LastSky == "rain" && MomentLine("weather_rain") is { } aside) line += " " + aside;       // a nod after the news, never instead of it
        if (!Say(new[] { line }, r.Place, $"{r.TempC:0}")) { _remarkTimer.Start(WeatherRetry); return; }
        _lastWeatherRemark = Seconds();
        _saidSky = LastSky;
        _saidBand = LastBand;
        if (slotOwed) _slotSaid = slotStart;
        Face($"weather.{LastSky}");
    }

    /// <summary>For tests and the debug window: ask the weather service now instead of waiting for the timer.</summary>
    public void AskWeatherNow() => AskSky();

    /// <summary>
    /// What she says about the sky: a line for the sky itself (or, when there is nothing to say about it, one about how warm it is),
    /// then what to wear: the rain or snow advice if it is wet, else the advice for how warm it is.
    /// </summary>
    string? WeatherLine(string sky, string band, WeatherReport r)
    {
        string? Pick(Dictionary<string, string[]> from, string key) =>
            from.TryGetValue(key, out var l) && l.Length > 0 ? l[_rng.RandiRange(0, l.Length - 1)] : null;
        var opener = Pick(_remarks.WeatherSay, sky) ?? Pick(_remarks.WeatherTemp, band);
        var wear = Pick(_remarks.WeatherWear, sky is "rain" or "snow" or "storm" ? sky : band);
        if (opener == null && wear == null) return null;
        return opener != null && wear != null ? $"{opener} {wear}" : opener ?? wear;
    }
}
