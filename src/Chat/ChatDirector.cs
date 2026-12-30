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
    /// <summary>Where the facts of this answer were looked up ("Wikipedia: Boiled egg"), or "".</summary>
    public string Source { get; init; } = "";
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
    /// <summary>An answer she has ready for this question (a joke from her list), or null: then the language model is asked.</summary>
    public Func<string, string?>? Ready { get; set; }
    /// <summary>
    /// A line she puts in front of her answer to this question ("hi hungry, I'm Lily!"), or null. It shows at once and is not part of
    /// what the model remembers: a small model would start every answer that way.
    /// </summary>
    public Func<string, string?>? Opening { get; set; }
    /// <summary>How many earlier question-and-answer pairs she keeps in mind.</summary>
    public int HistoryTurns { get; set; } = 6;
    /// <summary>Longest question taken (characters); the rest is cut off.</summary>
    public int MaxQuestion { get; set; } = 600;

    /// <summary>Where she may look facts up before answering (null = nowhere), and whether the user lets her (their setting).</summary>
    public ILookup? Lookup { get; set; }
    public Func<bool> MayLookUp { get; set; } = () => false;
    /// <summary>What the model is told when it chooses the search words, and the words put before the passages it is given (chat.json, "lookup").</summary>
    public string LookupChooser { get; set; } = "";
    public string LookupIntro { get; set; } = "Looked up just now for this question:";
    /// <summary>The search words of the last question ("" = she looked nothing up), and what came back (null = nothing).</summary>
    public string LastLookupQuery { get; private set; } = "";
    public LookupFacts? LastLookup { get; private set; }
    /// <summary>Why the last look-up failed (no connection, the source refused), or "".</summary>
    public string LastLookupTrouble { get; private set; } = "";

    /// <summary>She is looking something up before she answers (the search words).</summary>
    public event Action<string>? LookingUp;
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
    public List<ChatMessage> Compose(string question, LookupFacts? found = null)
    {
        var list = new List<ChatMessage> { new("system", _persona.System(Mood(), You(), Now(), Facts?.Invoke())) };
        list.AddRange(_history);
        if (found is { Pieces.Count: > 0 })
        {
            // what was looked up goes right before the question (a small model heeds what is nearest); it is not remembered with it
            var b = new StringBuilder(LookupIntro).Append('\n');
            foreach (var p in found.Pieces)
                b.Append('[').Append(p.Title).Append(p.Section.Length > 0 ? ", " + p.Section : "").Append("] ").Append(p.Text).Append('\n');
            question = b.Append('\n').Append(question).ToString();
        }
        list.Add(new ChatMessage("user", question));
        return list;
    }

    /// <summary>
    /// The search words for this question, chosen by the model itself from the question and the last of the conversation
    /// (so "is he a villain?" finds the right he), or null when nothing needs looking up or looking up is off.
    /// </summary>
    async Task<string?> ChooseLookup(string question, CancellationToken cancel)
    {
        if (Lookup == null || !MayLookUp() || LookupChooser.Length == 0) return null;
        if (question.Split(' ', StringSplitOptions.RemoveEmptyEntries).Length < 3 && _history.Count == 0) return null;      // "hi", "thank you"
        var talk = new StringBuilder();
        foreach (var m in _history.Skip(Math.Max(0, _history.Count - 4)))
            talk.Append(m.Role == "user" ? "user: " : "assistant: ").Append(m.Text.Length > 300 ? m.Text[..300] : m.Text).Append('\n');
        var ask = (talk.Length > 0 ? "The conversation so far:\n" + talk + "\n" : "") + "The user's NEW message: " + question + "\n\nSearch words, or NONE:";
        var answer = await _brain.AskAsync(new[] { new ChatMessage("system", LookupChooser), new ChatMessage("user", ask) }, null, cancel);
        return answer.Ok ? SearchWords(answer.Text) : null;
    }

    /// <summary>The search words in what the model answered, or null: it said NONE, nothing, or rambled.</summary>
    public static string? SearchWords(string answer)
    {
        var line = answer.Replace("\r", "").Split('\n').Select(l => l.Trim()).FirstOrDefault(l => l.Length > 0) ?? "";
        var arrow = line.LastIndexOf("->", StringComparison.Ordinal);
        if (arrow >= 0) line = line[(arrow + 2)..];
        line = line.Trim().Trim('"', '\'', '`', '*', '.', ':', ' ');
        if (line.StartsWith("search words", StringComparison.OrdinalIgnoreCase)) line = line["search words".Length..].Trim(' ', ':');
        if (line.Length < 2 || line.Length > 60 || line.Split(' ').Length > 7) return null;
        return line.Contains("none", StringComparison.OrdinalIgnoreCase) ? null : line;
    }

    /// <summary>Asks her. Null if nothing was asked: an empty question, or she is still answering the last one.</summary>
    public async Task<ChatTurn?> Ask(string question)
    {
        question = question.Trim();
        if (question.Length > MaxQuestion) question = question[..MaxQuestion];
        if (question.Length == 0 || Busy) return null;
        if (Ready?.Invoke(question) is { } ready)
        {
            _turn++;
            Asked?.Invoke(question);
            LastLookupQuery = LastLookupTrouble = "";
            LastLookup = null;
            var told = new ChatTurn(question, Remember(question, ready));
            Face?.Invoke("chat_answer");
            Answered?.Invoke(told);
            return told;
        }
        var cancel = _cancel = new CancellationTokenSource();
        var turn = ++_turn;
        Asked?.Invoke(question);
        Face?.Invoke("chat_thinking");
        var opening = Opening?.Invoke(question) is { Length: > 0 } first ? first + "\n" : "";
        if (opening.Length > 0) Writing?.Invoke(opening.TrimEnd());
        var soFar = new StringBuilder();
        ChatAnswer answer;
        LookupFacts? found = null;
        LastLookupQuery = "";
        LastLookupTrouble = "";
        LastLookup = null;
        try
        {
            // first, if the user lets her: does this need looking up, and what does the shelf say? Any trouble there = she answers from her own head
            try
            {
                if (await ChooseLookup(question, cancel.Token) is { } words && turn == _turn && !cancel.IsCancellationRequested)
                {
                    LastLookupQuery = words;
                    LookingUp?.Invoke(words);
                    found = LastLookup = await Lookup!.FindAsync(words, question, cancel.Token);
                }
            }
            catch (Exception e) when (!cancel.IsCancellationRequested) { found = null; LastLookupTrouble = e.Message; }
            if (turn != _turn || cancel.IsCancellationRequested) throw new OperationCanceledException();
            answer = await _brain.AskAsync(Compose(question, found), piece =>
            {
                if (turn != _turn || cancel.IsCancellationRequested) return;      // a piece of an answer nobody waits for
                soFar.Append(piece);
                Writing?.Invoke(opening + soFar.ToString().TrimStart());
            }, cancel.Token);
        }
        catch (OperationCanceledException)
        {
            answer = new ChatAnswer("", ChatProblem.Cancelled);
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
            Remember(question, text);
            result = new ChatTurn(question, opening + text) { Source = found != null && Lookup != null ? Lookup.Name + ": " + string.Join("; ", found.Titles) : "" };
            Face?.Invoke("chat_answer");
        }
        else
        {
            var (say, hint) = _persona.Problem(answer.Problem, answer.Detail);
            result = new ChatTurn(question, opening + say, answer.Problem, hint);
            Face?.Invoke("chat_problem");
        }
        Answered?.Invoke(result);
        return result;
    }

    string Remember(string question, string answer)
    {
        _history.Add(new ChatMessage("user", question));
        _history.Add(new ChatMessage("assistant", answer));
        while (_history.Count > Math.Max(0, HistoryTurns) * 2) _history.RemoveRange(0, 2);
        return answer;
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
        return NoClosingOffer(NoGrovelling(t));
    }

    static readonly string[] Grovels = { "so sorry", "very sorry", "really sorry", "terribly sorry", "forgive me", "i apologize", "i apologise", "my apologies",
        "sorry i ", "sorry for ", "should have remembered", "be mad at me", "be cross with me", "so embarrassed", "embarrassing", "more careful", "little brain", "kobold brain", "my memory is", "my memory isn",
        "confused", "head is spinning", "mixed up", "glad you corrected", "carried away" };

    /// <summary>
    /// Leaves out short sentences that only beg pardon ("i am so, so sorry.", "please forgive me."): a small model piles them up
    /// when it is corrected, instead of answering. A plain "sorry, let me try again" stays, and so does an answer that is nothing else.
    /// </summary>
    static string NoGrovelling(string t)
    {
        var kept = new StringBuilder(t.Length);
        var from = 0;
        for (var i = 0; i <= t.Length; i++)
        {
            var end = i == t.Length || (".!?".IndexOf(t[i]) >= 0 && (i + 1 == t.Length || char.IsWhiteSpace(t[i + 1]))) || t[i] == '\n';
            if (!end) continue;
            var to = Math.Min(t.Length, i + 1);
            var sentence = t[from..to];
            var plain = sentence.ToLowerInvariant().Replace(",", "").Replace("so so ", "so ").Replace("\u2019", "'");
            var words = plain.Split(' ', StringSplitOptions.RemoveEmptyEntries).Length;
            if (!(words <= 14 && Grovels.Any(plain.Contains))) kept.Append(sentence);
            from = to;
        }
        var result = kept.ToString().Replace("  ", " ").Trim();
        return result.Length > 0 ? result : t;
    }

    static readonly string[] Offers = { "do you want", "would you like", "shall i", "should i", "want me to", "do you need", "can i tell you", "is there anything" };

    /// <summary>
    /// Leaves off a last sentence that only offers more or asks the user on ("would you like me to...?"): a small model adds
    /// one to nearly every answer whatever it is told, and it makes her pushy. An answer that is nothing but such a question stays.
    /// </summary>
    static string NoClosingOffer(string t)
    {
        if (t.Length == 0 || t[^1] != '?') return t;
        var start = t.LastIndexOfAny(new[] { '.', '!', '?', '\n' }, t.Length - 2) + 1;
        if (start <= 0) return t;                                  // the whole answer is the question
        var last = t[start..].TrimStart().ToLowerInvariant();
        foreach (var o in new[] { "or ", "and ", "so, ", "so ", "but " }) if (last.StartsWith(o)) last = last[o.Length..];
        return Offers.Any(last.StartsWith) ? t[..start].TrimEnd() : t;
    }
}

/// <summary>What the debug window's 'Chat' buttons do; each answers with a line saying what happened. Filled in by the app.</summary>
public sealed class ChatDebug
{
    /// <summary>Opens the note and asks her this.</summary>
    public Func<string, string>? Ask;
    public Func<string>? Open, Status, Start, Stop, SwitchUse, Forget, SwitchLookup, LastLookup, Setup, Rehearse;
}
