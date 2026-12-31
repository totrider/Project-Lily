using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// Chests on her fishing line (assets/data/fishing.json "chests"), at any water: she sets one down, lifts it and opens it like any loot box
/// (<see cref="BeginBox"/>). The cursed ones make trouble first (BodyController.Chest.cs): settled by the user they hold one thing more; the raging one
/// goes off if nobody cools it, and what was in it lies about until she gathers it or the user clicks it. Nothing in a chest is ever lost.
/// </summary>
public partial class Brain
{
    const string ChestScene = "chest";
    /// <summary>What still lies about after this long is simply hers (seconds).</summary>
    const double ScatterPatience = 90;

    BombWindow? _scatter;
    Timer? _scatterTick;
    double _scatterAge;
    float _scatterFoot;
    readonly List<string> _scatterNames = new();

    /// <summary>The last chest she caught (its id; "" before any), and how it went: "" (an ordinary one, or still at it), "better", "alone", "blast".</summary>
    public string LastChest { get; private set; } = "";
    public string LastChestEnd { get; private set; } = "";
    public BombWindow? Scatter => _scatter;
    bool ScatterLies => _scatter?.Gems.Any(g => g.Gone < 0) == true;

    /// <summary>Gives her chests a window to burst in. Without it a raging chest gives up all it holds at once.</summary>
    public void UseChestBlast(BombWindow window)
    {
        _scatter = window;
        window.Clicked += gem => TakeScattered(gem, true);
        AddChild(_scatterTick = new Timer { WaitTime = 1 });
        _scatterTick.Timeout += ScatterTick;
    }

    BodyController.FishCatch? ChestCatch(double luck, string forced)
    {
        var chest = FishingData.ChestById(forced);
        if (chest == null)
        {
            if (forced != "chest" && (forced.Length > 0 || _rng.Randf() >= FishingData.ChestChance)) return null;
            chest = RollChest(luck);
        }
        if (chest == null || BodySprite.FindPicture(chest.Picture) is not { } picture) return null;
        var rarity = Math.Max(0, Finds.Rarities.ToList().FindIndex(r => r.Id == chest.Rarity));
        BodyController.DigPlan? inside = null;
        BeginBox(new Finds.Box(chest.Id, chest.Name, chest.A, 1, chest.Categories), rarity, plan => { inside = plan; return true; }, sea: chest);
        if (inside == null) return null;
        (LastCatch, LastGift, LastChest, LastChestEnd) = (chest.Picture, "", chest.Id, "");
        var words = (forced.Length == 0 ? MomentLine("fish_chest", FishNodChance) : null) ?? FishLine("chest_up");
        Changed?.Invoke();
        return new BodyController.FishCatch(picture, false, Math.Max(2.4, SpeechBubble.ReadTime(words) + 0.2), true, Landed: () =>
        {
            Practise(Skills.Fishing, "fish", rarity: chest.Rarity);
            if (words.Length > 0) _bubble.Say(words);
            Face("fish_chest");
        }, Chest: inside);
    }

    /// <summary>First how rare, then one of those chests; the ones that like this water are likelier.</summary>
    FishingData.Chest? RollChest(double luck)
    {
        var there = FishingData.Chests.Where(c => BodySprite.HasFindPicture(c.Picture)).ToList();
        var shares = Finds.Rarities.Select((r, i) => (r.Id, Share: r.Chance * (i == 0 ? 1 : luck * FishingData.ChestLuck))).Where(r => there.Any(c => c.Rarity == r.Id)).ToList();
        if (shares.Count == 0) return null;
        var roll = _rng.Randf() * shares.Sum(s => s.Share);
        var rarity = shares.FirstOrDefault(s => (roll -= s.Share) <= 0).Id ?? shares[^1].Id;
        var kinds = there.Where(c => c.Rarity == rarity).ToList();
        double Weight(FishingData.Chest c) => c.Likes.Contains(LastWater) ? FishingData.ChestLiking : 1;
        var at = _rng.Randf() * kinds.Sum(Weight);
        return kinds.FirstOrDefault(c => (at -= Weight(c)) <= 0) ?? kinds[^1];
    }

    BodyController.ChestCurse? CurseOf(FishingData.Chest chest, List<Finds.Find> loot, Func<Finds.Find, BodyController.DigItem> item, Action burst)
    {
        if (BodySprite.FindPicture(chest.Picture + "_on") is not { } on) return null;
        var said = 0;
        return new BodyController.ChestCurse(chest.Curse, on, FishingData.CurseSeconds.GetValueOrDefault(chest.Curse, 9), moment =>
        {
            if (moment is "better" or "alone" or "blast") LastChestEnd = moment;
            Face($"chest_{chest.Curse}_{moment}");
            // a word for every touch would be a chatter: the first one, and now and then
            if (moment == "help" && said++ % 3 != 0) return;
            var line = FishLine($"{chest.Curse}_{moment}");
            if (line.Length == 0) return;
            if (moment == "blast") SayAfter(line, 12); else _bubble.Say(line, null, _body.FindLift);
        },
        () =>
        {
            // it is so relieved that there is one more thing in it
            var rarity = Finds.Rarities.ToList().FindIndex(r => r.Id == chest.Rarity);
            var more = Finds.Toward(Finds.Pick(_rng.Randf, not: loot[^1].Id, luck: 1 + Math.Max(0, rarity), among: chest.Categories), Collection, _rng.Randf, chest.Categories, loot);
            if (more == null || BodySprite.FindPicture(more.Id) == null) return null;
            loot.Add(more);
            Owed.Promise(DigScene, new Owed.Prize(Finds: (Owed.For(DigScene)?.Finds ?? Array.Empty<string>()).Append(more.Id).ToArray()));
            return item(more);
        },
        chest.Curse != "rage" ? null : at => { burst(); Burst(at, loot); });
    }

