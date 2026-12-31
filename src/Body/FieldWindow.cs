using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// The tiberium field on the taskbar (rules of <see cref="OverlayWindow"/>): its pods, the blossom tree, and what flies about
/// (splinters, spores, motes). It only shows what its owner (Brain.Tiberium.cs) says is there; the light is its own affair: every pod
/// gleams at random moments, now and then one gleam runs through all of them. Click-through until the field is ripe
/// (<see cref="Clickable"/>), and even then only where something stands. The roots in the taskbar are in <see cref="RootsWindow"/>,
/// which never catches a click. Redrawn ten times a second, half of that in performance mode, and not at all while nothing shows.
/// </summary>
public partial class FieldWindow : OverlayWindow
{
    protected override bool CatchesClicks => true;
    /// <summary>One pod, or the blossom tree in the middle.</summary>
    public sealed class Pod
    {
        public int Shape;
        public float X;                          // its middle (desktop px)
        /// <summary>-1 = its spore is on the way, 0 = mound, 1 = closed, then opening up to <see cref="FieldArt.Full"/>.</summary>
        public int Step;
        public bool IsTree;
        /// <summary>How far the tree has come out of the ground (0..1).</summary>
        public float Rise;
        /// <summary>False while something else has its place.</summary>
        public bool Out = true;
        /// <summary>Harvested; <see cref="Gone"/> = given up, because its place stayed taken.</summary>
        public bool Cut, Gone;
        /// <summary>How deep its roots are when they run ahead of it (0..3); -1 = as its growth says.</summary>
        public int Roots = -1;
        public double Taken;                     // seconds its place has been taken

        public int Half => IsTree ? 30 : FieldArt.Shapes[Shape].Half;
        public bool Grown => !Cut && !Gone && (IsTree ? Rise >= 1 : Step >= FieldArt.Full);

        internal Sprite2D? Picture, Tree, Deep, TreeDeep, Creep;
        /// <summary>It has roots that creep far along the ground, those of the stone it came in.</summary>
        public bool Creeps => Creep != null;
        internal float Shown, Next, Gleam = -1, Strong, Phase, Swell;
    }

    sealed class Bit
    {
        public Vector2 At, Vel, To;
        public float Age, Life, Spin;
        public int What;                         // 0 splinter, 1 spore on its way to a place, 2 spore that drifts off, 3 mote
        public float High;                       // of a spore that was flung: the top of its arc (px above where it began); 0 = it floats
        public readonly List<Vector2> Tail = new();   // where a flung one was a moment ago, the newest last
    }

    const float Climb = 0.9f, Sheen = 1.0f, Breath = 0.9f;
    const int Side = 176, Above = 34;            // art px of room beside and above
    static readonly bool Headless = DisplayServer.GetName() == "headless";

    readonly RootsWindow _roots;
    readonly Node2D _stage = new() { Visible = false };
    readonly Painter _painter;
    readonly Timer _tick = new();
    readonly RandomNumberGenerator _dice = new();
    readonly List<Bit> _bits = new();
    readonly List<Vector2> _spores = new();
    float _clock, _run, _puff = -1, _fade = 1;
    Vector2 _foot;
    int[] _skyline = Array.Empty<int>();
    bool _inUse, _clickable;
    Tween? _leaving;

    public List<Pod> Pods { get; } = new();
    public string Kind { get; private set; } = "tib";
    public bool InUse => _inUse;
    public bool Leaving => _leaving != null;
    public int Flying => _bits.Count;
    /// <summary>1 = as designed; the self-test speeds it up.</summary>
    public float Speed { get; set; } = 1;
    /// <summary>The window is showing what it was begun with.</summary>
    public event Action? Revealed;
    /// <summary>A grown pod was clicked.</summary>
    public event Action<Pod>? Clicked;

    static float Art => BodySprite.ArtScale;

