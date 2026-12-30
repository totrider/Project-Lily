using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

/// <summary>Pictures put together at run time for what she makes without a pan: a salad laid into whichever bowl she took, a
/// stick that fills up piece by piece (art: Art/Pipeline/lily_salads.py).</summary>
public static class CampArt
{
    static readonly Dictionary<string, Texture2D?> Made = new();

    static Image? Pixels(Texture2D? picture)
    {
        if (picture?.GetImage() is not { } image) return null;
        if (image.IsCompressed()) image.Decompress();
        if (image.GetFormat() != Image.Format.Rgba8) image.Convert(Image.Format.Rgba8);
        return image;
    }

    static Texture2D? Keep(string key, Func<Image?> draw)
    {
        if (!Made.TryGetValue(key, out var picture))
            Made[key] = picture = draw() is { } image ? ImageTexture.CreateFromImage(image) : null;
        return picture;
    }

    /// <summary>The bowl (a find's id) with a dish in it; <paramref name="dish"/> "" = empty. Null = no such pictures.</summary>
    public static Texture2D? Served(string bowl, string dish = "") => Keep($"{bowl}+{dish}", () =>
    {
        var image = Pixels(BodySprite.Part($"serve_{bowl}_00.png"));
        var layers = new List<Image?> { Pixels(BodySprite.Part($"serve_{bowl}_01.png")) };
        if (dish.Length > 0) layers.Insert(0, Pixels(BodySprite.Part($"heap_{dish}_00.png")));
        if (image == null || layers.Contains(null)) return null;
        foreach (var layer in layers) image.BlendRect(layer, new Rect2I(Vector2I.Zero, layer!.GetSize()), Vector2I.Zero);
        return image;
    });

    /// <summary>The picture turned to face the other way (what is not in her hand is not mirrored with her).</summary>
    public static Texture2D Mirrored(string key, Texture2D picture) => Keep($"mirrored {key}", () =>
    {
        var image = Pixels(picture);
        image?.FlipX();
        return image;
    }) ?? picture;

    /// <summary>A stick with the first pieces on it: bare up to column <paramref name="bare"/>, from there on as in the full picture.</summary>
    public static Texture2D Partly(string key, Texture2D stick, Texture2D full, int bare) => Keep($"{key} from {bare}", () =>
    {
        var (image, onto) = (Pixels(full), Pixels(stick));
        if (image == null || onto == null) return null;
        image.BlitRect(onto, new Rect2I(0, 0, bare, image.GetHeight()), Vector2I.Zero);
        return image;
    }) ?? full;
}
