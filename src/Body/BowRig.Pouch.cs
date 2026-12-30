using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

// Taking things out of her hip pouch and putting them back (art and numbers by Art/Pipeline/lily_pouch.py, animations.json
// "pouch_rig"). The same arm pictures as the bow, both placed by two-bone inverse kinematics with the middle of the hand on
// the target (as the swing does). A fetch is a list of key poses: where each hand is, which hand holds the item, the item's
// angle and its scale. The item keeps its own picture and is only scaled: tiny at the pouch, full size once it is out, with a
// few sparkles while it is small. Putting back is the same keys played backwards.
// The pouch hangs on her right hip, so there are two fetches per item: "right" (the pouch is in view: the near hand dips behind
// it) and "left" (it is hidden on the far hip: the far arm reaches behind her, brings the item round and hands it over).
public sealed partial class BowRig
{
    /// <summary>One key pose (frame px, as drawn facing left). Hold: "" | "near" | "far" (the hand the item is in). Behind: the item is
    /// drawn behind her body. Dip: the pouch is drawn over the near hand (it is inside). Jiggle: the pouch is pushed off its place.
    /// Pull: her far hand has the string of the party popper in the near one.</summary>
    public sealed record PouchKey(Vector2 Near, Vector2 Far, float Seconds, string Ease, string Hold, float Scale, float Angle,
        bool Behind, bool Dip, bool Sparkle, Vector2 Jiggle, bool Pull = false);

    sealed record PouchItem(PouchKey[] Right, PouchKey[] Left, float Other);

    readonly Dictionary<string, PouchItem> _pouchItems = new();
    PouchKey[] _pat = Array.Empty<PouchKey>();
    Sprite2D? _itemBack, _itemFront, _pouchFront;
    Sparkles? _sparkles;
    Line2D? _pullString;
    Vector2 _pouchAt;
    bool _pouchMode;
    float _pouchTime;
    string _pouchItem = "";

    public bool HasPouch => _pouchItems.Count > 0 && _itemFront != null;
    public bool HasPouchItem(string item) => _pouchItems.ContainsKey(item) && ItemPicture(item) != null;

    /// <summary>The pouch is in view (she faces right, the body frame shows it): only then is it drawn over the dipping hand.</summary>
    public bool PouchInView { get; set; }

    /// <summary>The item in her hand while a fetch plays ("" = none), and how big it is drawn (1 = full size): for the self-test.</summary>
    public string PouchHold { get; private set; } = "";
    public float PouchItemScale { get; private set; } = 1f;

    /// <summary>The arms are placed by <see cref="ApplyFetch"/> (a fetch is playing); the bow, string, arrow and claw line are hidden.</summary>
    public bool PouchMode
    {
        get => _pouchMode;
        set
        {
            _pouchMode = value;
            if (value) { BowShown = false; GearSeen(); _arrow.Visible = false; if (_hookReady != null) _hookReady.Visible = false; if (_hookBody != null) _hookBody.Visible = false; }
            else
            {
                _nocking = false;
                if (_itemBack != null) _itemBack.Visible = false;
                if (_itemFront != null) _itemFront.Visible = false;
                if (_pouchFront != null) _pouchFront.Visible = false;
                if (_pullString != null) _pullString.Visible = false;
                _sparkles?.Clear();
                PouchHold = "";
                ShowHook();
            }
        }
    }

