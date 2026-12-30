using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Behavior;

/// <summary>
/// The pranks of a joke day (jokes.json days[].pranks), each of them optional. A prank is harmless: nothing is ever lost by it, and
/// she never pretends that something is wrong with the computer or the user's files. What plays them: Brain.Pranks.cs.
/// </summary>
public sealed partial class Jokes
{
    /// <summary>A legendary light show for a piece of junk (Props), then the real find. Chance per dig of her own, at most Times
    /// that day, GapMinutes apart, only while the user has been about within PresentSeconds.</summary>
    public sealed record FindPrank(double Chance, int Times, double GapMinutes, double PresentSeconds, string[] Props, string[] Say, string[] Reveal);
    /// <summary>The crystal she arrives in is empty: it waits for a click, and she walks in from the side and says one of these.</summary>
    public sealed record CrystalPrank(string[] Say);
    /// <summary>The travelling shop stands on its head and sells Thing (a find) for Price; Say by moment ("come", "open", "bought").</summary>
    public sealed record ShopPrank(string Thing, int Price, IReadOnlyDictionary<string, string[]> Say);
    public sealed record Pranks(FindPrank? Find, CrystalPrank? Crystal, ShopPrank? Shop)
    {
        public BackwardsPrank? Backwards { get; init; }
    }
    /// <summary>She walks backwards for Strolls short walks and sees nothing odd in it. Chance per pause on the ground; the rest as for the find.</summary>
    public sealed record BackwardsPrank(double Chance, int Times, double GapMinutes, double PresentSeconds, int Strolls, string[] Start, string[] Middle, string[] End);

    static Pranks ReadPranks(Godot.Collections.Dictionary day)
    {
        if (!day.ContainsKey("pranks")) return new Pranks(null, null, null);
        var all = day["pranks"].AsGodotDictionary();
        Godot.Collections.Dictionary? One(string id) => all.ContainsKey(id) ? all[id].AsGodotDictionary() : null;
        static string[] Lines(Godot.Collections.Dictionary d, string key) => d.ContainsKey(key) ? d[key].AsGodotArray().Select(x => x.AsString()).ToArray() : Array.Empty<string>();
        return new Pranks(
            One("find") is { } f ? new FindPrank(f["chance"].AsDouble(), f["times"].AsInt32(), f["gap_minutes"].AsDouble(), f["present_seconds"].AsDouble(),
                Lines(f, "props"), Lines(f, "say"), Lines(f, "reveal")) : null,
            One("crystal") is { } c ? new CrystalPrank(Lines(c, "say")) : null,
            One("shop") is { } s ? new ShopPrank(s["thing"].AsString(), s["price"].AsInt32(),
                new[] { "come", "open", "bought" }.ToDictionary(m => m, m => Lines(s, m))) : null)
        {
            Backwards = One("backwards") is { } b ? new BackwardsPrank(b["chance"].AsDouble(), b["times"].AsInt32(), b["gap_minutes"].AsDouble(), b["present_seconds"].AsDouble(),
                b["strolls"].AsInt32(), Lines(b, "start"), Lines(b, "middle"), Lines(b, "end")) : null,
        };
    }
}