    public FieldWindow(RootsWindow roots)
    {
        _roots = roots;
        AddChild(_stage);
        _painter = new Painter { Field = this, TextureFilter = CanvasItem.TextureFilterEnum.Nearest, Visible = false };
        AddChild(_painter);
        AddChild(_tick);
        _tick.Timeout += Tick;
        SetProcess(false);
    }

    /// <summary>A click on a grown pod counts from now on (or no more).</summary>
    public bool Clickable
    {
        get => _clickable;
        set
        {
            _clickable = value;
            if (_inUse && _stage.Visible) MousePassthrough = !value;
        }
    }

    /// <summary>An empty field round <paramref name="foot"/> (desktop px, on the ground); <paramref name="depth"/> = how high the taskbar under it is (px).</summary>
    public void Begin(string kind, Vector2 foot, int depth)
    {
        _leaving?.Kill();
        _leaving = null;
        Clear();
        (Kind, _foot, _inUse, _clickable, _fade, _puff, _clock) = (kind, foot, true, false, 1, -1, 0);
        _run = _dice.RandfRange(14, 30);
        _painter.Bits = BodySprite.Part($"tibbit_{kind}_00.png");
        Move(foot, depth);
    }

    /// <summary>The same field round another place (its owner moves the pods).</summary>
    public void Move(Vector2 foot, int depth)
    {
        var generation = Restart();
        _foot = foot;
        Hold();
        MousePassthrough = true;
        _stage.Visible = _painter.Visible = false;
        _skyline = Array.Empty<int>();
        var (half, high) = ((int)(Side * Art), (int)((FieldArt.Tree[1] + Above) * Art));
        var box = Fit(new Rect2I((int)foot.X - half, (int)foot.Y - high, half * 2, high));
        Position = box.Position;
        Size = box.Size;
        _roots.Begin(new Rect2I(box.Position.X, (int)foot.Y, box.Size.X, Math.Min(depth, (int)(FieldArt.Deep[1] * Art))));
        Reveal(generation);
    }

    async void Reveal(int generation)
    {
        if (!Headless && !await Settle(generation)) return;
        _stage.Visible = _painter.Visible = true;
        MousePassthrough = !_clickable;
        Refresh();
        Revealed?.Invoke();
    }

    /// <summary>It fades, then the window is empty again.</summary>
    public void Leave()
    {
        if (!_inUse || _leaving != null) return;
        Clickable = false;
        if (!_stage.Visible || !Pods.Any(p => p.Out)) { PutAway(); return; }
        _leaving = CreateTween();
        _leaving.TweenMethod(Callable.From<float>(f => { _fade = f; Light(); }), 1f, 0f, 1.2 / Math.Max(0.1f, Speed));
        _leaving.TweenCallback(Callable.From(PutAway));
    }

    public void PutAway()
    {
        if (!_inUse) return;
        _leaving?.Kill();
        _leaving = null;
        _inUse = _clickable = false;
        Cancel();
        Hold();
        MousePassthrough = true;
        _stage.Visible = _painter.Visible = false;
        Clear();
        _roots.PutAway();
        Size = IdleSize;
    }

    void Clear()
    {
        _tick.Stop();
        SetProcess(false);
        foreach (var pod in Pods) Drop(pod);
        Pods.Clear();
        _bits.Clear();
        _spores.Clear();
    }

    static void Drop(Pod pod)
    {
        foreach (var part in new[] { pod.Picture, pod.Tree, pod.Deep, pod.TreeDeep, pod.Creep }) part?.QueueFree();
        (pod.Picture, pod.Tree, pod.Deep, pod.TreeDeep, pod.Creep) = (null, null, null, null, null);
    }

