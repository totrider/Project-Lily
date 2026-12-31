using System;
using System.Linq;
using System.Text.RegularExpressions;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// A first look at what was bought: what she has never had before is taken out of her pouch some minutes after the shop has gone, one
/// thing at a time, and gets the words she would have had for it had she dug it up. The queue is the <see cref="Shop"/>'s (saved with
/// it), its numbers and openers are shop.json's "looks"; the move is the look at a kept thing (BodyController.Props.cs).
/// </summary>
public partial class Brain
{
    /// <summary>The last bought thing she looked over, and what she said.</summary>
    public Finds.Find? LastLook { get; private set; }
    public string LastLookLine { get; private set; } = "";

    /// <summary>Bought just now; <paramref name="known"/> = she had had one before. Joke and festival things have had their say at the counter.</summary>
    void Bought(Finds.Find find, bool known)
    {
        if (find.Joke || find.Gift || known && !Shop.Looks.ContainsKey(find.Id)) return;
        Shop.QueueLook(find.Id, Collection.Count(find.Id));
    }

    /// <summary>The visit is over: only the rarest few get a look, and the first one is some minutes off.</summary>
    void PlanLooks()
    {
        foreach (var id in LooksInTurn().Skip(Shop.Data.LooksMost).ToList()) Shop.DropLook(id);
        Shop.PlanLook(Shop.Data.LookFirst, _shopDice.Randf);
    }

    /// <summary>What waits for a look, the rarest first. A thing that is used up, or that she has had another of since (and has had her
    /// say about then), waits no longer.</summary>
    string[] LooksInTurn()
    {
        foreach (var (id, count) in Shop.Looks.ToList())
            if (Finds.ById(id) == null || Collection.Count(id) is var now && (now == 0 || now > count)) Shop.DropLook(id);
        return Shop.Looks.Keys.OrderByDescending(id => Finds.ById(id)!.Rarity).ToArray();
    }

    /// <summary>A pause in her roaming: is it time for the next one, and is the user there to see it?</summary>
    bool LookOnPause() =>
        Shop.Looks.Count > 0 && !Shop.Visiting && Shop.LookDue && (IdleFor?.Invoke() ?? 0) < Shop.Data.PresentSeconds
        && !_bubble.Showing && ShopCanShow && BeginLook(_body.ShowProp);

    bool BeginLook(Func<BodyController.PropPlan, bool> start)
    {
        if (_body.Asleep || _busy || LooksInTurn() is not { Length: > 0 } waiting) return false;
        var find = Finds.ById(waiting[0])!;
        if (BodySprite.FindPicture(find.Id) is not { } picture) { Shop.DropLook(find.Id); return false; }
        var line = FirstLookLine(find);
        var seconds = SpeechBubble.ReadTime(line);
        var started = start(new BodyController.PropPlan(picture, seconds,
            Shown: () =>
            {
                Shop.DropLook(find.Id);                                  // (picked up before this, it keeps its place)
                Shop.PlanLook(Shop.Data.LookEvery, _shopDice.Randf);
                LastLook = LastProp = find;
                LastLookLine = LastPropLine = line;
                _bubble.Say(line, seconds);
                Changed?.Invoke();
            },
            Ended: _ => Face(find.Junk ? "dig_keep" : $"dig_{Finds.RarityOf(find).Id}")));       // (she looks at it from the side: her face shows once she is back to the front)
        if (started) Shop.PlanLook((1, 1), _shopDice.Randf);             // cut short, she tries again in a minute
        return started;
    }

    /// <summary>What she says: one of its facts, or one of its own lines that does not have her digging it up; now and then with an opener.</summary>
    public string FirstLookLine(Finds.Find find)
    {
        if (find.Trivia.Length > 0) return Finds.FactLine(find, 0, _shopDice.Randf);
        var lines = BoughtLines(find);
        if (lines.Length == 0) return Finds.AdmireLine(find, 1, _shopDice.Randf);
        var line = lines[_shopDice.RandiRange(0, lines.Length - 1)];
        var openers = Shop.Data.LookOpeners;
        return openers.Length == 0 || _shopDice.Randf() >= Shop.Data.LookOpenerChance ? line
            : $"{openers[_shopDice.RandiRange(0, openers.Length - 1)].Replace("{name}", find.Name)} {line}";
    }

    /// <summary>Its own lines without those that only fit a thing out of the ground (shop.json, looks "not").</summary>
    public string[] BoughtLines(Finds.Find find) => find.Say.Where(l => !Shop.Data.LookNot.Any(w => Regex.IsMatch(l, $@"\b{Regex.Escape(w)}\b", RegexOptions.IgnoreCase))).ToArray();

    /// <summary>Debug: she looks over the next bought thing now, whatever the time.</summary>
    public string DebugLook()
    {
        if (LooksInTurn() is not { Length: > 0 } waiting) return "nothing bought is waiting for a look (only what she never had before does)";
        var said = "she is busy";
        BeginLook(plan => { said = _body.DebugShowProp(plan); return _body.Propping; });
        return $"{said}. In turn: {string.Join(", ", waiting.Select(id => Finds.ById(id)!.Name))}";
    }
}