    public void LoadPouch(string dir, Godot.Collections.Dictionary cfg)
    {
        static Vector2 V(Variant v) { var a = v.AsGodotArray(); return new Vector2((float)a[0].AsDouble(), (float)a[1].AsDouble()); }
        static PouchKey[] Keys(Variant v)
        {
            var list = new List<PouchKey>();
            foreach (var k in v.AsGodotArray())
            {
                var d = k.AsGodotDictionary();
                list.Add(new PouchKey(V(d["near"]), V(d["far"]), (float)d["seconds"].AsDouble(), d["ease"].AsString(),
                    d["hold"].VariantType == Variant.Type.Nil ? "" : d["hold"].AsString(), (float)d["scale"].AsDouble(),
                    (float)d["angle"].AsDouble(), d["behind"].AsBool(), d["dip"].AsBool(), d["sparkle"].AsBool(), V(d["jiggle"])));
            }
            return list.ToArray();
        }
        Sprite2D Layer(Node parent, int index)
        {
            var s = new Sprite2D { Centered = false, TextureFilter = CanvasItem.TextureFilterEnum.Nearest, Visible = false };
            parent.AddChild(s);
            if (index >= 0) parent.MoveChild(s, index);
            return s;
        }
        foreach (var (name, v) in cfg["items"].AsGodotDictionary())
        {
            var d = v.AsGodotDictionary();
            var item = new PouchItem(Keys(d["right"]), Keys(d["left"]), (float)d["other"].AsDouble());
            if (item.Right.Length > 1 && item.Left.Length > 1) _pouchItems[name.AsString()] = item;
        }
        _pat = Keys(cfg["pat"]);
        _itemBack = Layer(Back, 0);                                          // behind her far arm and her body
        _itemFront = Layer(Front, 0);                                        // under her near arm: the hand closes over it
        _pullString = new Line2D { Width = 1f, DefaultColor = new Color("d8ccb0"), Visible = false };
        Front.AddChild(_pullString);
        Front.MoveChild(_pullString, 0);
        var pouch = cfg["pouch"].AsGodotDictionary();
        var file = $"{dir}/{pouch["file"].AsString()}";
        _pouchAt = V(pouch["at"]);
        _pouchFront = Layer(Front, -1);                                      // over her near hand
        _pouchFront.Texture = ResourceLoader.Exists(file) ? GD.Load<Texture2D>(file) : null;
        _sparkles = new Sparkles();
        Front.AddChild(_sparkles);
    }

    readonly Dictionary<string, (Texture2D Picture, Vector2 Grip)> _otherItems = new();

    /// <summary>A thing that is not part of this rig (a swing tool) but lives in the pouch too: its picture and where her hand grips it.</summary>
    public void AddPouchItem(string item, Texture2D picture, Vector2 grip) => _otherItems[item] = (picture, grip);

    /// <summary>The item's picture and its offset (her grip on it at the node's origin), or null.</summary>
    (Texture2D? Picture, Vector2 Offset)? ItemPicture(string item)
    {
        if (_otherItems.TryGetValue(item, out var o)) return (o.Picture, -o.Grip);
        if (item == "arrow")                                                 // the picture that also sits on the string and flies
        {
            return ArrowNow is { } art ? (art.Frames[0], -art.Nock) : null;
        }
        if (item == "bow") return (_strung, -GearArt.StrungGrip(_bowArt));     // with its string on, at rest
        return item == "hook" && _hookReady is { } s ? (s.Texture, s.Offset) : null;
    }

    /// <summary>The pose a fetch of <paramref name="item"/> ends in, as drawn: the aim (radians, up is positive) it is held out along.</summary>
    public float ReadyAim(string item) => _pouchItems.TryGetValue(item, out var it) ? Mathf.DegToRad(it.Left[^1].Angle) : 0f;

    /// <summary>Where her near hand grips an item held out along <paramref name="aim"/> at the end of a fetch (frame px, facing left).</summary>
    public Vector2 ReadyGrip(float aim) => _nearShoulder + new Vector2(-Mathf.Cos(aim), -Mathf.Sin(aim)) * (_upper + _fore + _hand);

    /// <summary>
    /// The keys of one fetch (take out: played from the first to the last). The last key is the pose she then uses the item from:
    /// it held out along <paramref name="aim"/> (radians, up is positive), so the fetch runs on into the aiming without a jump.
    /// </summary>
    public PouchKey[] FetchKeys(string item, bool right, float aim)
    {
        var it = _pouchItems[item];
        var keys = (PouchKey[])(right ? it.Right : it.Left).Clone();
        var u = new Vector2(-Mathf.Cos(aim), -Mathf.Sin(aim));
        var grip = _nearShoulder + u * (_upper + _fore + _hand);
        keys[^1] = keys[^1] with { Near = grip, Far = grip - u * it.Other, Angle = Mathf.RadToDeg(aim) };
        return keys;
    }

    // ---- The party popper: held out in the near hand, tipped to where it is fired, its string in the far hand ----

