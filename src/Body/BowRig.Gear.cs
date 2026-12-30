using System;
using System.Linq;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

// How her bow and its string look (GearArt). The bow is a sprite cut from its sheet; the string is two strips, from the upper
// tie to the arrow's nock and from there to the lower tie. The upper one passes behind her head, so a thick string never
// covers her eye. A clock runs only while a bow or string that moves by itself is in view, and not in performance mode.
public sealed partial class BowRig
{
    GearArt.Bow _bowArt = null!;
    GearArt.Strip _stringArt = null!;
    (string Bow, string String)? _nextGear;
    readonly StringHalf _stringUp = new(), _stringLow = new();
    Timer? _gearClock;
    int _gearFrame;

    /// <summary>The bow and string she has now, by their ids.</summary>
    public string BowLook => _bowArt.Id;
    public string StringLook => _stringArt.Id;
    /// <summary>Which picture of a moving bow or string shows, and whether the clock that turns them runs (for the self-test).</summary>
    public int GearFrame => _gearFrame;
    public bool GearMoves { get; private set; }

    /// <summary>Something about the picture of the bow has changed (posed anew, another frame, shown or put away).</summary>
    public event Action? Posed;

    /// <summary>
    /// Gives her another bow or string (an unknown id: her own). While she has the bow in her hands the change waits until it is
    /// back in the pouch.
    /// </summary>
    public void SetGear(string bow, string strip)
    {
        if (!GearArt.Bows.ContainsKey(bow)) bow = GearArt.OwnBow;
        if (!GearArt.Strings.ContainsKey(strip)) strip = GearArt.OwnString;
        _nextGear = (bow, strip);
        if (!Front.Visible) TakeGear();
    }

    void TakeGear()
    {
        if (_nextGear is not { } next) return;
        _nextGear = null;
        _bowArt = GearArt.Bows[next.Bow];
        _stringArt = GearArt.Strings[next.String];
        _bow.Texture = _bowArt.Sheet;
        _bow.RegionEnabled = true;
        _bow.Offset = -_bowArt.Grip;
        _stringUp.Strip = _stringLow.Strip = _stringArt;
        _gearFrame = 0;
        _strung = GearArt.Strung(_bowArt, _stringArt);
        ShowGearFrame();
    }

    Texture2D? _strung;

    void LoadGear()
    {
        Back.AddChild(_stringUp);
        Front.AddChild(_stringLow);
        Front.MoveChild(_stringLow, 0);                                      // under the bow and her hand
        _gearClock = new Timer { WaitTime = GearArt.FrameSeconds };
        Front.AddChild(_gearClock);
        _gearClock.Timeout += () =>
        {
            _gearFrame = (_gearFrame + 1) % (Math.Max(1, _bowArt.Frames) * Math.Max(1, _stringArt.Frames));
            ShowGearFrame();
            Posed?.Invoke();
        };
        _nextGear = (GearArt.OwnBow, GearArt.OwnString);
        TakeGear();
    }

    void ShowGearFrame()
    {
        _bow.RegionRect = _bowArt.Region(_gearFrame, Pull / _drawLen);
        _stringUp.Frame = _stringLow.Frame = _gearFrame;
        _stringUp.QueueRedraw();
        _stringLow.QueueRedraw();
    }

    bool BowShown { set => _bow.Visible = _stringUp.Visible = _stringLow.Visible = value; }

    /// <summary>The bow is to be seen: in her hand, or on its way out of or into the pouch.</summary>
    public bool BowInView => Front.Visible && (_pouchMode ? PouchHold == "bow" : _bow.Visible);

    /// <summary>Called whenever the bow may have come into view or left it: the clock runs only while something moves.</summary>
    void GearSeen()
    {
        if (!Front.Visible) TakeGear();                                      // (a change that waited)
        if (_gearClock is not { } clock || !clock.IsInsideTree()) return;
        var run = Front.Visible && _bow.Visible && !Effects.Light && (_bowArt.Frames > 1 || _stringArt.Frames > 1);
        if (run == GearMoves) return;                                        // (not the timer's IsStopped: that is also true after a slow frame)
        GearMoves = run;
        if (run) clock.Start();
        else
        {
            clock.Stop();
            _gearFrame = 0;                                                  // (it comes out, and goes back, as the still picture)
            ShowGearFrame();
        }
    }

