using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;
using Lily.Platform;

namespace Lily.Behavior;

/// <summary>
/// Target practice (assets/data/target.json): now and then she sets up her target and shoots at it (BodyController.Target.cs), whatever
/// the mischief choice; it leaves the pointer alone and needs no contract. Every arrow scatters round the gold, less so the higher
/// her combat level, and the ring it lands in decides the Drack it earns.
/// </summary>
public partial class Brain
{
    public TargetData TargetData { get; set; } = TargetData.Load();
    /// <summary>The ring of each arrow of the last go: 5 = gold ... 1 = white, 0 = the rope rim, -1 = a miss.</summary>
    public IReadOnlyList<int> TargetScore => _targetScore;
    /// <summary>What the last go (or the one going on) has earned, in copper.</summary>
    public int TargetEarned { get; private set; }

    readonly List<int> _targetScore = new();
    bool _targetWired;

    public void StartTarget(TargetWindow target)
    {
        _targetWired = true;
        _body.UseTarget(target);
        _body.TargetChance = TargetData.Chance;
        _body.TargetCooldown = TargetData.Cooldown;
        _body.TargetOnWander = () => !_busy && !_bubble.Showing && BeginTarget(_body.PractiseShooting);
        _sensor.ForegroundChanged += TargetForeground;
    }

    void ExitTarget()
    {
        if (!_targetWired) return;
        _targetWired = false;
        _body.TargetOnWander = null;
        _sensor.ForegroundChanged -= TargetForeground;
    }

    void TargetForeground(WindowId window)
    {
        if (_body.AtTarget && _sensor.IsFullscreen(window)) _body.StopPractice();
    }

    string TargetLine(string moment) => TargetData.Lines.GetValueOrDefault(moment) is { Length: > 0 } lines
        ? lines[_rng.RandiRange(0, lines.Length - 1)]
            .Replace("{hits}", _targetScore.Count(r => r > 0).ToString()).Replace("{shots}", _targetScore.Count.ToString())
            .Replace("{drack}", Drack.Words(TargetEarned))
        : "";

    ArrowKind RollTargetArrow()
    {
        var kinds = TargetData.Arrows.Where(a => Arrows.Get(a.Key) != null).ToList();
        var roll = _rng.Randf() * kinds.Sum(a => a.Value);
        foreach (var (id, weight) in kinds)
            if ((roll -= weight) <= 0) return Arrows.Get(id)!;
        return Arrows.Plain;
    }

    /// <summary>Where an arrow goes, as a place on the face (length 1 = the edge of the paint).</summary>
    public Vector2 TargetScatter()
    {
        var r = TargetData.SpreadAt(SkillLevel(Skills.Combat), Finds.MaxLevel) * Math.Sqrt(-2 * Math.Log(1 - _rng.Randf() * 0.9999));
        return Vector2.Right.Rotated(_rng.RandfRange(0, Mathf.Tau)) * (float)r;
    }

    /// <param name="ring">Debug: every arrow lands in this ring (-1 = misses); null = her aim decides.</param>
    bool BeginTarget(Func<BodyController.TargetPlan, bool> start, int? ring = null)
    {
        if (_body.Asleep || _busy || _body.Target is not { } target) return false;
        var shots = _rng.RandiRange(TargetData.Shots.Min, TargetData.Shots.Max);
        var shot = 1;
        var kind = Arrows.Plain;
        void Next()
        {
            kind = shot == 1 && ring == null ? Arrows.Plain : RollTargetArrow();      // (the first is always a plain one)
            _body.ArrowKind = kind.Id;
            _body.DrawSeconds = _rng.RandfRange(0.5f, 0.9f);
            _body.AimHoldSeconds = _rng.RandfRange(0.3f, 0.8f);
        }
        Vector2 Place()
        {
            if (ring is not { } wanted) return TargetScatter();
            var way = Vector2.Right.Rotated(_rng.RandfRange(0, Mathf.Tau));
            return way * (wanted < 0 ? 1.6f : wanted == 0 ? 1.1f : (5 - wanted + 0.5f) / 5f);
        }
        return start(new BodyController.TargetPlan(
            (int)(_rng.RandiRange(TargetData.Distance.Min, TargetData.Distance.Max) * BodySprite.UiFactor),
            Fire: () => FireAtTarget(target, kind, Place()),
            Again: () => { if (shot >= shots) return false; shot++; Next(); return true; },
            Ready: () =>
            {
                _targetScore.Clear();
                TargetEarned = 0;
                Next();
                if (TargetLine("start") is { Length: > 0 } line) _bubble.Say(line, 2.0);
            },
            Shot: () =>
            {
                var hits = _targetScore.Count(r => r > 0);
                if (hits == _targetScore.Count && hits > 0) PayTarget(TargetData.AllHit, 1, target.Bull);
                var mean = _targetScore.Count == 0 ? 0 : _targetScore.Average(r => Math.Max(0, r));
                var how = hits == _targetScore.Count && mean >= 3 ? "great" : mean >= 1.8 ? "good" : "poor";
                SayAfter(TargetLine(how));
                Face($"target_{how}");
                Changed?.Invoke();
            },
            Ended: done => { if (!done) _arrow?.Stop(); }));
    }

