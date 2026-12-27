using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

// Her wings (a craft or a wish), one set at a time: two pictures behind her, laid where assets/ui/wings.json says each wing sits on each frame
// (written by lily_wings_export.py from her own art, so outfits do not move them). They follow the body picture however it
// is squashed, turned or leaning, and beat slowly on a timer. Poses the file does not name (asleep, diving) have none.
public partial class BodySprite
{
    record struct Wing(int X, int Y, int Kind, bool Mirrored, bool Far);

    const string WingDir = "res://assets/ui";
    readonly Dictionary<string, Wing[][]> _wingAt = new();
    readonly List<Texture2D[]> _wingPictures = new();           // per kind, the flap
    readonly List<Rect2> _wingBoxes = new();                    // per kind, art px from the root, over the whole flap
    readonly Sprite2D[] _wings = new Sprite2D[2];               // the far one first
    readonly int[] _wingKind = new int[2];
    Vector2 _wingRoot;
    int _wingSize, _flap;
    Godot.Timer? _flapTimer;
    string _wingSet = "";                                       // "" = none worn

    public bool WingsShowing => _wings[0] is { Visible: true } || _wings[1] is { Visible: true };

    /// <summary>The set of wings she wears ("" = none).</summary>
    public string WingSet => _wingSet;

    public void SetWings(string? set)
    {
        set ??= "";
        if (set == _wingSet) return;
        _wingSet = set;
        if (set.Length > 0) { if (_flapTimer == null) LoadWings(); LoadSet(set); _flapTimer!.Start(); }
        else _flapTimer?.Stop();
        PlaceWings();
        if (!_regionDeferred) ApplyHitbox();
    }

    void LoadWings()
    {
        using var file = FileAccess.Open($"{WingDir}/wings.json", FileAccess.ModeFlags.Read);
        var data = Json.ParseString(file.GetAsText()).AsGodotDictionary();
        foreach (var (name, frames) in data["anim"].AsGodotDictionary())
        {
            var list = frames.AsGodotArray();
            var all = new Wing[list.Count][];
            for (var f = 0; f < list.Count; f++)
            {
                var two = list[f].AsGodotArray();
                all[f] = new Wing[two.Count];
                for (var i = 0; i < two.Count; i++)
                {
                    var e = two[i].AsGodotArray();
                    all[f][i] = new Wing(e[0].AsInt32(), e[1].AsInt32(), e[2].AsInt32(), e[3].AsInt32() == 1, e[4].AsInt32() == 1);
                }
            }
            _wingAt[name.AsString()] = all;
        }
        for (var i = 0; i < _wings.Length; i++)
        {
            _wings[i] = new Sprite2D { Centered = false, TextureFilter = TextureFilterEnum.Nearest, Visible = false };
            AddChild(_wings[i]);
            MoveChild(_wings[i], i);                             // behind everything of hers
        }
        _flapTimer = new Godot.Timer { WaitTime = data["seconds"].AsDouble() };
        AddChild(_flapTimer);
        _flapTimer.Timeout += () => { _flap++; PlaceWings(); };
        _sprite.FrameChanged += PlaceWings;
        _sprite.AnimationChanged += PlaceWings;
    }

    /// <summary>The flap pictures of one set, and where its root is in them.</summary>
    void LoadSet(string set)
    {
        using var file = FileAccess.Open($"{WingDir}/wings.json", FileAccess.ModeFlags.Read);
        var data = Json.ParseString(file.GetAsText()).AsGodotDictionary();
        var info = data["sets"].AsGodotDictionary()[set].AsGodotDictionary();
        var root = info["root"].AsGodotArray();
        _wingRoot = new Vector2(root[0].AsInt32(), root[1].AsInt32());
        _wingSize = info["size"].AsInt32();
        var kinds = data["kinds"].AsGodotArray();
        var boxes = info["boxes"].AsGodotArray();
        _wingPictures.Clear();
        _wingBoxes.Clear();
        for (var k = 0; k < kinds.Count; k++)
        {
            var flap = new List<Texture2D>();
            while (ResourceLoader.Exists($"{WingDir}/wing_{set}_{kinds[k].AsString()}_{flap.Count:00}.png"))
                flap.Add(GD.Load<Texture2D>($"{WingDir}/wing_{set}_{kinds[k].AsString()}_{flap.Count:00}.png"));
            _wingPictures.Add(flap.ToArray());
            var b = boxes[k].AsGodotArray();
            _wingBoxes.Add(new Rect2(b[0].AsInt32(), b[1].AsInt32(), b[2].AsInt32() - b[0].AsInt32(), b[3].AsInt32() - b[1].AsInt32()));
        }
    }

