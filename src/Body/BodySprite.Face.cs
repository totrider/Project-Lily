using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Body;

// Facial expressions. The art pipeline writes one small strip per layer (an eye set, a mouth, an extra such as a blush):
// face-<kind>-<name>_00.png, cells side by side, each holding only the pixels the layer changes. animations.json "faces" says
// where the head is in every frame of the front-facing animations, which cell of a layer a frame uses, and which layers make
// up each named face. A face is laid over the body like the blink lids: one picture the size of a frame, put together from the
// layers the first time it is needed.
public partial class BodySprite
{
    sealed class FaceLayer
    {
        public Image? Strip;
        public readonly Dictionary<string, int[]> Cells = new();     // animation -> cell per frame
    }

    sealed class FaceFrames
    {
        public Texture2D[] Frames = Array.Empty<Texture2D>();
        public Rect2I Used;                                           // where the face has pixels, over all frames (frame px)
    }

    Vector2I _faceCell, _faceOrigin;
    readonly Dictionary<string, Vector2I[]> _faceHead = new();         // animation -> head point per frame (frame px)
    readonly Dictionary<string, FaceLayer> _faceLayers = new();
    readonly Dictionary<string, string[]> _faceSets = new();           // face -> its layers, bottom first
    readonly List<string> _faceNames = new();
    readonly Dictionary<(string Face, string Animation), FaceFrames?> _faceCache = new();
    Sprite2D _faceSprite = null!;
    Timer _faceTimer = null!;
    string _faceName = "";
    string _gazeName = "";                    // "look_l" ...: where her eyes are turned, shown while no face is set

    const string PlainSuffix = "_plain";       // "fall_plain": the fall with the normal face, for a face that brings its own mouth

    /// <summary>Every face she can make, in the art's order.</summary>
    public IReadOnlyList<string> FaceNames => _faceNames;

    /// <summary>The face that is set ("" = her normal one). It stays set while a pose without faces plays (side view, turns).</summary>
    public string FaceName => _faceName;

    /// <summary>True while the face is on screen: the animation playing has overlays for it.</summary>
    public bool FaceShowing => _faceSprite.Visible && _faceName != "";

    /// <summary>Where her eyes are turned ("l", "ur", ...; "" = straight ahead).</summary>
    public string Gaze => _gazeName.Length > 5 ? _gazeName[5..] : "";

    /// <summary>True while the turned eyes are on screen (no face set, a front-facing pose, lids open).</summary>
    public bool GazeShowing => _faceSprite.Visible && _faceName == "";

    /// <summary>
    /// Turns her eyes (a direction of the art's look_* eyes; null or "" = straight ahead). Unlike a face it does not stop the
    /// blinking: the turned eyes step aside while the lids are down. A face that is set hides it. False for an unknown direction.
    /// </summary>
    public bool SetGaze(string? direction)
    {
        var name = string.IsNullOrEmpty(direction) ? "" : "look_" + direction;
        if (name != "" && !_faceSets.ContainsKey(name)) return false;
        if (name == _gazeName) return true;
        _gazeName = name;
        if (_faceName == "") ShowFace();          // (the eyes stay inside the head: the window's region does not change)
        return true;
    }

    /// <summary>True while the face shown has eyes of its own: she does not blink then.</summary>
    public bool LidsPaused => _faceName != "" && FaceEyes(_faceName) && FramesOf(_faceName, _sprite.Animation.ToString()) != null;

    /// <summary>The animation really playing: <see cref="Current"/>, or its plain-faced twin while a face needs that.</summary>
    public string PlayingRaw => _sprite.Animation.ToString();

    /// <summary>Where the face shown has pixels, in frame pixels (empty when none shows).</summary>
    public Rect2I FaceRect => _faceSprite.Visible && FramesOf(_faceName, _sprite.Animation.ToString()) is { } ff ? ff.Used : new Rect2I();

    static string Logical(string animation) => animation.EndsWith(PlainSuffix) ? animation[..^PlainSuffix.Length] : animation;

    void LoadFaces(Godot.Collections.Dictionary config)
    {
        _faceSprite = new Sprite2D
        {
            Centered = false,
            Position = new Vector2(Margin, Margin),
            Scale = new Vector2(PixelScale, PixelScale),
            TextureFilter = TextureFilterEnum.Nearest,
            Visible = false,
        };
        AddChild(_faceSprite);
        _faceTimer = new Timer { OneShot = true };
        AddChild(_faceTimer);
        _faceTimer.Timeout += ClearFace;
        if (config.ContainsKey("faces")) ReadFaces(config["faces"].AsGodotDictionary());
    }

