using System.Collections.Generic;

namespace Lily.Body;

/// <summary>
/// The arts of a folding sword of light in a fight: she picks one by what the pointer is doing, its sign lights up in the ring, and it changes her
/// next attacks. Plain numbers (assets/data/arts.json explains each; read by the Brain), so the fight's logic (<see cref="Duel"/>) can be tried
/// without the engine.
/// </summary>
public sealed class SwordArts
{
    /// <summary>
    /// One art: how long the sign burns before the attack (she holds back meanwhile), for how many attacks it lasts (0 = it is over at once), how much
    /// harder it knocks, how much further the blade reaches, how much nearer than usual a near miss still counts, how much quicker she is, how much higher she leaps.
    /// </summary>
    public sealed record Art(string Id, float Charge = 0.3f, int Attacks = 1, float Knock = 1f, float Reach = 1f, float Near = 1f, float Quick = 1f, float Leap = 1f);

    public Dictionary<string, Art> All { get; } = new();
    /// <summary>At least this many attacks from one art to the next.</summary>
    public int Every { get; set; } = 3;
    /// <summary>Buster: the pointer has been slower than this (px/s) for this long (s).</summary>
    public float StillSpeed { get; set; } = 40f;
    public float StillSeconds { get; set; } = 0.5f;
    /// <summary>Speed: this many attacks in a row found nothing and the pointer moves faster than this (px/s). Enchant: this many found nothing.</summary>
    public int SpeedMisses { get; set; } = 2;
    public float SpeedPointer { get; set; } = 300f;
    public int EnchantMisses { get; set; } = 3;
    /// <summary>Jump: the pointer is this far above her shoulder. Cyclone: it is behind her within this distance, or she has had to turn this often in two seconds.
    /// Shield: it comes at her faster than this (px/s) and is this near. Distances in reaches of her blade.</summary>
    public float JumpAbove { get; set; } = 1.3f;
    public float CycloneNear { get; set; } = 1.4f;
    public int CycloneTurns { get; set; } = 3;
    public float ShieldSpeed { get; set; } = 900f;
    public float ShieldNear { get; set; } = 1.5f;
}
