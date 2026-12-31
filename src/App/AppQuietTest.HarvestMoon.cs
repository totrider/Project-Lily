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
    /// <summary>The harvest moon: it climbs, the row grows under it, she brings it in or the user clicks it; the harvest is hers whatever happens.</summary>
    async Task TestHarvestMoon()
    {
        var monitor = new Rect2I(Screen.Position, Screen.Size + new Vector2I(0, 40));
        _body.Monitors = () => new[] { monitor };
        (int, int)[] busy = Array.Empty<(int, int)>();
        _body.TaskbarBusy = (_, _) => busy;
        _body.SetWandering(false);
        var realPointer = _body.Pointer;
        var pointer = new Vector2I(Screen.Position.X + 5, Screen.Position.Y + 5);
        _body.Pointer = () => pointer;
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = new ContractState();
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0, Pace = 0.3f, MoonClock = () => new DateTime(2026, 6, 15, 12, 0, 0) };
        AddChild(brain);
        brain.Collection = new Collection("user://moon_selftest_collection.json");
        brain.Pantry = new Pantry("user://moon_selftest_pantry.json");
        brain.Skills = new Skills("user://moon_selftest_skills.json");
        brain.Drack = new Drack("user://moon_selftest_drack.json");
        var plot = new PlantWindow();
        AddChild(plot);
        plot.Open(Screen.Position);
        var moon = new HarvestMoonWindow();
        AddChild(moon);
        moon.Open(Screen.Position);
        var row = new CropRowWindow();
        AddChild(row);
        row.Open(Screen.Position);
        Check(!brain.DebugPlantDice().Contains("harvest_moon") && brain.DebugMoon().StartsWith("no "), "moon: without its windows it stays away");
        brain.UseMoon(moon, row);
        brain.StartPlants(plot, "");
        _body.PlantOnWander = null;
        _body.PlantSpeed = 4f;

        var data = brain.PlantData;
        var spec = data.Crops.First(c => c.Id == "harvest_moon").Moon!;
        Check(moon.Loaded && BodySprite.Part("plant_harvest_moon_00.png") != null && BodySprite.Part("plant_harvest_moon_04.png") != null, "moon: its pictures are there");
        foreach (var moment in new[] { "moon_up", "moon_gather", "moon_done" })
            Check(brain.DebugFace(moment) is { Length: > 0 } && _sprite.FaceName is { Length: > 0 }, $"moon: a face for {moment}");
        _body.ShowFace(null);
        Check(Enumerable.Range(0, 40).Any(_ => brain.DebugPlantDice().Contains("harvest_moon")), "moon: it comes up by itself");
        // (full moons of 2026, UTC: 3 January 10:03, 29 July 14:36, 24 December 01:28)
        DateTime Utc(int m, int d, int h) => new DateTime(2026, m, d, h, 0, 0, DateTimeKind.Utc);
        bool Near(DateTime full) => Enumerable.Range(-20, 40).Any(h => Brain.FullMoonNight(full.AddHours(h).ToLocalTime()));
        Check(Near(Utc(1, 3, 10)) && Near(Utc(7, 29, 15)) && Near(Utc(12, 24, 1)) && !Near(Utc(1, 18, 20)) && !Near(Utc(8, 12, 18)) && !Brain.FullMoonNight(new DateTime(2026, 7, 29, 12, 0, 0)), "moon: she knows the nights of the real full moon");

        int Stock() => data.Crops.Where(c => !c.Event && c.Gives.Length == 0).Sum(c => brain.Pantry.Stock(c.Id));
        int Owed() => brain.Owed.For("plant")?.Stock.Length ?? 0;
        var (before, all) = (0, 0);
        async Task Start(int x)
        {
            await WaitUntil(() => brain.PlantStage < 0 && _body.IdleOnGround, 30);
            _win.Position = new Vector2I(x, GroundY);
            before = Stock();
            brain.DebugMoon();
            all = Owed();
        }

        // ---- as it should go ----
        await Start(500);
        Check(moon.State == "rise" && row.InUse && row.Plants.Count >= 5 && row.Plants.Count <= spec.Plants && row.Plants.Select(p => p.Id).Distinct().Count() == row.Plants.Count, $"moon: up it comes, over a row of different crops ({row.Plants.Count})");
        Check(all == row.Plants.Sum(p => p.Count) && all >= spec.Plants && Stock() == before, $"moon: what they bear is settled ({all})");
        Check(row.Plants.All(p => p.Stage == 0) && row.MousePassthrough, "moon: at first only seeds, and no clicks");
        var foot = row.Plants.OrderBy(p => p.X).Zip(row.Plants.OrderBy(p => p.X).Skip(1)).Min(p => p.Second.X - p.First.X) / BodySprite.ArtScale;
        Check(foot >= 22, $"moon: they do not stand in each other ({foot:0})");
        await WaitUntil(() => row.Plants.Any(p => p.Stage is 1 or 2), 20);
        Check(row.Plants.Any(p => p.Stage is 1 or 2) && row.Plants.Select(p => p.Stage).Distinct().Count() > 1 && !_body.Gathering, "moon: they grow as it climbs, one after the other");
        await WaitUntil(() => brain.PlantStage == 3, 20);
        Check(moon.State == "hang" && row.Plants.All(p => p.Ripe) && !row.MousePassthrough && moon.At.Y < GroundY + BodySprite.FeetY - 250, "moon: up high, all of them ripe, and they can be clicked");
        await WaitUntil(() => _body.Gathering, 20);
        Check(_body.Gathering, "moon: off she goes to bring them in");
        await WaitUntil(() => row.Plants.Any(p => p.Stage == 4), 20);
        Check(row.Flying > 0 && Stock() - before + Owed() == all && Stock() > before, "moon: picked, it flies to her pouch and is in the larder");
        await WaitUntil(() => brain.PlantStage == 4, 60);
        Check(brain.PlantStage == 4 && Stock() == before + all && Owed() == 0 && moon.State == "set", $"moon: all of it is hers, and the moon goes down ({Stock() - before} of {all})");
        await WaitUntil(() => brain.PlantStage < 0, 20);
        Check(!moon.InUse && !row.InUse && !plot.InUse, "moon: the ground and the sky are clear again");

        // ---- the user helps; she is picked up in the middle ----
        await Start(500);
        await WaitUntil(() => _body.Gathering && row.Plants.Any(p => p.Stage == 4), 40);
        pointer = _win.Position + BodySprite.WindowSize / 2;
        Button(true);
        await Delay(0.2);
        Check(!_body.Gathering && row.Plants.Any(p => p.Ripe) && moon.InUse, "moon: picked up, and the rest waits");
        var next = row.Plants.First(p => p.Ripe);
        var had = Stock();
        row.Click(new Vector2(next.X, GroundY + BodySprite.FeetY - 12));
        Check(next.Stage == 4 && Stock() == had + next.Count, "moon: a click picks one for her");
        Button(false);
        await WaitUntil(() => _body.IdleOnGround, 20);
        if (brain.PlantStage == 3 && !_body.Gathering) brain.DebugTend();
        await WaitUntil(() => brain.PlantStage == 4, 60);
        Check(Stock() == before + all, "moon: put down she goes on, and nothing is lost");

        // ---- it does not wait for ever, the crops do ----
        await Start(500);
        await WaitUntil(() => brain.PlantStage == 3, 20);
        pointer = _win.Position + BodySprite.WindowSize / 2;
        Button(true);
        moon.Set();
        await WaitUntil(() => !moon.InUse, 20);
        Check(!moon.InUse && row.InUse && row.Plants.All(p => p.Ripe), "moon: it goes down, the crops stay");
        Button(false);
        await WaitUntil(() => _body.IdleOnGround, 20);

        // ---- hidden: all of it at once ----
        _body.Sleep();
        brain.SyncPlants();
        Check(Stock() == before + all && Owed() == 0 && !row.InUse && !moon.InUse, "moon: hidden, the harvest is hers at once");
        _body.Wake();
        await WaitUntil(() => brain.PlantStage < 0, 20);

        // ---- a full taskbar: fewer plants, each bears more ----
        await WaitUntil(() => _body.IdleOnGround, 20);
        busy = new[] { (Screen.Position.X, Screen.Position.X + 420), (Screen.Position.X + 640, Screen.End.X) };
        await Start(1200);
        Check(!row.InUse || row.Plants.Count < spec.Plants && row.Plants.All(p => p.X > Screen.Position.X + 420 && p.X < Screen.Position.X + 640) && all >= spec.Plants, $"moon: only where the taskbar is free, and the harvest is as good ({row.Plants.Count} plants, {all})");
        Check(row.InUse, "moon: it finds the free stretch");
        busy = Array.Empty<(int, int)>();
        _desk.Fullscreen.Add(_desk.GetForeground().Value);
        brain.SyncPlants();
        Check(Stock() == before + all && !row.InUse, "moon: something full-screen comes: hers at once, too");
        _desk.Fullscreen.Clear();

        _body.Pointer = realPointer;
        _body.PlantSpeed = 1;
        brain.QueueFree();
        bubble.QueueFree();
        foreach (var w in new Window[] { plot, moon, row }) w.QueueFree();
        _body.TaskbarBusy = null;
        _body.Monitors = () => _body.Screens();
        await Delay(0.2);
    }
}
