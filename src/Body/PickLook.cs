using System.Collections.Generic;
using Godot;

namespace Lily.Body;

/// <summary>
/// Her pickaxe in her hands: its parts as sprites over each other, her near hand at the node's origin. Some parts move by themselves,
/// some with the swing (she says how it goes with <see cref="Go"/> and <see cref="Struck"/>). It runs only while she holds one
/// that moves, and not in performance mode, where it stays the still picture.
/// </summary>
public sealed partial class PickLook : Node2D
{
    readonly List<(Sprite2D Sprite, GearArt.Part Part, GearArt.Layer Layer)> _layers = new();
    GearArt.Moment _now;
    double _time;
    string _phase = "";

    public GearArt.Pickaxe Pick { get; }
    public GearArt.Moment Now => _now;
    /// <summary>It is in her hands and moving (for the self-test).</summary>
    public bool Running { get; private set; }

    public PickLook(GearArt.Pickaxe pick)
    {
        Pick = pick;
        Visible = false;
        foreach (var (part, layer) in pick.Layers())
        {
            var s = new Sprite2D
            {
                Texture = layer.Sheet, RegionEnabled = true, Centered = false,
                Offset = -layer.At - pick.Shaft.Grip, TextureFilter = TextureFilterEnum.Nearest,
            };
            AddChild(s);
            _layers.Add((s, part, layer));
        }
        ShowNow();
    }

    public override void _Ready() => SetProcess(false);

    /// <summary>She has it in her hands now.</summary>
    public void Take()
    {
        Rest();
        Visible = true;
        Running = Pick.Moves && !Effects.Light;
        SetProcess(Running);
    }

    /// <summary>Out of her hands: the still picture again, and nothing runs.</summary>
    public void Rest()
    {
        Visible = Running = false;
        SetProcess(false);
        _now = default;
        _time = 0;
        _phase = "";
        ShowNow();
    }

    /// <summary>How the swing goes: the <see cref="SwingRig.PhaseOf"/> of the move going on ("" = none) and how far it is, 0 to 1.</summary>
    public void Go(string phase, float f, bool first = false)
    {
        if (!Running) return;
        _phase = phase;
        _now.Quick = true;
        _now.Fold = phase switch { "lift" => first ? f : 1f, "top" => 1f, "down" => 0.5f, _ => 0f };
        _now.Jaw = phase switch { "down" or "strike" => 1f, "top" => 0.5f, _ => 0f };
        ShowNow();
    }

    /// <summary>The tip bites.</summary>
    public void Struck()
    {
        if (!Running) return;
        _now.Hit = 1f;
        _now.Jaw = 0f;
        ShowNow();
    }

    public override void _Process(double delta)
    {
        if (!IsVisibleInTree()) { Rest(); return; }
        _time += delta;
        _now.Frame = (int)(_time / GearArt.FrameSeconds) % 24;
        _now.Spin = (_now.Spin + (float)delta * (_phase is "top" or "down" or "strike" or "after" ? 25f : _now.Hit > 0f ? 12f : 0f)) % 5f;
        _now.Hit = Mathf.Max(0f, _now.Hit - (float)delta * 2.6f);
        ShowNow();
    }

    void ShowNow()
    {
        foreach (var (sprite, part, layer) in _layers) sprite.RegionRect = part.Region(layer, _now);
    }
}