    /// <summary>Takes the layout of the face layers (animations.json "faces") in place of what was read before.</summary>
    void ReadFaces(Godot.Collections.Dictionary faces)
    {
        _faceCache.Clear();
        _faceHead.Clear();
        _faceLayers.Clear();
        _faceSets.Clear();
        _faceNames.Clear();
        static Vector2I Pair(Variant v) { var a = v.AsGodotArray(); return new Vector2I((int)a[0].AsDouble(), (int)a[1].AsDouble()); }
        _faceCell = Pair(faces["cell"]);
        _faceOrigin = Pair(faces["origin"]);
        foreach (var (anim, list) in faces["head"].AsGodotDictionary())
        {
            var arr = list.AsGodotArray();
            var pts = new Vector2I[arr.Count];
            for (var i = 0; i < arr.Count; i++) pts[i] = Pair(arr[i]);
            _faceHead[anim.AsString()] = pts;
        }
        foreach (var (name, per) in faces["layers"].AsGodotDictionary())
        {
            var layer = new FaceLayer();
            foreach (var (anim, cells) in per.AsGodotDictionary())
            {
                if (!_faceHead.TryGetValue(anim.AsString(), out var heads)) continue;
                var picks = new int[heads.Length];
                if (cells.VariantType == Variant.Type.Array)
                {
                    var arr = cells.AsGodotArray();
                    for (var i = 0; i < picks.Length; i++) picks[i] = (int)arr[Math.Min(i, arr.Count - 1)].AsDouble();
                }
                else Array.Fill(picks, (int)cells.AsDouble());
                layer.Cells[anim.AsString()] = picks;
            }
            _faceLayers[name.AsString()] = layer;
        }
        foreach (var (name, layers) in faces["set"].AsGodotDictionary())
        {
            var arr = layers.AsGodotArray();
            var list = new string[arr.Count];
            for (var i = 0; i < arr.Count; i++) list[i] = arr[i].AsString();
            _faceSets[name.AsString()] = list;
            _faceNames.Add(name.AsString());
        }
    }

    bool FaceEyes(string face) => _faceSets.TryGetValue(face, out var layers) && Array.Exists(layers, l => l.StartsWith("eyes-"));

    /// <summary>The face's pictures for an animation, one per frame, or null when the animation has no overlays for it.</summary>
    FaceFrames? FramesOf(string face, string animation)
    {
        if (face == "" || !_faceSets.TryGetValue(face, out var layers)) return null;
        if (_faceCache.TryGetValue((face, animation), out var cached)) return cached;
        FaceFrames? result = null;
        if (_faceHead.TryGetValue(animation, out var heads) && HasAnimation(animation)
            && Array.TrueForAll(layers, l => _faceLayers.TryGetValue(l, out var fl) && fl.Cells.ContainsKey(animation)))
        {
            var size = _sprite.SpriteFrames.GetFrameTexture(animation, 0).GetSize();
            var count = Math.Min(heads.Length, _sprite.SpriteFrames.GetFrameCount(animation));
            result = new FaceFrames { Frames = new Texture2D[count] };
            var same = new Dictionary<string, Texture2D>();           // frames that put the same cells in the same place share a picture
            for (var f = 0; f < count; f++)
            {
                var key = $"{heads[f].X},{heads[f].Y}";
                foreach (var l in layers) key += $",{_faceLayers[l].Cells[animation][f]}";
                var covers = _ownFrames.TryGetValue(Logical(animation), out var files) || _ownFrames.TryGetValue(animation, out files)
                    ? CoverOf(files.Values.ElementAt(Math.Min(f, files.Count - 1)).File) : null;
                if (covers != null) key += $",{f}";                        // what is over the face differs from frame to frame
                if (!same.TryGetValue(key, out var tex))
                {
                    var img = Image.CreateEmpty((int)size.X, (int)size.Y, false, Image.Format.Rgba8);
                    foreach (var l in layers)
                    {
                        var layer = _faceLayers[l];
                        layer.Strip ??= LoadStrip(l);
                        var cell = layer.Cells[animation][f];
                        img.BlendRect(layer.Strip, new Rect2I(cell * _faceCell.X, 0, _faceCell.X, _faceCell.Y), heads[f] + _faceOrigin);
                    }
                    if (covers != null) img = Uncovered(img, covers, files!.Values.ElementAt(Math.Min(f, files.Count - 1)).File);
                    var used = img.GetUsedRect();
                    if (used.Size.X > 0) result.Used = result.Used.Size.X > 0 ? result.Used.Merge(used) : used;
                    same[key] = tex = ImageTexture.CreateFromImage(img);
                }
                result.Frames[f] = tex;
            }
        }
        _faceCache[(face, animation)] = result;
        return result;
    }

