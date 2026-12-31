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
    /// <summary>The bomb flower: plucked, admired, thrown, gone off; the gems are gathered or clicked, and hers whatever happens; the pointer is knocked only where it may be.</summary>
    async Task TestBomb()
    {
        var monitor = new Rect2I(Screen.Position, Screen.Size + new Vector2I(0, 40));
        _body.Monitors = () => new[] { monitor };
        _body.TaskbarBusy = (_, _) => Array.Empty<(int, int)>();
        _body.SetWandering(false);
        var realPointer = _body.Pointer;
        var pointer = new Vector2I(Screen.Position.X + 5, Screen.Position.Y + 5);
        _body.Pointer = () => pointer;
        var rest = _desk.Cursor;
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = new ContractState();
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0, Pace = 0.3f };
        AddChild(brain);
        var have = new Collection("user://bomb_selftest_collection.json");
        have.Clear();
        brain.Collection = have;
        brain.Pantry = new Pantry("user://bomb_selftest_pantry.json");
        brain.Skills = new Skills("user://bomb_selftest_skills.json");
        brain.Drack = new Drack("user://bomb_selftest_drack.json");
        var plot = new PlantWindow();
        AddChild(plot);
        plot.Open(Screen.Position);
        var bombs = new BombWindow();
        AddChild(bombs);
        bombs.Open(Screen.Position);
        Check(!brain.DebugPlantDice().Contains("bomb_flower") && brain.DebugBomb(true).StartsWith("no "), "bomb: without its window it stays away");
        brain.UseBombs(bombs);
        brain.StartPlants(plot, "");
        _body.PlantOnWander = null;
        _body.PlantSpeed = 4f;

        var spec = brain.PlantData.Crops.First(c => c.Id == "bomb_flower").Bomb!;
        Check(spec is { Gems: > 0, Shards: > 0 } && bombs.Loaded && Enumerable.Range(0, 5).All(i => BodySprite.Part($"plant_bomb_flower_{i:00}.png") != null)
            && Enumerable.Range(0, 3).All(i => BodySprite.Part($"bombbit_ripe_{i:00}.png") != null) && Enumerable.Range(0, 4).All(i => BombWindow.Shard(i) != null)
            && !_sprite.HasAnimation("bombbit_bomb"), "bomb: its pictures are there");
        foreach (var moment in new[] { "bomb_proud", "bomb_notice", "bomb_duck", "bomb_gems" })
            Check(brain.DebugFace(moment) is { Length: > 0 } && _sprite.FaceName is { Length: > 0 }, $"bomb: a face for {moment}");
        _body.ShowFace(null);
        Check(Enumerable.Range(0, 30).Any(_ => brain.DebugPlantDice().Contains("bomb_flower")), "bomb: it comes up by itself");

        int Gems() => brain.Finds.All.Where(f => f.Category == "gem").Sum(f => have.Count(f.Id));
        bool Owes() => brain.Owed.For("plant") is { } p && (p.Copper > 0 || p.Finds.Length > 0);
        bool Straight() => _sprite.Squash == Vector2.One && _body.Bombing == "";
        var before = 0;
        async Task Start(int x)
        {
            await WaitUntil(() => brain.PlantStage < 0 && _body.IdleOnGround, 30);
            brain.Drack.Empty();
            before = Gems();
            bombs.Speed = 4;
            _win.Position = new Vector2I(x, GroundY);
            brain.DebugBomb(false);
        }

        // ---- all of it, as it should go ----
        await Start(500);
        var looks = new HashSet<Texture2D>();
        await WaitUntil(() => { if (plot.Show.Plant is { } p) looks.Add(p); return looks.Count >= 3; }, 15);
        Check(looks.Count >= 3 && Owes() && brain.Owed.For("plant")!.Finds.Length == spec.Gems && brain.BombPhase == "ground", $"bomb: it nods, and what it gives is settled ({looks.Count})");
        brain.DebugTend();
        await WaitUntil(() => _body.Bombing == "pull", 20);
        Check(_body.Bombing == "pull" && !_body.InScene && bombs.InUse && bombs.State == "", "bomb: she takes hold of it");
        await WaitUntil(() => _body.Bombing == "proud", 10);
        Check(_body.InScene && brain.BombPhase == "held" && plot.Show.Plant == BodySprite.Part("plant_bomb_flower_04.png"), "bomb: it is out, and she cannot be picked up");
        await WaitUntil(() => bombs.Lit, 10);
        Check(bombs.State == "held" && bombs.Bomb.Y < _win.Position.Y + BodySprite.FeetY - BodySprite.Headroom + 40 && _body.ShownThing() is { } shown && shown.HasPoint((Vector2I)bombs.Bomb), "bomb: over her head, its wick burns, and her words keep clear of it");
        Check(!_body.Grab() && _body.Bombing.Length > 0, "bomb: a tug changes nothing");
        _body.LetGo();
        var slow = bombs.FlashRate;
        await WaitUntil(() => _body.Bombing == "panic", 10);
        Check(_body.Bombing == "panic" && _sprite.FaceName is "scream" or "startled", $"bomb: she has noticed ({_sprite.FaceName})");
        await WaitUntil(() => bombs.State == "air", 10);
        Check(brain.BombPhase == "thrown" && !_body.InScene && _body.ShownThing() == null && !brain.DebugTend().StartsWith("off"), "bomb: thrown");
        await WaitUntil(() => bombs.State == "lies", 10);
        var fast = bombs.FlashRate;
        Check(slow is > 0.5f and < 2 && fast > slow * 2 && bombs.Burnt is > 0.5f and < 1, $"bomb: it flashes faster as the wick burns down ({slow:0.0}, {fast:0.0}, {bombs.Burnt:0.00} gone)");
        Check(_body.Bombing == "duck" && Math.Abs(bombs.Bomb.X - _body.CentreX) > 90 * BodySprite.ArtScale && Screen.HasPoint((Vector2I)bombs.Bomb), $"bomb: well away from her, and she ducks ({(bombs.Bomb.X - _body.CentreX) / BodySprite.ArtScale:0})");
        await WaitUntil(() => bombs.State == "blast", 10);
        Check(brain.BombPhase == "gems" && bombs.Gems.Count == spec.Gems + spec.Shards && bombs.MousePassthrough && _desk.Cursor == rest, $"bomb: it goes off, {bombs.Gems.Count} gems fly");
        await WaitUntil(() => bombs.State == "gems" && bombs.Gems.All(g => g.Lies), 10);
        Check(!bombs.MousePassthrough && bombs.Gems.All(g => g.X > Screen.Position.X && g.X < Screen.End.X), "bomb: they lie there, and can be clicked");
        await WaitUntil(() => _body.Bombing == "", 10);
        await WaitUntil(() => brain.PlantStage == 4, 60);
        Check(brain.PlantStage == 4 && Gems() == before + spec.Gems && brain.Drack.Purse >= spec.Pays.Least && !Owes(), $"bomb: she gathers them all by herself ({Gems() - before} gems, {brain.Drack.Purse})");
        await WaitUntil(Straight, 5);                                         // (up again from the last gem)
        Check(Straight(), "bomb: she stands straight again");
        await WaitUntil(() => brain.PlantStage < 0, 20);
        Check(!plot.InUse && !bombs.InUse, "bomb: the ground is clear again");

        // ---- picked up before it is out: it waits; after the throw: it goes off without her; the user clicks the gems; the pointer is left alone unsigned ----
        await Start(500);
        brain.DebugTend();
        await WaitUntil(() => _body.Bombing == "pull", 20);
        Check(_body.Grab() && _body.Bombing == "" && brain.BombPhase == "ground" && !bombs.InUse && Owes() && plot.Show.Plant == BodySprite.Part("plant_bomb_flower_03.png"), "bomb: picked up too soon, it stays in the ground");
        _body.LetGo();
        await WaitUntil(() => _body.IdleOnGround, 20);
        brain.DebugTend();
        await WaitUntil(() => bombs.State == "air", 40);
        Check(_body.Grab() && _body.Bombing == "" && bombs.State == "air", "bomb: picked up after the throw, it flies on");
        await WaitUntil(() => { pointer = (Vector2I)bombs.Bomb - new Vector2I(20, 30); return bombs.State == "blast"; }, 10);
        Check(brain.BombPhase == "gems" && _desk.Cursor == rest, "bomb: without a contract the pointer is left alone, right beside it");
        await WaitUntil(() => bombs.State == "gems" && bombs.Gems.All(g => g.Lies), 10);
        foreach (var gem in bombs.Gems.ToList()) bombs.Click(bombs.Place(gem));
        Check(brain.PlantStage == 4 && Gems() == before + spec.Gems && brain.Drack.Purse >= spec.Pays.Least && !Owes(), $"bomb: every one clicked, all of it hers ({Gems() - before}, {brain.Drack.Purse})");
        _body.LetGo();

        // ---- signed and cheeky: a pointer too near is knocked away ----
        state.Choices["mischief"] = "cheeky";
        state.Signed = true;
        pointer = new Vector2I(Screen.Position.X + 5, Screen.Position.Y + 5);
        await Start(Screen.End.X - 420);
        brain.DebugTend();
        await WaitUntil(() => bombs.State == "lies", 60);
        pointer = (Vector2I)bombs.Bomb - new Vector2I(20, 30);
        rest = _desk.Cursor;
        await WaitUntil(() => bombs.State is "blast" or "gems", 10);
        await Delay(0.3);
        Check(_desk.Cursor != rest, "bomb: signed and cheeky, the blast knocks a pointer beside it away");

        // ---- hidden while they lie there ----
        _body.Sleep();
        brain.SyncPlants();
        Check(brain.PlantStage == 4 && !bombs.InUse && !Owes() && Gems() == before + spec.Gems && brain.Drack.Purse >= spec.Pays.Least, "bomb: hidden with the gems lying there, all of it is hers at once");
        _body.Wake();
        await WaitUntil(() => _body.IdleOnGround && brain.PlantStage < 0, 30);

        // ---- hidden with it over her head; and let go of in mid-scene ----
        pointer = new Vector2I(Screen.Position.X + 5, Screen.Position.Y + 5);
        await Start(500);
        brain.DebugTend();
        await WaitUntil(() => _body.Bombing == "proud", 30);
        _body.Sleep();
        brain.SyncPlants();
        Check(!_body.InScene && !Owes() && Gems() == before + spec.Gems && !bombs.InUse && _body.ShownThing() == null, "bomb: hidden with it in her hands, all of it is hers");
        _body.Wake();
        await WaitUntil(() => _body.IdleOnGround && brain.PlantStage < 0, 30);
        await Start(500);
        brain.DebugTend();
        await WaitUntil(() => _body.Bombing == "panic", 30);
        _body.GrabInScenes = true;
        Check(_body.Grab() && bombs.State == "air" && brain.BombPhase == "thrown", "bomb: where a grab may end a scene, it drops out of her hands");
        _body.GrabInScenes = false;
        await WaitUntil(() => brain.BombPhase == "gems", 10);
        Check(brain.BombPhase == "gems" && Owes(), "bomb: and goes off all the same");
        _body.LetGo();
        await WaitUntil(() => _body.IdleOnGround && bombs.State == "gems", 20);
        brain.DebugTend();
        await WaitUntil(() => brain.PlantStage == 4, 60);
        Check(brain.PlantStage == 4 && Gems() == before + spec.Gems && !Owes(), "bomb: she comes back for the gems");

        brain.QueueFree();
        plot.QueueFree();
        bombs.QueueFree();
        bubble.QueueFree();
        have.Clear();
        _body.PlantSpeed = 1f;
        _body.Pointer = realPointer;
        _body.TaskbarBusy = null;
        _body.Monitors = () => _body.Screens();
    }
}
