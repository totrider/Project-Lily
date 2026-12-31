using System;
using System.Linq;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// Cosmetics she earns (finds.json 'cosmetics'): a craft is made in her cube when the user presses 'Make it', a wish's gift
/// just arrives. Each is a perk of her collection; only one of a slot is worn.
/// </summary>
public partial class Brain
{
    /// <summary>The cosmetic crafted last. Null until it has come out of the cube.</summary>
    public Finds.Cosmetic? LastMade { get; private set; }

    /// <summary>The user asked her to make it. Null = she has started; else why not, in words.</summary>
    public string? AskMake(string id)
    {
        const string busy = "she is busy: try again in a moment";
        if (Finds.CosmeticById(id) is not { Recipe: { } recipe } item) return "that cannot be crafted";
        if (Collection.HasPerk(id)) return "she has it already";
        if (Finds.CraftMissing(item, Collection).Count > 0) return "she does not have everything for it yet";
        if (_body.Asleep) return "she is hidden";
        if (_body.State != BodyController.BodyState.Ground) return "she needs to be on the ground";
        if (_busy) return busy;
        if ((GearArt.IsSlot(item.Slot) ? GearArt.Held(id) : CosmeticArt(id) ?? _body.ItemPicture(id)) is not { } made) return "she has no picture for it";
        var tier = Finds.Rarities[Math.Min(item.Rarity, Finds.Rarities.Count - 1)];
        LastMade = null;
        var started = CubeUp(recipe, made, tier, tier.Excitement, Finds.CraftStartLine(item, _rng.Randf), item.Say, () =>
        {
            Practise(Skills.Crafting, "forge");
            Collection.SetSaved(id, false);
            if (item.Twin.Length > 0) Collection.SetSaved(item.Twin, false);
            SetCosmetic(id, true);
            LastMade = item;
        }, _body.AskedCube);
        return started ? null : busy;
    }

    /// <summary>A piece of clothing she has still to craft: it cannot be worn.</summary>
    public bool Locked(string item) => Clothes.BaseId(item) is var id && Finds.CosmeticById(id)?.Slot == Finds.ClothesSlot && !Collection.HasPerk(id);

    /// <summary>What is split off a thing she has (the ranger trousers' belt) is hers as well, and so is a pick for the other side.</summary>
    public void GrantCompanions()
    {
        foreach (var other in Finds.Cosmetics.Where(c => c.Twin.Length > 0 && Collection.HasPerk(c.Twin) && !Collection.HasPerk(c.Id)).ToList())
            Collection.SetPerk(other.Id, false);
        foreach (var extra in Finds.Cosmetics.Where(c => c.With.Length > 0 && Collection.HasPerk(c.With) && !Collection.HasPerk(c.Id)).ToList())
            Collection.SetPerk(extra.Id, false);
    }

    /// <summary>The picture of a cosmetic (assets/ui, or her bow and string), for the cube and for the window.</summary>
    public static Godot.Texture2D? CosmeticArt(string id)
    {
        if (GearArt.Icon(id) is { } gear) return gear;
        var path = $"res://assets/ui/{(id == "halo" ? "halo" : $"wing_{id}_wide_00")}.png";
        return Godot.ResourceLoader.Exists(path) ? Godot.GD.Load<Godot.Texture2D>(path) : null;
    }

    /// <summary>
    /// Gives her one and puts it on, or takes it off. Wings and halo belong to outfits (see the wardrobe), so this changes the
    /// main outfit and the one she has on; without a wardrobe she just wears it. Only one of a slot at a time.
    /// </summary>
    public void SetCosmetic(string id, bool on)
    {
        if (Finds.CosmeticById(id) is not { } item || !on && !Collection.HasPerk(id)) return;
        var slot = item.Slot == Finds.ClothesSlot ? Clothes.Find(id)?.Slots.FirstOrDefault() : item.Slot;
        if (slot == null) return;
        if (Wardrobe == null)
        {
            if (on)
                foreach (var other in Finds.Cosmetics.Where(c => c.Slot == item.Slot && c.Id != id && Collection.PerkOn(c.Id)))
                    Collection.SetPerk(other.Id, false);
            Collection.SetPerk(id, on);
        }
        else
        {
            Collection.SetPerk(id, false);                      // (hers from now on)
            GrantCompanions();
            // (a bow or string of the main outfit goes with every outfit that has none of its own)
            var sets = new[] { MainId(MainOutfit), _wornSet }.Where(o => o.Length > 0).Distinct()
                .Where(o => !GearArt.IsSlot(slot) || o == MainId(MainOutfit) || OutfitCosmetic(o, slot) != null).ToList();
            foreach (var set in sets) SetOutfitPiece(set, slot, on ? id : Outfits.Nothing);
            // what comes with it (a set of trousers its belt) goes on and off with it
            foreach (var extra in Finds.Cosmetics.Where(c => c.With == id))
                if (Clothes.Find(extra.Id)?.Slots.FirstOrDefault() is { } where)
                    foreach (var set in sets)
                        if (on || OutfitItems(set).Contains(extra.Id)) SetOutfitPiece(set, where, on ? extra.Id : Outfits.Nothing);
        }
        WearPerks();
    }

    /// <summary>Debug: she is given what it takes and makes it now (again, if she has it).</summary>
    public string DebugMake(string id)
    {
        if (Finds.CosmeticById(id) is not { Recipe: not null } item) return $"no craft called {id}";
        if (Collection.HasPerk(id)) Collection.DropPerk(id);
        if (item.Twin.Length > 0) Collection.DropPerk(item.Twin);
        WearPerks();
        foreach (var (thing, more) in Finds.CraftMissing(item, Collection))
            for (var i = 0; i < more; i++) Collection.Add(thing.Id);
        return AskMake(id) ?? $"she is making the {item.Name}";
    }

    /// <summary>Debug: a pickaxe (or a claw line) of four parts picked at random (hers from now on).</summary>
    public string DebugRandomGear(string what, string[] slots)
    {
        foreach (var slot in slots)
        {
            var all = Finds.Cosmetics.Where(c => c.Slot == slot).ToList();
            if (all.Count > 0) SetCosmetic(all[_rng.RandiRange(0, all.Count - 1)].Id, true);
        }
        return $"her {what}: " + string.Join(", ", slots.Select(s => Finds.CosmeticById(WornGear(s))?.Name)) + " (from the next time she takes it out)";
    }

    /// <summary>Debug: the next look of her bow, string or a part of her pickaxe, for the main outfit and the one she has on (hers from now on).</summary>
    public string DebugNextGear(string slot)
    {
        var all = Finds.Cosmetics.Where(c => c.Slot == slot).ToList();
        if (all.Count == 0) return $"no looks for the {slot}";
        var next = all[(all.FindIndex(c => c.Id == WornGear(slot)) + 1) % all.Count];
        SetCosmetic(next.Id, true);
        return $"her {slot}: {next.Name} (if she has it out, the next time she takes it)";
    }

    /// <summary>Debug: the next craft she could use (the wings one after another, then none).</summary>
    public string DebugNextWings()
    {
        var wings = Finds.Cosmetics.Where(c => c.Slot == "wings").ToList();
        var i = wings.FindIndex(c => WornCosmetic("wings") == c.Id) + 1;
        if (i >= wings.Count)
        {
            if (WornCosmetic("wings") is { } worn) SetCosmetic(worn, false);
            return "she takes her wings off";
        }
        SetCosmetic(wings[i].Id, true);
        return $"she wears: {wings[i].Name}";
    }
}
