using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

// Napping: the plushie tucked in beside her (a picture of only the pixels that show, over the sleeping frames), and the Zzz that rise from beside her head (NapFx.cs). They are drawn in her own window, so the window's region gets
// a box for them while they show; the box goes through the usual wait for the picture (the window region rule).
public partial class BodySprite
{
    NapFx _zzz = null!;
    Vector2[] _zzzRegion = Array.Empty<Vector2>();
    readonly Dictionary<string, Vector2> _zzzAt = new();        // where the Zzz rise from (frame px), animations.json "zzz"

    Sprite2D _plush = null!;
    readonly Dictionary<string, Vector2> _plushAt = new();      // find id -> its picture's corner (frame px), animations.json "plush"

    void ReadNapPlush(Godot.Collections.Dictionary at)
    {
        foreach (var (id, v) in at)
        {
            var a = v.AsGodotArray();
            _plushAt[id.AsString()] = new Vector2((float)a[0].AsDouble(), (float)a[1].AsDouble());
        }
    }

    /// <summary>The plushies (find ids) there is a nap-size picture of.</summary>
    public IReadOnlyCollection<string> NapPlushies => _plushAt.Keys;
    /// <summary>The plushie that is in bed with her ("" = none).</summary>
    public string NapPlush { get; private set; } = "";

    /// <summary>Tucks a plushie in beside her (only for the sleeping frames), or takes it away (null). It lies inside her
    /// own outline, on the blanket, so the window's region does not change.</summary>
    public void ShowNapPlush(string? id)
    {
        NapPlush = "";
        _plush.Visible = false;
        if (id == null || !_plushAt.TryGetValue(id, out var at)) return;
        _plush.Texture = GD.Load<Texture2D>($"{SpriteDir}/napplush_{id}_00.png");
        _plush.Position = FrameToWindow(at);
        _plush.Visible = true;
        NapPlush = id;
    }

    void LoadNap()
    {
        _plush = new Sprite2D { Centered = false, Scale = Vector2.One * PixelScale, TextureFilter = CanvasItem.TextureFilterEnum.Nearest, Visible = false };
        AddChild(_plush);
        _zzz = new NapFx { Pixel = PixelScale, ZIndex = 10 };      // over her, the blanket and anything she holds
        AddChild(_zzz);
    }

    public bool ZzzShowing => _zzz.Running;
    /// <summary>How many Zzz letters have risen since the start (for the self-test).</summary>
    public int ZzzRisen => _zzz.Risen;

    /// <summary>Starts or stops the Zzz of the animation that is playing (nothing happens for one without a "zzz" point).</summary>
    public void ShowZzz(bool on)
    {
        if (on && _zzzAt.TryGetValue(_sprite.Animation.ToString(), out var p))
        {
            var from = FrameToWindow(p);
            var min = new Vector2(Mathf.Max(from.X - 8, 0), Mathf.Max(from.Y - NapFx.Rise - NapFx.Room, 0));
            var max = new Vector2(Mathf.Min(from.X + NapFx.Drift + NapFx.Room, WindowSize.X), Mathf.Min(from.Y + 4, WindowSize.Y));
            _zzzRegion = new[] { min, new Vector2(max.X, min.Y), max, new Vector2(min.X, max.Y) };
            _zzz.Begin(from);
            ApplyHitboxAfterDraw();
            return;
        }
        if (!_zzz.Running && _zzzRegion.Length == 0) return;
        _zzz.End();
        _zzzRegion = Array.Empty<Vector2>();
        if (!_regionDeferred) ApplyHitbox();
    }
}
