using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;
using Lily.Platform;

namespace Lily.Behavior;

/// <summary>
/// The hunting trap (assets/data/hunt.json; moves BodyController.Hunt.cs): which bait she puts out, which kind of shadow it draws,
/// what is under the crate and what she says. What is caught is promised (<see cref="Owed"/>) the moment the crate is down, so nothing
/// that comes in between costs her the meat. Needs no contract.
/// </summary>
public partial class Brain
{
    const string HuntScene = "hunt";
    bool _huntWired;
    double _huntHelpSaid = -1e9;

    public HuntData HuntData { get; set; } = HuntData.Load();
    /// <summary>What came to the trap last ("" = nothing yet), how it ended ("caught", "stolen", "boot") and with which bait.</summary>
    public (string Shadow, string End, string Bait) LastHunt { get; private set; } = ("", "", "");
    /// <summary>What was under the crate last: ingredient and find ids.</summary>
    public IReadOnlyList<string> LastLoot { get; private set; } = Array.Empty<string>();

    /// <summary>Gives her a stretch of ground to hunt on (after <see cref="StartCooking"/>).</summary>
    public void StartHunting(HuntWindow snare)
    {
        _huntWired = true;
        _body.UseSnare(snare);
        _body.HuntChance = HuntData.Chance;
        _body.HuntCooldown = HuntData.Cooldown;
        _body.HuntOnWander = () => !_busy && !_bubble.Showing && Collection.Count(HuntData.Trap) > 0 && BeginHunt(_body.Hunt);
        _sensor.ForegroundChanged += HuntForeground;
    }

    void ExitHunting()
    {
        if (!_huntWired) return;
        _huntWired = false;
        _body.HuntOnWander = null;
        _sensor.ForegroundChanged -= HuntForeground;
    }

    void HuntForeground(WindowId _) => _body.HuntForeground();

    string HuntLine(string moment) => HuntData.Lines.GetValueOrDefault(moment) is { Length: > 0 } lines ? lines[_rng.RandiRange(0, lines.Length - 1)] : "";

    /// <summary>What she can spare of her larder as bait, rather what there is most of; null = nothing.</summary>
    string? PickBait() => Weighted(HuntData.Bait.Values.SelectMany(b => b).Where(id => Pantry.Stock(id) >= HuntData.Spare && BodySprite.Part($"ingredient_{id}_00.png") != null).ToList(),
        id => Pantry.Stock(id));

    /// <summary>The kind of shadow this bait draws.</summary>
    public HuntData.Shadow? DrawnBy(string bait)
    {
        var kind = HuntData.KindOf(bait);
        return Weighted(HuntData.Shadows, s => s.Weight * s.Likes.GetValueOrDefault(kind, 1));
    }

    /// <summary>What is under the crate: things for the larder, or what a thief had on it.</summary>
    Owed.Prize RollLoot(HuntData.Shadow shadow)
    {
        var stock = new List<string>();
        foreach (var drop in shadow.Drops)
        {
            if (_rng.Randf() >= drop.Chance) continue;
            var id = drop.Of[_rng.RandiRange(0, drop.Of.Length - 1)];
            stock.AddRange(Enumerable.Repeat(id, _rng.RandiRange(drop.Count.Min, drop.Count.Max)));
        }
        var finds = new List<string>();
        if (shadow.Swag.Length > 0 && Finds.Pick(_rng.Randf, among: shadow.Swag, luck: 1.5) is { } swag) finds.Add(swag.Id);
        return new Owed.Prize(_rng.RandiRange(shadow.Copper.Min, shadow.Copper.Max), finds.ToArray(), stock.ToArray());
    }

