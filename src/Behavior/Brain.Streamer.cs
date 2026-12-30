using System;
using Godot;
using Lily.Contract;

namespace Lily.Behavior;

/// <summary>
/// Streamer mode: a safety net for when the screen is being recorded or shown to others. It goes on by itself while a
/// recording program is open (<see cref="Lily.Platform.IDesktopSensor.SetRecorderWatch"/>: open, not "recording") and can be
/// switched by hand at any time (the tray). It only ever takes things away:
///   - the clauses in the data's hide list count as unticked (no window titles are read, so none can be said),
///   - Steam is not watched (account name, cart, library),
///   - the weather gets no remark (it would name the town),
///   - she calls the user by her default word, not the name written on the scroll (wired by the app through Names.Discreet),
///   - she leaves the pointer alone: no stealing, and only the arrows that neither move nor hold it.
/// Rules and lines: assets/data/streamer.json.
/// </summary>
public partial class Brain
{
    public StreamerRules Streamer { get; set; } = StreamerRules.Load();

    /// <summary>Streamer mode is on (by itself or by hand).</summary>
    public bool StreamerOn { get; private set; }
    /// <summary>It goes on and off by itself with the recording programs (saved; on unless the user switched it off).</summary>
    public bool StreamerAuto { get; private set; } = true;
    /// <summary>Streamer mode went on or off, or the automatic switch changed.</summary>
    public event Action? StreamerChanged;

    const string StreamerSection = "streamer";
    string? _streamerFile;
    bool _streamerStarted, _streamerByHand;
    ContractState? _veil;

    /// <summary>
    /// Starts looking out for recording programs (call once she is in the tree). <paramref name="settingsFile"/>: where the
    /// automatic switch is remembered (null: nothing is read or saved). A recorder that is open already switches the mode on at once.
    /// </summary>
    public void StartStreamer(string? settingsFile)
    {
        _streamerFile = settingsFile;
        if (settingsFile != null)
        {
            var cfg = new ConfigFile();
            cfg.Load(settingsFile);
            StreamerAuto = cfg.GetValue(StreamerSection, "auto", true).AsBool();
        }
        if (!_streamerStarted) _sensor.RecorderChanged += OnRecorder;
        _streamerStarted = true;
        _sensor.SetRecorderWatch(StreamerAuto ? Streamer.Programs : null);
        OnRecorder();
    }

    void ExitStreamer()
    {
        if (!_streamerStarted) return;
        _sensor.RecorderChanged -= OnRecorder;
        _sensor.SetRecorderWatch(null);
    }

    void OnRecorder() => RecorderSeen(_sensor.Recorder.Length > 0);

    /// <summary>A recording program was opened, or the last one was closed. A mode switched on by hand stays on when it closes.</summary>
    void RecorderSeen(bool open)
    {
        if (open) SetStreamer(true, byHand: false);
        else if (!_streamerByHand) SetStreamer(false, byHand: false);
    }

    /// <summary>The tray's tick: on or off by hand, whatever is open. (Switched off beside an open recorder, it comes back with the next one.)</summary>
    public void SetStreamerMode(bool on) => SetStreamer(on, byHand: true);

    /// <summary>Whether recording programs switch the mode by themselves (saved).</summary>
    public void SetStreamerAuto(bool auto)
    {
        if (auto == StreamerAuto) return;
        StreamerAuto = auto;
        if (_streamerFile != null)
        {
            var cfg = new ConfigFile();
            cfg.Load(_streamerFile);
            cfg.SetValue(StreamerSection, "auto", auto);
            cfg.Save(_streamerFile);
        }
        if (_streamerStarted) _sensor.SetRecorderWatch(auto ? Streamer.Programs : null);     // (raises RecorderChanged if that changes what is seen)
        if (!auto && !_streamerByHand) SetStreamer(false, byHand: false);
        StreamerChanged?.Invoke();
    }

    void SetStreamer(bool on, bool byHand)
    {
        // "by hand" only matters while no recorder holds the mode on: then closing a recorder later does not switch it off
        if (on && byHand && _sensor.Recorder.Length == 0) _streamerByHand = true;
        if (!on) _streamerByHand = false;
        if (on == StreamerOn) return;
        StreamerOn = on;
        _frontInfo = null;                         // what she knew about the window in front is dropped either way
        if (on) EndFling();
        if (on && _holding) EndSteal(true);        // a pointer she is holding is given back
        Refresh();                                 // the Steam watch follows
        StreamerChanged?.Invoke();
        Changed?.Invoke();
        if (Active != null) Say(on ? Streamer.OnSay : Streamer.OffSay);
    }

    /// <summary>The contract as she may use it now: in streamer mode the hidden clauses read as unticked. The saved contract is never touched.</summary>
    ContractState Veiled(ContractState real)
    {
        if (!StreamerOn) return real;
        _veil ??= new ContractState();
        _veil.Signed = real.Signed;
        _veil.SignedAt = real.SignedAt;
        _veil.Choices = real.Choices;
        _veil.Fields = real.Fields;
        _veil.Ticks.Clear();
        foreach (var (k, v) in real.Ticks) _veil.Ticks[k] = v && !Streamer.HideClauses.Contains(k);
        return _veil;
    }

    /// <summary>Whose arrows she shoots: in streamer mode only the ones angelic has (gifts that leave the pointer alone).</summary>
    string ArrowsAs => StreamerOn ? "angelic" : Mischief;

    /// <summary>For the debug window: the state in words.</summary>
    public string StreamerSummary()
    {
        var seen = _sensor.Recorder.Length > 0 ? $"a recording program is open ({_sensor.Recorder})" : "no recording program is open";
        var how = !StreamerOn ? "OFF" : _streamerByHand ? "ON (by hand)" : "ON";
        return $"streamer mode {how}; {seen}; watching for {(StreamerAuto ? $"{Streamer.Programs.Length} programs" : "none (automatic is off)")}";
    }

    /// <summary>Debug: as if a recording program had been opened or closed (the real watch is not touched).</summary>
    public string DebugRecorder(bool open)
    {
        RecorderSeen(open);
        return (open ? "as if a recording program was opened: " : "as if the recording program was closed: ") + StreamerSummary();
    }
}
