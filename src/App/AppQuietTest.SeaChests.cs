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
    // chests on the fishing line: any water, opened like a loot box; the three cursed ones helped and left alone; nothing in one is ever lost
    async Task TestSeaChests()
    {
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        _body.AbortWalk();
        _win.Position = new Vector2I(900, GroundY);
        _body.StartOnGround();
        await Delay(0.2);
        var realPointer = _body.Pointer;
        var pointer = new Vector2I(Screen.Position.X + 5, Screen.Position.Y + 5);
        _body.Pointer = () => pointer;

        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = new ContractState();
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0 };
        AddChild(brain);
        var have = new Collection("user://seachest_selftest_collection.json");
        have.Clear();
        brain.Collection = have;
        brain.Pantry = new Pantry("user://seachest_selftest_pantry.json");
        brain.Skills = new Skills("user://seachest_selftest_skills.json");
        brain.Drack = new Drack("user://seachest_selftest_drack.json");
        var pond = new FishingWindow();
        AddChild(pond);
        pond.Open(Screen.Position);
        brain.StartFishing(pond);
        _body.FishOnWander = null;
        _body.DigOnWander = null;
        var data = brain.FishingData;
        have.Add(FishingData.Rod);
        int Kept() => brain.Finds.All.Where(f => f.Id != FishingData.Rod).Sum(f => have.Count(f.Id));

        Check(data.Chests.Count == 10 && data.ChestChance is > 0 and < 0.3
            && data.Chests.All(c => BodySprite.HasFindPicture(c.Picture) && BodySprite.HasFindPicture(c.Picture + "_open") && (c.Curse.Length == 0 || BodySprite.HasFindPicture(c.Picture + "_on"))
                && brain.Finds.Rarities.Any(r => r.Id == c.Rarity) && c.Say.Length > 0 && c.Categories.Length > 0
                && c.Categories.All(k => brain.Finds.All.Any(f => f.Category == k && !f.Made)) && c.Likes.All(w => data.Waters.Any(x => x.Id == w)))
            && data.Chests.Select(c => c.Curse).Where(c => c.Length > 0).OrderBy(c => c).SequenceEqual(new[] { "rage", "sorrow", "tipsy" })
            && new[] { "sorrow_begin", "sorrow_better", "sorrow_alone", "rage_begin", "rage_better", "rage_blast", "tipsy_begin", "tipsy_alone", "chest_up", "scatter_done" }.All(data.Lines.ContainsKey),
            "sea chests: pictures, rarities, kinds of find, waters and lines are all there");

        // up it comes, down beside her, into her hands, and open: what it promised is what she has
        async Task Catch(string id)
        {
            brain.DebugFish(id);
            await WaitUntil(() => _body.FishBiting, 30);
            brain.DebugHelpFish();
        }
        string[] Promised() => brain.Owed.For("dig")?.Finds ?? Array.Empty<string>();

        await Catch("chest");
        Check(brain.LastCatch.StartsWith("seachest_") && data.ChestById(brain.LastCatch) != null, $"the dice bring up a chest ({brain.LastCatch})");
        _body.Sleep();
        Check(!_body.Fishing && Kept() == 0 && Promised().Length == 0, "gone while it is still under water: there was no chest");
        _body.Wake();
        await Delay(0.3);

        await Catch("seachest_castaway");
        var seen = "";
        string[] promised = Array.Empty<string>();
        for (var end = Time.GetTicksMsec() + 40000; Time.GetTicksMsec() < end && _body.Fishing;)
        {
            if (!seen.EndsWith(_body.FishStage)) seen += "," + _body.FishStage;
            if (_body.FishStage == "chest") promised = Promised();
            await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame);
        }
        Check(seen == ",fight,fling,chest" && promised.Length >= 2 && !pond.InUse, $"it is pulled up and set down beside her, and that is the end of the fishing ({seen}, {promised.Length} things)");
        Check(_body.Digging && _sprite.FindShowing, "she turns to it at once");
        await WaitUntil(() => !_body.Digging, 60);
        Check(Kept() == promised.Length && promised.All(id => have.Count(id) > 0) && Promised().Length == 0 && brain.LastChest == "castaway" && _body.IdleOnGround,
            $"it opens like a loot box and all of it is hers ({Kept()} of {promised.Length})");

        // carried off between the pond and her hands
        have.Clear(); have.Add(FishingData.Rod);
        await Catch("seachest_coral");
        await WaitUntil(() => _body.FishStage == "chest", 30);
        promised = Promised();
        _body.Sleep();
        Check(!_body.Fishing && !_body.Digging && !_sprite.FindShowing && promised.Length >= 2 && Kept() == promised.Length && Promised().Length == 0, $"hidden just as she sets it down, she still gets what is in it ({Kept()} of {promised.Length})");
        _body.Wake();
        await Delay(0.3);

        async Task<string[]> UntilCursed(string id)
        {
            have.Clear(); have.Add(FishingData.Rod);
            await Catch("seachest_" + id);
            await WaitUntil(() => _body.ChestCursed == id, 60);
            return Promised();
        }

        // sorrow: stroked with the pointer
        promised = await UntilCursed("sorrow");
        Check(_body.ChestCursed == "sorrow" && _body.InScene, "the sad chest weeps over her head");
        await WaitUntil(() => _sprite.Chest.Bits > 0, 5);
        Check(_sprite.Chest.Bits > 0 && _sprite.Chest.Puddle > 0, "tears fall and a puddle spreads");
        for (var i = 0; i < 40 && _body.ChestCursed.Length > 0; i++)
        {
            pointer = (Vector2I)(_body.ChestAt + new Vector2(i % 2 == 0 ? -20 : 20, 0));
            _desk.MovePointer();
            await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame);
        }
        Check(brain.LastChestEnd == "better", $"stroking comforts it ({brain.LastChestEnd})");
        await WaitUntil(() => !_body.Digging, 60);
        Check(Kept() == promised.Length + 1 && Promised().Length == 0 && _sprite.Chest.Bits == 0 && _sprite.Lean == 0, $"and it gives one thing more ({Kept()}, promised {promised.Length})");
        pointer = new Vector2I(Screen.Position.X + 5, Screen.Position.Y + 5);

        promised = await UntilCursed("sorrow");
        await WaitUntil(() => _body.ChestCursed.Length == 0, 60);
        Check(brain.LastChestEnd == "alone", $"left alone it cries itself out ({brain.LastChestEnd})");
        await WaitUntil(() => !_body.Digging, 60);
        Check(Kept() == promised.Length && _sprite.Lean == 0, $"she keeps her feet in the puddle, and what was in it ({Kept()} of {promised.Length})");

        // rage: cooled, and not cooled
        promised = await UntilCursed("rage");
        for (var i = 0; i < 12 && _body.ChestCursed.Length > 0; i++) { _body.TouchChest(); await Delay(0.05); }
        Check(brain.LastChestEnd == "better", $"water cools the angry one ({brain.LastChestEnd})");
        await WaitUntil(() => !_body.Digging, 60);
        Check(Kept() == promised.Length + 1, $"and it gives one thing more too ({Kept()}, promised {promised.Length})");

        promised = await UntilCursed("rage");
        await WaitUntil(() => brain.LastChestEnd == "blast", 60);
        Check(brain.LastChestEnd == "blast" && _body.Tumbling && !_body.Digging && !_sprite.FindShowing && Kept() == promised.Length && brain.Owed.For("chest") == null,
            $"nobody cools it: it goes off and throws her; with no window to burst in, it is all hers at once ({Kept()} of {promised.Length})");
        await WaitUntil(() => _body.IdleOnGround, 30);

        var scatter = new BombWindow();
        AddChild(scatter);
        scatter.Open(Screen.Position);
        brain.UseChestBlast(scatter);
        promised = await UntilCursed("rage");
        await WaitUntil(() => brain.LastChestEnd == "blast", 60);
        Check(scatter.InUse && scatter.Gems.Count == promised.Length && Kept() == 0 && brain.Owed.For("chest")?.Finds.Length == promised.Length, $"what was in it flies about ({scatter.Gems.Count} of {promised.Length})");
        await WaitUntil(() => scatter.State == "gems" && scatter.Gems.All(g => g.Lies), 20);
        Check(scatter.State == "gems" && scatter.Gems.All(g => g.X > Screen.Position.X && g.X < Screen.End.X), "and lies on the ground, all of it on the screen");
        var first = scatter.Gems[0];
        scatter.Click(new Vector2(first.X, Screen.End.Y - 8 * BodySprite.ArtScale));
        Check(Kept() == 1 && brain.Owed.For("chest")?.Finds.Length == promised.Length - 1, $"a click picks one up ({Kept()})");
        await WaitUntil(() => Kept() == promised.Length, 60);
        Check(Kept() == promised.Length && brain.Owed.For("chest") == null, $"she gathers the rest ({Kept()} of {promised.Length})");
        await WaitUntil(() => _body.IdleOnGround && !_body.Gathering, 30);

        promised = await UntilCursed("tipsy");
        await WaitUntil(() => Math.Abs(_sprite.Lean) > 0.05f, 20);
        Check(Math.Abs(_sprite.Lean) > 0.05f, "the tipsy one has her swaying");
        await WaitUntil(() => !_body.Digging, 60);
        Check(Kept() == promised.Length && _sprite.Lean == 0 && _body.IdleOnGround, $"then it opens and she stands straight ({Kept()} of {promised.Length})");

        // hidden in the middle of it
        promised = await UntilCursed("sorrow");
        _body.Sleep();
        Check(_body.ChestCursed.Length == 0 && _sprite.Chest.Bits == 0 && Kept() == promised.Length, $"cut short in the middle of the crying, nothing is lost ({Kept()} of {promised.Length})");
        _body.Wake();

        have.Clear();
        _body.Pointer = realPointer;
        scatter.QueueFree();
        pond.QueueFree();
        brain.QueueFree();
        bubble.QueueFree();
        await Delay(0.2);
    }
}
