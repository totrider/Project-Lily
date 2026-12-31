using System;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// Food (assets/data/food.json): she dives into a dumpster for it (BodyController.Dive.cs), holds it up and stashes it, unless
/// the seagull gets it first; sitting down she may snack from the stash, which gives energy back. Needs no contract.
/// </summary>
public partial class Brain
{
    CritterWindow? _gull;
    Timer? _gullTimer, _snackTimer;
    const string DiveScene = "dive";
    FoodData.Food? _heldFood;                       // what she holds up out of the bin, not yet stashed
    bool _diveWired;

    /// <summary>What food there is, and her stash (set before <see cref="StartFood"/>; the self-test gives a throwaway one).</summary>
    public FoodData FoodData { get; set; } = FoodData.Load();
    public Pantry Pantry { get; set; } = new();
    /// <summary>True from the moment the gull is called until it has been shooed or has its prize.</summary>
    public bool GullAbout { get; private set; }
    /// <summary>How the last gull visit ended: "shooed", "blocked" (by her shield), "stolen"; "" before any.</summary>
    public string LastGull { get; private set; } = "";
    /// <summary>The gull about now, or the last one, was the golden one; and what that left besides its coins ("" = nothing).</summary>
    public bool GullGolden { get; private set; }
    public string LastGoldenDrops { get; private set; } = "";
    const string PlainGull = "seagull", GoldGull = "golden_seagull";
    bool _goldenNext;                               // debug: the next one is golden, whatever the dice
    public string LastDiveLine { get; private set; } = "";
    /// <summary>The last fortune she read out of a cookie.</summary>
    public string LastFortune { get; private set; } = "";

    /// <summary>Gives her dumpsters to dive into, a gull to beware of and snacks when she sits.</summary>
    public void StartFood(CritterWindow gull)
    {
        _gull = gull;
        _diveWired = true;
        _body.DiveChance = FoodData.DiveChance;
        _body.DiveCooldown = FoodData.DiveCooldown;
        _body.DiveOnWander = () => !_busy && !_bubble.Showing && ThiefLoot == null && BeginDive(RollFood());
        _gullTimer = new Timer { OneShot = true };
        _gullTimer.Timeout += GullTimerDone;
        AddChild(_gullTimer);
        _snackTimer = new Timer { OneShot = true };
        _snackTimer.Timeout += () => Snack(_cookieNext ? FoodData.ById(FoodData.Cookie) : null);
        AddChild(_snackTimer);
        gull.Clicked += ShooGull;
        gull.Landed += () => { if (GullAbout) _gullTimer.Start(Math.Max(0.1, FoodData.GullPatience)); };
        _body.SatDown += SatWithFood;
        _body.SitEnded += StopSnackTimer;
    }

    void ExitFood()
    {
        if (!_diveWired) return;
        _diveWired = false;
        _body.DiveOnWander = null;
        _body.SatDown -= SatWithFood;
        _body.SitEnded -= StopSnackTimer;
    }

    string FoodLine(string moment, FoodData.Food? food = null)
    {
        if (!FoodData.Lines.TryGetValue(moment, out var lines) || lines.Length == 0) return "";
        return lines[_rng.RandiRange(0, lines.Length - 1)].Replace("{food}", food?.Name ?? "snack");
    }

    FoodData.Food? RollFood()
    {
        var found = FoodData.All.Where(f => f.Weight > 0).ToList();             // not what she cooks herself
        if (_rng.Randf() < FoodData.DiveEmpty || found.Count == 0) return null;
        var roll = _rng.Randf() * found.Sum(f => f.Weight);
        return found.FirstOrDefault(f => (roll -= f.Weight) <= 0) ?? found[^1];
    }

