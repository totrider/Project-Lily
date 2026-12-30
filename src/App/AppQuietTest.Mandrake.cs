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
    /// <summary>The mandrake: pulled out, over her head, screaming (a scene), asleep, her root; dizzy or in earmuffs; cut short before and after it is out.</summary>
    async Task TestMandrake()
    {
        var monitor = new Rect2I(Screen.Position, Screen.Size + new Vector2I(0, 40));
        _body.Monitors = () => new[] { monitor };
        _body.TaskbarBusy = (_, _) => Array.Empty<(int, int)>();
        _body.SetWandering(false);
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://mandrake_selftest_contract.json");
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0 };
        AddChild(brain);
        var have = new Collection("user://mandrake_selftest_collection.json");
        have.Clear();
        brain.Collection = have;
        brain.Pantry = new Pantry("user://mandrake_selftest_pantry.json");
        brain.Skills = new Skills("user://mandrake_selftest_skills.json");
        brain.Drack = new Drack("user://mandrake_selftest_drack.json");
        brain.Drack.Empty();
        var plot = new PlantWindow();
        AddChild(plot);
        plot.Open(Screen.Position);
        brain.StartPlants(plot, "");
        _body.PlantOnWander = null;
        _body.PlantSpeed = 3f;

        var crop = brain.PlantData.Crops.First(c => c.Id == "mandrake");
        var root = brain.Finds.ById("mandrake_root");
        Check(crop is { Event: true, Chance: > 0, Pull: not null } && BodyController.HasMandrake && Enumerable.Range(0, 5).All(i => BodySprite.Part($"plant_mandrake_{i:00}.png") != null)
            && root is { Gift: true, Say.Length: > 0 } && BodySprite.FindPicture("mandrake_root") != null && crop.Pull!.Muffs.All(m => BodySprite.HasOutfit("head=" + m)),
            "mandrake: its pictures, the root as a find, and earmuffs that exist");
        Check(!Enumerable.Range(0, 1500).Any(_ => brain.Finds.Pick(GD.Randf, category: "keepsake", luck: 8)?.Id == "mandrake_root"), "mandrake: the root is never dug up");
        Check(brain.PlantData.Crops.Where(c => c.Event).Sum(c => c.Chance) <= 0.13, "mandrake: event plants are still about one patch in eight");

        int Roots() => have.Count("mandrake_root");
        bool Owes() => brain.Owed.For("plant") != null;
        async Task<bool> Start(bool? muffled)
        {
            await WaitUntil(() => brain.PlantStage < 0 && _body.IdleOnGround && !_body.InScene, 30);
            _win.Position = new Vector2I(300, GroundY);
            brain.DebugMandrake(muffled);
            await WaitUntil(() => _body.Planting && brain.PlantStage == 3, 5);
            return Owes() && Roots() >= 0;
        }

        // ---- with bare ears ----
        var promised = await Start(false);
        await WaitUntil(() => _body.HoldingRoot, 40);
        Check(promised && _body.HoldingRoot && _body.InScene && brain.PlantStage == 4 && Roots() == 0, $"mandrake: she pulls it out, and with it in her hands it is a scene ({promised}, {_body.HoldingRoot}, {_body.InScene}, stage {brain.PlantStage}, {_sprite.Current}, planting {_body.Planting}, {_body.State})");
        await WaitUntil(() => plot.Show.Cry >= 0, 10);
        _sprite.TryGetHold("present", out var hands);
        var feet = plot.Show.CropAt.Y + (plot.Show.Crop!.GetHeight() / 2f - 6) * BodySprite.ArtScale;
        Check(plot.Show.Cry >= 0 && _sprite.Current.StartsWith("present") && Math.Abs(feet - (_win.Position.Y + hands.Y)) < 16 && Math.Abs(plot.Show.CropAt.X - _win.Position.X - hands.X) < 8,
            $"mandrake: it screams, its feet in her raised hands ({_sprite.Current}, {feet - _win.Position.Y - hands.Y:0})");
        Check(brain.LastFaceMoment.StartsWith("mandrake_scream"), $"mandrake: and she makes a face about it ({brain.LastFaceMoment})");
        Check(_body.ShownThing() is { } shown && shown.End.Y <= _win.Position.Y + hands.Y + 20, "mandrake: her speech bubble keeps off it");
        Check(!_body.Grab() && _body.HoldingRoot, "mandrake: she cannot be picked up with it");
        _body.LetGo();
        Check(_sprite.FaceName is "flinch" or "scream", $"mandrake: a pained face as long as it screams ({_sprite.FaceName})");
        await WaitUntil(() => plot.Show.Cry < 0 && _sprite.FaceName is not ("flinch" or "scream"), 20);
        Check(plot.Show.Crop != null && Roots() == 0 && _sprite.FaceName is not ("flinch" or "scream"), $"mandrake: it goes quiet and her face is her own again, before the root is put away ({_sprite.FaceName})");
        await WaitUntil(() => Roots() == 1, 30);
        Check(Roots() == 1 && !Owes() && brain.Drack.Purse >= crop.Pull!.Pays.Least && plot.Show.Cry < 0, "mandrake: it screams itself to sleep, and the root is hers");
        await WaitUntil(() => _body.Reeling, 20);
        Check(_body.Reeling && !_body.InScene && brain.LastFaceMoment.StartsWith("mandrake_dizzy") && brain.LastPull == "dizzy", "mandrake: she is dizzy from it, and can be picked up again");
        await WaitUntil(() => _body.IdleOnGround, 20);
        Check(!_body.Reeling && _body.IdleOnGround && _sprite.Current == "idle", "mandrake: then she stands straight again");
        await WaitUntil(() => brain.PlantStage < 0, 20);
        Check(brain.PlantStage < 0 && !plot.InUse, "mandrake: and the hole is gone");

        // ---- in earmuffs: really worn ----
        _body.Wear("head=earmuffs", false);
        Check(_body.Wears("earmuffs") && !_body.Wears("witch_hat"), "mandrake: it is known what she wears");
        await Start(null);
        var reeled = false;
        await WaitUntil(() => { reeled |= _body.Reeling; return Roots() == 2 && !_body.Planting; }, 60);
        Check(Roots() == 2 && !reeled && brain.LastPull == "muffled" && _body.IdleOnGround, $"mandrake: in earmuffs she is not dizzy at all ({brain.LastPull})");
        _body.Wear("", false);

        // ---- picked up before it is out, hidden while it screams, picked up dizzy ----
        await Start(false);
        await WaitUntil(() => _sprite.Current.StartsWith("swingbody"), 30);
        Check(_body.Grab() && brain.PlantStage == 3 && Owes() && plot.Show.PlantSquash == Vector2.One, "mandrake: picked up before it is out, it stays in the ground");
        _body.LetGo();
        await WaitUntil(() => _body.IdleOnGround, 20);
        brain.DebugTend();
        await WaitUntil(() => plot.Show.Cry >= 0, 40);
        _body.Sleep();
        Check(Roots() == 3 && !Owes() && !_body.InScene && !_body.HoldingRoot && _body.ShownThing() == null && plot.Show.Crop == null, "mandrake: hidden while it screams, the root is hers all the same");
        _body.Wake();
        await Start(false);
        await WaitUntil(() => _body.Reeling, 60);
        Check(_body.Grab() && !_body.Reeling && Roots() == 4, "mandrake: picked up while she sways, she stops swaying");
        _body.LetGo();
        await WaitUntil(() => _body.IdleOnGround && brain.PlantStage < 0, 30);
        Check(_body.IdleOnGround && brain.PlantStage < 0, "mandrake: and all is as before");

        brain.QueueFree();
        plot.QueueFree();
        bubble.QueueFree();
        have.Clear();
        _body.PlantSpeed = 1f;
        _body.TaskbarBusy = null;
        _body.Monitors = () => _body.Screens();
    }
}
