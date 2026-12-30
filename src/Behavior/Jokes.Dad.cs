using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;
using Godot;

namespace Lily.Behavior;

// The parts of jokes.json that answer the user: "hi hungry, I'm Lily!", things taken literally, knock-knock jokes, laughs and groans.
public sealed partial class Jokes
{
    /// <summary>Something she takes literally when it is all the note says.</summary>
    public sealed record LiteralReply(string[] Ask, string[] Say, double Chance);

    public double HiChance { get; private set; }
    public double HiRestMinutes { get; private set; }
    public double AfterChance { get; private set; }
    /// <summary>After a joke nobody reacted to; when picked up after a pun; when picked up before the punchline.</summary>
    public string[] After { get; private set; } = Array.Empty<string>();
    public string[] Groan { get; private set; } = Array.Empty<string>();
    public string[] Unfinished { get; private set; } = Array.Empty<string>();
    /// <summary>In the note, after a joke: what counts as a laugh or a groan, and her answers.</summary>
    public string[] Laughs { get; private set; } = Array.Empty<string>();
    public string[] Laughed { get; private set; } = Array.Empty<string>();
    public string[] Groans { get; private set; } = Array.Empty<string>();
    public string[] Groaned { get; private set; } = Array.Empty<string>();
    public string[] KnockThere { get; private set; } = Array.Empty<string>();
    public string[] KnockLaugh { get; private set; } = Array.Empty<string>();
    /// <summary>What calls a knock-knock joke off.</summary>
    public string[] Stops { get; private set; } = Array.Empty<string>();
    public IReadOnlyList<LiteralReply> Literals { get; private set; } = Array.Empty<LiteralReply>();

    readonly HashSet<string> _hiWords = new(), _hiSoft = new();
    readonly Dictionary<string, string[]> _hiSpecial = new();

    static string[] Lines(Godot.Collections.Dictionary d, string key) =>
        d.ContainsKey(key) ? d[key].AsGodotArray().Select(v => v.AsString()).ToArray() : Array.Empty<string>();

    void LoadDad(Godot.Collections.Dictionary d)
    {
        if (d.ContainsKey("hi"))
        {
            var hi = d["hi"].AsGodotDictionary();
            HiChance = hi["chance"].AsDouble();
            HiRestMinutes = hi["rest_minutes"].AsDouble();
            _hiWords.UnionWith(Lines(hi, "words"));
            _hiSoft.UnionWith(Lines(hi, "soft"));
            foreach (var (name, _) in hi["special"].AsGodotDictionary()) _hiSpecial[name.AsString()] = Lines(hi["special"].AsGodotDictionary(), name.AsString());
        }
        AfterChance = d.ContainsKey("after_chance") ? d["after_chance"].AsDouble() : 0;
        After = Lines(d, "after");
        Groan = Lines(d, "groan");
        Unfinished = Lines(d, "unfinished");
        Laughs = Lines(d, "laughs");
        Laughed = Lines(d, "laughed");
        Groans = Lines(d, "groans");
        Groaned = Lines(d, "groaned");
        KnockThere = Lines(d, "knock_there");
        KnockLaugh = Lines(d, "knock_laugh");
        Stops = Lines(d, "stops");
        if (d.ContainsKey("literal"))
            Literals = d["literal"].AsGodotArray().Select(v => v.AsGodotDictionary())
                .Select(l => new LiteralReply(Lines(l, "ask"), Lines(l, "say"), l.ContainsKey("chance") ? l["chance"].AsDouble() : 1)).ToList();
    }

    /// <summary>What was typed, as plain small words: no apostrophes ("I'm" = "im"), no marks, her name left off the ends.</summary>
    public static string Plain(string text)
    {
        var t = text.ToLowerInvariant().Replace("'", "").Replace("\u2019", "");
        t = Regex.Replace(t, @"[^\p{L}\p{Nd}]+", " ").Trim();
        t = Regex.Replace(t, @"^(hey |hi |hello )?lily (?=.)", "");
        return Regex.IsMatch(t, @"^(im|i am) lily$") ? t : Regex.Replace(t, @"(?<=.) lily$", "");
    }

    /// <summary>
    /// "I'm so hungry" = "so hungry": when that is all that was typed and every word of it is on the list of light ones. A list of what
    /// is allowed, not of what is not: a joke in answer to "I'm scared" would be unkind, whatever was forgotten.
    /// </summary>
    public string? HiName(string text)
    {
        var m = Regex.Match(Plain(text), @"^(?:im|i am) (.+)$");
        if (!m.Success) return null;
        var name = m.Groups[1].Value;
        var words = name.Split(' ');
        return words.Length <= 4 && _hiWords.Contains(words[^1]) && words[..^1].All(_hiSoft.Contains) ? name : null;
    }

    /// <summary>Lines of its own for this name ("back": "hi back! I'm front."), or none.</summary>
    public string[] HiSpecial(string name) => _hiSpecial.GetValueOrDefault(name) ?? Array.Empty<string>();

    public static bool IsKnock(string plain) => plain is "knock knock" or "knock" or "knockknock";

    public bool IsLaugh(string plain) => Laughs.Contains(plain) || Regex.IsMatch(plain, @"^(a?(ha|he){2,}h?|l(o+)l|lmao+)$");

    public LiteralReply? Literal(string plain) => Literals.FirstOrDefault(l => l.Ask.Contains(plain));
}
