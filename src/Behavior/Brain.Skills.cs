using System;
using Godot;

namespace Lily.Behavior;

/// <summary>
/// Experience in her skills: everything she does of a kind adds to it, counted in ordinary digs (skills.json 'acts'), so each
/// skill climbs at digging's pace for as often as she does it. A new level is celebrated once she stands free.
/// </summary>
public partial class Brain
{
    public Skills Skills { get; set; } = new();

    public double SkillXp(string id) => id == Skills.Digging ? Collection.Xp : Skills.Xp(id);
    public int SkillLevel(string id) => Finds.LevelFor(SkillXp(id));
    /// <summary>What she said about her last new skill level (not digging's: see <see cref="LastLevelLine"/>).</summary>
    public string LastSkillLine { get; private set; } = "";

    /// <summary>She has done <paramref name="times"/> of <paramref name="act"/> in a skill.</summary>
    public void Practise(string id, string act, double times = 1, string rarity = "")
    {
        if (Skills.Find(id) is not { } skill || !skill.Acts.TryGetValue(act, out var worth) || times <= 0) return;
        var level = SkillLevel(id);
        Skills.Add(id, Math.Max(1, Math.Round(worth * times * Finds.OrdinaryXp * Finds.LevelFactor(level))));
        EarnAct(id, act, times, rarity);
        if (SkillLevel(id) > level) { EarnLevels(level, SkillLevel(id)); AnnounceSkill(skill, 8); }
        Changed?.Invoke();
    }

    /// <summary>A skill at the highest level has its cape (finds.json 'cosmetics': cape_&lt;skill&gt;), and at a lower one
    /// the clothes that name it ('skill', 'level'): hers from then on, to put on in the wardrobe. Returns the line of the last one that has just become hers ("" = none).</summary>
    public string GrantCapes()
    {
        var line = "";
        foreach (var skill in Skills.All)
            if (SkillLevel(skill.Id) >= Finds.MaxLevel && Finds.CosmeticById("cape_" + skill.Id) is { } cape && !Collection.HasPerk(cape.Id))
            {
                Collection.SetPerk(cape.Id, false);
                line = cape.Say;
            }
        foreach (var piece in Finds.Cosmetics)
            if (piece.Skill.Length > 0 && SkillLevel(piece.Skill) >= piece.Level && !Collection.HasPerk(piece.Id))
            {
                Collection.SetPerk(piece.Id, false);
                line = piece.Say;
            }
        GrantCompanions();
        return line;
    }

    /// <summary>Debug: every skill's cape is hers, whatever the level.</summary>
    public string DebugCapes()
    {
        foreach (var skill in Skills.All)
            if (Finds.CosmeticById("cape_" + skill.Id) != null) Collection.SetPerk("cape_" + skill.Id, false);
        foreach (var piece in Finds.Cosmetics)
            if (piece.Skill.Length > 0) Collection.SetPerk(piece.Id, false);
        Changed?.Invoke();
        return "she has all the skill capes and skill clothes: put them on in the wardrobe";
    }

    /// <summary>Whatever she is at goes first: tried again for a while, then dropped.</summary>
    void AnnounceSkill(Skills.Skill skill, int tries)
    {
        var cape = GrantCapes();
        GetTree().CreateTimer(1.5).Timeout += () =>
        {
            if (!IsInsideTree()) return;
            if (_bubble.Showing || !_body.LevelUp(Finds.LevelColour, 3, 2))
            {
                if (tries > 1) AnnounceSkill(skill, tries - 1);
                return;
            }
            if (cape.Length == 0 && Skills.Up.Length == 0) return;
            LastSkillLine = (cape.Length > 0 ? cape : Skills.Up[_rng.RandiRange(0, Skills.Up.Length - 1)])
                .Replace("{skill}", skill.Name.ToLowerInvariant()).Replace("{level}", SkillLevel(skill.Id).ToString());
            _bubble.Say(LastSkillLine, 2.4 + LastSkillLine.Length * 0.05);
            Face("dig_level");
        };
    }
}