    /// <summary>How far behind the grip the string is, drawn back by <paramref name="pull"/>: never in front of where the bow's own string rests.</summary>
    float StringAt(float pull) => pull < 0f ? _bowArt.Rest + pull : Math.Max(_bowArt.Rest, pull);

    /// <summary>The ends of the string on a bow held at <paramref name="grip"/>, aimed along <paramref name="u"/>.</summary>
    static (Vector2 Up, Vector2 Low) Ties(GearArt.Bow bow, Vector2 grip, Vector2 u)
    {
        var up = new Vector2(u.Y, -u.X);
        if (up.Y > 0) up = -up;
        return (grip - u * bow.Up.X + up * bow.Up.Y, grip - u * bow.Low.X + up * bow.Low.Y);
    }

    // ---- a bow too long for her window ----

    /// <summary>How far (frame px) the bow may reach from her shoulder and still be inside her window however she aims.</summary>
    const float WindowRoom = 76f;

    /// <summary>The bow is longer than her window has room for: what sticks out is drawn by a window of its own (<see cref="BowWindow"/>).</summary>
    public bool LongBow => BowReach > WindowRoom;
    /// <summary>How far from her shoulder the bow reaches (frame px).</summary>
    public float BowReach => new Vector2(_upper + _fore + _hand + _bowArt.Grip.X, Math.Max(_bowArt.Grip.Y, _bowArt.Size.Y - _bowArt.Grip.Y)).Length();

    /// <summary>The same bow once more, for another window: placed like this rig's by <see cref="Follow"/>.</summary>
    public sealed partial class Copy : Node2D
    {
        readonly StringHalf _up = new() { UseParentMaterial = true }, _low = new() { UseParentMaterial = true };
        readonly Sprite2D _bow = Part(), _back = Part(), _front = Part();

        static Sprite2D Part() => new() { Centered = false, TextureFilter = TextureFilterEnum.Nearest, UseParentMaterial = true };

        public Copy()
        {
            foreach (var n in new Node2D[] { _back, _up, _low, _bow, _front }) AddChild(n);
        }

        static void Like(Sprite2D to, Sprite2D? from, bool shown)
        {
            to.Visible = shown && from is { Visible: true };
            if (!to.Visible) return;
            to.Texture = from!.Texture;
            to.RegionEnabled = from.RegionEnabled;
            if (from.RegionEnabled) to.RegionRect = from.RegionRect;
            to.Offset = from.Offset;
            to.Transform = from.Transform;
        }

        /// <summary>Takes over what the rig shows now; gives the corners of it (frame px).</summary>
        public Vector2[] Follow(BowRig rig)
        {
            var item = rig._pouchMode && rig.PouchHold == "bow";
            Like(_back, rig._itemBack, item);
            Like(_front, rig._itemFront, item);
            Like(_bow, rig._bow, !item);
            foreach (var (to, from) in new[] { (_up, rig._stringUp), (_low, rig._stringLow) })
            {
                to.Visible = !item && from.Visible;
                to.Strip = from.Strip;
                to.Frame = from.Frame;
                to.Set(from.A, from.B, from.From);
            }
            var shown = new[] { _bow, _back, _front }.FirstOrDefault(s => s.Visible);
            if (shown?.Texture == null) return Array.Empty<Vector2>();
            var size = shown.RegionEnabled ? shown.RegionRect.Size : shown.Texture.GetSize();
            var t = shown.Transform;
            var corners = new List<Vector2> { t * shown.Offset, t * (shown.Offset + new Vector2(size.X, 0)), t * (shown.Offset + size), t * (shown.Offset + new Vector2(0, size.Y)) };
            if (_up.Visible) corners.Add(_up.B);                             // the string drawn back
            return corners.ToArray();
        }
    }

    /// <summary>One half of the string: the strip repeated along a straight line, in one piece.</summary>
    internal sealed partial class StringHalf : Node2D
    {
        public GearArt.Strip? Strip;
        public int Frame;
        public Vector2 A { get; private set; }
        public Vector2 B { get; private set; }
        public float From { get; private set; }

