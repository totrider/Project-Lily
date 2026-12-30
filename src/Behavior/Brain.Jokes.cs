using System;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// Jokes and puns (assets/data/jokes.json): now and then she tells one by herself (once the contract is signed, whatever the
/// mischief choice), and the note gets one when asked. A punchline follows its setup after a beat, unless something else
/// happened to her in between.
/// </summary>
public partial class Brain
{
    Timer? _jokeTimer, _punchTimer;
    Joke? _pending;                 // the joke whose punchline is still to come
    string _setupShown = "";

    /// <summary>Her jokes (set before <see cref="StartJokes"/>).</summary>
    public Jokes Jokes { get; set; } = Jokes.Load();

    /// <summary>Seconds after the setup before the punchline, on top of the time it takes to read the setup.</summary>
    public double PunchlineBeat { get; set; } = 2.2;

    /// <summary>
    /// Starts telling jokes by herself (call once she is in the tree). <paramref name="memoryFile"/>: where she remembers what
    /// she has told (null: nothing is read or saved).
    /// </summary>
    public void StartJokes(string? memoryFile)
    {
        if (memoryFile != null) Jokes.Remember(memoryFile);
        _jokeTimer = new Timer { OneShot = true };
        _jokeTimer.Timeout += JokeTime;
        AddChild(_jokeTimer);
        ScheduleJoke();
    }

    void ScheduleJoke()
    {
        var (min, max) = JokeEveryMinutes;
        _jokeTimer?.Start(_rng.RandfRange((float)min, (float)max) * 60);
    }

    /// <summary>The joke day it is (April Fools), or null on an ordinary day.</summary>
    public Jokes.JokeDay? JokeDay => Jokes.Days.FirstOrDefault(d => Refs.InSeason(d.Season, Now()));

    /// <summary>Minutes between the jokes she tells by herself today.</summary>
    public (double Min, double Max) JokeEveryMinutes => JokeDay?.EveryMinutes ?? Jokes.EveryMinutes;

    /// <summary>Chance a reference takes the place of an ordinary line today.</summary>
    double ReferenceChance => Math.Max(Refs.Chance, JokeDay?.ReferenceChance ?? 0);

    /// <summary>Debug: behave as if this season were on ("" = none, null = by the date); her joke timer starts over at that day's pace.</summary>
    public void DebugSeason(string? season)
    {
        Refs.SeasonOverride = season;
        _hiAt = double.NegativeInfinity;
        ScheduleJoke();
    }

    /// <summary>Debug: pretend it is 1 April (jokes, lines and clothes), or go back to today. The first joke comes after a few seconds.</summary>
    public string DebugAprilFools(bool on)
    {
        DebugSeason(on ? "april_fools" : null);
        if (Wardrobe != null) DebugOutfitDay(on ? "april_fools" : null);
        var (min, max) = JokeEveryMinutes;
        if (!on) return $"it is today again: a joke every {min:0}-{max:0} minutes";
        _jokeTimer?.Start(10);
        return $"pretending it is 1 April: a joke in 10 seconds, then every {min:0}-{max:0} minutes; her glasses come at the next good moment"
            + (Active == null ? ". but the contract is not signed, so she tells none by herself" : "");
    }

    void JokeTime()
    {
        var front = _sensor.GetForeground();
        // not a good moment: try again shortly rather than skip a whole turn
        if (Active == null || _busy || _bubble.Showing || _body.Tumbling || _body.State == BodyController.BodyState.Carried
            || _sensor.IsFullscreen(front) || !TellJoke()) { _jokeTimer?.Start(60); return; }
        ScheduleJoke();
    }

    /// <summary>Tells the next joke in her bubble. False when she cannot just now (asleep, the note open ...) or has none.</summary>
    public bool TellJoke()
    {
        if (WrappingUp || _body.Asleep || _body.Listening || _body.Napping) return false;
        if (Jokes.Next(JokeDay) is not { } joke) return false;
        _punchTimer?.Stop();
        _pending = null;
        var read = SpeechBubble.ReadTime(joke.Setup);
        _bubble.Say(joke.Setup, read);
        Face(joke.Punchline.Length > 0 ? "joke_setup" : "joke_punch");
        if (joke.Punchline.Length == 0) { AfterJoke(); return true; }
        _pending = joke;
        _setupShown = _bubble.Text;
        if (_punchTimer == null)
        {
            _punchTimer = new Timer { OneShot = true };
            _punchTimer.Timeout += Punchline;
            AddChild(_punchTimer);
        }
        _punchTimer.Start(read + PunchlineBeat - 2.0);
        return true;
    }

    void Punchline()
    {
        if (_pending is not { } joke) return;
        _pending = null;
        // picked up, put to sleep, spoken to, or saying something else by now: the joke is dropped
        if (_body.Asleep || _body.Listening || _body.Napping || _body.State == BodyController.BodyState.Carried || _body.Tumbling) return;
        if (_bubble.Text.Length > 0 && _bubble.Text != _setupShown) return;
        _bubble.Say(joke.Punchline);
        Face("joke_punch");
        AfterJoke();
    }
}
