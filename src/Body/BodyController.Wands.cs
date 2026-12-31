using System;
using System.Linq;
using Godot;

namespace Lily.Body;

/// <summary>Casting with the special wands: which spell leaves the wand (the mended one does not always send its own) and which one just landed.</summary>
public partial class BodyController
{
    /// <summary>The special spell that is hitting the pointer, while WieldPlan.DartHit is being told (null = an ordinary shot).</summary>
    public WandSpells.Spell? SpellLanding { get; private set; }
    /// <summary>What the mended wand did last ("own", "borrow", "back", "puff"), and an event for each time it was not its own spell.</summary>
    public string LastMisfire { get; private set; } = "";
    public event Action<WandSpells.Misfire>? WandMisfired;

    /// <summary>
    /// Makes the dart ready to be this wand's spell. <paramref name="dir"/> is turned round when it misfires backwards. Returns the spell that flies
    /// (a borrowed one, perhaps) or null for a weapon without one, and whether nothing really flies (smoke, or crumbs of a sweet she ate).
    /// </summary>
    (WandSpells.Spell? Spell, bool Puff) PrepareSpell(DartWindow dart, string weapon, ref Vector2 dir, bool aimed)
    {
        var spell = WandSpells.Of(weapon);
        var puff = false;
        if (spell is { Misfires: true } && WandSpells.Roll() is { } misfire)
        {
            LastMisfire = misfire.Kind;
            switch (misfire.Kind)
            {
                case "borrow": spell = WandSpells.Borrow(); break;
                case "back": dir = new Vector2(-dir.X, dir.Y); break;
                case "puff": puff = true; break;
            }
            if (misfire.Kind != "own") WandMisfired?.Invoke(misfire);
        }
        else if (spell is { Eats: > 0f } && (WandSpells.Always == "eats" || WandSpells.Always == null && GD.Randf() < spell.Eats)
            && WandSpells.Misfires.FirstOrDefault(m => m.Kind == "eats") is { } snack)
        {
            (LastMisfire, puff) = (snack.Kind, true);                    // (only crumbs leave the wand)
            WandMisfired?.Invoke(snack);
        }
        dart.Wand = spell;
        dart.Homing = spell is { Homes: true } && aimed;
        if (spell != null && DartWindow.Spells.TryGetValue(spell.Weapon, out var colours)) dart.Spell = colours;
        return (spell, puff);
    }

    /// <summary>The vine lets go of the pointer: whatever is still wrapped falls apart.</summary>
    public void LoosenVines()
    {
        foreach (var d in _darts.Where(d => d.Busy)) d.LetGo();
    }

    /// <summary>Where the laser pointer's red dot is scurrying about (desktop px), or null while there is none.</summary>
    public Vector2? DotAt => _darts.FirstOrDefault(d => d.DotRuns)?.Where;

    /// <summary>How many red dots are running about: one wand, one dot (for the self-test).</summary>
    public int DotsLit => _darts.Count(d => d.DotRuns);

    /// <summary>A shot that is still on its way (for the self-test).</summary>
    public (Vector2 At, Vector2 Dir)? ShotInFlight => _darts.FirstOrDefault(d => d.Busy && !d.Bounced)?.Flight;

    /// <summary>What is in the air right now (for the self-test): the special spells' looks.</summary>
    public string[] SpellsInFlight => _darts.Where(d => d.Busy && d.Wand != null).Select(d => d.Wand!.Look).ToArray();
}
