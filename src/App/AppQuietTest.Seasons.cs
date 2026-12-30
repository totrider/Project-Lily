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
    /// <summary>The switches for special days: each takes its day away and nothing else, they are remembered, and the sheet shows them.</summary>
    async Task TestSeasons()
    {
        const string path = "user://seasons_selftest.cfg";
        if (FileAccess.FileExists(path)) DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(path));
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.SetWandering(false);
        var today = new DateTime(2027, 12, 10, 12, 0, 0);
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => Screen);
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://seasons_selftest_contract.json");
        Brain Another()
        {
            var b = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0, Now = () => today, PresentClock = () => today, Refs = References.Load() };
            AddChild(b);
            b.StartCarols();
            b.StartSeasons(path);
            b.StartOutfits(Outfits.Load(), null);
            return b;
        }
        var brain = Another();
        var wardrobe = Outfits.Load();
        var seasons = brain.Refs.Seasons.ToList();
        Check(brain.Events.Count >= 10 && brain.Events.Select(e => e.Id).Distinct().Count() == brain.Events.Count && brain.Events.All(e => e.Name.Length > 0 && e.Note.Length > 0
            && e.Seasons.All(seasons.Contains) && e.Outfits.All(o => wardrobe.Find(o) != null)), $"seasons: the list names only what there is ({brain.Events.Count})");
        Check(seasons.All(s => brain.Events.Any(e => e.Seasons.Contains(s))) && wardrobe.All.Where(o => o.Dates.Length > 0 || o.Easter != null || o.Birthday).All(o => brain.Events.Any(e => e.Outfits.Contains(o.Id))),
            "seasons: every season and every outfit with a date has a switch");
        Check(brain.EventsOn && brain.Events.All(e => brain.EventOn(e.Id)), "seasons: all are on at first");
        Check(brain.Refs.InSeason("christmas", today) && brain.CarolDay && brain.PresentsOwed.Count > 0 && brain.OutfitWhy.Contains("Christmas"), $"seasons: December is Christmas ({brain.OutfitWhy})");

        brain.SetEventOn("carols", false);
        Check(!brain.CarolDay && brain.Refs.InSeason("christmas", today) && brain.PresentsOwed.Count > 0, "seasons: without the songs the rest of Christmas stays");
        brain.SetEventOn("carols", true);
        brain.SetEventOn("christmas", false);
        Check(!brain.Refs.InSeason("christmas", today) && !brain.Refs.InSeason("december", today) && !brain.CarolDay && brain.EventTicked("carols") && brain.PresentsOwed.Count == 0 && !brain.OutfitWhy.Contains("Christmas"),
            $"seasons: Christmas off: no lines, songs, presents or clothes of it ({brain.OutfitWhy})");
        Check(brain.OutfitAllowed("christmas") && brain.OutfitSeasonOff("christmas"), "seasons: the wardrobe's own tick is left alone");
        brain.DebugPresentDay(24);
        Check(brain.PresentsOwed.Count > 0, "seasons: the debug button's December does not ask");
        brain.DebugPresentDay(0);
        today = new DateTime(2028, 4, 1, 12, 0, 0);
        Check(brain.JokeDay != null && brain.ShopUpsideDown, "seasons: April Fools is another day and still on");
        brain.SetEventOn("april_fools", false);
        Check(brain.JokeDay == null && !brain.ShopUpsideDown && !brain.CrystalPrankDue, "seasons: switched off, 1 April is an ordinary day");

        var later = Another();
        Check(later.EventsOn && !later.EventOn("christmas") && !later.EventOn("april_fools") && later.EventOn("halloween"), "seasons: remembered after a restart");
        later.QueueFree();

        // the sheet
        var sheet = new SettingsWindow { Seasons = brain };
        AddChild(sheet);
        sheet.Open(Screen);
        sheet.ShowTab(SettingsWindow.SeasonsTab);
        Check(sheet.Tab == SettingsWindow.SeasonsTab && sheet.AllSeasonsTick is { Checked: true } && sheet.SeasonTicks.Count == brain.Events.Count
            && brain.Events.All(e => sheet.SeasonTicks[e.Id].Checked == brain.EventTicked(e.Id)), "seasons: the sheet has a tick for each, as saved");
        sheet.SeasonTicks["april_fools"].Press();
        Check(brain.EventOn("april_fools") && brain.JokeDay != null, "seasons: a tick on the sheet acts at once");
        sheet.AllSeasonsTick!.Press();
        Check(!brain.EventsOn && brain.Events.All(e => !brain.EventOn(e.Id)) && brain.JokeDay == null && sheet.SeasonTicks["halloween"].Checked, "seasons: the one at the top switches all of them off and forgets none");
        sheet.AllSeasonsTick.Press();
        Check(brain.EventOn("halloween") && !brain.EventOn("christmas"), "seasons: and back on they are as they were");
        sheet.Close();
        await WaitUntil(() => !sheet.Visible, 5);

        sheet.QueueFree();
        bubble.QueueFree();
        _body.Wear("", false);
        brain.QueueFree();
        await Delay(0.2);
    }
}
