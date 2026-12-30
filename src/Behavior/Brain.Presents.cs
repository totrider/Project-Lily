using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// The December presents (<see cref="Behavior.Presents"/>): they are opened by her and the user together. A click on the waiting
/// present (<see cref="PresentWindow"/>) brings her to it; once she is beside it, more clicks pull the ribbon, and the last one
/// opens it: she holds up the box and what is in it comes out, like a loot box. Everything in it is hers the moment the box flies
/// open, and only then is the day marked: a present cut short before that is still waiting. Needs no contract.
/// </summary>
public partial class Brain
{
    public Presents Presents { get; set; } = Presents.Load();
    /// <summary>Which have been opened (set before use; the self-test gives her a throwaway one).</summary>
    public PresentLog PresentLog { get; set; } = new();
    /// <summary>The calendar the presents go by.</summary>
    public Func<DateTime> PresentClock { get; set; } = () => DateTime.Now;

    DateTime? _pretendDay;
    PresentLog? _pretendLog;
    int _tugDay, _tugs;
    bool _unwrapping;

    DateTime PresentToday => _pretendDay ?? PresentClock();
    PresentLog Log => _pretendLog ?? PresentLog;

    /// <summary>
    /// Her birthday is the day the contract was signed; unsigned, it is today, so nothing piles up before then. A pretend date
    /// counts from long ago.
    /// </summary>
    DateTime PresentBirthday => _pretendDay != null ? DateTime.MinValue : OutfitSignedOn() ?? PresentToday;

    /// <summary>The days whose present is waiting, oldest first.</summary>
    public IReadOnlyList<int> PresentsOwed => _pretendDay == null && !EventOn("christmas") ? Array.Empty<int>() : Log.Owed(Presents, PresentToday, PresentBirthday);
    /// <summary>True while she holds a present that has not flown open yet (the pile does not show it meanwhile).</summary>
    public bool Unwrapping => _unwrapping;
    /// <summary>What came out of the last present, and which day's it was.</summary>
    public (int Day, IReadOnlyList<Finds.Find> Loot)? LastPresent { get; private set; }

    /// <summary>How near (desktop px, middle to middle) she stands to a present to pull at it.</summary>
    public int PresentReach { get; set; } = 130;

    /// <summary>
    /// A click on the waiting present at desktop x <paramref name="at"/>. Says what came of it: "come" (she is on her way),
    /// "tug" (she is beside it, and it is not open yet), "open" (it opens), "busy" or "" (none is waiting).
    /// <paramref name="shake"/> is called when the present should rattle.
    /// </summary>
    public string ClickPresent(int at, Action? shake = null)
    {
        var owed = PresentsOwed;
        if (owed.Count == 0 || _unwrapping) return "";
        var day = owed[0];
        if (_body.Asleep || _busy || _body.Digging) return "busy";
        if (_body.State == BodyController.BodyState.Perched) { _body.Fall(); return "busy"; }     // down first: click again
        if (_body.State != BodyController.BodyState.Ground) return "busy";
        if (Math.Abs(_body.MiddleX - at) > PresentReach)
        {
            var started = _body.Chase(() => at, PresentReach * 0.8, 30, null, arrived =>
            {
                if (arrived) SayWithFace(Presents.Say(Presents.Special(day) ? "special_ready" : "ready", _rng.Randf, day), "dig_ponder");
            }, false, 1.6f);
            if (!started) return "busy";
            SayWithFace(Presents.Say("come", _rng.Randf, day), "dig_keep");
            return "come";
        }
        if (_tugDay != day) (_tugDay, _tugs) = (day, 0);
        if (++_tugs < Presents.TugsFor(day))
        {
            shake?.Invoke();
            SayWithFace(Presents.Say("tug", _rng.Randf, day), "dig_ponder");
            return "tug";
        }
        if (OpenPresent(day)) { _tugs = 0; return "open"; }
        _tugs--;
        return "busy";
    }

    void SayWithFace(string line, string face)
    {
        SayAfter(line, 6);
        Face(face);
    }

