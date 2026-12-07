using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Platform;

/// <summary>One part of a window's interface: what kind it is ("edit", "group", "button", ...) and where it is on the desktop. Never a name or a text.</summary>
public readonly record struct UiElement(string Kind, int Left, int Top, int Width, int Height);

/// <summary>Knows where the parts of a program's window are (on Windows: through UI Automation, asked in the background).</summary>
public interface IElementLookup
{
    /// <summary>
    /// The parts of the window as last seen, placed for its bounds now. False while nothing is known yet; the lookup then finds
    /// out in the background and says so through its own change notice.
    /// </summary>
    bool TryGet(WindowId window, DesktopRect bounds, out IReadOnlyList<UiElement> elements);
}

/// <summary>
/// Ledges from data: `assets/data/app_surfaces.json` lists, per program, lines inside its window measured from the window's
/// own edges (`top` / `bottom`), or as the top edge of a part of the interface that is found by its kind and rough place
/// (`find`: the wide text field near the bottom, the small panel in the bottom-left corner). A found part follows the layout as
/// the user resizes panels; it needs an <see cref="IElementLookup"/>. A new program is a new entry in the file.
/// </summary>
public sealed partial class LedgeLayouts : ILedgeSource
{
    public const string Path = "res://assets/data/app_surfaces.json";

    /// <summary>A distance from one edge of the window: pixels, or a share of the window's width or height.</summary>
    readonly record struct Measure(float Value, bool Share)
    {
        public int Of(int extent) => Share ? (int)MathF.Round(extent * Value) : (int)Value;
    }

    sealed class Line
    {
        public string Id = "";
        public Measure Left, Right;               // in from the window's left and right edges
        public Measure Y;                         // down from the top edge, or up from the bottom one
        public bool FromBottom;
        public bool Quiet;
        public Find? Find;                        // instead of a fixed line: the top edge of the part this describes
        public int Raise;                         // a found part's ledge lies this many pixels above the part's own top edge
        public bool Span, SpanFromRight;          // a found part's ledge is only a stretch of its top edge:
        public Measure SpanInset, SpanWidth;      // so far in from that end of the part, so wide (a share = of the part's width)
    }

    /// <summary>Describes a part of the interface by kind and by limits on its place and size within the window.</summary>
    sealed class Find
    {
        public string Kind = "";
        public List<(string What, bool Max, Measure Limit)> Limits = new();
    }

    static readonly string[] Measured = { "left", "right", "top", "bottom", "width", "height" };

    /// <summary>Where the parts of windows are, for ledges given by `find`. Without one those ledges do not exist.</summary>
    public IElementLookup? Lookup { get; set; }

    sealed class App
    {
        public List<string> Programs = new();
        public int MinWidth, MinHeight;
        public List<Line> Lines = new();
    }

    readonly List<App> _apps = new();

    public int Count => _apps.Count;

    public static LedgeLayouts Load(string path = Path)
    {
        var layouts = new LedgeLayouts();
        using var f = FileAccess.Open(path, FileAccess.ModeFlags.Read);
        if (f == null) return layouts;
        return Parse(f.GetAsText());
    }

    public static LedgeLayouts Parse(string json)
    {
        var layouts = new LedgeLayouts();
        var parsed = Json.ParseString(json);
        if (parsed.VariantType != Variant.Type.Dictionary) return layouts;
        var d = parsed.AsGodotDictionary();
        if (!d.ContainsKey("apps")) return layouts;
        foreach (var a in d["apps"].AsGodotArray())
        {
            var ad = a.AsGodotDictionary();
            var app = new App
            {
                MinWidth = ad.ContainsKey("min_width") ? ad["min_width"].AsInt32() : 0,
                MinHeight = ad.ContainsKey("min_height") ? ad["min_height"].AsInt32() : 0,
            };
            if (ad.ContainsKey("programs")) foreach (var p in ad["programs"].AsGodotArray()) app.Programs.Add(p.AsString().ToLowerInvariant());
            if (ad.ContainsKey("ledges"))
                foreach (var l in ad["ledges"].AsGodotArray())
                {
                    var ld = l.AsGodotDictionary();
                    var fromBottom = ld.ContainsKey("bottom");
                    if (ld.ContainsKey("id") && ld.ContainsKey("find"))
                    {
                        var fd = ld["find"].AsGodotDictionary();
                        var find = new Find { Kind = fd.ContainsKey("kind") ? fd["kind"].AsString().ToLowerInvariant() : "" };
                        foreach (var what in Measured)
                        {
                            if (fd.ContainsKey("min_" + what)) find.Limits.Add((what, false, Read(fd["min_" + what])));
                            if (fd.ContainsKey("max_" + what)) find.Limits.Add((what, true, Read(fd["max_" + what])));
                        }
                        if (find.Kind.Length == 0) continue;
                        var found = new Line { Id = ld["id"].AsString(), Find = find, Raise = ld.ContainsKey("raise") ? ld["raise"].AsInt32() : 0, Quiet = ld.ContainsKey("quiet") && ld["quiet"].AsBool() };
                        if (ld.ContainsKey("span") && ld["span"].AsGodotDictionary() is { } sd && sd.ContainsKey("width"))
                        {
                            found.Span = true;
                            found.SpanFromRight = sd.ContainsKey("right");
                            found.SpanInset = sd.ContainsKey("right") ? Read(sd["right"]) : sd.ContainsKey("left") ? Read(sd["left"]) : default;
                            found.SpanWidth = Read(sd["width"]);
                        }
                        app.Lines.Add(found);
                        continue;
                    }
                    if (!ld.ContainsKey("id") || !(fromBottom || ld.ContainsKey("top"))) continue;
                    app.Lines.Add(new Line
                    {
                        Id = ld["id"].AsString(),
                        Left = ld.ContainsKey("left") ? Read(ld["left"]) : default,
                        Right = ld.ContainsKey("right") ? Read(ld["right"]) : default,
                        Y = Read(ld[fromBottom ? "bottom" : "top"]),
                        FromBottom = fromBottom,
                        Quiet = ld.ContainsKey("quiet") && ld["quiet"].AsBool(),
                    });
                }
            if (app.Programs.Count > 0 && app.Lines.Count > 0) layouts._apps.Add(app);
        }
        return layouts;
    }

