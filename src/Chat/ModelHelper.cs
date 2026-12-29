using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.Sockets;
using System.Threading.Tasks;
using Godot;
using Lily.Platform;

namespace Lily.Chat;

/// <summary>The hidden program that runs the language model on this computer.</summary>
public interface IModelHelper : IDisposable
{
    /// <summary>Starts the helper if it is not running and completes when it can be asked (or says why it cannot).</summary>
    Task<ChatEndpoint> EnsureAsync();

    /// <summary>A question is being answered: the helper is not stopped for being idle meanwhile.</summary>
    void BeginUse();

    /// <summary>The answer is done: from now the idle time counts.</summary>
    void EndUse();

    void Stop();

    bool Running { get; }

    /// <summary>There is a helper program and a model to start, and the last start did not fail.</summary>
    bool Installed { get; }

    /// <summary>For the debug window: what the helper is doing, in words.</summary>
    string Status { get; }
}

/// <summary>
/// Runs llama.cpp's server as a hidden program beside the game. It is started when she is first asked something and stopped
/// after some idle minutes, so it costs nothing while nobody talks with her. It listens only on this computer (127.0.0.1), on
/// a free port, and wants a key that is made up anew at every start, so no other program or web page can use it. "Ready" is
/// read from the helper's own output; nothing here polls. The helper is tied to her life (<see cref="ProcessTether"/>).
/// Folder layout: "vulkan/llama-server.exe" (graphics card; it can also run on the processor), optionally "cpu/llama-server.exe",
/// and "models/*.gguf".
/// </summary>
public sealed class ModelHelper : IModelHelper
{
    readonly ChatSettings _settings;
    readonly ChatConfig _config;
    Process? _process;
    Task<ChatEndpoint>? _starting;
    TaskCompletionSource<ChatEndpoint>? _pendingReady;   // a start that has not said "ready" yet
    ChatEndpoint _ready;
    int _uses, _idleTicket;
    readonly List<string> _tail = new();             // the helper's last lines (filled on its reader threads)

    /// <summary>The last start had to fall back from the graphics card to the processor.</summary>
    public bool FellBack { get; private set; }

    /// <summary>What went wrong at the last start ("" if nothing).</summary>
    public string LastProblem { get; private set; } = "";

    public ModelHelper(ChatSettings settings, ChatConfig config)
    {
        _settings = settings;
        _config = config;
    }

    public bool Running => _process is { HasExited: false } && _ready.Ok;

    public bool Installed => LastProblem.Length == 0 && FindModel() != null && (File.Exists(Program("vulkan")) || File.Exists(Program("cpu")));

    public string Status =>
        _starting != null ? "the helper program is starting"
        : Running ? $"the helper program runs ({(FellBack || _settings.Use == ChatSettings.Processor ? "processor" : "graphics card")}, {Path.GetFileName(FindModel() ?? "?")})"
        : LastProblem.Length > 0 ? $"the helper program is not running: {LastProblem}"
        : "the helper program is not running (it starts when she is asked something)";

    string Program(string kind) => Path.Combine(_settings.Folder, kind, OperatingSystem.IsWindows() ? "llama-server.exe" : "llama-server");

    string ModelsFolder => Path.Combine(_settings.Folder, "models");

    /// <summary>The chosen model file, or the first one in the models folder; null if there is none.</summary>
    public string? FindModel()
    {
        try
        {
            if (!Directory.Exists(ModelsFolder)) return null;
            if (_settings.Model.Length > 0)
            {
                var chosen = Path.Combine(ModelsFolder, _settings.Model);
                if (File.Exists(chosen)) return chosen;
            }
            return Directory.EnumerateFiles(ModelsFolder, "*.gguf").OrderBy(f => f, StringComparer.OrdinalIgnoreCase).FirstOrDefault();
        }
        catch (Exception)
        {
            return null;
        }
    }

