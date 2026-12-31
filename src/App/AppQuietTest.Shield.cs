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
    // the basic wands, staffs and shields: how they are held, what they cast, and what a shield does to the pointer
    async Task TestShield()
    {
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        var state = new ContractState { Signed = true };
        state.Choices["mischief"] = "cheeky";
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => Screen);
        AddChild(bubble);
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0 };
        AddChild(brain);
        var finds = brain.Finds;
        _body.WieldSpeed = 2;
        _body.EnsureDarts();

        var materials = new[] { "wood", "bronze", "steel", "gold", "gem" };
        var wands = materials.Select(m => $"w_{m}_wand").ToArray();
        var staffs = materials.Select(m => $"w_{m}_staff").ToArray();
        var shields = materials.Select(m => $"w_{m}_shield").ToArray();
        Check(wands.Concat(staffs).Concat(shields).All(id => finds.ById(id) is { Made: true, Spar.Length: > 0, SparAfter.Length: > 0 } f && f.Starter == id.StartsWith("w_wood") && BodySprite.FindPicture(id) != null),
            "five wands, five staffs and five shields are weapons with a picture and lines of their own, the wooden ones hers from the start");
        Check(wands.All(id => _body.WieldClass(id) == "cast" && _body.WieldStance(id) == "wand_ready" && _body.WieldAttacks(id).SequenceEqual(new[] { "wand_flick", "wand_swish", "wand_patter" })
                && _body.TakesShield(id) && DartWindow.Spells.ContainsKey(id))
            && staffs.All(id => _body.WieldClass(id) == "cast" && _body.WieldStance(id) == "cast_ready" && !_body.TakesShield(id) && DartWindow.Spells.ContainsKey(id)),
            "a wand is flicked with one hand and leaves the other for a shield; a staff is used as the other staffs are");
        Check(shields.All(id => _body.IsShield(id) && _body.WieldClass(id) == null) && _body.TakesShield("w_steel_sword") && _body.TakesShield("w_key_gold")
            && !_body.TakesShield("w_steel_longsword") && !_body.TakesShield("w_steel_spear") && !_body.TakesShield("w_slab_sword") && !_body.TakesShield("w_angel_blades"),
            "a shield is no weapon by itself: it goes beside a one-handed weapon, not a two-handed or a paired one");

        // the themed sets: every type is there, held as the basic ones of that type are, and the shields are hers to carry
        var types = new[] { "dagger", "sword", "longsword", "greatsword", "axe", "mace", "hammer", "spear", "wand", "staff" };
        foreach (var set in new[] { "norse", "roman", "japanese", "egyptian", "dwarven", "elven", "scifi" })
        {
            var wrong = types.Where(t => finds.ById($"w_{set}_{t}") is not { Made: true, Recipe.Count: > 0, Say.Length: > 0, Spar.Length: > 0, SparAfter.Length: > 0 }
                || BodySprite.FindPicture($"w_{set}_{t}") == null || _body.WieldStance($"w_{set}_{t}") != _body.WieldStance($"w_steel_{t}")
                || !_body.WieldAttacks($"w_{set}_{t}").SequenceEqual(_body.WieldAttacks($"w_steel_{t}"))).ToList();
            var own = finds.All.Count(f => f.Id.StartsWith($"w_{set}_"));
            Check(wrong.Count == 0 && own == (set == "japanese" ? 14 : 13) && _body.IsShield($"w_{set}_shield") && BodySprite.FindPicture($"w_{set}_shield") != null, $"the {set} set is whole ({own} weapons; wrong: {string.Join(", ", wrong)})");
        }
        Check(new[] { "w_norse_spear", "w_norse_staff", "w_roman_longsword", "w_roman_greatsword",
            "w_japanese_wand", "w_japanese_spear", "w_japanese_staff", "w_japanese_greatsword", "w_japanese_sickle",
            "w_egyptian_spear", "w_egyptian_staff", "w_egyptian_flail",
            "w_dwarven_longsword", "w_dwarven_staff", "w_dwarven_flail",
            "w_elven_spear", "w_elven_staff", "w_elven_flail",
            "w_scifi_hammer", "w_scifi_flail", "w_star_wand" }.All(_body.HangingFinds.Contains),
            "the feathers, the bone lots, the ribbon, the tassels, the paper and the chain hang from them by themselves");
        Check(!_body.TakesShield("w_japanese_dagger") && !_body.TakesShield("w_dwarven_dagger") && _body.TakesShield("w_japanese_fan") && _body.WieldStance("w_japanese_fan") == "fan_ready"
            && _body.WieldAttacks("w_japanese_fan").Take(3).SequenceEqual(new[] { "fan_slice", "fan_gust", "fan_rise" }) && _body.WieldAttacks("w_japanese_fork")[0] == "fork_pin"
            && _body.WieldAttacks("w_japanese_sickle")[0] == "hook", "the pronged daggers fill both hands; the fan, the fork and the sickle have moves of their own");

        void Reset()
        {
            _body.AbortWalk();
            _win.Position = new Vector2I(700, GroundY);
            _body.StartOnGround();
            bubble.Fade();
            _pointer = new Vector2I(40, 40);
            _desk.MoveCursor(40, 40);
        }

        // practice: the shield shows, stays inside what the window shows, and nothing is left afterwards
        Reset();
        await Delay(0.3);
        brain.Collection.Clear();
        brain.Collection.Add("w_steel_sword");
        brain.Collection.Add("w_steel_shield");
        brain.ShieldChance = 0;
        brain.DebugWield("w_steel_sword", "slash");
        Check(_body.Wielding && _body.ShieldHeld == null, "when the dice say no she takes the sword alone");
        Reset();
        await Delay(0.3);
        brain.ShieldChance = 1;
        var said = brain.DebugWield("w_steel_sword", "slash");
        var (shown, inside, blocked, bashed, shoved, bashes) = (false, true, false, false, 0f, _body.ShieldBashes);
        for (var i = 0; i < 3000 && _body.Wielding; i++)
        {
            await Delay(0.01);
            if (_body.WeaponLine is not { Active: true } line) continue;
            shown |= line.ShieldShown;
            if (line.ShieldShown) inside &= new Rect2(line.Position, line.Size).HasPoint(line.ShieldMiddle) && (!line.Ready || line.Showing.HasPoint(line.ShieldMiddle));
            blocked |= _body.ShieldMove == "block";
            bashed |= _body.ShieldMove == "bash";
            shoved = Math.Max(shoved, _body.ShieldShove);
        }
        Check(shown && inside && (blocked || bashed) && brain.LastShield?.Id == "w_steel_shield" && _body.ShieldHeld == null && _body.WeaponLine?.ShieldShown != true,
            $"practice with sword and shield: it is on her arm, she shows a block or a bash, and it is gone afterwards ({said}; shown {shown}, inside {inside}, block {blocked}, bash {bashed})");
        Reset();
        await Delay(0.3);
        var debugSaid = brain.DebugWield("shield", "bash");
        for (var i = 0; i < 3000 && _body.Wielding; i++) { await Delay(0.01); shoved = Math.Max(shoved, _body.ShieldShove); }
        Check(_body.ShieldBashes > bashes && shoved > 3f && _desk.Cursor == (40, 40), $"a bash is a step into it, and a pointer elsewhere is left alone ({debugSaid}; {shoved:0.0} art px)");

        // the pronged daggers: one in each hand, put away together
        Reset();
        await Delay(0.3);
        said = brain.DebugWield("w_japanese_dagger", "stab");
        var both = false;
        for (var i = 0; i < 3000 && _body.Wielding; i++) { await Delay(0.01); both |= _body.WeaponLine is { Active: true, OffShown: true }; }
        Check(both && _body.WeaponLine is not { OffShown: true }, $"the pronged daggers come out as a pair, one in each hand, and both go away again ({said})");

        // the tall shield reaches farther than a dagger: the window has room for all of it
        Reset();
        await Delay(0.3);
        brain.Collection.Clear();
        brain.Collection.Add("w_roman_dagger");
        brain.Collection.Add("w_roman_shield");
        said = brain.DebugWield("w_roman_dagger", "stab");
        (shown, inside) = (false, true);
        for (var i = 0; i < 3000 && _body.Wielding; i++)
        {
            await Delay(0.01);
            if (_body.WeaponLine is not { Active: true, ShieldShown: true } line) continue;
            shown = true;
            inside &= new Rect2(Vector2.Zero, line.Size).Encloses(line.ShieldBox);
        }
        Check(shown && inside && brain.LastShield?.Id == "w_roman_shield", $"the tall shield beside a dagger: none of it is cut off by the window ({said}; shown {shown}, inside {inside})");
        brain.Collection.Clear();
        brain.Collection.Add("w_steel_sword");
        brain.Collection.Add("w_steel_shield");

        // a spar: the pointer rushes at her and bounces off
        Reset();
        _pointer = new Vector2I(1000, GroundY + BodySprite.FeetY - 120);
        await Delay(0.3);
        var sparSaid = brain.DebugMelee("shield");
        var before = _body.ShieldBlocks;
        await WaitUntil(() => _body.WieldHeld, 20);                       // (she walks up to it first)
        for (var i = 0; i < 3000 && _body.Wielding && _body.ShieldBlocks == before; i++)
        {
            var side = _body.FacingRight ? 1 : -1;
            var at = _body.WieldShoulder + new Vector2(side * (320 - i % 12 * 25), 0);     // in from a little way off, over and over
            if (_body.WieldHeld) _pointer = new Vector2I((int)at.X, (int)at.Y);
            await Delay(0.01);
        }
        var from = _pointer;
        await Delay(0.4);
        Check(_body.ShieldBlocks > before && brain.LastShieldEvent is "block" or "bash" && _desk.Cursor != (40, 40) && _desk.Cursor != (from.X, from.Y),
            $"spar: a pointer that rushes at her bounces off the shield ({sparSaid}; blocks {_body.ShieldBlocks - before}, {brain.LastShieldEvent}, cursor {from} -> {_desk.Cursor})");

        // a spar: a pointer that stays close in front of her is shoved away (a spar can be over before the bash meets it: she gets three)
        var landed = false;
        before = _body.ShieldBashes;
        for (var go = 0; go < 3 && !landed; go++)
        {
            Reset();
            _body.WieldSpeed = 1;
            _pointer = new Vector2I(900, GroundY + BodySprite.FeetY - 120);
            await Delay(0.3);
            sparSaid = brain.DebugMelee("shield");
            await WaitUntil(() => _body.WieldHeld, 20);
            for (var i = 0; i < 4000 && _body.Wielding && !landed; i++)
            {
                if (_body.WieldHeld) _pointer = (Vector2I)(_body.WieldShoulder + new Vector2(_body.FacingRight ? 70 : -70, 10));
                await Delay(0.01);
                landed = brain.LastShieldEvent == "bash";
            }
            if (!landed) await WaitUntil(() => _body.IdleOnGround, 15);
        }
        Check(landed && _body.ShieldBashes > before, $"spar: a pointer that stays close gets the flat of the shield ({sparSaid}; {_body.ShieldBashes - before} bashes)");

        // angelic: no spar, and a practice bash does not touch the pointer
        state.Choices["mischief"] = "angelic";
        Reset();
        _body.WieldSpeed = 2;
        await Delay(1.0);                                       // (the last knock has run out)
        brain.DebugWield("shield", "bash");
        var was = _desk.Cursor;
        for (var i = 0; i < 3000 && _body.Wielding; i++)
        {
            if (_body.WeaponLine is { ShieldShown: true } line) _pointer = (Vector2I)line.ShieldMiddle;
            await Delay(0.01);
        }
        Check(_desk.Cursor == was, "angelic: a shield never touches the pointer");

        _body.WieldSpeed = 1;
        Reset();
        brain.QueueFree();
        bubble.QueueFree();
        await Delay(0.3);
    }
}
