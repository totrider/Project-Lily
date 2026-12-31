using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// The cow plant (pictures and moves: Art/Pipeline/lily_cow.py, assets/data/cowplant.json). It is drawn twice: the whole plant in a
/// window behind hers and only its jaws, tongue and skull in one in front of hers, so that she really goes in between its teeth.
/// It plays its moves by itself, each going over into the next; its owner (Brain.CowPlant.cs) says which one. Click-through, except
/// while <see cref="Clickable"/>. Places are in desktop pixels; art pixels are of a plant that faces left.
/// </summary>
public partial class CowPlant : Node
{
    sealed record Move(int[] Cells, int[] Ms, string Then);

    readonly Layer _back = new(), _front = new() { Front = true };
    readonly Timer _next = new() { OneShot = true };
    readonly Vector2I _cell;
    readonly float _foot;
    readonly Rect2[] _boxes;
    readonly Dictionary<string, Move> _moves;
    readonly Godot.Collections.Dictionary _data;
    Move? _move;
    int _step;
    bool _out = true, _clickable;
    float _shake, _fade = 1;
    Vector2 _squash = Vector2.One;
    Tween? _pop, _shaking;
    Action? _then;

    /// <summary>The window in front of hers was clicked while <see cref="Clickable"/>.</summary>
    public event Action? Clicked;
    /// <summary>It is showing what it was begun with.</summary>
    public event Action? Revealed;
    /// <summary>The middle of its roots, on the ground.</summary>
    public Vector2 Foot { get; private set; }
    /// <summary>Which way it holds its cake.</summary>
    public bool FacesRight { get; private set; }
    public bool InUse { get; private set; }
    public bool Leaving { get; private set; }
    public string Doing { get; private set; } = "";
    /// <summary>1 = as designed; the self-test speeds it up.</summary>
    public float Speed { get; set; } = 1;
    public Vector2 Cake => At("cake");
    public Vector2 Mouth => At("mouth");
    public Vector2 Belly => At("belly");
    public Vector2 Lips => At("lips");
    public int BackId => _back.GetWindowId();
    public int FrontId => _front.GetWindowId();
    /// <summary>All of its pictures are there.</summary>
    public bool Loaded { get; }

    static float Art => BodySprite.ArtScale;

    public CowPlant()
    {
        _data = Json.ParseString(FileAccess.GetFileAsString("res://assets/data/cowplant.json")).AsGodotDictionary();
        float[] Row(Variant v) => v.AsGodotArray().Select(x => x.AsSingle()).ToArray();
        var cell = Row(_data["cell"]);
        _cell = new Vector2I((int)cell[0], (int)cell[1]);
        _foot = _data["foot"].AsSingle();
        _boxes = _data["boxes"].AsGodotArray().Select(Row).Select(b => new Rect2(b[0], b[1], b[2] - b[0], b[3] - b[1])).ToArray();
        _moves = _data["moves"].AsGodotDictionary().ToDictionary(p => p.Key.AsString(), p =>
        {
            var m = p.Value.AsGodotDictionary();
            return new Move(m["cells"].AsGodotArray().Select(x => x.AsInt32()).ToArray(), m["ms"].AsGodotArray().Select(x => x.AsInt32()).ToArray(), m["then"].AsString());
        });
        _back.Picture.Texture = BodySprite.Part("cowplant_00.png");
        _front.Picture.Texture = BodySprite.Part("cowplant_01.png");
        Loaded = _back.Picture.Texture != null && _front.Picture.Texture != null;
        AddChild(_back);
        AddChild(_front);
        AddChild(_next);
        _next.Timeout += Step;
        _front.Pressed += () => { if (InUse && _clickable && _out) Clicked?.Invoke(); };
    }

    public void Open(Vector2I at) { _back.Open(at); _front.Open(at); }

    Vector2 At(string place)
    {
        var p = _data[place].AsGodotArray();
        return Desk(new Vector2(p[0].AsSingle(), p[1].AsSingle()));
    }

