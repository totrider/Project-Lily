using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;

namespace Lily.Behavior;

/// <summary>
/// What a window title says the user is doing, apart from the program's and the site's own names: "Budget.xlsx - Excel" is
/// about "Budget.xlsx", "A song - YouTube - Google Chrome" about "A song". The name is never shortened: a line that quotes it
/// either fits in her bubble whole, or she says one that does not quote it.
/// </summary>
public static class WindowName
{
    /// <param name="Name">The part worth quoting ("" = the title is only the program's own name).</param>
    /// <param name="Apps">The program's and site's names that were taken off, for telling what kind of window it is.</param>
    public readonly record struct Parts(string Name, string Apps);

    static readonly Regex Split = new(@"\s+[-\u2013\u2014|\u2022\u00b7]\s+");
    static readonly Regex LeadingMarks = new("^(\\s*(\\(\\d+\\+?\\)|[^\\p{L}\\p{N}\"'#@(\\[]+))+\\s*");       // "(3) ", "* ", a spinner
    static readonly Regex MorePages = new(@"\s+and \d+ more (pages?|tabs?)$", RegexOptions.IgnoreCase);
    static readonly Regex BracketPath = new(@"\s*\[[^\]]*[\\/][^\]]*\]");
    static readonly Regex Version = new(@"\s+v?\d+(\.\d+)*$");

    public static Parts Read(string title, string program, IReadOnlySet<string> apps)
    {
        var t = title.Replace("\u200b", "").Replace("{", "").Replace("}", "");
        t = BracketPath.Replace(t, "");
        t = LeadingMarks.Replace(t, "").Trim();
        var parts = Split.Split(t).Select(p => MorePages.Replace(p.Trim(), "")).Where(p => p.Length > 0).ToList();
        var taken = new List<string>();
        bool IsApp(string p) => p.Equals(program, StringComparison.OrdinalIgnoreCase) || apps.Contains(p.ToLowerInvariant())
            || apps.Contains(Version.Replace(p, "").ToLowerInvariant());
        while (parts.Count > 0 && IsApp(parts[^1])) { taken.Add(parts[^1]); parts.RemoveAt(parts.Count - 1); }
        while (parts.Count > 0 && IsApp(parts[0])) { taken.Add(parts[0]); parts.RemoveAt(0); }
        // an editor's "file - project": the file is what they are on
        var name = parts.Count > 1 && Regex.IsMatch(parts[0], @"^\S.*\.[A-Za-z0-9]{1,6}$") ? parts[0] : string.Join(" - ", parts);
        // a whole path says more about the computer than about what they are doing: its last part
        if (Regex.IsMatch(name, @"^([A-Za-z]:[\\/]|~?/)")) name = name.TrimEnd('\\', '/').Split('\\', '/')[^1];
        return new Parts(name.Trim(), string.Join(" ", taken));
    }
}
