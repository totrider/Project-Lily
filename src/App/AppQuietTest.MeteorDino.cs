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
    // the real thing to look at, without a visible window: see Design/meteors.md. LILY_DINO_WHAT = "baby,l" or "baby,r" (the side of the screen she is on)
    async Task FilmDino(Brain brain, MeteorWindow rock, NestWindow nest, string dir)
    {
        var what = OS.GetEnvironment("LILY_DINO_WHAT").Split(',');
        var data = brain.MeteorData;
        (data.Warm, data.Follow, data.Cool) = (12, (14, 15), 2);
        (Engine.TimeScale, _body.PlantSpeed) = (1, 1);
        _win.Position = new Vector2I(what[1] == "l" ? Screen.Position.X + 200 : Screen.End.X - 500, GroundY);
        brain.DebugDino(what[0]);
        await WaitUntil(() => brain.MeteorPhase == "dino", 60);
        var box = new Rect2I(Math.Clamp((int)rock.Foot.X - 420, Screen.Position.X, Screen.End.X - 840), Screen.End.Y - 420, 840, 430);
        for (var n = 0; brain.MeteorPhase == "dino" && n < 4000; n++)
        {
            await ToSignal(RenderingServer.Singleton, RenderingServer.SignalName.FramePostDraw);
            if (n % 3 != 0) continue;
            var all = Image.CreateEmpty(box.Size.X, box.Size.Y, false, Image.Format.Rgba8);
            all.Fill(new Color("58606e"));
            void Lay(Window w)
            {
                if (w.Size.X < 50) return;
                var i = w.GetTexture().GetImage();
                i.Convert(Image.Format.Rgba8);
                all.BlendRect(i, new Rect2I(Vector2I.Zero, i.GetSize()), w.Position - box.Position);
            }
            Lay(rock);
            if (_body.Brooding.Length > 0) { Lay(nest); Lay(_win); } else { Lay(_win); Lay(nest); }
            all.SavePng($"{dir}/{n / 3:0000}_{brain.DinoPhase}.png");
        }
    }

    /// <summary>The dinosaur's egg: out of the stone, sat on, warmed by clicks, hatched, the shell, the baby at her heels, what it brings, goodbye; and cut short everywhere.</summary>
    async Task TestMeteorDino()
    {
        var monitor = new Rect2I(Screen.Position, Screen.Size + new Vector2I(0, 40));
        _body.Monitors = () => new[] { monitor };
        _body.TaskbarBusy = (_, _) => Array.Empty<(int, int)>();
        _body.SetWandering(false);
        var realPointer = _body.Pointer;
        _body.Pointer = () => Screen.Position + new Vector2I(5, 5);
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = new ContractState();
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0, Pace = 0.3f };
        AddChild(brain);
        var have = new Collection("user://meteordino_selftest_collection.json");
        have.Clear();
        brain.Collection = have;
        brain.Pantry = new Pantry("user://meteordino_selftest_pantry.json");
        brain.Skills = new Skills("user://meteordino_selftest_skills.json");
        brain.Drack = new Drack("user://meteordino_selftest_drack.json");
        T Window<T>(T w) where T : Lily.Platform.OverlayWindow { AddChild(w); w.Open(Screen.Position); return w; }
        var plot = Window(new PlantWindow());
        brain.StartPlants(plot, "");
        _body.PlantOnWander = null;
        var rock = Window(new MeteorWindow());
        var sky = Window(new MeteorSky());
        brain.UseMeteors(rock, sky, "");
        Check(brain.DebugMeteor("dino").StartsWith("that kind cannot"), "dino: none without its window");
        var nest = Window(new NestWindow());
        brain.UseNest(nest);
        _body.PlantSpeed = 4f;

        // ---- the data ----
        var data = brain.MeteorData;
        var kind = data.Kinds.First(k => k.Id == "dino");
        var art = DinoArt.Load();
        Check(kind.Babies.Length == 6 && kind.Babies.All(b => nest.Has(b.Id) && b.Weight > 0) && art.Babies.Count == 6, "dino: six babies, with all their pictures");
        Check(new[] { "walk", "run", "idle", "blink", "air", "squash", "rise", "peek" }.All(art.Frames.ContainsKey) && !_sprite.HasAnimation("meteor_babyrex"), "dino: every move is there, and none is a frame of her");
        Check(kind.Babies.All(b => brain.Finds.ById("dino_shell_" + b.Id) is { Gift: true } f && BodySprite.HasFindPicture(f.Id)), "dino: each has a shell to keep, found nowhere else");
        Check(kind.Gifts.All(g => brain.Finds.Pick(() => 0.5f, category: g) != null), "dino: and there are things to bring");
        foreach (var moment in new[] { "land_dino", "back_dino", "nest", "sit", "warm", "stir", "hatch", "follow", "fetch", "gift", "caught_dino", "pet", "bye" })
            Check(data.Lines.GetValueOrDefault(moment) is { Length: >= 2 }, $"dino: lines for {moment}");
        foreach (var moment in new[] { "nest", "sit", "stir", "hatch", "gift", "bye" }) Check(brain.DebugFace("meteor_" + moment) is { Length: > 0 }, $"dino: a face for {moment}");
        _body.ShowFace(null);
        if (OS.GetEnvironment("LILY_DINO_SHOTS") is { Length: > 0 } shots)
        {
            await FilmDino(brain, rock, nest, shots);
            foreach (var w in new Node[] { brain, plot, rock, sky, nest, bubble }) w.QueueFree();
            return;
        }
        data.Follow = (24, 25);                                            // (in the test's own time: 6 s)

        var px = BodySprite.ArtScale;
        bool Owes() => brain.Owed.For("meteor") != null;
        int Shells() => kind.Babies.Sum(b => have.Count("dino_shell_" + b.Id));
        int Gifts() => brain.Finds.All.Where(f => !f.Id.StartsWith("dino_shell_")).Sum(f => have.Count(f.Id));
        async Task Come(int x, string baby)
        {
            _body.LetGo();
            await WaitUntil(() => _body.IdleOnGround && !_body.Planting && brain.MeteorPhase == "", 40);
            brain.Drack.Empty();
            have.Clear();
            _win.Position = new Vector2I(x, GroundY);
            var said = brain.DebugDino(baby);
            Check(said.StartsWith("look up"), $"dino: it comes ({said})");
        }
        async Task Break()                                                 // the user cracks it
        {
            await WaitUntil(() => brain.MeteorPhase is "cool" or "dino", 40);
            for (var i = 0; i < kind.Strikes && brain.MeteorPhase == "cool"; i++) rock.Click(rock.Foot - new Vector2(0, 20 * px));
            Check(brain.MeteorPhase == "dino" && nest is { InUse: true, Stage: 0 } && rock.State == "bare", "dino: the stone falls to pieces, and there stands an egg");
        }

        // ---- all of it, on either side ----
        foreach (var (x, baby) in new[] { (Screen.End.X - 420, "rex"), (Screen.Position.X + 60, "threehorn") })
        {
            await Come(x, baby);
            await WaitUntil(() => brain.MeteorPhase == "dino", 60);
            Check(brain.Dino == baby && brain.DinoPhase == "egg" && brain.Drack.Purse >= kind.Pays.Least && brain.Drack.Purse <= kind.Pays.Most, $"dino: she cracks it open, and it has paid ({brain.Drack.Purse})");
            await WaitUntil(() => _body.Brooding == "sit", 40);
            Check(brain.DinoPhase == "sit" && _sprite.Current == "sitB" && Math.Abs(_body.CentreX - nest.Foot.X) < 4 && Math.Abs(GroundY - _win.Position.Y - 35 * px) < 8, "dino: she sits on it");
            Check(!_body.InScene && _body.Planting && !_body.IdleOnGround, "dino: and does nothing else, but can be picked up");
            var was = brain.DinoWarmth;
            await WaitUntil(() => brain.DinoWarmth > was + 3, 20);
            was = brain.DinoWarmth;
            nest.Click(nest.Foot - new Vector2(0, 10 * px));
            Check(brain.DinoWarmth >= was + data.WarmClick, "dino: it grows warmer, and a click helps");
            await WaitUntil(() => nest.Stage == 1, 40);
            Check(brain.DinoPhase == "sit" && brain.LastFaceMoment.StartsWith("meteor_stir:"), "dino: it cracks under her");
            await WaitUntil(() => brain.DinoPhase == "hatch", 40);
            await WaitUntil(() => nest.BabyThere, 20);
            var side = _body.CentreX < nest.Foot.X ? -1 : 1;
            Check(_body.Brooding == "watch" && _win.Position.Y == GroundY && Math.Abs((_body.CentreX - nest.Foot.X) * side - 72 * px) < 6 && _body.FacingRight == side < 0, "dino: she stands before it and watches it hatch");
            Check(nest.ShellThere && nest.Pose is "rise" or "peek" && nest.BabyRight == side > 0, "dino: it looks out over the rim, at her");
            await WaitUntil(() => brain.DinoPhase == "shell", 20);
            Check(_body.Brooding == "" && _sprite.Lean == 0 && (nest.BabyX - nest.Foot.X) * side > 20 * px, "dino: out it hops, on her side");
            await WaitUntil(() => _body.Catching == "show", 30);
            Check(_body.Catching == "show" && !nest.ShellThere, "dino: she holds the shell up");
            await WaitUntil(() => brain.DinoPhase == "follow" && _body.IdleOnGround, 30);
            Check(have.Count("dino_shell_" + baby) == 1 && Owes() && !_body.Planting, "dino: the shell is hers, and she is free again");
            // wherever she goes
            var far = Screen.GetCenter().X;
            _win.Position = new Vector2I(far - _win.Size.X / 2, GroundY);
            await WaitUntil(() => nest.Pose is "walk" or "run", 10);
            Check(nest.Pose is "walk" or "run", "dino: she is off, and so is it");
            await WaitUntil(() => Math.Abs(nest.BabyX - _body.CentreX) < 60 * px && nest.Pose is not ("walk" or "run"), 30);
            Check(Math.Abs(nest.BabyX - _body.CentreX) is var gap && gap > 25 * px && gap < 60 * px && nest.BabyRight == nest.BabyX < _body.CentreX, $"dino: it comes to her side and looks at her ({gap / px:0})");
            nest.Click(nest.BabyBox!.Value.GetCenter());
            await WaitUntil(() => nest.Pose == "air", 5);
            Check(nest.Pose == "air" && !nest.MousePassthrough, "dino: patted, it hops");
            await WaitUntil(() => brain.DinoPhase == "fetch", 30);
            await WaitUntil(() => nest.State == "gone", 30);
            Check(!nest.BabyThere && Gifts() == 0, "dino: off it runs");
            await WaitUntil(() => nest.State == "back", 20);
            Check(nest.Item != null && nest.BabyThere, "dino: and comes back with something");
            await WaitUntil(() => _body.Catching == "show", 40);
            Check(_body.Catching == "show" && nest.Item == null && !nest.Tossing, "dino: she shows what it brought");
            await WaitUntil(() => brain.DinoPhase == "bye", 20);
            Check(Gifts() == 1 && Shells() == 1, "dino: it is hers");
            await WaitUntil(() => nest.State == "bye", 30);
            await WaitUntil(() => brain.MeteorPhase == "", 40);
            Check(!nest.InUse && !Owes() && brain.DinoPhase == "" && !rock.InUse, "dino: and it is gone, with nothing left behind");
        }

        // ---- picked up while she sits on it, and hatched with nobody there ----
        await Come(Screen.End.X - 420, "flyer");
        await Break();
        await WaitUntil(() => _body.Brooding == "sit" && brain.DinoWarmth > 4, 60);
        var warmth = brain.DinoWarmth;
        Check(_body.Grab() && _body.Brooding == "" && brain.DinoPhase == "egg" && brain.DinoWarmth >= warmth, "dino: picked up off it, the egg waits and stays warm");
        await Task.Yield();
        nest.Click(nest.Foot - new Vector2(0, 90 * px));
        Check(brain.DinoWarmth < warmth + data.WarmClick, "dino: a click beside it is none");
        for (var i = 0; i < 40 && brain.DinoPhase == "egg"; i++) nest.Click(nest.Foot - new Vector2(0, 15 * px));
        Check(brain.DinoPhase == "hatch", "dino: enough clicks hatch it by themselves");
        await WaitUntil(() => brain.DinoPhase == "shell", 20);
        Check(nest.ShellThere && nest.State == "follow" && Owes(), "dino: out it comes without her");
        _body.LetGo();
        await WaitUntil(() => _body.IdleOnGround && !_body.Planting, 30);
        if (brain.DinoPhase == "shell") brain.DebugDinoNext();
        Check(have.Count("dino_shell_flyer") == 1, "dino: the shell is hers");
        await WaitUntil(() => _body.Catching.Length == 0 && _body.IdleOnGround && !_body.Planting, 20);
        brain.DebugDinoNext();
        await WaitUntil(() => nest.State == "back", 30);
        nest.Click(nest.BabyBox!.Value.GetCenter());
        Check(Gifts() == 1 && nest.Item == null && brain.DinoPhase == "bye", "dino: or the user takes what it brings");
        await WaitUntil(() => brain.MeteorPhase == "", 60);
        Check(!nest.InUse && !Owes(), "dino: goodbye all the same");

        // ---- grabbed just as the shell is in the air: it lies there again ----
        await Come(Screen.End.X - 420, "plated");
        await Break();
        _body.Grab();
        brain.DebugDinoNext();
        await WaitUntil(() => brain.DinoPhase == "shell", 20);
        _body.LetGo();
        await WaitUntil(() => _body.IdleOnGround || nest.Tossing, 20);
        if (!nest.Tossing) _body.MeteorOnWander!();
        await WaitUntil(() => nest.Tossing, 20);
        Check(nest.Tossing && !nest.ShellThere, "dino: the shell is on its way to her");
        Check(_body.Grab() && !nest.Tossing && nest.ShellThere && Shells() == 0, "dino: she is picked up, and it lies there again");
        // ---- another monitor: after her ----
        _body.LetGo();
        await WaitUntil(() => _body.IdleOnGround || _body.Meteoring.Length > 0, 20);
        brain.DebugDinoNext();
        await WaitUntil(() => _body.IdleOnGround && !_body.Planting, 20);
        var (usable, screens) = (_body.UsableRect, _body.Screens);
        var next = new Rect2I(Screen.End.X, Screen.Position.Y, Screen.Size.X, Screen.Size.Y);
        (_body.UsableRect, _body.Screens) = (() => next, () => new[] { Screen, next });
        _win.Position = new Vector2I(next.Position.X + 300, GroundY);
        await WaitUntil(() => nest.ScreenArea == next && nest.State == "follow" && nest.Pose is "idle" or "blink", 40);
        Check(nest.ScreenArea == next && Math.Abs(nest.BabyX - _body.CentreX) < 60 * px, "dino: she is on the other monitor, and there it is");
        (_body.UsableRect, _body.Screens) = (usable, screens);
        _win.Position = new Vector2I(Screen.GetCenter().X, GroundY);

        // ---- hidden in the middle of it: all hers at once ----
        _body.Sleep();
        brain.SyncMeteor();
        Check(!Owes() && Shells() == 1 && Gifts() == 1 && !nest.InUse && brain.MeteorPhase == "" && brain.DinoPhase == "", "dino: hidden, everything is hers at once");
        _body.Wake();
        await Come(Screen.End.X - 420, "raptor");
        await Break();
        await WaitUntil(() => _body.Brooding == "sit", 60);
        brain.SetMeteorsOn(false);
        Check(!nest.InUse && _body.Brooding == "" && !_body.Planting && _win.Position.Y == GroundY && Shells() == 1 && Gifts() == 1, "dino: switched off while she sits on it: she stands on the ground, and it is all hers");
        brain.SetMeteorsOn(true);

        // ---- which ones ----
        await WaitUntil(() => _body.IdleOnGround, 20);
        var seen = Enumerable.Range(0, 60).Select(_ =>
        {
            var said = brain.DebugMeteor("dino");
            var shell = brain.Owed.For("meteor")?.Finds.LastOrDefault() ?? said;
            brain.SetMeteorsOn(false);
            brain.SetMeteorsOn(true);
            return shell;
        }).GroupBy(s => s).ToDictionary(g => g.Key, g => g.Count());
        Check(seen.Count(s => s.Key.StartsWith("dino_shell_")) >= 5 && seen.Keys.All(k => k.StartsWith("dino_shell_")), $"dino: they all turn up ({string.Join(", ", seen.Select(s => $"{s.Value} {s.Key}"))})");

        brain.QueueFree();
        foreach (var w in new Node[] { plot, rock, sky, nest, bubble }) w.QueueFree();
        have.Clear();
        _body.PlantSpeed = 1f;
        _body.Pointer = realPointer;
        _body.TaskbarBusy = null;
        _body.Monitors = () => _body.Screens();
    }
}
