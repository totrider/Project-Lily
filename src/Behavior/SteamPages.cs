using System;
using System.Collections.Generic;
using Godot;
using Lily.Platform;

namespace Lily.Behavior;

/// <summary>
/// What she makes of a Steam view, and what she says about it: `assets/data/steam.json`. A page kind is recognised by the
/// page's address when it is known (`address`: parts between slashes, `*` = any one part, a `$` at the end = nothing may
/// follow; a built-in view's route such as "/library/app/*" counts as an address), by how the page's title starts (`starts`;
/// Steam's log only has the first ten characters, the whole title comes with the address), by the browser being hidden (the
/// library), or it is "the page of something": then the title is a game's name.
/// </summary>
public sealed class SteamPages
{
    public const string Path = "res://assets/data/steam.json";

    public sealed class Page
    {
        public string Kind = "";
        public List<string> Starts = new();
        public List<string> Address = new();
        public bool Hidden, Persona, Other;
        /// <summary>Where the name for {title} comes from: "" = none (or the title, for `other`), "app" = the game the address names, "after_colons" = what follows "::" in the title.</summary>
        /// "from" = the game whose store page came just before this one (the cart), "recent" = a game played lately,
        /// "cart" = something she saw go into the cart earlier. The last two are extras: the kind also fits without a name.
        public string Name = "";
        public double Chance = 1;
        public List<string> Say = new();
        public bool Named => Other || Name.Length > 0;

        /// <summary>Only for a game that is known to be the user's (`owned`).</summary>
        public bool Owned;
        /// <summary>Only for the game that is running now (`playing`).</summary>
        public bool Playing;
        /// <summary>Only when a game's store page came just before, of a game that is not the user's (`with_game`: the cart).</summary>
        public bool WithGame;
        /// <summary>`played`: "" = whenever, "recent" = within <see cref="RecentDays"/>, "dusty" = not for <see cref="DustyDays"/>, "never".</summary>
        public string Played = "";

        /// <summary>Is this kind about a game the user has (and not about one in the shop)? For picking a fitting example name.</summary>
        public bool Yours => Owned || Playing || Played.Length > 0 || Hidden || Name == "recent" || Address.Exists(a => a.StartsWith("/library", StringComparison.Ordinal));
    }

    /// <summary>What is known beyond the view itself: whose games are whose, what runs, what was played, what went into the cart.</summary>
    public sealed class Facts
    {
        public Func<int, string>? AppName;
        public Func<int, bool>? Owns;
        public Func<int, DateTime?>? LastPlayed;
        /// <summary>The app id of the game that is running, or 0.</summary>
        public int Playing;
        /// <summary>The name of a game played lately, or "".</summary>
        public string Recent = "";
        /// <summary>The name of something she saw go into the cart earlier, or "".</summary>
        public string InCart = "";
        public DateTime Now = DateTime.UtcNow;
    }

    /// <summary>"Played lately" and "not played for a long time", in days.</summary>
    public double RecentDays { get; private set; } = 14;
    public double DustyDays { get; private set; } = 180;

    public List<string> Programs { get; } = new();
    public List<string> Ignore { get; } = new();
    public List<Page> Pages { get; } = new();
    public double SettleSeconds { get; private set; } = 1.5;
    /// <summary>How long she waits for a view's address before she makes do with the start of its title.</summary>
    public double DetailSeconds { get; private set; } = 12;
    public double Cooldown { get; private set; } = 45;
    public double VisitChance { get; private set; } = 0.5;
    public double VisitCooldown { get; private set; } = 300;

    /// <summary>A game is started / the game being played ends: lines with {title}, and how often she speaks up.</summary>
    public List<string> PlayStart { get; } = new();
    public List<string> PlayEnd { get; } = new();
    public double PlayChance { get; private set; } = 0.7;

    public Page? Of(string kind) => Pages.Find(p => p.Kind == kind);

