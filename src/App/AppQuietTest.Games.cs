using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;
using Lily.Platform;

namespace Lily.App;

// What kind of game is in front (game_tags.json, GameProfiles.cs): Steam tags -> our tags -> favoured finds, the Steam library
// recognised from its manifest files, a one-time look-up that only runs with the user's tick (and only sends the app id),
// a cache of what she learned, and a guess for what is not Steam.
public partial class AppQuietTest
{
    async Task TestGames()
    {
        var tags = GameTags.Load();
        var finds = Finds.Load();

        // the dictionary: Steam user tags vote for our tags, the strongest few are kept
        var mining = tags.FromSteam(new Dictionary<string, int> { ["Mining"] = 900, ["Crafting"] = 700, ["Survival"] = 500, ["Action"] = 300, ["Indie"] = 200 });
        Check(mining.Count is > 0 and <= 4 && mining[0] == "mining" && mining.Contains("ore") && !mining.Contains("fantasy"), $"games: Steam tags become ours ({string.Join(", ", mining)})");
        var favours = tags.Favours(finds, mining);
        Check(favours.Contains("coal") && favours.Contains("diamond") && favours.Contains("gold_nugget") && favours.Count <= tags.MaxFavours
                && favours.All(id => finds.ById(id) is { Made: false }) && !favours.Contains("crown"),
            $"games: a mining game favours ores and gems and never a weapon ({favours.Count} finds)");
        var zelda = tags.FromSteam(new Dictionary<string, int> { ["Adventure"] = 800, ["Fantasy"] = 700, ["Exploration"] = 500 });
        Check(tags.Favours(finds, zelda).Contains("small_key") && tags.Favours(finds, zelda).Contains("heart_container") && !tags.Favours(finds, zelda).Contains("coal"), "games: an adventure game favours keys and hearts, not coal");
        Check(tags.FromSteam(new Dictionary<string, int>()).Count == 0 && tags.FromSteam(new Dictionary<string, int> { ["Spreadsheets"] = 5 }).Count == 0, "games: no tags she knows, no tags");

        // what is a game: emulators and library folders; a guess from the words
        Check(tags.IsEmulator("Project64") && !tags.IsEmulator("chrome") && tags.IsGameFolder(@"C:\Games\Steam\steamapps\common\X\x.exe") && tags.IsGameFolder("D:/Epic Games/Fortnite/f.exe")
                && !tags.IsGameFolder(@"C:\Program Files\Mozilla Firefox\firefox.exe") && tags.IsNotGame("wallpaper64"),
            "games: emulators and game folders are told apart from other programs");
        Check(tags.IsSoftware("Utilities, Software Training") && !tags.IsSoftware("Action, Indie") && !tags.IsSoftware(""), "games: Steam's software genres mean it is not a game");
        Check(tags.Guess("Banjo-Kazooie - Project64", "").Contains("platformer") && tags.Guess("Dragon Quest XI", "dq11").Contains("dragon") && tags.Guess("Untitled", "x").Count == 0,
            "games: the words of a title give a guess");

        // a favoured category weighs more: a game that favours keepsakes digs up more of them
        var rng = new Random(7);
        int Keepsakes(IReadOnlyCollection<string>? liked) => Enumerable.Range(0, 3000).Count(_ => finds.Pick(() => rng.NextSingle(), liked)?.Category == "keepsake");
        var plain = Keepsakes(null);
        var liked = Keepsakes(tags.Favours(finds, zelda));
        Check(liked > plain * 1.3, $"games: favoured keepsakes come up more often ({plain} -> {liked} of 3000)");

        // Steam's manifest files say which game a program is
        var root = System.IO.Path.Combine(System.IO.Path.GetTempPath(), "lily_steam_test_" + Guid.NewGuid().ToString("N"));
        var library = System.IO.Path.Combine(root, "steamapps");
        System.IO.Directory.CreateDirectory(System.IO.Path.Combine(library, "common", "Cool Game"));
        void Manifest(int id, string name, string dir)
        {
            System.IO.File.WriteAllText(System.IO.Path.Combine(library, $"appmanifest_{id}.acf"), $"\"AppState\"\n{{\n\t\"appid\"\t\t\"{id}\"\n\t\"name\"\t\t\"{name}\"\n\t\"installdir\"\t\t\"{dir}\"\n}}\n");
            SteamManifests.Forget();                                // (a library is read again at most every 30 seconds otherwise)
        }
        Manifest(4242, "Cool Game", "Cool Game");
        string Exe(string dir, string exe) => System.IO.Path.Combine(library, "common", dir, exe);
        try
        {
            SteamManifests.Forget();
            var app = SteamManifests.FromPath(Exe("Cool Game", "cool.exe"));
            Check(app is { Id: 4242, Name: "Cool Game" }, $"games: Steam's own manifest names the game ({app?.Id} {app?.Name})");
            Check(SteamManifests.FromPath(Exe("Nothing Here", "x.exe")) == null && SteamManifests.FromPath(@"C:\Program Files\Firefox\firefox.exe") == null && SteamManifests.FromPath("") == null,
                "games: a program outside a library, or with no manifest, is no Steam game");

            // the one-time look-up: only with the tick, only the app id, kept
            var cache = new GameProfileCache("user://game_profiles_selftest.json");
            cache.Clear();
            cache = new GameProfileCache("user://game_profiles_selftest.json");
            var shelf = new GameLookupFake();
            shelf.Apps[4242] = new SteamAppTags("Cool Game", "Action, Indie", new Dictionary<string, int> { ["Mining"] = 1000, ["Crafting"] = 800, ["Sandbox"] = 600 });
            var allowed = false;
            var learned = new List<string>();
            var profiles = new GameProfiles(tags, cache) { Lookup = shelf, MayLookUp = () => allowed };
            profiles.Learned += learned.Add;
            var cool = new WindowInfo("Cool Game", "cool", Exe("Cool Game", "cool.exe"));
            Check(profiles.IsGame(cool) && !profiles.IsGame(new WindowInfo("Budget.xlsx - Excel", "EXCEL")), "games: a program in a Steam library is a game");
            var first = profiles.Resolve(cool, finds);
            await Delay(0.05);
            Check(first is { Source: "guess" } && shelf.Asked.Count == 0 && cache.Count == 0, "games: without the tick nothing is looked up, she guesses");
            allowed = true;
            profiles.Resolve(cool, finds);
            profiles.Resolve(cool, finds);
            await Delay(0.1);
            Check(shelf.Asked.SequenceEqual(new[] { 4242 }) && learned.SequenceEqual(new[] { "steam:4242" }) && cache.Get("steam:4242") is { Source: "steam", Tags.Length: > 0 },
                $"games: with the tick she asks once, with the app id only ({string.Join(",", shelf.Asked)}), and keeps the answer");
            var known = profiles.Resolve(cool, finds);
            Check(known is { Source: "steam" } && known.Tags[0] == "mining" && known.Boost == tags.Boost && known.Luck == tags.Luck && known.Favours.Contains("coal") && shelf.Asked.Count == 1,
                "games: what she learned is used from then on, without asking again");
            Check(new GameProfileCache("user://game_profiles_selftest.json").Get("steam:4242") is { Tags.Length: > 0 }, "games: and it is kept in her folder for the next time");

            // a failed look-up is tried again later, not at once
            Manifest(777, "Odd Game", "Odd Game");
            System.IO.Directory.CreateDirectory(System.IO.Path.Combine(library, "common", "Odd Game"));
            shelf.Fails = true;
            var odd = new WindowInfo("Odd Game", "odd", Exe("Odd Game", "odd.exe"));
            profiles.Resolve(odd, finds);
            await Delay(0.1);
            profiles.Resolve(odd, finds);
            await Delay(0.05);
            Check(shelf.Asked.Count == 2 && cache.Get("steam:777") == null && profiles.LastNote.Contains("failed") && profiles.Resolve(odd, finds) is { Source: "guess" },
                $"games: no network: she guesses and waits before trying again ({profiles.LastNote})");
            shelf.Fails = false;
            shelf.Apps[777] = new SteamAppTags("Odd Game", "RPG", new Dictionary<string, int> { ["Dragons"] = 500, ["Fantasy"] = 400 });
            profiles.Today = () => DateTime.UtcNow.AddMinutes(tags.RetryMinutes + 1);
            profiles.Resolve(odd, finds);
            await Delay(0.1);
            Check(cache.Get("steam:777") is { Tags.Length: > 0 } && profiles.Resolve(odd, finds)!.Tags.Contains("dragon"), "games: after the wait she asks again and learns it");
            profiles.Today = () => DateTime.UtcNow;

            // a Steam app that is no game
            Manifest(888, "Paint Tool", "Paint Tool");
            System.IO.Directory.CreateDirectory(System.IO.Path.Combine(library, "common", "Paint Tool"));
            shelf.Apps[888] = new SteamAppTags("Paint Tool", "Utilities, Design & Illustration", new Dictionary<string, int> { ["Utilities"] = 100 });
            var paint = new WindowInfo("Paint Tool", "paint", Exe("Paint Tool", "paint.exe"));
            profiles.Resolve(paint, finds);
            await Delay(0.1);
            Check(profiles.Resolve(paint, finds) == null && !profiles.IsGame(paint), "games: a Steam app that is software is no game to her");

            // an entry by hand is never overwritten
            Manifest(999, "Mine Game", "Mine Game");
            System.IO.Directory.CreateDirectory(System.IO.Path.Combine(library, "common", "Mine Game"));
            cache.Put("steam:999", new GameProfileCache.Entry("Mine Game", new[] { "dragon" }, GameProfileCache.Manual, "2026-12-21"));
            shelf.Apps[999] = new SteamAppTags("Mine Game", "Action", new Dictionary<string, int> { ["Mining"] = 100 });
            var mine = profiles.Resolve(new WindowInfo("Mine Game", "mine", Exe("Mine Game", "mine.exe")), finds);
            await Delay(0.1);
            Check(mine is { Source: "manual" } && mine.Favours.Contains("dragon_toy") && !shelf.Asked.Contains(999), "games: a hand-made entry wins and is not looked up");

            // emulators have no app id: a guess from the title
            var banjo = profiles.Resolve(new WindowInfo("Banjo-Kazooie - Project64 3.0", "Project64"), finds);
            Check(banjo is { Source: "guess" } && banjo.Boost == tags.GuessBoost && banjo.Favours.Contains("gold_note") && !shelf.Asked.Contains(0), $"games: an emulator's game is guessed from its title ({string.Join(", ", banjo?.Tags ?? new List<string>())})");
            Check(profiles.Resolve(new WindowInfo("Cats - Firefox", "firefox", @"C:\Program Files\Mozilla Firefox\firefox.exe"), finds) == null
                && profiles.Resolve(new WindowInfo("Wallpaper Engine", "wallpaper64", Exe("Cool Game", "wallpaper64.exe")), finds) == null, "games: a browser is no game, nor is a tool in a game folder");

            // in the Brain: the game in front sets her digging, a hand-written entry still wins, the look-up result arrives later
            var state = ContractState.LoadOrNew(ContractText.Load(), "user://games_selftest.json");
            state.Signed = true;
            state.Ticks["games"] = false;
            var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => Screen);
            AddChild(bubble);
            var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { RemarkChance = 0, UrgeScale = 0, Games = profiles };
            AddChild(brain);
            await Delay(0.05);
            var window = _desk.Open(new DesktopRect(300, 300, 800, 500));
            _desk.SetInfo(window, "Cool Game", "cool", cool.Path);
            _desk.Focus(window);
            Check(_body.DigBoost == 1 && brain.FrontGame == null, "games: without Clause 4 the game in front makes no difference");
            state.Ticks["games"] = true;
            _desk.Focus(Lily.Platform.WindowId.None);
            _desk.Focus(window);
            Check(brain.FrontGame is { Source: "steam" } && _body.DigBoost == tags.Boost, $"games: a game with known tags makes her dig more often (x{_body.DigBoost})");
            _desk.SetInfo(window, "Minecraft 1.21", "javaw");
            _desk.Focus(Lily.Platform.WindowId.None);
            _desk.Focus(window);
            Check(brain.FrontGame == null && _body.DigBoost > finds.GameBoost && _body.DigBoost != tags.Boost, "games: a hand-written game in finds.json is used first");
            _desk.SetInfo(window, "Dragon Quest VIII - Dolphin 2412", "Dolphin");
            _desk.Focus(Lily.Platform.WindowId.None);
            _desk.Focus(window);
            Check(brain.FrontGame is { Source: "guess" } && brain.FrontGame.Tags.Contains("dragon") && _body.DigBoost == tags.GuessBoost, $"games: an emulator's game she only guesses at digs a little less (x{_body.DigBoost})");
            _desk.SetInfo(window, "Banjo-Kazooie - Project64 3.0", "Project64");
            _desk.Focus(Lily.Platform.WindowId.None);
            _desk.Focus(window);
            Check(brain.FrontGame == null && _body.DigBoost >= finds.GameBoost, "games: a game with a hand-written entry still uses that, even in an emulator");
            _desk.SetInfo(window, "notes.txt - Notepad", "notepad");
            _desk.Focus(Lily.Platform.WindowId.None);
            _desk.Focus(window);
            Check(brain.FrontGame == null && _body.DigBoost == 1, "games: any other window is nothing special");

            Manifest(5150, "Late Game", "Late Game");
            System.IO.Directory.CreateDirectory(System.IO.Path.Combine(library, "common", "Late Game"));
            shelf.Apps[5150] = new SteamAppTags("Late Game", "Adventure", new Dictionary<string, int> { ["Pirates"] = 900, ["Underwater"] = 700 });
            _desk.SetInfo(window, "Late Game", "late", Exe("Late Game", "late.exe"));
            _desk.Focus(Lily.Platform.WindowId.None);
            _desk.Focus(window);
            Check(brain.FrontGame is { Source: "guess" } && _body.DigBoost == tags.GuessBoost, "games: a new game is guessed at first");
            await Delay(0.15);
            Check(brain.FrontGame is { Source: "steam" } && brain.FrontGame.Tags.Contains("sea") && _body.DigBoost == tags.Boost, $"games: when the look-up is done the game in front is looked at again ({profiles.LastNote})");

            brain.Games = null;
            _desk.Close(window);
            brain.QueueFree();
            bubble.QueueFree();
            cache.Clear();
        }
        finally
        {
            try { System.IO.Directory.Delete(root, true); } catch (Exception) { }
            SteamManifests.Forget();
        }
    }
}
