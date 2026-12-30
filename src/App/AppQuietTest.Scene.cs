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
    // scenes: locked she is not picked up, the lock gives way when it must, what a scene owes her is paid once whatever happens,
    // and an event plant waits for her, finds another spot and draws her back from another monitor
    async Task TestScene()
    {
        const int bar = 40;
        var left = Screen;
        var right = new Rect2I(left.End.X, left.Position.Y, left.Size.X, left.Size.Y);
        Rect2I Tall(Rect2I r) => new(r.Position, r.Size + new Vector2I(0, bar));
        _body.Screens = () => new[] { left, right };
        _body.UsableRect = () => _win.Position.X + _win.Size.X / 2 >= right.Position.X ? right : left;
        _body.Monitors = () => new[] { Tall(left), Tall(right) };
        IReadOnlyList<(int From, int To)> taken = Array.Empty<(int, int)>();
        _body.TaskbarBusy = (_, _) => taken;
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        _body.AbortWalk();
        _win.Position = new Vector2I(900, GroundY);
        _body.StartOnGround();
        var pointer = new Vector2I(1000, 400);
        _body.Pointer = () => pointer;
        await Delay(0.2);

        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://scene_selftest_contract.json");
        state.Signed = true;
        const string settings = "user://scene_selftest.cfg", owedFile = "user://scene_selftest_owed.json";
        foreach (var old in new[] { settings, owedFile }) DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(old));
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0 };
        AddChild(brain);
        var pantry = new Pantry("user://scene_selftest_pantry.json");
        var have = new Collection("user://scene_selftest_collection.json");
        pantry.Clear();
        have.Clear();
        (brain.Pantry, brain.Collection) = (pantry, have);
        brain.Skills = new Skills("user://scene_selftest_skills.json");
        brain.Drack = new Drack("user://scene_selftest_drack.json");
        brain.Drack.Empty();
        brain.StartScenes(new Owed(owedFile), settings);

        // ---- the lock ----
        var tugs = new List<bool>();
        var cuts = 0;
        BodyController.Scene Made(double longest = 60) => new("test", longest, tugs.Add, () => cuts++);
        Check(!_body.GrabInScenes && _body.BeginScene(Made()) && !_body.BeginScene(Made()) && !_body.IdleOnGround && !_body.CanAct, "scene: she is locked in one, one at a time, and starts nothing else");
        Check(!_body.Grab() && _body.State == BodyController.BodyState.Ground && _body.InScene && tugs.SequenceEqual(new[] { true }), "scene: she cannot be picked up, the scene feels the tug");
        Check(bubble.Showing && brain.LastFaceMoment.StartsWith("busy"), $"scene: and she says she is busy ({brain.LastFaceMoment})");
        _body.LetGo();
        Check(tugs.SequenceEqual(new[] { true, false }) && _body.InScene && cuts == 0, "scene: letting go is felt too");
        _body.EndScene();
        Check(cuts == 0 && _body.IdleOnGround && _body.Grab() && _body.State == BodyController.BodyState.Carried && !_body.BeginScene(Made()), "scene: over, she can be picked up again (and held she starts none)");
        _body.LetGo();
        await WaitUntil(() => _body.IdleOnGround, 15);

        _body.BeginScene(Made(0.5));
        await WaitUntil(() => !_body.InScene, 10);
        Check(!_body.InScene && cuts == 1 && _body.IdleOnGround, "scene: one that never ends gives way by itself");
        _body.BeginScene(Made());
        _body.Sleep();
        Check(!_body.InScene && cuts == 2, "scene: hiding her gets through");
        _body.Wake();
        await WaitUntil(() => _body.IdleOnGround, 10);
        _body.DebugScene(1);
        var locked = _body.InScene;
        await WaitUntil(() => !_body.InScene, 10);
        Check(locked && _body.IdleOnGround, "scene: the debug one locks and opens");

        // ---- the tick ----
        var sheet = new SettingsWindow { GrabInScenes = () => _body.GrabInScenes, SetGrabInScenes = brain.SetGrabInScenes };
        AddChild(sheet);
        sheet.Open(Screen);
        await Delay(0.4);
        var off = sheet.ScenesTick is { Checked: false };
        sheet.ScenesTick?.Press();
        var saved = new ConfigFile();
        saved.Load(settings);
        Check(off && _body.GrabInScenes && (bool)saved.GetValue("body", "grab_in_scenes", false), "settings: picking her up during scenes is off at first; ticked it is on and saved");
        sheet.Close();
        _body.BeginScene(Made());
        Check(_body.Grab() && _body.State == BodyController.BodyState.Carried && !_body.InScene && cuts == 3, "scene: with the tick a grab ends it");
        _body.LetGo();
        await WaitUntil(() => _body.IdleOnGround, 15);
        brain.SetGrabInScenes(false);

        // ---- what it owes her: kept over a quit, paid once ----
        brain.Owed.Promise("test", new Owed.Prize(120, new[] { "amethyst" }, new[] { "tomato" }));
        var next = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0, PayLateDelay = 0.3 };
        AddChild(next);
        (next.Pantry, next.Collection, next.Drack) = (pantry, have, brain.Drack);
        next.StartScenes(new Owed(owedFile), settings);
        await WaitUntil(() => next.LastOwed.Length > 0, 10);
        Check(have.Count("amethyst") == 1 && pantry.Stock("tomato") == 1 && brain.Drack.Purse == 120 && next.LastOwed.Contains("amethyst") && new Owed(owedFile).Scenes.Count == 0,
            $"owed: quit in the middle, she gets it at the next start, once ({next.LastOwed}; {brain.Drack.Purse})");
        next.QueueFree();
        brain.Owed.Settle("test");

        // ---- event plants ----
        var plot = new PlantWindow();
        AddChild(plot);
        plot.Open(Screen.Position);
        brain.StartPlants(plot, "");
        _body.PlantSpeed = 4f;
        var data = brain.PlantData;
        var events = data.Crops.Where(c => c.Event).ToList();
        Check(events.Any(c => c.Id == "golden") && events.All(c => c.Chance > 0) && events.Sum(c => c.Chance) <= 0.14, "event plants have a chance of their own, together about one patch in eight");
        (data.Ripe, data.Fetch, data.Move) = (0.5, 0.4, 1.2);
        int Gems() => brain.Finds.All.Where(f => f.Category == "gem").Sum(f => have.Count(f.Id));
        var gems = Gems();

        async Task<bool> Watered()
        {
            await WaitUntil(() => _body.IdleOnGround && brain.PlantStage < 0, 20);
            brain.DebugSprout("golden");
            brain.DebugTend();
            await WaitUntil(() => brain.PlantStage >= 1, 40);
            return brain.PlantStage >= 1 && new Owed(owedFile).Scenes.Count == 1;
        }

        var promised = await Watered();
        _body.Grab();                                            // no scene: watering can be interrupted
        await WaitUntil(() => brain.PlantStage == 3, 20);
        await Delay(3);
        Check(promised && brain.PlantStage == 3 && Gems() == gems, $"event plant: what it gives is settled at the watering, and it waits however long she is held ({promised}, stage {brain.PlantStage})");
        // put down on the other monitor she goes back for it
        pointer = new Vector2I(right.Position.X + 900, 400);
        _win.Position = new Vector2I(right.Position.X + 800, 300);
        _body.LetGo();
        await WaitUntil(() => _body.IdleOnGround, 15);
        var away = _body.UsableRect() == right;
        await Delay(2);
        var stays = _body.UsableRect() == right;
        var pause = _body.WanderPause;
        (_body.WanderPause, _body.ScreenHopStep, _body.ClimbChance) = ((0.2, 0.3), (0, 0), 0);
        _body.ScreenHopPressure = 0;
        _body.SetWandering(true);
        await WaitUntil(() => brain.LastPlant == "picked" && !_body.Planting, 90);
        Check(away && stays && brain.LastPlant == "picked" && Gems() == gems + 1 && brain.Owed.Scenes.Count == 0 && _body.UsableRect() == left,
            $"event plant: from the other monitor she goes back for it (away {away}, staying put {stays}, {brain.LastPlant}, gems {Gems() - gems})");
        _body.SetWandering(false);
        _body.AbortWalk();

        // its spot is taken for good: it moves
        await Watered();
        _body.Sleep();
        _body.Wake();
        await WaitUntil(() => brain.PlantStage == 3, 20);
        var foot = brain.PlantFoot;
        taken = new[] { ((int)foot.X - 40, (int)foot.X + 40) };
        brain.SyncPlants();
        var hid = !plot.Show.Out;
        await WaitUntil(() => plot.Show.Out, 20);
        Check(hid && plot.Show.Out && brain.PlantFoot.X != foot.X && brain.PlantStage == 3, "event plant: a button takes its spot, it comes up somewhere else");
        // switched off in the middle: hers all the same
        brain.SetPlantsOn(false);
        Check(brain.PlantStage < 0 && Gems() == gems + 2 && brain.Owed.Scenes.Count == 0, $"event plant: gone before she picked it, she still gets the gem ({Gems() - gems})");

        pantry.Clear();
        have.Clear();
        sheet.QueueFree();
        plot.QueueFree();
        brain.QueueFree();
        bubble.QueueFree();
        _body.WanderPause = pause;
        _body.PlantSpeed = 1f;
        _body.TaskbarBusy = null;
        _body.Screens = () => new[] { Screen };
        _body.UsableRect = () => Screen;
        _body.Monitors = () => _body.Screens();
        _win.Position = new Vector2I(900, GroundY);
    }
}
