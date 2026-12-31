using System;
using System.Collections.Generic;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// The patch or plant on the taskbar, and while she tends it her watering can, the water and the picked crop: one click-through
/// window (the rules of <see cref="OverlayWindow"/>), sized once for the whole life of a patch. Everything is given in desktop
/// pixels. Only the outline round what is drawn is let through; with nothing to draw it lets nothing through.
/// </summary>
public partial class PlantWindow : OverlayWindow
{
    public sealed class Scene
    {
        /// <summary>False while something else has the spot (a full-screen program, a button, she is hidden).</summary>
        public bool Out = true;
        public Texture2D? Plant, Can, Fist, Crop;
        public Vector2 PlantFoot;                 // the middle of the plant picture's bottom edge
        public Vector2 PlantSquash = Vector2.One;
        public Vector2 Hand;                      // her fist, on the can's handle
        public float CanTilt, CanScale = 1f;      // clockwise, for her facing left
        public float Pour = -1f;                  // below 0 = no water; else how long it has been pouring (s)
        public Vector2 CropAt;
        public float CropScale = 1f;
        public float Cry = -1f;                   // below 0 = silent; else how long it has been screaming (s)
        public Vector2 CryAt;                     // its mouth
        public readonly List<(Texture2D Picture, Vector2 At, float Alpha)> Notes = new();     // what rises from a plant (tunes, dust, a dream), the later over the earlier
        public float NotesWide = 34, NotesHigh = 100;      // the room they have, to either side of the plant and above the ground (art px)
        public bool Mirrored;                     // she faces right
    }

    public static readonly Vector2 CanGrip = new(16, 2), CanSpout = new(2, 4.5f);     // the can picture's (lily_plants.py)
    static readonly Color Loud = new("fff4c8"), Fading = new("f0b848");
    static readonly Color Light = new("d0f4ff"), Water = new("68c4ec");

    readonly Painter _painter = new() { TextureFilter = CanvasItem.TextureFilterEnum.Nearest, Visible = false };
    bool _inUse;

    public Scene Show { get; } = new();
    public bool InUse => _inUse;

    public PlantWindow() => AddChild(_painter);

    /// <summary>How far a scream is seen, art px.</summary>
    const int CryReach = 72;

    static float Art => BodySprite.ArtScale;

    /// <summary>Where the water leaves the can (desktop px).</summary>
    public static Vector2 Spout(Vector2 hand, float tilt, bool mirrored)
    {
        var v = ((CanSpout - CanGrip) * Art).Rotated(tilt);
        return hand + new Vector2(mirrored ? -v.X : v.X, v.Y);
    }

    public void Begin(Rect2I box)
    {
        var generation = Restart();
        _inUse = true;
        Hold();
        _painter.Visible = false;
        var cut = Fit(box);
        Position = cut.Position;
        Size = cut.Size;
        _painter.Scene = Show;
        _painter.Corner = cut.Position;
        Reveal(generation);
    }

    async void Reveal(int generation)
    {
        if (!await Settle(generation)) return;
        _painter.Visible = true;
        Redraw();
    }

    public void PutAway()
    {
        if (!_inUse) return;
        _inUse = false;
        Cancel();
        Hold();
        _painter.Visible = false;
        Show.Plant = null;
        EmptyHands();
        Size = IdleSize;
    }

    public void EmptyHands()
    {
        (Show.Can, Show.Fist, Show.Crop, Show.Pour, Show.Cry) = (null, null, null, -1f, -1f);
        Redraw();
    }

    public void Redraw()
    {
        if (!_inUse) return;
        _painter.QueueRedraw();
        if (_painter.Visible) Region();
    }

