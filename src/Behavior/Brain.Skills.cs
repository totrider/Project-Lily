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
    public void Practise(string id, string act, double times = 1)
    {
        if (Skills.Find(id) is not { } skill || !skill.Acts.TryGetValue(act, out var worth) || times <= 0) return;
        var level = SkillLevel(id);
        Skills.Add(id, Math.Max(1, Math.Round(worth * times * Finds.OrdinaryXp * Finds.LevelFactor(level))));
        if (SkillLevel(id) > level) AnnounceSkill(skill, 8);
        Changed?.Invoke();
    }

    /// <summary>Whatever she is at goes first: tried again for a while, then dropped.</summary>
    void AnnounceSkill(Skills.Skill skill, int tries)
    {
        GetTree().CreateTimer(1.5).Timeout += () =>
        {
            if (!IsInsideTree()) return;
            if (_bubble.Showing || !_body.LevelUp(Finds.LevelColour, 3, 2))
            {
                if (tries > 1) AnnounceSkill(skill, tries - 1);
                return;
            }
            if (Skills.Up.Length == 0) return;
            LastSkillLine = Skills.Up[_rng.RandiRange(0, Skills.Up.Length - 1)]
                .Replace("{skill}", skill.Name.ToLowerInvariant()).Replace("{level}", SkillLevel(skill.Id).ToString());
            _bubble.Say(LastSkillLine, 2.4 + LastSkillLine.Length * 0.05);
            Face("dig_level");
        };
    }
}
