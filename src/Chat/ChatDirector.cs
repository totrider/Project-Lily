using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading;
using System.Threading.Tasks;

namespace Lily.Chat;

/// <summary>One finished exchange: what she answered, or what she says about the problem and the plain hint for the user.</summary>
public sealed record ChatTurn(string Question, string Answer, string Problem = ChatProblem.None, string Hint = "")
{
    public bool Ok => Problem.Length == 0;
}

/// <summary>
/// One conversation with her. Builds what the language model is given (who she is, her mood, the moment, the last few
/// questions and answers), asks the brain, passes the answer on as it is written, and keeps the conversation in memory only:
/// nothing is saved, and <see cref="Forget"/> empties it. One question at a time; closing the window cancels the one in the air.
/// </summary>
public sealed class ChatDirector
{
    readonly IChatBrain _brain;
    readonly Persona _persona;
    readonly List<ChatMessage> _history = new();      // user, assistant, user, assistant ...
    CancellationTokenSource? _cancel;
    int _turn;

    /// <summary>Her mischief choice, or <see cref="Persona.Unsigned"/> while the contract is not signed.</summary>
    public Func<string> Mood { get; set; } = () => Persona.Unsigned;
    /// <summary>What she calls the user.</summary>
    public Func<string> You { get; set; } = () => "big one";
    public Func<DateTime> Now { get; set; } = () => DateTime.Now;
    /// <summary>What she is told about the moment (the window in front, the weather ...). The caller hands over only what the contract allows.</summary>
    public Func<IEnumerable<string>>? Facts { get; set; }
    /// <summary>Gives her the face of a moment: "chat_thinking", "chat_answer", "chat_problem" (faces.json).</summary>
    public Action<string>? Face { get; set; }
    /// <summary>How many earlier question-and-answer pairs she keeps in mind.</summary>
    public int HistoryTurns { get; set; } = 6;
    /// <summary>Longest question taken (characters); the rest is cut off.</summary>
    public int MaxQuestion { get; set; } = 600;

    /// <summary>A question was taken (the question).</summary>
    public event Action<string>? Asked;
    /// <summary>Her answer so far, while it is being written.</summary>
    public event Action<string>? Writing;
    /// <summary>The exchange is over: answered, or a problem. Not raised for a cancelled question.</summary>
    public event Action<ChatTurn>? Answered;

    public bool Busy => _cancel != null;
    public IReadOnlyList<ChatMessage> History => _history;

    public ChatDirector(IChatBrain brain, Persona persona)
    {
        _brain = brain;
        _persona = persona;
    }

    /// <summary>What the model is given for this question: who she is now, the remembered exchanges, the question.</summary>
    public List<ChatMessage> Compose(string question)
    {
        var list = new List<ChatMessage> { new("system", _persona.System(Mood(), You(), Now(), Facts?.Invoke())) };
        list.AddRange(_history);
        list.Add(new ChatMessage("user", question));
        return list;
    }

    /// <summary>Asks her. Null if nothing was asked: an empty question, or she is still answering the last one.</summary>
    public async Task<ChatTurn?> Ask(string question)
    {
        question = question.Trim();
        if (question.Length > MaxQuestion) question = question[..MaxQuestion];
        if (question.Length == 0 || Busy) return null;
        var cancel = _cancel = new CancellationTokenSource();
        var turn = ++_turn;
        Asked?.Invoke(question);
        Face?.Invoke("chat_thinking");
        var soFar = new StringBuilder();
        ChatAnswer answer;
        try
        {
            answer = await _brain.AskAsync(Compose(question), piece =>
            {
                if (turn != _turn || cancel.IsCancellationRequested) return;      // a piece of an answer nobody waits for
                soFar.Append(piece);
                Writing?.Invoke(soFar.ToString().TrimStart());
            }, cancel.Token);
        }
        catch (Exception e)
        {
            answer = new ChatAnswer("", ChatProblem.NoAnswer, e.Message);
        }
        var cancelled = cancel.IsCancellationRequested || turn != _turn;
        if (_cancel == cancel) _cancel = null;
        cancel.Dispose();
        if (cancelled || answer.Problem == ChatProblem.Cancelled) return null;

        ChatTurn result;
        if (answer.Ok)
        {
            var text = Tidy(answer.Text, answer.CutShort);
            _history.Add(new ChatMessage("user", question));
            _history.Add(new ChatMessage("assistant", text));
            while (_history.Count > Math.Max(0, HistoryTurns) * 2) _history.RemoveRange(0, 2);
            result = new ChatTurn(question, text);
            Face?.Invoke("chat_answer");
        }
        else
        {
            var (say, hint) = _persona.Problem(answer.Problem, answer.Detail);
            result = new ChatTurn(question, say, answer.Problem, hint);
            Face?.Invoke("chat_problem");
        }
        Answered?.Invoke(result);
        return result;
    }

    /// <summary>Drops the question in the air (the window was closed). Nothing of it is remembered.</summary>
    public void Cancel()
    {
        if (_cancel == null) return;
        _turn++;
        var c = _cancel;
        _cancel = null;
        try { c.Cancel(); } catch (ObjectDisposedException) { }
    }

    /// <summary>Forgets the conversation.</summary>
    public void Forget()
    {
        Cancel();
        _history.Clear();
    }

    /// <summary>Leaves out emoji and other little pictures (the note is ink on paper), and the gap they leave.</summary>
    static string NoPictures(string text)
    {
        var b = new StringBuilder(text.Length);
        foreach (var rune in text.EnumerateRunes())
        {
            var kind = System.Text.Rune.GetUnicodeCategory(rune);
            if (rune.Value >= 0x1F000 || rune.Value is 0xFE0F or 0x200D || kind == System.Globalization.UnicodeCategory.OtherSymbol
                || rune.Value is >= 0x2600 and <= 0x27BF) continue;
            b.Append(rune.ToString());
        }
        return b.ToString().Replace("  ", " ").Replace(" \n", "\n");
    }

    /// <summary>
    /// Cleans an answer up: no quotation marks around the whole of it, no blank lines, and if the model ran out of room
    /// (<paramref name="cutShort"/>) the unfinished sentence at the end is left off.
    /// </summary>
    public static string Tidy(string text, bool cutShort = false)
    {
        // The note shows plain text: the marks a model puts round code and stressed words (``` fences, `ticks`, *stars*) are left off.
        var lines = text.Replace("\r", "").Replace("`", "").Replace("*", "").Split('\n').Select(l => l.Trim())
            .Where(l => l.Length > 0 && !l.Equals("python", StringComparison.OrdinalIgnoreCase));
        var t = NoPictures(string.Join("\n", lines)).Trim();
        if (t.Length >= 2 && t[0] == '"' && t[^1] == '"' && t.IndexOf('"', 1) == t.Length - 1) t = t[1..^1].Trim();
        const string ends = ".!?)\u2026";
        if (cutShort && t.Length > 0 && ends.IndexOf(t[^1]) < 0)
        {
            var cut = t.LastIndexOfAny(ends.ToCharArray());
            if (cut > 0) t = t[..(cut + 1)];
        }
        return t;
    }
}

/// <summary>What the debug window's 'Chat' buttons do; each answers with a line saying what happened. Filled in by the app.</summary>
public sealed class ChatDebug
{
    /// <summary>Opens the note and asks her this.</summary>
    public Func<string, string>? Ask;
    public Func<string>? Status, Start, Stop, SwitchUse, Forget;
}