    void Burst(Vector2 at, List<Finds.Find> loot)
    {
        HandOverLate(ChestScene);                                        // (what an earlier one left lying)
        _scatterNames.Clear();
        Owed.Promise(ChestScene, new Owed.Prize(Finds: loot.Select(f => f.Id).ToArray()));
        Owed.Settle(DigScene);
        if (_scatter is not { Loaded: true }) { FinishScatter(); return; }
        var art = BodySprite.ArtScale;
        var screen = _body.UsableRect();
        var wide = 190 * art;
        _scatterFoot = screen.End.Y;
        var left = Math.Clamp(at.X - wide, screen.Position.X, Math.Max(screen.Position.X, screen.End.X - 2 * wide));
        var top = Math.Max(screen.Position.Y, at.Y - 110 * art);
        _scatter.PutAway();
        _scatter.Begin(new Rect2I((int)left, (int)top, (int)Math.Min(2 * wide, screen.Size.X), (int)(_scatterFoot - top)));
        _scatter.Burst(new Vector2(at.X, at.Y));
        // to either side, well apart
        var room = 14 * art;
        var places = Enumerable.Range(0, 7).SelectMany(i => new[] { -1, 1 }.Select(s => at.X + s * (26 + 22 * i + _rng.RandfRange(-4, 4)) * art))
            .Where(x => x > Math.Max(left, screen.Position.X) + room && x < Math.Min(left + 2 * wide, screen.End.X) - room).Take(loot.Count + 2).OrderBy(_ => _rng.Randf()).ToList();
        for (var i = 0; i < loot.Count; i++)
            _scatter.Rain(BodySprite.FindPicture(loot[i].Id)!, loot[i].Id, places[i % places.Count], 0.05f + 0.06f * i);
        _scatterAge = 0;
        _scatterTick!.Start();
        _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, _scatter.GetWindowId()));
        Changed?.Invoke();
    }

    void ScatterTick()
    {
        if (!ScatterLies) { _scatterTick!.Stop(); return; }
        _scatterAge += _scatterTick!.WaitTime;
        if (_body.Asleep || _scatterAge > ScatterPatience || _sensor.IsFullscreen(_sensor.GetForeground())) { FinishScatter(); return; }
        if (_scatterAge < 2.5 || !_body.IdleOnGround || _body.Tumbling) return;
        BombWindow.Gem? at = null;
        _body.Gather(new BodyController.GatherPlan(
            () =>
            {
                at = _scatter!.Gems.Where(g => g.Gone < 0).OrderBy(g => Math.Abs(g.X - _body.CentreX)).FirstOrDefault();
                return at is { } gem ? new BodyController.GatherTarget(gem.X, () => gem.Lies, () => gem.Gone < 0) : null;
            },
            () => { if (at is { } gem) TakeScattered(gem, false); },
            _ => Changed?.Invoke()));
    }

    void TakeScattered(BombWindow.Gem gem, bool clicked)
    {
        if (gem.Gone >= 0 || _scatter == null) return;
        _scatter.Take(gem);
        if (Finds.ById(gem.Find) is { } find && Owed.For(ChestScene) is { } prize)
        {
            var left = prize.Finds.ToList();
            if (left.Remove(find.Id))
            {
                if (left.Count > 0) Owed.Promise(ChestScene, new Owed.Prize(Finds: left.ToArray())); else Owed.Settle(ChestScene);
                Collection.Add(find.Id);
                EarnFind(find);
                _scatterNames.Add($"{find.A} {find.Name}".Trim());
                Face("dig_keep");
            }
        }
        if (ScatterLies) { Changed?.Invoke(); return; }
        _scatterTick!.Stop();
        SayAfter(FishLine(clicked ? "scatter_clicked" : "scatter_done"));
        GetTree().CreateTimer(1.5).Timeout += () => { if (!ScatterLies) _scatter?.PutAway(); };
        Changed?.Invoke();
    }

    /// <summary>Whatever still lies about is hers now.</summary>
    void FinishScatter()
    {
        _scatterTick?.Stop();
        _scatter?.PutAway();
        foreach (var id in Owed.For(ChestScene)?.Finds ?? Array.Empty<string>())
            if (Finds.ById(id) is { } find) EarnFind(find);
        HandOverLate(ChestScene);
    }

    /// <summary>Debug: what a click on the cursed chest over her head does.</summary>
    public string DebugTouchChest() => _body.ChestCursed is { Length: > 0 } kind && _body.TouchChest() ? $"{kind}: {_body.ChestLevel:0.00}" : "there is no cursed chest over her head";
}
