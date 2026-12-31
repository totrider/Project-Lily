using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// What a meteor is on the ground (rules of <see cref="OverlayWindow"/>): first only a glow where it is going to strike, then the rock in its
/// crater, red-hot and cooling, the cracks in it, the broken rock, and what hopped out of it. The rock (once it has cooled) and what lies
/// there take a click. A frame callback only while something moves or glows. The way down is <see cref="MeteorSky"/>; its owner is Brain.Meteor.cs.
/// </summary>
public partial class MeteorWindow : OverlayWindow
{
    public sealed class Loot
    {
        public Texture2D Picture = null!;
        public string Find = "";
        public float X;                          // where it lies, or will (desktop px)
        public float Fly, Late, Gone = -1;       // 0 = in the rock, 1 = it lies there; seconds until it hops out; below 0 = still to be had
        public Func<Vector2>? To;                // she is catching it: where it flies to
        public Action? Caught;
        public Vector2 From;
        public float Toss;
        public bool Tucked;                      // it sticks in the leathery egg (MeteorWindow.Egg.cs)
        public bool Lies => Fly >= 1 && Gone < 0 && To == null;
    }

    sealed class Bit { public Vector2 At, Vel; public float Age, Life, Fall; public Color Colour; public Texture2D? Picture; public bool Smoke; }

    protected override bool CatchesClicks => true;

    /// <summary>The pictures' size (art px): the bottom middle is the place on the ground.</summary>
    public const int Wide = 92, High = 58;
    const float HopSeconds = 0.8f, TakeSeconds = 0.4f, TossSeconds = 0.55f, FadeSeconds = 1.4f;
    static readonly bool Headless = DisplayServer.GetName() == "headless";

    readonly Painter _painter;
    readonly Timer _glint = new() { OneShot = true };
    readonly RandomNumberGenerator _dice = new();
    readonly List<Bit> _bits = new();
    readonly Texture2D?[] _rock = new Texture2D?[5], _hot = new Texture2D?[4], _chips = new Texture2D?[3];
    readonly Texture2D?[] _roots = new Texture2D?[8];
    Texture2D? _crater;
    float _comes = 3.4f;
    string _kind = "stone";
    float _clock, _puff, _jolt, _fade;
    bool _shown, _bare;
    Rect2 _region;

    /// <summary>"" (none), "mark" (it is coming), "rock", "bare" (only the crater), "leave".</summary>
    public string State { get; private set; } = "";
    public bool InUse => State.Length > 0;
    public Vector2 Foot { get; private set; }
    /// <summary>0 = whole ... 3 = nearly through, 4 = open.</summary>
    public int Stage { get; private set; }
    /// <summary>1 = fresh from the sky, 0 = cold.</summary>
    public float Heat { get; private set; }
    /// <summary>Seconds it takes to cool.</summary>
    public float CoolSeconds { get; set; } = 9;
    public float Speed { get; set; } = 1;
    /// <summary>How far its roots have grown out of the stone and into the ground (0..1; only a tiberium one has any).</summary>
    public float Rooted { get; private set; }
    public bool Rooting { get; private set; }
    const float RootSeconds = 2.6f;
    /// <summary>False while something else has its place.</summary>
    public bool Out { get; set; } = true;
    public List<Loot> Lying { get; } = new();
    public event Action? Cooled;
    /// <summary>The user clicked the cold rock.</summary>
    public event Action? RockClicked;
    public event Action<Loot>? LootClicked;

    static float Art => BodySprite.ArtScale;

    public MeteorWindow()
    {
        _painter = new Painter { Of = this, TextureFilter = CanvasItem.TextureFilterEnum.Nearest, Visible = false };
        AddChild(_painter);
        AddChild(_glint);
        _glint.Timeout += Glitter;
        AddChild(_beep);
        _beep.Timeout += Beep;
        SetProcess(false);
        _dice.Randomize();
        Has("stone");
    }

    /// <summary>All the pictures for this kind are there.</summary>
    public bool Has(string kind)
    {
        static void Fill(Texture2D?[] row, string name) { for (var i = 0; i < row.Length; i++) row[i] = BodySprite.Part($"{name}_{i:00}.png"); }
        _kind = kind;
        _crater = BodySprite.Part("meteor_crater_00.png");
        if (IsEgg) return HasEgg() && _crater != null;
        if (kind == "junk" && !DressJunk()) return false;
        if (kind is "dino" or "junk") kind = "stone";            // (what is in the first shows only when it breaks: NestWindow; the second is MeteorWindow.Junk.cs)
        Fill(_rock, "meteor_rock" + kind);
        Fill(_hot, "meteor_hot" + kind);
        Fill(_chips, "meteor_chip" + kind);
        Fill(_roots, "meteor_root" + kind);
        return _crater != null && new[] { _rock, _hot, _chips }.All(row => row.All(p => p != null));
    }

