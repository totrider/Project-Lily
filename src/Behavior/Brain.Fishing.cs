using System;
using System.Collections.Generic;
using System.Linq;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// Fishing (assets/data/fishing.json): with the rod she forged she now and then fishes into a little pond
/// (BodyController.Fish.cs). The user may click when the float goes under. Fish are counted in her pantry, and the kinds she keeps go
/// into the larder; now and then it is junk. Needs no contract.
/// </summary>
public partial class Brain
{
    /// <summary>The chance of a reference about the very fish she landed (few fish have one, and those are rare enough).</summary>
    const double FishNodChance = 0.6;
    /// <summary>The chance of a reference when one gets away (two running gags live there).</summary>
    const double SlipNodChance = 0.5;
    bool _fishWired;

    public FishingData FishingData { get; set; } = FishingData.Load();
    /// <summary>What came of the last bite: a fish id, a junk find's id, or "slipped"; "" before any.</summary>
    public string LastCatch { get; private set; } = "";
    /// <summary>The find the last released fish left as thanks; "" if none.</summary>
    public string LastGift { get; private set; } = "";

    /// <summary>What a released fish leaves behind: added to her finds now, shown and remarked on when it comes up.</summary>
    Finds.Find? Thanks(FishingData.Gift gift)
    {
        var least = Math.Max(0, Finds.Rarities.ToList().FindIndex(r => r.Id == gift.AtLeast));
        var rarity = Math.Max(least, Finds.RollRarity(_rng.Randf, gift.Luck));
        var found = Finds.Toward(Finds.Pick(_rng.Randf, rarity: rarity, among: gift.From), Collection, _rng.Randf, gift.From);
        if (found == null || BodySprite.FindPicture(found.Id) == null) return null;
        Collection.Add(found.Id);
        return found;
    }

    /// <summary>Gives her a pond to fish in (after <see cref="StartFood"/>).</summary>
    public void StartFishing(FishingWindow water)
    {
        _fishWired = true;
        _body.UseWater(water);
        _body.FishChance = FishingData.Chance;
        _body.FishCooldown = FishingData.Cooldown;
        _body.FishOnWander = () => !_busy && !_bubble.Showing && Collection.Count(FishingData.Rod) > 0 && BeginFish(_body.Fish);
    }

    void ExitFishing()
    {
        if (!_fishWired) return;
        _fishWired = false;
        _body.FishOnWander = null;
    }

    string FishLine(string[]? lines, string fish = "") =>
        lines is not { Length: > 0 } ? "" : lines[_rng.RandiRange(0, lines.Length - 1)].Replace("{fish}", fish);
    string FishLine(string moment, string fish = "") => FishLine(FishingData.Lines.GetValueOrDefault(moment), fish);

    /// <summary>The water of the go going on (or the last one).</summary>
    public string LastWater { get; private set; } = "";

    string RollWater()
    {
        if (FishingData.Waters.Count == 0) return "";
        var roll = _rng.Randf() * FishingData.Waters.Sum(w => w.Weight);
        return (FishingData.Waters.FirstOrDefault(w => (roll -= w.Weight) <= 0) ?? FishingData.Waters[^1]).Id;
    }

    /// <summary>One of the fish of a water, by the finds' rarity shares; <paramref name="luck"/> multiplies those above common.</summary>
    FishingData.Fish? RollFish(double luck)
    {
        var shares = Finds.Rarities.Select((r, i) => (r.Id, Share: r.Chance * (i == 0 ? 1 : luck)))
            .Where(r => FishingData.Kinds.Any(f => f.Water == LastWater && f.Rarity == r.Id)).ToList();
        if (shares.Count == 0) return null;
        var roll = _rng.Randf() * shares.Sum(s => s.Share);
        var rarity = shares.FirstOrDefault(s => (roll -= s.Share) <= 0).Id ?? shares[^1].Id;
        var there = FishingData.Kinds.Where(f => f.Water == LastWater && f.Rarity == rarity).ToList();
        return there[_rng.RandiRange(0, there.Count - 1)];
    }