    public Pod Add(int shape, float x, int step)
    {
        var pod = new Pod { Shape = shape, X = x, Step = step, Phase = _dice.Randf(), Next = _clock + _dice.RandfRange(1, 6) };
        pod.Picture = FieldArt.Sprite("pod", Kind, shape, FieldArt.Cell.X, false);
        if (pod.Picture != null) _stage.AddChild(pod.Picture);
        pod.Deep = FieldArt.Sprite("deep", Kind, shape, FieldArt.Deep[0], true);
        if (pod.Deep != null) _roots.Stage.AddChild(pod.Deep);
        Pods.Add(pod);
        return pod;
    }

    /// <summary>
    /// The roots that crept out from under a meteor are this pod's from now on: the same picture in the same place, behind all that grows, so
    /// nothing is seen to change when the stone falls apart. Its bottom middle = the pod's place on the ground.
    /// </summary>
    public void KeepRoots(Pod pod, Texture2D? picture)
    {
        if (picture == null || pod.Creep != null) return;
        pod.Creep = new Sprite2D { Texture = picture, Centered = false, Scale = Vector2.One * Art, TextureFilter = CanvasItem.TextureFilterEnum.Nearest, RegionEnabled = true };
        _stage.AddChild(pod.Creep);
        _stage.MoveChild(pod.Creep, 0);
        Refresh();
    }

    /// <summary>The pod turns out to be a blossom tree: from now on it is the tree that grows.</summary>
    public void MakeTree(Pod pod)
    {
        pod.IsTree = true;
        pod.Tree = FieldArt.Sprite("tree", Kind, 0, FieldArt.Tree[0], false);
        pod.TreeDeep = FieldArt.Sprite("treedeep", Kind, 0, FieldArt.TreeDeep, true);
        if (pod.Tree != null) { _stage.AddChild(pod.Tree); _stage.MoveChild(pod.Tree, pod.Creeps ? 1 : 0); }      // (it comes up behind its heap of earth)
        if (pod.TreeDeep != null) _roots.Stage.AddChild(pod.TreeDeep);
    }

    /// <summary>The tree stands at its full height at once (debug).</summary>
    public void Finish(Pod tree) { tree.Shown = tree.Rise = 1; Refresh(); }
    public int RootsId => _roots.GetWindowId();

    /// <summary>Shows the pods as they are now. Call after changing any of them.</summary>
    public void Refresh()
    {
        if (!_inUse || !_stage.Visible) return;
        foreach (var pod in Pods) Lay(pod);
        Light();
        var showing = Pods.Any(p => p is { Out: true, Gone: false });
        if (showing && _tick.IsStopped()) _tick.Start(Effects.Light ? 0.2 : 0.1);
        else if (!showing) _tick.Stop();
        Region();
    }

    void Lay(Pod pod)
    {
        var shown = pod is { Out: true, Gone: false } && pod.Step >= 0;
        void Put(Sprite2D? part, bool visible, Rect2 region, float top)
        {
            if (part == null) return;
            part.Visible = visible;
            part.RegionRect = region;
            part.Position = new Vector2(Mathf.Round(pod.X - region.Size.X * Art / 2f) - Position.X, top);
        }
        var ground = _foot.Y - Position.Y;
        var (w, h) = (FieldArt.Cell.X, FieldArt.Base + 1);
        var step = pod.IsTree ? pod.Shown >= 0.98f ? -1 : 0 : pod.Cut ? FieldArt.Cut : pod.Step;
        Put(pod.Picture, shown && step >= 0, new Rect2(Math.Max(0, step) * w, 0, w, h), ground - h * Art);
        if (pod.Creep is { } creep) Put(creep, shown, new Rect2(Vector2.Zero, creep.Texture.GetSize()), ground - creep.Texture.GetHeight() * Art);
        var tree = FieldArt.Tree;
        var rows = Mathf.RoundToInt((tree[2] + 1) * pod.Shown);
        var draw = pod.Swell < -0.2f ? 0 : 1 + Mathf.RoundToInt(Mathf.Clamp(pod.Swell, 0, 1) * (tree[3] - 2));
        Put(pod.Tree, shown && rows > 0, new Rect2(draw * tree[0], 0, tree[0], Math.Max(1, rows)), ground - rows * Art);
        var deep = FieldArt.Deep;
        var grown = pod.IsTree || pod.Cut ? deep[2] - 1 : Math.Clamp(Math.Max(pod.Roots, (pod.Step - 1) * (deep[2] - 1) / Math.Max(1, FieldArt.Full - 1)), 0, deep[2] - 1);
        Put(pod.Deep, shown && !pod.IsTree && (pod.Step > 0 || pod.Roots >= 0), new Rect2(grown * deep[0], 0, deep[0], deep[1]), 0);
        Put(pod.TreeDeep, shown && pod.IsTree && pod.Shown > 0.3f, new Rect2(0, 0, FieldArt.TreeDeep, deep[1]), 0);
    }

