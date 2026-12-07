using System;
using System.Collections.Generic;
using System.Linq;
using System.Net.Http;
using System.Text.Json;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;

namespace Lily.Chat;

/// <summary>One passage that was looked up: the article it is from, the section inside it ("" = its opening), and the words.</summary>
public readonly record struct LookupPiece(string Title, string Section, string Text);

/// <summary>What a look-up brought back for some search words.</summary>
public sealed record LookupFacts(string Query, IReadOnlyList<LookupPiece> Pieces)
{
    /// <summary>The articles the passages are from, each once, in order.</summary>
    public IEnumerable<string> Titles => Pieces.Select(p => p.Title).Distinct();
}

/// <summary>
/// Somewhere facts can be looked up before she answers (an encyclopedia). Only the search words leave the computer, and only
/// when the user has switched looking-up on. Null = nothing useful was found, or the source could not be reached.
/// </summary>
public interface ILookup
{
    /// <summary>The source's name, as shown under an answer ("Wikipedia").</summary>
    string Name { get; }

    /// <summary><paramref name="question"/> (the user's own words) only helps to choose the passages; it is not sent anywhere.</summary>
    Task<LookupFacts?> FindAsync(string query, string question, CancellationToken cancel);
}

/// <summary>A pretend source for tests: no network. Answers from <see cref="Pages"/> (search words -> article), counts what it was asked.</summary>
public sealed class LookupFake : ILookup
{
    public string Name => "the fake shelf";
    public readonly Dictionary<string, (string Title, string Text)> Pages = new(StringComparer.OrdinalIgnoreCase);
    public readonly List<string> Asked = new();
    public bool Fails;

    public Task<LookupFacts?> FindAsync(string query, string question, CancellationToken cancel)
    {
        Asked.Add(query);
        if (Fails) throw new HttpRequestException("no network in the fake");
        if (!Pages.TryGetValue(query, out var page)) return Task.FromResult<LookupFacts?>(null);
        var pieces = LookupWikipedia.Pick(new[] { page }, query, question, 1600);
        return Task.FromResult(pieces.Count > 0 ? new LookupFacts(query, pieces) : null);
    }
}

/// <summary>
/// Looks things up in Wikipedia through its public interface (no key, no account): a search for the words, then the plain
/// text of the best article, of which only the passages that fit the question are kept (articles are long, her
/// working memory is small). Runs in the background; nothing is kept on disk, the last few articles stay in memory.
/// </summary>
public sealed class LookupWikipedia : ILookup
{
    static readonly HttpClient Http = MakeClient();

    static HttpClient MakeClient()
    {
        var c = new HttpClient(new SocketsHttpHandler { ConnectTimeout = TimeSpan.FromSeconds(4) }) { Timeout = TimeSpan.FromSeconds(8) };
        c.DefaultRequestHeaders.UserAgent.ParseAdd("LilyDesktopCompanion/0.1 (desktop companion; looks up one article when asked a question)");
        return c;
    }

    readonly Dictionary<string, List<(string Title, string Text)>> _seen = new(StringComparer.OrdinalIgnoreCase);      // articles read this run, by search words

    public string Name => "Wikipedia";
    /// <summary>Address of the encyclopedia's interface.</summary>
    public string Api { get; set; } = "https://en.wikipedia.org/w/api.php";
    /// <summary>How many of the found articles are read (the passages are chosen among all of them).</summary>
    public int Articles { get; set; } = 1;
    /// <summary>About how many characters of passages she is given.</summary>
    public int Budget { get; set; } = 1600;

    public async Task<LookupFacts?> FindAsync(string query, string question, CancellationToken cancel)
    {
        query = query.Trim();
        if (query.Length == 0) return null;
        if (!_seen.TryGetValue(query, out var pages))
        {
            pages = await Task.Run(() => Fetch(query, cancel), cancel);
            if (_seen.Count > 12) _seen.Clear();
            _seen[query] = pages;                    // a follow-up about the same thing reads the same article again without asking for it
        }
        var pieces = Pick(pages, query, question, Budget);
        return pieces.Count > 0 ? new LookupFacts(query, pieces) : null;
    }