    BodyController.DivePlan DivePlanFor(FoodData.Food? food)
    {
        var picture = food == null ? null : BodySprite.FoodPicture(food.Id);
        var gullComes = food != null && picture != null && _gull != null && (_gullNext || _rng.Randf() < food.Gull);
        _gullNext = false;
        var (inside, held) = (false, false);
        var into = MomentLine("food_dive") ?? FoodLine("dive");
        var found = food == null ? "" : FoodLine("found", food);
        return new BodyController.DivePlan(4.0, food == null ? 2.0 : 0.6,
            Dived: () =>
            {
                inside = true;
                // from here on it is hers, unless the gull gets it
                HandOverLate(DiveScene);
                _heldFood = food;
                if (food != null) Owed.Promise(DiveScene, new Owed.Prize(Food: new[] { food.Id }));
                _bubble.Say(into, 2.0);
            },
            Surfaced: () => { if (food == null) _bubble.Say(LastDiveLine = FoodLine("empty"), 3.0); },
            Prize: picture,
            HoldSeconds: gullComes ? 1.6 + FoodData.GullPatience + 1.2 : Math.Max(2.2, SpeechBubble.ReadTime(found) + 0.2),      // long enough for the gull to fly in and strike
            Held: at =>
            {
                held = true;
                _bubble.Say(LastDiveLine = found, 1.8, _body.FindLift);
                if (gullComes) CallGull(at);
            },
            Ended: done =>
            {
                if (GullAbout) { GullAbout = false; _gullTimer?.Stop(); _gull?.FlyOff(); }
                if (!inside) return;                                                   // (she never got into the bin)
                var haul = $"{HaulIngredients()} {HaulBowl()}".Trim();                              // what else was in the bin
                haul = $"{haul} {DiveForSaving()}".Trim();
                if (_rng.Randf() < CookieChanceNow)                      // an extra: it takes nothing's place
                {
                    Pantry.Add(FoodData.Cookie);
                    haul = $"{haul} {FoodLine("cookie")}".Trim();
                }
                if (_heldFood is not { } kept)
                {
                    Practise(Skills.Scavenging, "dive");
                    if (haul.Length == 0) return;
                    SayAfter(haul);
                    Changed?.Invoke();
                    return;
                }
                _heldFood = null;                                                      // cut short or not, what was not snatched is hers
                if (Owed.For(DiveScene) != null) { Pantry.Add(kept.Id); Owed.Settle(DiveScene); }
                Practise(Skills.Scavenging, "dive");
                var tucked = (done || !held) && LastGull is not ("shooed" or "blocked") ? FoodLine("tucked", kept) : "";
                if (LastGull == "shooed" && GullGolden && _bubble.HasWaiting) haul = "";       // (she has better things to tell; it is hers all the same)
                if ($"{tucked} {haul}".Trim() is { Length: > 0 } words) SayAfter(words);
                Changed?.Invoke();
            });
    }

    /// <summary>The find the last dive brought up for something she is saving for; null if none.</summary>
    public Finds.Find? LastDiveFind { get; private set; }

    /// <summary>Now and then something she is saving for is in the bin too: it is added, and this is what she says about it.</summary>
    string DiveForSaving()
    {
        LastDiveFind = null;
        if (Collection.Saved.Count == 0 || _rng.Randf() >= Finds.SavingDiveChance) return "";
        if (Finds.Wanted(Finds.RollRarity(_rng.Randf), Collection, _rng.Randf) is not { } find) return "";
        LastDiveFind = find;
        Collection.Add(find.Id);
        return Finds.SavingDiveLine(find, _rng.Randf);
    }

    bool BeginDive(FoodData.Food? food)
    {
        LastGull = "";
        return _body.Dive(DivePlanFor(food));
    }

