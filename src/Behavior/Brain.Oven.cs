using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// The dragon oven and the heart waffle iron (cooking.json: 'better' on what she makes in the pan until she has forged them, 'tool'
/// on what only the oven can bake). The moves: BodyController.Oven.cs.
/// </summary>
public partial class Brain
{
    /// <summary>The oven's pictures with this dish in it; null if one is missing.</summary>
    public static BodyController.OvenKit? OvenKitFor(CookingData.Recipe recipe)
    {
        var id = recipe.Id;
        var back = Enumerable.Range(0, 8).Select(i => BodySprite.Part($"oven_back_{i:00}.png")).ToArray();
        var front = Enumerable.Range(0, 8).Select(i => BodySprite.Part($"oven_front_{i:00}.png")).ToArray();
        var steam = Enumerable.Range(0, 4).Select(i => BodySprite.Part($"oven_steam_{i:00}.png")).ToArray();
        var rest = new[] { $"oven_raw_{id}", $"oven_done_{id}", "oven_peel", $"oven_peel_raw_{id}", $"oven_peel_done_{id}", "wieldpart_fist" }
            .Select(n => BodySprite.Part(n + "_00.png")).ToArray();
        return back.Concat(front).Concat(steam).Concat(rest).Any(p => p == null) ? null
            : new BodyController.OvenKit(back!, front!, rest[0]!, rest[1]!, rest[2]!, rest[3]!, rest[4]!, steam!, rest[5]!);
    }

    /// <summary>The iron's pictures; null if one is missing.</summary>
    public static BodyController.IronKit? IronKitFor()
    {
        var p = new[] { "iron_open", "iron_raw", "iron_pale", "iron_done", "iron_shut", "wieldpart_fist" }.Select(n => BodySprite.Part(n + "_00.png")).ToArray();
        return p.Contains(null) ? null : new BodyController.IronKit(p[0]!, p[1]!, p[2]!, p[3]!, p[4]!, p[5]!);
    }

    /// <summary>A waffle out of the heart iron; null for anything that has no such picture.</summary>
    static Texture2D? HeartPicture(string food) => BodySprite.Part($"heart_{food}_00.png");

    /// <summary>What a stashed food looks like: waffles are hearts once she has the iron (nothing records how one was made).</summary>
    public static Texture2D? StashPicture(string food, Collection have) =>
        (have.Count(CookingData.Iron) > 0 ? HeartPicture(food) : null) ?? BodySprite.FoodPicture(food);
}
