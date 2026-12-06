using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using Godot;

namespace Lily.Chat;

/// <summary>
/// Who she is when you talk with her, from assets/data/persona.json: the text the language model is given before every question
/// (who she is, how she talks, how long an answer may be, example conversations, the mood of her mischief choice, what moment it is), and what she says
/// when she cannot answer.
/// </summary>
public sealed class Persona
{
    public const string Path = "res://assets/data/persona.json";

    string _who = "", _voice = "", _length = "", _follow = "", _rules = "", _examplesIntro = "", _now = "", _factsIntro = "";
    readonly List<List<(string You, string Her)>> _examples = new();     // example conversations: question and answer pairs
    readonly Dictionary<string, string> _moods = new();
    readonly Dictionary<string, (string Say, string Hint)> _problems = new();

    /// <summary>The mood used when the contract is not signed.</summary>
    public const string Unsigned = "unsigned";

    public IReadOnlyCollection<string> Moods => _moods.Keys;

    public static Persona Load(string path = Path)
    {
        var p = new Persona();
        if (!FileAccess.FileExists(path)) return p;
        var d = Json.ParseString(FileAccess.GetFileAsString(path)).AsGodotDictionary();
        string Text(string key) => d.ContainsKey(key) ? d[key].AsString() : "";
        p._who = Text("who");
        p._voice = Text("voice");
        p._length = Text("length");
        p._follow = Text("follow");
        p._rules = Text("rules");
        p._examplesIntro = Text("examples_intro");
        p._now = Text("now");
        p._factsIntro = Text("facts_intro");
        if (d.ContainsKey("examples"))
            foreach (var talk in d["examples"].AsGodotArray())
            {
                var pairs = new List<(string, string)>();
                foreach (var pair in talk.AsGodotArray())
                {
                    var a = pair.AsGodotArray();
                    if (a.Count >= 2) pairs.Add((a[0].AsString(), a[1].AsString()));
                }
                if (pairs.Count > 0) p._examples.Add(pairs);
            }
        if (d.ContainsKey("moods"))
            foreach (var (k, v) in d["moods"].AsGodotDictionary()) p._moods[k.AsString()] = v.AsString();
        if (d.ContainsKey("problems"))
            foreach (var (k, v) in d["problems"].AsGodotDictionary())
            {
                var e = v.AsGodotDictionary();
                p._problems[k.AsString()] = (e.ContainsKey("say") ? e["say"].AsString() : "", e.ContainsKey("hint") ? e["hint"].AsString() : "");
            }
        return p;
    }

    /// <summary>morning (5-12), afternoon (12-18), evening (18-23), night.</summary>
    public static string DayPart(DateTime t) => t.Hour switch
    {
        >= 5 and < 12 => "morning",
        >= 12 and < 18 => "afternoon",
        >= 18 and < 23 => "evening",
        _ => "night",
    };

    /// <summary>
    /// The text the model is given before the conversation. <paramref name="facts"/> are the things she has been told about the
    /// moment; the caller passes only what the contract allows.
    /// </summary>
    public string System(string mood, string you, DateTime now, IEnumerable<string>? facts = null)
    {
        var s = new StringBuilder();
        void Part(string text) { if (text.Length > 0) s.Append(text).Append('\n'); }
        Part(_who);
        Part(_voice);
        Part(_length);
        Part(_follow);
        Part(_rules);
        if (_examples.Count > 0)
        {
            Part(_examplesIntro);
            foreach (var talk in _examples)
            {
                foreach (var (q, a) in talk) s.Append("Q: ").Append(q).Append('\n').Append("A: ").Append(a).Append('\n');
                s.Append('\n');
            }
        }
        Part(_moods.TryGetValue(mood, out var m) ? m : "");
        Part(_now.Replace("{weekday}", now.DayOfWeek.ToString()).Replace("{daypart}", DayPart(now)).Replace("{you}", you));
        var told = facts?.Where(f => !string.IsNullOrWhiteSpace(f)).ToList();
        if (told is { Count: > 0 })
        {
            Part(_factsIntro);
            foreach (var f in told) s.Append("- ").Append(f.Trim()).Append('\n');
        }
        return s.ToString().TrimEnd();
    }

    /// <summary>What she says about a problem, and the plain explanation for the user ("" when the file has neither).</summary>
    public (string Say, string Hint) Problem(string kind, string detail)
    {
        if (!_problems.TryGetValue(kind, out var p)) _problems.TryGetValue(ChatProblem.NoAnswer, out p);
        return (p.Say ?? "", (p.Hint ?? "").Replace("{path}", detail));
    }
}
