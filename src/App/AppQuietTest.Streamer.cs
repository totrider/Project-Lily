using System;
using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;
using Lily.Platform;
using Lily.Weather;

namespace Lily.App;

// Streamer mode (Brain.Streamer.cs, streamer.json): on while a recording program is open or by hand; it only takes things away.
public partial class AppQuietTest
{
    async Task TestStreamer()
    {
        var rules = StreamerRules.Load();
        Check(rules.Programs.Contains("obs64") && rules.HideClauses.Contains("windows") && rules.OnSay.Length > 0 && rules.OffSay.Length > 0,
            "streamer mode: programs, hidden clauses and lines load from data");

        _body.WanderEnabled = false;
        _body.SetWandering(false);
        var followed = _body.FollowActiveWindows;
        _body.FollowActiveWindows = false;
        var text = ContractText.Load();
        var state = ContractState.LoadOrNew(text, "user://streamer_selftest.json");
        state.Signed = true;
        state.Ticks["windows"] = state.Ticks["games"] = state.Ticks["weather"] = true;
        state.Ticks["typing"] = false;
        state.Choices["mischief"] = "gremlin";
        state.Fields["you"] = "Mira";
        state.Fields["town"] = "Testville";
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => Screen);
        AddChild(bubble);
        var names = new Names(text, () => state);
        var watch = new SteamWatchFake();
        var sky = new WeatherFake { Report = new WeatherReport("Testville", 63, 9, true) };
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { Names = names, Steam = watch, RemarkCooldown = 0, RemarkChance = 1, UrgeScale = 0, WeatherCooldown = 0 };
        names.Discreet = () => brain.StreamerOn;
        bubble.Fill = names.Fill;
        AddChild(brain);
        void Shown() => _tray.ShowStreamer(brain.StreamerOn);
        brain.StreamerChanged += Shown;
        _tray.StreamerRequested += brain.SetStreamerMode;
        brain.StartStreamer(null);
        brain.Refresh();
        await Delay(0.1);

        Check(!brain.StreamerOn && _desk.RecorderWatch != null && watch.Watch && names.You == "Mira",
            $"no recorder open: streamer mode is off, the watch is on, everything as the contract says ({brain.StreamerSummary()})");
        var diary = _desk.Open(new DesktopRect(300, 500, 500, 300));
        _desk.SetInfo(diary, "My Secret Diary", "notepad");
        var other = _desk.Open(new DesktopRect(900, 500, 500, 300));
        _desk.SetInfo(other, "Letter to the bank", "notepad");
        _desk.Focus(diary);
        Check(bubble.Text.Length > 0 && !brain.LastDecision.Contains("Clause"), $"off: she remarks on a window as usual ({brain.LastDecision})");
        bubble.Fade();

        // a recording program opens
        _desk.StartProgram("calc");
        Check(!brain.StreamerOn, "a program that is not on the list changes nothing");
        _desk.StartProgram("OBS64");
        Check(brain.StreamerOn && _tray.Streamer && _tray.Menu.IsItemChecked(_tray.Menu.GetItemIndex(AppTray.StreamerItem)),
            $"a recording program opens: streamer mode goes on and the tray shows it ({brain.StreamerSummary()})");
        Check(rules.OnSay.Select(names.Fill).Contains(bubble.Text), $"she says so ({bubble.Text})");
        Check(names.You != "Mira" && !bubble.Text.Contains("Mira"), $"on: she uses her default word for the user, not the written name ({names.You})");
        Check(!watch.Watch, "on: Steam is not watched");
        var saidOn = bubble.Text;
        _desk.Focus(other);
        Check(bubble.Text == saidOn && brain.LastDecision.Contains("Clause 3 is off"), $"on: window titles are not read, no remark ({brain.LastDecision} / {bubble.Text})");
        Check(!brain.ChatFacts().Any(), "on: the note is told nothing about the window in front");
        Check(state.Ticks["windows"], "the saved contract itself is untouched");
        Check(brain.DebugSteal().Contains("streamer mode") && brain.DebugPoke().Contains("streamer mode") && !_desk.CursorGrab,
            $"on: no stealing and no arrow that moves the pointer ({brain.DebugSteal()})");
        brain.Weather = sky;
        brain.Refresh();
        await WaitUntil(() => brain.LastSky == "rain", 3);
        await Delay(0.1);
        Check(brain.LastSky == "rain" && !bubble.Text.Contains("Testville"), $"on: the sky is still known (for her clothes) but gets no remark ({brain.LastSky} / {bubble.Text})");
        bubble.Fade();

        // it closes again
        _desk.StopProgram("OBS64");
        Check(!brain.StreamerOn && !_tray.Streamer && watch.Watch && names.You == "Mira", $"the recorder closes: back to normal ({brain.StreamerSummary()})");
        Check(rules.OffSay.Select(names.Fill).Contains(bubble.Text), $"she says so ({bubble.Text})");
        bubble.Fade();
        _desk.Focus(diary);
        Check(bubble.Text.Length > 0 && !brain.LastDecision.Contains("Clause"), $"off again: she remarks on windows again ({brain.LastDecision})");
        bubble.Fade();

        // the tray's tick
        void Click() => _tray.Menu.EmitSignal(PopupMenu.SignalName.IdPressed, AppTray.StreamerItem);
        Click();
        Check(brain.StreamerOn && _tray.Streamer, "the tray's tick switches it on by hand");
        _desk.StartProgram("obs64");
        _desk.StopProgram("obs64");
        Check(brain.StreamerOn, "switched on by hand, it stays on when a recorder comes and goes");
        Click();
        Check(!brain.StreamerOn && !_tray.Streamer, "the tick switches it off");
        _desk.StartProgram("obs64");
        Check(brain.StreamerOn, "a recorder opens: on");
        Click();
        Check(!brain.StreamerOn && _desk.Recorder.Length > 0, "the tick switches it off even beside an open recorder");
        _desk.StopProgram("obs64");
        _desk.StartProgram("obs64");
        Check(brain.StreamerOn, "the next recorder switches it on again");

        // the automatic switch
        brain.SetStreamerAuto(false);
        Check(!brain.StreamerOn && _desk.RecorderWatch == null, "automatic off: nothing is watched and the mode goes off");
        Click();
        Check(brain.StreamerOn, "automatic off: by hand still works");
        Click();
        brain.SetStreamerAuto(true);
        Check(brain.StreamerOn, "automatic on again: the recorder that is open counts at once");
        _desk.StopProgram("obs64");
        _desk.StopProgram("calc");
        Check(!brain.StreamerOn, "and it goes off with it");

        brain.StreamerChanged -= Shown;
        _tray.StreamerRequested -= brain.SetStreamerMode;
        _tray.ShowStreamer(false);
        _body.FollowActiveWindows = followed;
        _desk.Close(diary);
        _desk.Close(other);
        brain.QueueFree();
        bubble.QueueFree();
        await Delay(0.2);
    }
}
