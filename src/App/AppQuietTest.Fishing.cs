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
    /// <summary>What a catch did from the first pull until she casts again or packs up (art px).</summary>
    sealed record CatchSeen(string Stages, float Bend, float Ran, float Above, float Swung, float Stretch, bool Inside);

    async Task<CatchSeen> WatchCatch(FishingWindow pond)
    {
        var stages = new List<string>();
        float bend = 0, ranLow = 0, ranHigh = 0, above = -99, left = 0, right = 0, stretch = 0, start = pond.Show.BobAt.X;
        var inside = true;
        for (var end = Time.GetTicksMsec() + 40000; Time.GetTicksMsec() < end && _body.Fishing && _body.FishStage is "fight" or "fling" or "keep" or "release" or "gift";)
        {
            var stage = _body.FishStage;
            if (stages.LastOrDefault() != stage) stages.Add(stage);
            var (line, show) = (_body.FishLine, pond.Show);
            var tip = pond.Tip / BodySprite.ArtScale;
            if (stage == "fight" && show.Bob == GearArt.BobLook.Bite)
            {
                bend = Math.Max(bend, show.Bend);
                var x = (show.BobAt.X - start) / BodySprite.ArtScale;
                (ranLow, ranHigh) = (Math.Min(ranLow, x), Math.Max(ranHigh, x));
            }
            if (stage == "fling" && show.Fish is { } fish)
            {
                above = Math.Max(above, tip.Y - line.Mouth.Y);
                if (line.Caught) (left, right) = (Math.Min(left, line.Mouth.X - tip.X), Math.Max(right, line.Mouth.X - tip.X));
                stretch = Math.Max(stretch, line.Mouth.DistanceTo(tip) - line.Rope);
                inside &= show.FishAt.Y - Math.Max(fish.GetWidth(), fish.GetHeight()) * BodySprite.ArtScale / 2f > 0f;
            }
            await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame);
        }
        return new CatchSeen(string.Join(",", stages), bend, ranHigh - ranLow, above, right - left, stretch, inside);
    }

    /// <summary>
    /// Every frame of her fishing as a picture, both windows laid over each other (for looking at the motion: real graphics, run with
    /// --fixed-fps 25 on a desktop nobody sees). LILY_FISH_SHOTS = folder; LILY_FISH_WHAT = "rod,line,bobber,catch;..." (names without their slot;
    /// a fifth word "touch" clicks a cursed chest over her head, "carry" picks her up while she waits). A chest is filmed until it is empty, or all it threw about is gathered.
    /// </summary>
    async Task FilmFishing(Brain brain, FishingWindow pond, string dir)
    {
        var (scale, pace) = (Engine.TimeScale, _body.FishSpeed);
        (Engine.TimeScale, _body.FishSpeed) = (1, 1);
        foreach (var what in OS.GetEnvironment("LILY_FISH_WHAT").Split(';'))
        {
            var p = what.Split(',');
            _body.WearRod("rod_" + p[0], "line_" + p[1], "bobber_" + p[2]);
            brain.DebugFish(p[3]);
            var n = 0;
            var stage = new Rect2I(_win.Position - new Vector2I(420, 160), new Vector2I(1100, 560));
            while (_body.Fishing || pond.Leaving || _body.Digging || brain.Scatter?.InUse == true)
            {
                await ToSignal(RenderingServer.Singleton, RenderingServer.SignalName.FramePostDraw);
                if (!_body.Fishing && !pond.Leaving)
                {
                    if (!_body.Digging && brain.Scatter?.InUse != true) break;      // (all over: no shot of an empty stage among the others)
                    // the chest over her head, and what it throws about
                    if (n++ % 3 != 0) continue;
                    if (p.Length > 4 && _body.ChestCursed.Length > 0 && n % 24 == 1) _body.TouchChest();
                    var shot = Image.CreateEmpty(stage.Size.X, stage.Size.Y, false, Image.Format.Rgba8);
                    shot.Fill(new Color("3b4354"));
                    foreach (var w in new[] { _win, brain.Scatter?.InUse == true ? brain.Scatter : null })
                    {
                        if (w == null) continue;
                        var part = w.GetTexture().GetImage();
                        part.Convert(Image.Format.Rgba8);
                        shot.BlendRect(part, new Rect2I(Vector2I.Zero, part.GetSize()), w.Position - stage.Position);
                    }
                    shot.SavePng($"{dir}/{p[0]}_{p[3]}_{n:0000}_{(_body.ChestCursed.Length > 0 ? _body.ChestCursed : "open")}.png");
                    continue;
                }
                if (p.Length > 4 && p[4] == "carry" && _body.FishStage == "wait")
                {
                    _pointer = _win.Position + new Vector2I(BodySprite.WindowSize.X / 2, 110);       // on her, as a real hand would be
                    _body.BeginCarry();
                }
                if (_body.State == BodyController.BodyState.Carried) _pointer += new Vector2I(2, -3);
                if (_body.FishBiting && _body.FishStage == "bite" && GD.Randf() < 0.03f) _body.HelpFish();
                if (!pond.InUse && !pond.Leaving || pond.Size.X < 50) continue;
                Image her = _win.GetTexture().GetImage(), water = pond.GetTexture().GetImage();
                her.Convert(Image.Format.Rgba8);
                water.Convert(Image.Format.Rgba8);
                var all = Image.CreateEmpty(stage.Size.X, stage.Size.Y, false, Image.Format.Rgba8);
                all.Fill(new Color("3b4354"));
                var held = _body.State == BodyController.BodyState.Carried;      // picked up, she is raised in front of everything
                if (!held) all.BlendRect(her, new Rect2I(Vector2I.Zero, her.GetSize()), _win.Position - stage.Position);
                all.BlendRect(water, new Rect2I(Vector2I.Zero, water.GetSize()), pond.Position - stage.Position);
                if (held) all.BlendRect(her, new Rect2I(Vector2I.Zero, her.GetSize()), _win.Position - stage.Position);
                all.SavePng($"{dir}/{p[0]}_{p[3]}_{n++:000}_{(pond.Leaving ? "leaving" : _body.FishStage)}.png");
            }
            if (_body.State == BodyController.BodyState.Carried) _body.EndCarry();
        }
        (Engine.TimeScale, _body.FishSpeed) = (scale, pace);
    }

    // the line by itself: whatever is thrown up on it ends hanging still under the tip, and the rod comes to rest
    void TestFishLine()
    {
        var bad = new List<string>();
        foreach (var length in new[] { 8f, 16f, 24f, 40f })
            foreach (var step in new[] { 1f / 144f, 1f / 60f, 1f / 15f })
            {
                var line = new FishLine();
                var tip = new Vector2(100, 60);
                Vector2 At(float bend) => tip + new Vector2(-bend * 0.8f, bend * 0.5f);
                line.Pin(new Vector2(40, 130));
                line.Load = 10f;
                for (var t = 0f; t < 1f; t += step) line.Step(step, At);
                var bent = line.Bend;
                line.Fling(new Vector2(110, -270), length, 2f);
                for (var t = 0f; t < 8f; t += step) { if (t > 0.7f) line.Rope = 22f; line.Step(step, At); }
                var rest = At(line.Bend);
                if (Math.Abs(bent - 10f) > 1f || line.Mouth.DistanceTo(rest + new Vector2(0, 22)) > 1.5f || Math.Abs(line.Mouth.DistanceTo(line.Tail) - length) > 0.6f || line.Bend is < 0.5f or > 6f)
                    bad.Add($"{length} at {1f / step:0} fps: bent {bent:0.0}, hangs {line.Mouth - rest}, bend {line.Bend:0.0}");
            }
        Check(bad.Count == 0, $"fishing line: every weight comes to hang still under the tip, at any frame rate ({string.Join("; ", bad)})");
    }

    // fishing: the forged rod, the pond, a bite helped and a bite left alone, the fish counted and into the larder
    async Task TestFishing()
    {
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        _body.AbortWalk();
        _win.Position = new Vector2I(900, GroundY);
        _body.StartOnGround();
        await Delay(0.2);

        const string pantryPath = "user://fishing_selftest_pantry.json";
        const string havePath = "user://fishing_selftest_collection.json";
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://fishing_selftest_contract.json");
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0 };
        AddChild(brain);
        var pantry = new Pantry(pantryPath);
        var have = new Collection(havePath);
        pantry.Clear();
        have.Clear();
        brain.Pantry = pantry;
        brain.Collection = have;
        brain.Skills = new Skills("user://fishing_selftest_skills.json");
        brain.Skills.Set(Skills.Fishing, 0);
        var pond = new FishingWindow();
        AddChild(pond);
        pond.Open(Screen.Position);
        brain.StartFishing(pond);
        _body.FishOnWander = null;

        var data = brain.FishingData;
        if (OS.GetEnvironment("LILY_FISH_SHOTS") is { Length: > 0 } shots)
        {
            var scatter = new BombWindow();
            AddChild(scatter);
            scatter.Open(Screen.Position);
            brain.UseChestBlast(scatter);
            await FilmFishing(brain, pond, shots);
            scatter.QueueFree();
            pond.QueueFree(); brain.QueueFree(); bubble.QueueFree();
            return;
        }
        Check(brain.Finds.ById(FishingData.Rod) is { Made: true, Recipe.Count: > 0 } && data.Kinds.Count >= 50 && data.Waters.Count == 17
            && data.Kinds.All(f => (f.Meat == 0) == (f.Thanks != null))
            && data.Waters.All(w => data.Kinds.Any(f => f.Water == w.Id) && BodySprite.Part($"fish_pond_{w.Id}_11.png") != null
                && brain.CookingData.Groups["any_fish"].Of.Contains(FishingData.Fillet(w.Id)))
            && data.Kinds.All(f => data.Waters.Any(w => w.Id == f.Water))
            && data.Kinds.All(f => BodySprite.Part($"fish_{f.Id}_00.png") != null && brain.Finds.Rarities.Any(r => r.Id == f.Rarity) && f.Say.Length > 0)
            && data.JunkFinds.All(j => brain.Finds.ById(j) != null)
            && data.Waters.All(w => w.Finds?.Of.All(id => brain.Finds.ById(id) is { Made: false } && BodySprite.FindPicture(id) != null) != false
                && w.Larder?.Of.All(id => brain.CookingData.ById(id) is { Haul: false } && BodySprite.Part($"ingredient_{id}_00.png") != null && data.Lines.ContainsKey("larder_" + id)) != false)
            && data.Kinds.Where(f => f.Meat > 0).All(f => brain.CookingData.ById(FishingData.Fillet(f.Water)) is { Haul: false } && BodySprite.Part($"ingredient_{FishingData.Fillet(f.Water)}_00.png") != null),
            "the fish hold together: a rod she can forge, pictures, rarities and lines");

        var nods = References.Load();
        var mute = new[] { "fish_shy_shark", "fish_acorn", "fish_fossil", "fish_mammoth_tusk", "fish_raptor_claw", "fish_dino_egg", "fish_dunkleosteus", "fish_lantern_ray", "fish_spirit_koi", "fish_coelacanth", "fish_fern_print", "fish_bone", "fish_crab" }
            .Where(m => nods.Pick(m, new DateTime(2026, 7, 1), () => 0.5f, "angelic") == null).ToList();
        Check(mute.Count == 0, $"the shark, the acorn, the old bones and the new fish have nods of their own ({string.Join(", ", mute)})");

        // how small, tall and faint the pond gets while it comes or goes
        async Task<(float Low, float High, float Faint)> WatchPond(Func<bool> going)
        {
            var seen = (Low: 9f, High: 0f, Faint: 9f);
            for (var start = Time.GetTicksMsec() + 40000; !going() && Time.GetTicksMsec() < start;) await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame);
            for (var end = Time.GetTicksMsec() + 10000; going() && Time.GetTicksMsec() < end;)
            {
                seen = (Math.Min(seen.Low, pond.Show.PondScale.Y), Math.Max(seen.High, pond.Show.PondScale.Y), Math.Min(seen.Faint, pond.Show.PondAlpha));
                await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame);
            }
            return seen;
        }
        brain.DebugFish("perch");
        await WaitUntil(() => pond.InUse, 10);
        pond.Appear(0.2f);                                       // (slowly: one long frame must not skip the best of it)
        var came = await WatchPond(() => pond.PondMoves);
        Check(came.Low < 0.3f && came.High > 1.05f && came.Faint < 0.5f && pond.Show.PondScale == Vector2.One && pond.Show.PondAlpha == 1f && !pond.RodMoves && pond.Show.RodScale == 1f && pond.Show.RodAlpha == 1f && pond.Show.LineOut == 1f, $"the pond spreads, springs up too tall and settles ({came})");
        await WaitUntil(() => _body.FishBiting, 30);
        Check(_body.Fishing && pond.InUse && _sprite.SeatShowing && !_body.IdleOnGround, "she sits down by her pond and the float goes under");
        var under = _body.FacingRight ? BodySprite.WindowSize.X - _sprite.SeatFoot.X : _sprite.SeatFoot.X;
        Check(!_sprite.SeatMoves && _sprite.SeatScale == Vector2.One && under > BodySprite.WindowSize.X / 2f, $"her bucket has sprung up and stands under her, not under her toes ({under} of {BodySprite.WindowSize.X}, facing {(_body.FacingRight ? "right" : "left")})");
        Check(pond.Splashing && data.Waters.All(w => w.Splash != null), "the water splashes at the float, each water in its own way");
        pond.Click();
        Check(!_body.FishBiting && brain.LastCatch == "perch" && pantry.Caught("perch") == 1 && pantry.Stock("fillet_lake") == 1 && brain.LastWater == "lake",
            $"a click helps: a perch, counted and into the larder ({brain.LastCatch}, {pantry.Stock("fillet_lake")} fillets)");
        Check(brain.SkillXp(Skills.Fishing) == 0 && _body.FishStage == "fight", "what it is she does not know yet: it pulls");
        var small = await WatchCatch(pond);
        Check(brain.SkillXp(Skills.Fishing) > 0, "it is out: she says what it is and gets better at fishing");
        Check(small.Stages == "fight,fling,keep,gift" && small.Bend > 6f && small.Ran > 8f, $"it pulls to and fro under the water and the rod bends ({small})");
        Check(small.Above > 4f && small.Swung > 6f && small.Stretch < 1f && small.Inside, $"it is flung up over the rod's tip, swings on the line and never leaves it, all of it in view ({small})");
        var bare = true;
        var wound = false;                                       // the line is in while the rod is still whole
        var flat = 9f;                                           // the bucket on its way out
        var went = await WatchPond(() =>
        {
            if (_sprite.SeatShowing) flat = Math.Min(flat, _sprite.SeatScale.Y);
            wound |= _body.FishStage == "pack" && pond.Show.LineOut < 0.2f && pond.Show.RodAlpha > 0.8f;
            bare &= !pond.Leaving || pond.Show.Tackle == null && pond.Show.Fist == null && !pond.InUse;
            return pond.Leaving;
        });
        Check(wound, "she winds the line in first, then the rod goes");
        Check(flat < 0.6f && !_sprite.SeatShowing, $"the bucket sinks away once she has stood up ({flat})");
        Check(bare && went.Low < 0.3f && went.High > 1.03f && went.Faint < 0.5f && pond.Size.X < 20, $"she puts the rod away and the pond sinks into the ground ({went})");
        await WaitUntil(() => !_body.Fishing, 30);
        Check(!_body.Fishing && !pond.InUse && !_sprite.SeatShowing && _body.IdleOnGround, "then she packs up");

        brain.DebugFish("golden_carp");
        await WaitUntil(() => _body.FishStage == "fight", 30);
        var bent = await WatchCatch(pond);
        Check(bent.Stages == "fight,fling,release,gift" && bent.Inside, $"one she lets go dives back in ({bent})");
        await WaitUntil(() => !_body.Fishing, 40);                              // nobody clicks: a fish asked for still comes
        Check(brain.LastCatch == "golden_carp" && pantry.Caught("golden_carp") == 1 && pantry.Stocked == 1,
            "left alone she reels it in herself; the golden one goes back");
        var rank = brain.Finds.Rarities.ToList().FindIndex(r => r.Id == "rare");
        Check(brain.Finds.ById(brain.LastGift) is { Made: false } gift && gift.Rarity >= rank && gift.Category is "gem" or "treasure" && have.Count(gift.Id) == 1,
            $"and leaves a rare gem or treasure behind as thanks ({brain.LastGift})");

        brain.DebugFish("boot");
        await WaitUntil(() => _body.FishBiting, 30);
        brain.DebugHelpFish();
        Check(have.Count("boot") == 1 && brain.LastCatch == "boot", "a boot is a boot: it goes to her finds");
        var boot = await WatchCatch(pond);
        Check(boot.Stages == "fight,fling,keep,gift" && boot.Ran < 0.1f && boot.Bend > 6f && boot.Above > 4f, $"a dead weight only hangs heavy ({boot})");
        await WaitUntil(() => !_body.Fishing, 30);

        brain.DebugFish("slipped");
        await WaitUntil(() => _body.FishStage == "fight", 30);
        _body.WearRod("rod_dragon", "line_fire", "bobber_duck");
        var kept = _body.FishingRod!.Rod.Id;
        var lost = await WatchCatch(pond);
        Check(lost.Stages == "fight" && brain.LastCatch == "slipped" && pond.Show.Fish == null, $"one that gets away pulls too, then the line is empty ({lost})");
        await WaitUntil(() => !_body.Fishing, 30);
        Check(kept == "rod_nail" && _body.FishingRod is { Rod.Id: "rod_dragon", Line.Id: "line_fire", Bobber.Id: "bobber_duck" }, $"another rod waits until she has packed up ({kept}, then {_body.FishingRod.Rod.Id})");
        TestFishLine();

        brain.DebugFish("dino_egg");
        await WaitUntil(() => _body.FishBiting, 30);
        brain.DebugHelpFish();
        Check(have.Count("dino_egg") == 1 && brain.LastCatch == "dino_egg" && brain.LastWater == "jungle" && brain.LastDropLine.Contains("dinosaur egg"), $"a pond gives up old bones too ({brain.LastCatch} from {brain.LastWater}: {brain.LastDropLine})");
        await WaitUntil(() => !_body.Fishing, 30);

        brain.DebugFish("acorn");
        await WaitUntil(() => _body.FishBiting, 30);
        brain.DebugHelpFish();
        Check(pantry.Stock("acorn") == 1 && brain.LastCatch == "acorn" && brain.LastWater == "ice", $"an acorn out of the ice goes into the larder ({pantry.Stock("acorn")})");
        await WaitUntil(() => !_body.Fishing, 30);

        brain.DebugFish("lava");
        await WaitUntil(() => _body.FishBiting, 30);
        brain.DebugHelpFish();
        Check(brain.LastWater == "lava" && data.ById(brain.LastCatch) is { Water: "lava" }, $"at the lava only lava things bite ({brain.LastCatch})");
        await WaitUntil(() => !_body.Fishing, 30);

        brain.DebugFish("catfish");
        await WaitUntil(() => _body.FishBiting, 30);
        pond.Appear();
        _body.Sleep();
        Check(pond.Leaving && pond.Show.Seat != null && !_sprite.SeatShowing, "cut short, her bucket stays behind and sinks away with the pond");
        Check(pond.Leaving && pond.RodMoves && pond.Show.Fist == null, "cut short, the pond still sinks away and the rod with it, instead of being gone at once");
        Check(!_body.Fishing && !pond.InUse && !_sprite.SeatShowing && pantry.Caught("catfish") == 0, "cut short, nothing is caught and the pond is going");
        await WaitUntil(() => !pond.Leaving, 5);
        Check(!pond.Leaving && pond.Size.X < 20, "and then it is gone");
        _body.Wake();
        await Delay(0.3);

        var inventory = new CharacterWindow(brain.Finds, have) { Fishing = data, Pantry = pantry };
        AddChild(inventory);
        inventory.Open(Screen);
        inventory.ShowTab("fish");
        inventory.Select("perch");
        Check(inventory.DetailText.Contains("larder"), $"the fish tab shows what she caught ({inventory.DetailText})");
        inventory.QueueFree();

        // the four dishes
        var cooking = brain.CookingData;
        var gull = new CritterWindow();
        AddChild(gull);
        gull.Open(Screen.Position);
        brain.StartFood(gull);
        brain.StartCooking();
        _body.DiveOnWander = null;
        _body.CookOnWander = null;
        var dishes = new[] { "grilled_fish", "fish_and_chips", "fish_stew", "sea_surprise" };
        Check(dishes.All(id => cooking.Recipes.Any(r => r.Id == id && r.Needs.Keys.All(k => cooking.ById(k) != null || cooking.Groups.ContainsKey(k)))
                && brain.FoodData.ById(id) is { Weight: 0 } && BodySprite.FoodPicture(id) != null && BodySprite.Part(id == "grilled_fish" ? "roast_grilled_fish_00.png" : $"cook_{cooking.Recipes.Single(r => r.Id == id).Pan}_00.png") != null),
            "the four fish dishes hold together");
        pantry.Clear();
        pantry.Catch("pufferfish", 1, "ocean");
        pantry.Catch("perch", 2, "lake");
        var grilled = cooking.Recipes.Single(r => r.Id == "grilled_fish");
        Check(cooking.Resolve(grilled, pantry.Stock) is { } used && used.GetValueOrDefault("fillet_lake") == 1 && used.Count == 1,
            "any fillet is the kind she has most of");
        brain.DebugMood("energy", 0.9);
        brain.DebugCook("fish_stew");
        await WaitUntil(() => !_body.Cooking, 60);
        Check(pantry.Count("fish_stew") == 1 && pantry.Stock("fillet_lake") == 1 && pantry.Stock("fillet_ocean") == 1 && _body.CookFlips == 0,
            $"fish stew uses a lake fillet and is not flipped ({pantry.Count("fish_stew")}, {_body.CookFlips} flips)");
        brain.DebugCook("grilled_fish");
        await WaitUntil(() => !_body.Cooking, 60);
        Check(pantry.Count("grilled_fish") == 1 && pantry.Stock("fillet_lake") + pantry.Stock("fillet_ocean") == 1, "grilled fish takes either kind");

        pantry.Clear();
        have.Clear();
        gull.QueueFree();
        pond.QueueFree();
        brain.QueueFree();
        bubble.QueueFree();
    }
}
