using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;

namespace Lily.App;

// What she wears: the rules (any day can be asked about), the sprite's change of pictures, and the brain's timing of a change.
public partial class AppQuietTest
{
    /// <summary>
    /// Picked up, she is inside the window's region in every frame from the first: in the open and off the bottom of the screen
    /// (where the window is slid back), held still, carried off and shaken.
    /// </summary>
    async Task TestPickupRegion()
    {
        var worst = 0f;
        var when = "";
        var bounds = Lily.Platform.OverlayWindow.DesktopBounds;
        Lily.Platform.OverlayWindow.DesktopBounds = () => new Rect2I(0, 0, 1920, 1080);     // as on a real desktop
        _sprite.RegionByProcessFrames = true;
        _sprite.ReleaseRegion();
        for (var go = 0; go < 6; go++)                  // (both ways of hanging on come up)
        {
            await WaitUntil(() => _body.State == BodyController.BodyState.Ground && _sprite.Current == "idle", 12);
            await Delay(0.3);
            _win.Position = new Vector2I(900, go < 3 ? 300 : 1080 - BodySprite.FeetY);
            await Delay(0.3);
            _pointer = _win.Position + new Vector2I(_win.Size.X / 2, BodySprite.FeetY - BodySprite.Headroom / 2);
            var from = _pointer;
            Button(true);
            var before = Array.Empty<Vector2>();
            for (var f = 0; f < 60; f++)
            {
                if (go % 3 == 1) MovePointer(new Vector2I(Math.Min(1900, from.X + f * 25), Math.Max(20, from.Y - f * 12)));
                if (go % 3 == 2) MovePointer(from + new Vector2I((int)(250 * Math.Sin(f * 0.35)), -200));
                await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame);
                // the region acts at once, the picture on the screen is a frame behind: both pictures must be inside it
                var now = _sprite.BodyPoints;
                var off = Math.Max(_sprite.CutOff(now), _sprite.CutOff(before));
                before = now;
                if (off > worst) { worst = off; when = $"go {go}, {_sprite.Current}, frame {f}"; }
            }
            Button(false);
            await Delay(2.0);
        }
        Lily.Platform.OverlayWindow.DesktopBounds = bounds;
        _sprite.RegionByProcessFrames = false;
        // (a few pixels at the very edge of the circle may be outside: under 2 in 100 of those sampled)
        Check(worst <= 0.02f, $"carry: picked up, she is not cut off by the window's region (worst {worst:P1}{(when == "" ? "" : $", {when}")})");
    }

    async Task TestOutfits()
    {
        // ---- the rules: data, asked about made-up days ----
        var wardrobe = Outfits.Load();
        Check(wardrobe.All.Count >= 13 && wardrobe.Find("christmas") != null, $"outfits: the rules load from data ({wardrobe.All.Count} outfits)");
        Check(Outfits.EasterSunday(2026) == new DateTime(2026, 4, 5) && Outfits.EasterSunday(2027) == new DateTime(2027, 3, 28), "outfits: Easter Sunday is worked out for any year");
        var none = new HashSet<string>();
        string Pick(DateTime day, string sky = "", DateTime? signed = null, HashSet<string>? off = null, Outfits.WeatherRun? run = null, Func<string, bool>? has = null, double? temp = null, double? sea = null) =>
            wardrobe.Pick(day, sky, sky == "" ? temp : temp ?? 12, sea, signed, off ?? none, has ?? (_ => true), run ?? new Outfits.WeatherRun(), out _);
        Check(Pick(new DateTime(2026, 12, 5)) == "christmas" && Pick(new DateTime(2026, 7, 15)) == "", "outfits: Christmas in December, her own clothes on a plain summer day");
        Check(Pick(new DateTime(2026, 12, 30)) == "new_year" && Pick(new DateTime(2027, 1, 2)) == "new_year" && Pick(new DateTime(2027, 1, 3)) == "", "outfits: a span runs over new year");
        Check(Pick(new DateTime(2026, 10, 1)) == "autumn" && Pick(new DateTime(2026, 10, 31)) == "halloween", "outfits: a holiday beats the season it falls in");
        Check(Pick(new DateTime(2027, 3, 26)) == "easter" && Pick(new DateTime(2027, 3, 29)) == "easter" && Pick(new DateTime(2027, 3, 30)) == "", "outfits: Easter moves with the year (Good Friday to Easter Monday)");
        Check(Pick(new DateTime(2026, 7, 15), "rain") == "rain" && Pick(new DateTime(2026, 7, 15), "snow", temp: -1) == "frost" && Pick(new DateTime(2026, 7, 15), "clear") == "", "outfits: the sky calls for the rain cloak or the frost things");
        var wetXmas = Pick(new DateTime(2026, 12, 10), "rain");
        Check(wetXmas.Contains("santa_hat") && wetXmas.Contains("rain_cloak") && !wetXmas.Contains("rain_hood") && wetXmas.Contains("xmas_top"),
            $"outfits: a holiday keeps its slots against the weather, and the cloak goes on with it ({wetXmas})");
        Check(Pick(new DateTime(2026, 12, 10), "rain", off: new HashSet<string> { "christmas" }) == "rain" && Pick(new DateTime(2026, 12, 10), off: new HashSet<string> { "christmas" }) == "",
            "outfits: an outfit the user opted out of is never picked");
        Check(Pick(new DateTime(2026, 12, 10), has: id => id != "christmas") == "", "outfits: an outfit without art is never picked");
        var signedOn = new DateTime(2026, 12, 5);
        var born = Pick(new DateTime(2027, 12, 5), signed: signedOn);
        Check(Pick(signedOn, signed: signedOn) == "christmas" && born.Contains("pink_party_hat") && !born.Contains("santa_hat") && born.Contains("xmas_top") && Pick(new DateTime(2027, 12, 5)) == "christmas",
            "outfits: her birthday is the day she signed, from the year after");
        {
            // the beach: warm air and a warm sea, each with a margin; never inland, never in the rain
            var summer = new DateTime(2026, 7, 15, 12, 0, 0);
            Check(Pick(summer, "clear", temp: 26, sea: 20) == "beach" && Pick(summer, "clear", temp: 26, sea: 17) == "" && Pick(summer, "clear", temp: 22, sea: 20) == "",
                "outfits: beach clothes need warm air (24) and a warm sea (18) together");
            Check(Pick(summer, "hot", temp: 31) == "" && Pick(summer, "rain", temp: 26, sea: 20) == "rain", "outfits: no sea at the town, no beach clothes; and warm rain is still rain");
            var run = new Outfits.WeatherRun();
            string At(double minutes, string sky, double temp, double? sea) => Pick(summer.AddMinutes(minutes), sky, run: run, temp: temp, sea: sea);
            Check(At(0, "clear", 25, 19) == "beach" && At(90, "cloudy", 22, 17) == "beach" && At(180, "cloudy", 21, 17) == "" && At(300, "clear", 23, 19) == "",
                "outfits: on, the beach clothes stay on down to 21 in the air and 16 in the sea; off, they need the full warmth again");
            run = new Outfits.WeatherRun();
            Check(At(0, "clear", 26, 19) == "beach" && At(90, "clear", 26, 16) == "", "outfits: a sea that cooled to its lower line takes them off");
            Check(wardrobe.All.All(o => o.Say.Length >= 2) && wardrobe.OwnSay.Length >= 2, "outfits: every outfit, and her own clothes, has lines of hers");
        }
        {
            // the weather of the moment, with margins: a change at most once an hour, and the cold has two lines
            var run = new Outfits.WeatherRun();
            var t0 = new DateTime(2026, 7, 1, 8, 0, 0);
            string At(double minutes, string sky, double temp) => Pick(t0.AddMinutes(minutes), sky, run: run, temp: temp);
            Check(At(0, "rain", 12) == "rain" && At(30, "cloudy", 12) == "rain" && At(60, "cloudy", 12) == "" && At(90, "rain", 12) == "" && At(120, "rain", 12) == "rain",
                "outfits: a shower: the cloak goes on at once, and the weather changes her clothes at most once an hour");
            run = new Outfits.WeatherRun();
            Check(At(0, "cloudy", 9) == "" && At(30, "cloudy", 8) == "frost" && At(120, "cloudy", 9) == "frost" && At(150, "cloudy", 9.5) == "frost" && At(180, "cloudy", 10) == "" && At(300, "cloudy", 9) == "",
                "outfits: the frost things go on at 8 degrees and stay on until it is 10: hovering at the line changes nothing");
            run = new Outfits.WeatherRun();
            Check(At(0, "snow", -3) == "frost" && At(120, "rain", 4) == "frost" && At(240, "rain", 11) == "rain", "outfits: cold rain keeps the frost things on; warmer rain swaps them for the cloak");
            Check(At(250, "cloudy", 12) == "rain" && Pick(t0.AddMinutes(260), "", run: run) == "" && run.Id == "", "outfits: with no weather known (the clause unticked) the weather outfit comes off at once");
        }

        // ---- the sprite: her pictures are swapped and measured again ----
        await WaitUntil(() => _sprite.Current == "idle", 5);
        var installed = BodySprite.InstalledOutfits();
        Check(installed.Length >= 13 && wardrobe.All.All(o => installed.Contains(o.Id)), $"outfits: the art of every outfit in the rules is installed ({installed.Length})");
        var ownHeadroom = BodySprite.Headroom;
        byte[] Idle() => _sprite.FrameImage("idle", 0).GetData();
        var ownIdle = Idle();
        var ownHitbox = BodySprite.Hitbox.Length;
        var whole = new Rect2I(0, 0, (BodySprite.WindowSize.X - 72) / 2, (BodySprite.WindowSize.Y - 72) / 2);
        var bad = new List<string>();
        var covered = new List<string>();
        var started = Time.GetTicksMsec();
        ulong putOn = 0;
        foreach (var id in installed)
        {
            var before = Time.GetTicksMsec();
            _sprite.SetOutfit(id);
            putOn += Time.GetTicksMsec() - before;
            if (!_sprite.SetOutfit(id) || _sprite.Outfit != id) { bad.Add($"{id}: not put on"); continue; }
            if (Idle().SequenceEqual(ownIdle)) bad.Add($"{id}: the standing pose is still her own");
            if (BodySprite.Headroom < ownHeadroom - 8 || BodySprite.Headroom > BodySprite.FeetY) bad.Add($"{id}: headroom {BodySprite.Headroom}");
            foreach (var face in _sprite.FaceNames)
            {
                _sprite.SetFace(face);
                // (a mark beside the head, such as the sweat drop, may be wholly under a hat or hood: then the face shows nothing)
                if (!_sprite.FaceShowing || _sprite.FaceRect.Size.X > 0 && !whole.Encloses(_sprite.FaceRect)) { bad.Add($"{id}: face {face}"); break; }
                if (_sprite.FaceRect.Size.X <= 0) covered.Add($"{id}/{face}");
            }
            _sprite.SetFace(null);
        }
        var perChange = (Time.GetTicksMsec() - started) / (double)Math.Max(1, installed.Length);
        Check(bad.Count == 0, $"outfits: every outfit goes on, with its own standing pose and every face ({(bad.Count == 0 ? "all" : string.Join("; ", bad))}; {putOn / (double)installed.Length:0} ms to change, {perChange:0} ms with every face tried; wholly covered by the outfit: {(covered.Count == 0 ? "none" : string.Join(", ", covered))})");
        Check(_sprite.SetOutfit("halloween") && BodySprite.Headroom > ownHeadroom, $"outfits: the witch hat makes her taller (headroom {BodySprite.Headroom} against {ownHeadroom})");
        Check(_sprite.HasLids("idle", "closed") && _sprite.SetFace("sly") && _sprite.FaceShowing, "outfits: lids and faces are there in an outfit");
        _sprite.SetFace(null);
        Check(!_sprite.SetOutfit("no such outfit") && _sprite.Outfit == "halloween", "outfits: an unknown outfit is refused and changes nothing");
        Check(_sprite.SetOutfit("own") && _sprite.Outfit == "" && Idle().SequenceEqual(ownIdle) && BodySprite.Headroom == ownHeadroom && BodySprite.Hitbox.Length == ownHitbox,
            "outfits: back in her own clothes everything is as it was");

        // ---- the slots: single things, mixed ----
        Check(Clothes.Items.All(i => Clothes.IsOwn(i.Id) || Clothes.Installed(i.Id)), "slots: the layers of every item are installed");
        Check(Clothes.Items.All(i => Clothes.IsOwn(i.Id) || wardrobe.All.Any(o => o.Items.Contains(i.Id))), "slots: every item is part of an outfit");
        {
            var bare = Clothes.Dress(Array.Empty<string>());
            Check(bare.Contains("own_top") && bare.Contains("own_bottom") && bare.Contains("own_pouch") && Clothes.Key(bare) == "", "slots: with nothing chosen she has her own top, bottom and pouch on");
            Check(Clothes.Key(new[] { "santa_hat" }) == "head=santa_hat" && Clothes.Parse("head=santa_hat")!.Count == 4 && Clothes.Parse("head=no_such") == null,
                "slots: a single thing has its own key, and an unknown one is refused");
            var two = Clothes.Dress(new[] { "rain_cloak", "autumn_scarf" });
            Check(two.Contains("rain_cloak") && !two.Contains("autumn_scarf"), "slots: two things for one slot: only the first is worn");
            List<string> Art(params string[] ids) => Clothes.Sheets(Clothes.Dress(ids)).Select(s => s.Sheet).ToList();
            Check(Art("rain_cloak").Contains("rain_cloak_down") && !Art("rain_cloak", "rain_hood").Contains("rain_cloak_down") && Art("rain_cloak", "santa_hat").Contains("rain_cloak_down")
                && Clothes.Installed("rain_cloak") && FileAccess.FileExists($"{Clothes.ItemRoot}/rain_cloak_down.json"),
                "slots: the cloak's hood hangs down her back unless the rain hood is up");
            var cloaked = Clothes.Dress(new[] { "rain_cloak" });
            bool OverHerClothes(string file) => Clothes.Laid(cloaked, file) is var l && l.IndexOf("rain_cloak") > l.IndexOf("own_pouch") && l.IndexOf("rain_cloak") > l.IndexOf("own_top");
            Check(OverHerClothes("dive_climb_00.png") && OverHerClothes("dive_03.png") && !OverHerClothes("dive_up_00.png") && !OverHerClothes("idle_00.png"),
                "slots: seen from behind, the cloak covers her top, belt and pouch; from the front it does not");
            var bowed = Clothes.Dress(new[] { "rain_cloak", "pink_bow" });
            Check(!Clothes.Laid(bowed, "dive_03.png").Contains("pink_bow") && Clothes.Laid(bowed, "idle_00.png").Contains("pink_bow")
                && Clothes.Laid(Clothes.Dress(new[] { "pink_bow" }), "dive_03.png").Contains("pink_bow"),
                "slots: bent into the bin under a cloak, her tail bow is out of sight");
            Check(_sprite.SetOutfit("head=santa_hat,neck=autumn_scarf") && !Idle().SequenceEqual(ownIdle) && _sprite.HasLids("idle", "closed") && _sprite.SetFace("sly") && _sprite.FaceShowing,
                "slots: a mix goes on, with lids and faces");
            _sprite.SetFace(null);
            var mixed = Idle();
            Check(_sprite.SetOutfit("head=santa_hat") && !Idle().SequenceEqual(mixed) && !Idle().SequenceEqual(ownIdle), "slots: taking one of them off leaves the other");
            _sprite.SetOutfit("own");
        }
        {
            const string slotFile = "user://outfit_selftest_slots.cfg";
            var old = new ConfigFile();
            old.SetValue("outfit", "wear", "pirate");
            old.Save(slotFile);
            var b = new Brain(_desk, _body, new SpeechBubble(_win, Vector2I.Zero, () => Screen), () => ContractState.LoadOrNew(ContractText.Load(), "user://outfit_selftest.json"), Remarks.Load())
                { RemarkChance = 0, UrgeScale = 0, Now = () => new DateTime(2026, 7, 15, 12, 0, 0) };
            AddChild(b);
            b.StartOutfits(wardrobe, slotFile);
            Check(b.OutfitChoice == "pirate" && _body.Outfit == "pirate" && b.SlotPicks["face"] == "eyepatch" && b.SlotPicks["neck"] == Outfits.Nothing,
                "slots: an outfit saved as her choice before there were slots is carried over, piece by piece");
            Check(b.SetOutfitSlot("head", "santa_hat") && b.OutfitChoice == Brain.Custom && _body.Outfit.Contains("santa_hat") && _body.Outfit.Contains("eyepatch"), $"slots: one piece changed, the rest stay ({_body.Outfit})");
            Check(b.SetOutfitSlot("neck", "rain_cloak") && b.SlotPicks["back"] == "rain_cloak", "slots: a thing of two slots takes both");
            Check(b.SetOutfitSlot("back", "witch_cape") && !b.SlotPicks.ContainsKey("neck") && !_body.Outfit.Contains("rain_cloak"), "slots: losing one of them takes it off altogether");
            Check(!b.SetOutfitSlot("head", "eyepatch") && !b.SetOutfitSlot("nowhere", Outfits.Nothing), "slots: a thing does not go in a slot that is not its own");
            Check(b.SetOutfitChoice(Outfits.Auto) && b.SlotPicks.Count == 0 && _body.Outfit == "" && b.SetOutfitSlot("head", "santa_hat") && _body.Outfit == "head=santa_hat", "slots: a single pick over her own picking");
            b.SetOutfitChoice(Outfits.Auto);
            b.QueueFree();
        }

        // ---- the brain: when she changes ----
        const string file = "user://outfit_selftest.cfg";
        if (FileAccess.FileExists(file)) DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(file));
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://outfit_selftest.json");
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => Screen);
        AddChild(bubble);
        var today = new DateTime(2026, 12, 5, 12, 0, 0);
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { RemarkChance = 0, UrgeScale = 0, Now = () => today };
        AddChild(brain);
        wardrobe.PatienceSeconds = 0.3;
        var sparkles = _body.OutfitSparkles;
        var heard = new List<string>();
        void Heard(string id) => heard.Add(id);
        _body.OutfitChanged += Heard;
        brain.StartOutfits(wardrobe, file);
        Check(_body.Outfit == "christmas" && _body.OutfitSparkles == sparkles && heard.SequenceEqual(new[] { "christmas" }), $"outfits: at the start she is dressed for the day at once, no sparkle ({_body.Outfit})");
        today = new DateTime(2026, 7, 15, 12, 0, 0);
        brain.CheckOutfit();
        Check(_body.Outfit == "christmas" && brain.OutfitPending == "", "outfits: the day changed: she waits for a moment out of sight");
        await Delay(0.6);
        Check(_body.Outfit == "" && _body.OutfitSparkles == sparkles + 1 && brain.OutfitPending == null, $"outfits: no such moment came: she changes where she stands, behind a sparkle ({_body.Outfit})");
        wardrobe.PatienceSeconds = 100;
        today = new DateTime(2026, 10, 31, 12, 0, 0);
        brain.CheckOutfit();
        Check(_body.Outfit == "" && brain.OutfitPending == "halloween", "outfits: Halloween is due and waiting");
        brain.OutfitUnseen();
        Check(_body.Outfit == "halloween" && _body.OutfitSparkles == sparkles + 1, "outfits: out of sight she changes at once, without a sparkle");
        brain.SetOutfitAllowed("halloween", false);
        Check(_body.Outfit == "autumn" && !brain.OutfitAllowed("halloween"), $"outfits: opted out of Halloween, she wears the next thing due at once ({_body.Outfit})");
        Check(brain.SetOutfitChoice("pirate") && _body.Outfit == "pirate" && brain.OutfitChoice == "pirate", "outfits: an outfit picked by hand goes on at once, whatever the day");
        Check(!brain.SetOutfitChoice("no such outfit") && _body.Outfit == "pirate", "outfits: an unknown pick is refused");
        Check(brain.SetOutfitChoice(Outfits.Own) && _body.Outfit == "", "outfits: 'her own clothes' holds whatever the day");
        var saved = new ConfigFile();
        saved.Load(file);
        Check(saved.GetValue("outfit", "wear", "").AsString() == Outfits.Own && saved.GetValue("outfit", "off", Array.Empty<string>()).AsStringArray().Contains("halloween"),
            "outfits: the pick and the opt-outs are saved");
        brain.SetOutfitAllowed("halloween", true);
        brain.SetOutfitChoice(Outfits.Auto);
        Check(_body.Outfit == "halloween", $"outfits: back to her own picking, Halloween allowed again ({_body.Outfit})");
        today = new DateTime(2026, 7, 15, 12, 0, 0);
        brain.OutfitUnseen();
        Check(_body.Outfit == "", "outfits: a day that turned is noticed at a moment out of sight");
        brain.DebugOutfitSky("rain", 12);
        Check(brain.LastOutfitLine == "", "outfits: unsigned, she says nothing about her clothes");
        Check(brain.OutfitPending == "rain" && brain.OutfitSummary().Contains("rain"), "outfits: rain in the sky: the cloak is due");
        brain.DebugOutfitNow();
        Check(_body.Outfit == "rain", "outfits: the debug button makes the waiting change happen");
        Check(brain.DebugOutfitDay("valentine").Contains("02-14") && brain.OutfitPending!.Contains("heart_top"), "outfits: debug can pretend it is an outfit's day");
        brain.DebugOutfitDay(null);
        Check(brain.OutfitPending == null && _body.Outfit == "rain", "outfits: and take the pretended day back");

        // ---- the debug window: picking and opting out live there (not in the tray menu) ----
        // ---- the settings sheet (tray 'Settings...') ----
        Check(Enumerable.Range(0, _tray.Menu.ItemCount).All(i => !_tray.Menu.GetItemText(i).Contains("Outfit") && _tray.Menu.GetItemSubmenuNode(i) == null), "tray: the menu has no outfit entries and no lists beside it");
        var asked = 0;
        void Asked() => asked++;
        _tray.SettingsRequested += Asked;
        _tray.Menu.EmitSignal(PopupMenu.SignalName.IdPressed, AppTray.SettingsItem);
        _tray.SettingsRequested -= Asked;
        Check(asked == 1 && _tray.Menu.GetItemText(_tray.Menu.GetItemIndex(AppTray.SettingsItem)) == "Settings...", "tray: 'Settings...' asks for the settings sheet");
        var sheet = new SettingsWindow(brain);
        var looksUp = false;
        sheet.LookupOn = () => looksUp;
        sheet.SetLookup = on => looksUp = on;
        AddChild(sheet);
        sheet.Open(Screen);
        await Delay(0.4);
        Check(sheet.Showing && sheet.Wears.Count == wardrobe.All.Count + 2 && sheet.Mays.Count == wardrobe.All.Count && sheet.Wears[Outfits.Auto].Checked && sheet.Mays.Values.All(t => t.Checked),
            $"settings: the sheet opens with her own picking marked and every outfit ticked ({sheet.Wears.Count} marks, {sheet.Mays.Count} ticks)");
        Check(sheet.Tab == SettingsWindow.GeneralTab && sheet.HasTab(SettingsWindow.ChatTab) && sheet.LookupTick is { } hidden && !hidden.IsVisibleInTree() &&sheet.Wears[Outfits.Auto].IsVisibleInTree(),
            "settings: the sheet opens on the General tab, the chat settings wait on their own tab");
        sheet.ShowTab(SettingsWindow.ChatTab);
        Check(sheet.Tab == SettingsWindow.ChatTab && sheet.LookupTick!.IsVisibleInTree() && !sheet.Wears[Outfits.Auto].IsVisibleInTree(), "settings: the Chat tab shows the chat settings and puts the clothes away");
        sheet.ShowTab("nonsense");
        Check(sheet.Tab == SettingsWindow.ChatTab, "settings: an unknown tab changes nothing");
        var tickedOff = sheet.LookupTick is { Checked: false };
        sheet.LookupTick?.Press();
        Check(tickedOff && looksUp && sheet.LookupTick!.Checked, "settings: 'she may look things up' is unticked at first, and ticking it switches looking-up on");
        sheet.ShowTab(SettingsWindow.GeneralTab);
        sheet.Wears["frost"].Press();
        Check(_body.Outfit == "frost" && sheet.Wears["frost"].Checked && !sheet.Wears[Outfits.Auto].Checked && sheet.Wears.Values.Count(t => t.Checked) == 1, "settings: marking an outfit puts it on, and only it is marked");
        sheet.Mays["rain"].Press();
        Check(!brain.OutfitAllowed("rain") && !sheet.Mays["rain"].Checked && sheet.Mays["frost"].Checked && _body.Outfit == "frost", "settings: unticking an outfit opts out of it alone");
        sheet.Wears[Outfits.Auto].Press();
        Check(_body.Outfit == "" && sheet.Wears[Outfits.Auto].Checked && !sheet.Wears["frost"].Checked, $"settings: back to her own picking: rain in the sky, but the cloak is opted out ({_body.Outfit})");
        brain.SetOutfitChoice(Outfits.Own);
        Check(sheet.Wears[Outfits.Own].Checked && !sheet.Wears[Outfits.Auto].Checked, "settings: the marks follow a change made elsewhere");
        brain.SetOutfitAllowed("rain", true);
        brain.SetOutfitChoice(Outfits.Auto);
        sheet.Close();
        await Delay(0.4);
        Check(!sheet.Visible, "settings: the sheet can be put away");
        sheet.QueueFree();

        // ---- the debug window has the same choices ----
        var debugFile = "user://outfit_selftest_debug.cfg";
        var debug = new DebugWindow(brain, _desk) { Body = _body, Sprite = _sprite, SettingsFile = debugFile };
        AddChild(debug);
        await Delay(0.1);
        Button PickButton(string choice) => debug.OutfitPicks.First(p => p.Choice == choice).Button;
        CheckBox Tick(string id) => debug.OutfitTicks.First(t => t.Id == id).Box;
        Check(debug.OutfitPicks.Count == wardrobe.All.Count + 2 && debug.OutfitTicks.Count == wardrobe.All.Count && PickButton(Outfits.Auto).ButtonPressed && debug.OutfitTicks.All(t => t.Box.ButtonPressed),
            $"debug: 'Outfits' has her own picking, her own clothes and every outfit, and a tick per outfit ({debug.OutfitPicks.Count} picks, {debug.OutfitTicks.Count} ticks)");
        PickButton("frost").EmitSignal(BaseButton.SignalName.Pressed);
        Check(_body.Outfit == "frost" && PickButton("frost").ButtonPressed && !PickButton(Outfits.Auto).ButtonPressed, "debug: picking an outfit puts it on and marks it alone");
        brain.DebugOutfitSky("rain", 12);
        Tick("rain").ButtonPressed = false;
        Check(!brain.OutfitAllowed("rain") && !Tick("rain").ButtonPressed && Tick("frost").ButtonPressed && _body.Outfit == "frost", "debug: unticking an outfit opts out of it alone");
        PickButton(Outfits.Auto).EmitSignal(BaseButton.SignalName.Pressed);
        Check(_body.Outfit == "" && PickButton(Outfits.Auto).ButtonPressed && !PickButton("frost").ButtonPressed, $"debug: back to her own picking: rain in the sky, but the cloak is opted out ({_body.Outfit})");
        debug.QueueFree();

        // ---- her lines: only under a signed contract ----
        state.Signed = true;
        wardrobe.SayChance = 1;
        brain.OutfitSayDelay = 0.2;
        brain.SetOutfitChoice("pirate");
        Check(wardrobe.Find("pirate")!.Say.Contains(brain.LastOutfitLine) && bubble.Showing, $"outfits: signed, she says a line about what she put on (\"{brain.LastOutfitLine}\")");
        brain.SetOutfitChoice(Outfits.Own);
        Check(wardrobe.OwnSay.Contains(brain.LastOutfitLine), $"outfits: and one about being back in her own clothes (\"{brain.LastOutfitLine}\")");
        brain.SetOutfitChoice(Outfits.Auto);
        brain.SetOutfitAllowed("rain", true);
        today = new DateTime(2026, 10, 31, 12, 0, 0);
        var lastLine = brain.LastOutfitLine;
        brain.OutfitUnseen();
        Check(_body.Outfit == "halloween" && brain.LastOutfitLine == lastLine, "outfits: changed out of sight, she does not speak at once");
        await Delay(0.5);
        Check(wardrobe.Find("halloween")!.Say.Contains(brain.LastOutfitLine), $"outfits: but mentions it a moment later (\"{brain.LastOutfitLine}\")");
        state.Signed = false;

        _body.OutfitChanged -= Heard;
        brain.QueueFree();
        bubble.QueueFree();
        _body.Wear("", false);
        await Delay(0.2);
        Check(_sprite.Outfit == "" && _sprite.Current == "idle", "outfits: she ends the test in her own clothes");
    }
}
