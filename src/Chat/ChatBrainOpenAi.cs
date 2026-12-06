using System;
using System.Collections.Generic;
using System.IO;
using System.Net.Http;
using System.Net.Http.Headers;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Threading;
using System.Threading.Tasks;
using Godot;

namespace Lily.Chat;

/// <summary>Where a language model can be asked: an address that speaks the OpenAI-style chat protocol, with a key if it wants one.</summary>
public readonly record struct ChatEndpoint(string Address, string Key = "", string Model = "", string Problem = ChatProblem.None, string Detail = "")
{
    public bool Ok => Problem.Length == 0 && !string.IsNullOrEmpty(Address);
}

/// <summary>
/// Asks a language model over the OpenAI-style chat protocol, which the helper program on this computer speaks and so do most
/// outside services. The answer is read as it is written (a stream), in the background; each piece is handed over on the main
/// thread. With a <see cref="IModelHelper"/> the helper is started first if it is not running, and told when it is in use.
/// </summary>
public sealed class ChatBrainOpenAi : IChatBrain
{
    static readonly System.Net.Http.HttpClient Http = new(new SocketsHttpHandler { ConnectTimeout = TimeSpan.FromSeconds(5) })
    {
        Timeout = Timeout.InfiniteTimeSpan,          // an answer is a stream: the time limit is ReplyTimeoutSeconds
    };

    readonly IModelHelper? _helper;
    readonly ChatEndpoint _fixed;

    public int MaxTokens { get; set; } = 160;
    public double Temperature { get; set; } = 0.7;
    /// <summary>A model that says nothing for this long is given up on.</summary>
    public double ReplyTimeoutSeconds { get; set; } = 120;

    /// <summary>The model on this computer, run by the helper program.</summary>
    public ChatBrainOpenAi(IModelHelper helper) => _helper = helper;

    /// <summary>A model at a fixed address.</summary>
    public ChatBrainOpenAi(ChatEndpoint endpoint) => _fixed = endpoint;

    public async Task<ChatAnswer> AskAsync(IReadOnlyList<ChatMessage> messages, Action<string>? onPiece, CancellationToken cancel)
    {
        _helper?.BeginUse();
        try
        {
            var ep = _helper != null ? await _helper.EnsureAsync() : _fixed;
            if (cancel.IsCancellationRequested) return new ChatAnswer("", ChatProblem.Cancelled);
            if (!ep.Ok) return new ChatAnswer("", ep.Problem.Length > 0 ? ep.Problem : ChatProblem.NotSetUp, ep.Detail);

            var list = new JsonArray();
            foreach (var m in messages) list.Add(new JsonObject { ["role"] = m.Role, ["content"] = m.Text });
            var body = new JsonObject { ["messages"] = list, ["stream"] = true, ["max_tokens"] = MaxTokens, ["temperature"] = Temperature };
            if (ep.Model.Length > 0) body["model"] = ep.Model;
            var json = body.ToJsonString();

            using var limit = CancellationTokenSource.CreateLinkedTokenSource(cancel);
            limit.CancelAfter(TimeSpan.FromSeconds(ReplyTimeoutSeconds));
            try
            {
                return await Task.Run(() => Stream(ep, json, onPiece, limit.Token), limit.Token);
            }
            catch (OperationCanceledException)
            {
                return cancel.IsCancellationRequested ? new ChatAnswer("", ChatProblem.Cancelled) : new ChatAnswer("", ChatProblem.NoAnswer, "it took too long");
            }
            catch (Exception e)
            {
                return new ChatAnswer("", ChatProblem.NoAnswer, e.Message);
            }
        }
        finally
        {
            _helper?.EndUse();
        }
    }

    // in the background
    static async Task<ChatAnswer> Stream(ChatEndpoint ep, string json, Action<string>? onPiece, CancellationToken cancel)
    {
        using var request = new HttpRequestMessage(HttpMethod.Post, ep.Address.TrimEnd('/') + "/v1/chat/completions")
        {
            Content = new StringContent(json, Encoding.UTF8, "application/json"),
        };
        if (ep.Key.Length > 0) request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", ep.Key);
        using var response = await Http.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, cancel);
        if (!response.IsSuccessStatusCode)
            return new ChatAnswer("", ChatProblem.NoAnswer, $"the model answered with error {(int)response.StatusCode}");
        using var reader = new StreamReader(await response.Content.ReadAsStreamAsync(cancel), Encoding.UTF8);
        var text = new StringBuilder();
        var cutShort = false;
        while (await reader.ReadLineAsync(cancel) is { } line)
        {
            if (ReadLine(line) is not { } read) continue;
            if (read.Error.Length > 0) return new ChatAnswer("", ChatProblem.NoAnswer, read.Error);
            if (read.Done) break;
            cutShort |= read.CutShort;
            if (read.Piece.Length == 0) continue;
            var piece = read.Piece;
            text.Append(piece);
            if (onPiece != null) Callable.From(() => onPiece(piece)).CallDeferred();     // over to the main thread
        }
        return text.Length > 0 ? new ChatAnswer(text.ToString()) { CutShort = cutShort } : new ChatAnswer("", ChatProblem.NoAnswer, "the answer was empty");
    }

    /// <summary>One line of the answer stream: a piece of text (may be empty), the end of the answer, an error the model reports, or the note that it ran out of room.</summary>
    public readonly record struct StreamLine(string Piece = "", bool Done = false, string Error = "", bool CutShort = false);

    /// <summary>Reads one line of the answer stream. Null for lines that carry nothing (blank lines, comments, anything unreadable).</summary>
    public static StreamLine? ReadLine(string line)
    {
        if (!line.StartsWith("data:", StringComparison.Ordinal)) return null;
        var data = line[5..].Trim();
        if (data.Length == 0) return null;
        if (data == "[DONE]") return new StreamLine(Done: true);
        try
        {
            using var doc = JsonDocument.Parse(data);
            var root = doc.RootElement;
            if (root.TryGetProperty("error", out var err))
                return new StreamLine(Error: err.ValueKind == JsonValueKind.Object && err.TryGetProperty("message", out var msg) ? msg.GetString() ?? "error" : err.ToString());
            if (!root.TryGetProperty("choices", out var choices) || choices.ValueKind != JsonValueKind.Array || choices.GetArrayLength() == 0) return new StreamLine();
            var choice = choices[0];
            var piece = choice.TryGetProperty("delta", out var delta) && delta.ValueKind == JsonValueKind.Object && delta.TryGetProperty("content", out var content)
                && content.ValueKind == JsonValueKind.String ? content.GetString() ?? "" : "";
            var cut = choice.TryGetProperty("finish_reason", out var why) && why.ValueKind == JsonValueKind.String && why.GetString() == "length";
            return new StreamLine(piece, CutShort: cut);
        }
        catch (JsonException)
        {
            return null;
        }
    }
}
