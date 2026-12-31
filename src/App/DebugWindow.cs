using System.Linq;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Platform;

namespace Lily.App;

/// <summary>
/// The debug menu (tray: "Debug mode"): shows which window she last saw and why she did or did not react, and has buttons that
/// trigger her behaviour on the spot. It is a window of her own program, so she never reacts to it (her desktop events skip it).
/// </summary>
public partial class DebugWindow : Window
{
    readonly Brain _brain;
    readonly IDesktopSensor _sensor;
    Label _window = null!, _decision = null!, _contract = null!;
    CheckBox _always = null!, _pretend = null!;
    OptionButton _season = null!;

    // layout: one scrolling list: first a status pane of a fixed height (a nested scroll box), then the fold-out sections
    const string SettingsSection = "debug";
    const int StatusHeight = 170;
    static readonly string[] OpenAtFirst = { "switches", "body" };
    readonly System.Collections.Generic.Dictionary<string, FoldableContainer> _sections = new();
    System.Collections.Generic.HashSet<string> _open = new(OpenAtFirst);
    MarginContainer _root = null!;
    ScrollContainer _statusScroll = null!;
    VBoxContainer _list = null!;
    Vector2I _savedSize;

    /// <summary>Where the layout is remembered (section [debug]). The quiet test points it at a file of its own.</summary>
    public string SettingsFile { get; init; } = "user://settings.cfg";

    // for the quiet test
    public System.Collections.Generic.List<(string Choice, Button Button)> OutfitPicks { get; private set; } = new();
    public System.Collections.Generic.List<(string Id, CheckBox Box)> OutfitTicks { get; private set; } = new();
    public float StatusPaneHeight => _statusScroll.GetParent<Control>().Size.Y;
    public float NeededWidth => _root.GetCombinedMinimumSize().X;
    public bool SectionOpen(string key) => _sections.TryGetValue(key, out var fold) && !fold.Folded;
    public void SetSectionOpen(string key, bool open) => _sections[key].Folded = !open;
    public void ShowResult(string text) => Run(() => text);
    bool _sized, _quiet;

    /// <summary>What the "contract and intro" buttons do (set by the app). Each returns a line saying what happened.</summary>
    public System.Func<string>? ClearContract { get; set; }
    public System.Func<string>? ReplayIntro { get; set; }
    public System.Func<string>? ResetAll { get; set; }
    Label _status = null!;

    /// <summary>The crystal effects (set by the app): "Suck in" hides her through the tray, "Pop out" brings her back.</summary>
    public Lily.Intro.CrystalTransit? Transit { get; set; }
    public AppTray? Tray { get; set; }

    /// <summary>Her body: the "Body" buttons make it do one thing now. Set by the app.</summary>
    public Lily.Body.BodyController? Body { get; set; }

    /// <summary>The ledges inside program windows, and the hand-made test ledge.</summary>
    public LedgeSensor? Ledges { get; set; }
    public LedgeDebug? LedgeTest { get; set; }
    public System.Func<string>? LedgeStatus { get; set; }

    /// <summary>Her sprite: the "Faces" buttons give her an expression. Set by the app.</summary>
    public Lily.Body.BodySprite? Sprite { get; set; }

    /// <summary>Talking with her: what the buttons of the 'Chat' section do (null: no chat in this mode).</summary>
    public Lily.Chat.ChatDebug? Chat { get; set; }

    /// <summary>Called just before the "Steal" button acts (the app starts its motion recorder).</summary>
    public System.Action? BeforeSteal { get; set; }

    /// <summary>The debug window was closed with its own close button.</summary>
    public event System.Action? ClosedByUser;

    /// <summary>How big the window's text and buttons are against the default (1 = normal): a smaller screen gets a smaller window. Set before it is added.</summary>
    public float TextScale { get; init; } = 1f;

    public DebugWindow(Brain brain, IDesktopSensor sensor)
    {
        _brain = brain;
        _sensor = sensor;
        Title = "Lily - debug";
        Size = new Vector2I(470, 600);
        MinSize = new Vector2I(360, 320);
        Visible = false;
        Exclusive = false;
        Unresizable = false;
        CloseRequested += () => { Close(); ClosedByUser?.Invoke(); };
    }

