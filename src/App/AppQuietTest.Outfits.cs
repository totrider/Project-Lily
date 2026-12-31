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
        var lunar = LunarYear.NewYear(2027)!.Value;
        Check(string.Join(",", Enumerable.Range(-2, 18).Select(n => Pick(lunar.AddDays(n)))) is var worn && worn == ",lunar_eve,lunar_eve,lunar_days,lunar_days,,,,,,valentine,,,,,,lunar_lanterns,", $"outfits: the Chinese new year has three outfits, each on its own days ({worn})");
        Check(new[] { "lunar_eve", "lunar_days", "lunar_lanterns" }.All(id => wardrobe.Find(id)!.Items.All(i => Body.Clothes.Installed(i)) && BodySprite.HasOutfit(id)), "outfits: the festival's clothes are all drawn");
        Check(Pick(new DateTime(2026, 7, 15), "rain") == "rain" && Pick(new DateTime(2026, 7, 15), "snow", temp: -1) == "frost" && Pick(new DateTime(2026, 7, 15), "clear") == "", "outfits: the sky calls for the rain cloak or the frost things");
        var wetXmas = Pick(new DateTime(2026, 12, 10), "rain");
        Check(wetXmas == "christmas", $"outfits: an outfit is worn whole: a holiday beats the weather and takes nothing from it ({wetXmas})");
        Check(Pick(new DateTime(2026, 12, 10), "rain", off: new HashSet<string> { "christmas" }) == "rain" && Pick(new DateTime(2026, 12, 10), off: new HashSet<string> { "christmas" }) == "",
            "outfits: an outfit the user opted out of is never picked");
        Check(Pick(new DateTime(2026, 12, 10), has: id => id != "christmas") == "", "outfits: an outfit without art is never picked");
        var signedOn = new DateTime(2026, 12, 5);
        var born = Pick(new DateTime(2027, 12, 5), signed: signedOn);
        Check(Pick(signedOn, signed: signedOn) == "christmas" && born == "birthday" && Pick(new DateTime(2027, 12, 5)) == "christmas",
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
        var plain = Clothes.Items.Where(i => i.Dye != null && i.DyeFrom == null).ToList();
        var starters = plain.Select(i => i.Id).Append("plain_tee").Append("loose_tee").ToHashSet();      // hers from the start
        Check(Clothes.Items.All(i => Clothes.IsOwn(i.Id) || starters.Contains(i.Id) || Finds.Load().CosmeticById(i.Id) != null || wardrobe.All.Any(o => o.Items.Contains(i.Id))),
            "slots: every item is part of an outfit, one she crafts, or one she starts with");
        {
            Check(plain.Count >= 21 && plain.All(i => i.Dye!.Length == 2 && i.CanDye == !i.Id.StartsWith("gold_")) && plain.All(i => Finds.Load().CosmeticById(i.Id) == null),
                $"plain clothes: {plain.Count} pieces, each in two known colours (the gold ones stay gold), none of them locked");
            var wrong = new List<string>();
            foreach (var i in plain)
            {
                if (!_sprite.SetOutfit($"{i.Slots[0]}={i.Id}") || Idle().SequenceEqual(ownIdle)) wrong.Add($"{i.Id}: does not go on");
                else if (Dyes.Undyed(Idle()) > 0) wrong.Add($"{i.Id}: not dyed");
                else if (_sprite.SidePreview(new[] { i.Id }) is not { } side || Dyes.Undyed(side.GetImage().GetData()) > 0) wrong.Add($"{i.Id}: from the side");
                else if (_sprite.ItemPicture(i.Id) is not { } picture || Dyes.Undyed(picture.GetImage().GetData()) > 0) wrong.Add($"{i.Id}: its picture");
                foreach (var folder in new[] { "", "_silly", "_climb" })
                    if (!FileAccess.FileExists($"{Clothes.ItemRoot}{folder}/{i.Id}.json")) wrong.Add($"{i.Id}: no sheet in items{folder}");
            }
            _sprite.SetOutfit("own");
            Check(wrong.Count == 0, $"plain clothes: each goes on in its own colours, from the front, the side and in the wardrobe ({(wrong.Count == 0 ? "all" : string.Join("; ", wrong))})");
        }
        {
            // older things, dyed from the colours they are drawn in: every one of those tones is really in the art, and gives way
            var wrong = new List<string>();
            var older = Clothes.Items.Where(i => i.DyeFrom != null).ToList();
            foreach (var i in older)
            {
                if (!i.CanDye || i.DyeFrom!.Length != i.Dye!.Length || i.DyeFrom.Any(t => t.Length == 0 || t.Length % 4 != 0)) { wrong.Add($"{i.Id}: its data"); continue; }
                byte[] Look(string dye) { _sprite.SetOutfit($"{i.Slots[0]}={Clothes.Dyed(i.Id, dye.Split('/'))}"); return Idle(); }
                var made = Look(string.Join("/", i.Dye));
                if (Clothes.IsOwn(i.Id) && !made.SequenceEqual(ownIdle)) wrong.Add($"{i.Id}: undyed it is not as it was");
                for (var part = 0; part < i.Dye.Length; part++)
                {
                    var dye = i.Dye.ToArray();
                    dye[part] = "berry";
                    var dyed = Look(string.Join("/", dye));
                    var changed = Enumerable.Range(0, made.Length / 4).Count(p => !made.AsSpan(p * 4, 4).SequenceEqual(dyed.AsSpan(p * 4, 4)));
                    if (changed < 4) wrong.Add($"{i.Id}: {(part == 0 ? "cloth" : "trim")} changes {changed} pixels");
                }
            }
            _sprite.SetOutfit("own");
            Check(older.Count >= 8 && wrong.Count == 0, $"dyes: {older.Count} older things take a dye, her own top and cloth among them ({(wrong.Count == 0 ? "all" : string.Join("; ", wrong))})");
        }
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
            Check(Art("studded_belt").Contains("own_bottom_hung") && !Art("studded_belt").Contains("own_bottom") && !Art("santa_hat").Contains("own_bottom_hung")
                && Art("ranger_belt", "sailor_bottom").Contains("sailor_bottom_hung") && Clothes.Key(new[] { "studded_belt" }) == "waist=studded_belt",
                "slots: with a belt on, a loincloth hangs from that belt instead of its own");
            Check(Clothes.Items.Where(i => i.Hung != null).ToList() is { Count: 9 } cloths && cloths.All(i => FileAccess.FileExists($"{Clothes.ItemRoot}/{i.Hung}.json")
                && FileAccess.FileExists($"{Clothes.ItemRoot}_silly/{i.Hung}.json")), "slots: every loincloth is drawn without its belt too");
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
            old.SetValue("outfit", "wear", "custom");
            old.SetValue("outfit", "slots", new[] { "head=santa_hat", "face=eyepatch", "neck=none" });
            old.Save(slotFile);
            var plainDay = new DateTime(2026, 7, 15, 12, 0, 0);
            Brain NewBrain()
            {
                var made = new Brain(_desk, _body, new SpeechBubble(_win, Vector2I.Zero, () => Screen), () => ContractState.LoadOrNew(ContractText.Load(), "user://outfit_selftest.json"), Remarks.Load())
                    { RemarkChance = 0, UrgeScale = 0, Now = () => plainDay };
                AddChild(made);
                made.StartOutfits(wardrobe, slotFile);
                return made;
            }
            var b = NewBrain();
            Check(b.OutfitChoice == Outfits.Own && b.MainOutfit == 0 && b.OutfitItems("main1").SequenceEqual(new[] { "santa_hat", "eyepatch" }) && _body.Outfit.Contains("santa_hat"),
                $"outfits: single pieces picked before she had outfits of her own become the first one ({_body.Outfit})");
            b.SetOutfitChoice(Outfits.Auto);
            Check(b.SetOutfitPiece("main2", "head", "witch_hat") && !_body.Outfit.Contains("witch_hat") && b.SetMainOutfit(1) && _body.Outfit == "head=witch_hat" && !b.SetMainOutfit(3),
                $"outfits: a second outfit of her own is made up apart and worn once it is the main one ({_body.Outfit})");
            Check(b.SetOutfitPiece("main2", "neck", "rain_cloak") && b.SetOutfitPiece("main2", "back", "witch_cape") && !b.OutfitItems("main2").Contains("rain_cloak"),
                "slots: a thing of two slots takes both, and losing one of them takes it off altogether");
            Check(!b.SetOutfitPiece("main2", "head", "eyepatch") && !b.SetOutfitPiece("main2", "nowhere", Outfits.Nothing) && !b.SetOutfitPiece("no_such", "head", "santa_hat"),
                "slots: a thing does not go in a slot that is not its own");
            Check(!b.OutfitEdited("christmas") && b.SetOutfitPiece("christmas", "head", "tricorn") && b.OutfitEdited("christmas") && b.OutfitItems("christmas").Contains("tricorn") && !b.OutfitItems("christmas").Contains("santa_hat"),
                "outfits: an event's outfit can be changed");
            Check(b.SetOutfitChoice("christmas") && _body.Outfit.Contains("tricorn"), $"outfits: and is worn as changed ({_body.Outfit})");
            b.QueueFree();
            b = NewBrain();
            Check(b.MainOutfit == 1 && b.OutfitEdited("christmas") && b.OutfitItems("main1").Contains("eyepatch") && _body.Outfit.Contains("tricorn"), "outfits: her outfits, the changes and the main one are saved");
            b.ResetOutfit("christmas");
            Check(!b.OutfitEdited("christmas") && _body.Outfit == "christmas", $"outfits: reset, an event's outfit is as it was made ({_body.Outfit})");
            b.SetOutfitChoice(Outfits.Auto);
            Check(b.SetOutfitPiece("christmas", "head", Outfits.Nothing) && b.SetOutfitPiece("christmas", "head", "santa_hat") && !b.OutfitEdited("christmas"), "outfits: put back by hand, it is no longer marked as changed");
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
        Check(brain.DebugOutfitDay("valentine").Contains("02-14") && brain.OutfitPending == "valentine", "outfits: debug can pretend it is an outfit's day");
        Check(brain.DebugOutfitDay("lunar_lanterns").Contains("pretending") && brain.OutfitWhy.Contains("Lion dancer"), $"outfits: debug can pretend it is the Lantern Festival ({brain.OutfitWhy})");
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
        var sheet = new SettingsWindow();
        var looksUp = false;
        sheet.LookupOn = () => looksUp;
        sheet.SetLookup = on => looksUp = on;
        AddChild(sheet);
        sheet.Open(Screen);
        await Delay(0.4);
        Check(sheet.Showing && sheet.Tab == SettingsWindow.GeneralTab && sheet.HasTab(SettingsWindow.ChatTab) && sheet.LookupTick is { } hidden && !hidden.IsVisibleInTree(),
            "settings: the sheet opens on the General tab, the chat settings wait on their own tab");
        Check(sheet.EffectsTick is { Checked: false } && !Lily.Body.Effects.Light && Lily.Body.Effects.Few(90) == 90, "settings: performance mode is off at first");
        sheet.EffectsTick?.Press();
        Lily.Body.Effects.Light = false;
        Lily.Body.Effects.Load();
        Check(sheet.EffectsTick!.Checked && Lily.Body.Effects.Light && Lily.Body.Effects.Few(90) < 45 && Lily.Body.Effects.Few(1) == 1, "settings: ticked it is on, remembered, and effects are made of fewer bits");
        sheet.EffectsTick.Press();
        Check(!Lily.Body.Effects.Light, "settings: and off again");
        sheet.ShowTab(SettingsWindow.ChatTab);
        Check(sheet.Tab == SettingsWindow.ChatTab && sheet.LookupTick!.IsVisibleInTree(), "settings: the Chat tab shows the chat settings");
        sheet.ShowTab("nonsense");
        Check(sheet.Tab == SettingsWindow.ChatTab, "settings: an unknown tab changes nothing");
        var tickedOff = sheet.LookupTick is { Checked: false };
        sheet.LookupTick?.Press();
        Check(tickedOff && looksUp && sheet.LookupTick!.Checked, "settings: 'she may look things up' is unticked at first, and ticking it switches looking-up on");
        sheet.Close();
        await Delay(0.4);
        Check(!sheet.Visible, "settings: the sheet can be put away");
        sheet.QueueFree();

        // ---- the wardrobe (her character window) ----
        await TestWardrobe(brain);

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

    async Task TestWardrobe(Brain brain)
    {
        const string havePath = "user://wardrobe_selftest_collection.json";
        brain.Collection = new Collection(havePath);
        brain.Collection.Clear();
        brain.Skills = new Skills("user://wardrobe_selftest_skills.json");
        foreach (var skill in brain.Skills.All) brain.Skills.Set(skill.Id, 0);
        brain.DebugOutfitSky("cloudy", 12);              // no weather outfit left over
        var window = new CharacterWindow(brain.Finds, brain.Collection) { Her = brain, Wearer = _sprite };
        AddChild(window);
        window.Open(Screen);
        await Delay(0.2);
        Check(window.Page == CharacterWindow.InventoryPage && window.PageButtons.Values.All(b => b.Visible), "character: it opens on the inventory, with skills and wardrobe beside it");

        window.ShowPage(CharacterWindow.SkillsPage);
        Check(window.SkillRows.Keys.SequenceEqual(new[] { "adventuring", "combat", "cooking", "crafting", "digging", "fishing", "scavenging" }) && window.SkillRows["cooking"].Level.Text == "level 1",
            $"skills: seven of them, all at level 1 to begin with ({string.Join(", ", window.SkillRows.Keys)})");
        for (var i = 0; i < 2; i++) brain.Practise(Skills.Cooking, "dish", 1);
        window.RefreshSkills();
        Check(brain.SkillLevel(Skills.Cooking) > 1 && window.SkillRows["cooking"].Level.Text == $"level {brain.SkillLevel(Skills.Cooking)}" && brain.SkillLevel(Skills.Combat) == 1,
            $"skills: cooking raises cooking and nothing else (level {brain.SkillLevel(Skills.Cooking)})");
        var cooked = brain.SkillXp(Skills.Cooking);
        Check(new Skills("user://wardrobe_selftest_skills.json").Xp(Skills.Cooking) == cooked && cooked > 0, "skills: the experience is saved");
        brain.Practise(Skills.Cooking, "no such act");
        Check(brain.SkillXp(Skills.Cooking) == cooked, "skills: something that is not in the data is worth nothing");

        brain.SetOutfitChoice(Outfits.Auto);
        brain.SetMainOutfit(0);
        brain.ResetOutfit("main1");
        window.ShowPage(CharacterWindow.WardrobePage);
        Check(window.Editing == "main1" && window.OutfitButtons.Count == Brain.MainSets + brain.Wardrobe!.All.Count && window.PartTabs.Count > 5 && window.AutoTick.ButtonPressed
            && !window.MayTick.Visible && window.PreviewPicture != null,
            $"wardrobe: three outfits of her own and every event's, a tab per part with something for it ({window.OutfitButtons.Count} outfits, {window.PartTabs.Count} tabs)");
        var bare = window.PreviewPicture!.GetImage().GetData();
        window.ShowPart("head");
        Check(window.Pieces.Count > 3 && window.Pieces[0].Value == Outfits.Nothing && window.Pieces.Skip(1).All(x => x.Button.GetChildren().OfType<TextureRect>().Any()),
            $"wardrobe: a picture of every hat ({window.Pieces.Count - 1})");
        window.Pieces.First(x => x.Value == "santa_hat").Button.EmitSignal(BaseButton.SignalName.Pressed);
        Check(_body.Outfit == "head=santa_hat" && brain.OutfitItems("main1").Contains("santa_hat") && !window.PreviewPicture!.GetImage().GetData().SequenceEqual(bare),
            $"wardrobe: picking a piece of the main outfit puts it on her and in the preview ({_body.Outfit})");
        window.Edit("main2");
        window.Pieces.First(x => x.Value == "witch_hat").Button.EmitSignal(BaseButton.SignalName.Pressed);
        Check(_body.Outfit == "head=santa_hat" && window.WearButton.Text == "Make main", "wardrobe: another outfit is made up without her wearing it");
        // what she earns sits beside the body parts
        brain.Collection.SetPerk("wings_drake", false);
        window.ShowPart("wings");
        Check(window.CosmeticSlots.Count == 5 && window.PartTabs.ContainsKey("halo") && window.PageButtons.Count == 4,
            $"wardrobe: wings and halo are tabs among the body parts ({window.CosmeticSlots.Count} wings)");
        window.PickCosmetic("wings_angel");
        Check(window.CosmeticText.Contains("to make it:") && window.MakeButton.Visible && window.MakeButton.Disabled && !brain.Collection.HasPerk("wings_angel"),
            $"wardrobe: locked wings show their cost and cannot be made yet ({window.CosmeticText})");
        window.CosmeticSave.EmitSignal(BaseButton.SignalName.Pressed);
        Check(CharacterWindow.MarkedSaving(window.CosmeticSlots["wings_angel"]) && window.CosmeticSlots.Values.Count(CharacterWindow.MarkedSaving) == 1,
            "wardrobe: what she is saving up for has a ribbon on its slot");
        window.CosmeticSave.EmitSignal(BaseButton.SignalName.Pressed);
        Check(!window.CosmeticSlots.Values.Any(CharacterWindow.MarkedSaving), "wardrobe: and loses it again");
        await Delay(0.2);                        // the panel takes its size
        Check(window.GridHeight >= window.GridRows(2), $"wardrobe: with a thing to make picked, two rows of things still show ({window.GridHeight} of {window.GridRows(2)})");
        window.PickCosmetic("wings_drake");
        Check(brain.OutfitCosmetic("main2", "wings") == "wings_drake" && _sprite.WingSet == "" && !window.MakeButton.Visible,
            "wardrobe: wings go into the outfit being changed, not on her while she wears another");
        window.Edit("main1");
        window.PickCosmetic("wings_drake");
        Check(_sprite.WingSet == "wings_drake" && _body.Outfit == "head=santa_hat", $"wardrobe: in the outfit she wears they are on her, beside its other pieces ({_sprite.WingSet})");
        brain.SetMainOutfit(2);
        Check(_sprite.WingSet == "" && !_sprite.WingsShowing, "wardrobe: an outfit without wings takes them off");
        brain.SetMainOutfit(0);
        Check(_sprite.WingSet == "wings_drake", "wardrobe: and they come back with theirs");
        brain.Collection.SetPerk("halo", false);
        window.ShowPart("halo");
        window.PickCosmetic("halo");
        Check(_sprite.HaloShowing && _sprite.WingSet == "wings_drake", "wardrobe: a halo is a piece of an outfit too");
        // a piece of clothing with a recipe is locked until she has made it (the sunglasses stand in for one)
        brain.SetOutfitPiece("main1", "head", Outfits.Nothing);      // (a hat's brim covers them, pushed up on her brow)
        brain.SetOutfitPiece("main1", "face", "sunglasses");
        brain.Finds.SetTestCosmetic("sunglasses", new Finds.Cosmetic("sunglasses", "Sunglasses", "test.", Finds.ClothesSlot, 0,
            new Dictionary<string, int> { ["quartz"] = 2 }, "", "mine."));
        brain.SetMainOutfit(0);                  // (dresses her again)
        Check(!brain.OutfitItems("main1").Contains("sunglasses") && !brain.SetOutfitPiece("main1", "face", "sunglasses"),
            "wardrobe: clothes still to be made are not worn, even where an outfit lists them");
        window.ShowPart("face");
        var plain = window.PreviewPicture!.GetImage().GetData();
        window.Pieces.First(x => x.Value == "sunglasses").Button.EmitSignal(BaseButton.SignalName.Pressed);
        Check(window.CosmeticText.Contains("to make it:") && window.MakeButton.Visible && !window.PreviewPicture!.GetImage().GetData().SequenceEqual(plain)
            && !_body.Outfit.Contains("sunglasses"), $"wardrobe: a locked piece is shown on her to see, with what it takes ({_body.Outfit})");
        brain.SetCosmetic("sunglasses", true);
        Check(!brain.Locked("sunglasses") && brain.OutfitItems("main1").Contains("sunglasses") && _body.Outfit.Contains("sunglasses"),
            $"wardrobe: once made it is hers and she has it on ({_body.Outfit})");
        brain.Collection.DropPerk("sunglasses");
        brain.Finds.SetTestCosmetic("sunglasses", null);
        brain.SetOutfitPiece("main1", "face", Outfits.Nothing);
        // several locked things are tried on together, over tabs, and seen from the side too
        window.ShowPart("face");                // (drawn afresh, now the sunglasses are gone)
        var worn = _body.Outfit;
        var (front, side) = (window.PreviewPicture!.GetImage().GetData(), window.SidePreviewPicture!.GetImage().GetData());
        window.ShowPart("back");
        window.Pieces.First(x => x.Value == "cape_cooking").Button.EmitSignal(BaseButton.SignalName.Pressed);
        window.ShowPart("wings");
        window.PickCosmetic("wings_angel");
        window.ShowPart("head");
        Check(window.Trying.SequenceEqual(new[] { "cape_cooking", "wings_angel" }) && window.ClearTryButton.Visible && _body.Outfit == worn
            && !window.PreviewPicture!.GetImage().GetData().SequenceEqual(front) && !window.SidePreviewPicture!.GetImage().GetData().SequenceEqual(side),
            $"try on: locked things from different tabs stay on, front and side, and not on her ({string.Join(", ", window.Trying)})");
        window.ShowPart("wings");
        window.PickCosmetic("wings_angel");
        Check(window.Trying.SequenceEqual(new[] { "cape_cooking" }), "try on: picking one again takes it off");
        window.ClearTryButton.EmitSignal(BaseButton.SignalName.Pressed);
        Check(window.Trying.Count == 0 && !window.ClearTryButton.Visible && window.PreviewPicture!.GetImage().GetData().SequenceEqual(front)
            && window.SidePreviewPicture!.GetImage().GetData().SequenceEqual(side), "try on: all taken off at once");
        // a skill's cape comes with level 99 in it
        window.ShowPart("back");
        window.Pieces.First(x => x.Value == "cape_cooking").Button.EmitSignal(BaseButton.SignalName.Pressed);
        Check(brain.Locked("cape_cooking") && window.CosmeticText.Length > 0 && !window.MakeButton.Visible && !_body.Outfit.Contains("cape_cooking"),
            $"capes: locked until level 99, and not something to craft ({window.CosmeticText})");
        // the skill's clothes come at level 50, all of that skill and no other
        brain.Skills.Set(Skills.Cooking, brain.Finds.XpFor(50) - 1);
        brain.GrantCapes();
        Check(brain.Locked("chef_toque"), "skill clothes: not one short of level 50");
        brain.Skills.Set(Skills.Cooking, brain.Finds.XpFor(50));
        Check(brain.GrantCapes().Length > 0 && !brain.Locked("chef_toque") && !brain.Locked("chef_clogs") && brain.Locked("miner_helmet") && brain.Locked("cape_cooking"),
            "skill clothes: level 50 in cooking gives the chef's things, not the miner's and not the cape");
        Check(brain.SetOutfitPiece("main1", "head", "chef_toque") && _body.Outfit.Contains("chef_toque"), $"skill clothes: and she can wear them ({_body.Outfit})");
        brain.SetOutfitPiece("main1", "head", Outfits.Nothing);
        Check(brain.Locked("ranger_belt") && !brain.Locked("plain_tee") && !brain.Locked("basic_hoodie"), "waist: no belt without its trousers; the starter tee and the plain hoodie are hers");
        brain.Collection.SetPerk("ranger_trousers", false);
        brain.GrantCompanions();
        Check(!brain.Locked("ranger_belt") && brain.SetOutfitPiece("main1", "waist", "ranger_belt") && _body.Outfit.Contains("ranger_belt"),
            $"waist: the trousers bring their belt, worn in its own slot ({_body.Outfit})");
        brain.SetOutfitPiece("main1", "waist", Outfits.Nothing);
        await TestDyes(brain, window);
        brain.Skills.Set(Skills.Cooking, brain.Finds.XpAtMax - 1);
        brain.GrantCapes();
        Check(brain.Locked("cape_cooking"), "capes: not one short of it");
        brain.Practise(Skills.Cooking, "dish", 1);
        Check(!brain.Locked("cape_cooking") && brain.Locked("cape_fishing") && brain.SetOutfitPiece("main1", "back", "cape_cooking") && _body.Outfit.Contains("cape_cooking"),
            $"capes: the dish that makes 99 gives her the cooking cape, and no other ({_body.Outfit})");
        brain.SetOutfitPiece("main1", "back", Outfits.Nothing);
        brain.Collection.DropPerk("cape_cooking");
        // her separate arms wear what she wears
        var arm = _sprite.Rig!.Arms[3].Sprite;
        var skin = arm.Texture.GetImage().GetData();
        brain.SetOutfitPiece("main1", "arms", "ice_mittens");
        var gloved = !arm.Texture.GetImage().GetData().SequenceEqual(skin);
        brain.SetOutfitPiece("main1", "arms", Outfits.Nothing);
        Check(gloved && arm.Texture.GetImage().GetData().SequenceEqual(skin), "wardrobe: the bow's arm wears the mittens, and loses them again");
        brain.ResetOutfit("main2");
        window.ShowPart("halo");
        brain.SetOutfitPiece("main1", "halo", Outfits.Nothing);
        brain.SetOutfitPiece("main1", "wings", Outfits.Nothing);
        window.Edit("main2");
        window.ShowPart("head");
        window.Pieces.First(x => x.Value == "witch_hat").Button.EmitSignal(BaseButton.SignalName.Pressed);
        window.WearButton.EmitSignal(BaseButton.SignalName.Pressed);
        Check(brain.MainOutfit == 1 && _body.Outfit == "head=witch_hat" && window.OutfitButtons["main2"].Text.Contains("(main)"), "wardrobe: 'Make main' puts it on");
        window.Edit("pirate");
        Check(window.MayTick.Visible && window.ResetButton.Disabled && window.WearButton.Text == "Wear now", "wardrobe: an event's outfit can be worn now or opted out of");
        window.WearButton.EmitSignal(BaseButton.SignalName.Pressed);
        Check(_body.Outfit == "pirate" && window.WearButton.Text == "Take it off", "wardrobe: 'Wear now' puts it on whatever the day");
        window.WearButton.EmitSignal(BaseButton.SignalName.Pressed);
        window.ShowPart("face");
        window.Pieces[0].Button.EmitSignal(BaseButton.SignalName.Pressed);
        Check(brain.OutfitEdited("pirate") && !window.ResetButton.Disabled && _body.Outfit == "head=witch_hat", "wardrobe: changed without the eyepatch, and marked");
        window.ResetButton.EmitSignal(BaseButton.SignalName.Pressed);
        Check(!brain.OutfitEdited("pirate") && brain.OutfitItems("pirate").Contains("eyepatch"), "wardrobe: 'Reset' brings the eyepatch back");
        window.MayTick.ButtonPressed = false;
        Check(!brain.OutfitAllowed("pirate"), "wardrobe: unticking opts out of the event's outfit");
        brain.SetOutfitAllowed("pirate", true);
        window.AutoTick.ButtonPressed = false;
        Check(brain.OutfitChoice == Outfits.Own, "wardrobe: she can be told not to dress for the day");
        window.AutoTick.ButtonPressed = true;
        brain.SetOutfitChoice(Outfits.Auto);
        brain.SetMainOutfit(0);
        brain.ResetOutfit("main1");
        brain.ResetOutfit("main2");
        window.Close();
        window.QueueFree();
        brain.Collection.Clear();
    }

    /// <summary>The colour rows of the wardrobe: per piece and per outfit, kept, undone, and all in view.</summary>
    async Task TestDyes(Brain brain, CharacterWindow window)
    {
        byte[] Seen() => window.PreviewPicture!.GetImage().GetData();
        byte[] OnHer() => _sprite.FrameImage("idle", 0).GetData();
        bool Has(byte[] px, string swatch) => Dyes.Tones(swatch)[1] is var c
            && Enumerable.Range(0, px.Length / 4).Any(i => px[i * 4 + 3] > 1 && px[i * 4] == c.R8 && px[i * 4 + 1] == c.G8 && px[i * 4 + 2] == c.B8);
        string Where(byte[] px, string swatch) => Dyes.Tones(swatch)[1] is var c && _sprite.FrameImage("idle", 0).GetWidth() is var w
            ? string.Join(" ", Enumerable.Range(0, px.Length / 4).Where(i => px[i * 4 + 3] > 1 && px[i * 4] == c.R8 && px[i * 4 + 1] == c.G8 && px[i * 4 + 2] == c.B8).Take(6).Select(i => $"{i % w},{i / w}")) : "";
        void Pick(string id) => window.Pieces.First(x => x.Value == id).Button.EmitSignal(BaseButton.SignalName.Pressed);
        void Dye(int row, string swatch) => window.DyeButtons[row][swatch].EmitSignal(BaseButton.SignalName.Pressed);
        string? Top(string outfit) => brain.OutfitItems(outfit).FirstOrDefault(i => Clothes.Find(i)?.Slots.Contains("top") == true);

        window.Edit("main1");
        window.ShowPart("head");
        Check(!window.DyesShown, "dyes: no colour rows while nothing on the tab can be dyed");
        window.ShowPart("top");
        Pick("gold_bikini_top");
        await Delay(0.1);
        Check(Top("main1") == "gold_bikini_top" && !window.DyesShown && Has(OnHer(), "gold") && !brain.SetDye("main1", "gold_bikini_top", 0, "navy"), "dyes: the gold bikini is gold and stays so");
        Pick("bikini_top");
        Dye(0, "pink");
        Check(Top("main1") == "bikini_top:pink/white" && Has(OnHer(), "pink"), $"dyes: the white one takes a dye ({Top("main1")})");

        // her own top and cloth (without the wings and halo she has from the checks before)
        brain.SetOutfitPiece("main1", "wings", Outfits.Nothing);
        brain.SetOutfitPiece("main1", "halo", Outfits.Nothing);
        Pick(Outfits.Nothing);
        await Delay(0.1);
        var own = OnHer();
        Check(Top("main1") == null && window.DyeRowsShown == 1 && window.PieceText.Contains("teal"), $"dyes: her own top has a row for its cloth, teal ({window.PieceText})");
        Dye(0, "berry");
        var berry = OnHer();
        Check(Top("main1") == "own_top:berry" && !berry.SequenceEqual(own) && Has(berry, "berry") && window.PieceText.Contains("berry"), $"dyes: and is dyed ({Top("main1")})");
        window.ShowPart("bottom");
        await Delay(0.1);
        Check(window.DyeRowsShown == 2 && window.PieceText.Contains("teal and mustard"), $"dyes: her cloth has both ({window.PieceText})");
        Dye(0, "navy");
        Check(brain.OutfitItems("main1").Contains("own_bottom:navy/mustard") && !Has(OnHer(), "teal") && new[] { 0, 3, 6 }.All(f => !Has(_sprite.FrameImage("walk_side", f).GetData(), "teal")) && new[] { 0, 3, 6 }.Any(f => Has(_sprite.FrameImage("walk_side", f).GetData(), "navy")), $"dyes: with both dyed no teal is left on her ({string.Join(",", brain.OutfitItems("main1"))}; {Where(OnHer(), "teal")})");
        brain.SetOutfitPiece("main1", "waist", "basic_belt");
        Check(Has(OnHer(), "navy") && !Has(OnHer(), "teal"), "dyes: hung from a belt the cloth keeps its dye");
        brain.SetOutfitPiece("main1", "waist", Outfits.Nothing);
        window.ShowPart("top");
        Pick("basic_ringer");
        Pick(Outfits.Nothing);
        Check(Top("main1") == "own_top:berry" && OnHer() is var back && Has(back, "berry"), $"dyes: taken off and on again it is as it was dyed ({Top("main1")})");
        window.Undo();
        window.Undo();
        window.ShowPart("bottom");
        window.Undo();
        window.Undo();
        Check(Top("main1") == null && OnHer().SequenceEqual(own), $"dyes: undone, she is in her own teal again ({string.Join(",", brain.OutfitItems("main1"))})");
        window.ShowPart("top");
        Dye(0, "berry");
        Dye(0, "teal");
        Check(brain.OutfitItems("main1").Count == 0 && OnHer().SequenceEqual(own), $"dyes: dyed back to teal it is not listed any more ({string.Join(",", brain.OutfitItems("main1"))})");

        Pick("basic_hoodie");
        await Delay(0.2);
        Check(window.DyesShown && window.DyeButtons.Count == 2 && window.DyeButtons.All(r => r.Count == Dyes.Names.Count) && window.PieceText.Contains("sage"),
            $"dyes: a hoodie brings a row for its cloth and one for its trim ({window.PieceText})");
        Check(window.DyeWidth.Need <= window.DyeWidth.Room && window.GridHeight >= window.GridRows(2), $"dyes: the rows fit, with two rows of things above ({window.DyeWidth}, {window.GridHeight} of {window.GridRows(2)})");
        var (sparkles, steps, asMade) = (_body.OutfitSparkles, window.UndoSteps, Seen());
        var took = System.Diagnostics.Stopwatch.StartNew();
        Dye(0, "berry");
        took.Stop();
        Dye(1, "black");
        Check(Top("main1") == "basic_hoodie:berry/black" && Has(Seen(), "berry") && !Has(Seen(), "sage") && Has(OnHer(), "berry") && !Has(OnHer(), "sage")
            && _body.Wears("basic_hoodie") && _body.OutfitSparkles == sparkles && window.PieceText.Contains("berry and black"),
            $"dyes: a click dyes it in the preview and on her, without a sparkle ({_body.Outfit}, {took.ElapsedMilliseconds} ms a click)");
        Check(window.SidePreviewPicture!.GetImage().GetData() is var side && Has(side, "berry") && Dyes.Undyed(side) == 0, "dyes: from the side as well");
        Check(new[] { "walk_side", "sitA", "climb" }.All(a => !_sprite.HasAnimation(a) || Dyes.Undyed(_sprite.FrameImage(a, 0).GetData()) == 0 && Has(_sprite.FrameImage(a, 0).GetData(), "berry")), "dyes: in her other poses too");

        window.Edit("main2");
        Pick("basic_hoodie");
        Check(Top("main2") == "basic_hoodie" && Top("main1") == "basic_hoodie:berry/black", "dyes: the same piece in another outfit keeps its own colours");
        Dye(0, "navy");
        window.Edit("main1");
        Check(Top("main2") == "basic_hoodie:navy/cream" && Top("main1") == "basic_hoodie:berry/black" && Has(Seen(), "berry"), $"dyes: and is dyed by itself ({Top("main2")})");

        Pick("basic_ringer");
        Check(Top("main1") == "basic_ringer" && window.PieceText.Contains("white and teal"), "dyes: another piece comes in its own colours");
        Pick("basic_hoodie");
        Check(Top("main1") == "basic_hoodie:berry/black", "dyes: put back on, the hoodie is as it was dyed");

        const string file = "user://wardrobe_selftest_dyes.cfg";
        var again = brain.SavedOutfits(file);
        Check(again.TryGetValue("main1", out var kept) && kept.Contains("basic_hoodie:berry/black") && again.TryGetValue("main2", out var other) && other.Contains("basic_hoodie:navy/cream"),
            $"dyes: saved with each outfit ({string.Join("; ", again.Select(o => $"{o.Key}: {string.Join(",", o.Value)}"))})");

        while (window.UndoSteps > steps) window.Undo();
        Check(Top("main1") == "basic_hoodie" && Top("main2") == null && Seen().SequenceEqual(asMade) && Has(OnHer(), "sage"),
            "dyes: undo takes the colours back one by one, on her too");
        Dye(0, "sage");
        Check(window.UndoSteps == steps, "dyes: the colour it has already is no change");
        Check(!brain.SetDye("main1", "basic_hoodie", 0, "no such colour") && !brain.SetDye("main1", "santa_hat", 0, "navy") && Clothes.Find("basic_hoodie:berry") == null,
            "dyes: an unknown colour, or a piece that is not in the outfit, is refused");
        brain.SetOutfitPiece("main1", "top", Outfits.Nothing);
        brain.SetOutfitPiece("main2", "top", Outfits.Nothing);
        window.Edit("main1");
    }
}