    /// <summary>The gull flies in to hover beside what she holds (its bottom edge at <paramref name="at"/>, window px).</summary>
    void CallGull(Vector2 at)
    {
        if (_gull == null || _gull.Now != CritterWindow.Doing.Away) return;
        var room = _body.UsableRect();
        var side = _rng.Randf() < 0.5f ? -1 : 1;
        _gullSide = side;
        // its bill just short of the food, whose bottom edge is at 'at'
        var beak = CritterWindow.BeakOf(PlainGull, "fly2");
        var target = (Vector2)_body.WindowPosition + at + new Vector2(side * (beak.X + 5), -beak.Y - 6) * BodySprite.ArtScale;
        var from = new Vector2(side < 0 ? room.Position.X : room.End.X, target.Y - 60 * BodySprite.ArtScale);
        GullGolden = _goldenNext || _rng.Randf() < FoodData.Golden.Chance;
        _goldenNext = false;
        if (!_gull.Enter(GullGolden ? GoldGull : PlainGull, room, from, target.X, target.Y, hovers: true)) return;
        GullAbout = true;
        if (!GullGolden) return;
        // in place of the line about the food, which has only just begun: this one cannot wait
        _bubble.Say(LastDiveLine = FoodLine("golden", _heldFood), null, _body.FindLift);
        Face("dig_legendary");
        _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, _gull.GetWindowId()));
    }

    /// <summary>Nobody clicked it in time: off it goes with the food.</summary>
    void GullTimerDone()
    {
        if (!GullAbout || _gull == null || _heldFood is not { } food) return;
        GullAbout = false;
        if (ShieldFromGull(food)) return;
        _heldFood = null;
        Owed.Settle(DiveScene);
        LastGull = "stolen";
        if (BodySprite.FoodPicture(food.Id) is { } picture) _gull.Carry(picture);
        _gull.FlyOff();
        _body.PrizeGone();
        SayWithFace(LastDiveLine = FoodLine(GullGolden ? "golden_stolen" : "stolen", food), "dig_toss");
        Changed?.Invoke();
    }

    void ShooGull()
    {
        if (!GullAbout || _gull == null) return;
        GullAbout = false;
        _gullTimer?.Stop();
        LastGull = "shooed";
        if (GullGolden) { GoldenShooed(); return; }
        _gull.FlyOff();
        if (Finds.ById(FoodData.GullBonus) != null) Collection.Add(FoodData.GullBonus);
        SayWithFace(LastDiveLine = FoodLine("shooed", _heldFood), "dig_keep");
        Changed?.Invoke();
    }

    /// <summary>The golden one bursts into coins; the first ever leaves a feather, and now and then there is something more.</summary>
    void GoldenShooed()
    {
        var gold = FoodData.Golden;
        _gull!.Glitter(16);
        var at = _gull.Middle;
        _gull.FlyOff();
        CoinShower = true;                                  // (for whoever shows the coins: many, not the few big ones)
        Pay(Roll(gold.Coins), "golden seagull", at);
        CoinShower = false;
        var things = new System.Collections.Generic.List<string>();
        LastGoldenDrops = "";
        void Got(string id, string words)
        {
            things.Add(words);
            LastGoldenDrops = $"{LastGoldenDrops} {id}".Trim();
        }
        if (!Pantry.Met(GoldGull) && Finds.ById(gold.Keepsake) is { } feather)
        {
            Collection.Add(feather.Id);
            Got(feather.Id, $"{feather.A} {feather.Name}");
        }
        if (_rng.Randf() < gold.Bonus)
        {
            var ingredients = gold.Ingredients.Select(CookingData.ById).OfType<CookingData.Ingredient>().ToList();
            if ((_rng.Randf() < gold.FindShare || ingredients.Count == 0) && GoldenFind(gold.FindRarity) is { } find)
            {
                Collection.Add(find.Id);
                Got(find.Id, $"{find.A} {find.Name}");
            }
            else if (ingredients.Count > 0)
            {
                var one = ingredients[_rng.RandiRange(0, ingredients.Count - 1)];
                Pantry.AddStock(one.Id);
                Got(one.Id, one.A);
            }
        }
        // one line for all of it: only one can wait its turn
        var more = things.Count > 0 ? FoodLine("golden_more").Replace("{things}", string.Join(" and ", things)) : "";
        SayWithFace(LastDiveLine = $"{FoodLine("golden_shooed", _heldFood)} {more}".Trim(), "dig_legendary");
        Changed?.Invoke();
    }

    Finds.Find? GoldenFind(string rarity)
    {
        var tier = Finds.Rarities.ToList().FindIndex(r => r.Id == rarity);
        var kinds = Finds.Categories.Where(c => !c.Made && c.Id != "junk").Select(c => c.Id).ToList();
        return tier < 0 ? null : Finds.Pick(_rng.Randf, rarity: tier, among: kinds);
    }

    // ---- eating ----

    void SatWithFood()
    {
        if (Pantry.Total == 0 || _snackTimer == null) return;
        _cookieNext = Pantry.Count(FoodData.Cookie) > 0 && _rng.Randf() < CookieCrackNow;      // curiosity, not hunger
        if (_cookieNext) { StartSnackTimer(); return; }
        MoodTick();
        if (_rng.Randf() >= FoodData.SnackChance(Energy)) return;
        StartSnackTimer();
    }

    bool _cookieNext;                               // she sat down wanting to know her fortune

    void StartSnackTimer() => _snackTimer?.Start(_rng.RandfRange((float)FoodData.SnackAfterMin, (float)FoodData.SnackAfterMax));

    void StopSnackTimer() => _snackTimer?.Stop();

    /// <summary>Which food she takes: what she feels like most (Appetite: a change), the bigger ones when worn out, the smaller when barely peckish.</summary>
    public FoodData.Food? PickSnack()
    {
        var have = FoodData.All.Where(f => Pantry.Count(f.Id) > 0 && BodySprite.FoodPicture(f.Id) != null).ToList();
        return Weighted(have, f => Appetite(f) * (Energy < 0.4 ? f.Energy : Energy > 0.8 ? 1 / f.Energy : 1));
    }

    bool Snack(FoodData.Food? food = null)
    {
        food ??= PickSnack();
        if (food == null || _busy || Pantry.Count(food.Id) == 0 || StashPicture(food.Id, Collection) is not { } picture) return false;
        var bowl = InBowl(food.Id);                                           // (then it is the food that goes, not the bowl)
        var cookie = food.Id == FoodData.Cookie;
        var line = (cookie ? null : MomentLine("eat")) ?? FoodLine(cookie ? "crack" : "eat", food);
        if (!_body.Nibble(bowl?.Full ?? picture, () =>
            {
                if (!Pantry.Eat(food.Id)) return;
                var buffed = Ate(food);
                var clink = BiteCoin(food);
                Face(clink.Length > 0 ? "dumpling_coin" : "dig_keep");
                SayAfter(clink.Length > 0 ? clink : buffed);
                if (cookie) ReadFortune();
                Changed?.Invoke();
            }, bowl?.Empty)) return false;
        SayAfter(line, 4);
        return true;
    }

    void ReadFortune()
    {
        if (PickFortune(LastFortune) is not { Length: > 0 } fortune) return;
        LastFortune = fortune;
        SayAfter($"\"{LastFortune}\"", 10);
    }

    // ---- debug ----

    /// <summary>Debug: a dumpster lands and she dives in. <paramref name="id"/>: a food, "none" = nothing, "" = her own dice.</summary>
    public string DebugDive(string id = "")
    {
        if (!_diveWired) return "no food in this mode";
        var food = id == "none" ? null : id.Length > 0 ? FoodData.ById(id) : RollFood();
        LastGull = "";
        return _body.DebugDive(DivePlanFor(food));
    }

    /// <summary>Debug: the next gull is the golden one, and it comes now.</summary>
    public string DebugGoldenGull()
    {
        var said = DebugDive("fries");
        _goldenNext = _body.Diving;
        return _goldenNext ? $"{said}: the gull that comes for the fries will be golden" : said;
    }

    /// <summary>Debug: food straight into her stash.</summary>
    public string DebugStash(string id)
    {
        if (FoodData.ById(id) == null) return $"no food called {id}";
        Pantry.Add(id);
        Changed?.Invoke();
        return $"{Pantry.Total} things in her stash";
    }

    /// <summary>Debug: she cracks a fortune cookie now (one is put in her stash if she has none; she has to be sitting).</summary>
    public string DebugFortune()
    {
        if (Pantry.Count(FoodData.Cookie) == 0) DebugStash(FoodData.Cookie);
        return Snack(FoodData.ById(FoodData.Cookie)) ? "crack!" : "she has to be sitting (body: Sit down)";
    }

    /// <summary>Debug: one of every food into her stash.</summary>
    public string DebugStashAll()
    {
        foreach (var food in FoodData.All) DebugStash(food.Id);
        return $"{Pantry.Total} things in her stash";
    }

    /// <summary>Debug: she eats something now (she has to be sitting).</summary>
    public string DebugSnack(string id = "") =>
        Pantry.Total == 0 ? "her stash is empty" : Snack(FoodData.ById(id)) ? "snack time" : "she has to be sitting (body: Sit down)";
}
