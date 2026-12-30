using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;
using Godot;

namespace Lily.Behavior;

/// <summary>One joke: a setup and its punchline, or a one-liner (<see cref="Punchline"/> empty).</summary>
public sealed record Joke(string Setup, string Punchline = "")
{
    /// <summary>The whole joke at once, as the note shows it.</summary>
    public string Whole => Punchline.Length > 0 ? Setup + "\n" + Punchline : Setup;
}

/// <summary>
/// Her jokes and puns (assets/data/jokes.json). <see cref="Next"/> picks one by weighted random: every telling makes that
/// joke much less likely to come again, but never impossible. With a memory file (<see cref="Remember"/>) she keeps count
/// between runs.
/// </summary>
public sealed partial class Jokes
{
    public const string Path = "res://assets/data/jokes.json";

    public IReadOnlyList<Joke> All { get; private set; } = Array.Empty<Joke>();
    /// <summary>Minutes between the jokes she tells by herself (a range).</summary>
    public (double Min, double Max) EveryMinutes { get; private set; } = (20, 40);

    /// <summary>
    /// A day on which she jokes more: while <see cref="Season"/> (a name from the seasons in references.json) is on she tells one every
    /// <see cref="EveryMinutes"/>, <see cref="Share"/> of them from the day's own <see cref="Jokes"/>; "hi hungry" comes with <see cref="HiChance"/>
    /// and rests <see cref="HiRestMinutes"/>; a reference takes an ordinary line's place with at least <see cref="ReferenceChance"/>, and
    /// puns and the day's own lines are <see cref="PunWeight"/> times likelier among them.
    /// </summary>
    public sealed record JokeDay(string Season, (double Min, double Max) EveryMinutes, double Share, double HiChance, double HiRestMinutes,
        double ReferenceChance, double PunWeight, IReadOnlyList<Joke> Jokes)
    {
        /// <summary>The pranks she plays that day (Jokes.Pranks.cs).</summary>
        public Pranks Pranks { get; init; } = new(null, null, null);
    }

    public IReadOnlyList<JokeDay> Days { get; private set; } = Array.Empty<JokeDay>();

    readonly Dictionary<string, int> _told = new();   // times each joke has been told, by its words (so editing the list moves nothing)
    readonly RandomNumberGenerator _rng = new();
    string _last = "";
    string? _memory;            // where the counts are kept (null: this run only)

    /// <summary>Keeps her count of what she has told in this file, and takes up what is in it already.</summary>
    public void Remember(string path)
    {
        _memory = path;
        if (!FileAccess.FileExists(path)) return;
        var parsed = Json.ParseString(FileAccess.GetFileAsString(path));
        if (parsed.VariantType != Variant.Type.Dictionary) return;
        var d = parsed.AsGodotDictionary();
        if (d.ContainsKey("last")) _last = d["last"].AsString();
        if (d.ContainsKey("told"))
            foreach (var (words, times) in d["told"].AsGodotDictionary()) _told[words.AsString()] = times.AsInt32();
    }

    void Save()
    {
        if (_memory == null) return;
        var told = new Godot.Collections.Dictionary();
        foreach (var (words, times) in _told) told[words] = times;
        using var f = FileAccess.Open(_memory, FileAccess.ModeFlags.Write);
        f?.StoreString(Json.Stringify(new Godot.Collections.Dictionary { { "last", _last }, { "told", told } }, "  "));
    }

    public static Jokes Load(string path = Path)
    {
        var j = new Jokes();
        j._rng.Randomize();
        using var f = FileAccess.Open(path, FileAccess.ModeFlags.Read);
        if (f == null) return j;
        var d = Json.ParseString(f.GetAsText()).AsGodotDictionary();
        if (d == null) return j;
        if (d.ContainsKey("every_minutes") && d["every_minutes"].AsGodotArray() is { Count: 2 } range)
            j.EveryMinutes = (range[0].AsDouble(), range[1].AsDouble());
        if (d.ContainsKey("jokes"))
            j.All = Deck(d["jokes"]);
        if (d.ContainsKey("days"))
            j.Days = d["days"].AsGodotArray().Select(v => v.AsGodotDictionary()).Select(x =>
            {
                var every = x["every_minutes"].AsGodotArray();
                return new JokeDay(x["season"].AsString(), (every[0].AsDouble(), every[1].AsDouble()), x["share"].AsDouble(), x["hi_chance"].AsDouble(),
                    x["hi_rest_minutes"].AsDouble(), x["reference_chance"].AsDouble(), x["pun_weight"].AsDouble(), Deck(x["jokes"])) { Pranks = ReadPranks(x) };
            }).ToList();
        j.LoadDad(d);
        return j;
    }

    static List<Joke> Deck(Variant list) => list.AsGodotArray().Select(v => v.VariantType == Variant.Type.Array
        ? new Joke(v.AsGodotArray()[0].AsString(), v.AsGodotArray()[1].AsString())
        : new Joke(v.AsString())).ToList();

    /// <summary>How likely a joke is next, against one never told (1): a quarter after one telling, a ninth after two, and so on.</summary>
    public double Weight(int joke) => Weight(All[joke]);

    double Weight(Joke joke) { var n = 1 + _told.GetValueOrDefault(joke.Whole); return 1.0 / (n * n); }

    /// <summary>How often she has told this one.</summary>
    public int Told(int joke) => _told.GetValueOrDefault(All[joke].Whole);

    /// <summary>A joke by weighted random (never the one she has just told), or null when there are none. On a joke day now and then one of the day's own.</summary>
    public Joke? Next(JokeDay? day = null)
    {
        var deck = day is { Jokes.Count: > 0 } && _rng.Randf() < day.Share ? day.Jokes : All;
        if (deck.Count == 0) return null;
        var total = 0.0;
        for (var i = 0; i < deck.Count; i++) if (deck[i].Whole != _last || deck.Count == 1) total += Weight(deck[i]);
        var roll = _rng.Randf() * total;
        var pick = -1;
        for (var i = 0; i < deck.Count; i++)
        {
            if (deck[i].Whole == _last && deck.Count > 1) continue;
            pick = i;
            if ((roll -= Weight(deck[i])) <= 0) break;
        }
        _last = deck[pick].Whole;
        _told[_last] = _told.GetValueOrDefault(_last) + 1;
        Save();
        return deck[pick];
    }

    static readonly Regex Asking = new(
        @"^\W*((hey|hi|ok|okay|and|lily)\W+)*(please\W+)?((can|could|will|would) you\W+)?(please\W+)?" +
        @"((tell|say|give|got|know|have)( (me|us))?( you)?\W+|do you (know|have)( any| a)?\W+)?" +
        @"((a|an|any|another|one more|some)\W+)?((good|funny|bad|new|other)\W+)?(joke|pun)s?" +
        @"(\W+(please|lily|for me|again))*\W*$", RegexOptions.IgnoreCase | RegexOptions.Compiled);

    /// <summary>Is this nothing but a request for a joke or a pun? (Talk about jokes goes to the language model as usual.)</summary>
    public static bool IsAskedFor(string question) => Asking.IsMatch(question);
}
