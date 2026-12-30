using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;

namespace Lily.App;

public partial class AppQuietTest
{
    /// <summary>The red envelope: first thing on the day, once a year, with a letter, coins and the year's plushie.</summary>
    async Task TestEnvelope(Brain brain, SpeechBubble bubble, DateTime goat, Action<DateTime> setDay)
    {
        const string file = "user://envelope_selftest.cfg", havePath = "user://envelope_selftest_have.json", pursePath = "user://envelope_selftest_purse.json";
        foreach (var f in new[] { file, havePath, pursePath }) if (FileAccess.FileExists(f)) DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(f));
        var idle = 0.0;
        var have = new Collection(havePath);
        brain.Collection = have;
        brain.Drack = new Drack(pursePath);
        brain.IdleFor = () => idle;
        var finds = brain.Finds;
        var plushies = LunarYear.Animals.Select(a => finds.ById(Brain.YearPlush(a))).ToList();
        Check(plushies.All(f => f is { Category: "plush", Gift: true, Say.Length: > 1 } && BodySprite.FindPicture(f.Id) != null && _sprite.NapPlushies.Contains(f.Id)), "envelope: every animal has a plushie, a small one for her naps too");
        var dice = new RandomNumberGenerator { Seed = 5 };
        Check(Enumerable.Range(0, 1500).All(_ => !finds.Pick(dice.Randf)!.Gift && finds.Pick(dice.Randf, category: "plush") is { Gift: false }), "envelope: they are never dug up, not even when a plushie is asked for");

        _body.DigSpeed = 3;
        setDay(goat.AddDays(-1).AddHours(14));
        brain.StartEnvelope(file);
        Check(!brain.EnvelopeDue, "envelope: not on the eve");
        setDay(goat.AddHours(14));
        await WaitUntil(() => _body.IdleOnGround && _sprite.Current == "idle" && !bubble.Showing, 20);
        var poppers = brain.PoppersPulled;
        brain.PartyTime();
        await Delay(0.3);
        Check(brain.EnvelopeDue && brain.PoppersPulled == poppers && !_body.Propping, "envelope: on New Year's Day it goes before the popper");
        idle = 600;
        brain.EnvelopeTime();
        Check(!_body.Digging, "envelope: she waits until somebody is there");
        idle = 0;
        await WaitUntil(() => _body.IdleOnGround && !bubble.Showing, 20);
        brain.EnvelopeTime();
        Check(_body.Digging && have.Total == 0, "envelope: then she holds it up");
        _body.BeginCarry();
        _body.EndCarry();
        await WaitUntil(() => _body.IdleOnGround && _sprite.Current == "idle", 15);
        Check(brain.EnvelopeDue && have.Total == 0 && brain.Drack.Purse == 0, "envelope: picked up before it is open, it is still to come");
        bubble.Fade();
        await WaitUntil(() => _body.IdleOnGround && !bubble.Showing, 10);
        _body.DigSpeed = 1;                                                // (at her own pace: the letter has to be read)
        brain.EnvelopeTime();
        await WaitUntil(() => brain.EnvelopesGiven == 1, 30);
        var reading = bubble.Text;
        Check(_body.InScene && !_body.Grab() && _body.Digging && bubble.Text == reading, "envelope: opened it is a scene, and a tug does not cut her letter off");
        _body.LetGo();
        var letter = brain.LastLetter;
        Check(letter.Count is 1 or 2 && bubble.Text == brain.FillYear(letter[0]) && !brain.EnvelopeDue && have.Count("plush_year_goat") == 1 && brain.Drack.Purse == 888,
            $"envelope: a letter, the goat and 888 copper ({bubble.Text}; {brain.Drack.Purse})");
        await WaitUntil(() => letter.Count == 1 || bubble.Text == brain.FillYear(letter[^1]), 25);
        Check(bubble.Text == brain.FillYear(letter[^1]), $"envelope: she reads it to the end ({bubble.Text})");
        await WaitUntil(() => !_body.Digging, 60);
        Check(_body.DigLooted == 2 && brain.LastFind?.Id == "plush_year_goat", "envelope: then the plushie comes out");
        brain.EnvelopeTime();
        Check(!_body.Digging, "envelope: only once a year");

