using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

// Digging: the thing she digs up (one picture, shown beside her in her own window) and the chips that fly off each strike.
// The find is not part of her body: it is placed in window pixels and never mirrored or squashed. The window only shows what
// is inside its region, so the caller says which box the find moves in (FindRegion) before it moves there; a box that grows
// goes through the usual wait for the picture (the window region rule).
public partial class BodySprite
{
    Sprite2D _find = null!;
    Sprite2D _feed = null!;                  // a second, small thing beside the find (what flies into her cube)
    HangChain _hang = null!;                 // what hangs from the find and swings (a key sword's chain): HangChain.cs
    readonly Dictionary<string, (Vector2 At, Vector2 Top, int Links, string Kind, Color[] Tones)> _hangs = new();
    Vector2 _hangAt;                         // where it is fastened, from the find's middle, in the find's own pixels
    Vector2 _hangMin, _hangMax;              // how far its swing reaches past the find's own picture (left/up, right/down), window px
    FindFx _fx = null!;
    readonly ChestFx _chest = new();
    /// <summary>What a cursed chest gives off (ChestFx.cs).</summary>
    public ChestFx Chest => _chest;
    Color _fxColour = Colors.White;
    int _fxLevel;

    /// <summary>The light show around the find (FindFx.cs).</summary>
    public FindFx Fx => _fx;

    /// <summary>
    /// How the next find is lit: the colour of its rarity and a level from 0 (nothing) to 4. Set it before <see cref="ShowFind"/>
    /// and <see cref="FindRegion"/>: the region leaves room for the glow.
    /// </summary>
    public void SetFindFx(Color colour, int level)
    {
        _fxColour = colour;
        _fxLevel = Math.Clamp(level, 0, FindFx.Reach.Length - 1);
    }
    Vector2[] _findRegion = Array.Empty<Vector2>();
    readonly RandomNumberGenerator _digRng = new();

    static readonly Color[] ChipColours = { new("6b4a2f"), new("8a6a48"), new("4a3524"), new("9a958c"), new("c9b79a") };

    void LoadDig()
    {
        _fx = new FindFx { Pixel = PixelScale, ZIndex = -1 };                 // behind her body
        AddChild(_fx);
        _find = new Sprite2D { Centered = true, TextureFilter = TextureFilterEnum.Nearest, Visible = false };
        AddChild(_find);
        _hang = new HangChain { Pixel = PixelScale, Visible = false, Bounds = new Rect2(Vector2.Zero, WindowSize) };
        AddChild(_hang);                                                      // over the find; behind her body with it
        _feed = new Sprite2D { Centered = true, TextureFilter = TextureFilterEnum.Nearest, Visible = false };
        AddChild(_feed);
        AddChild(_chest);
        _digRng.Randomize();
        LoadCook();
        LoadFish();
    }

    /// <summary>The picture of a find (assets: find_&lt;id&gt;_00.png), or null.</summary>
    /// <summary>A loose part picture from her sprite folder by file name (null = not there).</summary>
    public static Texture2D? Part(string file) => Ahead.Picture($"{SpriteDir}/{file}");
    /// <summary>How many frames an animation has (0 = no such animation).</summary>
    /// <summary>Which picture of the animation that plays is showing.</summary>
    public int StepNow => _sprite.Frame;
    public int FrameCount(string animation) => _sprite.SpriteFrames.HasAnimation(animation) ? _sprite.SpriteFrames.GetFrameCount(animation) : 0;

    /// <summary>A window trap's picture (trap_&lt;id&gt;_0&lt;part&gt;.png: 0 as set, 1 what stays, 2 what flies), or null.</summary>
    public static Texture2D? TrapPicture(string id, int part = 0)
    {
        var file = $"{SpriteDir}/trap_{id}_0{part}.png";
        return ResourceLoader.Exists(file) ? GD.Load<Texture2D>(file) : null;
    }

    /// <summary>One pose of an animal about on her screen (critter_&lt;kind&gt;_&lt;pose&gt;_00.png), or null.</summary>
    public static Texture2D? CritterPicture(string kind, string pose)
    {
        var file = $"{SpriteDir}/critter_{kind}_{pose}_00.png";
        return ResourceLoader.Exists(file) ? GD.Load<Texture2D>(file) : null;
    }

