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
    // long blades: a cut that ends low stops on the ground instead of going into it, and every angle an attack asks for is there
    async Task TestLongBlades()
    {
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        var state = new ContractState { Signed = true };
        state.Choices["mischief"] = "cheeky";
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => Screen);
        AddChild(bubble);
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0 };
        AddChild(brain);
        _body.WieldSpeed = 1;

        var rig = _sprite.Wielder!;
        var missing = rig.Weapons.SelectMany(w => _body.WieldAttacks(w.Key).SelectMany(a => rig.Attacks[a]).Where(k => k.Of != null && !w.Value.Angles.ContainsKey(k.Of)).Select(k => $"{w.Key} {k.Of}")).Distinct().ToList();
        Check(missing.Count == 0, $"long blades: every weapon knows the angles its attacks ask for ({string.Join(", ", missing.Take(5))})");

        foreach (var id in new[] { "w_water_sword", "w_wave_sword" })
            Check(_body.WieldClass(id) == "one" && rig.Weapons[id].TakesShield && !brain.Finds.All.First(f => f.Id == id).Great, $"long blades: {id} is a one-handed sword, however long, and a shield goes with it");

        foreach (var (id, move) in new[] { ("w_water_sword", "slash"), ("w_water_sword", "rising_cut"), ("w_spirit_sword", "backslash"), ("w_gunblade", "slash"), ("w_wave_sword", "slash") })
        {
            _body.AbortWalk();
            await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 5);
            _win.Position = new Vector2I(900, GroundY);
            _body.StartOnGround();
            bubble.Fade();
            await Delay(0.2);
            var said = brain.DebugWield(id, move);
            await WaitUntil(() => _body.WieldSwing == move && _body.WeaponLine is { Active: true }, 15);
            var line = _body.WeaponLine!;
            var picture = BodySprite.FindPicture(id)!.GetImage();
            var (deepest, size) = (float.MinValue, picture.GetSize());
            // (its lowest drawn pixel: the outline of the picture is enough, column by column)
            var points = Enumerable.Range(0, size.X).SelectMany(x =>
            {
                var rows = Enumerable.Range(0, size.Y).Where(y => picture.GetPixel(x, y).A > 0.5f).ToList();
                return rows.Count == 0 ? Array.Empty<Vector2>() : new[] { new Vector2(x + 0.5f, rows[0] + 0.5f), new Vector2(x + 0.5f, rows[^1] + 0.5f) };
            }).ToList();
            for (var i = 0; i < 900 && _body.Wielding && _body.WieldSwing == move; i++)
            {
                if (line.Active && line.Alpha > 0.99f)
                {
                    var place = line.WeaponPlace;
                    deepest = Math.Max(deepest, points.Max(p => (place * p).Y) + line.Position.Y - _win.Position.Y - BodySprite.FeetY);
                }
                await Delay(0.01);
            }
            Check(deepest > -60f && deepest < 6f * BodySprite.ArtScale, $"long blades: {id} {move} comes down to the ground and not into it (lowest {deepest:0} px below it; {said})");
        }
        _body.AbortWalk();
        brain.QueueFree();
        bubble.QueueFree();
    }
}
