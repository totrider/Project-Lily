using System;
using System.Collections.Generic;
using System.Diagnostics;
using static Lily.Platform.NativeWindows;

namespace Lily.Platform;

// Is a recording or streaming program open? Event-driven: one look at the running programs when the watch goes on, then a
// window event whenever a top-level window is made or shown (its program's name is compared with the list and forgotten),
// and the program's own end. Nothing is polled, and no name leaves this class except the one that matched.
public sealed partial class DesktopSensorWindows
{
    public event Action? RecorderChanged;
    public string Recorder { get; private set; } = "";

    readonly WinEventProc _recorderProc;          // kept in a field so the delegate is not collected
    readonly List<IntPtr> _recorderHooks = new();
    HashSet<string>? _recorderNames;
    // the watched programs that are open: process id -> name, and the process object that tells us when it ends
    // (null when Windows would not let us wait on it, e.g. a recorder started as administrator: then it is looked at again
    // whenever a window appears somewhere)
    readonly Dictionary<uint, (string Name, Process? Process)> _recorders = new();
    int _recorderRound;                           // a watch that was switched off makes late "it ended" messages obsolete

    public void SetRecorderWatch(IReadOnlyCollection<string>? programs)
    {
        StopRecorderWatch();
        if (programs is { Count: > 0 })
        {
            _recorderNames = new HashSet<string>(programs, StringComparer.OrdinalIgnoreCase);
            foreach (var evt in new[] { EVENT_OBJECT_CREATE, EVENT_OBJECT_SHOW })
            {
                var hook = SetWinEventHook(evt, evt, IntPtr.Zero, _recorderProc, 0, 0, WINEVENT_OUTOFCONTEXT | WINEVENT_SKIPOWNPROCESS);
                if (hook != IntPtr.Zero) _recorderHooks.Add(hook);
            }
            try
            {
                foreach (var p in Process.GetProcesses())      // once: a recorder that was already open
                {
                    try { if ((uint)p.Id != _ownPid && _recorderNames.Contains(p.ProcessName)) Track((uint)p.Id, p.ProcessName); }
                    catch (Exception) { }                      // (it ended while we looked)
                    finally { p.Dispose(); }
                }
            }
            catch (Exception e) { Godot.GD.PushWarning($"DesktopSensorWindows: could not list the running programs: {e.Message}"); }
        }
        TellRecorder();
    }

    void StopRecorderWatch()
    {
        _recorderRound++;
        foreach (var h in _recorderHooks) UnhookWinEvent(h);
        _recorderHooks.Clear();
        foreach (var (_, r) in _recorders) r.Process?.Dispose();
        _recorders.Clear();
        _recorderNames = null;
    }

    void OnRecorderEvent(IntPtr hook, uint evt, IntPtr hwnd, int idObject, int idChild, uint thread, uint time)
    {
        try
        {
            if (_recorderNames == null || hwnd == IntPtr.Zero || idObject != 0 || idChild != 0) return;   // windows themselves only
            if (GetAncestor(hwnd, GA_ROOT) != hwnd) return;                                              // top-level ones
            Sweep();
            GetWindowThreadProcessId(hwnd, out var pid);
            if (pid == 0 || pid == _ownPid || _recorders.ContainsKey(pid)) return;
            var name = ProgramOf(pid);
            if (name.Length == 0 || !_recorderNames.Contains(name)) return;
            Track(pid, name);
            TellRecorder();
        }
        catch (Exception e)
        {
            Godot.GD.PushError($"DesktopSensorWindows recorder event failed: {e}");
        }
    }

    void Track(uint pid, string name)
    {
        if (_recorders.ContainsKey(pid)) return;
        Process? process = null;
        try
        {
            process = Process.GetProcessById((int)pid);
            var round = _recorderRound;
            process.Exited += (_, _) => Godot.Callable.From(() => { if (round == _recorderRound) Ended(pid); }).CallDeferred();   // over to the main thread
            process.EnableRaisingEvents = true;
        }
        catch (Exception)
        {
            process?.Dispose();                   // not allowed to wait for its end (or it is gone already): Sweep looks after it
            process = null;
        }
        _recorders[pid] = (name, process);
    }

    void Ended(uint pid)
    {
        if (!_recorders.Remove(pid, out var r)) return;
        r.Process?.Dispose();
        TellRecorder();
    }

    /// <summary>The programs whose end we could not wait for: are they still there?</summary>
    void Sweep()
    {
        List<uint>? gone = null;
        foreach (var (pid, r) in _recorders)
        {
            if (r.Process != null) continue;
            var handle = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, false, pid);
            var alive = handle != IntPtr.Zero && GetExitCodeProcess(handle, out var code) && code == STILL_ACTIVE;
            if (handle != IntPtr.Zero) CloseHandle(handle);
            if (!alive) (gone ??= new List<uint>()).Add(pid);
        }
        if (gone == null) return;
        foreach (var pid in gone) _recorders.Remove(pid);
        TellRecorder();
    }

    void TellRecorder()
    {
        var now = "";
        foreach (var (_, r) in _recorders) { now = r.Name; break; }
        if (now == Recorder) return;
        var changed = (now.Length > 0) != (Recorder.Length > 0);
        Recorder = now;
        if (changed) RecorderChanged?.Invoke();
    }
}
