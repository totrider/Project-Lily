using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// The copper pot: once she has forged it, everything that is stirred (cooking.json 'pot') is made in it instead of the pan.
/// The moves: BodyController.Pot.cs.
/// </summary>
public partial class Brain
{
    bool _panInstead;                               // debug: this one in the pan although she has something better

    /// <summary>What she makes this in: the pan, until she has forged what is better for it.</summary>
    string MadeIn(CookingData.Recipe recipe) =>
        recipe.Better.Length > 0 && !_panInstead && Collection.Count(recipe.Better) > 0 ? recipe.Better : recipe.Tool;

    /// <summary>The pot's pictures with this dish in it; null if one is missing (she uses the pan then).</summary>
    public static BodyController.PotKit? PotKitFor(CookingData.Recipe recipe)
    {
        Texture2D?[] Frames(string name) => Enumerable.Range(0, 8).Select(i => BodySprite.Part($"{name}_{i:00}.png")).ToArray();
        var (back, front) = (Frames("pot_back"), Frames("pot_front"));
        var rest = new[] { "pot_soup_water_00", "pot_soup_raw_00", $"pot_soup_{recipe.Id}_00", "cook_spoon_00", "cook_spoon_01", "wieldpart_fist_00" }
            .Select(n => BodySprite.Part(n + ".png")).ToArray();
        return back.Concat(front).Concat(rest).Any(p => p == null) ? null
            : new BodyController.PotKit(back!, front!, rest[0]!, rest[1]!, rest[2]!, rest[3]!, rest[4]!, rest[5]!);
    }
}