    /// <summary>The popper's picture (Art/Pipeline/lily_traps.py): her grip on it, and from there to its mouth, to the end of its
    /// neck, to the end of the string as it hangs, and how far back she pulls that (art px).</summary>
    public static readonly Vector2 PopperGrip = new(16f, 21.5f);
    public const float PopperMouth = 17f;
    const float PopperTail = 2.5f, PopperString = 6f, PopperPulled = 13f;

    /// <summary>Where her near hand holds a popper fired along <paramref name="aim"/> (radians, up is positive; frame px, facing left), and the
    /// way it points. The arm rises less than the popper, and comes down again for a steep shot: it never crosses her face.</summary>
    public (Vector2 Grip, Vector2 Way) PopperPose(float aim)
    {
        var up = Mathf.RadToDeg(aim);
        var arm = Mathf.DegToRad(up <= 45f ? Math.Max(-20f, up * 0.3f) : Mathf.Lerp(13.5f, -4f, (up - 45f) / 45f));
        return (_nearShoulder + new Vector2(-Mathf.Cos(arm), -Mathf.Sin(arm)) * (_upper + _fore + _hand) * 0.92f, new Vector2(-Mathf.Cos(aim), -Mathf.Sin(aim)));
    }

    /// <summary>
    /// The keys of one shot, from holding it out (<paramref name="ready"/>) and back to that: she aims and takes the string (up to
    /// <c>Aimed</c> seconds), holds still for <paramref name="wait"/>, pulls (it goes off at <c>Bang</c>), and lowers it after <paramref name="after"/>.
    /// </summary>
    public (PouchKey[] Keys, float Aimed, float Bang) PopperKeys(PouchKey ready, float aim, float wait, float after)
    {
        var (grip, way) = PopperPose(aim);
        var aims = ready with { Near = grip, Far = grip - way * PopperString, Angle = Mathf.RadToDeg(aim) - 90f, Seconds = 0.35f, Ease = "inout" };
        var holds = aims with { Seconds = wait, Pull = true };
        var pulls = aims with { Far = grip - way * PopperPulled, Seconds = 0.08f, Ease = "in", Pull = true };
        var kicks = pulls with { Near = grip - way * 3f, Seconds = 0.05f, Ease = "out", Pull = false };
        var steadies = kicks with { Near = grip, Seconds = 0.2f, Ease = "inout" };
        var keys = new[] { ready, aims, holds, pulls, kicks, steadies, steadies with { Seconds = after }, ready with { Seconds = 0.3f, Ease = "inout" } };
        return (keys, aims.Seconds, aims.Seconds + holds.Seconds + pulls.Seconds);
    }

    // ---- One arrow: the bow is out in her near hand, the draw hand fetches the arrow and lays it on the string ----

    bool _nocking;
    float _nockBack;

    /// <summary>The draw hand is fetching an arrow (see <see cref="ApplyNock"/>).</summary>
    public bool Nocking => _nocking;
    public bool HasArrowFetch => HasPouchItem("arrow");
    /// <summary>How long fetching one arrow takes.</summary>
    public float NockSeconds => _pouchItems.TryGetValue("arrow", out var it) ? Seconds(it.Left) : 0f;

    /// <summary>
    /// Starts fetching an arrow (the <see cref="ArrowKind"/> set now) with the bow held out; the draw hand starts
    /// <paramref name="handBack"/> px behind her grip on the bow, where the last shot left it.
    /// </summary>
    public void BeginNock(float handBack)
    {
        _nocking = true;
        _nockBack = handBack;
        _pouchItem = "arrow";
        var src = ItemPicture("arrow");
        foreach (var s in new[] { _itemBack, _itemFront })
        {
            if (s == null) continue;
            s.Texture = src?.Picture;
            s.Offset = src?.Offset ?? Vector2.Zero;
        }
        _pouchTime = 0f;
    }

