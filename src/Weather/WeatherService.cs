using System;
using System.Collections.Generic;
using System.Threading.Tasks;
using Godot;

namespace Lily.Weather;

/// <summary>What the sky is doing right now, as a WMO weather code (what the weather service reports) and a temperature.</summary>
/// <summary><c>SeaC</c>: the sea's surface temperature at the town, null when it is not by the sea (or the sea was not answered for).</summary>
public readonly record struct WeatherReport(string Place, int Code, double TempC, bool IsDay, double? SeaC = null, string Where = "", bool Country = false);

/// <summary>How the look for the user's place went, for the scroll to say.</summary>
public enum PlaceState { None, Checking, Found, Unknown, Offline }

/// <summary><c>Where</c>: the place as found, with its region and country. <c>Country</c>: a whole country was written (one spot in its middle is asked about).</summary>
public readonly record struct PlaceStatus(PlaceState State, string Where = "", bool Country = false);

/// <summary>
/// Asks about the weather in a town. The only thing in Lily that uses the network, and only when Clause 6 is ticked and a town is
/// written on the scroll. Returns null if anything goes wrong (no connection, unknown town, odd answer): she just stays quiet.
/// </summary>
public interface IWeatherService
{
    Task<WeatherReport?> GetAsync(string town);
    /// <summary>The weather where the user is, found from their network address (no town written). Null if the place or the sky could not be found out.</summary>
    Task<WeatherReport?> GetHereAsync();
    /// <summary>Whether the service answered that it knows no place of this name (not the same as it not answering).</summary>
    bool Unknown(string town);
}

/// <summary>
/// Open-Meteo (open-meteo.com): no key, no account. The town's name goes to the geocoding endpoint (the coordinates are
/// remembered for the rest of the run), then those coordinates go to the forecast endpoint and to the marine endpoint (the sea's temperature). Nothing else is sent: no identifier,
/// no cookies. With the town left to her, a free IP lookup service (ipwho.is, then ipapi.co as a spare) is asked where the network address is: it sees
/// that address and nothing else, and only a town and coordinates (rounded to two decimals, about a kilometre) come back. The answer is kept for a few hours.
/// Needs to be in the scene tree (it uses HTTPRequest nodes).
/// </summary>
public partial class OpenMeteoWeather : Node, IWeatherService
{
    const string Geocoding = "https://geocoding-api.open-meteo.com/v1/search";
    const string Forecast = "https://api.open-meteo.com/v1/forecast";
    const string Marine = "https://marine-api.open-meteo.com/v1/marine";
    const string IpLookupA = "https://ipwho.is/?fields=success,city,latitude,longitude";
    const string IpLookupB = "https://ipapi.co/json/";
    const double HereCacheSeconds = 3 * 3600;      // where the network address is does not change by the minute: ask again after a few hours

    readonly Dictionary<string, (string Where, bool Country)> _where = new(StringComparer.OrdinalIgnoreCase);
    readonly HashSet<string> _unknown = new(StringComparer.OrdinalIgnoreCase);

    public bool Unknown(string town) => _unknown.Contains(town.Trim());

    (string Place, double Lat, double Lon)? _here;
    double _hereAt;

    readonly Dictionary<string, (string Place, double Lat, double Lon)> _places = new(StringComparer.OrdinalIgnoreCase);

    public async Task<WeatherReport?> GetAsync(string town)
    {
        try
        {
            town = town.Trim();
            if (town.Length == 0) return null;
            if (!_places.TryGetValue(town, out var p))
            {
                var g = await GetJson($"{Geocoding}?name={Uri.EscapeDataString(town)}&count=1&language=en&format=json");
                if (g == null) return null;                                  // no answer at all: not the same as no such place
                if (!g.ContainsKey("results")) { _unknown.Add(town); return null; }
                var results = g["results"].AsGodotArray();
                if (results.Count == 0) { _unknown.Add(town); return null; }
                _unknown.Remove(town);
                var r = results[0].AsGodotDictionary();
                p = (r["name"].AsString(), r["latitude"].AsDouble(), r["longitude"].AsDouble());
                _places[town] = p;
                string Part(string key) => r.ContainsKey(key) ? r[key].AsString() : "";
                var parts = new List<string> { p.Place };
                foreach (var more in new[] { Part("admin1"), Part("country") })
                    if (more.Length > 0 && !parts.Contains(more)) parts.Add(more);
                _where[town] = (string.Join(", ", parts), Part("feature_code").StartsWith("PCL"));
            }
            var report = await Report(p);
            return report is { } found && _where.TryGetValue(town, out var w) ? found with { Where = w.Where, Country = w.Country } : report;
        }
        catch (Exception e)
        {
            GD.Print($"weather: {e.Message}");
            return null;
        }
    }

    public async Task<WeatherReport?> GetHereAsync()
    {
        try
        {
            var now = Time.GetTicksMsec() / 1000.0;
            if (_here == null || now - _hereAt > HereCacheSeconds)
            {
                var found = await LocateByIp();
                if (found != null) { _here = found; _hereAt = now; }
                else if (_here == null) return null;            // (a failed lookup later keeps the old place)
            }
            return await Report(_here!.Value);
        }
        catch (Exception e)
        {
            GD.Print($"weather: {e.Message}");
            return null;
        }
    }

