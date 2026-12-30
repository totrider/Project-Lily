using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// The red envelope (lunar.json 'envelope'): the first thing she does on Chinese New Year's Day while the user is there, under a signed
/// contract, once a year. She holds it up and opens it: coins drop out of it (she looks after those), then she reads the user the letter
/// she wrote, and last comes the plushie of the year's animal. What is in it is hers, and the year used up, the moment the letter
/// comes out; cut short before that, she tries again. A day missed is made up for until the festival is over.
/// </summary>
public partial class Brain
{
    /// <summary>A letter: what she reads out, in one or two bubbles.</summary>
    string[][] _letters = Array.Empty<string[]>();
    string[] _envelopeOffer = Array.Empty<string>(), _envelopeLate = Array.Empty<string>(), _envelopeDone = Array.Empty<string>();
    int _envelopeCopper;
    double _envelopePresent = 60;
    string? _envelopeFile;
    int _envelopeYear, _lastLetter = -1, _pretendEnvelope;
    Timer? _envelopeTimer;

    /// <summary>How many she has given this run, and the letter in the last one.</summary>
    public int EnvelopesGiven { get; private set; }
    public IReadOnlyList<string> LastLetter { get; private set; } = Array.Empty<string>();

    /// <summary>The plushie of this animal's year (a find id).</summary>
    public static string YearPlush(string animal) => $"plush_year_{animal}";

    void ReadEnvelope(Godot.Collections.Dictionary d)
    {
        static string[] Lines(Variant v) => v.AsGodotArray().Select(x => x.AsString()).ToArray();
        _envelopeCopper = d["copper"].AsInt32();
        _envelopePresent = d["present_seconds"].AsDouble();
        _envelopeOffer = Lines(d["offer"]);
        _envelopeLate = Lines(d["late"]);
        _envelopeDone = Lines(d["done"]);
        _letters = d["letters"].AsGodotArray().Select(Lines).ToArray();
    }

    /// <summary>From now on she gives it by herself, and remembers in this file for which year she has (null: only until she is gone).</summary>
    public void StartEnvelope(string? file)
    {
        _envelopeFile = file;
        var saved = new ConfigFile();
        if (file != null && saved.Load(file) == Error.Ok)
        {
            _envelopeYear = saved.GetValue("envelope", "year", 0).AsInt32();
            _lastLetter = saved.GetValue("envelope", "letter", -1).AsInt32();
        }
        _envelopeTimer = new Timer { OneShot = true };
        _envelopeTimer.Timeout += EnvelopeTime;
        AddChild(_envelopeTimer);
        _envelopeTimer.Start(20);
    }

    /// <summary>True from New Year's Day until she has given it (or the festival is over). Nothing else festive goes before it.</summary>
    public bool EnvelopeDue => _envelopeTimer != null && Active != null && LunarFestival && LunarYear.Day(Now()) >= 0
        && (_trueNow != null ? _pretendEnvelope : _envelopeYear) != Now().Year;

    /// <summary>The envelope's timer: is it the day, is the user there, and is she free?</summary>
    public void EnvelopeTime()
    {
        var wait = 60.0;
        if (EnvelopeDue && (IdleFor?.Invoke() ?? 0) < _envelopePresent && !_bubble.Showing && !_busy && !_sensor.IsFullscreen(_sensor.GetForeground()))
        {
            wait = 15;
            if (_body.State == BodyController.BodyState.Perched) _body.DropDown(_ => { });       // down first: she gives it standing on the ground
            else GiveEnvelope(true);
        }
        _envelopeTimer?.Start(wait);
    }

    /// <summary>She gives the envelope now; <paramref name="counts"/> = it is this year's. False when she cannot just now.</summary>
    public bool GiveEnvelope(bool counts)
    {
        var plush = Finds.ById(YearPlush(YearAnimal));
        if (_letters.Length == 0 || plush == null || _body.Asleep || BodySprite.FindPicture("red_envelope") is not { } closed
            || BodySprite.FindPicture("red_letter") is not { } paper || BodySprite.FindPicture(plush.Id) is not { } toy) return false;
        string One(string[] lines) => lines.Length == 0 ? "" : lines[_rng.RandiRange(0, lines.Length - 1)];
        var number = _rng.RandiRange(0, _letters.Length - 1);
        if (number == _lastLetter) number = (number + 1) % _letters.Length;                       // never last year's again
        var letter = _letters[number];
        var offer = One(LunarYear.Day(Now()) > 0 ? _envelopeLate : _envelopeOffer);
        var toyLine = One(plush.Say);
        var gold = new Color("f8c838");
        var year = Now().Year;
        var pretending = _trueNow != null;
        return _body.Unwrap(new BodyController.DigPlan(0, closed, true, SpeechBubble.ReadTime(offer),
            Shown: () =>
            {
                _bubble.Say(offer, SpeechBubble.ReadTime(offer), _body.FindLift);
                Face("envelope");
            },
            Lock: BodyController.DigLock.Opening,
            Excitement: 2, Glow: gold, Opened: BodySprite.FindPicture("red_envelope_open"),
            Loot: new[]
            {
                new BodyController.DigItem(paper, letter.Sum(p => SpeechBubble.ReadTime(p)) + 1, () =>
                {
                    // from here on it has been given, whatever happens to the rest of it
                    if (counts) EnvelopeGiven(year, number, pretending);
                    EnvelopesGiven++;
                    LastLetter = letter;
                    Collection.Add(plush.Id);
                    _bubble.Say(letter[0], SpeechBubble.ReadTime(letter[0]), _body.FindLift);
                    if (letter.Length > 1) SayAfter(letter[1], 10, _body.FindLift);
                    Face("envelope_letter");
                    Pay(_envelopeCopper, "red envelope", _body.EyePoint - new Vector2(0, 60 * BodySprite.UiFactor));
                    Changed?.Invoke();
                }, gold, 1),
                new BodyController.DigItem(toy, SpeechBubble.ReadTime(toyLine) + 0.5, () =>
                {
                    LastFind = plush;
                    LastFindLine = toyLine;
                    _bubble.Say(toyLine, SpeechBubble.ReadTime(toyLine), _body.FindLift);
                    Face($"dig_{Finds.RarityOf(plush).Id}");
                    Changed?.Invoke();
                }, Finds.RarityOf(plush).Colour, Finds.Excitement(plush)),
            },
            Emptied: () => SayWithFace(One(_envelopeDone), "dig_keep")));
    }

    void EnvelopeGiven(int year, int letter, bool pretending)
    {
        _lastLetter = letter;
        if (pretending) { _pretendEnvelope = year; return; }                                     // a pretend day never uses up the real one
        _envelopeYear = year;
        if (_envelopeFile == null) return;
        var file = new ConfigFile();
        file.SetValue("envelope", "year", year);
        file.SetValue("envelope", "letter", letter);
        file.Save(_envelopeFile);
    }

    // ---- debug ----

    /// <summary>Debug: she gives it now, whatever the day; this year's stays to come.</summary>
    public string DebugEnvelope() => GiveEnvelope(false)
        ? $"she gives you a red envelope, with the {YearAnimal} in it (this year's own is still to come)"
        : "she must be standing on the ground with nothing else to do";

    /// <summary>Debug: whether this year's envelope has been given.</summary>
    public string EnvelopeSummary() => EnvelopeDue ? "this year's envelope is due: she gives it within a minute, once she is free and you are there"
        : LunarFestival && LunarYear.Day(Now()) >= 0 && Active != null ? "this year's envelope has been given" : "no envelope is due today (it comes on New Year's Day, under a signed contract)";
}