    // in the background
    async Task<List<(string Title, string Text)>> Fetch(string query, CancellationToken cancel)
    {
        // one request per article: the search and the text of its best hit together (the encyclopedia shuts out a client that asks in bursts)
        var pages = new List<(string Title, string Text)>();
        for (var offset = 0; offset < Math.Max(1, Articles) + 1 && pages.Count < Math.Max(1, Articles); offset++)
        {
            using var doc = await Get($"{Api}?action=query&generator=search&gsrlimit=1&gsroffset={offset}&prop=extracts&explaintext=1&redirects=1&format=json&formatversion=2&gsrsearch={Uri.EscapeDataString(query)}", cancel);
            if (!doc.RootElement.TryGetProperty("query", out var q) || !q.TryGetProperty("pages", out var list)) break;      // nothing (more) was found
            foreach (var page in list.EnumerateArray())
            {
                var title = page.TryGetProperty("title", out var t) ? t.GetString() ?? "" : "";
                var text = page.TryGetProperty("extract", out var e) ? e.GetString() ?? "" : "";
                if (text.Length < 200 || title.Contains("(disambiguation)")) continue;
                if (text.AsSpan(0, Math.Min(300, text.Length)).Contains("may refer to", StringComparison.OrdinalIgnoreCase)) continue;      // a list of meanings, not an article
                pages.Add((title, text));
            }
        }
        return pages;
    }

    DateTime _waitUntil = DateTime.MinValue;       // told "too many requests": she asks nothing until then

    async Task<JsonDocument> Get(string address, CancellationToken cancel)
    {
        if (DateTime.UtcNow < _waitUntil) throw new HttpRequestException($"the encyclopedia asked her to wait {(int)(_waitUntil - DateTime.UtcNow).TotalSeconds + 1} more seconds");
        using var response = await Http.GetAsync(address, cancel);
        if ((int)response.StatusCode == 429)
        {
            var wait = response.Headers.RetryAfter?.Delta ?? TimeSpan.FromSeconds(60);
            _waitUntil = DateTime.UtcNow + (wait < TimeSpan.FromMinutes(10) ? wait : TimeSpan.FromMinutes(10));
            throw new HttpRequestException($"the encyclopedia is busy and asked her to wait {(int)wait.TotalSeconds} seconds");
        }
        response.EnsureSuccessStatusCode();
        return JsonDocument.Parse(await response.Content.ReadAsStringAsync(cancel));
    }

    // ---- choosing the passages ----

    static readonly HashSet<string> Small = new(("the a an of in on at to for and or but is are was were be been do does did how what who whom whose which when where why "
        + "with from by as it its this that these those i you he she they we me my your his her their our not no yes if then than so can could would should will "
        + "about into over have has had there here very much many more most some any just also really one like best tell know think").Split(' '));
    static readonly string[] Ends = { "see also", "references", "external links", "notes", "further reading", "bibliography", "sources", "citations", "footnotes" };
    static readonly Regex HeadingLine = new(@"^(=+)\s*(.+?)\s*=+$", RegexOptions.Compiled);

    static IEnumerable<string> Words(string text)
    {
        var start = -1;
        for (var i = 0; i <= text.Length; i++)
        {
            var letter = i < text.Length && (char.IsLetterOrDigit(text[i]) || text[i] == '\'');
            if (letter) { if (start < 0) start = i; continue; }
            if (start < 0) continue;
            var w = text[start..i].ToLowerInvariant().Trim('\'');
            start = -1;
            if (w.EndsWith("'s")) w = w[..^2];
            if (w.Length > 3 && w.EndsWith('s') && !w.EndsWith("ss")) w = w[..^1];      // villains = villain
            if (w.Length > 0) yield return w;
        }
    }