    Vector2 Desk(Vector2 art) => Foot + new Vector2((art.X - _foot) * (FacesRight ? -1 : 1), art.Y - _cell.Y) * Art;

    /// <summary>How far from its middle the cake is (px).</summary>
    public float CakeReach => (_foot - _data["cake"].AsGodotArray()[0].AsSingle()) * Art;

    /// <summary>The plant comes up at <paramref name="foot"/> with the move it starts with.</summary>
    public void Begin(Vector2 foot, bool facesRight, string move)
    {
        _pop?.Kill();
        (InUse, Leaving, _fade, _squash, _shake, _out, _clickable) = (true, false, 1, Vector2.One, 0, true, false);
        FacesRight = facesRight;
        Play(move);
        Place(foot);
    }

    /// <summary>The same plant in another place.</summary>
    public void Place(Vector2 foot)
    {
        Foot = foot;
        var a = Desk(Vector2.Zero);
        var b = Desk(_cell);
        var room = 6 * Art;                                                    // (for the bounce and the shaking)
        var box = new Rect2I((int)(Math.Min(a.X, b.X) - room), (int)(a.Y - room * 3), (int)(_cell.X * Art + 2 * room), (int)(_cell.Y * Art + room * 3));
        _back.Begin(box, () => { Lay(); Revealed?.Invoke(); });
        _front.Begin(box, () => { _front.MousePassthrough = !_clickable; Lay(); });
    }

    public void PutAway()
    {
        if (!InUse) return;
        (InUse, Leaving, _clickable, Doing, _move, _then) = (false, false, false, "", null, null);
        _next.Stop();
        _pop?.Kill();
        _shaking?.Kill();
        _back.PutAway();
        _front.PutAway();
    }

    /// <summary>It wilts back into the ground.</summary>
    public void Leave()
    {
        if (!InUse || Leaving) return;
        if (!_out) { PutAway(); return; }
        Leaving = true;
        Clickable = false;
        _pop?.Kill();
        _pop = CreateTween();
        _pop.TweenMethod(Callable.From<float>(f => { _squash = new Vector2(1 - 0.35f * f, 1 - 0.85f * f * f); _fade = Mathf.Clamp((1 - f) * 2.5f, 0, 1); Lay(); }), 0f, 1f, 0.9 / Speed);
        _pop.TweenCallback(Callable.From(PutAway));
    }

    /// <summary>False while something else has its place.</summary>
    public bool Out
    {
        get => _out;
        set { if (_out != value) { _out = value; Lay(); } }
    }

    public bool Clickable
    {
        get => _clickable;
        set { _clickable = value; if (_front.Showing) _front.MousePassthrough = !value; }
    }

    /// <summary>Plays a move; <paramref name="then"/> is called when it is through (for one that goes on for ever: never).</summary>
    public void Play(string move, Action? then = null)
    {
        if (!_moves.TryGetValue(move, out var m)) return;
        (Doing, _move, _step, _then) = (move, m, 0, then);
        Lay();
        Wait();
    }

    void Wait()
    {
        if (_move is not { } m) return;
        if (m.Cells.Length == 1 && _then == null && m.Then.Length == 0) { _next.Stop(); return; }
        var idle = m.Then.Length == 0 && Doing != "chew" && Effects.Light ? 2 : 1;
        _next.Start(m.Ms[_step] / 1000.0 * idle / Math.Max(0.1f, Speed));
    }

    void Step()
    {
        if (_move is not { } m) return;
        if (++_step >= m.Cells.Length)
        {
            var then = _then;
            _then = null;
            if (m.Then.Length > 0 && _moves.TryGetValue(m.Then, out var next)) (Doing, _move, _step) = (m.Then, next, 0);
            else _step = 0;
            Lay();
            Wait();
            then?.Invoke();
            return;
        }
        Lay();
        Wait();
    }

