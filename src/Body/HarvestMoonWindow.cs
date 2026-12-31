using System;
using System.Collections.Generic;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// The harvest moon (rules of <see cref="OverlayWindow"/>): it climbs from behind the taskbar in an arc, deep orange at first and pale gold up
/// high, hangs over the row of crops with thin clouds drifting across it, and goes down on the other side. It stands behind her and the crops
/// (Brain.HarvestMoon.cs sees to the order); clicks go through it. On every frame only while it climbs or sinks.
/// </summary>
public partial class HarvestMoonWindow : OverlayWindow
{
    /// <summary>Its middle above the ground at the highest, art px: clear of her head and what she holds over it.</summary>
    public const float High = 156;
    const float Under = 52, Aside = 84, Reach = 78;            // where it starts and ends, art px; half its halo
    static readonly bool Headless = DisplayServer.GetName() == "headless";

    readonly Painter _painter;
    readonly Timer _tick = new();
    readonly Texture2D?[] _clouds = { UiArt("moon_cloud_0"), UiArt("moon_cloud_1") };
    readonly Texture2D? _low = UiArt("moon_low"), _up = UiArt("moon_high"), _halo = UiArt("moon_halo");
    Vector2 _foot;
    float _way, _seconds, _drift;                                  // _way: 0 = below on this side, 1 = at its highest, 2 = below on the other
    int _side;
    bool _shown;

    /// <summary>"" (none), "rise", "hang", "set".</summary>
    public string State { get; private set; } = "";
    public bool InUse => State.Length > 0;
    public float Speed { get; set; } = 1;
    /// <summary>How far up it is, 0 to 1.</summary>
    public float Climb => InUse ? Mathf.Sin(Math.Clamp(_way, 0, 2) * Mathf.Pi / 2) : 0;
    /// <summary>All its pictures are there.</summary>
    public bool Loaded => _low != null && _up != null && _halo != null && _clouds[0] != null && _clouds[1] != null;
    public Vector2 At => _foot + new Vector2(-_side * Aside * Mathf.Cos(_way * Mathf.Pi / 2), Under - (High + Under) * Climb) * Art;

    /// <summary>It has climbed a little further (<see cref="Climb"/>).</summary>
    public event Action? Climbed;
    public event Action? Top;

    static float Art => BodySprite.ArtScale;
    static Texture2D? UiArt(string name) => ResourceLoader.Exists($"res://assets/ui/{name}.png") ? GD.Load<Texture2D>($"res://assets/ui/{name}.png") : null;

    public HarvestMoonWindow()
    {
        _painter = new Painter { Of = this, TextureFilter = CanvasItem.TextureFilterEnum.Nearest, Visible = false };
        AddChild(_painter);
        AddChild(_tick);
        _tick.Timeout += () => { _drift += (float)_tick.WaitTime; if (!IsProcessing()) Refresh(); };
        SetProcess(false);
    }

    /// <summary>Up it comes over <paramref name="foot"/> (desktop px, on the ground), in so many seconds, from the left (1) or the right (-1).</summary>
    public void Rise(Vector2 foot, float seconds, int side)
    {
        var generation = Restart();
        (State, _foot, _seconds, _side, _way, _drift) = ("rise", foot, Math.Max(0.1f, seconds), side, 0, GD.Randf() * 60);
        Hold();
        _painter.Visible = _shown = false;
        var half = (Aside + Reach + 4) * Art;
        var box = Fit(new Rect2I((int)(foot.X - half), (int)(foot.Y - (High + Reach + 4) * Art), (int)(2 * half), (int)((High + Reach + 4) * Art)));
        Position = box.Position;
        Size = box.Size;
        Reveal(generation);
    }

    async void Reveal(int generation)
    {
        if (!Headless && !await Settle(generation)) return;
        _painter.Visible = _shown = true;
        SetProcess(true);
        _tick.Start(Effects.Light ? 0.5 : 0.2);
        Refresh();
    }

    /// <summary>Down it goes, on the other side.</summary>
    public void Set()
    {
        if (State is "" or "set") return;
        if (_way < 1) (_way, _side) = (2 - _way, -_side);          // (still climbing: from where it is, down again)
        State = "set";
        SetProcess(true);
    }

    public void PutAway()
    {
        if (!InUse) return;
        State = "";
        Cancel();
        _tick.Stop();
        SetProcess(false);
        _shown = false;
        Hold();
        _painter.Visible = false;
        Size = IdleSize;
    }

    public override void _Process(double delta)
    {
        var dt = (float)Math.Clamp(delta, 0.001, 0.05) * Speed;
        if (State == "rise")
        {
            _way = Math.Min(1, _way + dt / _seconds);
            if (_way >= 1) { State = "hang"; SetProcess(false); }
            Climbed?.Invoke();
            if (State == "hang") Top?.Invoke();
        }
        else if (State == "set" && (_way += dt / 5.5f) >= 2) { PutAway(); return; }
        Refresh();
    }

    void Refresh()
    {
        if (!_shown) return;
        _painter.QueueRedraw();
        // a ring round the moon and its halo, with room for the next frame of its way
        var points = new Vector2[28];
        for (var i = 0; i < points.Length; i++)
        {
            var p = At - Position + Vector2.FromAngle(i * Mathf.Tau / points.Length) * (Reach + 3) * Art;
            points[i] = new Vector2(Math.Clamp(p.X, 0, Size.X), Math.Clamp(p.Y, 0, Size.Y));
        }
        if (At.Y - (Reach - 2) * Art >= Position.Y + Size.Y) Hold();
        else DisplayServer.WindowSetMousePassthrough(points, GetWindowId());
    }

    sealed partial class Painter : Node2D
    {
        public HarvestMoonWindow Of = null!;

        void Put(Texture2D? picture, Vector2 middle, float alpha)
        {
            if (picture == null || alpha <= 0) return;
            var size = picture.GetSize() * Art;
            DrawTextureRect(picture, new Rect2(((middle - Of.Position - size / 2) / Art).Round() * Art, size), false, new Color(1, 1, 1, alpha));
        }

        public override void _Draw()
        {
            var (at, up) = (Of.At, Of.Climb);
            Put(Of._halo, at, (0.72f + 0.12f * Mathf.Sin(Of._drift * 0.9f)) * Math.Min(1, 0.35f + up));
            Put(Of._low, at, 1);
            Put(Of._up, at, Mathf.Round(Mathf.SmoothStep(0.35f, 0.98f, up) * 24) / 24);
            // each cloud comes in at one side of the light, crosses, and is gone at the other
            for (var i = 0; i < 2; i++)
            {
                var t = (Of._drift / (i == 0 ? 46f : 63f) + i * 0.45f) % 1f;
                var x = Mathf.Lerp(-34, 34, i == 0 ? t : 1 - t);
                Put(Of._clouds[i], at + new Vector2(x, i == 0 ? 20 : -15) * Art, Math.Min(1, 5 * Math.Min(t, 1 - t)) * Mathf.SmoothStep(0.3f, 0.8f, up));
            }
        }
    }
}
