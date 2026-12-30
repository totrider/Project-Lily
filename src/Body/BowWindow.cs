using System.Collections.Generic;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// The parts of a very long bow (the yumi, taller than she is) that stick out of her own window. It draws the same bow at the
/// same place and leaves out everything inside her window, where she draws it herself: the two never overlap, so it does not
/// matter which of the windows is in front. It follows the window rules of <see cref="OverlayWindow"/>.
/// </summary>
public partial class BowWindow : OverlayWindow
{
    const float Pad = 24f;                 // room for a frame of aiming
    const string Outside = @"shader_type canvas_item;
uniform vec4 hers;
varying vec2 at;
void vertex() { at = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy; }
void fragment() { if (at.x >= hers.x && at.y >= hers.y && at.x < hers.z && at.y < hers.w) discard; }";

    readonly BowRig.Copy _copy = new() { Visible = false };
    readonly ShaderMaterial _outside = new() { Shader = new Shader { Code = Outside } };
    Rect2? _box, _before;

    public BowWindow()
    {
        _copy.Material = _outside;
        AddChild(_copy);
    }

    /// <summary>True from <see cref="Begin"/> to <see cref="End"/>.</summary>
    public bool Active { get; private set; }
    public bool Ready { get; private set; }

    /// <summary>Puts the window over <paramref name="box"/> (desktop px): the bow must stay inside it until <see cref="End"/>.</summary>
    public async void Begin(Rect2I box)
    {
        var generation = Restart();
        Active = true;
        Ready = false;
        _box = _before = null;
        Hold();
        _copy.Visible = false;
        box = Fit(box);
        Position = box.Position;
        Size = box.Size;
        if (!await Settle(generation)) return;
        Ready = true;
        _copy.Visible = _box != null;
        ApplyRegion();
    }

    /// <summary>The bow as the rig shows it now; <paramref name="hers"/> = her window, <paramref name="place"/> = the rig's place in it.</summary>
    public void Set(BowRig rig, Rect2I hers, Transform2D place)
    {
        if (!Active) return;
        var o = (Vector2)(hers.Position - Position);
        _outside.SetShaderParameter("hers", new Vector4(o.X, o.Y, o.X + hers.Size.X, o.Y + hers.Size.Y));
        _copy.Transform = place.Translated(o);
        var corners = _copy.Follow(rig);
        _before = _box;
        _box = null;
        foreach (var c in corners)
        {
            var at = _copy.Transform * c;
            _box = _box is { } b ? b.Expand(at) : new Rect2(at, Vector2.Zero);
        }
        _copy.Visible = Ready && _box != null;
        ApplyRegion();
    }

    void ApplyRegion()
    {
        if (!Ready || _box is not { } now) return;
        var all = (_before is { } was ? now.Merge(was) : now).Grow(Pad);
        DisplayServer.WindowSetMousePassthrough(new[] { all.Position, new Vector2(all.End.X, all.Position.Y), all.End, new Vector2(all.Position.X, all.End.Y) }, GetWindowId());
    }

    /// <summary>The bow is away: held again, drawn empty and small (it stays shown).</summary>
    public void End()
    {
        Cancel();
        Active = Ready = false;
        _box = _before = null;
        _copy.Visible = false;
        if (!Visible) return;
        Hold();
        Size = IdleSize;
    }
}