    public async Task<ChatEndpoint> EnsureAsync()
    {
        if (Running) return _ready;
        if (_starting != null) return await _starting;
        _starting = Start();
        try { return await _starting; }
        finally { _starting = null; }
    }

    async Task<ChatEndpoint> Start()
    {
        StopProcess();
        FellBack = false;
        var result = await StartChecked();
        LastProblem = result.Ok ? "" : result.Problem;
        _ready = result.Ok ? result : default;
        if (result.Ok && _uses == 0) ArmIdleStop();
        return result;
    }

    async Task<ChatEndpoint> StartChecked()
    {
        var graphicsProgram = Program("vulkan");
        var processorProgram = File.Exists(Program("cpu")) ? Program("cpu") : graphicsProgram;
        var model = FindModel();
        var anyProgram = File.Exists(graphicsProgram) || File.Exists(processorProgram);
        if (!anyProgram && model == null) return Trouble(ChatProblem.NotSetUp, _settings.Folder);
        if (model == null) return Trouble(ChatProblem.ModelMissing, ModelsFolder);
        var onGraphics = _settings.Use != ChatSettings.Processor && File.Exists(graphicsProgram);
        var program = onGraphics ? graphicsProgram : processorProgram;
        if (!File.Exists(program)) return Trouble(ChatProblem.ProgramMissing, program);

        var result = await StartOnce(program, model, onGraphics);
        if (!result.Ok && onGraphics && result.Problem == ChatProblem.DiedOnStart && File.Exists(processorProgram))
        {
            // the graphics card could not take it (no driver, no memory left): once more on the processor
            var again = await StartOnce(processorProgram, model, false);
            if (again.Ok) { FellBack = true; return again; }
        }
        return result;
    }

    static ChatEndpoint Trouble(string problem, string detail) => new("", Problem: problem, Detail: detail);

    Task<ChatEndpoint> StartOnce(string program, string model, bool onGraphics)
    {
        var port = FreePort();
        var key = Guid.NewGuid().ToString("N");
        var info = new ProcessStartInfo(program)
        {
            UseShellExecute = false, CreateNoWindow = true,
            RedirectStandardOutput = true, RedirectStandardError = true,
            WorkingDirectory = Path.GetDirectoryName(program) ?? "",
        };
        void Arg(params string[] a) { foreach (var x in a) info.ArgumentList.Add(x); }
        Arg("-m", model, "--host", "127.0.0.1", "--port", port.ToString(), "--api-key", key);
        Arg("-c", _config.Context.ToString(), "-ngl", onGraphics ? "99" : "0");
        // on the processor: half the cores are as fast as all of them (memory is the limit) and keep the computer cooler and quieter
        if (!onGraphics) Arg("-t", Math.Max(2, System.Environment.ProcessorCount / 2).ToString());
        Arg(_config.ExtraArgs);

        var ready = new TaskCompletionSource<ChatEndpoint>();
        _pendingReady = ready;
        var endpoint = new ChatEndpoint($"http://127.0.0.1:{port}", key);
        var p = new Process { StartInfo = info, EnableRaisingEvents = true };
        lock (_tail) _tail.Clear();

        void OnLine(object _, DataReceivedEventArgs a)                     // on the helper's reader threads
        {
            if (string.IsNullOrEmpty(a.Data)) return;
            lock (_tail) { _tail.Add(a.Data); if (_tail.Count > 6) _tail.RemoveAt(0); }
            if (a.Data.Contains(_config.ReadyText, StringComparison.OrdinalIgnoreCase))
                Callable.From(() => ready.TrySetResult(endpoint)).CallDeferred();
        }
        p.OutputDataReceived += OnLine;
        p.ErrorDataReceived += OnLine;
        p.Exited += (_, _) => Callable.From(() => Exited(p, ready)).CallDeferred();

        try
        {
            p.Start();
        }
        catch (Win32Exception e)
        {
            p.Dispose();
            // 2 = not found; 5 = access denied; 225 / 226 = an antivirus holds or removed the file
            return Task.FromResult(Trouble(e.NativeErrorCode == 2 ? ChatProblem.ProgramMissing : ChatProblem.ProgramBlocked, program));
        }
        catch (Exception e)
        {
            p.Dispose();
            return Task.FromResult(Trouble(ChatProblem.DiedOnStart, e.Message));
        }
        _process = p;
        ProcessTether.Attach(p);
        try { p.PriorityClass = ProcessPriorityClass.BelowNormal; } catch (Exception) { }   // a game in front keeps its share
        p.BeginOutputReadLine();
        p.BeginErrorReadLine();

        if (Engine.GetMainLoop() is SceneTree tree)
            tree.CreateTimer(_config.StartTimeoutSeconds, true, false, true).Timeout += () =>
            {
                if (ready.TrySetResult(Trouble(ChatProblem.StartTimeout, program)) && _process == p) StopProcess();
            };
        return ready.Task;
    }