    void PlaceWings()
    {
        if (_flapTimer == null) return;
        var name = _sprite.Animation.ToString();
        var frames = _wingSet.Length > 0 && _wingAt.TryGetValue(name, out var found) ? found : null;
        var picture = frames == null ? null : _sprite.SpriteFrames.GetFrameTexture(name, _sprite.Frame);
        for (var i = 0; i < _wings.Length; i++)
        {
            var node = _wings[i];
            if (picture == null) { node.Visible = false; continue; }
            var wing = frames![Math.Clamp(_sprite.Frame, 0, frames.Length - 1)][i];
            var (at, mirrored) = WingPoint(name, wing, picture);
            var flap = _wingPictures[wing.Kind];
            node.Texture = flap[_flap % flap.Length];
            node.FlipH = mirrored;
            node.Offset = new Vector2(mirrored ? -(_wingSize - _wingRoot.X) : -_wingRoot.X, -_wingRoot.Y);
            node.Position = at;
            node.Rotation = _sprite.Rotation - WingTurn();
            node.Scale = _sprite.Scale;
            node.Modulate = wing.Far ? new Color(0.72f, 0.72f, 0.72f) : Colors.White;
            node.Visible = true;
            _wingKind[i] = wing.Kind;
        }
    }

    /// <summary>The swing or lean the shader turns her by (the wings are not under the shader, so they are turned by hand).</summary>
    float WingTurn() => _pivots.ContainsKey(_sprite.Animation.ToString()) ? Swing : _lean;

    /// <summary>Where a wing's root is in the window, and whether it points left there.</summary>
    (Vector2 At, bool Mirrored) WingPoint(string name, Wing wing, Texture2D picture)
    {
        var mirrored = wing.Mirrored;
        var p = new Vector2(wing.X, wing.Y);
        if (_sprite.FlipH && IsSide(name)) { p.X = picture.GetWidth() - p.X; mirrored = !mirrored; }
        if (WingTurn() != 0f) p = Turned(p, _pivots.TryGetValue(name, out var pivot) ? pivot : LeanPivot, WingTurn());
        if (_sprite.Centered) p -= picture.GetSize() / 2f;
        return (_sprite.Position + (p * _sprite.Scale).Rotated(_sprite.Rotation), mirrored);
    }

    /// <summary>
    /// What the wings need of the window: their boxes over every frame of this pose and the whole flap, or, while she is
    /// turning about, a wide circle (the region must not have to chase them). Empty while there are none.
    /// </summary>
    Vector2[] WingCorners()
    {
        if (!WingsShowing) return Array.Empty<Vector2>();
        var name = _sprite.Animation.ToString();
        var points = new List<Vector2>();
        if (_sprite.Centered)
        {
            var c = new Vector2(WindowSize.X / 2f, WindowSize.Y / 2f);
            var r = Mathf.Min(WindowSize.X, WindowSize.Y) / 2f - 2f;
            for (var i = 0; i < 28; i++) points.Add(c + new Vector2(Mathf.Cos(i * Mathf.Tau / 28), Mathf.Sin(i * Mathf.Tau / 28)) * r);
            return points.ToArray();
        }
        var picture = _sprite.SpriteFrames.GetFrameTexture(name, _sprite.Frame);
        foreach (var frame in _wingAt[name])
            foreach (var wing in frame)
            {
                var (at, mirrored) = WingPoint(name, wing, picture);
                var box = _wingBoxes[wing.Kind];
                foreach (var corner in new[] { box.Position, new Vector2(box.End.X, box.Position.Y), box.End, new Vector2(box.Position.X, box.End.Y) })
                {
                    var q = mirrored ? new Vector2(-corner.X, corner.Y) : corner;
                    points.Add((at + (q * _sprite.Scale).Rotated(_sprite.Rotation - WingTurn())).Clamp(Vector2.Zero, WindowSize));
                }
            }
        return points.ToArray();
    }
}