    /// <summary>The float went under and she yanked. <paramref name="forced"/>: a fish or junk find the debug window asks for.</summary>
    BodyController.FishCatch Reel(bool helped, string forced)
    {
        void Say(string line, string face = "")
        {
            if (line.Length > 0) _bubble.Say(line);
            if (face.Length > 0) Face(face);
        }

        var (luck, slip) = (FishLuck(helped), FishSlip);
        if (forced.Length == 0) Spend("bite");
        var junk = FishingData.JunkFinds.Contains(forced) ? forced : "";
        if (forced == "slipped" || forced.Length == 0 && !helped && _rng.Randf() < slip)
        {
            LastCatch = "slipped";
            var lost = MomentLine("fish_slip", SlipNodChance) ?? FishLine("slipped");
            return new BodyController.FishCatch(null, false, 0, Fight: _rng.RandfRange(0.8f, 1.5f), Landed: () => Say(lost, "dig_toss"));
        }
        if (junk.Length == 0 && ChestCatch(luck, forced) is { } chest) return chest;
        if (forced.Length == 0 && junk.Length == 0 && FishingData.JunkFinds.Length > 0 && _rng.Randf() < FishingData.Junk)
            junk = FishingData.JunkFinds[_rng.RandiRange(0, FishingData.JunkFinds.Length - 1)];
        if (junk.Length > 0 && Finds.ById(junk) is { } thing)
        {
            LastCatch = junk;
            Collection.Add(junk);
            var about = FishLine("junk", thing.Name);
            Changed?.Invoke();
            return new BodyController.FishCatch(BodySprite.FindPicture(junk), false, Math.Max(1.8, SpeechBubble.ReadTime(about) + 0.2), true, Landed: () => Say(about, "dig_junk"));
        }
        if (OtherCatch(luck, forced) is { } other) return other;
        var fish = FishingData.ById(forced) ?? RollFish(luck);
        if (fish == null) return new BodyController.FishCatch(null, false, 0);
        LastCatch = fish.Id;
        LastGift = "";
        Pantry.Catch(fish.Id, fish.Meat, fish.Water);
        var excitement = Finds.Rarities.FirstOrDefault(r => r.Id == fish.Rarity)?.Excitement ?? 0;
        var words = FishLine(fish.Say);
        if (helped && excitement == 0 && _rng.Randf() < 0.5f) words = FishLine("helped");
        else if (forced.Length == 0 && MomentLine("fish_" + fish.Id, FishNodChance) is { } own) words = own;          // this very fish has a nod of its own
        else if (forced.Length == 0 && fish.Meat >= 2) words = MomentLine("fish_big") ?? words;         // a big one, or an ordinary one: now and then a nod
        else if (forced.Length == 0 && excitement == 0) words = MomentLine("fish_catch") ?? words;
        var thanks = fish.Meat == 0 && fish.Thanks != null ? Thanks(fish.Thanks) : null;
        LastGift = thanks?.Id ?? "";
        Changed?.Invoke();
        return new BodyController.FishCatch(BodySprite.Part($"fish_{fish.Id}_00.png"), fish.Meat == 0,
            Math.Max(2.0 + excitement * 0.6, SpeechBubble.ReadTime(words) + 0.2),      // she holds it up until her words about it are read
            fish.Upright,
            thanks == null ? null : BodySprite.FindPicture(thanks.Id),
            thanks == null ? null : () => Say(((forced.Length == 0 ? MomentLine("fish_gift") : null) ?? FishLine("gift")).Replace("{a}", $"{thanks.A} {thanks.Name}".Trim()), "dig_rare"),
            Fight: 0.9 + excitement * 0.35 + fish.Meat * 0.12,              // the rarer and the bigger, the harder it pulls
            Landed: () =>
            {
                Practise(Skills.Fishing, "fish", rarity: fish.Rarity);
                Say(words, excitement >= 2 ? "dig_rare" : "dig_keep");
            });
    }

    /// <summary>
    /// Not a fish but something else that lies in this water: an old bone or fossil for her collection, or an ingredient for the
    /// larder. Null = a fish it is.
    /// </summary>
    BodyController.FishCatch? OtherCatch(double luck, string forced)
    {
        if (FishingData.Waters.FirstOrDefault(w => w.Id == LastWater) is not { } water) return null;
        bool Bites(FishingData.Drop? drop) => drop is { Of.Length: > 0 }
            && (drop.Of.Contains(forced) || (forced.Length == 0 && _rng.Randf() < drop.Chance));

        BodyController.FishCatch Up(string id, Godot.Texture2D? picture, string line, string face, string rarity)
        {
            LastCatch = id;
            LastGift = "";
            LastDropLine = line;
            Changed?.Invoke();
            return new BodyController.FishCatch(picture, false, Math.Max(2.2, SpeechBubble.ReadTime(line) + 0.2), true, Landed: () =>
            {
                Practise(Skills.Fishing, "fish", rarity: rarity);
                if (line.Length > 0) _bubble.Say(line);
                Face(face);
            });
        }

        if (Bites(water.Finds) && RollDrop(water.Finds!.Of, luck, forced) is { } find)
        {
            Collection.Add(find.Id);
            var tier = Finds.Rarities[find.Rarity];
            var line = ((forced.Length == 0 ? MomentLine("fish_" + find.Id, FishNodChance) ?? MomentLine("fish_fossil", FishNodChance) : null) ?? FishLine("fossil")).Replace("{a}", $"{find.A} {find.Name}".Trim());
            return Up(find.Id, BodySprite.FindPicture(find.Id), line, tier.Excitement >= 2 ? "dig_rare" : "dig_keep", tier.Id);
        }
        if (Bites(water.Larder))
        {
            var id = water.Larder!.Of.Contains(forced) ? forced : water.Larder.Of[_rng.RandiRange(0, water.Larder.Of.Length - 1)];
            Pantry.AddStock(id);
            return Up(id, BodySprite.Part($"ingredient_{id}_00.png"),
                (forced.Length == 0 ? MomentLine("fish_" + id, FishNodChance) : null) ?? FishLine("larder_" + id), "dig_keep", "common");
        }
        return null;
    }