    // ---- its light ----------------------------------------------------------------------------

    void Tick()
    {
        if (!_inUse) { _tick.Stop(); return; }
        var dt = (float)_tick.WaitTime * Speed;
        if (!IsProcessing()) _clock += dt;                                   // (while things fly, every frame moves the clock)
        var lit = Pods.Where(p => !p.Cut && !p.Gone && (p.IsTree || p.Step >= 2)).ToList();
        if (_clock >= _run && lit.Count > 1)
        {
            // one gleam runs through the field, from a pod at random
            _run = _clock + _dice.RandfRange(16, 40);
            var first = lit[_dice.RandiRange(0, lit.Count - 1)].X;
            foreach (var pod in lit) (pod.Next, pod.Strong) = (_clock + Math.Abs(pod.X - first) / (110 * Art), 1);
        }
        foreach (var pod in Pods)
        {
            var before = pod.Shown;
            pod.Shown = Mathf.MoveToward(pod.Shown, pod.Cut ? 0 : pod.Rise, dt * (pod.Cut ? 0.9f : 0.12f));      // the tree pushes up, or sinks back
            if (pod.IsTree && before != pod.Shown) Lay(pod);
            if (!lit.Contains(pod) || pod.IsTree) continue;
            if (_clock >= pod.Next && (pod.Gleam < 0 || _clock - pod.Gleam > Climb + Sheen))
            {
                pod.Gleam = _clock;
                if (pod.Strong <= 0) pod.Strong = _dice.RandfRange(0.55f, 1);
                pod.Next = _clock + Climb + Sheen + _dice.RandfRange(1.5f, 9) * (Effects.Light ? 2 : 1);
            }
            if (_dice.Randf() < (Effects.Light ? 0.02f : 0.05f))
                Fly(new Bit { What = 3, At = new Vector2(pod.X + _dice.RandfRange(-1, 1) * pod.Half * Art, _foot.Y - (12 + _dice.RandfRange(0, 10)) * Art), Life = _dice.RandfRange(1.4f, 2.6f), Spin = _dice.Randf() }, false);
        }
        if (!IsProcessing()) Drift(dt);
        Light();
        Region();
    }

    void Light()
    {
        foreach (var pod in Pods)
        {
            if (pod.Creep != null) pod.Creep.Modulate = new Color(1, 1, 1, _fade);
            var since = pod.Gleam < 0 ? 99 : _clock - pod.Gleam;
            var climb = since < Climb ? since / Climb : -1;
            var up = since is >= Climb and < Climb + Sheen ? (since - Climb) / Sheen : -1;
            if (since is >= Climb + Sheen and < 90) (pod.Gleam, pod.Strong) = (-1, 0);
            var slow = 0.07f * Mathf.Sin(Mathf.Tau * (_clock * 0.15f + pod.Phase)) + 0.06f * Mathf.Sin(Mathf.Tau * (_clock * 0.25f + pod.Phase * 3.7f));
            var breath = 0.92f + slow + (up >= 0 ? 0.42f * pod.Strong * Mathf.Sin(Mathf.Pi * up) : 0);
            if (pod.IsTree && _puff >= 0) climb = _clock - _puff is var t && t >= 0 && t < Climb ? t / Climb : -1;       // the sap rises before a breath
            foreach (var part in new[] { pod.Picture, pod.Tree, pod.Deep, pod.TreeDeep })
                if (part?.Material is ShaderMaterial m)
                {
                    m.SetShaderParameter("now", _clock + pod.Phase * 40);
                    m.SetShaderParameter("up", up);
                    m.SetShaderParameter("strong", pod.Strong);
                    m.SetShaderParameter("climb", climb);
                    m.SetShaderParameter("breath", breath);
                    m.SetShaderParameter("fade", _fade);
                }
        }
    }

