using System;
using System.Collections.Generic;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

// Her face follows what happens to her and what she says. The moments and their faces are data (FaceMoments). Faces need no
// contract: they show nothing about the user's screen, only how she takes being picked up, thrown, ignored and so on. The
// moments tied to a remark (windows, typing, weather) only happen when that remark does, so they keep the contract's rules.
public partial class Brain
{
    /// <summary>Which face goes with which moment (assets/data/faces.json).</summary>
    public FaceMoments Faces { get; set; } = FaceMoments.Load();

    /// <summary>The last moment that gave her a face, and the face ("" before the first).</summary>
    public string LastFaceMoment { get; private set; } = "";

    /// <summary>Seconds she looks startled after being picked up, before she settles into how she takes being held.</summary>
    public double GrabFaceSeconds { get; set; } = 0.9;

    void InitFaces()
    {
        _body.TumbleEnded += OnTumbleEndedFace;
        _body.Handled += OnHandled;
        _body.SatDown += OnSatDown;
        _body.SitEnded += OnSitEnded;
        InitShieldExtras();
    }

    void ExitFaces()
    {
        _body.TumbleEnded -= OnTumbleEndedFace;
        _body.Handled -= OnHandled;
        _body.SatDown -= OnSatDown;
        _body.SitEnded -= OnSitEnded;
        ExitShieldExtras();
    }

    /// <summary>Gives her the face of a moment. False when the file has nothing for it.</summary>
    bool Face(string moment)
    {
        if (_body.Asleep || Faces.Pick(moment, Mischief, _rng) is not { } pick) return false;
        if (!_body.ShowFace(pick.Face, pick.Seconds)) return false;
        LastFaceMoment = $"{moment}: {pick.Face}";
        return true;
    }

    /// <summary>Seconds before she may comment on being handled again (a spin, being upside down, a shake each have their own).</summary>
    public double HandledCooldown { get; set; } = 8;
    readonly Dictionary<string, double> _handledAt = new();

    /// <summary>Something physical is done to her while she is held: a face at once, a line now and then (cheeky and gremlin; angelic stays silent).</summary>
    void OnHandled(string kind)
    {
        Face(kind);
        var now = Time.GetTicksMsec() / 1000.0;
        if (!Pesters || _handledAt.TryGetValue(kind, out var last) && now - last < HandledCooldown) return;
        if (_remarks.HandledSay.TryGetValue(kind, out var lines) && Say(lines, on: kind, turn: Turn.Skip)) _handledAt[kind] = now;      // a reference for "spun", "upside_down"... may take its place
    }

    /// <summary>Put down dizzy: she needs a moment (face, and a line).</summary>
    void DizzyOnRelease()
    {
        if (_body.Dizziness < _body.DizzyAt * 0.7f) return;
        Face("release_dizzy");
        if (Pesters && _remarks.HandledSay.TryGetValue("release_dizzy", out var lines)) Say(lines, turn: Turn.Skip);
    }

    void OnTumbleEndedFace() { if (!_body.RodeSled) Face("tumble_end"); }

    void OnSatDown() => Face("sit");

    void OnSitEnded() => Face("sit_end");

    /// <summary>Debug: the face of a moment, now.</summary>
    public string DebugFace(string moment) => Face(moment) ? $"moment {LastFaceMoment} (as {Mischief})" : $"no face for the moment '{moment}'";
}