    /// <summary>A food (food_&lt;id&gt;_00.png), or null.</summary>
    public static Texture2D? FoodPicture(string id)
    {
        var file = $"{SpriteDir}/food_{id}_00.png";
        return ResourceLoader.Exists(file) ? GD.Load<Texture2D>(file) : null;
    }

    /// <summary>A picture of her expeditions (expedition_&lt;what&gt;_00.png: the sign, the sack), or null.</summary>
    public static Texture2D? ExpeditionPicture(string what)
    {
        var file = $"{SpriteDir}/expedition_{what}_00.png";
        return ResourceLoader.Exists(file) ? GD.Load<Texture2D>(file) : null;
    }

    public static Texture2D? FindPicture(string id) => Ahead.Picture(FindFile(id));

    public static string FindFile(string id) => $"{SpriteDir}/find_{id}_00.png";

    /// <summary>Is there a picture of this find? (Loads nothing.)</summary>
    public static bool HasFindPicture(string id) => ResourceLoader.Exists(FindFile(id));

    /// <summary>
    /// What hangs from finds (animations.json "find_hang": find id -> "at" = where it is fastened, in the find's own pixels,
    /// "top" = the point of the end thing that hangs on the last link, "links", "kind", "tones"). The end thing's picture is
    /// findhang_&lt;id&gt;_00.png; the links are drawn, and all of it swings (HangChain).
    /// </summary>
    void ReadHangs(Godot.Collections.Dictionary config)
    {
        _hangs.Clear();
        if (!config.ContainsKey("find_hang")) return;
        foreach (var (k, v) in config["find_hang"].AsGodotDictionary())
        {
            var e = v.AsGodotDictionary();
            var at = e["at"].AsGodotArray();
            var top = e["top"].AsGodotArray();
            var tones = new List<Color>();
            if (e.ContainsKey("tones")) foreach (var t in e["tones"].AsGodotArray()) tones.Add(new Color(t.AsString()));
            _hangs[k.AsString()] = (new Vector2((float)at[0].AsDouble(), (float)at[1].AsDouble()), new Vector2((float)top[0].AsDouble(), (float)top[1].AsDouble()),
                e.ContainsKey("links") ? (int)e["links"].AsDouble() : 0, e.ContainsKey("kind") ? e["kind"].AsString() : "chain", tones.ToArray());
        }
    }

    /// <summary>What hangs from a find, with its picture; null = nothing.</summary>
    public (Texture2D Charm, Vector2 At, Vector2 Top, int Links, string Kind, Color[] Tones)? HangOf(string id)
    {
        var path = $"{SpriteDir}/findhang_{id}_00.png";
        if (!_hangs.TryGetValue(id, out var h) || !ResourceLoader.Exists(path)) return null;
        return (GD.Load<Texture2D>(path), h.At, h.Top, h.Links, h.Kind, h.Tones);
    }

    /// <summary>The id of the find a picture shows (find_&lt;id&gt;_00.png); null for any other picture.</summary>
    public static string? FindIdOf(Texture2D picture)
    {
        var file = picture.ResourcePath.GetFile();
        return file.StartsWith("find_") && file.EndsWith("_00.png") ? file.Substring(5, file.Length - 5 - 7) : null;
    }

    /// <summary>True while something hangs from the find that is showing (a chain, a cord, a strip of cloth).</summary>
    public bool FindHangShowing => _find.Visible && _hang.Hanging;
    /// <summary>What hangs from the find (for the self-test and the debug window).</summary>
    public HangChain FindHang => _hang;
    /// <summary>True while the find is drawn behind her body (a weapon held up behind her raised hands).</summary>
    public bool FindBehind => _find.ZIndex < 0;

    /// <summary>The next find is drawn behind her body (true) or over everything (false, the usual). Reset when the find goes.</summary>
    public void SetFindBehind(bool behind) => _find.ZIndex = _hang.ZIndex = behind ? -1 : 0;

    /// <summary>Where the hanging thing is fastened right now, window px.</summary>
    Vector2 HangAnchor() => _find.Position + (_hangAt + new Vector2(0.5f, 0.5f)) * _find.Scale;