    // on the main thread: the helper ended (by itself, or because we stopped it)
    void Exited(Process p, TaskCompletionSource<ChatEndpoint> ready)
    {
        string last;
        lock (_tail) last = _tail.Count > 0 ? _tail[^1] : "it said nothing";
        ready.TrySetResult(Trouble(ChatProblem.DiedOnStart, last));        // no effect once it was ready
        if (_process != p) return;
        _process = null;
        _ready = default;
        _idleTicket++;
        try { p.Dispose(); } catch (Exception) { }
    }

    static int FreePort()
    {
        var listener = new TcpListener(IPAddress.Loopback, 0);
        listener.Start();
        var port = ((IPEndPoint)listener.LocalEndpoint).Port;
        listener.Stop();
        return port;
    }

    public void BeginUse()
    {
        _uses++;
        _idleTicket++;                                // an idle stop that was waiting no longer counts
    }

    public void EndUse()
    {
        if (_uses > 0) _uses--;
        if (_uses == 0 && Running) ArmIdleStop();
    }

    /// <summary>Minutes without a question after which the helper is stopped (the user's setting, else chat.json).</summary>
    public double IdleMinutes => _settings.IdleMinutes > 0 ? _settings.IdleMinutes : _config.IdleMinutes;

    void ArmIdleStop()
    {
        if (Engine.GetMainLoop() is not SceneTree tree) return;
        var ticket = ++_idleTicket;
        tree.CreateTimer(IdleMinutes * 60, true, false, true).Timeout += () =>
        {
            if (ticket == _idleTicket && _uses == 0) Stop();
        };
    }

    public void Stop()
    {
        _idleTicket++;
        LastProblem = "";                              // the next start is tried afresh
        StopProcess();
    }

    void StopProcess()
    {
        var p = _process;
        _process = null;
        _ready = default;
        _pendingReady?.TrySetResult(Trouble(ChatProblem.DiedOnStart, "it was stopped"));   // no effect once it was ready
        _pendingReady = null;
        if (p == null) return;
        try { if (!p.HasExited) p.Kill(); } catch (Exception) { }
        // (its Exited event still arrives and disposes of nothing more: the process is no longer ours)
        try { p.Dispose(); } catch (Exception) { }
    }

    public void Dispose() => Stop();
}

/// <summary>A pretend helper for tests: starts nothing. Counts starts and uses.</summary>
public sealed class ModelHelperFake : IModelHelper
{
    public ChatEndpoint Endpoint = new("http://127.0.0.1:1", "key");
    public int Starts, Uses, Stops;
    public bool Running { get; private set; }
    public bool Installed => Endpoint.Ok;
    public string Status => Running ? "pretend helper runs" : "pretend helper is stopped";

    public Task<ChatEndpoint> EnsureAsync()
    {
        if (!Running && Endpoint.Ok) { Running = true; Starts++; }
        return Task.FromResult(Endpoint);
    }

    public void BeginUse() => Uses++;
    public void EndUse() { }
    public void Stop() { if (Running) Stops++; Running = false; }
    public void Dispose() => Stop();
}
