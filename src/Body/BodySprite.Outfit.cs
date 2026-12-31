using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Body;

// Clothes. Her frames in assets/sprites/lily show her in her own things. For anything else a frame is put together: that frame,
// turned into the bare drawing source (assets/sprites/lily_base; never shown as it is, top, bottom and pouch are always
// filled), with each worn item's changes on it (assets/sprites/items/<id>). Each is a sheet of changed rectangles: the pixels
// painted, and alpha 1 where one is taken away (a horn tip under a hat). Art/Pipeline/lily_items_build.py makes them all.
public partial class BodySprite
{
    public const string BaseSheet = "res://assets/sprites/lily_base";

    readonly Dictionary<string, SortedDictionary<int, (string File, Texture2D Tex)>> _ownFrames = new();
    readonly Dictionary<(string Animation, string State), SortedDictionary<int, (string File, Texture2D Tex)>> _ownEyes = new();
    readonly Dictionary<string, Texture2D> _composed = new();                          // file -> picture, for what is worn now
    readonly Dictionary<string, (byte[] Pixels, int Width, int Height)> _ownPixels = new();
    readonly Dictionary<string, Sheet> _sheets = new();                               // path -> a sheet, read once
    List<string> _worn = Clothes.Dress(Array.Empty<string>());

    /// <summary>One sheet of changes: its pixels, and per frame file where the rectangle is in it and where it goes.</summary>
    sealed class Sheet
    {
        public byte[] Pixels = Array.Empty<byte>();
        public int Width;
        public Dictionary<string, int[]> Cells = new();                       // [sheet x, sheet y, w, h, frame x, frame y]

        /// <summary>Puts this frame's change on <paramref name="to"/>: what is taken away (erase), or what is painted.</summary>
        public void Apply(string file, byte[] to, int width, int height, bool erase)
        {
            if (!Cells.TryGetValue(file, out var c)) return;
            for (var y = 0; y < c[3] && c[5] + y < height; y++)
                for (var x = 0; x < c[2] && c[4] + x < width; x++)
                {
                    var from = ((c[1] + y) * Width + c[0] + x) * 4;
                    var alpha = Pixels[from + 3];
                    var at = ((c[5] + y) * width + c[4] + x) * 4;
                    if (erase) { if (alpha == 1) to[at] = to[at + 1] = to[at + 2] = to[at + 3] = 0; }
                    else if (alpha > 1) Array.Copy(Pixels, from, to, at, 4);
                }
        }
    }

    /// <summary>The sheets in one pair of colours each, by path; only the last few of a piece are kept.</summary>
    readonly Dictionary<string, List<(string Dye, Sheet Sheet)>> _dyedSheets = new();
    const int DyedKept = 4;

    Sheet SheetAt(string path, Clothes.Item item, string file)
    {
        var small = SmallSheet(path, file);
        var at0 = small != null ? $"{path} (small)" : path;
        if (!_dyedSheets.TryGetValue(at0, out var kept)) _dyedSheets[at0] = kept = new();
        var key = string.Join("/", item.Dye!);
        if (kept.FindIndex(k => k.Dye == key) is var at and >= 0) return kept[at].Sheet;
        var plain = small ?? SheetAt(path);
        var sheet = new Sheet { Pixels = (byte[])plain.Pixels.Clone(), Width = plain.Width, Cells = plain.Cells };
        Dyes.Apply(sheet.Pixels, item);
        if (kept.Count >= DyedKept) kept.RemoveAt(0);
        kept.Add((key, sheet));
        return sheet;
    }

    /// <summary>Everything she can wear in the few poses the wardrobe shows, cut out of the full sheets (lily_items_small.py), so
    /// browsing it does not unpack those. By the full sheet's path.</summary>
    Dictionary<string, Sheet>? _small;
    readonly HashSet<string> _smallFiles = new();
    const string SmallSheets = "res://assets/sprites/items_small";