    public static SteamPages Load(string path = Path)
    {
        var s = new SteamPages();
        using var f = FileAccess.Open(path, FileAccess.ModeFlags.Read);
        if (f == null) return s;
        var parsed = Json.ParseString(f.GetAsText());
        if (parsed.VariantType != Variant.Type.Dictionary) return s;
        var d = parsed.AsGodotDictionary();
        static void Texts(Godot.Collections.Dictionary from, string key, List<string> into)
        {
            if (from.ContainsKey(key)) foreach (var v in from[key].AsGodotArray()) into.Add(v.AsString());
        }
        Texts(d, "programs", s.Programs);
        Texts(d, "ignore", s.Ignore);
        if (d.ContainsKey("settle_seconds")) s.SettleSeconds = d["settle_seconds"].AsDouble();
        if (d.ContainsKey("detail_seconds")) s.DetailSeconds = d["detail_seconds"].AsDouble();
        if (d.ContainsKey("cooldown")) s.Cooldown = d["cooldown"].AsDouble();
        if (d.ContainsKey("visit_chance")) s.VisitChance = d["visit_chance"].AsDouble();
        if (d.ContainsKey("visit_cooldown")) s.VisitCooldown = d["visit_cooldown"].AsDouble();
        if (d.ContainsKey("recent_days")) s.RecentDays = d["recent_days"].AsDouble();
        if (d.ContainsKey("dusty_days")) s.DustyDays = d["dusty_days"].AsDouble();
        if (d.ContainsKey("playing") && d["playing"].VariantType == Variant.Type.Dictionary)
        {
            var pl = d["playing"].AsGodotDictionary();
            Texts(pl, "start", s.PlayStart);
            Texts(pl, "end", s.PlayEnd);
            if (pl.ContainsKey("chance")) s.PlayChance = pl["chance"].AsDouble();
        }
        if (d.ContainsKey("pages"))
            foreach (var v in d["pages"].AsGodotArray())
            {
                var pd = v.AsGodotDictionary();
                var page = new Page
                {
                    Kind = pd.ContainsKey("kind") ? pd["kind"].AsString() : "",
                    Hidden = pd.ContainsKey("hidden") && pd["hidden"].AsBool(),
                    Persona = pd.ContainsKey("persona") && pd["persona"].AsBool(),
                    Other = pd.ContainsKey("other") && pd["other"].AsBool(),
                    Name = pd.ContainsKey("name") ? pd["name"].AsString() : "",
                    Chance = pd.ContainsKey("chance") ? pd["chance"].AsDouble() : 1,
                    Owned = pd.ContainsKey("owned") && pd["owned"].AsBool(),
                    Playing = pd.ContainsKey("playing") && pd["playing"].AsBool(),
                    WithGame = pd.ContainsKey("with_game") && pd["with_game"].AsBool(),
                    Played = pd.ContainsKey("played") ? pd["played"].AsString() : "",
                };
                Texts(pd, "starts", page.Starts);
                Texts(pd, "address", page.Address);
                Texts(pd, "say", page.Say);
                if (page.Kind.Length > 0) s.Pages.Add(page);
            }
        return s;
    }

    /// <summary>
    /// The kind of page a view is, and the name that goes with it as far as it is known (with "..." if it was cut off).
    /// Null if the view means nothing to her (an error page, a blank one, a page she has no kind for).
    /// </summary>
    /// <param name="appName">The name of an installed game by its app id, or "".</param>
    public (Page Page, string Name)? Classify(SteamView view, IReadOnlyList<string> personas, Func<int, string>? appName = null) =>
        Classify(view, personas, new Facts { AppName = appName });

    /// <summary>
    /// The same, with what is known about the user's games: a kind may ask for a game that is theirs (`owned`), that is
    /// running (`playing`), that was played lately, long ago or never (`played`), or for the cart opened from a game's
    /// page (`with_game`). Kinds are tried in the file's order, so the particular ones stand before the general ones.
    /// </summary>
    public (Page Page, string Name)? Classify(SteamView view, IReadOnlyList<string> personas, Facts facts)
    {
        var appName = facts.AppName;
        var known = view.Address.Length > 0;
        if (!view.Browser)
        {
            if (known)
                foreach (var p in Pages)
                {
                    if (p.Address.Count == 0 || !p.Address.Exists(a => AddressFits(a, view.Address)) || !Fits(p, view, facts)) continue;
                    var name = NameOf(p, view, "", facts);
                    if (p.Name == "app" && name.Length == 0) continue;            // a game she cannot name: just "the library"
                    return (p, name);
                }
            return Pages.Find(p => p.Hidden) is { } lib ? (lib, NameOf(lib, view, "", facts)) : null;
        }
        var title = view.FullTitle.Length > 0 ? view.FullTitle : view.Title;
        if (title.Length == 0 && !known) return null;
        if (title.Length > 0)
            foreach (var skip in Ignore) if (title.StartsWith(skip, StringComparison.OrdinalIgnoreCase)) return null;
        foreach (var p in Pages)
        {
            if (p.Hidden || (p.Other && !known)) continue;
            bool hasAddress = p.Address.Count > 0, hasStarts = p.Starts.Count > 0;
            if (!hasAddress && !hasStarts && !p.Persona) continue;
            if (hasAddress)
            {
                if (!known) { if (!hasStarts) continue; }                          // only the title to go by
                else if (!p.Address.Exists(a => AddressFits(a, view.Address))) continue;
            }
            if (hasStarts && !p.Starts.Exists(st => title.StartsWith(st, StringComparison.OrdinalIgnoreCase))) continue;
            if (p.Persona && !IsOwn(title, view.FullTitle.Length > 0, personas)) continue;
            if (!Fits(p, view, facts)) continue;
            return (p, NameOf(p, view, title, facts));
        }
        if (known) return null;
        return Pages.Find(p => p.Other) is { } other ? (other, NameFrom(title)) : null;
    }

