using System;
using System.Linq;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;
using Lily.Intro;
using Lily.Platform;

namespace Lily.App;

public partial class AppMain : Node
{
    IDesktopSensor? _sensor;
    LedgeSensor? _ledges;
    ElementLookupWindows? _lookup;
    readonly LedgeDebug _ledgeDebug = new();
    BodyController? _body;
    ContractWindow? _contract;
    SpeechBubble? _bubble;
    IntroDirector? _intro;
    Brain? _brain;
    bool _wrapUpHandled;      // the Brain says the closing words after signing and then lets her roam
    CrystalTransit? _transit;
    AppTray? _tray;
    Window? _lilyWin;
    long _lilyHandle;
    BodySprite? _lilySprite;
    int _homeScreen;                          // the screen she started on: the scroll opens there

    /// <summary>Opens the contract scroll on the screen she is on.</summary>
    void OpenContract()
    {
        if (_contract == null) return;
        _contract.Open(DisplayServer.ScreenGetUsableRect(_homeScreen));
    }

    // ---- debug actions: wipe the contract, replay the intro, reset everything ----

    /// <summary>Debug: the contract is wiped (signed or not) and its file deleted; she stops using what it allowed.</summary>
    string ClearContract()
    {
        if (_contract == null) return "no contract window in this mode";
        if (_intro is { Done: false }) return "the intro is running: let it finish first";
        _contract.ClearAll();
        _bubble?.Fade();
        _brain?.Refresh();
        return "contract cleared: boxes blank, signature gone, file deleted";
    }

    /// <summary>Debug: runs the intro now. As a preview it writes nothing and leaves the contract alone.</summary>
    string StartIntro(bool preview)
    {
        if (_contract == null || _bubble == null || _body == null || _sensor == null || _lilyWin == null || _lilySprite == null) return "the intro needs the normal mode (not --idle)";
        if (_intro is { Done: false }) return "the intro is already running";
        _intro?.QueueFree();
        _bubble.Fade();
        _intro = new IntroDirector(_lilyWin, _lilyHandle, _sensor, _body, _lilySprite, _bubble, () => _body!.UsableRect(), IntroText.Load(), preview: preview);
        AddChild(_intro);
        var intro = _intro;
        _intro.Finished += () =>
        {
            if (ContractState.Exists()) return;
            _body.StayNear(intro.SpotX);                      // she stays by while the scroll is read: roaming begins when it is signed or put away
            OpenContract();
        };
        _intro.Start();
        return preview ? "intro started (preview: nothing is saved)" : "intro started";
    }

    /// <summary>Debug: back to a first start: the contract wiped and the intro's progress forgotten (the roaming setting stays), then the intro runs.</summary>
    string ResetEverything()
    {
        if (_intro is { Done: false }) return "the intro is running: let it finish first";
        ClearContract();
        var cfg = new ConfigFile();
        cfg.Load(IntroDirector.DefaultSettings);
        if (cfg.HasSection("intro")) cfg.EraseSection("intro");
        cfg.Save(IntroDirector.DefaultSettings);
        return "reset done; " + StartIntro(false);
    }

    /// <summary>The headless check of talking with her: starts the real helper program, asks, prints her answer and the timings, quits.</summary>
    async void ChatAsk(string questions, string[] args)
    {
        var settings = Lily.Chat.ChatSettings.Load();
        var folder = args.FirstOrDefault(a => a.StartsWith("--chatfolder="));
        if (folder != null) settings.Folder = folder["--chatfolder=".Length..];
        var use = args.FirstOrDefault(a => a.StartsWith("--chatuse="));
        if (use != null) settings.Use = use.EndsWith("processor") ? Lily.Chat.ChatSettings.Processor : Lily.Chat.ChatSettings.Graphics;
        var model = args.FirstOrDefault(a => a.StartsWith("--chatmodel="));
        if (model != null) settings.Model = model["--chatmodel=".Length..];
        if (args.Contains("--chatsave")) settings.Save();     // keep the folder, model and graphics/processor choice of this run
        var mood = args.FirstOrDefault(a => a.StartsWith("--chatmood="))?["--chatmood=".Length..] ?? "cheeky";
        var config = Lily.Chat.ChatConfig.Load();
        var helper = new Lily.Chat.ModelHelper(settings, config);
        TreeExiting += helper.Dispose;
        var brain = new Lily.Chat.ChatBrainOpenAi(helper) { MaxTokens = config.MaxTokens, Temperature = config.Temperature, ReplyTimeoutSeconds = config.ReplyTimeoutSeconds };
        var director = new Lily.Chat.ChatDirector(brain, Lily.Chat.Persona.Load()) { Mood = () => mood, HistoryTurns = config.HistoryTurns };
        if (args.Contains("--chatlookup"))      // with real look-ups (the search words go to the encyclopedia)
        {
            director.Lookup = new Lily.Chat.LookupWikipedia { Api = config.LookupApi, Articles = config.LookupArticles, Budget = config.LookupBudget };
            director.MayLookUp = () => true;
            director.LookupChooser = config.LookupChooser;
            director.LookupIntro = config.LookupIntro;
        }
        var failed = false;
        // --chatremarks: each "question" is a window, "title::program": what she would say about it, then quit
        if (args.Contains("--chatremarks"))
        {
            brain.MaxTokens = config.RemarkMaxTokens;
            brain.Temperature = config.RemarkTemperature;
            var writer = new Lily.Chat.RemarkWriter(brain, config, () => true);
            var remarks = Remarks.Load();
            foreach (var window in questions.Split('|', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries))
            {
                var parts = window.Split("::");
                var info = new WindowInfo(parts[0], parts.Length > 1 ? parts[1] : "");
                var name = remarks.Name(info).Name;
                var kind = remarks.ForWindow(info)?.What ?? "";
                var started = Time.GetTicksMsec();
                var line = await writer.WriteAsync(new Lily.Chat.RemarkAsk(name.Length > 0 ? name : info.Title, info.Program, kind, mood, "big one"), default);
                GD.Print($"CHAT window \"{info.Title}\" / {info.Program}  [name: {name} | {kind}]  ({(Time.GetTicksMsec() - started) / 1000.0:0.0} s)");
                GD.Print($"CHAT   {line ?? "(nothing usable)"}");
                if (line == null) failed = true;
            }
            helper.Stop();
            GetTree().Quit(failed ? 1 : 0);
            return;
        }
        // several questions, one conversation: separated by |
        foreach (var question in questions.Split('|', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries))
        {
            var started = Time.GetTicksMsec();
            ulong first = 0;
            void OnWriting(string _) { if (first == 0) first = Time.GetTicksMsec(); }
            director.Writing += OnWriting;
            var turn = await director.Ask(question);
            director.Writing -= OnWriting;
            var total = (Time.GetTicksMsec() - started) / 1000.0;
            GD.Print($"CHAT you: {question}");
            if (turn == null) { GD.Print("CHAT (nothing was asked)"); failed = true; continue; }
            if (director.LastLookupQuery.Length > 0) GD.Print($"CHAT looked up: \"{director.LastLookupQuery}\" -> {(turn.Source.Length > 0 ? turn.Source : director.LastLookupTrouble.Length > 0 ? "failed: " + director.LastLookupTrouble : "nothing found")}");
            if (args.Contains("--chatfacts") && director.LastLookup != null) foreach (var p in director.LastLookup.Pieces) GD.Print($"CHAT fact: [{p.Title}, {p.Section}] {p.Text}");
            GD.Print($"CHAT lily: {turn.Answer.Replace('\n', '/')}");
            if (!turn.Ok) { GD.Print($"CHAT problem: {turn.Problem}: {turn.Hint}"); failed = true; }
            GD.Print($"CHAT time: first words after {(first == 0 ? total : (first - started) / 1000.0):0.0} s, done after {total:0.0} s; {helper.Status}");
        }
        helper.Stop();
        GetTree().Quit(failed ? 1 : 0);
    }

