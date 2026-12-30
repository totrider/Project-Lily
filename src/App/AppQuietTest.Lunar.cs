using System;
using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;

namespace Lily.App;

public partial class AppQuietTest
{
    /// <summary>Chinese New Year: the days and the year's animal, her lines, the red and gold popper, and the fortune cookies.</summary>
    async Task TestLunar()
    {
        foreach (var (year, first, animal) in new[] { (2026, "02-17", "horse"), (2027, "02-06", "goat"), (2028, "01-26", "monkey"), (2033, "01-31", "ox"), (2036, "01-28", "dragon") })
        {
            var day = LunarYear.NewYear(year)!.Value;
            Check(day.ToString("MM-dd") == first && LunarYear.Animal(day) == animal && LunarYear.Animal(new DateTime(year, 12, 31)) == animal, $"lunar: {year} begins on {day:MM-dd}, {LunarYear.Animal(day)}");
        }
        var goat = new DateTime(2027, 2, 6);
        Check(LunarYear.Animal(goat.AddDays(-2)) == "horse" && LunarYear.Animal(goat.AddDays(-1)) == "goat" && LunarYear.Day(goat.AddDays(14)) == 14, "lunar: January is still the old animal's, the eve the new one's");
        Check(LunarYear.YearsUntil("dragon", goat) == 9 && LunarYear.NextOf("dragon", goat) == new DateTime(2036, 1, 28) && LunarYear.NextOf("goat", goat) == goat, "lunar: how long until a dragon's year");
        Check(LunarYear.Animal(new DateTime(2150, 7, 1)).Length > 0 && !LunarYear.Within(new DateTime(2150, 2, 5), -1, 14), "lunar: past the calendar's end there is an animal and no festival");

        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        _body.AbortWalk();
        _win.Position = new Vector2I(600, GroundY);
        _body.StartOnGround();
        await Delay(0.2);
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://lunar_selftest_contract.json");
        state.Signed = true;
        state.SignedAt = "2025-06-10T12:00:00";
        state.Choices["mischief"] = "cheeky";
        var today = new DateTime(2027, 1, 20, 14, 0, 0);
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0, Now = () => today, Refs = References.Load() };
        AddChild(brain);
        bubble.Fill = brain.FillYear;
        brain.StartSeasons(null);
        brain.StartOutfits(Outfits.Load(), null);
        brain.StartLunar();
        var popper = new PopperWindow { Speed = 3 };
        AddChild(popper);
        popper.Open(Screen.Position);
        brain.StartParty(popper);

        // the days
        Check(!brain.LunarFestival && !brain.Partying && brain.FortunesNow.SequenceEqual(brain.FoodData.Fortunes), "lunar: an ordinary day before it");
        bool Party(int day) { today = goat.AddDays(day).AddHours(14); return brain.Partying; }
        Check(!Party(-2) && Party(-1) && Party(0) && Party(2) && !Party(3) && !Party(13) && Party(14) && !Party(15), "lunar: a party from the eve to day 3 and at the Lantern Festival");
        Party(8);
        Check(brain.LunarFestival && brain.Refs.InSeason(Brain.LunarSeason, today) && !brain.Refs.InSeason("lunar_days", today), "lunar: in between it is still the festival");
        brain.SetEventOn("lunar_new_year", false);
        Party(0);
        Check(!brain.LunarFestival && !brain.Partying, "lunar: its switch on the settings sheet takes it away");
        brain.SetEventOn("lunar_new_year", true);