    // ---- what flies about ----------------------------------------------------------------------

    void Fly(Bit bit, bool smooth = true)
    {
        _bits.Add(bit);
        if (smooth) SetProcess(true);
    }

    Vector2 Crown => new(Pods.Count > 0 ? Pods[0].X : _foot.X, _foot.Y - (FieldArt.Tree[2] - 12) * Art);

    /// <summary>The blossom tree draws breath and lets its spores go; one flies to each of the places (desktop x), landing within about 3 seconds.</summary>
    public void Puff(IEnumerable<float> places)
    {
        _spores.Clear();
        _spores.AddRange(places.Select(x => new Vector2(x, _foot.Y - 4 * Art)));
        _puff = _clock;
        SetProcess(true);
    }

    void Blow()
    {
        _puff = -1;
        foreach (var to in _spores)
            Fly(new Bit { What = 1, At = Crown, Vel = Crown, To = to, Life = 1.1f + Math.Abs(to.X - Crown.X) / (130 * Art), Spin = _dice.Randf() });
        _spores.Clear();
        for (var i = 0; i < Effects.Few(18); i++) DriftOff(Crown, 1);
    }

    /// <summary>Spores are flung out of <paramref name="mouth"/> (desktop px), one to each place (desktop x) in a high arc, the rest a cloud that blows away.</summary>
    public void Spew(Vector2 mouth, IEnumerable<float> places)
    {
        if (!_inUse) return;
        foreach (var x in places)
            Fly(new Bit
            {
                What = 1, At = mouth, Vel = mouth, To = new Vector2(x, _foot.Y - 4 * Art), Spin = _dice.Randf(),
                High = _dice.RandfRange(38, 62) * Art, Life = _dice.RandfRange(1.3f, 1.7f) + Math.Abs(x - mouth.X) / (260 * Art),
            });
        for (var i = 0; i < Effects.Few(22); i++) DriftOff(mouth, 1.6f);
    }

    void DriftOff(Vector2 from, float hard)
    {
        var a = _dice.RandfRange(-2.6f, -0.5f);
        Fly(new Bit { What = 2, At = from + new Vector2(_dice.RandfRange(-10, 10), 0) * Art, Vel = Vector2.FromAngle(a) * _dice.RandfRange(16, 44) * hard * Art, Life = _dice.RandfRange(0.7f, 1.5f) });
    }

    /// <summary>Splinters off a pod: a few for a knock, more when it breaks.</summary>
    public void Chip(Pod pod, bool breaks)
    {
        if (!_inUse || !pod.Out) return;
        var tall = (pod.IsTree ? 90 : FieldArt.Shapes[pod.Shape].Tall) * Art;
        for (var i = 0; i < Effects.Few(breaks ? pod.IsTree ? 26 : 13 : 4); i++)
            Fly(new Bit
            {
                What = 0, At = new Vector2(pod.X + _dice.RandfRange(-0.8f, 0.8f) * pod.Half * Art, _foot.Y - tall * _dice.RandfRange(0.3f, breaks ? 0.95f : 0.5f)),
                Vel = new Vector2(_dice.RandfRange(-1, 1) * 62, _dice.RandfRange(-105, -35)) * Art, Life = _dice.RandfRange(0.9f, 1.6f), Spin = _dice.RandfRange(-14, 14),
            });
        if (breaks && pod.IsTree) for (var i = 0; i < Effects.Few(36); i++) DriftOff(Crown + new Vector2(0, _dice.RandfRange(0, 60) * Art), 1.5f);
    }