    static Image Uncovered(Image face, List<Sheet> covers, string file)
    {
        var px = face.GetData();
        foreach (var cover in covers)
        {
            var c = cover.Cells[file];
            for (var y = 0; y < c[3] && c[5] + y < face.GetHeight(); y++)
                for (var x = 0; x < c[2] && c[4] + x < face.GetWidth(); x++)
                {
                    if (cover.Pixels[((c[1] + y) * cover.Width + c[0] + x) * 4 + 3] == 0) continue;
                    var at = ((c[5] + y) * face.GetWidth() + c[4] + x) * 4;
                    px[at] = px[at + 1] = px[at + 2] = px[at + 3] = 0;
                }
        }
        return Image.CreateFromData(face.GetWidth(), face.GetHeight(), false, Image.Format.Rgba8, px);
    }

    Image LoadStrip(string layer)
    {
        var img = GD.Load<Texture2D>($"{SpriteDir}/face-{layer}_00.png").GetImage();
        if (img.IsCompressed()) img.Decompress();
        if (img.GetFormat() != Image.Format.Rgba8) img.Convert(Image.Format.Rgba8);
        return img;
    }

    /// <summary>The animation to play for <paramref name="animation"/> with the face that is set: itself, or its plain-faced twin
    /// when the face cannot go on it (the fall shows a mouth of its own that an overlay cannot take away).</summary>
    string WithFace(string animation)
    {
        if (_faceName == "" || FramesOf(_faceName, animation) != null) return animation;
        var twin = animation + PlainSuffix;
        return HasAnimation(twin) && FramesOf(_faceName, twin) != null ? twin : animation;
    }

    /// <summary>
    /// Gives her a face (a name from <see cref="FaceNames"/>; null, "" or "normal" = her own) for <paramref name="seconds"/>
    /// (0 = until it is changed). It shows on the front-facing poses (standing, sitting, hanging, falling); while another pose
    /// plays it is kept and comes back with the next front-facing one. False when there is no such face.
    /// </summary>
    public bool SetFace(string? name, float seconds = 0f)
    {
        if (string.IsNullOrEmpty(name) || name == "normal") { ClearFace(); return true; }
        if (!_faceSets.ContainsKey(name)) return false;
        _faceName = name;
        _faceTimer.Stop();
        if (seconds > 0f && _faceTimer.IsInsideTree()) _faceTimer.Start(seconds);
        FaceChanged();
        return true;
    }

    public void ClearFace()
    {
        if (_faceName == "") return;
        _faceName = "";
        _faceTimer.Stop();
        FaceChanged();
    }

    void FaceChanged()
    {
        var raw = _sprite.Animation.ToString();
        var want = WithFace(Logical(raw));
        if (want != raw && HasAnimation(want))
        {
            // the twin has the same frames: carry on where the other one was
            var frame = _sprite.Frame;
            var progress = _sprite.FrameProgress;
            var playing = _sprite.IsPlaying();
            _sprite.Play(want);
            _sprite.SetFrameAndProgress(frame, progress);
            if (!playing) _sprite.Pause();
        }
        var growing = _faceName != "";
        RestartEyes();                                      // (shows or removes the face as well)
        if (growing) ApplyHitboxAfterDraw(); else ApplyHitbox();     // marks beside the head need room in the window's region
    }

    void ShowFace()
    {
        Texture2D? tex = null;
        var worn = _faceName != "" ? _faceName : _eyeState == "open" ? _gazeName : "";       // lids down: her own eyes show under them
        if (worn != "" && FramesOf(worn, _sprite.Animation.ToString()) is { } ff && ff.Frames.Length > 0)
            tex = ff.Frames[Math.Clamp(_sprite.Frame, 0, ff.Frames.Length - 1)];
        _faceSprite.Texture = tex;
        _faceSprite.Visible = tex != null;
    }

    /// <summary>The corners of the face's pixels in window pixels: a sweat drop or stars reach outside the body's own outline.</summary>
    Vector2[] FaceCorners()
    {
        var r = FaceRect;
        if (r.Size.X <= 0) return Array.Empty<Vector2>();
        Vector2 W(float x, float y) => new(x * PixelScale + Margin, y * PixelScale + Margin);
        return new[] { W(r.Position.X, r.Position.Y), W(r.End.X, r.Position.Y), W(r.End.X, r.End.Y), W(r.Position.X, r.End.Y) };
    }
}
