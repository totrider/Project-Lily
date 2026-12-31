using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Body;

/// <summary>
/// The single things she can wear (assets/data/items.json) and the outfits as sets of them (assets/data/outfits.json "items").
/// What she has on is written as one short text, the loadout's key: "" for her own clothes, an outfit's id when it is exactly
/// that set, else "slot=item,slot=item" for what differs from her own. A piece dyed otherwise than it was made is written
/// "item:cloth/trim" everywhere an item's id goes (<see cref="Dyed"/>), so its colours go where it goes.
/// </summary>
public static class Clothes
{
    public const string ItemsPath = "res://assets/data/items.json";
    public const string SetsPath = "res://assets/data/outfits.json";
    public const string ItemRoot = "res://assets/sprites/items";

    /// <summary><paramref name="Loose"/>: one more sheet the item shows while <paramref name="Unless"/> is not worn.
    /// <paramref name="Hung"/>: the sheet it shows instead while something is worn round the waist (a loincloth without its own
    /// belt and buckle: it hangs from that belt). <paramref name="Dye"/>: the main and trim colour of a piece that can be dyed
    /// (<see cref="Dyes"/>); one that takes a single colour has no trim. <paramref name="DyeFrom"/>: the tones its art has them in, if
    /// not the markers.</summary>
    public sealed record Item(string Id, string Name, string[] Slots, string? Loose = null, string? Unless = null, string? Over = null, string? Hung = null, string[]? Dye = null,
        string[][]? DyeFrom = null)
    {
        /// <summary>Can the user pick its colours?</summary>
        public bool CanDye => Dye != null && Dye.All(Dyes.Has);
    }
    public sealed record Slot(string Id, string Name);

    public static IReadOnlyList<Slot> Slots { get { Load(); return _slots; } }
    public static IReadOnlyList<Item> Items { get { Load(); return _items; } }

    static readonly List<Slot> _slots = new();
    static readonly List<Item> _items = new();
    static readonly Dictionary<string, Item> _byId = new();
    static readonly List<string> _order = new();
    static readonly List<string> _orderSide = new();
    static readonly List<string> _orderBack = new();
    static readonly Dictionary<string, string> _always = new();              // slot -> the item that fills it when nothing else does
    static readonly Dictionary<string, string[]> _sets = new();
    static bool _loaded;

    static void Load()
    {
        if (_loaded) return;
        _loaded = true;
        if (!FileAccess.FileExists(ItemsPath)) return;
        var root = Json.ParseString(FileAccess.GetFileAsString(ItemsPath)).AsGodotDictionary();
        foreach (var v in root["slots"].AsGodotArray()) { var d = v.AsGodotDictionary(); _slots.Add(new Slot(d["id"].AsString(), d["name"].AsString())); }
        _order.AddRange(root["order"].AsGodotArray().Select(v => v.AsString()));
        _orderSide.AddRange(root["order_side"].AsGodotArray().Select(v => v.AsString()));
        _orderBack.AddRange(root["order_back"].AsGodotArray().Select(v => v.AsString()));
        foreach (var (slot, id) in root["always"].AsGodotDictionary()) _always[slot.AsString()] = id.AsString();
        foreach (var v in root["items"].AsGodotArray())
        {
            var d = v.AsGodotDictionary();
            var item = new Item(d["id"].AsString(), d["name"].AsString(), d["slots"].AsGodotArray().Select(s => s.AsString()).ToArray());
            if (d.ContainsKey("loose"))
            {
                var loose = d["loose"].AsGodotDictionary();
                item = item with { Loose = loose["sheet"].AsString(), Unless = loose["unless"].AsString() };
            }
            if (d.ContainsKey("over")) item = item with { Over = d["over"].AsString() };
            if (d.ContainsKey("hung")) item = item with { Hung = d["hung"].AsString() };
            if (d.ContainsKey("dye")) item = item with { Dye = d["dye"].AsGodotArray().Select(s => s.AsString()).ToArray() };
            if (d.ContainsKey("dye_from")) item = item with { DyeFrom = d["dye_from"].AsGodotArray().Select(t => t.AsGodotArray().Select(s => s.AsString()).ToArray()).ToArray() };
            _items.Add(item);
            _byId[item.Id] = item;
        }
        if (!FileAccess.FileExists(SetsPath)) return;
        var sets = Json.ParseString(FileAccess.GetFileAsString(SetsPath)).AsGodotDictionary();
        if (!sets.ContainsKey("outfits")) return;
        foreach (var v in sets["outfits"].AsGodotArray())
        {
            var d = v.AsGodotDictionary();
            if (d.ContainsKey("items")) _sets[d["id"].AsString()] = d["items"].AsGodotArray().Select(s => s.AsString()).ToArray();
        }
    }

    public static Item? Find(string id)
    {
        Load();
        if (_byId.TryGetValue(id, out var item)) return item;
        var at = id.IndexOf(':');
        if (at < 0 || !_byId.TryGetValue(id[..at], out var plain) || !plain.CanDye) return null;
        var dye = id[(at + 1)..].Split('/');
        if (dye.Length != plain.Dye!.Length || !dye.All(Dyes.Has)) return null;
        return _byId[id] = plain with { Id = id, Dye = dye };
    }