    public override void _Process(double delta)
    {
        var dt = (float)Math.Min(delta, 0.1) * Speed;
        _clock += dt;
        if (_puff >= 0 && Pods.FirstOrDefault(p => p.IsTree) is { } tree)
        {
            var t = _clock - _puff - Climb * 0.5f;
            tree.Swell = t < 0 ? 0 : Mathf.Sin(Math.Min(1, t / Breath) * Mathf.Pi / 2);
            if (t >= Breath) { Blow(); tree.Swell = -0.5f; }
            Lay(tree);
        }
        else if (Pods.FirstOrDefault(p => p.IsTree && p.Swell != 0) is { } settling)
        {
            settling.Swell = Mathf.MoveToward(settling.Swell, 0, dt * 2.2f);
            Lay(settling);
        }
        Drift(dt);
        if (_puff < 0 && !_bits.Any(b => b.What < 3) && !Pods.Any(p => p.Swell != 0)) SetProcess(false);
        Region();
    }

    void Drift(float dt)
    {
        var floor = _foot.Y - Art;
        foreach (var b in _bits)
        {
            b.Age += dt;
            switch (b.What)
            {
                case 0:
                    b.Vel += new Vector2(0, 260 * Art * dt);
                    b.At += b.Vel * dt;
                    if (b.At.Y > floor) { b.At.Y = floor; b.Vel = new Vector2(b.Vel.X * 0.4f, -b.Vel.Y * 0.3f); b.Spin *= 0.4f; }
                    break;
                case 1:                                                       // up out of the crown, over, and down where it takes root
                    var q = Math.Min(1, b.Age / b.Life);
                    if (b.High > 0)                                            // flung: up fast, over the top, and down where it takes root
                    {
                        var up = 0.38f;
                        var rise = q < up ? Mathf.Sin(q / up * Mathf.Pi / 2) * b.High : b.High - (b.High + b.To.Y - b.Vel.Y) * Mathf.Pow((q - up) / (1 - up), 1.8f);
                        if (b.Tail.Count == 0 || b.Tail[^1].DistanceTo(b.At) > 3.5f * Art) b.Tail.Add(b.At);
                        if (b.Tail.Count > 7) b.Tail.RemoveAt(0);
                        b.At = new Vector2(Mathf.Lerp(b.Vel.X, b.To.X, Mathf.Pow(q, 0.85f)) + Art * Mathf.Sin(q * 12 + b.Spin * 6), b.Vel.Y - rise);
                        break;
                    }
                    b.At = new Vector2(Mathf.Lerp(b.Vel.X, b.To.X, Mathf.Pow(q, 0.9f)) + 2 * Art * Mathf.Sin(q * 14 + b.Spin * 6),
                        b.Vel.Y - 20 * Art * Mathf.Sin(Math.Min(1, q * 1.5f) * Mathf.Pi / 1.5f) + (b.To.Y - b.Vel.Y) * Mathf.Pow(q, 2.2f));
                    break;
                case 2:
                    b.Vel += new Vector2(0, 12 * Art * dt);
                    b.At += b.Vel * dt;
                    break;
                default:
                    b.At += new Vector2(Mathf.Sin((b.Age + b.Spin * 6) * 2.5f) * 5, -13) * Art * dt;
                    break;
            }
        }
        _bits.RemoveAll(b => b.Age >= b.Life);
        _painter.QueueRedraw();
    }

    // ---- what is let through, and clicks --------------------------------------------------------