    public override void _Ready()
    {
        if (TextScale != 1f)
        {
            ContentScaleMode = ContentScaleModeEnum.CanvasItems;
            ContentScaleFactor = TextScale;
            MinSize = new Vector2I(Mathf.RoundToInt(360 * TextScale), Mathf.RoundToInt(320 * TextScale));
            Size = new Vector2I(Mathf.RoundToInt(470 * TextScale), Mathf.RoundToInt(600 * TextScale));
        }
        var bg = new ColorRect { Color = new Color(0.14f, 0.13f, 0.17f) };
        bg.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        AddChild(bg);
        var saved = new ConfigFile();
        saved.Load(SettingsFile);
        if (saved.HasSectionKey(SettingsSection, "open")) _open = new(saved.GetValue(SettingsSection, "open").AsStringArray());
        _savedSize = saved.GetValue(SettingsSection, "size", Vector2I.Zero).AsVector2I();

        _root = new MarginContainer();
        _root.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        foreach (var side in new[] { "left", "right", "top", "bottom" }) _root.AddThemeConstantOverride($"margin_{side}", 8);
        AddChild(_root);
        // one scrolling list; the status pane is its first item
        var scroll = new ScrollContainer { HorizontalScrollMode = ScrollContainer.ScrollMode.Disabled };
        _root.AddChild(scroll);
        _list = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        _list.AddThemeConstantOverride("separation", 6);
        scroll.AddChild(_list);

        // the status pane: always the same height, whatever the texts say; long texts scroll inside it
        var statusPanel = new PanelContainer { CustomMinimumSize = new Vector2(0, StatusHeight) };
        _list.AddChild(statusPanel);
        _statusScroll = new ScrollContainer { HorizontalScrollMode = ScrollContainer.ScrollMode.Disabled };
        statusPanel.AddChild(_statusScroll);
        var status = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        status.AddThemeConstantOverride("separation", 4);
        _statusScroll.AddChild(status);
        Heading(status, "What the last button did");
        _status = Info(status);
        _status.Modulate = new Color(0.6f, 0.9f, 0.6f);
        _status.Text = "(what a button did shows here)";
        Heading(status, "What she decided");
        _decision = Info(status);
        Heading(status, "Last window she saw");
        _window = Info(status);
        Heading(status, "Contract as she sees it");
        _contract = Info(status);

        // the sections: each folds out, and which ones are open is remembered
        var folds = new HBoxContainer();
        _list.AddChild(folds);
        Button(folds, "Open all", () => FoldAll(false));
        Button(folds, "Close all", () => FoldAll(true));

        var box = Section("switches", "Test switches");
        _always = Check(box, "Always remark (ignore the 2 min cooldown and the chance)", on => { _brain.AlwaysRemark = on; Refresh(); });
        _pretend = Check(box, "Pretend the contract allows everything (nothing is saved)", on => { _brain.PretendAllowed = on; Refresh(); });
        Check(box, "Her eyes may go to the pointer", on => _brain.GazeFollows = on).SetPressedNoSignal(_brain.GazeFollows);
        Button(box, "Glance at the pointer now", () => Run(_brain.DebugGlance));

        box = Section("say", "Say a line now");
        Button(box, "Remark on the last window", () => _brain.RemarkNow());
        Button(box, "Remark on the last window, without the model", () => _brain.RemarkNow(false));
        Button(box, "Say a game line", () => _brain.SayNow("game"));
        Button(box, "Tell a joke or pun", () => _brain.TellJoke());
        Button(box, "Pretend it is 1 April (jokes, lines, glasses)", () => { _season.Select(new System.Collections.Generic.List<string>(_brain.Refs.Seasons).IndexOf("april_fools") + 2); Run(() => _brain.DebugAprilFools(true)); });
        Button(box, "April Fools: a legendary find that is an old boot", () => Run(_brain.DebugFakeFind));
        Button(box, "April Fools: she walks backwards for a minute", () => Run(_brain.DebugBackwards));
        Button(box, "April Fools: her silly walk for a minute", () => Run(_brain.DebugSillyWalk));
        Button(box, "April Fools: she is not in the crystal (click it)", () => Run(PopNothing));
        Button(box, "April Fools: the shop on its head (pretends it is 1 April)", () => { _season.Select(new System.Collections.Generic.List<string>(_brain.Refs.Seasons).IndexOf("april_fools") + 2); Run(() => { _brain.DebugAprilFools(true); return _brain.DebugShop(); }); });
        Button(box, "1 April is over (today again)", () => { _season.Select(0); Run(() => _brain.DebugAprilFools(false)); });
        Button(box, "\"Hi hungry, I'm Lily!\" (the next telling)", () => Run(_brain.DebugHi));
        Button(box, "Picked up right after a pun", () => Run(() => _brain.DebugGroan(false)));
        Button(box, "Picked up before the punchline", () => Run(() => _brain.DebugGroan(true)));
        Button(box, "Hum a carol", () => _brain.HumCarol());
        Button(box, "Complain about being ignored", () => _brain.SayNow("ignored"));
        Button(box, "Gremlin complaint", () => _brain.SayNow("gremlin"));
        Button(box, "Grabbed protest", () => _brain.SayNow("grabbed"));
        Button(box, "Nap: disturbed in her sleep", () => _brain.SayNow("nap_woken"));
        Button(box, "Nap: waking by herself", () => _brain.SayNow("nap_wake"));
        Button(box, "Nap: coins in her blanket", () => _brain.SayNow("nap_coins"));
        Button(box, "Tumble scream", () => _brain.SayNow("tumble"));
        Button(box, "Dizzy from spinning (spun)", () => _brain.SayNow("spun"));
        Button(box, "Very dizzy (spun hard)", () => _brain.SayNow("spun_hard"));
        Button(box, "Upside down", () => _brain.SayNow("upside_down"));
        Button(box, "Shaken about", () => _brain.SayNow("shaken"));
        Button(box, "Put down dizzy", () => _brain.SayNow("release_dizzy"));
        Button(box, "Crystal: sucked-in / popped-out cry", () => _brain.SayNow(System.Random.Shared.Next(2) == 0 ? "suck" : "pop"));
        Button(box, "Typing: long streak", () => _brain.SayNow("typing"));
        Button(box, "Typing: up late", () => _brain.SayNow("late"));
        Button(box, "Names: a line with her words for you and for other people", () => _brain.SayNow("names"));
        Button(box, "Names: reaction to a new name for you", () => _brain.SayNow("name"));
        Button(box, "Names: reaction to a new word for other people", () => _brain.SayNow("others"));
        Button(box, "Hide the bubble", () => _brain.HideBubble());

        var mischief = Section("mischief", "Mischief and weapons (needs 'pretend' or a signed contract)");
        box = Group(mischief, "Bow and arrows");
        Button(box, "Poke the pointer (cheeky, plain arrow)", () => Run(() => _brain.DebugPoke()));
        foreach (var kind in _brain.Arrows.All)
            if (kind.Id != "plain") { var id = kind.Id; Button(box, $"Shoot: {kind.Name}", () => Run(() => _brain.DebugArrow(id))); }
        Button(box, "Her bow: the next look", () => Run(() => _brain.DebugNextGear(GearArt.BowSlot)));
        Button(box, "Her bowstring: the next look", () => Run(() => _brain.DebugNextGear(GearArt.StringSlot)));
        box = Group(mischief, "Target practice (on the ground, any mischief choice)");
        Button(box, "Set up the target and shoot at it", () => Run(() => _brain.DebugTarget()));
        Button(box, "...every arrow in the gold", () => Run(() => _brain.DebugTarget(5)));
        Button(box, "...every arrow misses", () => Run(() => _brain.DebugTarget(-1)));
        Button(box, "How good is her aim?", () => Run(_brain.TargetSummary));
        box = Group(mischief, "Stealing the pointer");
        Button(box, "Steal the pointer (gremlin; records her motion to a file)", () => { BeforeSteal?.Invoke(); Run(_brain.DebugSteal); });
        Button(box, "...snatch it on a claw line swing", () => { BeforeSteal?.Invoke(); Run(_brain.DebugSwingGrab); });
        Button(box, "...swing over on the claw line and pounce on it from the air", () => { BeforeSteal?.Invoke(); Run(_brain.DebugSwingPounce); });
        Button(box, "...reel it in on the rope arrow, then run off with it", () => { BeforeSteal?.Invoke(); Run(_brain.DebugReelSteal); });
        Button(box, "...and coins keep falling out of it while she has it", () => { BeforeSteal?.Invoke(); Run(_brain.DebugCoinSteal); });
        // the weapons she forges, by size: one button per thing she can do with them, each with a random weapon of that size
        // (a new weapon action = one more row in WeaponActs)
        foreach (var (size, title) in new[] { ("small", "Small weapons (a random one each press)"), ("great", "Great weapons (a random one each press)") })
        {
            box = Group(mischief, title);
            foreach (var (label, doIt) in WeaponActs)
            {
                var (kind, run) = (size, doIt);
                Button(box, label, () => Run(() => run(this, kind)));
            }
            if (size == "great") Button(box, "Dragon standard: plant it, cheer beside it, the banner waves", () => Run(() => _brain.DebugWield("w_roman_standard", "plant_wave")));
            if (size == "great") Button(box, "Living sword: its eye looks about, watches the pointer and blinks", () => Run(() => _brain.DebugWield("w_evil_sword")));
            if (size == "great") Button(box, "Thruster hammer: its rockets fire as she swings", () => Run(() => _brain.DebugWield("w_scifi_hammer")));
            Button(box, "A sci-fi one: it comes out dark and lights up in her hands", () => Run(() => _brain.DebugWield(size == "great" ? "scifi_great" : "scifi_small")));
        }
        foreach (var (title, acts) in new[] { ("Wands (a random one each press)", WandActs), ("Shields (a random one each press)", ShieldActs) })
        {
            box = Group(mischief, title);
            foreach (var (label, doIt) in acts)
            {
                var run = doIt;
                Button(box, label, () => Run(() => run(this)));
            }
        }
        box = Group(mischief, "Swords of light with arts (a random one of the three stages each press)");
        foreach (var (label, doIt) in LightActs)
        {
            var run = doIt;
            Button(box, label, () => Run(() => run(this)));
        }
        box = Group(mischief, "Staffs and rods (a random one each press)");
        foreach (var (label, doIt) in CastActs)
        {
            var run = doIt;
            Button(box, label, () => Run(() => run(this)));
        }
        box = Group(mischief, "Instruments");
        foreach (var (label, doIt) in InstrumentActs)
        {
            var run = doIt;
            Button(box, label, () => Run(() => run(this)));
        }
        // the foam guns: aimed and fired, never swung; at the pointer she aims up or down at it and each dart that lines up knocks it a little
        box = Group(mischief, "Foam guns (a random foam gun each press)");
        foreach (var (label, doIt) in GunActs)
        {
            var run = doIt;
            Button(box, label, () => Run(() => run(this)));
        }
        box = Group(mischief, "Hole gun (its own: never mixed in with the foam guns; as a weapon and as a way about)");
        foreach (var (label, doIt) in HoleActs)
        {
            var run = doIt;
            Button(box, label, () => Run(() => run(this)));
        }
        box = Group(mischief, "Junk flinger (its own: never mixed in with the foam guns)");
        foreach (var (label, doIt) in FlingerActs)
        {
            var run = doIt;
            Button(box, label, () => Run(() => run(this)));
        }
        box = Group(mischief, "Any weapon in her hands");
        Button(box, "Shake what hangs from it (chain, cord, cloth)", () => Run(() => Body?.DebugShakeChain() ?? "no body in this mode"));
        Button(box, "Which weapons has she made, and what can she forge?", () => Run(_brain.ForgeSummary));
        Button(box, "Practise with one of the weapons she has made (her pick)", () => Run(() => _brain.DebugWield()));
        Button(box, "Spar: go up to the pointer and hit it with a small weapon", () => Run(() => _brain.DebugMelee("small")));
        Button(box, "Spar: go up to the pointer and hit it with a great weapon", () => Run(() => _brain.DebugMelee("great")));
        Sub(box, "One weapon by name: section 'Finds', actions '...forges it' and '...takes it out and swings it'.");

        BuildPresents();
        BuildLunar();
        BuildTraps();
        BuildThief();
        BuildExpeditions();

        box = Section("references", "References (say one now; the answer names franchise and moment)");
        var season = _season = new OptionButton();
        season.AddItem("Season: by the date");
        season.AddItem("Season: none");
        var seasons = new System.Collections.Generic.List<string>(_brain.Refs.Seasons);
        foreach (var s in seasons) season.AddItem($"Season: {s}");
        season.ItemSelected += i => { _brain.DebugSeason(i == 0 ? null : i == 1 ? "" : seasons[(int)i - 2]); };
        box.AddChild(season);
        Sub(box, "By moment");
        var moments = new HFlowContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        box.AddChild(moments);
        foreach (var m in _brain.Refs.Moments)
        {
            var on = m;
            Button(moments, on, () => Run(() => _brain.DebugReferenceOn(on)));
        }
        Sub(box, "Running gags (each press the next telling; her own count stays)");
        var gags = new HFlowContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        box.AddChild(gags);
        foreach (var g in _brain.Refs.Gags)
        {
            var name = g;
            Button(gags, name, () => Run(() => _brain.DebugGag(name)));
        }
        Button(gags, "How far is she?", () => Run(_brain.GagSummary));
        Button(gags, "Start them all over", () => Run(_brain.DebugForgetGags));
        Sub(box, "By franchise");
        var franchises = new HFlowContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        box.AddChild(franchises);
        foreach (var f in _brain.Refs.Franchises)
        {
            var name = f;
            Button(franchises, name, () => Run(() => _brain.DebugReferenceOf(name)));
        }
        Sub(box, "By theme");
        var themes = new HFlowContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        box.AddChild(themes);
        foreach (var t in _brain.Refs.Themes.Keys)
        {
            var name = t;
            Button(themes, name, () => Run(() => _brain.DebugReferenceOfTheme(name)));
        }

        var moodBox = Section("mood", "Mood (interest, boredom, energy, naughtiness)");
        Button(moodBox, "How is she, and what does it change?", () => Run(_brain.MoodSummary));
        box = Group(moodBox, "Set a number");
        Button(box, "Interest: none", () => Run(() => _brain.DebugMood("interest", 0)));
        Button(box, "Interest: full (relaxed, watching)", () => Run(() => _brain.DebugMood("interest", 1)));
        Button(box, "Boredom: none", () => Run(() => _brain.DebugMood("boredom", 0)));
        Button(box, "Boredom: full (restless)", () => Run(() => _brain.DebugMood("boredom", 1)));
        Button(box, "Energy: worn out", () => Run(() => _brain.DebugMood("energy", 0)));
        Button(box, "Energy: rested", () => Run(() => _brain.DebugMood("energy", 1)));
        Button(box, "Energy: rested with a reserve", () => Run(() => _brain.DebugMood("energy", 9)));
        Button(box, "Naughtiness: none", () => Run(() => _brain.DebugMood("naughtiness", 0)));
        Button(box, "Naughtiness: full", () => Run(() => _brain.DebugMood("naughtiness", 1)));
        Button(box, "As if she had just been shaken (adds naughtiness)", () => Run(() => (Body?.DebugHandled("shaken") ?? "no body in this mode") + " / " + _brain.MoodSummary()));
        box = Group(moodBox, "Pretend what the user is doing");
        foreach (var (label, context) in new[] { ("playing a game", "game"), ("watching a video", "video"), ("typing", "typing"), ("away from the computer", "idle") })
            Button(box, "Pretend: " + label, () => Run(() => _brain.DebugMood("see", 0, context)));
        Button(box, "Stop pretending (what is really there)", () => Run(() => _brain.DebugMood("really")));
        box = Group(moodBox, "Time and switch");
        Button(box, "Let 10 minutes pass for her mood", () => Run(() => _brain.DebugMood("minutes", 10)));
        Button(box, "Let an hour pass for her mood", () => Run(() => _brain.DebugMood("minutes", 60)));
        Button(box, "Mood off (every chance as written)", () => Run(() => _brain.DebugMood("off")));
        Button(box, "Mood on", () => Run(() => _brain.DebugMood("on")));

        box = Section("chat", "Chat (the note; the language model on this computer)");
        Button(box, "Open her right-click menu", () => Run(() => Body?.DebugMenu() ?? "no body in this mode"));
        Button(box, "Open the note", () => Run(() => Chat?.Open?.Invoke() ?? "no chat in this mode"));
        Button(box, "Ask her: 'hi lily! what are you up to?'", () => Run(() => Chat?.Ask?.Invoke("hi lily! what are you up to?") ?? "no chat in this mode"));
        Button(box, "Ask her: 'who won the battle of hastings?'", () => Run(() => Chat?.Ask?.Invoke("who won the battle of hastings?") ?? "no chat in this mode"));
        Button(box, "Helper program: what is it doing?", () => Run(() => Chat?.Status?.Invoke() ?? "no chat in this mode"));
        Button(box, "Helper program: start it now", () => Run(() => Chat?.Start?.Invoke() ?? "no chat in this mode"));
        Button(box, "Helper program: stop it now", () => Run(() => Chat?.Stop?.Invoke() ?? "no chat in this mode"));
        Button(box, "Switch: think on the graphics card / the processor (saved)", () => Run(() => Chat?.SwitchUse?.Invoke() ?? "no chat in this mode"));
        Button(box, "Forget the conversation", () => Run(() => Chat?.Forget?.Invoke() ?? "no chat in this mode"));
        Button(box, "Setup wizard: open it", () => Run(() => Chat?.Setup?.Invoke() ?? "no chat in this mode"));
        Button(box, "Setup rehearsal: she forgets the model, then install it from the note (downloads nothing)", () => Run(() => Chat?.Rehearse?.Invoke() ?? "no chat in this mode"));
        Button(box, "Looking things up in Wikipedia: on / off (saved)", () => Run(() => Chat?.SwitchLookup?.Invoke() ?? "no chat in this mode"));
        Button(box, "Looking up: what did she search and read for the last question?", () => Run(() => Chat?.LastLookup?.Invoke() ?? "no chat in this mode"));
        Button(box, "Ask her: 'how long do I boil an egg?' (a look-up, if it is on)", () => Run(() => Chat?.Ask?.Invoke("how long do I boil an egg?") ?? "no chat in this mode"));

        var outfitsBox = Section("outfits", "Outfits (seasonal and weather clothes)");
        Button(outfitsBox, "What does she wear, and why?", () => Run(_brain.OutfitSummary));
        if (_brain.Wardrobe is { } wardrobe)
        {
            // what she wears: her own picking, her own clothes, or one outfit (saved; the one that is on is marked)
            box = Group(outfitsBox, "What she wears (saved)");
            var wear = new HFlowContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
            box.AddChild(wear);
            var picks = new System.Collections.Generic.List<(string Choice, Button Button)>();
            void Pick(string label, string choice)
            {
                var b = new Button { Text = label, ToggleMode = true };
                b.Pressed += () => Run(() => _brain.SetOutfitChoice(choice) ? _brain.OutfitSummary() : $"no art for '{choice}'");
                wear.AddChild(b);
                picks.Add((choice, b));
            }
            Pick("She picks herself", Outfits.Auto);
            Pick("Her main outfit", Outfits.Own);
            foreach (var o in wardrobe.All) Pick(o.Name, o.Id);

            // opting out: an outfit without its tick is never put on by herself (picked by hand above it still works)
            box = Group(outfitsBox, "She may put it on by herself (untick to opt out; saved)");
            var allow = new HFlowContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
            box.AddChild(allow);
            var ticks = new System.Collections.Generic.List<(string Id, CheckBox Box)>();
            foreach (var o in wardrobe.All)
            {
                var id = o.Id;
                var tick = Check(allow, o.Name, on => Run(() => { _brain.SetOutfitAllowed(id, on); return _brain.OutfitSummary(); }));
                ticks.Add((id, tick));
            }
            void Mark()
            {
                foreach (var (choice, b) in picks) b.SetPressedNoSignal(choice == _brain.OutfitChoice);
                foreach (var (id, tick) in ticks) tick.SetPressedNoSignal(_brain.OutfitAllowed(id));
            }
            _brain.OutfitChoiceChanged += Mark;
            TreeExiting += () => _brain.OutfitChoiceChanged -= Mark;
            Mark();
            OutfitPicks = picks.ConvertAll(p => (p.Choice, p.Button));
            OutfitTicks = ticks.ConvertAll(t => (t.Id, t.Box));

            box = Group(outfitsBox, "Try her own picking");
            Button(box, "A change that is waiting: change now (with the sparkle)", () => Run(_brain.DebugOutfitNow));
            Button(box, "Say a line about what she wears", () => Run(_brain.DebugOutfitSay));
            Heading(box, "Pretend it is its day (she changes as she would by herself)");
            var days = new HFlowContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
            box.AddChild(days);
            foreach (var o in wardrobe.All)
            {
                if (!o.Dated) continue;
                var id = o.Id;
                Button(days, o.Name, () => Run(() => _brain.DebugOutfitDay(id)));
            }
            Button(days, "today again", () => Run(() => _brain.DebugOutfitDay(null)));
            Heading(box, "Pretend the weather (the hold time is skipped; she says her weather remark too)");
            var skies = new HFlowContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
            box.AddChild(skies);
            foreach (var (sky, temp, sea) in new (string, double, double?)[] { ("rain", 12, null), ("storm", 18, null), ("snow", -1, null), ("cloudy", 1, null), ("cloudy", 4, null), ("cloudy", 8, null), ("cloudy", 13, null), ("cloudy", 18, null), ("cloudy", 24, null), ("clear", 20, 17),
                ("clear", 26, 20), ("clear", 22, 20), ("clear", 26, 17), ("hot", 30, null), ("rain", 26, 20) })
                Button(skies, $"{sky}, {temp:0} degrees{(sea is { } w ? $", sea {w:0}" : "")}", () => Run(() => _brain.DebugOutfitSky(sky, temp, sea)));
        }

        box = Section("streamer", "Streamer mode (while the screen is recorded)");
        Button(box, "What is streamer mode doing?", () => Run(_brain.StreamerSummary));
        Button(box, "Switch it on by hand (as the tray does)", () => Run(() => { _brain.SetStreamerMode(true); return _brain.StreamerSummary(); }));
        Button(box, "Switch it off by hand (as the tray does)", () => Run(() => { _brain.SetStreamerMode(false); return _brain.StreamerSummary(); }));
        Button(box, "Pretend a recording program was opened", () => Run(() => _brain.DebugRecorder(true)));
        Button(box, "Pretend the recording program was closed", () => Run(() => _brain.DebugRecorder(false)));
        Button(box, "Recording programs switch it by themselves: on / off (saved)", () => Run(() => { _brain.SetStreamerAuto(!_brain.StreamerAuto); return _brain.StreamerSummary(); }));

        box = Section("steam", "Steam (what she says about a kind of page)");
        Button(box, "What is the watch on Steam doing?", () => Run(_brain.SteamStatus));
        Button(box, "Come over and stand in the window in front", () => Run(_brain.DebugSteamVisit));
        Button(box, "A game was started from Steam", () => Run(() => _brain.DebugSteamPlaying(true)));
        Button(box, "The game being played ended", () => Run(() => _brain.DebugSteamPlaying(false)));
        var steamKinds = new HFlowContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        box.AddChild(steamKinds);
        foreach (var page in _brain.SteamData.Pages)
        {
            var kind = page.Kind;
            Button(steamKinds, kind, () => Run(() => _brain.DebugSteam(kind)));
        }
        var diving = Section("food", "Food (dumpster diving, the gull, snacks)");
        Button(diving, "Dive into a dumpster (her own dice)", () => Run(() => _brain.DebugDive()));
        Button(diving, "Dive and find french fries (the gull comes: click it)", () => Run(() => _brain.DebugDive("fries")));
        Button(diving, "Dive and find nothing", () => Run(() => _brain.DebugDive("none")));
        Button(diving, "Crack a fortune cookie (sitting)", () => Run(_brain.DebugFortune));
        Button(diving, "Put one of each food in her stash", () => Run(() => _brain.DebugStashAll()));
        Button(diving, "Snack now (she has to be sitting)", () => Run(() => _brain.DebugSnack()));
        foreach (var recipe in _brain.CookingData.Recipes)
        {
            var id = recipe.Id;
            Button(diving, $"Make {id} now ({(recipe.With.Length > 0 ? recipe.With : recipe.Tool.Replace('_', ' '))} and ingredients given)", () => Run(() => _brain.DebugCook(id)));
        }
        foreach (var (tool, title) in new[] { (Behavior.CookingData.Pot, "In the copper pot"), (Behavior.CookingData.Oven, "In the dragon oven"), (Behavior.CookingData.Iron, "In the waffle iron") })
        {
            var better = Group(diving, $"{title} (given to her)");
            foreach (var dish in _brain.CookingData.Recipes.Where(r => r.MadeWith(tool)))
                Button(better, dish.Id.Replace('_', ' '), () => Run(() => _brain.DebugCook(dish.Id, better: true)));
        }
        var camp = Group(diving, "Without a pan");
        Button(camp, "The bread burns", () => Run(() => _brain.DebugCamp("snobrod", mishap: true)));
        Button(camp, "Sushi: the wooden dagger first", () => Run(() => _brain.DebugCamp("fish_roll", mishap: true)));
        foreach (var bowl in _brain.CookingData.Borrow["bowl"])
            Button(camp, $"Salad in: {_brain.Finds.ById(bowl.Id)?.Name}", () => Run(() => _brain.DebugCamp("garden_salad", bowl.Id)));
        foreach (var knife in _brain.CookingData.Borrow["knife"])
            Button(camp, $"Sushi{(knife.Show ? " show" : "")} with: {_brain.Finds.ById(knife.Id)?.Name}", () => Run(() => _brain.DebugCamp("fish_roll", knife.Id)));
        Button(camp, "Soup from a bowl (she has to be sitting)", () => Run(() => _brain.DebugEatSoup()));
        Button(diving, "Put one of each ingredient in her larder", () => Run(() => _brain.DebugStock()));
        Button(diving, "What can she cook?", () => Run(_brain.CookingSummary));
        var buffs = Group(diving, "What her own dishes do for her (as if she had just eaten one)");
        foreach (var buff in _brain.FoodData.Buffs)
            Button(buffs, $"{buff.Name}: {buff.Does}", () => Run(() => _brain.DebugBuff(buff.Id)));
        Button(buffs, "What is working in her now?", () => Run(_brain.BuffSummary));
        foreach (var by in _brain.FoodData.Buffs.Select(b => b.SpentBy).Distinct())
            Button(buffs, $"Use one up: {by}", () => Run(() => _brain.DebugSpend(by)));
        Button(buffs, "All of them gone", () => Run(() => _brain.DebugBuff("")));
        Button(buffs, "A flame out of her mouth (standing still)", () => Run(_brain.DebugHiccup));
        var fishing = Section("fishing", "Fishing (on the ground)");
        Button(fishing, "Fish now (rod given; one cast)", () => Run(() => _brain.DebugFish()));
        Button(fishing, "Help with the bite (as a click on the pond)", () => Run(() => _brain.DebugHelpFish()));
        var tackle = Group(fishing, "Her fishing rod");
        Button(tackle, "Any rod, line and bobber", () => Run(() => _brain.DebugRandomGear("fishing rod", GearArt.RodSlots)));
        foreach (var slot in GearArt.RodSlots) Button(tackle, $"The next {slot}", () => Run(() => _brain.DebugNextGear(slot)));
        var catches = Group(fishing, "The catch");
        Button(catches, "A small one", () => Run(() => _brain.DebugFish("perch")));
        Button(catches, "A big one that fights", () => Run(() => _brain.DebugFish("dunkleosteus")));
        Button(catches, "One she lets go", () => Run(() => _brain.DebugFish("golden_carp")));
        Button(catches, "A dead weight", () => Run(() => _brain.DebugFish("boot")));
        Button(catches, "It gets away", () => Run(() => _brain.DebugFish("slipped")));
        var chests = Group(fishing, "A chest on the line");
        Button(chests, "Any chest", () => Run(() => _brain.DebugFish("chest")));
        foreach (var chest in _brain.FishingData.Chests)
        {
            var id = chest.Picture;
            Button(chests, chest.Name + (chest.Curse.Length > 0 ? " (cursed)" : ""), () => Run(() => _brain.DebugFish(id)));
        }
        Button(chests, "Touch the cursed one over her head (as a click)", () => Run(_brain.DebugTouchChest));
        foreach (var water in _brain.FishingData.Waters)
        {
            var there = Group(fishing, $"At the {water.Name}");
            var waterId = water.Id;
            Button(there, "whatever bites", () => Run(() => _brain.DebugFish(waterId)));
            foreach (var fish in _brain.FishingData.Kinds.Where(f => f.Water == waterId))
            {
                var id = fish.Id;
                Button(there, fish.Name, () => Run(() => _brain.DebugFish(id)));
            }
            foreach (var id in (water.Finds?.Of ?? System.Array.Empty<string>()).Concat(water.Larder?.Of ?? System.Array.Empty<string>()))
                Button(there, id.Replace('_', ' '), () => Run(() => _brain.DebugFish(id)));
        }
        var bites = Group(fishing, "Junk");
        foreach (var rubbish in _brain.FishingData.JunkFinds)
        {
            var id = rubbish;
            Button(bites, id.Replace('_', ' '), () => Run(() => _brain.DebugFish(id)));
        }
        Button(fishing, "What has she caught?", () => Run(_brain.FishingSummary));
        var hunt = Section("hunt", "Hunting trap (on the ground)");
        Button(hunt, "Set the trap now (trap and bait given)", () => Run(() => _brain.DebugHunt()));
        foreach (var kind in _brain.HuntData.Shadows)
        {
            var id = kind.Id;
            Button(hunt, $"Caught: {kind.Name}", () => Run(() => _brain.DebugHunt(id, "caught")));
        }
        Button(hunt, "The sneaky one is quicker and takes the bait", () => Run(() => _brain.DebugHunt("sly", "stolen")));
        Button(hunt, "Only a boot", () => Run(() => _brain.DebugHunt("small", "boot")));
        Button(hunt, "Help her hold the crate (as a click on it)", () => Run(_brain.DebugHoldCrate));
        Button(hunt, "Trap, bait and meat?", () => Run(_brain.HuntSummary));
        var garden = Section("plants", "Plants on the taskbar");
        Button(garden, "A patch now (can given)", () => Run(() => _brain.DebugSprout()));
        foreach (var crop in _brain.PlantData.Crops)
        {
            var id = crop.Id;
            Button(garden, $"A {id} patch", () => Run(() => _brain.DebugSprout(id)));
        }
        Button(garden, "Tiberium: the field full grown now", () => Run(_brain.DebugGrowField));
        Button(garden, "Tiberium: a crystal shatters (as if clicked)", () => Run(_brain.DebugShatter));
        Button(garden, "Cow plant: grown, its cake held out", () => Run(_brain.DebugGrowCow));
        Button(garden, "Cow plant: knock on it (as if clicked)", () => Run(_brain.DebugKnock));
        Button(garden, "Mandrake: she pulls it, it screams", () => Run(() => _brain.DebugMandrake(false)));
        Button(garden, "Mandrake: the same with her ears covered", () => Run(() => _brain.DebugMandrake(true)));
        Button(garden, "Sunflower: full grown and shining", () => Run(_brain.DebugShine));
        Button(garden, "Sunflower: a sun now", () => Run(_brain.DebugSun));
        Button(garden, "Sunflower: a sun is caught (as if clicked)", () => Run(_brain.DebugCatchSun));
        Button(garden, "Harvest moon: up it comes", () => Run(_brain.DebugMoon));
        Button(garden, "Harvest moon: when is the real full moon?", () => Run(_brain.DebugFullMoon));
        Button(garden, "Rootlings: she plucks them and leads them", () => Run(() => _brain.DebugCrew(true)));
        Button(garden, "Rootlings: only let them stand there", () => Run(() => _brain.DebugCrew(false)));
        Button(garden, "Bomb flower: she plucks it", () => Run(() => _brain.DebugBomb(true)));
        Button(garden, "Bomb flower: only let it stand there", () => Run(() => _brain.DebugBomb(false)));
        Button(garden, "Dandelion: she blows it bare", () => Run(() => _brain.DebugDandelion(true)));
        Button(garden, "Dandelion: only let it stand there", () => Run(() => _brain.DebugDandelion(false)));
        Button(garden, "Sleepy poppies: she falls asleep beside them", () => Run(() => _brain.DebugPoppies(true)));
        Button(garden, "Sleepy poppies: only let them stand there", () => Run(() => _brain.DebugPoppies(false)));
        Button(garden, "Dancing flower: she dances with it", () => Run(() => _brain.DebugGroove("dance")));
        Button(garden, "Dancing flower: she plays for it", () => Run(() => _brain.DebugGroove("play")));
        Button(garden, "Dancing flower: only let it stand there", () => Run(() => _brain.DebugGroove("")));
        Button(garden, "Piranha plant: she teaches it manners", () => Run(() => _brain.DebugPiranha(true)));
        Button(garden, "Piranha plant: only let it stand there", () => Run(() => _brain.DebugPiranha(false)));
        Button(garden, "Beanstalk: up she goes", () => Run(() => _brain.DebugBeanstalk(false)));
        Button(garden, "Beanstalk: the same, with the golden egg", () => Run(() => _brain.DebugBeanstalk(true)));
        Button(garden, "Beanstalk: tug at her while she climbs", () => Run(_brain.DebugStalkTug));
        Button(garden, "Pea shooter: full grown, it takes aim", () => Run(_brain.DebugPeaShooter));
        Button(garden, "Pea shooter: a burst at the pointer now", () => Run(_brain.DebugPeaBurst));
        Button(garden, "Pea shooter: a disc goes up, it shoots it down", () => Run(_brain.DebugPeaDisc));
        Button(garden, "Pea shooter: all shot, its pod ripe", () => Run(_brain.DebugPeaRipe));
        Button(garden, "Fifty rolls of the dice: which event plants?", () => Run(_brain.DebugPlantDice));
        Button(garden, "See to the patch now", () => Run(() => _brain.DebugTend()));
        Button(garden, "What is growing?", () => Run(_brain.PlantSummary));
        var space = Section("meteor", "Meteors");
        Sub(space, "By itself one comes every one and a half to three hours, on a pause of hers, while you are there. A star only between 20 and 6.");
        Button(space, "One comes down now (her own dice)", () => Run(() => _brain.DebugMeteor()));
        foreach (var kind in _brain.MeteorData.Kinds)
        {
            var id = kind.Id;
            Button(space, $"This kind: {id}", () => Run(() => _brain.DebugMeteor(id)));
        }
        Button(space, "One onto another monitor", () => Run(() => _brain.DebugMeteor("", true)));
        Button(space, "Leathery egg: it opens now", () => Run(_brain.DebugOpenEgg));
        foreach (var baby in _brain.MeteorData.Kinds.SelectMany(k => k.Babies))
        {
            var id = baby.Id;
            Button(space, $"Dinosaur egg: with the {id} in it", () => Run(() => _brain.DebugDino(id)));
        }
        foreach (var piece in _brain.MeteorData.Kinds.SelectMany(k => k.Pieces))
        {
            var id = piece.Id;
            Button(space, $"Space junk: the {id}", () => Run(() => _brain.DebugJunk(id)));
        }
        Button(space, "Dinosaur egg: on to the next part", () => Run(_brain.DebugDinoNext));
        Button(space, "Hit the rock (as if clicked)", () => Run(_brain.DebugHitMeteor));
        Button(space, "A hundred rolls of the dice: which kinds?", () => Run(_brain.DebugMeteorDice));
        Button(space, "What is here, when is the next?", () => Run(_brain.MeteorSummary));
        var walker = Section("walker", "Walking machine");
        Sub(walker, "It visits by itself every 6 to 12 days, on a pause of hers, while you are there. Right-click it: goodbye for today.");
        Button(walker, "It comes now: the whole visit", () => Run(() => _brain.DebugWalker()));
        Button(walker, "It comes: hello, then the sync", () => Run(() => _brain.DebugWalker("sync")));
        Button(walker, "It comes: hello, then the race", () => Run(() => _brain.DebugWalker("race")));
        Button(walker, "It comes: hello, then the gift", () => Run(() => _brain.DebugWalker("gift")));
        Button(walker, "It comes: hello, then the goodbye", () => Run(() => _brain.DebugWalker("bye")));
        Button(walker, "Goodbye for today (as with a right-click)", () => Run(_brain.DebugWalkerBye));
        Button(walker, "Gone at once", () => Run(_brain.DebugWalkerGone));
        Button(walker, "What is here, when is the next?", () => Run(_brain.WalkerSummary));
        var purse = Section("drack", "Drack (her purse and the coin pop)");
        Button(purse, "Earn 37c", () => Run(() => _brain.DebugPay(37)));
        Button(purse, "Earn 2s 15c", () => Run(() => _brain.DebugPay(215)));
        Button(purse, "Earn 1g 2s 30c", () => Run(() => _brain.DebugPay(10230)));
        Button(purse, "A drop off the pointer", () => Run(_brain.DebugDrop));
        Button(purse, "What is in her purse?", () => Run(_brain.PurseSummary));
        Button(purse, "Empty her purse", () => Run(_brain.DebugEmptyPurse));
        var shop = Section("shop", "Shop");
        Sub(shop, "By itself it comes every one and a half to two and a half hours, while you are there.");
        Button(shop, "The shop comes now (its sign, fresh stock)", () => Run(_brain.DebugShop));
        Button(shop, "Open the shop sheet", () => Run(_brain.DebugShopSheet));
        Button(shop, "The sign: shrink and fade now, or back", () => Run(_brain.DebugShopSign));
        Button(shop, "Last call: it packs up in 30 seconds", () => Run(_brain.DebugShopLastCall));
        Button(shop, "What does it sell?", () => Run(_brain.ShopSummary));
        Button(shop, "Buy something she can afford", () => Run(_brain.DebugBuy));
        Button(shop, "Look over the next thing bought (first time only)", () => Run(_brain.DebugLook));
        Button(shop, "Set something aside for the next visit", () => Run(_brain.DebugSetAside));
        Button(shop, "The shop leaves", () => Run(_brain.DebugShopLeaves));
        var digging = Section("digging", "Digging (on the ground)");
        box = Group(digging, "Dig now");
        Button(box, "Dig (her own dice: rarity first, then what kind of thing)", () => Run(() => _brain.DebugDig()));
        Button(box, "Her pickaxe: any four parts", () => Run(() => _brain.DebugRandomGear("pickaxe", GearArt.PickSlots)));
        foreach (var (slot, part) in new[] { (GearArt.ShaftSlot, "shaft"), (GearArt.CoreSlot, "core"), (GearArt.LeftSlot, "left pick (it strikes)"), (GearArt.RightSlot, "right pick") })
            Button(box, $"Her pickaxe: the next {part}", () => Run(() => _brain.DebugNextGear(slot)));
        Button(box, "Dig, look it over and keep it (whatever it is)", () => Run(() => _brain.DebugDig("", true)));
        Button(box, "Dig, look it over and toss it (whatever it is)", () => Run(() => _brain.DebugDig("", false)));
        Sub(box, "Dig up something of one rarity");
        var tiers = new HFlowContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        box.AddChild(tiers);
        foreach (var r in _brain.Finds.Rarities)
        {
            var id = r.Id;
            Button(tiers, id, () => Run(() => _brain.DebugDig(id)));
        }
        Sub(box, "Dig up something of one category (her own dice for the rarity)");
        var kinds = new HFlowContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        box.AddChild(kinds);
        foreach (var c in _brain.Finds.Categories)
        {
            if (c.Made) continue;                           // weapons are forged, never dug up
            var id = c.Id;
            Button(kinds, c.Name, () => Run(() => _brain.DebugDig(id)));
        }
        box = Group(digging, "Loot boxes (her own dice for the rarity, or legendary)");
        var boxes = new HFlowContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        box.AddChild(boxes);
        foreach (var b in _brain.Finds.Boxes)
        {
            var id = b.Id;
            Button(boxes, b.Name, () => Run(() => _brain.DebugDigBox(id)));
            Button(boxes, $"{b.Name}, legendary", () => Run(() => _brain.DebugDigBox(id, "legendary")));
        }
        box = Group(digging, "Her cube (three of a kind in, one better thing out)");
        var cube = new HFlowContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        box.AddChild(cube);
        Button(cube, "What can she cube?", () => Run(_brain.CubeSummary));
        Button(cube, "Cube now (her own spares)", () => Run(() => _brain.DebugCube()));
        // one find of each rarity that can go in (she is given the copies first), and one piece of junk
        var samples = new System.Collections.Generic.List<Lily.Behavior.Finds.Find>();
        for (var tier = 0; tier < _brain.Finds.Rarities.Count - 1; tier++)
            if (System.Linq.Enumerable.FirstOrDefault(_brain.Finds.All, f => !f.Junk && f.Rarity == tier) is { } sample) samples.Add(sample);
        if (System.Linq.Enumerable.FirstOrDefault(_brain.Finds.All, f => f.Junk) is { } junk) samples.Add(junk);
        foreach (var sample in samples)
        {
            var what = sample.Id;
            Button(cube, $"Cube: {(sample.Junk ? "junk" : _brain.Finds.RarityOf(sample).Id)} ({sample.Name})", () => Run(() => _brain.DebugCube(what)));
        }
        box = Group(digging, "Forge (a weapon out of the cube, from a recipe of finds, once each)");
        var forge = new HFlowContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        box.AddChild(forge);
        Button(forge, "What can she forge?", () => Run(_brain.ForgeSummary));
        Button(forge, "What is she saving up for, and what is missing?", () => Run(_brain.SavingSummary));
        Button(forge, "Dig up something she is saving up for", () => Run(_brain.DebugDigWanted));
        Button(forge, "Forge now (what she has the things for)", () => Run(() => _brain.DebugForge()));
        Button(forge, "Forge something she lacks (given the things first)", () => Run(() => _brain.DebugForge("?")));
        Button(forge, "Forge a weapon with something hanging from it", () => Run(() =>
        {
            var ids = Body == null ? new System.Collections.Generic.List<string>() : System.Linq.Enumerable.ToList(Body.HangingFinds);
            return ids.Count == 0 ? "no weapon has anything hanging from it" : _brain.DebugForge(ids[(int)(GD.Randi() % ids.Count)]);
        }));
        Button(forge, "Shake the chain (while she holds such a weapon up)", () => Run(() => Body?.DebugShakeChain() ?? "no body in this mode"));
        box = Group(digging, "Digging level");
        var levels = new HFlowContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        box.AddChild(levels);
        Button(levels, "What level?", () => Run(_brain.LevelSummary));
        Button(levels, "Level up now", () => Run(() => _brain.DebugAddXp()));
        Button(levels, "Add 500 experience", () => Run(() => _brain.DebugAddXp(500)));
        Button(levels, "Give her every skill cape", () => Run(() => _brain.DebugCapes()));
        Button(levels, "Back to level 1", () => Run(() => _brain.DebugSetLevel(1)));
        Button(levels, "Call the wish dragon (gives the seven orbs)", () => Run(_brain.DebugWish));
        Button(levels, "Her wings: the next set (then off)", () => Run(_brain.DebugNextWings));
        foreach (var craft in _brain.Finds.Cosmetics.Where(c => c.Recipe != null))
        {
            var id = craft.Id;
            Button(levels, $"Craft in the cube: {craft.Name} (given the things first)", () => Run(() => _brain.DebugMake(id)));
        }
        foreach (var m in _brain.Finds.Milestones)
        {
            var at = m;
            Button(levels, $"Reach {at}", () => Run(() => { _brain.DebugSetLevel(at - 1); return _brain.DebugAddXp(); }));
        }

        // every find by name: one switch says what pressing a find does, so each find can be tried in each of her actions
        var findsBox = Section("finds", "Finds (try one find directly)");
        box = Group(findsBox, "Her collection");
        Button(box, "What is in her collection?", () => Run(_brain.CollectionSummary));
        Button(box, "Pouch: take a kept find out, look at it, put it back (her pick)", () => Run(() => _brain.DebugProp()));
        Button(box, "Pouch: take a kept find out, throw it, fetch it (her pick, on the ground)", () => Run(() => _brain.DebugProp("", true)));
        Button(box, "Dice: throw a random die and read the number (on the ground)", () => Run(() => _brain.DebugDice()));
        box = Group(findsBox, "Pressing a find's name...");
        var act = new OptionButton();
        foreach (var (title, _) in FindActs) act.AddItem(title);
        box.AddChild(act);
        Sub(box, "The colour is the rarity. Finds she does not own are lent for the action, not added.");
        foreach (var c in _brain.Finds.Categories)
        {
            var inCategory = System.Linq.Enumerable.ToList(System.Linq.Enumerable.OrderBy(
                System.Linq.Enumerable.Where(_brain.Finds.All, f => f.Category == c.Id), f => f.Rarity));
            if (inCategory.Count == 0) continue;
            box = Group(findsBox, $"{c.Name} ({inCategory.Count})");
            var flow = new HFlowContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
            box.AddChild(flow);
            foreach (var f in inCategory)
            {
                var find = f;
                var b = new Button { Text = find.Name, TooltipText = $"{find.Id} ({_brain.Finds.RarityOf(find).Id})" };
                b.AddThemeColorOverride("font_color", _brain.Finds.RarityOf(find).Colour.Lerp(Colors.White, 0.35f));
                b.Pressed += () => Run(() => FindActs[act.Selected].Do(_brain, find));
                flow.AddChild(b);
            }
        }

        if (Body != null)
        {
            var body = Body;
            box = Section("body", "Body: do it now");
            var group = Group(box, "Getting about");
            Button(group, "Wander now", () => Run(body.DebugWander));
            Button(group, "Stay around this spot (on / off)", () => Run(body.DebugStayNear));
            Button(group, "Jump to the other screen", () => Run(body.DebugJumpToOtherScreen));
            Button(group, "Sit down (on a window or the taskbar)", () => Run(body.DebugSit));
            Button(group, "Nap: lie down and sleep (press again to wake her)", () => Run(() => body.DebugNap()));
            Button(group, "Nap: a short one (20 seconds)", () => Run(() => body.DebugNap(20)));
            Button(group, "Nap: wake up with coins in the blanket", () => Run(_brain.DebugNapCoins));
            Button(group, "Taskbar: where are the icons, where would she sit?", () => Run(body.DebugTaskbar));
            Button(group, "Taskbar hidden / showing: hop to the screen bottom and back", () => Run(body.DebugSinkGround));

            group = Group(box, "Windows");
            Button(group, "Climb a window in reach", () => Run(body.DebugClimb));
            Button(group, "Hop onto the window in front", () => Run(body.DebugVisitFrontWindow));
            Button(group, "Hop down from her window", () => Run(body.DebugLeaveWindow));

            group = Group(box, "Ledges inside windows");
            Button(group, "Test ledge across the front window (on / off)", () => Run(ToggleTestLedge));
            Button(group, "Hop onto one in the front window", () => Run(HopOntoLedge));
            Button(group, "What is there?", () => Run(ListLedges));

            group = Group(box, "Claw line");
            Button(group, "Any four parts", () => Run(() => _brain.DebugRandomGear("claw line", GearArt.ClawSlots)));
            foreach (var slot in GearArt.ClawSlots) Button(group, $"The next {slot}", () => Run(() => _brain.DebugNextGear(slot)));
            Button(group, "Shoot up onto a window", () => Run(body.DebugHookClimb));
            Button(group, "Swing across the screen from its top", () => Run(body.DebugHookSwing));
            Button(group, "Swing over to another monitor", () => Run(body.DebugHookSwingAcross));

            group = Group(box, "Hiding");
            Button(group, "Behind a window and peek (on a window)", () => Run(body.DebugHidePeek));
            Button(group, "Behind a window, come out the other side (on a window)", () => Run(body.DebugHideTravel));
            Button(group, "Beside a low window, lean out", () => Run(body.DebugHideSide));
            Button(group, "Beside a low window, exit other side", () => Run(body.DebugHideSideTravel));

            group = Group(box, "Pouch");
            Button(group, "Take out the bow, put it back", () => Run(() => body.DebugPouch("bow")));
            Button(group, "Take out the claw line, put it back", () => Run(() => body.DebugPouch("hook")));
            Button(group, "Bow out, fetch an arrow, put both back", () => Run(() => body.DebugPouch("arrow")));

            group = Group(box, "Being handled");
            Button(group, "Drop her from a height", () => Run(body.DebugDrop));
            Button(group, "Throw her (tumble)", () => Run(body.DebugTumble));
            Button(group, "Locked in a scene for 10 seconds (try to pick her up)", () => Run(() => body.DebugScene()));
            Button(group, "Hanging: her own wriggling on / off", () => Run(body.DebugToggleNudges));
            Button(group, "Hanging: wriggle now (while she hangs)", () => Run(body.DebugNudge));

            group = Group(box, "Crystal");
            Button(group, "Suck her into a crystal (hides her)", () => Run(SuckIn));
            Button(group, "Pop her out of a crystal", () => Run(PopOut));
        }

        if (Sprite != null)
        {
            var sprite = Sprite;
            box = Section("faces", "Faces (show on front-facing poses; 'normal' clears)");
            var flow = new HFlowContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
            box.AddChild(flow);
            Button(flow, "normal", () => Run(() => { sprite.SetFace(null); return "her normal face"; }));
            foreach (var face in sprite.FaceNames)
            {
                var name = face;
                Button(flow, name, () => Run(() => !sprite.SetFace(name) ? $"no face called {name}"
                    : sprite.FaceShowing ? $"face: {name}" : $"face: {name} (set; it shows when she next faces the front, now: {sprite.Current})"));
            }
        }

        box = Section("face_moments", "Face of a moment (with the mischief she has now)");
        var faceMoments = new HFlowContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        box.AddChild(faceMoments);
        foreach (var m in _brain.Faces.Names)
        {
            var moment = m;
            Button(faceMoments, moment, () => Run(() => _brain.DebugFace(moment)));
        }

        box = Section("contract", "Contract and intro");
        Button(box, "Clear the contract (blank scroll, file deleted)", () => Run(ClearContract));
        Button(box, "Replay the intro (preview, saves nothing)", () => Run(ReplayIntro));
        Button(box, "Reset everything and run the first-start intro", () => Run(ResetAll));

        var note = Info(_list);
        note.Text = "Click another program, then look here. Her desktop events skip this window, so she never reacts to it.";
        note.Modulate = new Color(1, 1, 1, 0.6f);

        _brain.Changed += Refresh;
        Refresh();
    }