    /// <summary>Something is coming down here.</summary>
    public void Begin(string kind, Vector2 foot, float seconds)
    {
        var generation = Restart();
        PutAway();
        Has(kind);
        (Foot, Stage, Heat, Out, State, _clock, _jolt, _fade) = (foot, 0, 0, true, "mark", 0, 0, 0);
        (Rooted, Rooting, _comes, _bare) = (0, false, seconds, false);
        ResetEgg();
        ResetJunk();
        var (half, high) = ((int)(104 * Art), (int)(150 * Art));
        var fit = Fit(new Rect2I((int)foot.X - half, (int)foot.Y - high, half * 2, high));
        Position = fit.Position;
        Size = fit.Size;
        SetProcess(true);
        Reveal(generation);
    }

    async void Reveal(int generation)
    {
        if (!Headless && !await Settle(generation)) return;
        _painter.Visible = _shown = true;
        Refresh();
    }

    public void PutAway()
    {
        if (!InUse) return;
        State = "";
        Cancel();
        _bits.Clear();
        Lying.Clear();
        ResetJunk();
        _glint.Stop();
        SetProcess(false);
        _shown = false;
        Hold();
        MousePassthrough = true;
        _painter.Visible = false;
        Size = IdleSize;
    }

    protected override void Hold()
    {
        _region = default;
        base.Hold();
    }

    /// <summary>It has struck: there it lies, glowing.</summary>
    public void Land()
    {
        if (State != "mark") return;
        (State, Heat, _puff) = ("rock", 1, 0.8f);
        SetProcess(true);
    }

    /// <summary>A blow: bits fly, and it is this far gone now.</summary>
    public void Crack(int stage)
    {
        if (State != "rock") return;
        Stage = Math.Clamp(stage, 0, 4);
        _jolt = 1;
        if (IsJunk) KnockJunk();
        Chips(Stage == 4 ? 16 : 7);
        SetProcess(true);
    }

    /// <summary>Its roots as they are when they have finished growing: what grows out of it keeps them.</summary>
    public Texture2D? GrownRoots => _roots[^1];

    /// <summary>Roots come out from under the stone and creep off along the ground on both sides.</summary>
    public void TakeRoot()
    {
        if (State != "rock" || _roots[0] == null) return;
        Rooting = true;
        SetProcess(true);
    }

    /// <summary>The shell has burst to pieces: only its crater is left.</summary>
    public void Burst()
    {
        if (State != "rock") return;
        Chips(24);
        State = "bare";
        _bare = true;
        SetProcess(true);
    }

    void Chips(int count)
    {
        for (var i = 0; i < Effects.Few(count); i++)
            _bits.Add(new Bit
            {
                At = Foot + new Vector2(_dice.RandfRange(-12, 12), _dice.RandfRange(-26, -12)) * Art, Vel = Vector2.FromAngle(-_dice.RandfRange(0.12f, 0.88f) * Mathf.Pi) * _dice.RandfRange(50, 150) * Art,
                Life = 1.5f, Fall = 380, Picture = _chips[_dice.RandiRange(0, 2)],
            });
        for (var i = 0; i < Effects.Few(count); i++)
            _bits.Add(new Bit { At = Foot - new Vector2(0, 20 * Art), Vel = Vector2.FromAngle(_dice.Randf() * Mathf.Tau) * _dice.RandfRange(20, 110) * Art, Life = _dice.RandfRange(0.2f, 0.5f), Fall = 60, Colour = MeteorSky.Tone(_kind, _dice.RandiRange(0, 3)) });
    }

    /// <summary>Something that was inside: it hops out and comes to lie at <paramref name="x"/>.</summary>
    public Loot Spill(Texture2D picture, string find, float x, float late)
    {
        var loot = new Loot { Picture = picture, Find = find, X = x, Late = late };
        Lying.Add(loot);
        SetProcess(true);
        return loot;
    }

