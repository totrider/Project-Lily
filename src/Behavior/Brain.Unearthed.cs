using System.Collections.Generic;
using System.Linq;

namespace Lily.Behavior;

/// <summary>
/// What her pickaxe has brought up is hers from that moment (if she means to keep it), however the dig ends: it is promised
/// (<see cref="Owed"/>) as it leaves the ground, claimed as she holds it up, and what is left is handed over when she is called away.
/// </summary>
public partial class Brain
{
    const string DigScene = "dig";

    void Unearth(IEnumerable<Finds.Find> hers)
    {
        HandOverLate(DigScene);
        var ids = hers.Select(f => f.Id).ToArray();
        if (ids.Length > 0) Owed.Promise(DigScene, new Owed.Prize(Finds: ids));
    }

    /// <summary>This one goes into her collection now. (No longer promised: she has it already.)</summary>
    void Claim(Finds.Find find)
    {
        if (Owed.For(DigScene) is not { } prize || !prize.Finds.Contains(find.Id)) return;
        var left = prize.Finds.ToList();
        left.Remove(find.Id);
        Collection.Add(find.Id);
        if (left.Count > 0) Owed.Promise(DigScene, new Owed.Prize(Finds: left.ToArray()));
        else Owed.Settle(DigScene);
    }

    /// <summary>The dig is over before she got round to these: they count, and what she keeps is hers.</summary>
    void DigCut(IEnumerable<Finds.Find> unseen, bool xp = true)
    {
        foreach (var find in unseen)
        {
            if (xp) GainXp(Finds.XpOf(find, Collection.Count(find.Id) == 0 && Owed.For(DigScene)?.Finds.Contains(find.Id) == true, DigLevel));
            EarnFind(find);
        }
        HandOverLate(DigScene);
    }
}
