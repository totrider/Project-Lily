using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;

namespace Lily.Chat;

/// <summary>One line of a conversation. Role: "system" (who she is), "user" or "assistant" (her).</summary>
public readonly record struct ChatMessage(string Role, string Text);

/// <summary>The kinds of trouble that can keep her from answering. The words for each are data (persona.json, "problems").</summary>
public static class ChatProblem
{
    public const string None = "";
    public const string NotSetUp = "not_set_up";             // neither the helper program nor a model is installed
    public const string ProgramMissing = "program_missing"; // a model is there but the helper program is gone (antivirus?)
    public const string ProgramBlocked = "program_blocked"; // the system refused to start it
    public const string ModelMissing = "model_missing";
    public const string DiedOnStart = "died_on_start";
    public const string StartTimeout = "start_timeout";
    public const string NoAnswer = "no_answer";
    public const string Cancelled = "cancelled";             // the user closed the window or asked something else: nothing to say
}

/// <summary>What came back: her words, or a problem (see <see cref="ChatProblem"/>) with a detail for the user (a path, an error text).</summary>
public sealed record ChatAnswer(string Text, string Problem = ChatProblem.None, string Detail = "")
{
    public bool Ok => Problem.Length == 0;

    /// <summary>The model ran out of room before it had finished: the text may end in the middle of a sentence.</summary>
    public bool CutShort { get; init; }
}

/// <summary>
/// Something that can write her answer: the language model on this computer, or (later, if the user chooses) an outside service.
/// The answer arrives in pieces through <paramref name="onPiece"/> (on the main thread) while it is written, and whole as the result.
/// </summary>
public interface IChatBrain
{
    Task<ChatAnswer> AskAsync(IReadOnlyList<ChatMessage> messages, Action<string>? onPiece, CancellationToken cancel);
}

/// <summary>A pretend brain for tests: no program, no network. Answers with <see cref="Reply"/> in pieces, or with a problem.</summary>
public sealed class ChatBrainFake : IChatBrain
{
    public string Reply = "hello. I am small.";
    /// <summary>When set and it gives an answer for these messages, that is the reply (to answer the look-up question differently).</summary>
    public Func<IReadOnlyList<ChatMessage>, string?>? ReplyFor;
    /// <summary>Every request, in order.</summary>
    public List<List<ChatMessage>> All = new();
    public string Problem = ChatProblem.None;
    public string Detail = "";
    public bool CutShort;
    public int Asked;
    public List<ChatMessage> LastMessages = new();

    /// <summary>When set, the answer waits until this is completed (to test a question asked while she is still thinking, and cancelling).</summary>
    public TaskCompletionSource? Hold;

    public async Task<ChatAnswer> AskAsync(IReadOnlyList<ChatMessage> messages, Action<string>? onPiece, CancellationToken cancel)
    {
        Asked++;
        LastMessages = messages.ToList();
        All.Add(LastMessages);
        var special = ReplyFor?.Invoke(messages);
        if (Hold != null) await Hold.Task;
        if (cancel.IsCancellationRequested) return new ChatAnswer("", ChatProblem.Cancelled);
        if (Problem.Length > 0) return new ChatAnswer("", Problem, Detail);
        var reply = special ?? Reply;
        foreach (var word in reply.Split(' ')) onPiece?.Invoke(word + " ");
        return new ChatAnswer(reply) { CutShort = CutShort };
    }
}