    /// <summary>What she said about the last thing on the hook that was no fish.</summary>
    public string LastDropLine { get; private set; } = "";

    /// <summary>One of these finds by the rarity shares, as for the fish.</summary>
    Finds.Find? RollDrop(string[] of, double luck, string forced)
    {
        if (of.Contains(forced)) return Finds.ById(forced);
        var there = of.Select(Finds.ById).OfType<Finds.Find>().ToList();
        var shares = Finds.Rarities.Select((r, i) => (r.Id, Share: r.Chance * (i == 0 ? 1 : luck))).Where(r => there.Any(f => Finds.Rarities[f.Rarity].Id == r.Id)).ToList();
        if (shares.Count == 0) return null;
        var roll = _rng.Randf() * shares.Sum(s => s.Share);
        var rarity = shares.FirstOrDefault(s => (roll -= s.Share) <= 0).Id ?? shares[^1].Id;
        var kinds = there.Where(f => Finds.Rarities[f.Rarity].Id == rarity).ToList();
        return kinds[_rng.RandiRange(0, kinds.Count - 1)];
    }

    bool BeginFish(Func<BodyController.FishPlan, bool> start, string forced = "", int casts = 0)
    {
        if (_body.Asleep || _busy) return false;
        if (casts <= 0) casts = _rng.RandiRange(FishingData.Casts.Min, FishingData.Casts.Max);
        void Say(string moment, double seconds)
        {
            if (FishLine(moment) is { Length: > 0 } line) _bubble.Say(line, seconds);
        }
        // where the pond is from: a fish asked for brings its own water, a water may be asked for by name
        LastWater = FishingData.ById(forced)?.Water ?? FishingData.Waters.FirstOrDefault(w => w.Id == forced || w.Drops(forced))?.Id ?? RollWater();
        var water = FishingData.Waters.FirstOrDefault(w => w.Id == LastWater);
        return start(new BodyController.FishPlan(LastWater, casts,
            () => _rng.RandfRange((float)FishingData.Wait.Min, (float)FishingData.Wait.Max), FishingData.Window,
            helped => Reel(helped, forced),
            Started: () =>
            {
                if (forced.Length == 0 && (MomentLine("fish_" + LastWater) ?? MomentLine("fish_start")) is { } nod) _bubble.Say(nod, 2.5);
                else if (FishLine(water?.Say) is { Length: > 0 } line) _bubble.Say(line, 2.5);
                else Say("start", 2.0);
            },
            Cast: () => { if (!_bubble.Showing) Say("cast", 0.9); },
            Bite: () => { if (!_bubble.Showing) Say("bite", FishingData.Window); },
            Ended: done => { if (done && !LastCatch.StartsWith("seachest_")) SayAfter(FishLine("done")); }, Splash: water?.Splash));
    }

    /// <summary>What she has caught; for the debug window.</summary>
    public string FishingSummary()
    {
        var caught = string.Join(", ", FishingData.Kinds.Select(f => $"{f.Name} {Pantry.Caught(f.Id)}"));
        var rod = Collection.Count(FishingData.Rod) > 0;
        return $"{caught}; fillets: {string.Join(", ", FishingData.Waters.Select(w => $"{Pantry.Stock(FishingData.Fillet(w.Id))} {w.Name}"))}; rod: {(rod ? "yes" : "no (she forges it from a stick, twine and a bent nail)")}";
    }

    /// <summary>Debug: she fishes now (one cast; the rod is given to her first if she lacks it). <paramref name="forced"/> = what bites.</summary>
    public string DebugFish(string forced = "")
    {
        if (!_fishWired) return "no fishing in this mode";
        if (_body.Asleep || _busy) return "she is busy";
        if (Collection.Count(FishingData.Rod) == 0) Collection.Add(FishingData.Rod);
        var said = "she cannot fish right now";
        BeginFish(plan => { said = _body.DebugFish(plan with { Wait = () => 2.0 }); return true; }, forced, 1);
        return said;
    }

    /// <summary>Debug: help with the bite, as a click on the pond does.</summary>
    public string DebugHelpFish() => _body.HelpFish() ? "helped" : "nothing is biting";
}