    /// <summary>Up it flies to her hands.</summary>
    public void Throw(Loot loot, Func<Vector2> to, Action caught)
    {
        if (!loot.Lies) return;
        (loot.From, loot.To, loot.Caught, loot.Toss) = (Place(loot), to, caught, 0);
        SetProcess(true);
    }

    /// <summary>She was called away while it was in the air: it drops back to where it lay.</summary>
    public void Drop()
    {
        foreach (var l in Lying) (l.To, l.Caught) = (null, null);
        Refresh();
    }

    public void Take(Loot loot)
    {
        if (loot.Gone >= 0) return;
        loot.Gone = 0;
        Twinkle(Place(loot), 10);
        SetProcess(true);
    }

    /// <summary>It is over: what is left fades.</summary>
    public void Leave()
    {
        if (!InUse || State == "leave") return;
        State = "leave";
        SetProcess(true);
    }

    void Twinkle(Vector2 at, int count)
    {
        for (var i = 0; i < Effects.Few(count); i++)
            _bits.Add(new Bit { At = at, Vel = Vector2.FromAngle(_dice.Randf() * Mathf.Tau) * _dice.RandfRange(6, 36) * Art, Life = _dice.RandfRange(0.25f, 0.6f), Colour = MeteorSky.Tone(_kind, _dice.RandiRange(0, 1)) });
    }

    /// <summary>The middle of a thing (desktop px).</summary>
    public Vector2 Place(Loot loot)
    {
        var rest = new Vector2(loot.X, Foot.Y - loot.Picture.GetHeight() * Art / 2 - (loot.Tucked ? 32 * Art : 0));
        if (loot.To is { } to)
        {
            var (t, end) = (loot.Toss, to());
            return new Vector2(Mathf.Lerp(loot.From.X, end.X, t), Mathf.Lerp(loot.From.Y, end.Y, t) - 26 * Art * 4 * t * (1 - t) * (1 - 0.5f * t));
        }
        if (loot.Fly >= 1) return rest - new Vector2(0, loot.Gone > 0 ? 18 * Art * Mathf.Sin(loot.Gone * Mathf.Pi / 2) : 0);
        const float down = 0.8f;
        if (loot.Fly > down) return rest - new Vector2(0, 5 * Art * Mathf.Sin((loot.Fly - down) / (1 - down) * Mathf.Pi));
        var k = loot.Fly / down;
        return new Vector2(Mathf.Lerp(Foot.X, rest.X, k), Mathf.Lerp(Foot.Y - 18 * Art, rest.Y, k) - 40 * Art * 4 * k * (1 - k));
    }

    public override void _Process(double delta)
    {
        var dt = (float)Math.Clamp(delta, 0.001, 0.05) * Speed;
        _clock += dt;
        _jolt = Math.Max(0, _jolt - dt * 6);
        if (!TickEgg(dt)) return;
        var junkMoves = TickJunk(dt);
        if (Rooting && (Rooted = Math.Min(1, Rooted + dt / RootSeconds)) >= 1) Rooting = false;
        if (State == "rock" && Heat > 0)
        {
            Heat = Math.Max(0, Heat - dt / CoolSeconds);
            if ((_puff -= dt) <= 0 && !(IsJunk && Junk == "slab"))      // (that one is not even warm)
            {
                _puff = Effects.Every(0.16f + 0.5f * (1 - Heat));
                _bits.Add(new Bit { At = Foot + new Vector2(_dice.RandfRange(-11, 11), -26) * Art, Vel = new Vector2(_dice.RandfRange(-4, 4), _dice.RandfRange(-20, -12)) * Art, Life = _dice.RandfRange(0.8f, 1.4f), Smoke = true });
            }
            if (Heat <= 0) { Cooled?.Invoke(); if (!InUse) return; }
        }
        foreach (var l in Lying.ToList())
        {
            if (l.Gone >= 0) { l.Gone += dt / TakeSeconds; continue; }
            if (l.To != null)
            {
                if ((l.Toss += dt / TossSeconds) < 1) continue;
                var caught = l.Caught;
                Lying.Remove(l);
                caught?.Invoke();
                if (!InUse) return;
                continue;
            }
            if ((l.Late -= dt) > 0 || l.Fly >= 1) continue;
            l.Fly = Math.Min(1, l.Fly + dt / HopSeconds);
        }
        Lying.RemoveAll(l => l.Gone >= 1);
        foreach (var b in _bits)
        {
            b.Age += dt;
            b.Vel.Y += b.Fall * Art * dt;
            b.At += b.Vel * dt;
            if (b.Picture != null && b.At.Y > Foot.Y - 3 * Art && b.Vel.Y > 0) b.Age = b.Life;
        }
        _bits.RemoveAll(b => b.Age >= b.Life);
        if (State == "leave" && (_fade += dt / FadeSeconds) >= 1) { PutAway(); return; }
        if (State is "rock" or "bare" && Heat <= 0 && !Rooting && !_eggPlays && !junkMoves && _jolt <= 0 && _bits.Count == 0 && Lying.All(l => l.Lies))
        {
            SetProcess(false);
            if (_kind != "stone" && !_bare || Lying.Count > 0) _glint.Start(_dice.RandfRange(1.6f, 4.5f));
        }
        Refresh();
    }

