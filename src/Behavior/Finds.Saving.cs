using System;
using System.Collections.Generic;
using System.Linq;

namespace Lily.Behavior;

/// <summary>
/// Saving up: what the user marked, worked out down to the things she can dig up. A recipe that takes another weapon she does
/// not have becomes that weapon's recipe as well, however deep it goes. The list speaks for her things (the cube and other
/// forging leave them alone), says what she forges first, and what her finds lean toward (finds.json 'saving').
/// </summary>
public sealed partial class Finds
{
    /// <summary>
    /// One thing she is saving for. Takes = everything that still goes into it, the weapons and what those are made of
    /// included; First = the weapons she has to make before it, in the order they can be made.
    /// </summary>
    public sealed record Goal(string Id, string Name, IReadOnlyDictionary<string, int> Takes, IReadOnlyList<Find> First);

    /// <summary>Chance that a find turns into one of its own rarity that a goal still lacks.</summary>
    public double SavingChance { get; set; }
    /// <summary>Chance that a finished dive in a dumpster also brings up something a goal still lacks.</summary>
    public double SavingDiveChance { get; set; }
    string[] _savingDive = Array.Empty<string>();
    public string SavingDiveLine(Find find, Func<float> roll) => OneOf(_savingDive, roll).Replace("{name}", find.Name).Replace("{a}", find.A);

    (Collection Has, int Version, IReadOnlyList<Cosmetic> Cosmetics) _goalsFor;
    IReadOnlyList<Goal> _goals = Array.Empty<Goal>();

    /// <summary>Everything she is saving for and does not have yet. Worked out again only when her collection has changed.</summary>
    public IReadOnlyList<Goal> Goals(Collection has)
    {
        var now = (has, has.Version, Cosmetics);
        if (_goalsFor != now)
        {
            _goals = WorkOutGoals(has);
            _goalsFor = now;
        }
        return _goals;
    }

    List<Goal> WorkOutGoals(Collection has)
    {
        var open = new List<(string Id, string Name, IReadOnlyDictionary<string, int> Recipe)>();
        foreach (var id in has.Saved.OrderBy(x => x, StringComparer.Ordinal))
            if (ById(id) is { Recipe: { } forged } find) { if (has.Count(id) == 0) open.Add((id, find.Name, forged)); }
            else if (CosmeticById(id) is { Recipe: { } crafted } item && !has.HasPerk(id)
                && !(item.Twin.Length > 0 && has.IsSaved(item.Twin) && string.CompareOrdinal(item.Twin, id) < 0)) open.Add((id, item.Name, crafted));
        // a weapon can go into one thing only: one she has, or one that is a goal itself, is handed out once
        var spare = new Dictionary<string, int>();
        var coming = open.Select(g => g.Id).ToHashSet();
        var goals = new List<Goal>();
        foreach (var (id, name, recipe) in open)
        {
            var takes = new Dictionary<string, int>();
            var first = new List<Find>();
            var path = new HashSet<string> { id };
            void Add(IReadOnlyDictionary<string, int> parts)
            {
                foreach (var (part, n) in parts)
                {
                    takes[part] = takes.GetValueOrDefault(part) + n;
                    if (ById(part) is not { Made: true, Recipe: { } deeper } weapon) continue;
                    spare.TryAdd(part, has.Count(part));
                    for (var i = 0; i < n; i++)
                    {
                        if (spare[part] > 0) { spare[part]--; continue; }
                        if (coming.Remove(part) || !path.Add(part)) continue;       // (its own goal, or a recipe that goes round in a circle)
                        Add(deeper);
                        path.Remove(part);
                        first.Add(weapon);
                    }
                }
            }
            Add(recipe);
            goals.Add(new Goal(id, name, takes, first));
        }
        return goals;
    }

    /// <summary>Is it something she is saving for, or a weapon that goes into one?</summary>
    public bool OnTheList(string id, Collection has) => has.IsSaved(id) || GoalOf(id, has) != null;

    /// <summary>The goal this weapon has to be made for first; null if none.</summary>
    public Goal? GoalOf(string id, Collection has) => Goals(has).FirstOrDefault(g => g.First.Any(f => f.Id == id));

    /// <summary>How many of a find are spoken for by the things she is saving for, and by what has to be made for them first.</summary>
    public int Reserved(string id, Collection has) => Goals(has).Sum(g => g.Takes.GetValueOrDefault(id));

    /// <summary>The things to be found that a goal still lacks (she keeps one of each back, unless it is for a tool that may take the last); not the weapons it takes.</summary>
    public List<(Find Thing, int More)> StillToFind(Goal goal, Collection has) => goal.Takes
        .Select(t => (Thing: ById(t.Key), More: t.Value + (TakesLast(goal.Id) ? 0 : 1) - has.Count(t.Key)))
        .Where(t => t.Thing is { Made: false } && t.More > 0).Select(t => (t.Thing!, t.More)).ToList();

    /// <summary>
    /// Something of this rarity that she still lacks for one of her goals (not what only falls from the sky): a goal at random, then a thing at random, so a long
    /// list does not thin it out. <paramref name="batch"/> = what comes up together with it and is not in her collection yet.
    /// </summary>
    public Find? Wanted(int rarity, Collection has, Func<float> roll, IReadOnlyCollection<string>? among = null, IReadOnlyCollection<Find>? batch = null)
    {
        var lists = Goals(has).Select(g => StillToFind(g, has)
            .Where(m => m.Thing.Rarity == rarity && !m.Thing.Sky && (among == null || among.Contains(m.Thing.Category))
                && m.More > (batch?.Count(b => b.Id == m.Thing.Id) ?? 0))
            .Select(m => m.Thing).ToList()).Where(l => l.Count > 0).ToList();
        if (lists.Count == 0) return null;
        var list = lists[Math.Min(lists.Count - 1, (int)(roll() * lists.Count))];
        return list[Math.Min(list.Count - 1, (int)(roll() * list.Count))];
    }

    /// <summary>A find as it came up, or now and then (<see cref="SavingChance"/>) one of the same rarity that she is saving for.</summary>
    public Find? Toward(Find? found, Collection has, Func<float> roll, IReadOnlyCollection<string>? among = null, IReadOnlyCollection<Find>? batch = null) =>
        found == null || has.Saved.Count == 0 || roll() >= SavingChance ? found : Wanted(found.Rarity, has, roll, among, batch) ?? found;
}