    /// <summary>What a sheet does to this frame, from the small sheet; null when the frame is not on it (or it is told not to be used).</summary>
    Sheet? SmallSheet(string path, string file)
    {
        if (_small == null)
        {
            _small = new();
            if (FileAccess.FileExists($"{SmallSheets}.json"))
            {
                var img = Pixels(GD.Load<Texture2D>($"{SmallSheets}.png"));
                var (all, wide) = (img.GetData(), img.GetWidth());
                var root = Json.ParseString(FileAccess.GetFileAsString($"{SmallSheets}.json")).AsGodotDictionary();
                foreach (var f in root["files"].AsGodotArray()) _smallFiles.Add(f.AsString());
                foreach (var (name, cells) in root["sheets"].AsGodotDictionary())
                {
                    // each gets its own pixels, one cut-out under the other, so it can be dyed by itself
                    var cuts = cells.AsGodotDictionary().Select(c => (File: c.Key.AsString(), C: c.Value.AsGodotArray().Select(v => v.AsInt32()).ToArray())).ToList();
                    var sheet = new Sheet { Width = cuts.Count == 0 ? 0 : cuts.Max(c => c.C[2]) };
                    sheet.Pixels = new byte[sheet.Width * cuts.Sum(c => c.C[3]) * 4];
                    var row = 0;
                    foreach (var (of, c) in cuts)
                    {
                        for (var y = 0; y < c[3]; y++)
                            Array.Copy(all, ((c[1] + y) * wide + c[0]) * 4, sheet.Pixels, (row + y) * sheet.Width * 4, c[2] * 4);
                        sheet.Cells[of] = new[] { 0, row, c[2], c[3], c[4], c[5] };
                        row += c[3];
                    }
                    _small[$"res://assets/sprites/{name.AsString()}"] = sheet;
                }
            }
        }
        return UseSmall && _smallFiles.Contains(file) ? _small.GetValueOrDefault(path) : null;
    }

    /// <summary>False: always the full sheets (for the self-test, to compare).</summary>
    public bool UseSmall { get; set; } = true;
    /// <summary>The frames on the small sheet, and how many full ones are unpacked (for the self-test).</summary>
    public IReadOnlyCollection<string> SmallFiles => _smallFiles;
    public int FullSheets => _sheets.Count;

    /// <summary>With "Save memory": what was unpacked to dress her goes again; the next change of clothes reads it anew.</summary>
    void SpareMemory()
    {
        if (!Ahead.Save) return;
        _sheets.Clear();
        _dyedSheets.Clear();
        _ownPixels.Clear();
    }

    Sheet SheetAt(string path)
    {
        if (_sheets.TryGetValue(path, out var sheet)) return sheet;
        _sheets[path] = sheet = new Sheet();
        if (!FileAccess.FileExists($"{path}.json")) return sheet;
        var img = Pixels(GD.Load<Texture2D>($"{path}.png"));
        sheet.Pixels = img.GetData();
        sheet.Width = img.GetWidth();
        foreach (var (file, cell) in Json.ParseString(FileAccess.GetFileAsString($"{path}.json")).AsGodotDictionary())
            sheet.Cells[file.AsString()] = cell.AsGodotArray().Select(v => v.AsInt32()).ToArray();
        return sheet;
    }

    /// <summary>The silly walk's changes are in sheets of their own (lily_items_build.SEPARATE), so drawing it anew leaves the others alone.</summary>
    const string SillySheets = "res://assets/sprites/items_silly";
    /// <summary>So are those of her climb up the beanstalk (lily_climb.py).</summary>
    const string ClimbSheets = "res://assets/sprites/items_climb";

    /// <summary>And her dance (lily_dance.py).</summary>
    const string DanceSheets = "res://assets/sprites/items_dance";

    static string? OwnSheets(string file) => file.StartsWith("silly") ? SillySheets : file.StartsWith("climb_") ? ClimbSheets : file.StartsWith("dance") ? DanceSheets : null;

    /// <summary>A sheet of an item (its own, or its loose or hung one), in the item's colours.</summary>
    Sheet ItemSheet(string sheet, Clothes.Item item, string file)
    {
        var path = $"{OwnSheets(file) ?? Clothes.ItemRoot}/{Clothes.BaseId(sheet)}";
        return item.Dye != null ? SheetAt(path, item, file) : SmallSheet(path, file) ?? SheetAt(path);
    }

    /// <summary>What she wears, as <see cref="Clothes.Key"/> writes it ("" = her own clothes).</summary>
    public string Outfit { get; private set; } = "";

    /// <summary>The items on her now, back to front.</summary>
    public IReadOnlyList<string> Worn => _worn;

    /// <summary>How often she has changed clothes (for the self-test).</summary>
    public int OutfitChanges { get; private set; }

    /// <summary>True if this can be put on: an outfit or a key whose art is installed ("" = her own clothes, always).</summary>
    public static bool HasOutfit(string id) => Clothes.Parse(id) != null;

    /// <summary>The outfits whose art is installed.</summary>
    public static string[] InstalledOutfits()
    {
        var root = Json.ParseString(FileAccess.GetFileAsString(Clothes.SetsPath)).AsGodotDictionary();
        return root["outfits"].AsGodotArray().Select(v => v.AsGodotDictionary()["id"].AsString())
            .Where(HasOutfit).OrderBy(s => s, StringComparer.Ordinal).ToArray();
    }