    void HangFrom(Texture2D picture)
    {
        _hang.Clear();
        _hangMin = _hangMax = Vector2.Zero;
        var file = picture.ResourcePath.GetFile();                    // find_<id>_00.png
        if (!file.StartsWith("find_") || !file.EndsWith("_00.png")) return;
        var id = file.Substring(5, file.Length - 5 - 7);
        if (!_hangs.TryGetValue(id, out var h)) return;
        var path = $"{SpriteDir}/findhang_{id}_00.png";
        if (!ResourceLoader.Exists(path)) return;
        _hangAt = h.At - picture.GetSize() / 2f;                      // the find is centred: its own pixels start at minus half its size
        _hang.Hang(GD.Load<Texture2D>(path), h.Links, h.Kind, h.Tones, h.Top, HangAnchor(), _find.Scale.X / PixelScale);
        // the window must show it wherever it swings: a circle of its length about the fastening point
        var reach = _hang.Reach + PixelScale * 6;
        var half = picture.GetSize() * PixelScale / 2f;
        var at = _hangAt * PixelScale;
        _hangMin = new Vector2(Math.Max(0, reach - at.X - half.X), Math.Max(0, reach - at.Y - half.Y));
        _hangMax = new Vector2(Math.Max(0, at.X + reach - half.X), Math.Max(0, at.Y + reach - half.Y));
    }

    /// <summary>A push for what hangs from the find (<paramref name="strength"/> 1 = a good shake). False when nothing hangs.</summary>
    public bool ShakeHang(float strength = 1f)
    {
        if (!FindHangShowing) return false;
        _hang.Kick(new Vector2(_digRng.Randf() < 0.5f ? -520f : 520f, -260f) * strength);
        return true;
    }

    /// <summary>The finds that have something hanging from them.</summary>
    public IReadOnlyCollection<string> HangIds => _hangs.Keys;

    /// <summary>Where the swing tool's strike point is in the window right now (mirrored with her).</summary>
    public Vector2 SwingStrikeInWindow() => Swinger == null ? Vector2.Zero : Swinger.Front.Position + Swinger.Front.Scale * Swinger.StrikePoint;

    public bool FindShowing => _find.Visible;
    /// <summary>The middle of the find, window px.</summary>
    public Vector2 FindPosition => _find.Position;
    public float FindScale => _find.Scale.X / PixelScale;
    /// <summary>Half the find's size on the screen at full scale (window px).</summary>
    public Vector2 FindHalf => _find.Texture == null ? Vector2.Zero : _find.Texture.GetSize() * PixelScale / 2f;

    /// <summary>Shows a find with its middle at <paramref name="at"/> (window px). Set <see cref="FindRegion"/> for where it will move.</summary>
    public void ShowFind(Texture2D picture, Vector2 at, float scale = 1f)
    {
        _cheerFx++;                                      // a cheer burst still in the air no longer owns the region
        _find.Texture = picture;
        _find.Visible = true;
        _find.Position = at.Round();
        _find.Scale = Vector2.One * (PixelScale * scale);
        HangFrom(picture);
        MoveFind(at, scale, 1f);
        _fx.Aura(_fxColour, _fxLevel);
    }

    public void MoveFind(Vector2 at, float scale = 1f, float alpha = 1f)
    {
        _find.Position = at.Round();
        _find.Scale = Vector2.One * (PixelScale * scale);
        _find.Modulate = new Color(1, 1, 1, alpha);
        _fx.Follow(_find.Position, alpha * Mathf.Clamp(scale, 0f, 1f));
        if (_hang.Hanging) _hang.Follow(HangAnchor(), scale, alpha);
    }

    /// <summary>
    /// The box (window px) the find is shown in from now on: the middle moves between <paramref name="a"/> and <paramref name="b"/>.
    /// A box that reaches further than the one before waits for the picture; one inside it is applied at once.
    /// </summary>
    public void FindRegion(Vector2 a, Vector2 b)
    {
        var half = FindHalf + new Vector2(8, 8) + Vector2.One * FindFx.Reach[_fxLevel];
        var min = new Vector2(Mathf.Min(a.X, b.X), Mathf.Min(a.Y, b.Y)) - half - _hangMin;
        var max = new Vector2(Mathf.Max(a.X, b.X), Mathf.Max(a.Y, b.Y)) + half + _hangMax;
        min = new Vector2(Mathf.Max(min.X, 0), Mathf.Max(min.Y, 0));
        max = new Vector2(Mathf.Min(max.X, WindowSize.X), Mathf.Min(max.Y, WindowSize.Y));
        var grows = _findRegion.Length == 0 || min.X < _findRegion[0].X || min.Y < _findRegion[0].Y || max.X > _findRegion[2].X || max.Y > _findRegion[2].Y;
        _findRegion = new[] { min, new Vector2(max.X, min.Y), max, new Vector2(min.X, max.Y) };
        if (grows) ApplyHitboxAfterDraw(); else if (!_regionDeferred) ApplyHitbox();
    }