    int TallOf(Pod p) => p.IsTree ? Mathf.RoundToInt(FieldArt.Tree[1] * p.Shown) + 14
        : p.Cut || p.Step < 2 ? FieldArt.Shapes[p.Shape].High + 14 : FieldArt.Shapes[p.Shape].Tall * p.Step / FieldArt.Full + 18;

    /// <summary>The outline of the field, as steps: high where a pod stands, low over its crust and roots, nothing between.</summary>
    void Region()
    {
        if (!_inUse || !_stage.Visible) return;
        const int step = 6;                                                   // art px a column
        var line = new int[Mathf.CeilToInt(Size.X / (step * Art))];
        void Raise(float from, float to, int high)
        {
            var (a, b) = ((int)Mathf.Floor((from - Position.X) / (step * Art)), (int)Mathf.Floor((to - Position.X) / (step * Art)));
            for (var i = Math.Max(0, a); i <= Math.Min(line.Length - 1, b); i++) line[i] = Math.Max(line[i], high);
        }
        foreach (var p in Pods.Where(p => p is { Out: true, Gone: false } && p.Step >= 0))
        {
            Raise(p.X - (p.Half + 26) * Art, p.X + (p.Half + 26) * Art, 14);
            if (p.Creep is { } creep) Raise(p.X - creep.Texture.GetWidth() * Art / 2, p.X + creep.Texture.GetWidth() * Art / 2, 14);
            var beside = p.IsTree ? 8 : p.Half * 0.7f + 12;
            Raise(p.X - (p.Half + beside) * Art, p.X + (p.Half + beside) * Art, TallOf(p));
        }
        if (Pods.Any(p => p.Out))
            foreach (var b in _bits.Where(b => b.What < 3))                     // things that fly far: a coarse column round each, a little ahead
                Raise(b.At.X - 14 * Art, b.At.X + 14 * Art, (Mathf.CeilToInt((_foot.Y - b.At.Y) / Art) / 12 + 2) * 12);
        if (line.AsSpan().SequenceEqual(_skyline)) return;
        _skyline = line;
        if (line.All(h => h == 0)) { Hold(); return; }
        var ground = (float)Size.Y;
        var points = new List<Vector2> { new(0, ground) };
        for (var i = 0; i < line.Length; i++)
        {
            if (i > 0 && line[i] == line[i - 1]) continue;
            var x = i * step * Art;
            points.Add(new Vector2(x, i == 0 ? ground : ground - line[i - 1] * Art));
            points.Add(new Vector2(x, ground - line[i] * Art));
        }
        points.Add(new Vector2(Size.X, ground - line[^1] * Art));
        points.Add(new Vector2(Size.X, ground));
        DisplayServer.WindowSetMousePassthrough(points.ToArray(), GetWindowId());
    }

    protected override void Hold()
    {
        _skyline = Array.Empty<int>();
        base.Hold();
    }

    /// <summary>The grown pod at a place in desktop pixels, or null.</summary>
    public Pod? At(Vector2 place) => Pods.Where(p => p.Grown && p.Out && Math.Abs(place.X - p.X) <= (p.Half * 1.3f + 4) * Art && place.Y >= _foot.Y - TallOf(p) * Art)
        .OrderBy(p => Math.Abs(place.X - p.X)).FirstOrDefault();

    public override void _Input(InputEvent e)
    {
        if (e is InputEventMouseButton { ButtonIndex: MouseButton.Left, Pressed: true } click) Click(click.Position + Position);
    }

    /// <summary>A click at a place in desktop pixels (the mouse, or a test).</summary>
    public void Click(Vector2 place)
    {
        if (_inUse && _clickable && At(place) is { } pod) Clicked?.Invoke(pod);
    }

    sealed partial class Painter : Node2D
    {
        public FieldWindow Field = null!;
        public Texture2D? Bits;