    /// <summary>An item's id without its colours: the one its data and its art go by.</summary>
    public static string BaseId(string id) => id.IndexOf(':') is var at and >= 0 ? id[..at] : id;

    /// <summary>A piece in these colours (cloth, trim): the plain id when it was made in them.</summary>
    public static string Dyed(string id, IReadOnlyList<string> dye)
    {
        var plain = BaseId(id);
        return Find(plain)?.Dye is not { } made || made.SequenceEqual(dye) ? plain : $"{plain}:{string.Join("/", dye)}";
    }

    /// <summary>True for a slot that is never empty (top, bottom, pouch: her own when nothing else is there).</summary>
    public static bool AlwaysFilled(string slot) { Load(); return _always.ContainsKey(slot); }

    /// <summary>Her own things that fill an always filled slot when nothing else does: slot and item.</summary>
    public static IReadOnlyDictionary<string, string> Always { get { Load(); return _always; } }

    public static bool IsOwn(string id) { Load(); return _always.ContainsValue(id); }

    /// <summary>True if the item is known and its pictures are installed.</summary>
    public static bool Installed(string id) => Find(id) != null && FileAccess.FileExists($"{ItemRoot}/{BaseId(id)}.json");

    /// <summary>The items of an outfit (null: no such outfit).</summary>
    public static string[]? Set(string id) { Load(); return _sets.GetValueOrDefault(id); }

    /// <summary>
    /// The whole of what is on, back to front: these items (where two want a slot, the first keeps it) with her own in every
    /// slot that must not be empty.
    /// </summary>
    public static List<string> Dress(IEnumerable<string> ids)
    {
        Load();
        var taken = new HashSet<string>();
        var worn = new List<string>();
        foreach (var id in ids)
        {
            if (Find(id) is not { } item || item.Slots.Any(taken.Contains)) continue;
            taken.UnionWith(item.Slots);
            worn.Add(id);
        }
        foreach (var (slot, id) in _always) if (!taken.Contains(slot)) worn.Add(id);
        return Stacked(worn, _order);
    }

    static List<string> Stacked(IEnumerable<string> ids, List<string> order) =>
        ids.OrderBy(id => Rank(Find(id)!, order)).ThenBy(id => id, StringComparer.Ordinal).ToList();

    /// <summary>A thing's place in a stacking order: its first slot's, or just after the slot it lies over (a bib).</summary>
    static double Rank(Item item, List<string> order) =>
        item.Over != null ? order.IndexOf(item.Over) + 0.5 : item.Slots.Min(s => order.IndexOf(s));

    /// <summary>
    /// Worn things, back to front, as they lie in this frame: in side views and from behind (the climb into the bin, the
    /// dive) what hangs down her back is over her top and bottom. Bent into the bin, a cape also holds her tail down, so what
    /// is tied to the tail is left out.
    /// </summary>
    public static List<string> Laid(IReadOnlyList<string> worn, string file)
    {
        Load();
        if (file.Contains("_side_")) return Stacked(worn, _orderSide);
        if (!IsBackView(file)) return worn.ToList();
        if (!file.StartsWith("dive_climb_") && !file.StartsWith("climb_") && worn.Any(id => Find(id)!.Slots.Contains("back")))
            worn = worn.Where(id => !(Find(id)!.Slots is ["tail"])).ToList();
        return Stacked(worn, _orderBack);
    }

    static bool IsBackView(string file) =>
        file.StartsWith("climb_") || file.StartsWith("dive_climb_") || (file.StartsWith("dive_") && file.Length > 5 && char.IsDigit(file[5]));

    /// <summary>The sheets of art to lay on for these worn things, in their order, loose parts with them.</summary>
    public static IEnumerable<(string Sheet, Item Item)> Sheets(IReadOnlyList<string> worn)
    {
        Load();
        var belted = worn.Any(id => Find(id)!.Slots.Contains("waist"));
        foreach (var id in worn)
        {
            var item = Find(id)!;
            yield return (belted && item.Hung != null ? item.Hung : id, item);
            if (item.Loose != null && !worn.Contains(item.Unless!)) yield return (item.Loose, item);
        }
    }

    /// <summary>The loadout's key (see above).</summary>
    public static string Key(IEnumerable<string> ids)
    {
        var worn = Dress(ids);
        if (worn.All(IsOwn)) return "";
        foreach (var (set, items) in _sets) if (Dress(items).SequenceEqual(worn)) return set;
        return string.Join(",", worn.Where(id => !IsOwn(id)).Select(id => $"{Find(id)!.Slots[0]}={id}"));
    }

    /// <summary>What a key (or an outfit's id; null, "" or "own": her own) puts on; null if it names something unknown.</summary>
    public static List<string>? Parse(string? key)
    {
        Load();
        if (string.IsNullOrEmpty(key) || key == "own") return Dress(Array.Empty<string>());
        if (_sets.TryGetValue(key, out var set)) return set.All(Installed) ? Dress(set) : null;
        var ids = new List<string>();
        foreach (var part in key.Split(','))
        {
            var pair = part.Split('=');
            if (pair.Length != 2 || !Installed(pair[1])) return null;
            ids.Add(pair[1]);
        }
        return Dress(ids);
    }
}