    /// <summary>It springs up into a new size of itself.</summary>
    public void Pop(float from)
    {
        _pop?.Kill();
        _pop = CreateTween();
        _pop.TweenMethod(Callable.From<float>(t =>
        {
            var up = 1 + 0.12f * Mathf.Sin(t * Mathf.Pi * 2.5f) * (1 - t);
            var s = Mathf.Lerp(from, 1, 1 - Mathf.Pow(1 - Math.Min(1, t * 1.8f), 3));
            _squash = new Vector2(s * (2 - up), s * up);
            Lay();
        }), 0f, 1f, 0.5 / Speed);
    }

    /// <summary>It gets a shaking: a knock from outside, or from inside.</summary>
    public void Shake(float hard = 2)
    {
        _shaking?.Kill();
        _shaking = CreateTween();
        _shaking.TweenMethod(Callable.From<float>(t => { _shake = Mathf.Round(Mathf.Sin(t * 26) * hard * (1 - t)); Lay(); }), 0f, 1f, 0.35 / Speed);
    }

    void Lay()
    {
        if (!InUse || _move is not { } m) return;
        var n = m.Cells[_step];
        // what a window lets through: everything this move draws, with a little room, so that it does not change with every picture
        var box = m.Cells.Select(c => _boxes[c]).Aggregate((a, b) => a.Merge(b));
        foreach (var layer in new[] { _back, _front })
        {
            if (!layer.Showing) continue;
            var pic = layer.Picture;
            pic.Visible = _out;
            pic.RegionRect = new Rect2(n * _cell.X, 0, _cell.X, _cell.Y);
            pic.Offset = new Vector2(-_foot, -_cell.Y);
            pic.Scale = new Vector2(FacesRight ? -1 : 1, 1) * _squash * Art;
            pic.Position = (Foot + new Vector2(_shake * Art, 0) - layer.Position).Round();
            pic.Modulate = new Color(1, 1, 1, _fade);
            if (!_out) { layer.Shut(); continue; }
            Vector2 a = Desk(box.Position), b = Desk(box.End);
            var min = new Vector2(Math.Min(a.X, b.X), a.Y - 10 * Art) - Vector2.One * 4 * Art - layer.Position;
            var max = new Vector2(Math.Max(a.X, b.X) + 4 * Art, Foot.Y) - layer.Position;
            layer.Let(new Rect2(min, max - min).Intersection(new Rect2(Vector2.Zero, layer.Size)));
        }
    }

    /// <summary>A click on it at a place in desktop pixels (a test).</summary>
    public void Click() { if (InUse && _clickable && _out) Clicked?.Invoke(); }

    sealed partial class Layer : OverlayWindow
    {
        static readonly bool Headless = DisplayServer.GetName() == "headless";
        public readonly Sprite2D Picture = new() { Centered = false, RegionEnabled = true, Visible = false, TextureFilter = CanvasItem.TextureFilterEnum.Nearest };
        public event Action? Pressed;
        public bool Showing { get; private set; }
        Rect2 _let;

        public Layer() => AddChild(Picture);

        /// <summary>The front one is clicked, the back one never.</summary>
        public bool Front { get; init; }
        protected override bool CatchesClicks => Front;

        public async void Begin(Rect2I box, Action shown)
        {
            var generation = Restart();
            Showing = false;
            MousePassthrough = true;
            Picture.Visible = false;
            Shut();
            var cut = Fit(box);
            Position = cut.Position;
            Size = cut.Size;
            if (!Headless && !await Settle(generation)) return;
            Showing = true;
            shown();
        }

        public void Shut() { _let = default; Hold(); }

        public void Let(Rect2 r)
        {
            if (r == _let || r.Size.X <= 0 || r.Size.Y <= 0) return;
            _let = r;
            DisplayServer.WindowSetMousePassthrough(new[] { r.Position, new Vector2(r.End.X, r.Position.Y), r.End, new Vector2(r.Position.X, r.End.Y) }, GetWindowId());
        }

        public void PutAway()
        {
            Cancel();
            Showing = false;
            MousePassthrough = true;
            Picture.Visible = false;
            Shut();
            Size = IdleSize;
        }

        public override void _Input(InputEvent e)
        {
            if (e is InputEventMouseButton { ButtonIndex: MouseButton.Left, Pressed: true }) Pressed?.Invoke();
        }
    }
}