    void Region()
    {
        var points = new List<Vector2>();
        void Box(Vector2 a, Vector2 b)
        {
            var pad = new Vector2(2, 2) * Art;
            var min = new Vector2(Math.Min(a.X, b.X), Math.Min(a.Y, b.Y)) - pad - _painter.Corner;
            var max = new Vector2(Math.Max(a.X, b.X), Math.Max(a.Y, b.Y)) + pad - _painter.Corner;
            points.Add(min);
            points.Add(new Vector2(max.X, min.Y));
            points.Add(max);
            points.Add(new Vector2(min.X, max.Y));
        }
        if (Show.Out && Show.Plant is { } plant)
        {
            var size = plant.GetSize() * Art * 1.2f;                        // room for the bounce of a new stage
            Box(Show.PlantFoot - new Vector2(size.X / 2, size.Y), Show.PlantFoot + new Vector2(size.X / 2, 0));
        }
        if (Show.Out && Show.Notes.Count > 0)                                // (always the same box: it does not grow with each note)
            Box(Show.PlantFoot + new Vector2(-Show.NotesWide, -Show.NotesHigh) * Art, Show.PlantFoot + new Vector2(Show.NotesWide, 0) * Art);
        if (Show.Can is { } can)
        {
            var reach = Vector2.One * (can.GetWidth() * Art);
            Box(Show.Hand - reach, Show.Hand + reach);
            if (Show.Pour >= 0) Box(Spout(Show.Hand, Show.CanTilt, Show.Mirrored), Show.PlantFoot);
        }
        if (Show.Crop is { } crop)
        {
            var half = crop.GetSize() * Art / 2f;
            Box(Show.CropAt - half, Show.CropAt + half);
        }
        if (Show.Cry >= 0) Box(Show.CryAt - Vector2.One * CryReach * Art, Show.CryAt + Vector2.One * CryReach * Art);
        if (points.Count < 3) { Hold(); return; }
        DisplayServer.WindowSetMousePassthrough(Geometry2D.ConvexHull(points.ToArray()), GetWindowId());
    }

    sealed partial class Painter : Node2D
    {
        public Scene? Scene;
        public Vector2 Corner;                    // this window's corner on the desktop

        void Put(Texture2D picture, Vector2 at, Vector2 pivot, Vector2 scale, float angle = 0f)
        {
            DrawSetTransform((at - Corner).Round(), angle, scale * Art);
            DrawTexture(picture, -pivot);
            DrawSetTransform(Vector2.Zero);
        }

        public override void _Draw()
        {
            if (Scene is not { } s) return;
            if (s.Out && s.Plant is { } plant) Put(plant, s.PlantFoot, new Vector2(plant.GetWidth() / 2f, plant.GetHeight()), s.PlantSquash);
            if (s.Out)
                foreach (var (picture, at, alpha) in s.Notes)
                    DrawTextureRect(picture, new Rect2((at - Corner - picture.GetSize() * Art / 2f).Round(), picture.GetSize() * Art), false, new Color(1, 1, 1, alpha));
            var side = s.Mirrored ? -1f : 1f;
            if (s.Can is { } can)
            {
                Put(can, s.Hand, CanGrip, new Vector2(side, 1) * s.CanScale, s.CanTilt * side);
                if (s.Fist is { } fist) Put(fist, s.Hand, fist.GetSize() / 2f, new Vector2(side, 1));
                if (s.Pour >= 0) Drops(Spout(s.Hand, s.CanTilt, s.Mirrored), side, s.PlantFoot.Y - 3 * Art, s.Pour);
            }
            if (s.Crop is { } crop) Put(crop, s.CropAt, crop.GetSize() / 2f, Vector2.One * s.CropScale);
            if (s.Cry >= 0) Rings(s.CryAt, s.Cry);
        }

        /// <summary>The scream: arcs that widen to both sides of its mouth, thinner the farther they are, in whole art pixels.</summary>
        void Rings(Vector2 mouth, float time)
        {
            var n = Effects.Light ? 2 : 4;
            for (var i = 0; i < n; i++)
            {
                var t = (time * 1.5f + i / (float)n) % 1f;
                var r = 26 + (CryReach - 28) * t;
                var steps = (int)(r * 1.1f);
                for (var k = -steps / 2; k <= steps / 2; k++)
                {
                    if (t > 0.55f && (k & 3) == 0) continue;                  // it frays
                    var a = k / r + 0.05f * Mathf.Sin(k * 0.9f + time * 30);
                    for (var side = -1; side <= 1; side += 2)
                    {
                        var at = new Vector2(side * Mathf.Cos(a), Mathf.Sin(a)) * r;
                        DrawRect(new Rect2((mouth - Corner + at.Round() * Art).Round(), Vector2.One * Art), t < 0.5f ? Loud : Fading);
                    }
                }
            }
        }

        /// <summary>Short streaks from the spout, spreading as they fall, in whole art pixels.</summary>
        void Drops(Vector2 spout, float side, float floor, float time)
        {
            var drop = floor - spout.Y;
            for (var i = 0; i < Effects.Few(22); i++)
            {
                var t = (i * 0.618f + time * 1.4f) % 1f;
                var x = spout.X - side * (1 + 7 * Mathf.Sqrt(t) - (i % 3 - 1) * 2.5f * t) * Art;
                var y = spout.Y + drop * t * (0.65f + 0.35f * t);
                var at = (new Vector2(x, y) - Corner).Round();
                DrawRect(new Rect2(at, Vector2.One * Art), Light);
                DrawRect(new Rect2(at + new Vector2(0, Art), Vector2.One * Art), Water);
            }
        }
    }
}