    /// <summary>A number is pixels; a text ending in "%" is a share of the window ("50%").</summary>
    static Measure Read(Variant v)
    {
        if (v.VariantType == Variant.Type.String)
        {
            var s = v.AsString().Trim();
            if (s.EndsWith('%') && float.TryParse(s[..^1], System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out var pc))
                return new Measure(pc / 100f, true);
            return float.TryParse(s, System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out var px) ? new Measure(px, false) : default;
        }
        return new Measure(v.AsSingle(), false);
    }

    public void AddLedges(WindowId window, DesktopRect bounds, Func<WindowInfo> info, List<LedgeSpot> into)
    {
        if (_apps.Count == 0) return;
        var program = info().Program.ToLowerInvariant();
        if (program.Length == 0) return;
        foreach (var app in _apps)
        {
            if (!app.Programs.Contains(program) || bounds.Width < app.MinWidth || bounds.Height < app.MinHeight) continue;
            IReadOnlyList<UiElement>? parts = null;
            foreach (var line in app.Lines)
            {
                if (line.Find != null)
                {
                    if (Lookup == null) continue;
                    if (parts == null && !Lookup.TryGet(window, bounds, out parts)) break;      // not known yet: the lookup tells us when it is
                    if (Match(line.Find, parts!, bounds) is not { } part) continue;
                    var (left, width) = (part.Left, part.Width);
                    if (line.Span)
                    {
                        width = Math.Min(line.SpanWidth.Of(part.Width), part.Width);
                        var inset = Math.Clamp(line.SpanInset.Of(part.Width), 0, part.Width - width);
                        left = line.SpanFromRight ? part.Left + part.Width - inset - width : part.Left + inset;
                    }
                    into.Add(new LedgeSpot(line.Id, left, part.Top - line.Raise, width, line.Quiet));
                    continue;
                }
                var x1 = bounds.X + line.Left.Of(bounds.Width);
                var x2 = bounds.Right - line.Right.Of(bounds.Width);
                var y = line.FromBottom ? bounds.Bottom - line.Y.Of(bounds.Height) : bounds.Y + line.Y.Of(bounds.Height);
                into.Add(new LedgeSpot(line.Id, x1, y, x2 - x1, line.Quiet));
            }
        }
    }
}

public sealed partial class LedgeLayouts
{
    /// <summary>The widest part of the right kind that keeps within every limit, or null.</summary>
    static UiElement? Match(Find find, IReadOnlyList<UiElement> parts, DesktopRect b)
    {
        UiElement? best = null;
        foreach (var e in parts)
        {
            if (e.Kind != find.Kind || (best is { } have && have.Width >= e.Width)) continue;
            var ok = true;
            foreach (var (what, max, limit) in find.Limits)
            {
                var across = what is "left" or "right" or "width";
                var value = what switch
                {
                    "left" => e.Left - b.X,
                    "right" => b.Right - (e.Left + e.Width),
                    "top" => e.Top - b.Y,
                    "bottom" => b.Bottom - (e.Top + e.Height),
                    "width" => e.Width,
                    _ => e.Height,
                };
                var bound = limit.Of(across ? b.Width : b.Height);
                if (max ? value > bound : value < bound) { ok = false; break; }
            }
            if (ok) best = e;
        }
        return best;
    }
}

/// <summary>
/// Ledges put in by hand from the debug window: one line across a window at a share of its height, to watch her climb, hook
/// and stand inside a program that has no layout yet. They need no look at the program and last until switched off.
/// </summary>
public sealed class LedgeDebug : ILedgeSource
{
    readonly Dictionary<long, float> _lines = new();

    /// <summary>Puts a test ledge across the window (or takes it away again). Returns true if the window has one now.</summary>
    public bool Toggle(WindowId window, float share = 0.55f)
    {
        if (_lines.Remove(window.Value)) return false;
        _lines[window.Value] = share;
        return true;
    }

    public void AddLedges(WindowId window, DesktopRect bounds, Func<WindowInfo> info, List<LedgeSpot> into)
    {
        if (_lines.TryGetValue(window.Value, out var share))
            into.Add(new LedgeSpot("debug", bounds.X + 40, bounds.Y + (int)(bounds.Height * share), bounds.Width - 80));
    }
}
