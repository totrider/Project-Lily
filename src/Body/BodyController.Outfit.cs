using System;
using Godot;

namespace Lily.Body;

/// <summary>What she wears: the sprite swaps its pictures, the body adds the sparkle and tells whoever listens.</summary>
public partial class BodyController
{
    /// <summary>What she wears ("" = her own clothes).</summary>
    public string Outfit => _sprite.Outfit;
    /// <summary>Is this item on her (in whatever colours)?</summary>
    public bool Wears(string item)
    {
        foreach (var worn in _sprite.Worn) if (Clothes.BaseId(worn) == item) return true;
        return false;
    }

    /// <summary>A piece of clothing by itself (null: it does not show from the front).</summary>
    public Godot.Texture2D? ItemPicture(string id) => _sprite.ItemPicture(id);

    /// <summary>She changed clothes (the new outfit, "" = her own).</summary>
    public event Action<string>? OutfitChanged;

    /// <summary>How often a change of clothes was shown with a sparkle (for the self-test).</summary>
    public int OutfitSparkles { get; private set; }

    static readonly Color OutfitSparkle = new(1f, 0.92f, 0.62f);

    /// <summary>
    /// Puts an outfit on (its folder name; null, "" or "own" = her own clothes). With <paramref name="sparkle"/> a burst of light
    /// covers the swap when she can be seen standing somewhere; out of sight it is simply done. False when there is no such outfit.
    /// </summary>
    public bool Wear(string? outfit, bool sparkle)
    {
        var before = _sprite.Outfit;
        if (!_sprite.SetOutfit(outfit)) return false;
        if (_sprite.Outfit == before) return true;
        if (sparkle && !Asleep && !_hiding && State is BodyState.Ground or BodyState.Perched)
        {
            OutfitSparkles++;
            _sprite.CheerBurst(new Vector2(BodySprite.WindowSize.X / 2f, BodySprite.FeetY - BodySprite.Headroom * 0.55f), OutfitSparkle, 2);
        }
        OutfitChanged?.Invoke(_sprite.Outfit);
        return true;
    }
}
