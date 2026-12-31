using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

// Napping: on the ground she lies down under her blanket, sleeps for a while (Zzz rise from her head) and gets up again.
// By herself she only does it when her mood says she is tired (see Leaning: without a mood she never naps on her own).
// If she owns a plushie, one of them is tucked in beside her while she sleeps.
// Picking her up, a fall, the ground moving or hiding her ends the nap at once; opening the note wakes her gently.
public partial class BodyController
{
    enum NapPhase { None, Down, Asleep, Up }

    /// <summary>Chance that a pause on the ground becomes a nap, before her mood's say ("nap": far higher when she is worn out).</summary>
    public double NapChance { get; set; } = 0.002;

    /// <summary>How long she sleeps, in seconds (a range), before her mood's say ("nap_length").</summary>
    public (double Min, double Max) NapSeconds { get; set; } = (180.0, 480.0);

    /// <summary>The least time between two naps of her own choosing, seconds.</summary>
    public double NapCooldown { get; set; } = 600;

    /// <summary>Playback speed of lying down and getting up (1 = as drawn; the self-test speeds it up).</summary>
    public float NapSpeed { get; set; } = 1f;

    /// <summary>Which plushie she takes to bed, chosen as she falls asleep: its find id, or null for none. Set by the Brain
    /// (it is one she owns).</summary>
    public Func<IReadOnlyCollection<string>, string?>? NapPlushPick { get; set; }

    /// <summary>True from the moment she starts to lie down until she is on her feet again.</summary>
    public bool Napping => _nap != NapPhase.None;

    /// <summary>True while she is asleep under the blanket (not while lying down or getting up).</summary>
    public bool NapAsleep => _nap == NapPhase.Asleep;

    /// <summary>She has fallen asleep / the nap is over (true = cut short: picked up, the ground moved, hidden; false = she woke and gets up).</summary>
    public event Action? NapBegan;
    public event Action<bool>? NapEnded;

    /// <summary>The top of her blanket (desktop pixels): where things that were lost in it fall from.</summary>
    public Vector2 BlanketTop => new(_win.Position.X + BodySprite.WindowSize.X / 2f, _win.Position.Y + BodySprite.FeetY - 9f - 90f * BodySprite.UiFactor);

    NapPhase _nap;
    Timer? _napTimer;
    bool _napWakeSoon;
    double _lastNap = -1e9;

    bool CanNapHere => IdleOnGround && !_chaseActive && !_leapActive && !_tumbleActive && !_walking && !_turning && _sit == null
        && _win.Position.Y == GroundY() && _sprite.HasAnimation("nap_down") && _sprite.HasAnimation("nap");

    /// <summary>Lies down where she stands and sleeps for <paramref name="seconds"/> (null = a length of her own). Ground only.</summary>
    public bool Nap(double? seconds = null)
    {
        if (!CanNapHere) return false;
        if (_napTimer == null)
        {
            _napTimer = new Timer { OneShot = true };
            AddChild(_napTimer);
            _napTimer.Timeout += WakeUp;
        }
        _wander.Stop();
        _nap = NapPhase.Down;
        _napWakeSoon = false;
        _lastNap = Time.GetTicksMsec() / 1000.0;
        var length = seconds ?? GD.RandRange(NapSeconds.Min, NapSeconds.Max) * LeanOf("nap_length");
        _sprite.PlayOnce("nap_down", false, () =>
        {
            if (_nap != NapPhase.Down || State != BodyState.Ground) return;
            _nap = NapPhase.Asleep;
            _sprite.Play("nap");
            _sprite.ShowNapPlush(NapPlushPick?.Invoke(_sprite.NapPlushies));
            _sprite.ShowZzz(true);
            _napTimer.Start(Math.Max(0.05, length));
            NapBegan?.Invoke();
            if (_napWakeSoon) WakeUp();
        }, NapSpeed);
        return true;
    }

    /// <summary>She wakes and gets up (lying down played backwards), then idles and wanders again. Still lying down: she gets up as soon as she is down.</summary>
    public void WakeUp()
    {
        if (_nap == NapPhase.Down) { _napWakeSoon = true; return; }
        if (_nap != NapPhase.Asleep) return;
        _nap = NapPhase.Up;
        _napTimer?.Stop();
        _sprite.ShowZzz(false); _sprite.ShowNapPlush(null);
        NapEnded?.Invoke(false);
        _sprite.PlayOnce("nap_down", true, () =>
        {
            if (_nap != NapPhase.Up) return;
            _nap = NapPhase.None;
            EndDoze(true);
            if (State == BodyState.Ground) { UpdateAnimation(); ScheduleWander(); }
        }, NapSpeed);
    }

    /// <summary>The nap is over this instant (she is picked up, falls, is hidden): no getting up, whoever cut it shows the next pose.</summary>
    void CutNap()
    {
        if (_nap == NapPhase.None) return;
        var slept = _nap != NapPhase.Up;
        _nap = NapPhase.None;
        _napWakeSoon = false;
        _napTimer?.Stop();
        _sprite.ShowZzz(false); _sprite.ShowNapPlush(null);
        if (slept) NapEnded?.Invoke(true);
        EndDoze(false);
    }

    bool NapOnPause() =>
        Leaning != null && Time.GetTicksMsec() / 1000.0 - _lastNap >= NapCooldown && GD.Randf() < Odds("nap", NapChance) && Nap();

    /// <summary>Debug: lie down and nap now, or wake up if she is napping.</summary>
    public string DebugNap(double? seconds = null)
    {
        if (Asleep) return "she is hidden";
        if (_nap == NapPhase.Asleep) { WakeUp(); return "she wakes up"; }
        if (Napping) return "she is just lying down or getting up";
        if (State != BodyState.Ground) return "she only naps on the ground: she is not standing on it";
        return Nap(seconds) ? "she lies down for a nap" : "she cannot nap right now (busy, or not on the ground's own level)";
    }
}