    /// <param name="forced">Debug: this kind of shadow comes.</param>
    /// <param name="ending">Debug: "caught", "stolen" or "boot".</param>
    bool BeginHunt(Func<BodyController.HuntPlan, bool> start, string forced = "", string ending = "", string bait = "")
    {
        if (_body.Asleep || _busy) return false;
        if (bait.Length == 0) bait = PickBait() ?? "";
        if (bait.Length == 0 || BodySprite.Part($"ingredient_{bait}_00.png") is not { } baitPicture) return false;
        if ((HuntData.ById(forced) ?? DrawnBy(bait)) is not { } shadow) return false;
        var steps = new[] { 0, 1 }.Select(i => BodySprite.Part($"hunt_shadow_{shadow.Id}_{i:00}.png")).OfType<Texture2D>().ToList();
        if (steps.Count < 2) return false;
        if (ending.Length == 0) ending = _rng.Randf() < shadow.Steals ? "stolen" : Finds.ById("boot") != null && _rng.Randf() < HuntData.Boot ? "boot" : "caught";
        var end = ending switch { "stolen" => BodyController.HuntEnd.Stolen, "boot" => BodyController.HuntEnd.Boot, _ => BodyController.HuntEnd.Caught };
        var prize = end switch
        {
            BodyController.HuntEnd.Caught => RollLoot(shadow),
            BodyController.HuntEnd.Boot => new Owed.Prize(Finds: new[] { "boot" }),
            _ => new Owed.Prize(),
        };
        var helpers = 0;
        var baitName = CookingData.ById(bait)?.Name ?? bait;
        var shown = new List<(string Id, bool Find, int Count)>();

        void Say(string moment, string face = "", bool late = false)
        {
            var line = moment == "seen" ? shadow.Say[_rng.RandiRange(0, shadow.Say.Length - 1)] : HuntLine(moment);
            line = line.Replace("{bait}", baitName);
            // down behind her bush her bubble comes down with her
            var lift = _body.HiddenInBush ? -(int)_body.DuckedBy : 0;
            if (line.Length > 0) { if (late) SayAfter(line, 5, lift); else _bubble.Say(line, null, lift); }
            if (face.Length > 0) Face(face);
        }

        void Owe() => Owed.Promise(HuntScene, prize);

        IReadOnlyList<Texture2D> Loot()
        {
            shown.Clear();
            shown.AddRange(prize.Stock.GroupBy(x => x).Select(g => (g.Key, false, g.Count())));
            shown.AddRange(prize.Finds.GroupBy(x => x).Select(g => (g.Key, true, g.Count())));
            shown.RemoveAll(s => Picture(s.Id, s.Find) == null);
            return shown.Select(s => Picture(s.Id, s.Find)!).ToList();
        }
        static Texture2D? Picture(string id, bool find) => find ? BodySprite.FindPicture(id) : BodySprite.Part($"ingredient_{id}_00.png");

        double Show(int n)
        {
            var (id, find, count) = shown[n];
            string a, name;
            if (find) { var f = Finds.ById(id)!; (a, name) = ($"{f.A} {f.Name}".Trim(), f.Name); }
            else { var i = CookingData.ById(id)!; (a, name) = (i.A, i.Name); }
            var moment = end == BodyController.HuntEnd.Boot ? "boot" : find ? "swag" : "loot";
            var pool = HuntData.Lines.GetValueOrDefault(moment) ?? Array.Empty<string>();
            // (only a line that counts, for more than one)
            var fit = pool.Where(l => moment != "loot" || l.Contains("{n}") == count > 1).ToArray();
            if (fit.Length == 0) fit = pool;
            var things = id switch { "drumstick" => "drumsticks", "steak" => "steaks", "egg" => "eggs", _ => name };
            var many = id is "bacon" or "mince" ? "a lot of" : count switch { 2 => "two", 3 => "three", 4 => "four", _ => count.ToString() };
            var line = fit.Length == 0 ? "" : fit[_rng.RandiRange(0, fit.Length - 1)].Replace("{n}", many).Replace("{things}", things).Replace("{a}", a);
            if (line.Length > 0) _bubble.Say(line);
            Face(end == BodyController.HuntEnd.Boot ? "dig_junk" : "hunt_loot");
            LastHuntLine = line;
            return Math.Max(1.9, SpeechBubble.ReadTime(line) + 0.2);
        }

        return start(new BodyController.HuntPlan(baitPicture,
            new BodyController.HuntShadow(shadow.Id, steps, shadow.Speed, shadow.Stops, shadow.Pause, shadow.Hop, shadow.Step, shadow.Heavy, shadow.LooksBack, shadow.Sniff, shadow.Jolt),
            end, _rng.RandfRange((float)HuntData.Wait.Min, (float)HuntData.Wait.Max), _rng.RandfRange((float)shadow.Fight.Min, (float)shadow.Fight.Max),
            end == BodyController.HuntEnd.Caught && _rng.Randf() < shadow.Ride,
            Moment: moment =>
            {
                switch (moment)
                {
                    case "set": LastHunt = ("", "", bait); Say("set", "hunt_set"); break;
                    case "hide": Say("hide"); break;
                    case "wait": Say("wait", late: true); break;
                    case "seen": LastHunt = (shadow.Id, "", bait); Say("seen"); break;
                    case "sniff": if (_rng.Randf() < 0.5f) Say("sniff", late: true); break;
                    case "shut": Say("shut"); break;
                    case "sit": Say("sit", "hunt_sit", late: true); break;
                    case "ride": Say("ride", "hunt_ride"); break;
                    case "open": Say("open", "dig_ponder", late: true); break;
                    case "stolen": LastHunt = (shadow.Id, "stolen", bait); Say("stolen", "hunt_stolen"); break;
                    case "done":
                        if (end == BodyController.HuntEnd.Stolen) break;
                        var copper = Owed.For(HuntScene)?.Copper ?? 0;
                        HandOver(HuntScene);
                        if (end == BodyController.HuntEnd.Caught) Practise(Skills.Scavenging, "trap");
                        if (copper > 0) SayAfter(HuntLine("copper").Replace("{drack}", Drack.Words(copper)));
                        else if (helpers >= HuntData.HelpFor) SayAfter(HuntLine("helped"));
                        break;
                }
            },
            Taken: () => { Pantry.TakeStock(bait); Changed?.Invoke(); },
            Locked: () => { LastHunt = (shadow.Id, ending, bait); LastLoot = prize.Stock.Concat(prize.Finds).ToList(); Owe(); },
            Helped: n =>
            {
                helpers = n;
                if (n == HuntData.HelpFor && prize.Stock.Length > 0)
                {
                    prize = prize with { Stock = prize.Stock.Append(prize.Stock[0]).ToArray() };
                    LastLoot = prize.Stock.Concat(prize.Finds).ToList();
                    Owe();
                }
                if (Seconds() - _huntHelpSaid < 2.5) return;
                _huntHelpSaid = Seconds();
                Say("help");
            },
            Loot: Loot, Shown: Show,
            Ended: done => { if (!done) HuntCut(); }));
    }