    public bool FeedShowing => _feed.Visible;

    /// <summary>A second thing at <paramref name="at"/> (window px, inside the find's region): shown, moved, or with a null picture hidden.</summary>
    public void MoveFeed(Texture2D? picture, Vector2 at, float scale = 1f, float alpha = 1f)
    {
        _feed.Visible = picture != null;
        _feed.Texture = picture;
        _feed.Position = at.Round();
        _feed.Scale = Vector2.One * (PixelScale * scale);
        _feed.Modulate = new Color(1, 1, 1, alpha);
    }

    /// <summary>Another picture for the find that is showing (the pancake turning over), squashed to <paramref name="height"/> of itself.</summary>
    public void TurnFind(Texture2D picture, Vector2 at, float height = 1f)
    {
        _find.Texture = picture;
        MoveFind(at);
        _find.Scale = new Vector2(PixelScale, PixelScale * height);
    }

    /// <summary>The find is gone (pocketed, thrown away, or she was interrupted).</summary>
    public void HideFind()
    {
        var had = _find.Visible || _findRegion.Length > 0;
        _find.Visible = false;
        _find.Texture = null;
        _find.ZIndex = _hang.ZIndex = 0;
        _hang.Clear();
        _hangMin = _hangMax = Vector2.Zero;
        _feed.Visible = false;
        _feed.Texture = null;
        _findRegion = Array.Empty<Vector2>();
        _fx.Clear();
        _fxLevel = 0;
        if (had && !_regionDeferred) ApplyHitbox();
    }

    int _cheerFx;

    /// <summary>
    /// A burst of the find effects with no find: a ring and sparks from <paramref name="at"/> (window px), behind her body.
    /// The window lets a box around it through for as long as it lasts (the usual wait for the picture), then drops it again.
    /// </summary>
    public void CheerBurst(Vector2 at, Color colour, int level, double seconds = 1.0)
    {
        if (_find.Visible) return;                       // a find is showing: its own light show has the stage
        var gen = ++_cheerFx;
        SetFindFx(colour, level);
        FindRegion(at, at);
        _fx.Burst(at, colour, level);
        GetTree().CreateTimer(seconds).Timeout += () => { if (gen == _cheerFx && !_find.Visible) HideFind(); };
    }

    /// <summary>How many chips have flown since the start (for the self-test).</summary>
    public int ChipsFlown { get; private set; }

    /// <summary>
    /// Chips of earth fly up from <paramref name="at"/> (window px) and fall back: little squares, each moved and faded by its own
    /// tween and removed when it lands. Nothing runs between strikes.
    /// </summary>
    public void Chips(Vector2 at, int count)
    {
        count = Effects.Few(count);
        for (var i = 0; i < count; i++)
        {
            var size = _digRng.Randf() < 0.3f ? PixelScale * 2 : PixelScale;
            var chip = new ColorRect
            {
                Color = ChipColours[_digRng.RandiRange(0, ChipColours.Length - 1)],
                Size = new Vector2(size, size),
                Position = at.Round(),
                MouseFilter = MouseFilterEnum.Ignore,
            };
            AddChild(chip);
            ChipsFlown++;
            var dx = _digRng.RandfRange(-26f, 26f);
            var up = _digRng.RandfRange(14f, 44f);
            var seconds = _digRng.RandfRange(0.28f, 0.48f);
            var t = chip.CreateTween();
            t.SetParallel();
            t.TweenProperty(chip, "position:x", at.X + dx, seconds);
            t.TweenProperty(chip, "position:y", at.Y - up, seconds * 0.45f).SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.Out);
            t.TweenProperty(chip, "position:y", at.Y, seconds * 0.55f).SetDelay(seconds * 0.45f).SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.In);
            t.TweenProperty(chip, "modulate:a", 0f, seconds * 0.3f).SetDelay(seconds * 0.7f);
            t.Chain().TweenCallback(Callable.From(chip.QueueFree));
        }
    }
}