        // the lines
        var refs = brain.Refs;
        Check(refs.Entries.All(e => e.Animal.All(a => LunarYear.Animals.Contains(a.TrimStart('!')))) && LunarYear.Animals.All(a => refs.Entries.Any(e => e.Season.Length == 0 && e.Animal.SequenceEqual(new[] { a }))),
            "lunar: every animal's year has lines of its own");
        var heard = Enumerable.Range(0, 400).Select(_ => brain.PickForTest("idle")!).ToList();
        var festive = heard.Count(e => e.Season.StartsWith("lunar"));
        Check(festive > 100 && festive < 390 && heard.All(e => e.FitsAnimal("goat")), $"lunar: the festival's lines come often, not only, and none of another animal's ({festive} of 400)");
        Check(brain.FillYear("year of the {animal}, {dragon_years} to go") == "year of the goat, 9 years to go", "lunar: a line knows whose year it is");
        today = new DateTime(2035, 2, 9);
        Check(brain.FillYear("{animal}: {dragon_years}") == "rabbit: 1 year", "lunar: one year is not 'years'");
        today = new DateTime(2036, 1, 28, 14, 0, 0);
        var dragons = refs.Entries.Where(e => e.Season.StartsWith("lunar") && e.Animal.Length > 0 && e.FitsAnimal("dragon")).ToList();
        Check(dragons.Count > 0 && dragons.All(e => e.Gag.Length == 0) && refs.Gags.Contains("wrong_year"), "lunar: in a dragon's year she stops complaining and gloats");

        // the popper and the cookie
        Party(0);
        var speed = _body.PropSpeed;
        _body.PropSpeed = 3;
        await WaitUntil(() => _body.CanAct && _sprite.Current == "idle", 15);
        bubble.Fade();
        brain.PartyTime();
        await WaitUntil(() => brain.PoppersPulled == 1, 20);
        Check(brain.PoppersPulled == 1 && brain.CookiesOffered == 0 && popper.Colours.Count == 3, $"lunar: the first thing is a popper, in the festival's colours ({brain.LastPartyLine})");
        await WaitUntil(() => !_body.Propping && !popper.Active && !bubble.Showing, 30);
        Party(5);
        await WaitUntil(() => _body.CanAct && _sprite.Current == "idle", 15);
        brain.PartyTime();
        await WaitUntil(() => brain.CookiesOffered == 1, 20);
        Check(brain.CookiesOffered == 1 && brain.PoppersPulled == 1 && brain.FortunesNow.Contains(brain.LastOffered) && brain.PartyWaitMinutes >= 30, $"lunar: between the party days she opens a cookie for the user ({brain.LastOffered})");
        await WaitUntil(() => bubble.Text.StartsWith('"'), 20);
        Check(bubble.Text.StartsWith('"') && _body.Propping, $"lunar: she reads it out while she still holds it up ({bubble.Text})");
        await WaitUntil(() => !_body.Propping, 20);
        _body.PropSpeed = speed;
        var goats = brain.FortunesNow;
        today = LunarYear.NewYear(2028)!.Value;
        Check(goats.Length >= 12 && !goats.SequenceEqual(brain.FortunesNow) && LunarYear.Animals.All(a => { today = LunarYear.NextOf(a, goat)!.Value; return brain.FortunesNow.Any(f => f.Contains($"year of the {a}")); }),
            "lunar: the fortunes know the year's animal");

        // pretending (debug)
        today = new DateTime(2027, 3, 1, 14, 0, 0);
        brain.DebugLunarDay(0);
        Check(brain.Now().Date == new DateTime(2028, 1, 26) && brain.Now().Hour == 14 && brain.LunarFestival && brain.Partying && brain.YearAnimal == "monkey", $"lunar: pretending goes to the next one ({brain.LunarSummary()})");
        brain.DebugAnimalYear("dragon");
        Check(brain.Now().Date == new DateTime(2036, 1, 28) && brain.YearAnimal == "dragon", "lunar: and to any animal's year");
        brain.DebugDate(null);
        Check(brain.Now() == today && !brain.LunarFestival, "lunar: and back to today");

        bubble.Fade();
        bubble.Fill = null;
        await WaitUntil(() => _body.CanAct && _sprite.Current == "idle", 15);
        popper.QueueFree();
        brain.QueueFree();
        bubble.QueueFree();
        await Delay(0.2);
    }
}