        // a restart, and the next years
        setDay(goat.AddDays(4).AddHours(14));
        brain.StartEnvelope(file);
        Check(!brain.EnvelopeDue, "envelope: she remembers it after a restart");
        var next = LunarYear.NewYear(2028)!.Value;
        setDay(next.AddDays(14).AddHours(14));
        Check(brain.EnvelopeDue && brain.YearAnimal == "monkey", "envelope: a missed day is made up for until the Lantern Festival");
        setDay(next.AddDays(15).AddHours(14));
        Check(!brain.EnvelopeDue, "envelope: and not after it");
        setDay(goat.AddDays(40));
        brain.DebugLunarDay(0);
        Check(brain.EnvelopeDue && brain.YearAnimal == "monkey", "envelope: a pretend day has one of its own");
        brain.DebugDate(null);
        Check(!brain.EnvelopeDue, "envelope: and it is gone with the pretending");

        bubble.Fade();
        _body.DigSpeed = 1;
        foreach (var t in brain.GetChildren().OfType<Timer>().Where(t => t.WaitTime is 20 or 15 or 60)) t.Stop();
        foreach (var f in new[] { file, havePath, pursePath }) if (FileAccess.FileExists(f)) DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(f));
        await WaitUntil(() => _body.IdleOnGround && _sprite.Current == "idle", 15);
    }

    /// <summary>Dumplings: a dish of the pan, likelier during the festival, now and then with a coin in one.</summary>
    async Task TestDumplings(Brain brain, SpeechBubble bubble, DateTime goat, Action<DateTime> setDay)
    {
        const string pantryPath = "user://dumplings_selftest_pantry.json", pursePath = "user://dumplings_selftest_purse.json", havePath = "user://dumplings_selftest_have.json";
        foreach (var f in new[] { pantryPath, pursePath, havePath }) if (FileAccess.FileExists(f)) DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(f));
        var pantry = new Pantry(pantryPath);
        var have = new Collection(havePath);
        (brain.Pantry, brain.Collection, brain.Drack) = (pantry, have, new Drack(pursePath));
        var gull = new CritterWindow();
        AddChild(gull);
        gull.Open(Screen.Position);
        brain.StartFood(gull);
        brain.StartCooking();
        _body.DiveOnWander = null;
        _body.CookOnWander = null;
        var earned = 0;
        void Earned(int copper, Vector2? at) => earned += brain.LastCoinsFor == "dumpling" ? copper : 0;
        brain.CoinsEarned += Earned;
        var speed = _body.CookSpeed;
        _body.CookSpeed = 3;
        async Task Free() { bubble.Fade(); await WaitUntil(() => _body.IdleOnGround && _sprite.Current == "idle" && !bubble.Showing, 30); }

        have.Add("frying_pan");
        foreach (var thing in new[] { "flour", "egg", "milk", "butter", "fillet_river" }) for (var i = 0; i < 3; i++) pantry.AddStock(thing);
        int Picks() => Enumerable.Range(0, 400).Count(_ => brain.Cookable()?.Id == "dumplings");
        setDay(goat.AddDays(60).AddHours(14));
        var (usual, chance) = (Picks(), brain.DumplingCoinChance);
        setDay(goat.AddDays(3).AddHours(14));
        var (festive, luck) = (Picks(), brain.DumplingCoinChance);
        Check(usual > 0 && festive > usual * 1.4 && luck > chance && chance > 0, $"dumplings: she makes them more often during the festival, with more coins in them ({usual} to {festive} of 400, {chance:0.00} to {luck:0.00})");
        Check(brain.FoodData.BuffOf("dumplings")?.Id == "nose", "dumplings: they give her a nose for treasure");

        foreach (var (day, least, most) in new[] { (3, 58, 88), (60, 8, 28) })
        {
            setDay(goat.AddDays(day).AddHours(14));
            await Free();
            var (coins, before, flour) = (brain.DumplingCoins, earned, pantry.Stock("flour"));
            brain.DebugDumplings(true);
            Check(_body.Cooking, $"dumplings: she cooks them (day {day})");
            await WaitUntil(() => !_body.Cooking, 60);
            Check(brain.DumplingCoins == coins + 1 && earned - before >= least && earned - before <= most * 2 && pantry.Count("dumplings") == 0 && pantry.Stock("flour") == flour - 1,
                $"dumplings: she eats them and bites on a coin (day {day}: {earned - before} copper)");
            await WaitUntil(() => bubble.Text.Contains("coin") || bubble.Text.Contains("MONEY") || bubble.Text.Contains("lucky one"), 15);
            Check(bubble.Text.Contains("coin") || bubble.Text.Contains("MONEY") || bubble.Text.Contains("lucky one"), $"dumplings: and says so ({bubble.Text})");
        }
        // with her own dice: a coin or none, never a coin without the money or the other way round
        await Free();
        var (had, purse) = (brain.DumplingCoins, earned);
        brain.DebugDumplings(false);
        await WaitUntil(() => !_body.Cooking, 60);
        Check(brain.DumplingCoins > had == earned > purse && brain.BuffUses("nose") > 0, $"dumplings: with her own dice {(brain.DumplingCoins > had ? "a coin" : "just a dumpling")}");

        await Free();
        _body.CookSpeed = speed;
        brain.CoinsEarned -= Earned;
        gull.QueueFree();
    }

    /// <summary>The paper lanterns: one now and then, from her hand or drifting by, and the flock on the evening of the Lantern Festival.</summary>
    async Task TestLanterns(Brain brain, SpeechBubble bubble, DateTime goat, Action<DateTime> setDay)
    {
        var idle = 0.0;
        brain.IdleFor = () => idle;
        var sky = new LanternWindow { Speed = 6 };
        AddChild(sky);
        sky.Open(Screen.Position);
        setDay(goat.AddDays(20).AddHours(20));
        brain.StartLanterns(sky);
        var speed = _body.PropSpeed;
        _body.PropSpeed = 3;
        bubble.Fade();
        async Task Free() => await WaitUntil(() => _body.IdleOnGround && _sprite.Current == "idle" && !bubble.Showing && !sky.Active, 40);
        await Free();
        var usable = _body.UsableRect();
        brain.LanternTime();
        Check(!sky.Active && !_body.Propping && !brain.LanternNight, "lanterns: none outside the festival");

        setDay(goat.AddDays(5).AddHours(14));
        idle = 600;
        brain.LanternTime();
        Check(!sky.Active && !_body.Propping, "lanterns: none while nobody is there");
        idle = 0;
        for (var i = 0; i < 30 && !(brain.LanternsFlown > brain.LanternsLetGo && brain.LanternsLetGo > 0); i++)
        {
            await Free();
            var (flown, let) = (brain.LanternsFlown, brain.LanternsLetGo);
            brain.LanternTime();
            if (_body.Propping)
            {
                await WaitUntil(() => brain.LanternsLetGo == let + 1, 20);
                var hers = sky.Places.FirstOrDefault();
                Check(sky.Count == 1 && Math.Abs(hers.X - (_win.Position.X + _win.Size.X / 2f)) < _win.Size.X / 2f && hers.Y < usable.End.Y - 100 && brain.LastLanternLine.Length > 0,
                    $"lanterns: she lets one go, from her hand ({hers}; {brain.LastLanternLine})");
                await Delay(0.4);
                Check(sky.Places.All(p => p.Y < hers.Y - 5 && Math.Abs(p.X - hers.X) < 100), "lanterns: and it climbs");
            }
            else Check(sky.Count == 1 && sky.Active && brain.LanternsFlown == flown + 1 && brain.LanternWaitMinutes is >= 20 and <= 45, $"lanterns: one drifts by, the next in {brain.LanternWaitMinutes:0} minutes");
            await WaitUntil(() => !_body.Propping, 20);
        }
        Check(brain.LanternsLetGo > 0 && brain.LanternsFlown > brain.LanternsLetGo && brain.Flocks == 0, "lanterns: both kinds come, and no flock on an ordinary day");
        await Free();
        Check(!sky.Active && sky.Count == 0, "lanterns: at the top it is gone, and nothing runs any more");

        // picked up before it flies, it does not
        brain.DebugLantern("hand");
        await WaitUntil(() => _body.PropHeldUp, 10);
        var before = brain.LanternsFlown;
        _body.BeginCarry();
        _body.EndCarry();
        Check(!sky.Active && brain.LanternsFlown == before, "lanterns: picked up with it in her hand, it does not fly");
        bubble.Fade();
        await Free();

        // the evening of the Lantern Festival
        setDay(goat.AddDays(14).AddHours(17.5));
        Check(!brain.LanternNight && !brain.FlockDue, "lanterns: not before the evening");
        brain.DebugLantern("drift");
        sky.PutAway();
        brain.LanternTime();
        await WaitUntil(() => !_body.Propping, 20);
        Check(brain.Flocks == 0 && brain.LanternWaitMinutes <= 31.1, $"lanterns: that afternoon the next turn is not later than the evening ({brain.LanternWaitMinutes:0} minutes)");
        sky.PutAway();
        bubble.Fade();
        await Free();
        setDay(goat.AddDays(14).AddHours(19));
        brain.LanternTime();
        Check(_body.Propping, "lanterns: on the evening she starts the flock herself");
        await WaitUntil(() => brain.Flocks == 1, 20);
        Check(sky.Count == 33 && sky.Kinds.Distinct().Count() == 3 && sky.Size.X == usable.Size.X && !brain.FlockDue, $"lanterns: hers and thirty-two more, near and far, over the whole width ({sky.Count})");
        await WaitUntil(() => sky.Places.Count() > 14, 15);
        var places = sky.Places.ToList();
        Check(places.All(p => p.Y > usable.Position.Y && p.X > usable.Position.X - 20 && p.X < usable.End.X + 20) && places.Max(p => p.X) - places.Min(p => p.X) > usable.Size.X * 0.5f, "lanterns: spread over the screen");
        // something full screen comes in front
        var film = _desk.Open(new Platform.DesktopRect(Screen.Position.X, Screen.Position.Y, Screen.Size.X, Screen.Size.Y));
        _desk.Fullscreen.Add(film.Value);
        _desk.Focus(film);
        Check(!sky.Active, "lanterns: something full screen in front, and they are gone");
        await WaitUntil(() => !_body.Propping, 20);
        brain.LanternTime();
        Check(!sky.Active, "lanterns: and none go up over it");
        _desk.Fullscreen.Remove(film.Value);
        _desk.Close(film);
        setDay(goat.AddDays(14).AddHours(21));
        Check(brain.FlockDue, "lanterns: later that evening there is another");
        setDay(goat.AddDays(15).AddHours(19));
        Check(!brain.LanternNight, "lanterns: and none the day after");

        bubble.Fade();
        _body.PropSpeed = speed;
        await WaitUntil(() => _body.IdleOnGround && _sprite.Current == "idle", 20);
        sky.PutAway();
        brain.GetChildren().OfType<Timer>().Last().Stop();
        sky.QueueFree();
    }

    /// <summary>The travelling shop sells the other animals' plushies, during the festival and at no other time.</summary>
    void TestPlushShop(Brain brain, DateTime goat, Action<DateTime> setDay)
    {
        const string shopPath = "user://plushshop_selftest.json", havePath = "user://plushshop_selftest_have.json", pursePath = "user://plushshop_selftest_purse.json";
        foreach (var f in new[] { shopPath, havePath, pursePath }) if (FileAccess.FileExists(f)) DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(f));
        var have = brain.Collection = new Collection(havePath);
        brain.Drack = new Drack(pursePath);
        brain.Drack.Add(1_000_000);
        brain.Shop = new Shop(shopPath);
        List<Shop.Offer> Plush() => brain.Shop.Offers.Where(o => brain.Finds.ById(o.Id)!.Gift).ToList();
        int At(Shop.Offer o) => brain.Shop.Offers.ToList().FindIndex(x => x.Id == o.Id);
        List<Shop.Offer> Visit() { brain.Shop.Leave(); brain.OpenShop(); return Plush(); }

        setDay(goat.AddDays(-2).AddHours(14));
        Check(Enumerable.Range(0, 60).All(_ => Visit().Count == 0), "plush shop: none before the festival");
        setDay(goat.AddDays(3).AddHours(14));
        var visits = Enumerable.Range(0, 200).Select(_ => { var p = Visit(); return (p, brain.Shop.Offers.Count); }).ToList();
        Check(visits.All(v => v.p.Count == 2 && v.Count == 10 && v.p[0].Id != v.p[1].Id && v.p.All(o => o is { Left: 1, Cost: 888, Off: 0 })), "plush shop: two of them each visit, in the places of other things");
        var sold = visits.SelectMany(v => v.p).Select(o => o.Id).ToHashSet();
        Check(sold.Count == 11 && !sold.Contains("plush_year_goat"), $"plush shop: all the other eleven, never this year's own ({sold.Count})");

        // bought, she has it and it does not come again; until she has them all
        var first = Visit()[0];
        Check(brain.BuyOffer(At(first)) == Shop.Sale.Sold && have.Count(first.Id) == 1 && Enumerable.Range(0, 60).All(_ => Visit().All(o => o.Id != first.Id)), "plush shop: one she has is not brought again");
        for (var i = 0; i < 12 && Visit() is { Count: > 0 } more; i++) foreach (var o in more) brain.BuyOffer(At(o));
        Check(sold.All(id => have.Count(id) == 1) && Visit().Count == 0 && brain.Shop.Offers.Count == 10, "plush shop: once she has all eleven it brings ordinary things again");

        // kept for the next visit: only as long as the festival lasts
        have.Clear();
        var kept = Visit()[0];
        brain.Shop.SetAside(At(kept));
        Check(Visit() is { Count: 2 } two && two.Any(o => o.Id == kept.Id), "plush shop: one set aside is there next time, as one of the two");
        setDay(goat.AddDays(14).AddHours(23));
        Check(Visit().Count == 2, "plush shop: still on the Lantern Festival");
        var late = Plush().First(o => !o.Aside);
        brain.Shop.SetAside(At(late));
        setDay(goat.AddDays(15).AddHours(1));
        var purse = brain.Drack.Purse;
        Check(brain.BuyOffer(At(late)) == Shop.Sale.SoldOut && brain.Drack.Purse == purse && have.Count(late.Id) == 0 && Plush().All(o => o.Left == 0 && !o.Aside), "plush shop: the festival over in the middle of a visit, they are not sold any more");
        Check(Visit().Count == 0, "plush shop: and one set aside does not come back after it");
        setDay(goat.AddDays(3));
        kept = Visit()[0];
        brain.Shop.SetAside(At(kept));
        brain.Shop.Leave();
        setDay(goat.AddDays(40));
        Check(Visit().Count == 0 && brain.Shop.Offers.Count == 10, "plush shop: nor one kept between two visits");
        brain.Shop.Leave();
        foreach (var f in new[] { shopPath, havePath, pursePath }) if (FileAccess.FileExists(f)) DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(f));
    }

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
        _body.PropSpeed = 1;                                              // (at her own pace: the fortune has to be read)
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

        await TestEnvelope(brain, bubble, goat, d => today = d);
        TestPlushShop(brain, goat, d => today = d);
        await TestLanterns(brain, bubble, goat, d => today = d);
        await TestDumplings(brain, bubble, goat, d => today = d);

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
