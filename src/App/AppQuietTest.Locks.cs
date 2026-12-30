using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;

namespace Lily.App;

public partial class AppQuietTest
{
    /// <summary>
    /// Which of her doings are scenes and from when on (good finds, loot boxes, forging, the dumpster, the quit crystal; the envelope, the big
    /// box and the holes are in their own tests), and that nothing she has found is lost when she is called away.
    /// </summary>
    async Task TestLocks()
    {
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        _body.AbortWalk();
        _win.Position = new Vector2I(900, GroundY);
        _body.StartOnGround();
        await Delay(0.2);
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://locks_selftest_contract.json");
        state.Signed = true;
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0 };
        AddChild(brain);
        var have = new Collection("user://locks_selftest_collection.json");
        var pantry = new Pantry("user://locks_selftest_pantry.json");
        have.Clear();
        pantry.Clear();
        (brain.Collection, brain.Pantry) = (have, pantry);
        brain.Skills = new Skills("user://locks_selftest_skills.json");
        brain.Drack = new Drack("user://locks_selftest_drack.json");
        const string owedFile = "user://locks_selftest_owed.json";
        DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(owedFile));
        brain.Owed = new Owed(owedFile);
        var gull = new CritterWindow();
        AddChild(gull);
        gull.Open(Screen.Position);
        brain.StartFood(gull);
        brain.StartCooking();
        brain.CookingData.HaulChance = 1;
        brain.FoodData.CookieChance = brain.FoodData.CookieCrack = 0;
        (_body.DiveOnWander, _body.DigOnWander, _body.CubeOnWander) = (null, null, null);
        _body.DigSpeed = 3f;

        async Task Free()
        {
            if (_body.State == BodyController.BodyState.Carried) _body.LetGo();
            await WaitUntil(() => _body.IdleOnGround, 60);
            bubble.Fade();
        }

        // ---- a common find: never locked, never lost ----
        brain.DebugDig("trilobite", true);
        await WaitUntil(() => brain.Owed.For("dig") != null, 40);
        var xp = have.Xp;
        Check(new Owed(owedFile).For("dig") is { Finds.Length: 1 } && !_body.InScene && have.Count("trilobite") == 0, "locks: a common find is promised as it comes out of the ground, and is no scene");
        Check(_body.Grab() && have.Count("trilobite") == 1 && have.Xp > xp && brain.Owed.Scenes.Count == 0, "locks: picked up before she has looked at it, it is hers and counts");
        await Free();
        brain.DebugDig("trilobite", true);
        await WaitUntil(() => brain.LastFaceMoment.StartsWith("dig_ponder"), 60);
        Check(_body.Grab() && have.Count("trilobite") == 2, $"locks: picked up while she makes up her mind, she keeps what she would have kept ({have.Count("trilobite")})");
        await Free();
        brain.DebugDig("trilobite", false);
        await WaitUntil(() => _body.DigStrikes > 0 && _sprite.FindShowing, 60);
        Check(_body.Grab() && have.Count("trilobite") == 2 && brain.Owed.Scenes.Count == 0, "locks: what she would have tossed is not kept");
        await Free();
        brain.DebugDig("trilobite", true);
        await WaitUntil(() => !_body.Digging, 90);
        Check(have.Count("trilobite") == 3 && brain.Owed.Scenes.Count == 0, "locks: an ordinary dig gives it once");

        // ---- a good one: from the last swing until it is put away ----
        await Free();
        brain.DebugDig("old_helmet", true);
        await WaitUntil(() => _body.DigStrikes > 0, 40);
        var early = _body.InScene;
        await WaitUntil(() => _body.InScene, 40);
        Check(!early && _body.InScene && !_sprite.FindShowing && !_body.Grab() && _body.Digging, "locks: a rare find: from her last swing on she cannot be picked up");
        _body.LetGo();
        await WaitUntil(() => _sprite.FindShowing && have.Count("old_helmet") == 1, 60);
        Check(_body.InScene && !_body.Grab() && _body.Digging, "locks: nor while she shows it");
        _body.LetGo();
        await WaitUntil(() => !_body.Digging, 60);
        Check(!_body.InScene && have.Count("old_helmet") == 1, "locks: once it is in her pouch she can be");
        await Free();
        _body.GrabInScenes = true;
        brain.DebugDig("old_helmet", true);
        await WaitUntil(() => _sprite.FindShowing, 60);
        Check(_body.Grab() && !_body.InScene && have.Count("old_helmet") == 2, "locks: with the settings tick she can, and it is hers all the same");
        _body.GrabInScenes = false;
        await Free();

        // ---- a loot box, hidden half way ----
        var before = have.Total;
        brain.DebugDigBox("chest", "rare");
        await WaitUntil(() => _body.InScene, 60);
        var held = brain.LastBox is not null;
        await WaitUntil(() => _body.DigLooted == 1, 60);
        Check(held && _body.InScene && !_body.Grab() && have.Total == before + 1, "locks: a loot box is a scene from the moment she holds it up");
        _body.LetGo();
        var inside = brain.LastBox!.Value.Loot.Count;
        _body.Sleep();
        Check(!_body.InScene && have.Total == before + inside && inside > 1 && brain.Owed.Scenes.Count == 0, $"locks: hidden half way through, she has all {inside} things ({have.Total - before})");
        _body.Wake();
        await Free();
        before = have.Total;
        brain.DebugDigBox("chest", "common");
        await WaitUntil(() => !_body.Digging, 120);
        Check(have.Total == before + _body.DigLooted && !_body.InScene && brain.Owed.Scenes.Count == 0, "locks: a whole box gives each thing once");
        await Free();

        // ---- forging ----
        var made = brain.Finds.All.First(f => f.Category == "weapon" && f.Recipe != null && have.Count(f.Id) == 0 && BodySprite.FindPicture(f.Id) != null);
        brain.DebugForge(made.Id);
        await WaitUntil(() => _sprite.FindShowing, 10);
        early = _body.InScene;
        await WaitUntil(() => _body.InScene, 60);
        Check(!early && _body.InScene && _body.DigFed == 0 && !_body.Grab() && have.Count(made.Id) == 0, "locks: forging is a scene from the first thing that goes in");
        _body.LetGo();
        await WaitUntil(() => !_body.Digging, 120);
        Check(have.Count(made.Id) == 1 && !_body.InScene, "locks: until the weapon is put away");
        await Free();
        brain.DebugCube("amethyst");
        var locked = false;
        await WaitUntil(() => { locked |= _body.InScene; return !_body.Digging; }, 120);
        Check(!locked && _body.DigFed > 0, "locks: an ordinary cube run is none");
        await Free();
        _body.DigSpeed = 1f;

        // ---- the dumpster ----
        _body.DiveSpeed = 2f;
        var into = brain.DebugDive("fries");
        await WaitUntil(() => brain.Owed.For("dive") != null, 40);
        var stock = brain.CookingData.Ingredients.Sum(i => pantry.Stock(i.Id));
        Check(_body.InScene && !_body.Grab() && _body.Diving && pantry.Count("fries") == 0 && new Owed(owedFile).For("dive") is { Food.Length: 1 }, $"locks: head first in the bin she cannot be pulled out ({into}; scene {_body.SceneName}, diving {_body.Diving}, {_body.State}, fries {pantry.Count("fries")}, owed {string.Join(",", brain.Owed.Scenes)})");
        _body.LetGo();
        _body.Sleep();
        Check(!_body.InScene && pantry.Count("fries") == 1 && brain.CookingData.Ingredients.Sum(i => pantry.Stock(i.Id)) > stock && brain.Owed.Scenes.Count == 0,
            "locks: hidden while she rummages, the food is hers and so is what else was in there");
        _body.Wake();
        await Free();
        brain.DebugDive("none");
        await WaitUntil(() => _body.InScene, 40);
        await WaitUntil(() => !_body.Diving, 60);
        Check(!_body.InScene && _body.IdleOnGround && brain.Owed.Scenes.Count == 0, "locks: out of an empty bin she is free again");
        _body.DiveSpeed = 1f;
        await Free();

        brain.QueueFree();
        gull.QueueFree();
        bubble.QueueFree();
        have.Clear();
        pantry.Clear();
    }
}