    /// <summary>
    /// Shows the arrow fetch at <paramref name="time"/> seconds (it may run either way): the bow arm and the bow along the
    /// current <see cref="Aim"/>, the draw hand along the keys, ending with the arrow on the string along that aim.
    /// </summary>
    public void ApplyNock(bool right, float time)
    {
        if (!_nocking || !_pouchItems.TryGetValue("arrow", out var it)) return;
        Pull = 0f; HandBack = 0f; ArrowOn = false;
        Update();                                                            // the bow arm, the bow, the string
        var keys = (PouchKey[])(right ? it.Right : it.Left).Clone();
        var u = new Vector2(-Mathf.Cos(Aim), -Mathf.Sin(Aim));
        var grip = _nearShoulder + u * (_upper + _fore + _hand);
        keys[0] = keys[0] with { Far = grip - u * Math.Max(_nockBack, _bowArt.Rest) };
        keys[^1] = keys[^1] with { Far = grip - u * _bowArt.Rest, Angle = Mathf.RadToDeg(Aim) + 180f };      // (the arrow's picture points right)
        ApplyFetch(keys, time);
    }

    /// <summary>The arrow is on the string (or the fetch was cut short): the fetch's own pictures go; the rig shows the arrow from here.</summary>
    public void EndNock()
    {
        if (!_nocking) return;
        _nocking = false;
        if (_itemBack != null) _itemBack.Visible = false;
        if (_itemFront != null) _itemFront.Visible = false;
        if (_pouchFront != null) _pouchFront.Visible = false;
        _sparkles?.Clear();
        PouchHold = "";
    }

    /// <summary>The pat on the pouch after something went back in: from the standing pose (the fetch's first key) and back to it.</summary>
    public PouchKey[] PatKeys(PouchKey stands)
    {
        var keys = new PouchKey[_pat.Length + 1];
        keys[0] = stands;
        _pat.CopyTo(keys, 1);
        return keys;
    }

    public static float Seconds(PouchKey[] keys)
    {
        var t = 0f;
        for (var i = 1; i < keys.Length; i++) t += keys[i].Seconds;
        return t;
    }

    /// <summary>Starts a fetch of <paramref name="item"/>: the rig shows the pouch poses from now on (see <see cref="ApplyFetch"/>).</summary>
    public void BeginFetch(string item, PouchKey[] keys, float time)
    {
        _pouchItem = item;
        PouchMode = true;
        var src = ItemPicture(item);
        foreach (var s in new[] { _itemBack, _itemFront })
        {
            if (s == null) continue;
            s.Texture = src?.Picture;
            s.Offset = src?.Offset ?? Vector2.Zero;                          // her grip on it sits at the node's origin
        }
        _pouchTime = time;
        ApplyFetch(keys, time);
    }

    /// <summary>
    /// Shows the fetch at <paramref name="time"/> seconds along its keys (it may run either way). Between two keys the hands, the
    /// angle and the scale are blended; who holds the item, the pouch over the hand and the sparkles are those of the later key.
    /// </summary>
    public void ApplyFetch(PouchKey[] keys, float time)
    {
        var dt = Math.Abs(time - _pouchTime);
        _pouchTime = time;
        var i = 1;
        var t = Math.Max(0f, time);
        while (i < keys.Length - 1 && t > keys[i].Seconds) { t -= keys[i].Seconds; i++; }
        var a = keys[i - 1];
        var b = keys[i];
        var f = b.Seconds <= 0f ? 1f : Mathf.Clamp(t / b.Seconds, 0f, 1f);
        var e = b.Ease switch { "in" => f * f, "out" => 1f - (1f - f) * (1f - f), "inout" => f * f * (3f - 2f * f), _ => f };
        var near = a.Near.Lerp(b.Near, e);
        var far = a.Far.Lerp(b.Far, e);

        if (!_nocking)                                                       // (fetching an arrow, the near arm holds the bow)
        {
            var (ne, nu, nf) = ArmTo(_nearShoulder, near);
            Put(_nearUpper, _nearShoulder, nu);
            Put(_nearFore, ne, nf);
        }
        var (fe, fu, ff) = ArmTo(_farShoulder, far);
        Put(_farUpper, _farShoulder, fu);
        Put(_farFore, fe, ff);

        var held = b.Hold != "";
        var at = b.Hold == "far" ? far : near;
        var scale = Mathf.Lerp(a.Hold == "" ? b.Scale : a.Scale, b.Scale, e);
        PouchHold = held ? _pouchItem : "";
        PouchItemScale = scale;
        if (_itemBack != null && _itemFront != null)
        {
            _itemBack.Visible = held && b.Behind;
            _itemFront.Visible = held && !b.Behind;
            var s = b.Behind ? _itemBack : _itemFront;
            s.Position = at;
            s.Rotation = Mathf.DegToRad(Mathf.Lerp(a.Hold == "" ? b.Angle : a.Angle, b.Angle, e));
            s.Scale = new Vector2(scale, scale);
        }
        if (_pouchFront != null)
        {
            _pouchFront.Visible = b.Dip && PouchInView && _pouchFront.Texture != null;
            _pouchFront.Position = _pouchAt + a.Jiggle.Lerp(b.Jiggle, e).Round();
        }
        if (_pullString != null)
        {
            _pullString.Visible = b.Pull;
            if (b.Pull) _pullString.Points = new[] { near + (far - near).Normalized() * PopperTail, far };
        }
        _sparkles?.Step(dt, held && b.Sparkle, at);
        if (!_nocking) Posed?.Invoke();
    }

