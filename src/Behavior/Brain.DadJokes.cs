using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// Dad jokes that need the user: "I'm hungry" typed in the note ("hi hungry, I'm Lily!", a running gag, in front of her real answer),
/// things in the note she takes literally, knock-knock jokes the user tells her, and what she says when she is picked up right after
/// a pun. The words are in jokes.json; the running gag is the references.json entry for the moment "note_hi".
/// </summary>
public partial class Brain
{
    /// <summary>Picked up within this many seconds of a pun, she takes it as the answer to it.</summary>
    public double GroanSeconds { get; set; } = 10;
    /// <summary>Chance of "hi hungry, I'm Lily!" when the note gives her the opening (null: as in jokes.json).</summary>
    public double? HiChance { get; set; }

    double _punAt = double.NegativeInfinity;      // when she last made a pun
    double _hiAt = double.NegativeInfinity;       // when she last did the "hi hungry" one
    bool _noteJoke;                               // her last answer in the note was a joke: a laugh or a groan is about that
    int _knock;                                   // a knock-knock joke of the user's: 1 = she asked who's there, 2 = she asked "... who?"

    static double Clock => Time.GetTicksMsec() / 1000.0;

    string? OneOf(IReadOnlyList<string> lines) => lines.Count == 0 ? null : lines[_rng.RandiRange(0, lines.Count - 1)];

    /// <summary>She just made a pun: being picked up now is an answer to it.</summary>
    void Punned() => _punAt = Clock;

    /// <summary>Now and then a word after a joke nobody laughed at, once it has been read.</summary>
    void AfterJoke()
    {
        Punned();
        if (_rng.Randf() >= Jokes.AfterChance || OneOf(Jokes.After) is not { } line) return;
        _bubble.SayWhenFree(line, patience: 12, ready: () => !WrappingUp && !_body.Asleep && !_body.Listening && !_body.Napping && !Performing
            && _body.State != BodyController.BodyState.Carried);
    }

    /// <summary>Picked up right after a pun, or between a joke's setup and its punchline: she has a word about that instead of the protest.</summary>
    bool GroanedAt()
    {
        var cutOff = _pending != null;
        if (!cutOff && Clock - _punAt > GroanSeconds) return false;
        _pending = null;
        _punAt = double.NegativeInfinity;
        if (OneOf(cutOff ? Jokes.Unfinished : Jokes.Groan) is not { } line) return false;
        // (as with the protest: not before she has leapt up to the pointer)
        GetTree().CreateTimer(GrabSayDelay * (Pace > 0 ? Pace : 1)).Timeout += () =>
        {
            if (_body.State == BodyController.BodyState.Carried) Say(new[] { line }, turn: Turn.Now);
        };
        return true;
    }

    /// <summary>What goes in front of her real answer when the note says "I'm hungry": the joke, or null (not such a line, or not this time).</summary>
    public string? HiFor(string question)
    {
        if (Jokes.HiName(question) is not { } name) return null;
        var own = OneOf(Jokes.HiSpecial(name));
        if (name != "lily")                                   // (another Lily always gets an answer)
        {
            if (Clock - _hiAt < (JokeDay?.HiRestMinutes ?? Jokes.HiRestMinutes) * 60 || _rng.Randf() >= (HiChance ?? JokeDay?.HiChance ?? Jokes.HiChance)) return null;
            if (own != null && _rng.Randf() < 0.5) own = null;
        }
        var line = own ?? MomentLine("note_hi", 1)?.Replace("{x}", name);
        if (line == null) return null;
        _hiAt = Clock;
        _noteJoke = true;
        return line;
    }

    /// <summary>An answer she has ready for the note, so that the model is not asked: a joke, or her part in one of the user's. Else null.</summary>
    public string? JokeFor(string question)
    {
        var said = Jokes.Plain(question);
        var afterJoke = _noteJoke;
        _noteJoke = false;
        var knock = _knock;
        _knock = 0;
        if (Jokes.IsKnock(said)) { _knock = 1; return OneOf(Jokes.KnockThere); }
        if (knock == 1 && said.Length > 0 && !question.Contains('?') && said.Split(' ').Length <= 5 && !Jokes.Stops.Contains(said))
        {
            _knock = 2;
            return question.Trim().TrimEnd('.', '!') + " who?";
        }
        if (knock == 2 && said.Length > 0 && !Jokes.Stops.Contains(said)) return OneOf(Jokes.KnockLaugh);
        if (afterJoke && Jokes.IsLaugh(said)) return OneOf(Jokes.Laughed);
        if (afterJoke && Jokes.Groans.Contains(said)) return OneOf(Jokes.Groaned);
        if (Jokes.IsAskedFor(question) && Jokes.Next(JokeDay)?.Whole is { } joke) { _noteJoke = true; return joke; }
        if (Jokes.Literal(said) is { } literal && _rng.Randf() < literal.Chance) { _noteJoke = true; return OneOf(literal.Say); }
        return null;
    }

    /// <summary>Debug: "hi hungry, I'm Lily!" in the bubble (rehearsed: the gag's own count stays).</summary>
    public string DebugHi() => DebugGag("hi_im");

    /// <summary>Debug: what she says when picked up after a pun, or before the punchline.</summary>
    public string DebugGroan(bool unfinished)
    {
        if (OneOf(unfinished ? Jokes.Unfinished : Jokes.Groan) is not { } line) return "no lines for that";
        return Say(new[] { line }, turn: Turn.Now) ? line : "she cannot talk just now";
    }
}