        public StringHalf()
        {
            TextureFilter = TextureFilterEnum.Nearest;
            TextureRepeat = TextureRepeatEnum.Enabled;
        }

        /// <summary>From a point to another; <paramref name="from"/> = how much of the string has gone before, so the pattern runs on.</summary>
        public void Set(Vector2 a, Vector2 b, float from)
        {
            A = a; B = b; From = from;
            QueueRedraw();
        }

        public override void _Draw()
        {
            if (Strip is not { } s) return;
            var along = B - A;
            var length = along.Length();
            if (length < 0.01f) return;
            var u = along / length;
            var n = new Vector2(-u.Y, u.X) * (s.Rows / 2f);
            float x0 = From / s.Period, x1 = (From + length) / s.Period, y0 = Frame % s.Frames / (float)s.Frames, y1 = y0 + 1f / s.Frames;
            DrawPolygon(new[] { A - n, B - n, B + n, A + n }, new[] { Colors.White },
                new[] { new Vector2(x0, y0), new Vector2(x1, y0), new Vector2(x1, y1), new Vector2(x0, y1) }, s.Sheet);
        }
    }

    // ---- the wardrobe's preview: her aiming a bow, put together as a picture ----

    /// <summary>
    /// Her aiming <paramref name="bow"/>, fully drawn, as a picture for each frame. <paramref name="body"/> is the armless side
    /// body and <paramref name="arms"/> gives the arm pieces (by file) in the clothes to show; <paramref name="left"/> px were added on each side of
    /// the body's own frame.
    /// </summary>
    public Func<int, GearArt.Canvas> Aiming(string bow, string strip, Texture2D body, int left, Func<string, Texture2D> arms)
    {
        var b = GearArt.Bows.GetValueOrDefault(bow) ?? GearArt.Bows[GearArt.OwnBow];
        var s = GearArt.Strings.GetValueOrDefault(strip) ?? GearArt.Strings[GearArt.OwnString];
        var u = Vector2.Left;
        var reach = _upper + _fore + _hand;
        var head = Math.Max(0, Mathf.CeilToInt(b.Grip.Y + 2 - _nearShoulder.Y));      // a long bow reaches above her frame
        var ahead = Math.Max(0, Mathf.CeilToInt(b.Grip.X + 2 - (_nearShoulder.X - reach + left)));
        var off = new Vector2(left + ahead, head);
        var grip = _nearShoulder + u * reach + off;
        var nock = grip - u * Math.Max(_drawLen, b.Rest);
        var (up, low) = Ties(b, grip, u);
        var canvas = new Vector2I((int)body.GetSize().X + ahead, (int)body.GetSize().Y + head);

        // what does not move is put together once: behind the bow (far arm; the body comes after the string's upper half), and over it
        var far = new GearArt.Canvas(canvas.X, canvas.Y);
        var (fe, fu, ff) = TwoBone(_farShoulder + off, nock);
        far.Stamp(arms("bowpart_upperfar_00.png"), -_farUpper.Offset, _farShoulder + off, fu);
        far.Stamp(arms("bowpart_forefar_00.png"), -_farFore.Offset, fe, ff);
        var a = Mathf.Pi / 2;
        Texture2D upper = arms("bowpart_uppernear_00.png"), fore = arms("bowpart_forenear_00.png");
        return frame =>
        {
            var c = far.Copy();
            c.Lay(s, frame, up, nock);
            c.Stamp(body, Vector2.Zero, new Vector2(ahead, head));
            c.Lay(s, frame, nock, low, (nock - up).Length());
            c.Stamp(b.Sheet, b.Region(frame, 1f), b.Grip, grip);
            c.Stamp(upper, -_nearUpper.Offset, _nearShoulder + off, a);
            c.Stamp(fore, -_nearFore.Offset, _nearShoulder + u * _upper + off, a);
            if (_arrows.GetValueOrDefault("plain") is { } arrow) c.Stamp(arrow.Frames[0], arrow.Nock, nock, u.Angle());
            return c;
        };
    }
}