        public override void _Draw()
        {
            if (!Field.Pods.Any(p => p.Out)) return;
            var glow = FieldArt.Kinds[Field.Kind].Glow;
            Color Tone(int i, float a = 1) => new(glow[i].X, glow[i].Y, glow[i].Z, a * Field._fade);
            void Dot(Vector2 at, int dx, int dy, Color c) => DrawRect(new Rect2((at - Field.Position).Round() + new Vector2(dx, dy) * Art, Vector2.One * Art), c);
            foreach (var b in Field._bits)
            {
                var q = b.Age / b.Life;
                if (b.What == 0)
                {
                    if (Bits == null) continue;
                    var n = (int)Mathf.PosMod(b.Age * b.Spin, 8);
                    var side = Bits.GetHeight();
                    var at = (b.At - Field.Position).Round() - Vector2.One * side * Art / 2f;
                    DrawTextureRectRegion(Bits, new Rect2(at, Vector2.One * side * Art), new Rect2(n * side, 0, side, side), new Color(1, 1, 1, Math.Min(1, (1 - q) * 3) * Field._fade));
                }
                else if (b.What == 1 && b.High > 0)
                {
                    // a seed with light round it, and sparks along the way it came
                    for (var i = 0; i < b.Tail.Count; i++)
                    {
                        var k = (i + 1f) / b.Tail.Count;
                        Dot(b.Tail[i], 0, 0, Tone(k > 0.6f ? 5 : 3, 0.25f + 0.6f * k));
                        if (k > 0.6f) foreach (var (x, y) in new[] { (-1, 0), (1, 0), (0, -1), (0, 1) }) Dot(b.Tail[i], x, y, Tone(3, 0.6f * k));
                    }
                    for (var x = -4; x <= 4; x++) for (var y = -4; y <= 4; y++)
                        if (x * x + y * y is var d && d < 18) Dot(b.At, x, y, d > 9 ? Tone(4, 0.3f) : d > 5 ? Tone(2) : Tone(x + y < -1 ? 6 : x + y < 2 ? 5 : 4));
                }
                else if (b.What == 1)
                {
                    foreach (var (x, y) in new[] { (-2, 0), (2, 0), (0, -2), (0, 2) }) Dot(b.At, x, y, Tone(3));
                    for (var x = -1; x <= 1; x++) for (var y = -1; y <= 1; y++) Dot(b.At, x, y, Tone(x == 0 && y == 0 ? 6 : 4));
                }
                else
                {
                    Dot(b.At, 0, 0, Tone(q < 0.4f ? 6 : q < 0.7f ? 5 : 3));
                    if (b.What == 3 && q is > 0.2f and < 0.5f) foreach (var (x, y) in new[] { (-1, 0), (1, 0), (0, -1), (0, 1) }) Dot(b.At, x, y, Tone(4));
                }
            }
        }
    }
}

/// <summary>
/// The field's roots in the taskbar: an extra, drawn over the taskbar's own strip and never in the way of a click on it. Whatever
/// the taskbar does (it comes in front when it is used), nothing of the event depends on this window.
/// </summary>
public partial class RootsWindow : OverlayWindow
{
    static readonly bool Headless = DisplayServer.GetName() == "headless";
    public Node2D Stage { get; } = new() { Visible = false };

    public RootsWindow() => AddChild(Stage);

    public async void Begin(Rect2I strip)
    {
        var generation = Restart();
        Hold();
        Stage.Visible = false;
        if (strip.Size.X <= 0 || strip.Size.Y < 4) return;
        Position = strip.Position;
        Size = strip.Size;
        if (!Headless && !await Settle(generation)) return;
        Stage.Visible = true;
        DisplayServer.WindowSetMousePassthrough(new[] { Vector2.Zero, new Vector2(Size.X, 0), Size, new Vector2(0, Size.Y) }, GetWindowId());
    }

    public void PutAway()
    {
        Cancel();
        Hold();
        Stage.Visible = false;
        Size = IdleSize;
    }
}