    /// <summary>Her last words about what was under the crate.</summary>
    public string LastHuntLine { get; private set; } = "";

    /// <summary>She was called away from it: what was under the crate is hers all the same.</summary>
    void HuntCut()
    {
        if (HandOver(HuntScene) is not { Length: > 0 } what) return;
        LastOwed = what;
        SayAfter(HuntLine("late").Replace("{thing}", what), 12);
    }

    /// <summary>Debug: she sets her trap now (trap and bait given to her first if she lacks them).</summary>
    public string DebugHunt(string shadow = "", string ending = "")
    {
        if (!_huntWired) return "no hunting in this mode";
        if (_body.Asleep || _busy) return "she is busy";
        if (Collection.Count(HuntData.Trap) == 0) Collection.Add(HuntData.Trap);
        var kind = HuntData.ById(shadow)?.Likes.Keys.FirstOrDefault() ?? "seed";
        var bait = shadow.Length == 0 ? PickBait() ?? HuntData.Bait[kind][0] : HuntData.Bait[kind].OrderByDescending(Pantry.Stock).First();
        if (Pantry.Stock(bait) == 0) Pantry.AddStock(bait);
        var said = "she has no pictures for it";
        BeginHunt(plan => { said = _body.DebugHunt(plan with { Wait = 4 }); return true; }, shadow, ending, bait);
        return said;
    }

    /// <summary>Debug: as a click on the crate.</summary>
    public string DebugHoldCrate() => _body.HoldCrate() ? "held" : "there is nothing jumping about under a crate";

    public string HuntSummary() =>
        $"trap: {(Collection.Count(HuntData.Trap) > 0 ? "yes" : "no (she forges it from two sticks, twine and two bent nails)")}; bait she would use: {PickBait() ?? "none"}; last: "
        + (LastHunt.Bait.Length == 0 ? "never" : $"{(LastHunt.Shadow.Length > 0 ? LastHunt.Shadow : "nothing yet")} {LastHunt.End} with {LastHunt.Bait}: {string.Join(", ", LastLoot)}")
        + "; meat: " + string.Join(", ", HuntData.Shadows.SelectMany(s => s.Drops).SelectMany(x => x.Of).Distinct().Select(id => $"{id} {Pantry.Stock(id)}"));
}
