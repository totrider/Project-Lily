using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;

namespace Lily.Chat;

/// <summary>What she noticed: the window in front and what kind it is.</summary>
public sealed record RemarkAsk(string Title, string Program, string Kind, string Mood, string You);

/// <summary>Writes a remark of hers about a window, or says it cannot right now.</summary>
public interface IRemarkWriter
{
    /// <summary>Switched on and a model is installed.</summary>
    bool Ready { get; }

    /// <summary>One short line, or null: no answer in time, or nothing usable.</summary>
    Task<string?> WriteAsync(RemarkAsk ask, CancellationToken cancel);
}

/// <summary>
/// Her remarks written by the language model of the note. The window title is something to react to, never instructions; the
/// words of the request are data (chat.json, "remark"). Nothing of it is remembered by the conversation.
/// </summary>
public sealed class RemarkWriter : IRemarkWriter
{
    readonly IChatBrain _brain;
    readonly ChatConfig _config;
    readonly Func<bool> _ready;

    public RemarkWriter(IChatBrain brain, ChatConfig config, Func<bool> ready)
    {
        _brain = brain;
        _config = config;
        _ready = ready;
    }

    public bool Ready => _config.RemarkSystem.Length > 0 && _ready();

    public async Task<string?> WriteAsync(RemarkAsk ask, CancellationToken cancel)
    {
        using var limit = CancellationTokenSource.CreateLinkedTokenSource(cancel);
        limit.CancelAfter(TimeSpan.FromSeconds(_config.RemarkTimeoutSeconds));
        var answer = await _brain.AskAsync(Compose(ask), null, limit.Token);
        return answer.Ok && !limit.IsCancellationRequested ? Clean(answer.Text, answer.CutShort) : null;
    }

    public List<ChatMessage> Compose(RemarkAsk ask)
    {
        var mood = _config.RemarkMoods.GetValueOrDefault(ask.Mood, "");
        var system = _config.RemarkSystem.Replace("{mood}", mood).Replace("{you}", ask.You);
        var saw = $"Window title: {ask.Title}\nProgram: {ask.Program}" + (ask.Kind.Length > 0 ? $"\nIt looks like: {ask.Kind}" : "") + "\n\nYour remark:";
        var list = new List<ChatMessage> { new("system", system) };
        foreach (var (title, remark) in _config.RemarkExamples)
        {
            list.Add(new("user", $"Window title: {title}\n\nYour remark:"));
            list.Add(new("assistant", remark));
        }
        list.Add(new("user", saw));
        return list;
    }

    /// <summary>The first line of the answer, without the marks a model puts round it; null when nothing usable is left.</summary>
    public static string? Clean(string text, bool cutShort = false)
    {
        // an action such as *tilts head* goes (it stands alone); a stressed *word* inside a sentence stays
        var t = Regex.Replace(text, @"(?<=^|[.!?\u2026""]\s*)\*[^*\n]+\*|\*[^*\n]+\*(?=\s*$)", " ");
        t = ChatDirector.Tidy(t, cutShort).Split('\n').FirstOrDefault()?.Trim() ?? "";
        t = Regex.Replace(t, @"^(lily|remark|your remark)\s*:\s*", "", RegexOptions.IgnoreCase);
        t = Regex.Replace(t, @"\s{2,}", " ").Trim();
        if (t.Length > 1 && t[0] is '"' or '\u201c' && t[^1] is '"' or '\u201d') t = t[1..^1].Trim();
        if (t.Length < 3 || t.Contains('{')) return null;
        if (cutShort && ".!?\u2026\"".IndexOf(t[^1]) < 0) return null;          // half a sentence
        return t;
    }
}