    /// <summary>Now and then a small glint, somewhere on it or on what lies there.</summary>
    void Glitter()
    {
        if (!InUse || IsProcessing()) return;
        var lying = Lying.Where(l => l.Lies).ToList();
        if (IsEgg && !EggOpen && State == "rock") StirEgg();
        else if (Out)
            Twinkle(lying.Count > 0 ? Place(lying[_dice.RandiRange(0, lying.Count - 1)]) + new Vector2(_dice.RandfRange(-3, 3), -3) * Art
                : Foot + new Vector2(_dice.RandfRange(-12, 12), _dice.RandfRange(-34, -12)) * Art, 3);
        SetProcess(true);
    }

    // ---- what is let through, and clicks --------------------------------------------------------

    bool RockThere => State == "rock" && Heat <= 0 && Stage < 4 && Out && !EggOpen;
    float Tall => IsEgg ? EggHigh : IsJunk ? 30 : State == "rock" && Stage < 4 ? 44 : 28;

    public void Refresh()
    {
        if (!InUse || !_shown) return;
        _painter.QueueRedraw();
        MousePassthrough = !(RockThere || (Out && Lying.Any(l => l.Lies)));
        // no larger than what shows: this window can be clicked, so what is under it must stay within reach
        Rect2? box = null;
        void Add(Rect2 r) => box = box?.Merge(r) ?? r;
        if (Out && State is not "mark") Add(new Rect2(Foot - new Vector2(Wide / 2f, Tall) * Art, new Vector2(Wide, Tall) * Art));
        if (Out && IsJunk && State is not "mark") AddJunk(Add);
        if (Out && Rooted > 0) Add(new Rect2(Foot - new Vector2(74, 28) * Art, new Vector2(148, 28) * Art));
        if (State == "mark") Add(new Rect2(Foot - new Vector2(40, 10) * Art, new Vector2(80, 10) * Art));
        foreach (var b in _bits) if (Out) Add(new Rect2(b.At - Vector2.One * 6 * Art, Vector2.One * 12 * Art));
        foreach (var l in Lying) if (Out) Add(new Rect2(Place(l) - Vector2.One * 14 * Art, Vector2.One * 28 * Art));
        if (box is not { } all) { if (_region.Size != Vector2.Zero) Hold(); return; }
        const int step = 16;
        var (a, z) = (((all.Position - Position) / step).Floor() * step, ((all.End - Position) / step).Ceil() * step);
        var want = new Rect2(a, z - a).Intersection(new Rect2(Vector2.Zero, Size));
        if (want == _region || want.Size.X < 3 || want.Size.Y < 3) return;
        _region = want;
        DisplayServer.WindowSetMousePassthrough(new[] { want.Position, new Vector2(want.End.X, want.Position.Y), want.End, new Vector2(want.Position.X, want.End.Y) }, GetWindowId());
    }

    public override void _Input(InputEvent e)
    {
        if (e is InputEventMouseButton { ButtonIndex: MouseButton.Left, Pressed: true } click) Click(click.Position + Position);
    }

    /// <summary>A click at a place in desktop pixels (the mouse, or a test).</summary>
    public void Click(Vector2 place)
    {
        if (!InUse || !Out) return;
        var hit = Lying.Where(l => l.Lies && Place(l).DistanceTo(place) <= 14 * Art).OrderBy(l => Place(l).DistanceTo(place)).FirstOrDefault();
        if (hit != null) LootClicked?.Invoke(hit);
        else if (RockThere && (IsJunk ? JunkBox : new Rect2(Foot - new Vector2(24, IsEgg ? 56 : 44) * Art, new Vector2(48, IsEgg ? 56 : 44) * Art)).HasPoint(place)) RockClicked?.Invoke();
    }