    public override void _Ready()
    {
        var args = OS.GetCmdlineUserArgs();
        // --chatask="a question": the real language model answers on the console, then the program quits. Run it with --headless:
        // it shows nothing and none of her windows are set up. --chatfolder=<folder>, --chatmodel=<file>, --chatuse=processor and --chatmood=<mischief choice> override the settings for the run (--chatsave keeps them).
        var chatAsk = args.FirstOrDefault(a => a.StartsWith("--chatask="));
        if (chatAsk != null)
        {
            ChatAsk(chatAsk["--chatask=".Length..], args);
            return;
        }
        // --inventoryshot=<folder>: only her inventory, with made-up things, saved as pictures of two of its tabs; then quits
        var inventoryShot = args.FirstOrDefault(a => a.StartsWith("--inventoryshot="));
        if (inventoryShot != null)
        {
            InventoryShot(inventoryShot["--inventoryshot=".Length..]);
            return;
        }
        var quietTest = args.Contains("--selftest");        // everyday test: pretend desktop, run it with --headless
        // real windows and the real mouse, only when a change needs it: --desktoptest=clickthrough,carry,perch (or all)
        var desktopArg = args.FirstOrDefault(a => a.StartsWith("--desktoptest"));
        var desktopTest = desktopArg != null;
        var selfTest = quietTest || desktopTest;
        var idle = args.Contains("--idle");

        // The window is hidden until she is placed and has drawn a few frames: before that the engine shows its (not yet
        // transparent) window as a white box in the middle of the screen or in a corner.
        var fake = quietTest ? new DesktopSensorFake() : null;
        // ledges inside program windows are laid over the platform's sensor: to her they are more top edges to stand on
        IDesktopSensor platform = fake != null ? fake : new DesktopSensorWindows();
        _ledges = new LedgeSensor(platform);
        var layouts = LedgeLayouts.Load();
        if (fake == null)
        {
            // ledges that sit on a part of a program's interface: a helper program finds the parts (kinds and rectangles only)
            var ledges = _ledges;
            _lookup = new ElementLookupWindows(id => platform.TryGetBounds(id, out var b) ? b : null);
            _lookup.Foreground = () => platform.GetForeground();
            _lookup.Changed += ledges.Refresh;
            platform.ForegroundChanged += _lookup.Touch;
            platform.WindowGone += _lookup.Forget;
            layouts.Lookup = _lookup;
            TreeExiting += _lookup.Dispose;
        }
        _ledges.Sources.Add(layouts);
        _ledges.Sources.Add(_ledgeDebug);
        _sensor = _ledges;
        var handle = fake == null ? DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle) : 0;
        if (fake == null)
        {
            // The project starts the window minimized, so the engine shows no window while the game loads. Hide it, then take it
            // out of the minimized state (that would show it) and hide it again straight away.
            _sensor.SetOverlayVisible(handle, false);
            DisplayServer.WindowSetMode(DisplayServer.WindowMode.Windowed);
            _sensor.SetOverlayVisible(handle, false);
        }

        var win = GetWindow();
        _lilyWin = win;
        _lilyHandle = handle;
        win.Borderless = true;
        win.AlwaysOnTop = true;
        win.Transparent = true;
        win.TransparentBg = true;
        if (fake == null)
        {
            OverlayWindow.LetClicksThrough = _sensor.LetClicksThrough;
            OverlayWindow.DesktopBounds = OverlayWindow.MonitorsBounds;      // no effect window ever hangs over the edge of the desktop
            // Her size follows the screen she starts on (--pixel=1.5 forces one): on a laptop's smaller screen she would be too big at 2.
            var sizeArg = args.FirstOrDefault(a => a.StartsWith("--pixel="));
            float? forced = sizeArg != null && float.TryParse(sizeArg["--pixel=".Length..], System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out var f) ? f : null;
            var screenArg0 = args.FirstOrDefault(a => a.StartsWith("--screen="));
            var startScreen = screenArg0 != null && int.TryParse(screenArg0["--screen=".Length..], out var s0) && s0 >= 0 && s0 < DisplayServer.GetScreenCount()
                ? s0 : DisplayServer.GetPrimaryScreen();
            BodySprite.ChooseScale(DisplayServer.ScreenGetUsableRect(startScreen).Size.Y, forced);
        }
        Ahead.Load();
        Ahead.Ask(BodySprite.SpriteDir);
        var sprite = new BodySprite();
        sprite.Load();
        Ahead.DropRest();
        if (fake == null) sprite.HoldRegion();
        win.Size = BodySprite.WindowSize;
        GetViewport().TransparentBg = true;
        OS.LowProcessorUsageMode = true;
        Effects.Load();
        SignRest.LoadAll();

        if (!OperatingSystem.IsWindows())
        {
            GD.PushError("Lily: only the Windows platform layer exists so far.");
            GetTree().Quit(1);
            return;
        }

        AddChild(sprite);
        _lilySprite = sprite;

        // --screen=N puts her on that monitor (0 is the first one)
        var screenArg = args.FirstOrDefault(a => a.StartsWith("--screen="));
        var chosenScreen = -1;
        if (screenArg != null && int.TryParse(screenArg["--screen=".Length..], out var wanted) && wanted >= 0 && wanted < DisplayServer.GetScreenCount())
        {
            win.CurrentScreen = wanted;
            chosenScreen = wanted;
        }

        if (fake == null) _sensor.ConfigureOverlayWindow(handle);
        _sensor.Start();