    async Task<(string Place, double Lat, double Lon)?> LocateByIp()
    {
        foreach (var url in new[] { IpLookupA, IpLookupB })
        {
            var d = await GetJson(url);
            if (d == null) continue;
            if (d.ContainsKey("success") && d["success"].VariantType == Variant.Type.Bool && !d["success"].AsBool()) continue;
            if (!d.ContainsKey("latitude") || !d.ContainsKey("longitude")) continue;
            if (d["latitude"].VariantType is not (Variant.Type.Float or Variant.Type.Int) || d["longitude"].VariantType is not (Variant.Type.Float or Variant.Type.Int)) continue;
            var city = d.ContainsKey("city") ? d["city"].AsString() : "";
            return (city.Length > 0 ? city : "your area", Math.Round(d["latitude"].AsDouble(), 2), Math.Round(d["longitude"].AsDouble(), 2));
        }
        return null;
    }

    async Task<WeatherReport?> Report((string Place, double Lat, double Lon) p)
    {
        var f = await GetJson($"{Forecast}?latitude={Num(p.Lat)}&longitude={Num(p.Lon)}&current=temperature_2m,weather_code,is_day");
        if (f?.ContainsKey("current") != true) return null;
        var c = f["current"].AsGodotDictionary();
        // the sea at the same spot (same service, same coordinates, nothing else sent): no number for a town away from the coast
        double? sea = null;
        var m = await GetJson($"{Marine}?latitude={Num(p.Lat)}&longitude={Num(p.Lon)}&current=sea_surface_temperature");
        if (m?.ContainsKey("current") == true)
        {
            var mc = m["current"].AsGodotDictionary();
            if (mc.ContainsKey("sea_surface_temperature") && mc["sea_surface_temperature"].VariantType is Variant.Type.Float or Variant.Type.Int)
                sea = mc["sea_surface_temperature"].AsDouble();
        }
        return new WeatherReport(p.Place, c["weather_code"].AsInt32(), c["temperature_2m"].AsDouble(), c["is_day"].AsInt32() != 0, sea);
    }

    static string Num(double v) => v.ToString("0.####", System.Globalization.CultureInfo.InvariantCulture);

    async Task<Godot.Collections.Dictionary?> GetJson(string url)
    {
        var http = new HttpRequest { Timeout = 15 };
        AddChild(http);
        try
        {
            if (http.Request(url) != Error.Ok) return null;
            var done = await ToSignal(http, HttpRequest.SignalName.RequestCompleted);
            var result = (long)done[0];
            var code = (long)done[1];
            if (result != (long)HttpRequest.Result.Success || code != 200) return null;
            return Json.ParseString(((byte[])done[3]).GetStringFromUtf8()).Obj as Godot.Collections.Dictionary;
        }
        finally
        {
            http.QueueFree();
        }
    }
}

/// <summary>A pretend weather service for tests: no network. Counts how often it was asked.</summary>
public sealed class WeatherFake : IWeatherService
{
    public WeatherReport? Report;
    public int Asked;
    public string LastTown = "";
    /// <summary>How often she asked for the weather "here" (the town left to her); those count in <see cref="Asked"/> too.</summary>
    public int AskedHere;
    /// <summary>Names this pretend service knows no place for.</summary>
    public readonly HashSet<string> UnknownTowns = new();

    public bool Unknown(string town) => UnknownTowns.Contains(town);

    public Task<WeatherReport?> GetAsync(string town)
    {
        Asked++;
        LastTown = town;
        return Task.FromResult(Report);
    }

    public Task<WeatherReport?> GetHereAsync()
    {
        Asked++;
        AskedHere++;
        LastTown = "";
        return Task.FromResult(Report);
    }
}

/// <summary>The sky in a few words she has lines for.</summary>
public static class SkyKind
{
    /// <summary>storm, snow, rain, fog, hot, cold, clear or cloudy (cloudy: nothing worth saying).</summary>
    public static string Category(WeatherReport r)
    {
        var c = r.Code;
        if (c >= 95) return "storm";
        if (c is >= 71 and <= 77 or 85 or 86) return "snow";
        if (c is >= 51 and <= 67 or >= 80 and <= 82) return "rain";
        if (c is 45 or 48) return "fog";
        if (r.TempC >= 28) return "hot";
        if (r.TempC <= 0) return "cold";
        if (c == 0 && r.IsDay) return "clear";
        return "cloudy";
    }

    /// <summary>How warm it is, in words she has advice for: freezing (0 or less), cold (to 8), cool (to 15), mild (to 21), warm (to 27), hot.</summary>
    public static string TempBand(double c) => c <= 0 ? "freezing" : c <= 8 ? "cold" : c <= 15 ? "cool" : c <= 21 ? "mild" : c <= 27 ? "warm" : "hot";
}