    sealed partial class Painter : Node2D
    {
        public MeteorWindow Of = null!;

        void Put(Texture2D? picture, Vector2 middle, float scale, float alpha, Color? tint = null)
        {
            if (picture == null) return;
            var size = picture.GetSize() * Art * scale;
            DrawTextureRect(picture, new Rect2((middle - Of.Position - size / 2).Round(), size), false, (tint ?? Colors.White) with { A = alpha });
        }

        public override void _Draw()
        {
            if (!Of.Out) return;
            var fade = 1 - Of._fade;
            if (Of.State == "mark")                                              // its light on the ground, brighter the nearer it comes
            {
                var t = Math.Min(1, Of._clock / Of._comes);
                var tone = MeteorSky.Tone(Of._kind, 2);
                for (var i = 3; i >= 1; i--)
                {
                    var (half, high) = (Mathf.Round((10 + 26 * t) * i / 3), i + 1);
                    for (var y = 0; y < high; y++)
                    {
                        var wide = Mathf.Round(half * Mathf.Sqrt(1 - y * y / (float)(high * high)));
                        DrawRect(new Rect2(Of.Foot - Of.Position - new Vector2(wide, y + 1) * Art, new Vector2(wide * 2, 1) * Art), tone with { A = 0.06f + 0.22f * t });
                    }
                }
                return;
            }
            var shake = Of._jolt > 0 ? new Vector2(Mathf.Round(Mathf.Sin(Of._jolt * 14) * 1.4f), 0) * Art : Vector2.Zero;
            var at = Of.Foot - new Vector2(0, High * Art / 2) + shake;
            if (Of.IsEgg) DrawEgg(shake, fade);
            else if (Of.IsJunk) DrawJunk(shake, fade);
            else Put(Of._bare || (Of.State == "leave" && Of.Stage < 4) ? Of._crater : Of._rock[Of.Stage], at, 1, fade);
            // a plain stone cools through red (its yellow turned olive over the dark crust); the others only fade, each in its own light
            var ember = Math.Clamp(Of.Heat * 1.35f, 0, 1);
            var red = Of._kind is "stone" or "dino" ? new Color(1, 0.3f + 0.7f * ember, 0.12f + 0.88f * ember) : Colors.White;
            if (!Of.IsEgg && !Of.IsJunk && Of.State == "rock" && Of.Heat > 0 && Of.Stage < 4)
                Put(Of._hot[Of.Stage], at, 1, ember * (0.93f + 0.07f * Mathf.Sin(Of._clock * 5)), red);
            if (Of.Rooted > 0) Put(Of._roots[Math.Min(7, (int)(Of.Rooted * 8))], Of.Foot - new Vector2(0, High * Art / 2), 1, fade);
            foreach (var l in Of.Lying)
                if (l.Late <= 0 && !(l is { Tucked: true, To: null, Gone: < 0 })) Put(l.Picture, Of.Place(l), l.Gone >= 0 ? 1 + 0.3f * l.Gone : 1, l.Gone >= 0 ? Math.Max(0, 1 - l.Gone) : 1);
            foreach (var b in Of._bits)
            {
                if (b.Picture != null) { Put(b.Picture, b.At, 1, 1); continue; }
                var p = ((b.At - Of.Position) / Art).Round() * Art;
                if (b.Smoke)
                {
                    var age = b.Age / b.Life;
                    var half = age < 0.3f ? 1 : age < 0.7f ? 2 : 3;
                    for (var y = -half; y <= half; y++)
                    {
                        var wide = Math.Abs(y) == half ? half - 1 : half;
                        DrawRect(new Rect2(p + new Vector2(-wide, y) * Art, new Vector2(wide * 2 + 1, 1) * Art), new Color(0.78f, 0.76f, 0.8f, 0.5f * (1 - age)));
                    }
                    continue;
                }
                DrawRect(new Rect2(p, Vector2.One * Art), b.Colour);
                if (b.Age > b.Life * 0.4f) continue;
                foreach (var d in new[] { Vector2.Left, Vector2.Right, Vector2.Up, Vector2.Down }) DrawRect(new Rect2(p + d * Art, Vector2.One * Art), b.Colour.Darkened(0.12f));
            }
        }
    }
}