    /// <summary>A frame's picture as it is shown now (for the self-test).</summary>
    public Image FrameImage(string animation, int frame) => Pixels(_frames.GetFrameTexture(animation, frame));

    static Image Pixels(Texture2D texture)
    {
        var img = texture.GetImage();
        if (img.IsCompressed()) img.Decompress();
        if (img.GetFormat() != Image.Format.Rgba8) img.Convert(Image.Format.Rgba8);
        return img;
    }

    /// <summary>The picture of a file for what is worn; <paramref name="own"/> is the one with her own clothes on.</summary>
    Texture2D Dressed(string file, Texture2D own)
    {
        if (Outfit == "") return own;
        if (_composed.TryGetValue(file, out var done)) return done;
        return _composed[file] = Compose(file, own, _worn);
    }

    /// <summary>A frame with these things on (<paramref name="own"/> itself where nothing differs from her own).</summary>
    Texture2D Compose(string file, Texture2D own, IReadOnlyList<string> worn)
    {
        var sheets = new List<Sheet>();
        var changed = false;
        foreach (var (name, item) in Clothes.Sheets(Clothes.Laid(worn, file)))
        {
            var sheet = ItemSheet(name, item, file);
            if (!sheet.Cells.ContainsKey(file)) continue;
            changed |= !Clothes.IsOwn(item.Id) || name != item.Id;
            sheets.Add(sheet);
        }
        // nothing but her own things touch this picture, and all of them that do are on: it is her own frame
        changed |= Clothes.Dress(Array.Empty<string>()).Any(mine => !worn.Contains(mine) && ItemSheet(mine, Clothes.Find(mine)!, file).Cells.ContainsKey(file));
        if (!changed) return own;

        if (!_ownPixels.TryGetValue(file, out var was))
        {
            var img = Pixels(own);
            _ownPixels[file] = was = (img.GetData(), img.GetWidth(), img.GetHeight());
        }
        var (_, width, height) = was;
        var px = (byte[])was.Pixels.Clone();
        var bare = SmallSheet(BaseSheet, file) ?? SheetAt(OwnSheets(file) is { } apart ? $"{apart}/_base" : BaseSheet);
        bare.Apply(file, px, width, height, erase: true);
        bare.Apply(file, px, width, height, erase: false);
        foreach (var sheet in sheets) sheet.Apply(file, px, width, height, erase: true);       // first all that is taken away
        foreach (var sheet in sheets) sheet.Apply(file, px, width, height, erase: false);      // then what is painted, back to front
        return ImageTexture.CreateFromImage(Image.CreateFromData(width, height, false, Image.Format.Rgba8, px));
    }

    /// <summary>The bow's, claw line's and swing's arms in the clothes she wears now.</summary>
    void DressArms()
    {
        foreach (var (sprite, file) in (Rig?.Arms ?? Array.Empty<(Sprite2D, string)>()).Concat(Swinger?.Arms ?? Array.Empty<(Sprite2D, string)>()))
            if (sprite.Texture != null) sprite.Texture = Dressed(file, GD.Load<Texture2D>($"{SpriteDir}/{file}"));
    }

    /// <summary>Her standing picture in these things, without putting them on (for the wardrobe).</summary>
    public Texture2D? Preview(IEnumerable<string> items, string? wings = null, bool halo = false) =>
        Preview(items) is { } dressed ? wings == null && !halo ? dressed : WithExtras(dressed, wings, halo) : null;

    public Texture2D? Preview(IEnumerable<string> items)
    {
        if (!_ownFrames.TryGetValue("idle", out var idle) || idle.Count == 0) return null;
        var (file, own) = idle.Values.First();
        return Compose(file, own, Clothes.Dress(items.Where(Clothes.Installed)));
    }

    const int SideFrame = 4;            // the step of the side walk with her feet together: the nearest to standing

    /// <summary>
    /// Her from the side in these things, for the wardrobe. She faces left; with something of her own choosing on her pouch she
    /// faces right, since the pouch is on her right hip and only shows from there.
    /// </summary>
    public Texture2D? SidePreview(IEnumerable<string> items, string? wings = null, bool halo = false)
    {
        var worn = Clothes.Dress(items.Where(Clothes.Installed));
        var right = worn.Any(id => !Clothes.IsOwn(id) && Clothes.Find(id)!.Slots.Contains("pouch"));
        var animation = right ? "walkp_side" : "walk_side";
        if (!_ownFrames.TryGetValue(animation, out var walk) || !walk.TryGetValue(SideFrame, out var frame)) return null;
        var side = Compose(frame.File, frame.Tex, worn);
        if (wings != null || halo) side = WithExtras(side, wings, halo, animation, SideFrame);
        if (!right) return side;
        var turned = (Image)Pixels(side).Duplicate();      // (the side may be her own frame, unchanged)
        turned.FlipX();
        return ImageTexture.CreateFromImage(turned);
    }