    static bool IsOwn(string title, bool whole, IReadOnlyList<string> personas)
    {
        foreach (var name in personas)
        {
            if (name.Length < 3) continue;
            if (whole)
            {
                if (title.StartsWith(name, StringComparison.OrdinalIgnoreCase) || title.EndsWith(":: " + name, StringComparison.OrdinalIgnoreCase)) return true;
                continue;
            }
            var cut = name.Length > 10 ? name[..10] : name;
            if (title.StartsWith(cut, StringComparison.OrdinalIgnoreCase)) return true;
        }
        return false;
    }

    /// <summary>Does an address fit a pattern? Compared part by part between the slashes; more parts may follow unless the pattern ends in `$`.</summary>
    public static bool AddressFits(string pattern, string address)
    {
        var exact = pattern.EndsWith('$');
        if (exact) pattern = pattern[..^1];
        var p = pattern.TrimEnd('/').Split('/');
        var a = address.TrimEnd('/').Split('/');
        if (a.Length < p.Length || (exact && a.Length != p.Length)) return false;
        for (var i = 0; i < p.Length; i++)
            if (p[i] != "*" && !string.Equals(p[i], a[i], StringComparison.OrdinalIgnoreCase)) return false;
        return true;
    }

    /// <summary>The app id in an address (".../app/123/..."), or 0.</summary>
    public static int AppIdOf(string address)
    {
        var parts = address.Split('/');
        for (var i = 0; i + 1 < parts.Length; i++)
            if (parts[i] == "app" && int.TryParse(parts[i + 1], out var id)) return id;
        return 0;
    }

    // what a kind asks of the game the view is about
    bool Fits(Page p, SteamView view, Facts facts)
    {
        if (p.WithGame)
        {
            var from = AppIdOf(view.From);
            if (from <= 0 || facts.Owns?.Invoke(from) == true) return false;
        }
        if (!p.Owned && !p.Playing && p.Played.Length == 0) return true;
        var id = AppIdOf(view.Address);
        if (id <= 0) return false;
        if (p.Playing && id != facts.Playing) return false;
        if (p.Owned && facts.Owns?.Invoke(id) != true) return false;
        if (p.Played.Length == 0) return true;
        var days = facts.LastPlayed?.Invoke(id) is { } last ? (facts.Now - last).TotalDays : (double?)null;
        return p.Played switch
        {
            "never" => days == null && facts.LastPlayed != null,
            "recent" => days <= RecentDays,
            "dusty" => days >= DustyDays,
            _ => true,
        };
    }

    // "store.steampowered.com/app/123/Some_Name/": the address carries the name too
    static string AddressName(string address)
    {
        var parts = address.TrimEnd('/').Split('/');
        var at = Array.IndexOf(parts, "app");
        return at >= 0 && at + 2 < parts.Length ? Uri.UnescapeDataString(parts[at + 2]).Replace('_', ' ').Trim() : "";
    }

    static string NameOf(Page p, SteamView view, string title, Facts facts)
    {
        var appName = facts.AppName;
        switch (p.Name)
        {
            case "recent": return facts.Recent;
            case "cart": return facts.InCart;
            case "from":
            {
                var id = AppIdOf(view.From);
                return id > 0 && appName?.Invoke(id) is { Length: > 0 } n ? n : AddressName(view.From);
            }
            case "app":
            {
                var id = AppIdOf(view.Address);
                var name = id > 0 && appName != null ? appName(id) : "";
                if (name.Length > 0) return name;
                if (view.FullTitle.Length > 0)
                {
                    var t = view.FullTitle;
                    var colons = t.LastIndexOf("::", StringComparison.Ordinal);
                    if (colons >= 0) t = t[(colons + 2)..];
                    else
                    {
                        if (t.StartsWith("Save ", StringComparison.OrdinalIgnoreCase) && t.IndexOf(" on ", StringComparison.Ordinal) is var on and > 0) t = t[(on + 4)..];
                        if (t.EndsWith(" on Steam", StringComparison.Ordinal)) t = t[..^" on Steam".Length];
                    }
                    if (t.Trim().Length > 0) return t.Trim();
                }
                return AddressName(view.Address);
            }
            case "after_colons":
            {
                var colons = view.FullTitle.LastIndexOf("::", StringComparison.Ordinal);
                return colons >= 0 ? view.FullTitle[(colons + 2)..].Trim() : "";
            }
            default:
                return p.Other ? NameFrom(title) : "";
        }
    }

    /// <summary>
    /// A store page is titled "Name on Steam", and the log keeps ten characters: "Meltopia o" is the whole name "Meltopia",
    /// "Dirt Town " is a longer name cut off.
    /// </summary>
    public static string NameFrom(string title)
    {
        foreach (var tail in new[] { " on Steam", " on Stea", " on Ste", " on St", " on S", " on ", " on", " o" })
            if (title.EndsWith(tail, StringComparison.Ordinal) && title.Length > tail.Length) return title[..^tail.Length].Trim();
        var t = title.Trim();
        return title.Length >= 10 ? t + "..." : t;
    }
}
