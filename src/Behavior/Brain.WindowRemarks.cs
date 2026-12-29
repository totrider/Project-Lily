using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Lily.Chat;
using Lily.Platform;

namespace Lily.Behavior;

// What she says about a window: written by the language model when there is one and it can be spared, else one of the lines
// for that kind of window. Only reached once the contract lets her read titles (see Remark).
public partial class Brain
{
    /// <summary>Writes her remarks from the language model (null = lines from remarks.json only).</summary>
    public IRemarkWriter? Writer { get; set; }

    /// <summary>A remark is being written.</summary>
    public bool Composing => _composing != null;

    CancellationTokenSource? _composing;
    readonly Queue<string> _recentRemarks = new();
    const int RememberedRemarks = 6;

    void WindowRemark(WindowId id, WindowInfo info, double now, bool model)
    {
        // a game or a full-screen program keeps the computer to itself: no model then
        if (model && Writer is { Ready: true } && !_sensor.IsFullscreen(id) && !_remarks.IsGame(info.Program)
            && !_body.Listening && !_body.Napping && !_body.Asleep)
        {
            _ = Compose(info);
            return;
        }
        PlainRemark(info, now);
    }

    async Task Compose(WindowInfo info)
    {
        CancelComposing();
        var cancel = _composing = new CancellationTokenSource();
        var what = $"\"{info.Title}\" / {info.Program}";
        Decide($"{what}: thinking of something to say");
        var name = _remarks.Name(info).Name;
        var ask = new RemarkAsk(name.Length > 0 ? name : info.Title, info.Program, _remarks.ForWindow(info)?.What ?? "",
            Mischief, Names?.You ?? "big one");
        string? line = null;
        try { line = await Writer!.WriteAsync(ask, cancel.Token); }
        catch (Exception) { }                                                   // any trouble: her own lines
        if (_composing != cancel || cancel.IsCancellationRequested || !IsInstanceValid(this)) return;       // another window, the note, the end
        _composing = null;
        cancel.Dispose();
        if (WrappingUp || Active?.Allows("windows") != true) return;
        if (_bubble.Showing) { Decide($"{what}: something else is being said"); return; }
        var now = Godot.Time.GetTicksMsec() / 1000.0;
        if (line != null && !_recentRemarks.Contains(line) && _bubble.Fits(line) && Say(new[] { line }))
        {
            Spoke(line, now, $"{what}: written by the model");
            return;
        }
        PlainRemark(info, now);
    }

    void CancelComposing()
    {
        var c = _composing;
        _composing = null;
        c?.Cancel();
    }

    /// <summary>A line for this kind of window from remarks.json.</summary>
    void PlainRemark(WindowInfo info, double now)
    {
        var what = $"\"{info.Title}\" / {info.Program}";
        var rule = _remarks.ForWindow(info);
        var name = _remarks.Name(info).Name;
        var lines = Quotable(rule?.Say ?? _remarks.GenericWindow, name);
        if (lines.Length == 0) { Decide($"{what}: nothing to say"); return; }
        var fresh = lines.Where(l => !_recentRemarks.Contains(l)).ToArray();
        if (fresh.Length > 0) lines = fresh;
        // with something to quote, mostly quote it
        var quoting = lines.Where(l => l.Contains("{title}")).ToArray();
        if (quoting.Length > 0 && _rng.Randf() < 0.7) lines = quoting;
        var line = lines[_rng.RandiRange(0, lines.Length - 1)];
        if (Say(new[] { line }, name)) Spoke(line, now, $"{what}: {(rule == null ? "no rule, generic remark" : $"a line for {rule.What}")}");
    }

    /// <summary>The lines that can be said about something called <paramref name="name"/>: one that quotes it must have a
    /// name to quote, and fit in the bubble with the whole of it.</summary>
    string[] Quotable(IEnumerable<string> lines, string name) =>
        lines.Where(l => !l.Contains("{title}") || (name.Length > 0 && _bubble.Fits(l.Replace("{title}", name)))).ToArray();

    void Spoke(string line, double now, string decision)
    {
        _lastRemark = now;
        _recentRemarks.Enqueue(line);
        while (_recentRemarks.Count > RememberedRemarks) _recentRemarks.Dequeue();
        Decide(decision);
        Face("window");
    }
}