    /// <summary>Two-bone inverse kinematics with the middle of the hand on the target; the elbow always bends the same way (back when the
    /// hand is low, down when it is held out).</summary>
    (Vector2 Elbow, float Upper, float Fore) ArmTo(Vector2 shoulder, Vector2 target)
    {
        var fore = _fore + _hand;
        var d0 = target - shoulder;
        var d = Mathf.Clamp(d0.Length(), 3f, _upper + fore - 0.3f);
        var dir = d0.Length() > 0.001f ? d0.Normalized() : Vector2.Left;
        var a = (d * d + _upper * _upper - fore * fore) / (2 * d);
        var h = Mathf.Sqrt(Mathf.Max(_upper * _upper - a * a, 0f));
        var elbow = shoulder + dir * a + new Vector2(dir.Y, -dir.X) * h;
        var wrist = shoulder + dir * d;
        return (elbow, Mathf.Atan2(-(elbow.X - shoulder.X), elbow.Y - shoulder.Y), Mathf.Atan2(-(wrist.X - elbow.X), wrist.Y - elbow.Y));
    }

    /// <summary>Little twinkles around the item while it is small: each one a pixel or a four-point star that fades (frame pixels).</summary>
    sealed partial class Sparkles : Node2D
    {
        const float Life = 0.32f, Every = 0.035f, Spread = 9f;
        static readonly Color[] Colours = { new("fff6c8"), new("9fe8ff"), new("ffffff") };
        readonly List<(Vector2 At, float Age, int Kind)> _list = new();
        float _since;

        public int Count => _list.Count;

        public void Clear()
        {
            if (_list.Count == 0) return;
            _list.Clear();
            QueueRedraw();
        }

        public void Step(float dt, bool emit, Vector2 around)
        {
            for (var i = _list.Count - 1; i >= 0; i--)
            {
                var s = _list[i];
                if (s.Age + dt >= Life) _list.RemoveAt(i); else _list[i] = (s.At, s.Age + dt, s.Kind);
            }
            if (emit)
            {
                _since += dt;
                if (_list.Count == 0 || _since >= Every)
                {
                    _since = 0f;
                    var off = Vector2.Right.Rotated(GD.Randf() * Mathf.Tau) * (3f + GD.Randf() * Spread);
                    _list.Add(((around + off).Floor(), 0f, (int)(GD.Randi() % 6)));
                }
            }
            QueueRedraw();
        }

        public override void _Draw()
        {
            foreach (var (at, age, kind) in _list)
            {
                var c = Colours[kind % 3];
                c.A = 1f - age / Life;
                DrawRect(new Rect2(at, Vector2.One), c);
                if (kind < 3 && age < Life * 0.6f)                           // a star: four points, gone before the middle fades
                {
                    DrawRect(new Rect2(at + Vector2.Left, Vector2.One), c);
                    DrawRect(new Rect2(at + Vector2.Right, Vector2.One), c);
                    DrawRect(new Rect2(at + Vector2.Up, Vector2.One), c);
                    DrawRect(new Rect2(at + Vector2.Down, Vector2.One), c);
                }
            }
        }
    }
}