        _body = new BodyController { WanderEnabled = !selfTest && !idle };
        if (args.Contains("--fastwander")) _body.WanderPause = (0.3, 0.6);   // for screenshots: she wanders again almost at once
        AddChild(_body);
        _body.Setup(win, _sensor, sprite);
        if (_lookup is { } lookup)
        {
            // where the taskbar's buttons and icons are (rectangles only), so she sits down between them and not on them
            var sensor = _sensor;
            var body = _body;
            body.TaskbarBusy = (x, y) =>
            {
                var bar = sensor.TaskbarAt(x, y);
                if (bar.IsNone || !lookup.Usable || !sensor.TryGetBounds(bar, out var b)) return Array.Empty<(int, int)>();
                var known = lookup.TryGet(bar, b, out var parts);
                lookup.Touch(bar);                              // and looked at again for next time (a change comes back through Changed)
                return known ? TaskbarLayout.Busy(parts) : null;
            };
            lookup.Changed += id => { if (sensor.IsShellWindow(id)) { body.TaskbarChanged(); _brain?.SyncPlants(); } };
        }

        // "Visit the window in front" is off by default and remembered between runs (user://settings.cfg); --follow turns it on for this run
        const string settingsPath = "user://settings.cfg";
        if (!selfTest)
        {
            var saved = new ConfigFile();
            saved.Load(settingsPath);
            _body.FollowActiveWindows = args.Contains("--follow") || (bool)saved.GetValue("body", "follow_active", false);
        }
        var tray = new AppTray();
        AddChild(tray);
        tray.Setup(_sensor, handle, _body, sprite);
        _tray = tray;
        if (!selfTest && !idle && fake == null)
        {
            // the crystal is her way in and out: Quit sucks her into it, program start and Show Lily let her out of it
            _transit = new CrystalTransit(win, handle, _sensor, _body, sprite, () => _body.UsableRect());
            AddChild(_transit);
            tray.Transit = _transit;
            _transit.StaysAway = () => tray.Hidden;
            tray.HiddenChanged += hidden => { if (hidden) _transit.CallOff(); };
            tray.QuitVia = done => { if (_intro is { Done: false }) GetTree().Quit(); else _transit.SuckIn(done); };
        }
        if (!selfTest)
            tray.FollowToggled += on =>
            {
                var cfg = new ConfigFile();
                cfg.Load(settingsPath);
                cfg.SetValue("body", "follow_active", on);
                cfg.Save(settingsPath);
            };
        if (fake == null && !desktopTest)
        {
            var screenHeight = DisplayServer.ScreenGetUsableRect(chosenScreen >= 0 ? chosenScreen : DisplayServer.WindowGetCurrentScreen()).Size.Y;
            // --contractdemo[=signed]: look at the scroll with made-up choices, in a throwaway file (never the real contract)
            var demo = args.FirstOrDefault(a => a.StartsWith("--contractdemo"));
            _contract = new ContractWindow(ContractText.Load(), demo != null ? "user://contract_demo.json" : null, screenHeight);
            AddChild(_contract);
            _contract.Raise = h => _sensor!.RaiseOverlay(h);
            tray.ContractRequested += OpenContract;
            // signed: she stays by her spot while she says her closing words (the Brain's AfterSigned lets her roam); without a Brain at once
            _contract.SignedEvent += () => { if (!_wrapUpHandled) _body?.RoamFreely(); };
            _contract.ClosedEarly += () => _body?.RoamFreely();
            if (!idle)
            {
                // what she says and does by herself, within what the signed contract allows
                var bubble = new SpeechBubble(win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body!.UsableRect());
                bubble.Raise = h => _sensor!.RaiseOverlay(h);
                AddChild(bubble);
                _bubble = bubble;
                // --stealdemo: a made-up signed gremlin contract (a throwaway file), so she steals without the real contract being touched
                ContractState? demoState = null;
                if (args.Contains("--stealdemo"))
                {
                    demoState = ContractState.LoadOrNew(ContractText.Load(), "user://steal_demo.json");
                    demoState.Signed = true;
                    demoState.Choices["mischief"] = "gremlin";
                }
                var brain = new Brain(_sensor, _body, bubble, () => demoState ?? _contract?.State, Remarks.Load()) { Refs = References.Load().RememberGags("user://gags.cfg"), Names = _contract.Names, Steam = _ledges?.Inner is DesktopSensorWindows ? new SteamWatchLog() : null };
                if (brain.Steam is { } steamWatch) TreeExiting += steamWatch.Dispose;
                bubble.Fill = line => _contract.Names.Fill(brain.FillYear(brain.FillLevel(line)));            // {dig_level} = her digging level; {you}, {others} ... in any line she says: the words chosen on the scroll
                _brain = brain;
                // the December presents, waiting on the ground until she and the user open them
                var presents = new PresentPile(brain, _body, _sensor) { Blocked = () => tray.Hidden || _intro is { Done: false }, Raise = h => _sensor!.RaiseOverlay(h) };
                tray.HiddenChanged += _ => presents.Sync();
                _wrapUpHandled = true;
                // her character window: inventory, skills, wardrobe (tray 'Character...')
                var pouch = GD.Load<Texture2D>("res://assets/ui/pouch_icon.png").GetImage().SavePngToBuffer();
                var inventory = new CharacterWindow(brain.Finds, brain.Collection, screenHeight) { Her = brain, Wearer = sprite, Dress = h => _sensor!.SetWindowIcon(h, pouch) };
                AddChild(inventory);
                tray.InventoryRequested += () => inventory.Open(DisplayServer.ScreenGetUsableRect(_homeScreen));
                brain.AfterSigned = () => _body?.RoamFreely();                    // the introduction is over after her closing words
                // --typingfast: for playtesting, a streak counts after 20 s, every hour counts as late, fast typing from 3 keys/s
                if (args.Contains("--typingfast")) { brain.LongStreakSeconds = 20; brain.LateHours = (0, 24); brain.LateCooldown = 30; brain.FastKeysPerSecond = 3; brain.FastMinSeconds = 8; }
                AddChild(brain);
                brain.GrantStarters();                  // her training weapons
                var wishing = new WishWindow(screenHeight) { Raise = h => _sensor!.RaiseOverlay(h), Chosen = brain.MakeWish };
                AddChild(wishing);
                brain.OpenWish = () =>
                {
                    wishing.Open(DisplayServer.ScreenGetUsableRect(_homeScreen), brain.Finds.OpenWishes(brain.Collection),
                        brain.Finds.WishSet.Select(BodySprite.FindPicture).ToArray());
                    return true;
                };
                AddChild(presents);
                // window traps: where the bucket or the popper is drawn
                var trap = new TrapWindow();
                AddChild(trap);
                trap.Open(DisplayServer.ScreenGetUsableRect(_homeScreen).Position);
                var trapShot = new PopperWindow();
                AddChild(trapShot);
                trapShot.Open(DisplayServer.ScreenGetUsableRect(_homeScreen).Position);
                trap.Shot = trapShot;
                brain.StartTraps(trap);
                tray.HiddenChanged += hidden => { if (hidden) { trap.PutAway(); trapShot.PutAway(); } };
                // party days: the confetti of the popper in her hand
                var popper = new PopperWindow();
                AddChild(popper);
                popper.Open(DisplayServer.ScreenGetUsableRect(_homeScreen).Position);
                brain.StartParty(popper);
                tray.HiddenChanged += hidden => { if (hidden) popper.PutAway(); };
                // the hoard thief
                var bird = new CritterWindow();
                AddChild(bird);
                bird.Open(DisplayServer.ScreenGetUsableRect(_homeScreen).Position);
                brain.StartThief(bird);
                tray.HiddenChanged += hidden => { if (hidden) bird.PutAway(); };
                // food: the gull that goes for what she finds in the dumpster
                var gull = new CritterWindow();
                AddChild(gull);
                gull.Open(DisplayServer.ScreenGetUsableRect(_homeScreen).Position);
                brain.StartFood(gull);
                inventory.Food = brain.FoodData;
                inventory.Pantry = brain.Pantry;
                brain.StartCooking();
                inventory.Cooking = brain.CookingData;
                // fishing: the pond she casts into
                var pond = new FishingWindow();
                AddChild(pond);
                pond.Open(DisplayServer.ScreenGetUsableRect(_homeScreen).Position);
                brain.StartFishing(pond);
                inventory.Fishing = brain.FishingData;
                // her hunting trap: crate, bush and whatever comes for the bait
                var snare = new HuntWindow();
                AddChild(snare);
                snare.Open(DisplayServer.ScreenGetUsableRect(_homeScreen).Position);
                brain.StartHunting(snare);
                tray.HiddenChanged += hidden => { if (hidden) _body.LeaveTrap(); };
                // her practice target
                var butt = new TargetWindow();
                AddChild(butt);
                butt.Open(DisplayServer.ScreenGetUsableRect(_homeScreen).Position);
                brain.StartTarget(butt);
                // Drack: the coins that pop out when she earns some
                var coins = new CoinWindow(2 * BodySprite.UiFactor);
                AddChild(coins);
                coins.Open(DisplayServer.ScreenGetUsableRect(_homeScreen).Position);
                brain.CoinsEarned += (copper, at) =>
                {
                    if (tray.Hidden || _body is not { } body) return;
                    var k = BodySprite.UiFactor;
                    Vector2 Pouch() => (Vector2)body.WindowPosition + new Vector2(BodySprite.WindowSize.X / 2f - 22f * k, BodySprite.FeetY - 76f * k);
                    var feet = body.WindowPosition.Y + BodySprite.FeetY - 9f;
                    // off the pointer, or out of the ground beside her
                    var from = at ?? new Vector2(body.WindowPosition.X + BodySprite.WindowSize.X / 2f + 80f * k, feet);
                    _sensor!.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, coins.GetWindowId()));
                    coins.Burst(from, at == null ? feet : from.Y + 90f * k, Pouch, copper, brain.CoinShower);
                };
                tray.HiddenChanged += hidden => { if (hidden) coins.End(); };
                // the taskbar garden: the patch she waters and picks
                var plot = new PlantWindow();
                AddChild(plot);
                plot.Open(DisplayServer.ScreenGetUsableRect(_homeScreen).Position);
                var roots = new RootsWindow();
                AddChild(roots);
                roots.Open(DisplayServer.ScreenGetUsableRect(_homeScreen).Position);
                var field = new FieldWindow(roots);
                AddChild(field);
                field.Open(DisplayServer.ScreenGetUsableRect(_homeScreen).Position);
                brain.UseField(field);
                var cow = new CowPlant();
                AddChild(cow);
                cow.Open(DisplayServer.ScreenGetUsableRect(_homeScreen).Position);
                brain.UseCow(cow);
                var suns = new SunWindow();
                AddChild(suns);
                suns.Open(DisplayServer.ScreenGetUsableRect(_homeScreen).Position);
                brain.UseSuns(suns);
                var stalk = new Beanstalk();
                AddChild(stalk);
                stalk.Open(DisplayServer.ScreenGetUsableRect(_homeScreen).Position);
                brain.UseStalk(stalk);
                var seeds = new SeedWindow();
                AddChild(seeds);
                seeds.Open(DisplayServer.ScreenGetUsableRect(_homeScreen).Position);
                brain.UseSeeds(seeds);
                var bombs = new BombWindow();
                AddChild(bombs);
                bombs.Open(DisplayServer.ScreenGetUsableRect(_homeScreen).Position);
                brain.UseBombs(bombs);
                var scatter = new BombWindow();                          // where a raging chest from the pond goes off
                AddChild(scatter);
                scatter.Open(DisplayServer.ScreenGetUsableRect(_homeScreen).Position);
                brain.UseChestBlast(scatter);
                var crew = new CrewWindow();
                AddChild(crew);
                crew.Open(DisplayServer.ScreenGetUsableRect(_homeScreen).Position);
                brain.UseCrew(crew);
                var moon = new HarvestMoonWindow();
                AddChild(moon);
                moon.Open(DisplayServer.ScreenGetUsableRect(_homeScreen).Position);
                var row = new CropRowWindow();
                AddChild(row);
                row.Open(DisplayServer.ScreenGetUsableRect(_homeScreen).Position);
                brain.UseMoon(moon, row);
                brain.StartScenes(new Owed(), settingsPath);
                brain.StartPlants(plot, settingsPath);
                tray.HiddenChanged += _ => brain.SyncPlants();
                // meteors: the rock on the ground, and over it the way down
                var meteor = new MeteorWindow();
                AddChild(meteor);
                meteor.Open(DisplayServer.ScreenGetUsableRect(_homeScreen).Position);
                var sky = new MeteorSky();
                AddChild(sky);
                sky.Open(DisplayServer.ScreenGetUsableRect(_homeScreen).Position);
                brain.UseMeteors(meteor, sky, settingsPath);
                var leaper = new LeaperWindow();
                AddChild(leaper);
                leaper.Open(DisplayServer.ScreenGetUsableRect(_homeScreen).Position);
                brain.UseEgg(leaper);
                var nest = new NestWindow();
                AddChild(nest);
                nest.Open(DisplayServer.ScreenGetUsableRect(_homeScreen).Position);
                brain.UseNest(nest);
                tray.HiddenChanged += _ => brain.SyncMeteor();
                // the walking machine that visits now and then, with a speech bubble of its own
                var walker = new WalkerWindow();
                AddChild(walker);
                walker.Open(DisplayServer.ScreenGetUsableRect(_homeScreen).Position);
                var latch = new SpeechBubble(win, Vector2I.Zero, () => _body!.UsableRect()) { Raise = h => _sensor!.RaiseOverlay(h), Fill = bubble.Fill };
                AddChild(latch);
                brain.UseWalker(walker, latch, settingsPath);
                tray.HiddenChanged += _ => brain.SyncWalker();
                tray.HiddenChanged += hidden => { if (hidden) gull.PutAway(); };
                // expeditions: off she goes while the user is away
                var sign = new SignWindow();
                AddChild(sign);
                sign.Open(DisplayServer.ScreenGetUsableRect(_homeScreen).Position);
                brain.IdleFor = NativeWindows.SecondsSinceInput;
                brain.Vanish = gone =>
                {
                    _sensor.SetOverlayVisible(handle, !gone);
                    if (gone) sprite.Pause(); else sprite.Resume();
                };
                brain.StartExpeditions(sign);
                brain.TripChanged += () => tray.SetOut(brain.Trip == Brain.Expedition.Out);
                tray.HiddenChanged += _ => brain.CancelExpedition();
                // the travelling shop: its sign on the ground, and its sheet
                var shopSign = new ShopSignWindow();
                AddChild(shopSign);
                shopSign.Open(DisplayServer.ScreenGetUsableRect(_homeScreen).Position);
                var shopSheet = new ShopWindow(brain, screenHeight) { Raise = h => _sensor!.RaiseOverlay(h) };
                AddChild(shopSheet);
                brain.OpenShopSheet = () => shopSheet.Open(_body!.UsableRect());
                brain.CloseShopSheet = shopSheet.Close;
                brain.StartShop(shopSign);
                tray.HiddenChanged += _ => brain.SyncShop();
                // the keyboard watch follows the contract: on only while Clause 5 is ticked and signed
                // (and the weather question: only while Clause 6 is ticked and a town is written)
                var weather = new Lily.Weather.OpenMeteoWeather();
                AddChild(weather);
                brain.Weather = weather;
                brain.PlaceChecked += status => _contract.ShowPlace("weather", status);
                _contract.ClauseChanged += _ => brain.Refresh();
                _contract.FieldChanged += _ => brain.Refresh();
                _contract.SignedEvent += brain.Refresh;
                _contract.RevisedEvent += brain.Refresh;
                _contract.ClosedEarly += brain.Refresh;
                brain.Refresh();                  // a contract signed earlier takes effect at start
                // streamer mode: on by itself while a recording program is open, and from the tray; it hides what could give the user away
                _contract.Names.Discreet = () => brain.StreamerOn;
                brain.StreamerChanged += () => tray.ShowStreamer(brain.StreamerOn);
                tray.StreamerRequested += brain.SetStreamerMode;
                if (!args.Contains("--stealdemo")) brain.StartStreamer(settingsPath);      // (the demo's made-up steal may be recorded)
                brain.StartJokes("user://jokes_told.json");
                brain.StartPranks("user://pranks.cfg");
                brain.StartSeasons("user://settings.cfg");
                brain.StartLunar();
                brain.StartEnvelope("user://envelope.cfg");
                var lanterns = new LanternWindow();
                AddChild(lanterns);
                lanterns.Open(DisplayServer.ScreenGetUsableRect(_homeScreen).Position);
                brain.StartLanterns(lanterns);
                tray.HiddenChanged += hidden => { if (hidden) lanterns.PutAway(); };
                brain.StartCarols();
                // what she wears: by the calendar and the sky, or the user's pick on the settings sheet; she is dressed before she appears
                var wardrobe = Outfits.Load();
                brain.StartOutfits(wardrobe, settingsPath);
                // the settings sheet (tray 'Settings...'): the extra choices that would make the contract too long
                var settings = new SettingsWindow(screenHeight);
                AddChild(settings);
                settings.Raise = h => _sensor!.RaiseOverlay(h);
                // what a game in front is like, from its tags (assets/data/game_tags.json); a Steam game's tags are looked up once, only with the user's tick
                var gameSettings = GameSettings.Load();
                var gameProfiles = new GameProfiles(GameTags.Load(), new GameProfileCache()) { Lookup = new GameLookupSteamSpy(), MayLookUp = () => gameSettings.Lookup };
                brain.Games = gameProfiles;
                settings.PlantsOn = () => brain.PlantsOn;
                settings.Seasons = brain;
                settings.SetPlants = brain.SetPlantsOn;
                settings.MeteorsOn = () => brain.MeteorsOn;
                settings.SetMeteors = brain.SetMeteorsOn;
                settings.WalkersOn = () => brain.WalkersOn;
                settings.SetWalkers = brain.SetWalkersOn;
                settings.GrabInScenes = () => _body!.GrabInScenes;
                settings.SetGrabInScenes = brain.SetGrabInScenes;
                settings.GameLookupOn = () => gameSettings.Lookup;
                settings.SetGameLookup = on => { gameSettings.Lookup = on; gameSettings.Save(); };
                tray.SettingsRequested += () => settings.Open(DisplayServer.ScreenGetUsableRect(_homeScreen));
                _settings = settings;
                tray.HiddenChanged += hidden => { if (hidden) brain.OutfitUnseen(); else brain.OutfitSeenAgain(); };     // hidden: a change that was waiting happens
                _contract.SignedEvent += brain.CheckOutfit;                                 // (her birthday is the day she signed)
                _contract.RevisedEvent += brain.CheckOutfit;
                // ledges that depend on which program a window belongs to: only while the contract lets her look at windows or games
                var ledges = _ledges;
                ledges.MayReadWindows = () => brain.PretendAllowed
                    || (demoState ?? _contract?.State) is { Signed: true } s && (s.Allows("windows") || s.Allows("games"));
                _contract.ClauseChanged += _ => ledges.Invalidate();
                _contract.SignedEvent += ledges.Invalidate;
                _contract.RevisedEvent += ledges.Invalidate;
                _contract.ClosedEarly += ledges.Invalidate;
                // she comments on the choices as they are made (closing early: the boxes are reset and nothing counts)
                _contract.ClauseChanged += brain.ReactToClause;
                _contract.FieldChanged += brain.ReactToField;
                _contract.SignedEvent += brain.ReactToSigned;
                _contract.ClosedEarly += brain.ReactToClosedEarly;
                // talking with her: 'Talk to Lily' (right-click her, or the tray) opens the note. The language model runs in a hidden helper
                // program that is started with the first question and stopped after some idle minutes.
                var chatSettings = Lily.Chat.ChatSettings.Load();
                var chatConfig = Lily.Chat.ChatConfig.Load();
                var chatHelper = new Lily.Chat.ModelHelper(chatSettings, chatConfig);
                TreeExiting += chatHelper.Dispose;
                var chatBrain = new Lily.Chat.ChatBrainOpenAi(chatHelper) { MaxTokens = chatConfig.MaxTokens, Temperature = chatConfig.Temperature, ReplyTimeoutSeconds = chatConfig.ReplyTimeoutSeconds };
                var names = _contract.Names;
                var chatDirector = new Lily.Chat.ChatDirector(chatBrain, Lily.Chat.Persona.Load())
                {
                    Mood = () => brain.ChatMood, You = () => names.You, Facts = brain.ChatFacts, Face = moment => brain.ChatFace(moment), HistoryTurns = chatConfig.HistoryTurns,
                };
                var chat = new Lily.Chat.ChatWindow(chatDirector, chatConfig, screenHeight);
                AddChild(chat);
                chat.Raise = h => _sensor!.RaiseOverlay(h);
                // the wizard that downloads the model: from the note, the settings sheet and the debug window
                var wizard = new Lily.Chat.SetupWindow(chatConfig, chatSettings, chatHelper, screenHeight);
                AddChild(wizard);
                wizard.Raise = h => _sensor!.RaiseOverlay(h);
                Lily.Chat.SetupWindow? rehearsal = null;          // the pretend one, while she has "forgotten" the model
                void OpenWizard() => (chatSettings.Forgotten && rehearsal != null ? rehearsal : wizard).Open(DisplayServer.ScreenGetUsableRect(_homeScreen));
                chat.NeedsSetup = () => !chatHelper.Installed;
                chat.SetUp = OpenWizard;
                wizard.Installed += chat.Redraw;
                settings.SetUpChat = OpenWizard;
                // a rehearsal (debug window): she forgets where the model is, without that being saved, and the sheet's download is pretend
                string Rehearse()
                {
                    rehearsal?.QueueFree();
                    var sandbox = ProjectSettings.GlobalizePath("user://setup_practice");
                    if (System.IO.Directory.Exists(sandbox)) System.IO.Directory.Delete(sandbox, true);
                    var empty = ProjectSettings.GlobalizePath("user://chat");
                    if (System.IO.Directory.Exists(empty)) empty = ProjectSettings.GlobalizePath("user://chat_forgotten");     // (a real install lives in the usual one)
                    chatHelper.Stop();
                    chatSettings.Forget(empty);
                    var fetcher = new Lily.Chat.PracticeFetcher();
                    var pretend = Lily.Chat.ChatConfig.Load();
                    pretend.SetupItems = fetcher.StandIns(pretend.SetupItems);
                    rehearsal = new Lily.Chat.SetupWindow(pretend, chatSettings, chatHelper, screenHeight, fetcher) { PracticeFolder = sandbox };
                    AddChild(rehearsal);
                    rehearsal.Raise = h => _sensor!.RaiseOverlay(h);
                    rehearsal.Installed += chat.Redraw;                // nothing usable chosen: she stays without one, to try again
                    chat.Redraw();
                    return "she has forgotten the model: right-click her, choose Talk to Lily and use the link on the note (a restart brings it back)";
                }
                string Talk()
                {
                    if (_intro is { Done: false }) return "the intro is running: no talking yet";
                    if (tray.Hidden) return "she is hidden";
                    if (tray.Out) return "she is out on an expedition: a click on her sign calls her home";
                    chat.Open(_body!.HeadPoint, _body.UsableRect());
                    return "the note is open";
                }
                // a right-click on her: her own small menu
                var herMenu = new LilyMenu(_sensor, _body);
                herMenu.Add("Talk to Lily", () => Talk(), () => _intro is { Done: false } ? "not yet" : null);
                herMenu.Add("Character...", () => inventory.Open(_body!.UsableRect()));
                AddChild(herMenu);
                tray.HiddenChanged += _ => herMenu.Close();
                tray.TalkRequested += () => Talk();
                // she stays put and listens while the note is open, says something about the note, and remarks on nothing else meanwhile
                // looking things up before she answers: only with the user's tick on the settings sheet (the search words go to the encyclopedia)
                chatDirector.Lookup = new Lily.Chat.LookupWikipedia { Api = chatConfig.LookupApi, Articles = chatConfig.LookupArticles, Budget = chatConfig.LookupBudget };
                chatDirector.MayLookUp = () => chatSettings.Lookup;
                chatDirector.LookupChooser = chatConfig.LookupChooser;
                chatDirector.LookupIntro = chatConfig.LookupIntro;
                settings.LookupOn = () => chatSettings.Lookup;
                settings.SetLookup = on => { chatSettings.Lookup = on; chatSettings.Save(); };
                chatDirector.Ready = brain.JokeFor;              // asked for a joke, she tells one of her own
                chatDirector.Opening = brain.HiFor;              // "I'm hungry": "hi hungry, I'm Lily!" and then her answer
                // what she says about a window, written by the same model (its own, shorter request)
                var remarkBrain = new Lily.Chat.ChatBrainOpenAi(chatHelper) { MaxTokens = chatConfig.RemarkMaxTokens, Temperature = chatConfig.RemarkTemperature, ReplyTimeoutSeconds = chatConfig.RemarkTimeoutSeconds };
                brain.Writer = new Lily.Chat.RemarkWriter(remarkBrain, chatConfig, () => chatSettings.Remarks && !chatDirector.Busy && chatHelper.Installed);
                settings.RemarksOn = () => chatSettings.Remarks;
                settings.SetRemarks = on => { chatSettings.Remarks = on; chatSettings.Save(); };
                chat.Opened += () => { _body!.Listen(true); brain.ChatOpened(chatConfig.OpenSay); };
                chat.Closed += () => { _body!.Listen(false); brain.ChatClosed(); };
                tray.HiddenChanged += hidden => { if (hidden) chat.Close(); };
                var chatDebug = new Lily.Chat.ChatDebug
                {
                    Open = Talk,
                    Ask = question => { var said = Talk(); if (chat.Showing) chat.Submit(question); return said; },
                    Status = () => $"{chatHelper.Status}; thinks on the {(chatSettings.Use == Lily.Chat.ChatSettings.Processor ? "processor" : "graphics card")}; folder {chatSettings.Folder}; she remembers {chatDirector.History.Count / 2} exchange(s)",
                    Start = () => { _ = chatHelper.EnsureAsync(); return "the helper program is being started (ask for its state in a moment)"; },
                    Stop = () => { chatHelper.Stop(); return "the helper program is stopped"; },
                    SwitchUse = () =>
                    {
                        chatSettings.Use = chatSettings.Use == Lily.Chat.ChatSettings.Processor ? Lily.Chat.ChatSettings.Graphics : Lily.Chat.ChatSettings.Processor;
                        chatSettings.Save();
                        chatHelper.Stop();                               // it starts the new way with the next question
                        return $"she now thinks on the {(chatSettings.Use == Lily.Chat.ChatSettings.Processor ? "processor" : "graphics card")} (saved)";
                    },
                    Forget = () => { chatDirector.Forget(); chat.Clear(); return "the conversation is forgotten and the note wiped"; },
                    Setup = () => { OpenWizard(); return "the setup wizard is open"; },
                    Rehearse = Rehearse,
                    SwitchLookup = () =>
                    {
                        chatSettings.Lookup = !chatSettings.Lookup;
                        chatSettings.Save();
                        return chatSettings.Lookup ? "she may now look things up in Wikipedia before answering (saved; the search words are sent there)" : "she no longer looks anything up (saved)";
                    },
                    LastLookup = () => !chatSettings.Lookup ? "looking up is off (settings sheet, or the switch here)"
                        : chatDirector.LastLookupQuery.Length == 0 ? "the last question needed no look-up (or none was asked yet)"
                        : chatDirector.LastLookup is { } f ? $"searched \"{f.Query}\"; read: {string.Join("; ", f.Pieces.Select(p => p.Title + (p.Section.Length > 0 ? ", " + p.Section : "") + $" ({p.Text.Length} characters)"))}"
                        : $"searched \"{chatDirector.LastLookupQuery}\": {(chatDirector.LastLookupTrouble.Length > 0 ? "failed: " + chatDirector.LastLookupTrouble : "nothing found")}",
                };
                // debug mode (tray, or --debug): a window with buttons that trigger her behaviour; it never counts as a window she reacts to
                var debugWin = new DebugWindow(brain, _sensor) { TextScale = Math.Clamp(screenHeight / 1080f, 0.75f, 1f), Ledges = _ledges, LedgeTest = _ledgeDebug, LedgeStatus = () => _lookup?.Status ?? "", Body = _body, Sprite = _lilySprite, Transit = _transit, Tray = tray, BeforeSteal = () => RecordMotion(40), ClearContract = ClearContract, ReplayIntro = () => StartIntro(true), ResetAll = ResetEverything, Chat = chatDebug };
                AddChild(debugWin);
                tray.DebugToggled += on => { if (on) debugWin.Open(DisplayServer.ScreenGetUsableRect(_homeScreen)); else debugWin.Close(); };
                debugWin.ClosedByUser += () => tray.SetDebug(false);
                if (args.Contains("--debug")) tray.SetDebug(true);
                if (fake == null) inventory.Prepare();          // (before she appears: nothing of it has to be waited for later)
            }
        }

        var screen = chosenScreen >= 0 ? chosenScreen : DisplayServer.WindowGetCurrentScreen();   // (a minimized start does not keep CurrentScreen)
        _homeScreen = screen;
        var usable = DisplayServer.ScreenGetUsableRect(screen);
        win.Position = new Vector2I(usable.Position.X + usable.Size.X / 2, usable.End.Y - BodySprite.FeetY);

        var demoOnly = args.Any(a => a.StartsWith("--contractdemo"));
        var introWanted = fake == null && !selfTest && !idle && _contract != null && _bubble != null && !demoOnly
            && !args.Contains("--nocontract") && !args.Contains("--nointro")
            && (args.Contains("--intro") || (!ContractState.Exists() && IntroDirector.IsNeeded()));

        if (fake != null)
        {
            var test = new AppQuietTest { Ledges = _ledges };
            AddChild(test);
            test.Run(win, fake, _body, sprite, tray);
        }
        else if (desktopTest)
        {
            var test = new AppSelfTest();
            AddChild(test);
            test.Run(win, _sensor, _body, desktopArg!.Contains('=') ? desktopArg[(desktopArg.IndexOf('=') + 1)..].Split(',') : Array.Empty<string>());
        }
        else if (introWanted)
        {
            // first run: she rests in a crystal until the user wakes her; the contract follows the intro
            StartIntro(args.Contains("--intro"));
        }
        else if (!idle)
        {
            // she comes out of a crystal (program start), then roams: wanders along the screen bottom, between monitors, and climbs windows now and then
            // (on April Fools the crystal is empty and waits for a click: Brain.Pranks.cs)
            if (_transit != null && !args.Contains("--nocrystal") && _brain is { CrystalPrankDue: true } prankster)
                _transit.PopNothing(prankster.CrystalPrankSprung, prankster.CrystalPrankOver);
            else if (_transit != null && !args.Contains("--nocrystal")) _transit.PopOut();
            else _body.StartOnGround();
        }
        if (fake == null) ShowWhenReady(handle, sprite);
        if (args.Contains("--grabdemo")) GrabDemo();
        if (args.Contains("--stealdemo")) StealDemo();
        if (args.Contains("--settingsdemo")) SettingsDemo();
        var demoArg = args.FirstOrDefault(a => a.StartsWith("--contractdemo"));
        if (_contract != null && demoArg != null) _contract.Demo(DisplayServer.ScreenGetUsableRect(_homeScreen), demoArg.EndsWith("=signed"));
        else if (_contract != null && !idle && !args.Contains("--nocontract") && !introWanted && !ContractState.Exists()) FirstRunContract();
    }

    async void InventoryShot(string folder)
    {
        const string path = "user://inventory_shot.json";
        var finds = Finds.Load();
        var have = new Collection(path);
        have.Clear();
        for (var i = 0; i < finds.All.Count; i += 2)
            if (!finds.All[i].Made) for (var n = 0; n <= i % 3; n++) have.Add(finds.All[i].Id);
        have.AddXp(1500);
        var inventory = new CharacterWindow(finds, have, DisplayServer.ScreenGetUsableRect().Size.Y);
        AddChild(inventory);
        inventory.Open(DisplayServer.ScreenGetUsableRect());
        foreach (var tab in new[] { "gem", "weapon", "tool" })
        {
            inventory.ShowTab(tab);
            await ToSignal(GetTree().CreateTimer(0.6), SceneTreeTimer.SignalName.Timeout);
            inventory.GetTexture().GetImage().SavePng($"{folder}/inventory_{tab}.png");
        }
        have.Clear();
        GetTree().Quit();
    }

    SettingsWindow? _settings;

    /// <summary>
    /// For looking at the settings sheet without the mouse (<c>-- --screen=1 --nocontract --nointro --nocrystal --settingsdemo</c>):
    /// it opens by itself, is scrolled to its end after 5 s, and the program quits after 10 s.
    /// </summary>
    async void SettingsDemo()
    {
        async System.Threading.Tasks.Task Wait(double seconds) => await ToSignal(GetTree().CreateTimer(seconds), SceneTreeTimer.SignalName.Timeout);
        if (_settings == null) { GetTree().Quit(1); return; }
        await Wait(2);
        _settings.Open(DisplayServer.ScreenGetUsableRect(_homeScreen));
        await Wait(5);
        _settings.ScrollToEnd();
        await Wait(5);
        GetTree().Quit();
    }

    /// <summary>
    /// For looking at the pointer theft on screen without touching the mouse (<c>-- --screen=1 --nocontract --nointro --nocrystal --stealdemo</c>):
    /// a made-up pointer on her screen is stolen three times (it follows her hand as the real one would; the real pointer is never
    /// moved and no hooks are installed). Prints her window, animation and facing on every frame (lines "STEAL"), then quits.
    /// </summary>
    async void StealDemo()
    {
        async System.Threading.Tasks.Task Wait(double seconds) => await ToSignal(GetTree().CreateTimer(seconds), SceneTreeTimer.SignalName.Timeout);
        if (_ledges?.Inner is not DesktopSensorWindows real || _brain == null) { GetTree().Quit(1); return; }
        var pointer = Vector2I.Zero;
        real.PretendCursor = (x, y) => pointer = new Vector2I(x, y);
        // picked up by hand during the demo: the real pointer counts again (she would otherwise jump to the made-up one) and the demo ends
        var grabbed = false;
        _body!.Grabbed += () => grabbed = true;
        _body.Pointer = () => grabbed ? DisplayServer.MouseGetPosition() : pointer;
        _body.SetWandering(false);
        await Wait(4.0);
        var frame = 0;
        var running = false;
        GetTree().ProcessFrame += () =>
        {
            if (running) GD.Print($"STEAL\t{frame++}\t{Time.GetTicksMsec()}\t{_lilyWin!.Position.X}\t{_lilyWin.Position.Y}\t{_lilySprite!.Current}\t{(_lilySprite.FacingRight ? "R" : "L")}\t{pointer.X},{pointer.Y}");
        };
        for (var round = 0; round < 3; round++)
        {
            var guard = 0;
            while (!_body.IdleOnGround && !grabbed && guard++ < 400) await Wait(0.05);
            if (grabbed) break;
            var r = _body.UsableRect();
            var side = _body.CentreX < r.Position.X + r.Size.X / 2 ? 1 : -1;
            pointer = new Vector2I(_body.CentreX + side * 600, r.End.Y - 450 - round * 120);
            GD.Print($"STEAL # round {round}: {_brain.DebugSteal()}");
            running = true;
            await Wait(1.0);
            guard = 0;
            while (!(_body.IdleOnGround && _lilySprite!.Current == "idle") && guard++ < 500) await Wait(0.05);
            await Wait(1.0);
            running = false;
        }
        if (grabbed) { GD.Print("STEAL # picked up by hand: the demo is over, she carries on as usual"); _body.SetWandering(true); return; }
        GetTree().Quit();
    }

    /// <summary>
    /// Debug: writes what she does on every frame for <paramref name="seconds"/> to user://motion_trace.tsv (her window as she set it and
    /// as the system reports it, the sprite node, her state, the pointer), for finding what a visible glitch really is. Only her own
    /// state and the pointer's place are written. Runs a frame callback only while recording.
    /// </summary>
    void RecordMotion(double seconds)
    {
        if (_recording || _lilyWin == null || _lilySprite == null || _body == null) return;
        _recording = true;
        var log = new System.Text.StringBuilder();
        log.AppendLine($"ms	win_x	win_y	os_x	os_y	{BodySprite.DebugStateColumns}	state	facing	driving	ptr_x	ptr_y");
        var start = Time.GetTicksMsec();
        var id = _lilyWin.GetWindowId();
        System.Action? step = null;
        step = () =>
        {
            var os = DisplayServer.WindowGetPosition(id);
            var p = DisplayServer.MouseGetPosition();
            log.AppendLine($"{Time.GetTicksMsec() - start}	{_lilyWin.Position.X}	{_lilyWin.Position.Y}	{os.X}	{os.Y}	{_lilySprite.DebugState}	{_body.DebugState}	{p.X}	{p.Y}");
            if (Time.GetTicksMsec() - start < seconds * 1000) return;
            GetTree().ProcessFrame -= step;
            _recording = false;
            using var f = FileAccess.Open("user://motion_trace.tsv", FileAccess.ModeFlags.Write);
            f?.StoreString(log.ToString());
        };
        GetTree().ProcessFrame += step;
    }

    bool _recording;

    /// <summary>
    /// For looking at the grab on screen without touching the mouse (<c>-- --grabdemo --screen=1</c>): after a few seconds a made-up
    /// pointer picks her up in the middle of her screen, holds, sweeps sideways so she swings, and lets go.
    /// </summary>
    async void GrabDemo()
    {
        async System.Threading.Tasks.Task Wait(double seconds) => await ToSignal(GetTree().CreateTimer(seconds), SceneTreeTimer.SignalName.Timeout);
        await Wait(4.0);
        var slow = System.Environment.GetCommandLineArgs().FirstOrDefault(a => a.StartsWith("--slow="));
        if (slow != null && double.TryParse(slow["--slow=".Length..], System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out var scale)) Engine.TimeScale = scale;   // slow motion, so a slow screen capture sees every frame
        _body!.SetWandering(false);
        if (System.Environment.GetCommandLineArgs().Contains("--grabwalking"))
        {
            // grab her in the middle of a walk (the turn, the side view, either direction), the way a real grab usually happens
            _body.WanderPause = (0.3, 0.6);
            _body.SetWandering(true);
            for (var round = 0; round < 4; round++)
            {
                var guard = 0;
                while (!(_lilySprite!.Current is "walk_side" or "walkp_side") && guard++ < 2000) await Wait(0.05);
                await Wait(0.5);
                var r = _body.UsableRect();
                var pointer = new Vector2I(_lilyWin!.Position.X + _lilyWin.Size.X / 2, r.Position.Y + r.Size.Y / 2);
                _body.Pointer = () => pointer;
                GD.Print($"GRABDEMO grab walking {round} ({_lilySprite.Current})");
                _body.BeginCarry();
                await Wait(1.0);
                for (var i = 0; i < 24; i++) { pointer += new Vector2I(i < 12 ? 12 : -12, 0); await Wait(0.016); }
                await Wait(0.6);
                _body.EndCarry();
                await Wait(2.0);
            }
            GetTree().Quit();
            return;
        }
        await Wait(1.0);
        var screen = _body.UsableRect();
        var x = _lilyWin!.Position.X + _lilyWin.Size.X / 2;
        var at = new Vector2I(x, screen.Position.Y + screen.Size.Y / 2);
        _body.Pointer = () => at;
        for (var round = 0; round < 3; round++)
        {
            at = new Vector2I(x, screen.Position.Y + screen.Size.Y / 2);
            GD.Print($"GRABDEMO grab {round}");
            _body.BeginCarry();
            await Wait(1.0);
            for (var i = 0; i < 24; i++)
            {
                at += new Vector2I(i < 12 ? 40 : -40, 0);
                await Wait(0.016);
            }
            await Wait(0.6);
            GD.Print("GRABDEMO release");
            _body.EndCarry();
            await Wait(2.5);
        }
        GetTree().Quit();
    }

    /// <summary>
    /// Shows the window once she has been placed and the engine has actually drawn a frame, then gives it her real outline after the
    /// window has presented at least one frame of its own (waits for the engine's draw signal, not for a number of ticks).
    /// </summary>
    async void ShowWhenReady(long handle, BodySprite sprite)
    {
        await ToSignal(RenderingServer.Singleton, RenderingServer.SignalName.FramePostDraw);
        if (_body is { Asleep: false }) _sensor?.SetOverlayVisible(handle, true);
        await ToSignal(RenderingServer.Singleton, RenderingServer.SignalName.FramePostDraw);
        await ToSignal(RenderingServer.Singleton, RenderingServer.SignalName.FramePostDraw);
        sprite.ReleaseRegion();
    }

    /// <summary>Nobody has signed yet: a moment after she appears, the contract is put in front of the user.</summary>
    async void FirstRunContract()
    {
        await ToSignal(GetTree().CreateTimer(2.0), SceneTreeTimer.SignalName.Timeout);
        if (_body is { Asleep: false }) _body.StayNear(_body.CentreX);      // she stays by while the scroll is read
        OpenContract();
    }

    public override void _ExitTree()
    {
        _sensor?.Dispose();
        Ahead.Clear();
    }
}