    void PayTarget(int copper, double times, Vector2 at)
    {
        if (copper <= 0) return;
        Pay(Roll((copper, copper), times), "target", at);
        TargetEarned += LastCoins;
    }

    void FireAtTarget(TargetWindow target, ArrowKind kind, Vector2 place)
    {
        _arrow ??= MakeArrow();
        _arrow.Use(kind);
        _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, _arrow.GetWindowId()));
        var from = _body.ArrowOrigin;
        var speed = ArrowSpeed * kind.Speed;
        var ring = TargetData.RingAt(place.Length());
        if (ring < 0)
        {
            // over it or under it, clear of the disc, and on until it comes down
            var wide = target.Bull + new Vector2(0, (place.Y < 0 ? -1 : 1) * _rng.RandfRange(27f, 38f) * BodySprite.ArtScale);
            _arrow.FireStraight(from, wide - from, speed, ScreensBounds(), _ =>
            {
                _targetScore.Add(-1);
                ArrowSpent(kind);
                if (!_bubble.Showing && _rng.Randf() < 0.6f) _bubble.Say(TargetLine("miss"), 1.4);
            });
            return;
        }
        var spot = target.OnFace(place);
        _arrow.Fire(from, () => spot, speed, dir =>
        {
            _targetScore.Add(ring);
            if (kind.Burst != null)
            {
                target.Shake();
                _arrow.Burst(-dir);
                for (var i = 0; i < kind.MoreBursts.Length; i++) BangLater(i, spot, kind.MoreBursts[i]);
            }
            else
            {
                if (_body.Bow?.Arrows.GetValueOrDefault(kind.Id) is { } art) target.Stick(spot, dir, art.Frames[0]);
                _arrow.Stop();
            }
            if (ring > 0)
            {
                PayTarget(TargetData.Pays[Math.Min(ring, TargetData.Pays.Length - 1)], kind.Coins != null ? TargetData.CoinArrow : 1, spot);
                Practise(Skills.Combat, "target");
            }
            var moment = ring == 5 ? "gold" : ring <= 1 ? "edge" : "";
            if (moment.Length > 0 && !_bubble.Showing && (ring == 5 || _rng.Randf() < 0.5f)) _bubble.Say(TargetLine(moment), 1.4);
        });
    }

    public string TargetSummary()
    {
        var names = new[] { "rim", "white", "black", "blue", "red", "gold" };
        var last = _targetScore.Count == 0 ? "no go yet" : string.Join(", ", _targetScore.Select(r => r < 0 ? "miss" : names[r])) + $" = {Drack.Words(TargetEarned)}";
        const int tries = 2000;
        var rings = Enumerable.Range(0, tries).Select(_ => TargetData.RingAt(TargetScatter().Length())).ToList();
        return $"last go: {last}. Combat level {SkillLevel(Skills.Combat)}: {rings.Count(r => r == 5) * 100 / tries}% gold, {rings.Count(r => r > 0) * 100 / tries}% score, {rings.Count(r => r < 0) * 100 / tries}% miss";
    }

    /// <summary>Debug: she practises now.</summary>
    public string DebugTarget(int? ring = null)
    {
        if (!_targetWired) return "no target in this mode";
        if (_body.Asleep || _busy) return "she is busy";
        var said = "she cannot practise right now";
        BeginTarget(plan => { said = _body.DebugTarget(plan); return true; }, ring);
        return said;
    }
}