    /// <summary>One thing by itself, as it looks on her standing (null: it does not show from the front).</summary>
    public Texture2D? ItemPicture(string id)
    {
        if (Clothes.Find(id) is not { } item || !_ownFrames.TryGetValue("idle", out var idle) || idle.Count == 0) return null;
        var file = idle.Values.First().File;
        var sheets = new[] { item.Loose, id }.Where(s => s != null).Select(s => ItemSheet(s!, item, file)).Where(s => s.Cells.ContainsKey(file)).ToList();
        if (sheets.Count == 0) return null;
        var left = sheets.Min(s => s.Cells[file][4]);
        var top = sheets.Min(s => s.Cells[file][5]);
        var w = sheets.Max(s => s.Cells[file][4] + s.Cells[file][2]) - left;
        var h = sheets.Max(s => s.Cells[file][5] + s.Cells[file][3]) - top;
        var px = new byte[w * h * 4];
        foreach (var sheet in sheets)
        {
            var c = sheet.Cells[file];
            for (var y = 0; y < c[3]; y++)
                for (var x = 0; x < c[2]; x++)
                {
                    var from = ((c[1] + y) * sheet.Width + c[0] + x) * 4;
                    if (sheet.Pixels[from + 3] > 1) Array.Copy(sheet.Pixels, from, px, ((c[5] - top + y) * w + c[4] - left + x) * 4, 4);
                }
        }
        var img = Image.CreateFromData(w, h, false, Image.Format.Rgba8, px);
        var used = img.GetUsedRect();
        if (used.Size.X == 0) return null;
        // a little thing is not blown up to fill the whole slot
        var side = Math.Max(24, Math.Max(used.Size.X, used.Size.Y));
        var square = Image.CreateEmpty(side, side, false, Image.Format.Rgba8);
        square.BlitRect(img, used, (new Vector2I(side, side) - used.Size) / 2);
        return ImageTexture.CreateFromImage(square);
    }

    /// <summary>
    /// The things worn about the head that lie over a frame, so a face or a mark beside the head does not show through a hat
    /// or a hood. Null: nothing there.
    /// </summary>
    List<Sheet>? CoverOf(string file)
    {
        List<Sheet>? covers = null;
        foreach (var (name, item) in Clothes.Sheets(_worn))
        {
            if (!item.Slots.Any(s => s is "head" or "face" or "neck" or "back")) continue;
            var sheet = ItemSheet(name, item, file);
            if (sheet.Cells.ContainsKey(file)) (covers ??= new()).Add(sheet);
        }
        return covers;
    }

    /// <summary>
    /// Changes what she wears (an outfit's id or a key, see <see cref="Clothes.Key"/>; null, "" or "own" = her own clothes). The
    /// animation playing carries on in the new clothes; a face that is set stays. The window's region follows after the usual wait
    /// for the picture. False when there is no such thing to wear.
    /// </summary>
    public bool SetOutfit(string? id)
    {
        if (Clothes.Parse(id) is not { } worn) return false;
        var key = Clothes.Key(worn);
        if (key == Outfit) return true;
        Outfit = key;
        _worn = worn;
        OutfitChanges++;
        _composed.Clear();

        foreach (var (anim, list) in _ownFrames)
        {
            var i = 0;
            foreach (var (file, tex) in list.Values)
            {
                _frames.SetFrame(anim, i, Dressed(file, tex), _frames.GetFrameDuration(anim, i));
                i++;
            }
        }
        _eyeFrames.Clear();
        foreach (var (k, list) in _ownEyes)
        {
            var lids = _eyeFrames[k] = new SortedDictionary<int, Texture2D>();
            foreach (var (n, (file, tex)) in list) lids[n] = Dressed(file, tex);
        }
        _eyeCentres = null;
        DressHang();
        DressArms();
        _faceCache.Clear();

        Measure();
        if (IsInsideTree())
        {
            RestartEyes();                  // (shows the lids and the face of the new clothes)
            ApplyHitboxAfterDraw();         // a hat or a cloak reaches past her own outline: the region grows once it has been drawn
        }
        SpareMemory();                      // (last: showing her face again reads some of it)
        return true;
    }
}