    public override void _ExitTree() => _brain.Changed -= Refresh;

    /// <summary>Opens the window beside the others, without taking over the screen. The first time it takes the size it had last time,
    /// or one that fits its widest button and most of the screen's height; after that it keeps the size the user gave it.</summary>
    public void Open(Rect2I screen)
    {
        const int Edge = 40;
        var room = screen.Size - new Vector2I(2 * Edge, 2 * Edge);
        if (!_sized && _root != null)
        {
            _sized = true;
            var need = _root.GetCombinedMinimumSize() * TextScale;
            var size = _savedSize.X > 0 ? _savedSize : new Vector2I((int)need.X + Mathf.RoundToInt(16 * TextScale), Mathf.RoundToInt(860 * TextScale));     // 16 = room for the scroll bar
            Size = new Vector2I(Mathf.Clamp(size.X, MinSize.X, Mathf.Max(MinSize.X, room.X)), Mathf.Clamp(size.Y, MinSize.Y, Mathf.Max(MinSize.Y, room.Y)));
        }
        Position = screen.Position + new Vector2I(Edge, Edge);
        Visible = true;
        Refresh();
    }

    public void Close()
    {
        if (Visible) SaveLayout();
        Visible = false;
    }

    /// <summary>A fold-out section of the list. The key is what is remembered, so a title can be reworded freely.</summary>
    VBoxContainer Section(string key, string title)
    {
        var fold = new FoldableContainer { Title = title, Folded = !_open.Contains(key), SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        var inner = new VBoxContainer();
        inner.AddThemeConstantOverride("separation", 6);
        fold.AddChild(inner);
        fold.FoldingChanged += _ => { if (!_quiet) SaveLayout(); };
        _sections[key] = fold;
        _list.AddChild(fold);
        return inner;
    }

    void FoldAll(bool folded)
    {
        _quiet = true;
        foreach (var fold in _sections.Values) fold.Folded = folded;
        _quiet = false;
        SaveLayout();
    }

    /// <summary>Remembers the open sections, and the window's size (user://settings.cfg, [debug]).</summary>
    void SaveLayout()
    {
        var cfg = new ConfigFile();
        cfg.Load(SettingsFile);
        var open = new System.Collections.Generic.List<string>();
        foreach (var (key, fold) in _sections) if (!fold.Folded) open.Add(key);
        cfg.SetValue(SettingsSection, "open", open.ToArray());
        if (_sized) cfg.SetValue(SettingsSection, "size", Size);
        cfg.Save(SettingsFile);
    }

    string SuckIn()
    {
        if (Transit == null || Tray == null) return "the crystal needs the normal mode";
        if (Transit.Busy) return "a crystal effect is running";
        if (Body is { Asleep: true }) return "she is hidden already";
        Transit.SuckIn(() => Tray.SetHidden(true));
        return "she is sucked into a crystal and hidden: 'Show Lily' (or Pop out) lets her out";
    }

    string PopNothing()
    {
        if (Transit == null || Tray == null) return "the crystal needs the normal mode";
        if (Transit.Busy) return "a crystal effect is running";
        if (Tray.Hidden) return "she is hidden: show her first";
        Transit.PopNothing(null, _brain.CrystalPrankOver);
        return "a crystal comes and waits for your click. she is not in it";
    }

    string PopOut()
    {
        if (Transit == null || Tray == null) return "the crystal needs the normal mode";
        if (Transit.Busy) return "a crystal effect is running";
        if (Tray.Hidden) { Tray.SetHidden(false); return "she comes out of the crystal"; }
        Transit.PopOut();
        return "she steps into the crystal's place and comes out of it";
    }

    /// <summary>The frontmost program window that is not one of her own (a press on this window makes it the front one otherwise).</summary>
    WindowId FrontProgramWindow()
    {
        var all = Ledges?.Inner.StandableWindows(int.MinValue);
        return all is { Count: > 0 } ? all[0] : WindowId.None;
    }

    string ToggleTestLedge()
    {
        if (Ledges == null || LedgeTest == null) return "not available in this mode";
        var front = FrontProgramWindow();
        if (front.IsNone) return "there is no program window";
        var on = LedgeTest.Toggle(front);
        Ledges.Invalidate();
        var n = Ledges.LedgesOf(front).Count;      // (also works the ledges of a window out that was never asked about)
        return on ? $"a test ledge now runs across the front window, a little below its middle ({n} ledge(s) there): she can climb, hook and stand on it"
                  : "the test ledge is gone: if she stood on it she drops";
    }

    string HopOntoLedge()
    {
        if (Ledges == null || Body == null) return "not available in this mode";
        var front = FrontProgramWindow();
        var ledges = front.IsNone ? null : Ledges.LedgesOf(front);
        if (ledges == null || ledges.Count == 0) return "the front window has no ledges (no layout for its program, or Clause 3 and 4 are both off): the test ledge button makes one";
        var pick = ledges[(int)(GD.Randi() % (uint)ledges.Count)];
        return Body.PerchOn(pick) ? $"she hops onto the ledge '{Ledges.KeyOf(pick)}'" : $"she cannot stand on '{Ledges.KeyOf(pick)}' (too near the top of the screen for her, or she is busy)";
    }

    string ListLedges()
    {
        if (Ledges == null) return "not available in this mode";
        var lines = new System.Collections.Generic.List<string>();
        foreach (var id in Ledges.StandableWindows(int.MinValue))
        {
            if (!Ledges.IsLedge(id) || !Ledges.TryGetBounds(id, out var r)) continue;
            var seen = Ledges.IsTopEdgeVisible(id, r.X + r.Width / 2) ? "" : ", covered in the middle";
            lines.Add($"'{Ledges.KeyOf(id)}' at x {r.X}..{r.Right}, y {r.Y}{(Ledges.IsQuiet(id) ? ", quiet" : "")}{seen}");
        }
        var status = LedgeStatus?.Invoke() is { Length: > 0 } st ? $" ({st})" : "";
        return (lines.Count == 0 ? "no ledges in any window" : $"{lines.Count} ledge(s): " + string.Join("; ", lines)) + status;
    }

    void Run(System.Func<string>? action)
    {
        _status.Text = action?.Invoke() ?? "not available in this mode";
        _statusScroll.ScrollVertical = 0;                      // the answer is the pane's first line
    }

    void Refresh()
    {
        if (_window == null) return;
        var id = _brain.LastForeign;
        if (id.IsNone) _window.Text = "(none yet: click another program)";
        else
        {
            var info = _sensor.GetInfo(id);
            _window.Text = $"title: {info.Title}\nprogram: {info.Program}";
        }
        _decision.Text = _brain.LastDecision;
        _contract.Text = _brain.ContractSummary();
    }

    static void Heading(Container parent, string text)
    {
        var l = new Label { Text = text };
        l.AddThemeColorOverride("font_color", new Color(0.95f, 0.75f, 0.4f));
        parent.AddChild(l);
    }

    /// <summary>
    /// What she can do with a weapon, for the 'Small weapons' and 'Great weapons' groups: each is tried with a random weapon
    /// of that size ("small" / "great"). She is given what the action needs first.
    /// </summary>
    static readonly (string Title, System.Func<DebugWindow, string, string> Do)[] WeaponActs =
    {
        ("Take one out and swing it (lent if she has not made it)", (w, size) => w._brain.DebugWield(size)),
        ("Move: jump slash", (w, size) => w._brain.DebugWield(size, "jump_slash")),
        ("Move: rising cut", (w, size) => w._brain.DebugWield(size, "rising_cut")),
        ("Move: jump and circle cut", (w, size) => w._brain.DebugWield(size, "jump_circle")),
        ("Move: low leap (a key sword with a wide guard)", (w, size) => w._brain.DebugWield(size, "front_leap")),
        ("Move: low circle cut (the same swords)", (w, size) => w._brain.DebugWield(size, "front_circle")),
        ("Forge one and hold it up", (w, size) => w._brain.DebugForge(size)),
        ("Forge one with something hanging from it", (w, size) => w._brain.DebugForge(size, true)),
    };

    /// <summary>What she can do with the wands: one hand, small quick spells.</summary>
    static readonly (string Title, System.Func<DebugWindow, string> Do)[] WandActs =
    {
        ("Cast at the pointer: go up to it, aim and cast (lent if she has not made it)", w => w._brain.DebugMelee("wand")),
        ("Take one out and cast straight ahead", w => w._brain.DebugWield("wand")),
        ("Cast: a flick", w => w._brain.DebugWield("wand", "wand_flick")),
        ("Cast: a swish and a flick", w => w._brain.DebugWield("wand", "wand_swish")),
        ("Cast: three quick ones", w => w._brain.DebugWield("wand", "wand_patter")),
        ("Forge one and hold it up", w => w._brain.DebugForge("wand")),
        ("Special: elder wand (a beam that finds it), at the pointer", w => w._brain.DebugMelee("w_elder_wand")),
        ("Special: feather-core wand (a bird of fire), at the pointer", w => w._brain.DebugMelee("w_feather_wand")),
        ("Special: vine wand (holds it for a second), at the pointer", w => w._brain.DebugMelee("w_vine_wand")),
        ("Special: mended wand (whatever comes out), at the pointer", w => w._brain.DebugMelee("w_mended_wand")),
        ("Special: claw wand (a green snake), at the pointer", w => w._brain.DebugMelee("w_claw_wand")),
        ("Special: star wand (stars and hearts), at the pointer", w => w._brain.DebugMelee("w_star_wand")),
        ("Special: peppermint wand (sweets), at the pointer", w => w._brain.DebugMelee("w_mint_wand")),
        ("Special: conjurer's wand (cards; the pointer vanishes), at the pointer", w => w._brain.DebugMelee("w_conjurer_wand")),
        ("Laser pointer: a red dot the pointer runs after, at the pointer", w => w._brain.DebugMelee("w_scifi_wand")),
        ("Laser pointer: only the dot, straight ahead", w => w._brain.DebugWield("w_scifi_wand")),
        ("Mended wand: always another wand's spell", w => w._brain.DebugMisfire("borrow")),
        ("Mended wand: always backwards", w => w._brain.DebugMisfire("back")),
        ("Mended wand: always a puff of smoke", w => w._brain.DebugMisfire("puff")),
        ("Peppermint wand: she eats the sweet", w => w._brain.DebugMisfire("eats")),
        ("Mended wand: its own dice again", w => w._brain.DebugMisfire("")),
    };

    /// <summary>What she can do with the three stages of the sword of light (Brain.Arts.cs).</summary>
    static readonly (string Title, System.Func<DebugWindow, string> Do)[] LightActs =
    {
        ("Take one out: it opens, the beam comes on, she practises", w => w._brain.DebugArt("", false)),
        ("The third stage: it lights up, she practises", w => w._brain.DebugWield("w_light_true")),
        ("The third stage: spar with it", w => w._brain.DebugMelee("w_light_true")),
        ("The joined twin swords: she practises", w => w._brain.DebugWield("w_light_twin")),
        ("Practise with a sign: Buster, then a chop", w => w._brain.DebugArt("buster", false)),
        ("Spar: she picks her arts by what the pointer does", w => w._brain.DebugArt()),
        ("Art: Buster (one hard hit)", w => w._brain.DebugArt("buster")),
        ("Art: Speed (three quick attacks)", w => w._brain.DebugArt("speed")),
        ("Art: Jump (a higher leap; hold the pointer high)", w => w._brain.DebugArt("jump")),
        ("Art: Cyclone (a wide spin)", w => w._brain.DebugArt("cyclone")),
        ("Art: Shield (rush the pointer at her)", w => w._brain.DebugArt("shield")),
        ("Art: Enchant (near misses count)", w => w._brain.DebugArt("enchant")),
    };

    /// <summary>What she can do with a shield (it goes on her other arm beside a one-handed weapon or a wand).</summary>
    static readonly (string Title, System.Func<DebugWindow, string> Do)[] ShieldActs =
    {
        ("Spar with a shield: rush the pointer at her and it bounces off; stay close and she bashes", w => w._brain.DebugMelee("shield")),
        ("Practise with a shield on her arm", w => w._brain.DebugWield("shield")),
        ("Show: a block", w => w._brain.DebugWield("shield", "block")),
        ("Show: a bash", w => w._brain.DebugWield("shield", "bash")),
        ("Her own pie lands on it (held over her head)", w => w._brain.DebugShieldUse("cover")),
        ("Her boomerang comes home and clangs off it", w => w._brain.DebugShieldUse("return")),
        ("She guards her fries with it: leave the gull alone", w => w._brain.DebugShieldUse("gull")),
        ("The magpie flies into it", w => w._brain.DebugShieldUse("thief")),
        ("Sled: thrown hard, she slides on it", w => w._brain.DebugShieldUse("sled")),
        ("Forge one and hold it up", w => w._brain.DebugForge("shield")),
    };

    /// <summary>What she can do with the staffs and rods: aimed like a gun, but it is a spell that flies.</summary>
    static readonly (string Title, System.Func<DebugWindow, string> Do)[] CastActs =
    {
        ("Cast at the pointer: go up to it, aim and cast (lent if she has not made it)", w => w._brain.DebugMelee("staff")),
        ("Take one out and cast straight ahead", w => w._brain.DebugWield("staff")),
        ("Cast: raise it and flick", w => w._brain.DebugWield("staff", "cast")),
        ("Cast: a flourish first", w => w._brain.DebugWield("staff", "flourish")),
        ("Cast: a short pop", w => w._brain.DebugWield("staff", "prod")),
        ("Forge one and hold it up", w => w._brain.DebugForge("staff")),
    };

    /// <summary>What she can play (lent if she has not made it).</summary>
    static readonly (string Title, System.Func<DebugWindow, string> Do)[] InstrumentActs =
    {
        ("A random instrument", w => w._brain.DebugWield("play")),
        ("Play at the pointer: go up to it and let it have it (lent if she has not made it)", w => w._brain.DebugMelee("play")),
        ("Ocarina: a tune", w => w._brain.DebugWield("w_ocarina", "tootle")),
        ("Ocarina: the storm song (rain over the pointer)", w => w._brain.DebugWield("w_ocarina", "storm")),
        ("Sleepy flute (she may nod off)", w => w._brain.DebugWield("w_dream_flute")),
        ("War horn (shakes the pointer)", w => w._brain.DebugWield("w_war_horn")),
        ("Skull trumpet: doot doot", w => w._brain.DebugWield("w_skull_trumpet")),
        ("Wind baton (blows the pointer)", w => w._brain.DebugWield("w_wind_baton")),
        ("Banjo: a jig", w => w._brain.DebugWield("w_banjo", "jig")),
        ("Banjo: picking", w => w._brain.DebugWield("w_banjo", "pick")),
        ("Lute: serenade the pointer", w => w._brain.DebugWield("w_lute", "serenade")),
        ("Keytar: a riff", w => w._brain.DebugWield("w_keytar", "riff")),
        ("Keytar: a solo", w => w._brain.DebugWield("w_keytar", "solo")),
        ("Golden harp", w => w._brain.DebugWield("w_harp")),
        ("Bongos", w => w._brain.DebugWield("w_bongos")),
        ("Triangle (wait for it)", w => w._brain.DebugWield("w_triangle")),
        ("Guitar: a riff", w => w._brain.DebugWield("w_metal_guitar", "riff")),
        ("Guitar: one big chord", w => w._brain.DebugWield("w_metal_guitar", "power_chord")),
        ("Guitar: a solo", w => w._brain.DebugWield("w_metal_guitar", "solo")),
        ("Forge one and hold it up", w => w._brain.DebugForge("play")),
    };

    /// <summary>What she can do with the foam guns: each is tried with a random gun (the one that has the move). She is given what the action needs first.</summary>
    static readonly (string Title, System.Func<DebugWindow, string> Do)[] GunActs =
    {
        ("Shoot at the pointer: go up to it, aim and fire (lent if she has not made it)", w => w._brain.DebugMelee("gun")),
        ("Take one out and fire it straight ahead", w => w._brain.DebugWield("gun")),
        ("Shots: one dart", w => w._brain.DebugWield("gun", "shoot")),
        ("Shots: a quick double (the revolver)", w => w._brain.DebugWield("gun", "double")),
        ("Shots: a burst of three (the burst rifle)", w => w._brain.DebugWield("gun", "burst")),
        ("Shots: boom and rack the pump (the shotgun)", w => w._brain.DebugWield("gun", "pump")),
        ("Shots: hold her breath, then one big shot (the marksman rifle)", w => w._brain.DebugWield("gun", "snipe")),
        ("Forge one and hold it up", w => w._brain.DebugForge("gun")),
    };

    /// <summary>The hole gun on its own: aimed like the foam guns, but the orb opens a hole under the pointer and it comes out of another.</summary>
    static readonly (string Title, System.Func<DebugWindow, string> Do)[] HoleActs =
    {
        ("Shoot at the pointer: go up to it, aim, and send it through a hole (lent if she has not made it)", w => w._brain.DebugMelee("hole")),
        ("Trip: shoot two holes and go up onto a window ledge", w => w._brain.HoleTripNow("ledge", true)),
        ("Trip: shoot two holes and go across to another monitor", w => w._brain.HoleTripNow("monitor", true)),
        ("Trip: shoot two holes and come out further along the floor", w => w._brain.HoleTripNow("floor", true)),
        ("Trip: shoot two holes and come out at the side of the screen", w => w._brain.HoleTripNow("wall", true)),
        ("Trip: wherever she picks", w => w._brain.HoleTripNow("", true)),
        ("Take it out and fire it straight ahead", w => w._brain.DebugWield("hole", "shoot")),
        ("Forge one and hold it up", w => w._brain.DebugForge("hole")),
    };

    /// <summary>The junk flinger on its own: the beam lifts the pointer, holds it in the air ahead of her and throws it away from her.</summary>
    static readonly (string Title, System.Func<DebugWindow, string> Do)[] FlingerActs =
    {
        ("Shoot at the pointer: go up to it, aim, lift it and throw it (lent if she has not made it)", w => w._brain.DebugMelee("flinger")),
        ("Take it out and fire it straight ahead", w => w._brain.DebugWield("flinger", "shoot")),
        ("Forge one and hold it up", w => w._brain.DebugForge("flinger")),
    };

    /// <summary>What pressing a find's name in the 'Finds' section can do (the switch above the names picks one).</summary>
    static readonly (string Title, System.Func<Brain, Finds.Find, string> Do)[] FindActs =
    {
        ("...digs it up (her own verdict)", (b, f) => b.DebugDig(f.Id)),
        ("...digs it up and keeps it", (b, f) => b.DebugDig(f.Id, true)),
        ("...digs it up and tosses it", (b, f) => b.DebugDig(f.Id, false)),
        ("...takes it out of the pouch, looks, puts it back", (b, f) => b.DebugProp(f.Id)),
        ("...takes it out, throws it, fetches it (on the ground)", (b, f) => b.DebugProp(f.Id, true)),
        ("...shoots it strapped to an arrow (gems only)", (b, f) => f.Gem ? b.DebugArrow("gem", true, f.Id) : $"{f.Name} is not a gem: only gems are strapped to arrows"),
        ("...cubes it (she is given the copies first)", (b, f) => b.DebugCube(f.Id)),
        ("...forges it (weapons; she is given the ingredients first)", (b, f) => b.DebugForge(f.Id)),
        ("...takes it out and swings it (weapons; lent if she has not made it)", (b, f) => b.DebugWield(f.Id)),
        ("...gives her one (collection only, nothing shows)", (b, f) => $"she now has {b.Collection.Add(f.Id)} of {f.Name}"),
        ("...takes one away (collection only, nothing shows)", (b, f) => b.Collection.Take(f.Id, 1) ? $"she now has {b.Collection.Count(f.Id)} of {f.Name}" : $"she has no {f.Name}"),
    };

    /// <summary>A titled, framed group of buttons inside a section: keeps what belongs together visibly apart from the rest.</summary>
    static VBoxContainer Group(Container parent, string title)
    {
        var panel = new PanelContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        parent.AddChild(panel);
        var inner = new VBoxContainer();
        inner.AddThemeConstantOverride("separation", 4);
        panel.AddChild(inner);
        Heading(inner, title);
        return inner;
    }

    static void Sub(Container parent, string text)
    {
        var l = new Label { Text = text };
        l.AddThemeColorOverride("font_color", new Color(1, 1, 1, 0.55f));
        parent.AddChild(l);
    }

    static Label Info(Container parent)
    {
        var l = new Label { AutowrapMode = TextServer.AutowrapMode.WordSmart, CustomMinimumSize = new Vector2(120, 0), SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        parent.AddChild(l);
        return l;
    }

    static CheckBox Check(Container parent, string text, System.Action<bool> changed)
    {
        var c = new CheckBox { Text = text };
        c.Toggled += on => changed(on);
        parent.AddChild(c);
        return c;
    }

    static void Button(Container parent, string text, System.Action pressed)
    {
        var b = new Button { Text = text };
        b.Pressed += pressed;
        parent.AddChild(b);
    }
}
