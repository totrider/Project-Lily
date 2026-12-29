using System;
using System.Collections.Generic;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

// What she says and how she looks when a nap ends: grumpy when she is disturbed (picked up asleep, the ground going from
// under her), drowsy when she wakes by herself. Lines: remarks.json "nap_say" (woken / woken_angelic / wake); a reference
// for the moments "nap_woken" and "nap_wake" may take a line's place (a dragon woken on its hoard...). Faces: faces.json
// "nap_woken" and "nap_wake". The faces need no contract; the lines need a signed one, as all her talk does.
public partial class Brain
{
    /// <summary>Chance that being disturbed in her sleep gets a line, and that waking by herself does.</summary>
    public double NapWokenChance { get; set; } = 0.85;
    public double NapWakeChance { get; set; } = 0.5;

    /// <summary>Chance that the line is a reference instead of one of her own (higher than elsewhere: the user's wish).</summary>
    public double NapReferenceChance { get; set; } = 0.4;

    /// <summary>Seconds after she starts to get up before she yawns and speaks (getting up takes about 0.7 s).</summary>
    public double NapWakeDelay { get; set; } = 1.0;

    /// <summary>"nap_woken" or "nap_wake": how her last nap ended ("" = none yet). For the debug window and the self-test.</summary>
    public string LastNapMoment { get; private set; } = "";

    bool _napGrabbed;

    /// <summary>The plushie she takes to bed: one of those she owns, any of them; null while she has none.</summary>
    string? PickNapPlush(IReadOnlyCollection<string> pictured)
    {
        var mine = new List<string>();
        foreach (var id in pictured)
            if (Collection.Count(id) > 0) mine.Add(id);
        return mine.Count > 0 ? mine[_rng.RandiRange(0, mine.Count - 1)] : null;
    }

    /// <summary>Called first thing when she is picked up. True = she was asleep: the grab's own face and protest give way to the woken ones.</summary>
    bool GrabbedAsleep()
    {
        if (!_body.NapAsleep) return false;
        _napGrabbed = true;
        Disturbed(GrabSayDelay);
        return true;
    }

    void OnNapEnded(bool cutShort)
    {
        if (cutShort)
        {
            if (_napGrabbed) { _napGrabbed = false; return; }      // the grab has said it already
            Disturbed(0.5);                                         // the ground went, she fell out of bed
            return;
        }
        LastNapMoment = "nap_wake";
        GetTree().CreateTimer(NapWakeDelay * (Pace > 0 ? Pace : 1)).Timeout += () =>
        {
            if (_body.Napping || _body.Listening || _body.Asleep || _body.State == BodyController.BodyState.Carried) return;
            Face("nap_wake");
            if (Active != null && _rng.Randf() < NapWakeChance) NapSay("wake", "nap_wake");
        };
    }

    void Disturbed(double delay)
    {
        LastNapMoment = "nap_woken";
        Face("nap_woken");
        if (Active == null || _rng.Randf() >= NapWokenChance) return;
        GetTree().CreateTimer(delay * (Pace > 0 ? Pace : 1)).Timeout += () => NapSay(Mischief == "angelic" ? "woken_angelic" : "woken", "nap_woken");
    }

    void NapSay(string group, string moment)
    {
        if (SayReference(moment, NapReferenceChance, seconds: 2.8)) return;
        Say(NapLines(group), seconds: 2.8);
    }

    IReadOnlyList<string> NapLines(string group) => _remarks.NapSay.GetValueOrDefault(group) ?? Array.Empty<string>();
}
