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
    /// <summary>For looking at it (LILY_JUNK_SHOTS = a folder, LILY_JUNK_WHAT = a piece and l or r; needs real graphics): every third picture of one going on the ground, her window over the junk's.</summary>
    async Task FilmJunk(Brain brain, MeteorWindow rock, MeteorSky sky, string dir)
    {
        var what = OS.GetEnvironment("LILY_JUNK_WHAT").Split(',');
        brain.MeteorData.Cool = 2;
        (Engine.TimeScale, _body.PlantSpeed) = (1, 1);
        _win.Position = new Vector2I(what[1] == "l" ? Screen.Position.X + 200 : Screen.End.X - 500, GroundY);
        brain.DebugJunk(what[0]);
        var box = new Rect2I(Math.Clamp((int)rock.Foot.X - 420, Screen.Position.X, Screen.End.X - 840), Screen.End.Y - 420, 840, 430);
        for (var n = 0; brain.MeteorPhase != "" && n < 1500; n++)
        {
            await ToSignal(RenderingServer.Singleton, RenderingServer.SignalName.FramePostDraw);
            if (n % 3 != 0 || sky.State == "sign") continue;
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
            Lay(sky);
            Lay(_win);
            all.SavePng($"{dir}/{n / 3:0000}_{brain.MeteorPhase}{_body.Brooding}{_body.Peering}.png");
        }
    }

    /// <summary>Space junk: eight pieces, knocked apart by her or by clicks; the car she has to sit on, the slab that goes; cut short at every point.</summary>
    async Task TestMeteorJunk()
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
        var have = new Collection("user://meteorjunk_selftest_collection.json");
        have.Clear();
        brain.Collection = have;
        brain.Pantry = new Pantry("user://meteorjunk_selftest_pantry.json");
        brain.Skills = new Skills("user://meteorjunk_selftest_skills.json");
        brain.Drack = new Drack("user://meteorjunk_selftest_drack.json");
        T Window<T>(T w) where T : Lily.Platform.OverlayWindow { AddChild(w); w.Open(Screen.Position); return w; }
        var plot = Window(new PlantWindow());
        brain.StartPlants(plot, "");
        _body.PlantOnWander = null;
        var rock = Window(new MeteorWindow());
        var sky = Window(new MeteorSky());
        brain.UseMeteors(rock, sky, "");
        _body.PlantSpeed = 4f;

        // ---- the data ----
        var data = brain.MeteorData;
        var kind = data.Kinds.First(k => k.Id == "junk");
        var art = JunkArt.Load();
        var px = BodySprite.ArtScale;
        Check(kind.Pieces.Length == 8 && kind.Pieces.All(p => p.Weight > 0 && MeteorWindow.HasJunk(p.Id) && BodySprite.Part($"meteor_junkfall{p.Id}_00.png") != null), "junk: eight pieces, with all their pictures");
        Check(kind.Pieces.All(p => p.Keep.Length + p.Also.Length > 0 && p.Keep.All(id => brain.Finds.ById(id) != null && BodySprite.HasFindPicture(id)) && p.Also.All(c => brain.Finds.Pick(() => 0.5f, category: c) != null)), "junk: something in every one");
        Check(new[] { "gold_record", "lost_glove", "plush_cosmonaut" }.All(id => brain.Finds.ById(id) is { Gift: true } && kind.Pieces.Any(p => p.Keep.Contains(id))), "junk: three things that come in no other way");
        Check(art.Pieces.Values.All(p => p.Parts.Length == p.Blows && p.Parts.All(q => q == null || q.Rest.Length == JunkArt.Turns)) && art.Pieces["slab"].Blows == 0, "junk: a part for every blow");
        Check(!_sprite.HasAnimation("meteor_junkcar"), "junk: and none of it is a frame of her");
        foreach (var moment in new[] { "see_junk", "land_junk", "hot_slab", "crack_junk", "back_junk", "click_junk", "click_slab", "find_car", "drive", "find_slab", "stare", "hum", "away", "gone", "done_junk" })
            Check(data.Lines.GetValueOrDefault(moment) is { Length: >= 1 }, $"junk: lines for {moment}");

        var shots = OS.GetEnvironment("LILY_JUNK_SHOTS");
        if (shots.Length > 0)
        {
            await FilmJunk(brain, rock, sky, shots);
            foreach (var w in new Node[] { brain, plot, rock, sky, bubble }) w.QueueFree();
            return;
        }

        bool Owes() => brain.Owed.For("meteor") != null;
        int All() => brain.Finds.All.Sum(f => have.Count(f.Id));
        async Task Come(string piece, int? x = null)
        {
            _body.LetGo();
            await WaitUntil(() => _body.IdleOnGround && !_body.Planting && brain.MeteorPhase == "", 40);
            brain.Drack.Empty();
            have.Clear();
            _win.Position = new Vector2I(x ?? Screen.GetCenter().X - 100, GroundY);
            var said = brain.DebugJunk(piece);
            Check(said.StartsWith("look up") && brain.Junk == piece && sky.Junk == piece && rock.Junk == piece, $"junk: it comes ({said})");
        }
        Vector2 Middle() => rock.Foot - new Vector2(0, 14 * px);
        async Task TakeAll()
        {
            await WaitUntil(() => rock.Lying.Count > 0 && rock.Lying.All(l => l.Lies), 10);
            foreach (var loot in rock.Lying.ToList()) rock.Click(rock.Place(loot));
        }

        // ---- she takes it apart, from either side ----
        foreach (var (piece, x) in new[] { ("satellite", Screen.End.X - 420), ("capsule", Screen.Position.X + 60) })
        {
            await Come(piece, x);
            var keep = kind.Pieces.First(p => p.Id == piece).Keep[0];
            var owed = brain.Owed.For("meteor")!;
            Check(owed.Finds.Contains(keep) && owed.Finds.Length == 2 && owed.Copper >= kind.Pays.Least && owed.Copper <= kind.Pays.Most, $"junk: what is in the {piece} is settled");
            await WaitUntil(() => _body.Chopping, 60);
            var side = _body.CentreX < rock.Foot.X ? -1 : 1;
            await WaitUntil(() => rock.LooseParts > 0, 40);
            Check(rock.Stage is > 0 and < 4 && rock.Fling == -side && brain.Drack.Purse > 0, $"junk: off comes a piece of the {piece}, away from her, and it pays");
            await WaitUntil(() => brain.MeteorPhase == "open", 60);
            Check(rock.Stage == 4 && rock.Lying.Count == 2, $"junk: the {piece} is open");
            Check(rock.Lying.All(l => Math.Abs(l.X - rock.Foot.X) >= 50 * px), "junk: what was in it lies beside it");
            await WaitUntil(() => _body.Catching == "show", 40);
            Check(_body.Catching == "show", "junk: she holds it up");
            await WaitUntil(() => !Owes(), 60);
            Check(have.Count(keep) == 1 && All() == 2 && brain.Drack.Purse >= owed.Copper, $"junk: all of it hers ({brain.Drack.Purse} of {owed.Copper})");
            await WaitUntil(() => brain.MeteorPhase == "" && !rock.InUse, 30);
            Check(!rock.InUse && brain.Junk == "" && rock.LooseParts == 0, "junk: and the ground is clear");
        }

        // ---- the user takes them apart, she is in the air ----
        foreach (var piece in new[] { "engine", "toolbox", "helmet", "beeper" })
        {
            await Come(piece);
            _body.Grab();
            await WaitUntil(() => brain.MeteorPhase == "cool", 40);
            if (piece == "beeper")
            {
                await WaitUntil(() => rock.Beeping, 10);
                Check(rock.Beeping, "junk: the first of them still beeps");
            }
            var blows = art.Pieces[piece].Blows;
            for (var i = 0; i < blows - 1; i++) rock.Click(Middle());
            Check(brain.MeteorPhase == "cool" && rock.LooseParts == blows - 1, $"junk: clicked, the {piece} comes apart");
            rock.Click(Middle());
            Check(brain.MeteorPhase == "open", $"junk: {blows} blows for the {piece}");
            await WaitUntil(() => rock.LooseParts == 0, 20);
            Check(rock.LooseParts == 0 && !rock.Beeping, "junk: what came off does not lie about for ever");
            await TakeAll();
            Check(!Owes() && All() == 2, $"junk: and what was in the {piece} is hers");
        }
        // one she has already seldom comes twice; there is something else then
        have.Add("lost_glove");
        var seconds = 0;
        for (var i = 0; i < 40; i++)
        {
            _body.LetGo();
            await WaitUntil(() => _body.IdleOnGround && !_body.Planting && brain.MeteorPhase == "", 40);
            have.Clear();
            have.Add("lost_glove");
            brain.DebugJunk("toolbox");
            if (brain.Owed.For("meteor") is { } p && p.Finds.Length == 2 && p.Finds.Contains("lost_glove")) seconds++;
            brain.SetMeteorsOn(false);
            brain.SetMeteorsOn(true);
        }
        Check(seconds is > 0 and < 25, $"junk: a second glove only now and then ({seconds} of 40)");

        // ---- the car: she has to sit on it first; picked up from it, she comes back and gets to work ----
        foreach (var (x, off) in new[] { (Screen.End.X - 420, 22), (Screen.Position.X + 60, -19) })
        {
            await Come("car", x);
            await WaitUntil(() => _body.Brooding == "sit", 80);
            var side = _body.CentreX < rock.Foot.X ? -1 : 1;
            Check(_sprite.Current == "sitB" && !_body.InScene && Math.Abs(Math.Abs(_body.CentreX - rock.Foot.X) - Math.Abs(off) * px) < 8 && GroundY - _win.Position.Y > 18 * px, "junk: a car! she sits on it");
            rock.Click(Middle());
            Check(rock.Stage == 0 && rock.LooseParts == 0, "junk: not while she is on it");
            if (side > 0)
            {
                _body.Grab();
                Check(_body.Brooding == "" && brain.MeteorPhase == "cool", "junk: picked up off the car, it waits");
                _body.LetGo();
                await WaitUntil(() => _body.IdleOnGround, 20);
                Check(_body.MeteorOnWander!(), "junk: she comes back to it");
            }
            await WaitUntil(() => _body.Chopping, 40);
            Check(_body.Chopping && _win.Position.Y == GroundY, "junk: that was fun; now for the pickaxe");
            await WaitUntil(() => !Owes(), 80);
            Check(brain.Finds.All.Any(f => f.Sides > 0 && have.Count(f.Id) == 1) && All() == 2, "junk: the dice from its mirror are hers");
        }

        // ---- the slab: she only looks, and then it is gone ----
        await Come("slab");
        await WaitUntil(() => brain.MeteorPhase == "staring", 60);
        Check(_body.Peering == "scene" && !_body.InScene && rock.Stage == 0, "junk: she stands before the slab and stares");
        await WaitUntil(() => rock.Humming > 0.8f, 20);
        Check(rock.Humming > 0.8f && _sprite.Lean != 0, "junk: it hums, she leans in");
        _body.Grab();
        Check(brain.MeteorPhase == "cool" && _body.Peering == "" && !rock.Vanished && Owes(), "junk: picked up, the slab waits");
        _body.LetGo();
        await WaitUntil(() => _body.IdleOnGround, 20);
        Check(_body.MeteorOnWander!(), "junk: and she goes back to stare at it");
        await WaitUntil(() => rock.Vanished, 40);
        Check(rock.Vanished && _body.Peering == "scene" && brain.MeteorPhase == "staring", "junk: she looks away, and it is gone");
        await WaitUntil(() => brain.MeteorPhase == "open", 20);
        Check(rock.Lying.Count == 2 && brain.Drack.Purse >= kind.Pays.Least && _body.Peering == "", "junk: it has left something");
        await WaitUntil(() => !Owes(), 60);
        Check(All() == 2, "junk: which is hers");
        await Come("slab");
        _body.Grab();
        await WaitUntil(() => brain.MeteorPhase == "cool", 40);
        for (var i = 0; i < data.Knocks; i++) rock.Click(Middle());
        await WaitUntil(() => brain.MeteorPhase == "open", 20);
        await TakeAll();
        Check(rock.Vanished && !Owes() && All() == 2, "junk: clicked often enough it goes without her");

        // ---- hidden in the middle of each ----
        foreach (var (piece, when) in new (string, Func<bool>)[] { ("car", () => _body.Brooding == "sit"), ("slab", () => brain.MeteorPhase == "staring"), ("satellite", () => rock.LooseParts > 0) })
        {
            await Come(piece);
            await WaitUntil(when, 80);
            _body.Sleep();
            brain.SyncMeteor();
            Check(!Owes() && All() == 2 && brain.Drack.Purse >= kind.Pays.Least && brain.MeteorPhase == "" && !rock.InUse && _body.Brooding == "" && _body.Peering == "", $"junk: hidden with the {piece} there, all of it is hers");
            _body.Wake();
            await WaitUntil(() => _body.IdleOnGround && _win.Position.Y == GroundY, 20);
            Check(_sprite.Lean == 0 && !_body.Planting, "junk: and she is free");
        }

        _body.Pointer = realPointer;
        foreach (var w in new Node[] { brain, plot, rock, sky, bubble }) w.QueueFree();
        have.Clear();
        _body.PlantSpeed = 1f;
        _body.TaskbarBusy = null;
        _body.Monitors = () => _body.Screens();
    }
}