    static string CutAtSentence(string text, int limit)
    {
        if (text.Length <= limit) return text;
        var cut = text.LastIndexOf(". ", limit, StringComparison.Ordinal);
        return cut > limit / 3 ? text[..(cut + 1)] : text[..limit].TrimEnd() + "...";
    }

    /// <summary>
    /// Of the articles' text, the passages worth giving her: the opening of the first article (when it is about what was
    /// searched), then the paragraphs that hold the rarest of the searched words (a word in every paragraph says little; one
    /// that names a section counts extra), within about <paramref name="budget"/> characters. Words of the user's own question count half.
    /// </summary>
    public static List<LookupPiece> Pick(IEnumerable<(string Title, string Text)> pages, string query, string question, int budget)
    {
        var weight = new Dictionary<string, double>();
        foreach (var w in Words(question)) if (!Small.Contains(w) && w.Length > 2) weight[w] = 0.5;
        foreach (var w in Words(query)) if (!Small.Contains(w) && w.Length > 1) weight[w] = 1;

        var paras = new List<(string Title, string Section, string Text, HashSet<string> Has, HashSet<string> Head, bool Opening)>();
        foreach (var (title, text) in pages)
        {
            var section = "";
            var top = "";
            var first = true;
            var done = false;
            foreach (var raw in text.Replace("\r", "").Split('\n'))
            {
                var line = raw.Trim();
                if (line.Length == 0 || done) continue;
                if (HeadingLine.Match(line) is { Success: true } h)
                {
                    var name = h.Groups[2].Value;
                    if (h.Groups[1].Length <= 2) { top = name; section = name; if (Ends.Contains(name.ToLowerInvariant())) done = true; }
                    else section = name;
                    continue;
                }
                if (line.Length < 60) continue;                       // list crumbs and captions
                var head = new HashSet<string>(Words(section).Concat(first ? Words(title) : Enumerable.Empty<string>()));
                paras.Add((title, section, line, new HashSet<string>(Words(line)), head, first));
                first = false;
            }
            _ = top;
        }
        if (paras.Count == 0) return new List<LookupPiece>();

        var rare = new Dictionary<string, double>();
        foreach (var w in weight.Keys)
        {
            var df = paras.Count(p => p.Has.Contains(w));
            rare[w] = Math.Log(1 + paras.Count / (1.0 + df));
        }
        double Score(int i)
        {
            var p = paras[i];
            var s = 0.0;
            foreach (var (w, k) in weight)
            {
                if (p.Has.Contains(w)) s += k * rare[w];
                if (p.Head.Contains(w)) s += 1.5 * k * rare[w];
            }
            return s;
        }

        var chosen = new List<int>();
        var used = 0;
        void Take(int i, int limit)
        {
            if (chosen.Contains(i) || used >= budget) return;
            var room = Math.Min(limit, budget - used);
            if (room < 120) return;
            chosen.Add(i);
            used += Math.Min(room, paras[i].Text.Length);
        }
        if (paras[0].Head.Overlaps(weight.Keys)) Take(0, 380);       // what the thing is, in the article's own first words
        // only passages that come near the best one: a paragraph that merely shares a common word with the question is padding
        var scored = Enumerable.Range(0, paras.Count).Select(i => (i, s: Score(i))).Where(x => x.s > 0).OrderByDescending(x => x.s).ThenBy(x => x.i).ToList();
        foreach (var (i, sc) in scored)
            if (sc >= scored[0].s * 0.45 && chosen.Count < 5) Take(i, 650);
        if (chosen.Count == 0) Take(0, 500);

        var left = budget;
        var pieces = new List<LookupPiece>();
        foreach (var i in chosen.OrderBy(i => i))
        {
            var p = paras[i];
            var text = CutAtSentence(p.Text, Math.Min(i == 0 && chosen.Count > 1 ? 380 : 650, left));
            left -= text.Length;
            pieces.Add(new LookupPiece(p.Title, p.Section, text));
        }
        return pieces;
    }
}