    bool OpenPresent(int day)
    {
        var wrap = Presents.WrapFor(day);
        var closed = BodySprite.FindPicture($"present_{wrap}");
        var loot = Presents.Loot(Finds, day, _rng.Randf).Where(f => BodySprite.FindPicture(f.Id) != null).ToList();
        if (closed == null || loot.Count == 0) return false;
        var special = Presents.Special(day);
        var today = PresentToday;
        var log = Log;
        var items = new List<BodyController.DigItem>();
        var had = new Dictionary<string, int>();
        foreach (var find in loot)
        {
            var f = find;
            had[f.Id] = had.GetValueOrDefault(f.Id) + 1;
            // in the big box the everyday things only get their name, so the good ones have the room
            var said = special && f.Rarity < 2 ? $"{f.Name}!" : Finds.Line(f, Collection.Count(f.Id) + had[f.Id], _rng.Randf);
            var hold = special && f.Rarity < 2 ? 0.8 : SpeechBubble.ReadTime(said);
            items.Add(new BodyController.DigItem(BodySprite.FindPicture(f.Id)!, hold + 0.2, () =>
            {
                LastFind = f;
                LastFindLine = said;
                if (said.Length > 0) _bubble.Say(said, hold, _body.FindLift);
                Face($"dig_{Finds.RarityOf(f).Id}");
                Changed?.Invoke();
            }, Finds.RarityOf(f).Colour, Finds.Excitement(f)));
        }
        var best = Finds.RarityOf(loot[^1]);
        var opening = Presents.Say("open", _rng.Randf, day);
        _bubble.Fade();
        var started = _body.Unwrap(new BodyController.DigPlan(0, closed, true, 0.9,
            Lock: special ? BodyController.DigLock.Opening : BodyController.DigLock.None,
            Excitement: special ? 4 : 1,
            Glow: special ? best.Colour : Finds.LevelColour,
            Loot: items,
            Opened: BodySprite.FindPicture($"present_{wrap}_open"),
            Opening: () =>
            {
                // the box flies open: all of it is hers now, and the day is used up
                foreach (var f in loot) Collection.Add(f.Id);
                log.Mark(today.Year, day);
                LastPresent = (day, loot);
                _unwrapping = false;
                if (opening.Length > 0) _bubble.Say(opening, 1.1, _body.FindLift);
                Face("dig_ponder");
                Changed?.Invoke();
            },
            Emptied: () =>
            {
                var left = PresentsOwed.Count;
                SayWithFace(left > 0 ? Presents.Say(left == 1 ? "next_one" : "next", _rng.Randf, day, left) : Presents.Say(special ? "special_done" : "done", _rng.Randf, day), "dig_keep");
            },
            Ended: _ => { _unwrapping = false; Changed?.Invoke(); }));
        if (!started) return false;
        _unwrapping = true;
        Changed?.Invoke();
        return true;
    }

    // ---- debug ----

    /// <summary>Debug: the presents go by December <paramref name="day"/> (0 = the real date). Nothing opened meanwhile is remembered.</summary>
    public string DebugPresentDay(int day)
    {
        _tugs = 0;
        if (day <= 0) (_pretendDay, _pretendLog) = (null, null);
        else
        {
            _pretendDay = new DateTime(PresentClock().Year, Presents.Month, Math.Clamp(day, 1, 31));
            _pretendLog = new PresentLog(null);
        }
        Changed?.Invoke();
        return PresentSummary();
    }

    /// <summary>Debug: pretend only the big box is waiting.</summary>
    public string DebugSpecialPresent()
    {
        DebugPresentDay(Presents.SpecialDay);
        for (var d = 1; d < Presents.SpecialDay; d++) _pretendLog!.Mark(_pretendDay!.Value.Year, d);
        Changed?.Invoke();
        return PresentSummary();
    }

    /// <summary>Debug: every present of this year is waiting again.</summary>
    public string DebugForgetPresents()
    {
        Log.Forget();
        _tugs = 0;
        Changed?.Invoke();
        return PresentSummary();
    }

    public string PresentSummary()
    {
        var owed = PresentsOwed;
        var when = _pretendDay is { } p ? $"pretending it is December {p.Day} (nothing is remembered)" : "by the real date";
        return owed.Count == 0 ? $"no present is waiting, {when}" : $"{owed.Count} waiting, the next is December {owed[0]}'s, {when}";
    }
}
