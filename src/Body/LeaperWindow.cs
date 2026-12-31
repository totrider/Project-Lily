using System;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// What jumps out of the leathery egg (rules of <see cref="OverlayWindow"/>): the creature, the puddle it lands in, its splashes, dust and
/// signs. It has no clock of its own: <see cref="MeteorWindow"/> plays the scene and Brain.Egg.cs hands on where it is. It can be clicked
/// from its landing until it has run off the edge of its screen.
/// </summary>
public partial class LeaperWindow : OverlayWindow
{
    protected override bool CatchesClicks => true;

    const float High = 210, Behind = 70, FadeSeconds = 1.4f;       // art px: above the ground, and past the egg on its far side

    readonly Painter _painter;
    Texture2D? _sheet;
    EggTape _tape = new();
    Vector2 _foot;
    int _side = -1, _shot;
    float _part, _fade, _jolt;
    bool _shown;
    Rect2 _region, _last;

    /// <summary>"" (none), "play", "rest" (only its puddle), "leave".</summary>
    public string State { get; private set; } = "";
    public bool InUse => State.Length > 0;
    /// <summary>It has run off the screen.</summary>
    public bool Gone { get; private set; }
    public float Speed { get; set; } = 1;
    /// <summary>Clicked, and where (desktop px).</summary>
    public event Action<Vector2>? Clicked;

    static float Art => BodySprite.ArtScale;
    /// <summary>The drawings are for an egg with her on its left.</summary>
    float Way => _side < 0 ? 1 : -1;

    public LeaperWindow()
    {
        _painter = new Painter { Of = this, TextureFilter = CanvasItem.TextureFilterEnum.Nearest, Visible = false };
        AddChild(_painter);
        SetProcess(false);
        Has();
    }

    public bool Has()
    {
        _sheet = BodySprite.Part("meteor_eggguest_00.png");
        _tape = EggTape.Load();
        return _sheet != null && _tape.Shots.Count > 0;
    }

    /// <summary>The egg at <paramref name="foot"/> opens, and it will leap to that side; it stays on <paramref name="screen"/>.</summary>
    public void Begin(Vector2 foot, int side, Rect2I screen)
    {
        var generation = Restart();
        PutAway();
        (_foot, _side, _shot, _part, _fade, _jolt, Gone, State) = (foot, side, 0, 0, 0, 0, false, "play");
        var (near, far) = (foot.X - side * Behind * Art, side < 0 ? screen.Position.X : screen.End.X);
        var left = Math.Max(screen.Position.X, (int)Math.Min(near, far));
        var right = Math.Min(screen.End.X, (int)Math.Max(near, far));
        var fit = Fit(new Rect2I(left, (int)(foot.Y - High * Art), right - left, (int)(High * Art)));
        Position = fit.Position;
        Size = fit.Size;
        Reveal(generation);
    }

    async void Reveal(int generation)
    {
        if (DisplayServer.GetName() != "headless" && !await Settle(generation)) return;
        _painter.Visible = _shown = true;
        Refresh();
    }

    public void PutAway()
    {
        if (!InUse) return;
        State = "";
        Cancel();
        SetProcess(false);
        _shown = false;
        Hold();
        MousePassthrough = true;
        _painter.Visible = false;
        Size = IdleSize;
    }

    protected override void Hold()
    {
        (_region, _last) = (default, default);
        base.Hold();
    }

    /// <summary>This moment of the scene.</summary>
    public void Show(int shot, float part)
    {
        if (State != "play") return;
        (_shot, _part) = (shot, part);
        if (Landed && Guest is { } it && (_side < 0 ? it.End.X < Position.X : it.Position.X > Position.X + Size.X)) Gone = true;
        Refresh();
    }

    /// <summary>Only its puddle is left.</summary>
    public void Rest()
    {
        if (State != "play") return;
        State = "rest";
        Refresh();
    }

    public void Leave()
    {
        if (!InUse || State == "leave") return;
        State = "leave";
        SetProcess(true);
    }

    public override void _Process(double delta)
    {
        var dt = (float)Math.Clamp(delta, 0.001, 0.05) * Speed;
        _jolt = Math.Max(0, _jolt - dt * 5);
        if (State == "leave" && (_fade += dt / FadeSeconds) >= 1) { PutAway(); return; }
        if (State != "leave" && _jolt <= 0) SetProcess(false);
        Refresh();
    }

    bool Landed => InUse && _shot >= _tape.Beats["splat"];

    /// <summary>How far it is on its way to where the next picture has it, art px.</summary>
    Vector2 Drift
    {
        get
        {
            var now = _tape.Shots[_shot];
            if (now.Guest < 0 || _shot + 1 >= _tape.Shots.Count || _tape.Shots[_shot + 1] is not { Guest: >= 0 } next) return Vector2.Zero;
            return ((next.GuestAt - now.GuestAt) * _part).Round() - new Vector2(0, Mathf.Round(3 * _jolt));
        }
    }

    Rect2 Box(int layer)
    {
        var piece = _tape.Shots[_shot].Pieces[layer];
        var at = piece.At + (layer == _tape.Shots[_shot].Guest ? Drift : Vector2.Zero);
        var size = _tape.Cuts[piece.Id].Size;
        return new Rect2(_foot + new Vector2(Way > 0 ? at.X : -at.X - size.X, at.Y) * Art, size * Art);
    }

    /// <summary>Where the creature is (desktop px); null = nowhere to be seen.</summary>
    public Rect2? Guest => InUse && State == "play" && _tape.Shots[_shot].Guest is >= 0 and var layer ? Box(layer) : null;

    void Refresh()
    {
        if (!InUse || !_shown) return;
        _painter.QueueRedraw();
        MousePassthrough = !(State == "play" && Landed && !Gone);
        Rect2? box = null;
        for (var i = 0; i < _tape.Shots[_shot].Pieces.Length; i++)
            if (State == "play" || i == 0) box = box?.Merge(Box(i)) ?? Box(i);
        if (box is not { } now) { if (_region.Size != Vector2.Zero) Hold(); return; }
        now = now.Grow(3 * Art);
        var all = _last.Size == Vector2.Zero ? now : now.Merge(_last);       // (the picture comes a frame after the region)
        _last = now;
        const int step = 16;
        var (a, z) = (((all.Position - Position) / step).Floor() * step, ((all.End - Position) / step).Ceil() * step);
        var want = new Rect2(a, z - a).Intersection(new Rect2(Vector2.Zero, Size));
        if (want == _region) return;
        if (want.Size.X < 3 || want.Size.Y < 3) { if (_region.Size != Vector2.Zero) Hold(); return; }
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
        if (!Landed || Gone || Guest is not { } it || !it.Grow(6 * Art).HasPoint(place)) return;
        _jolt = 1;
        SetProcess(true);
        Clicked?.Invoke(it.GetCenter());
    }

    sealed partial class Painter : Node2D
    {
        public LeaperWindow Of = null!;

        public override void _Draw()
        {
            if (!Of.InUse || Of._sheet == null) return;
            var shot = Of._tape.Shots[Of._shot];
            DrawSetTransform((Of._foot - Of.Position).Round(), 0, new Vector2(Of.Way * Art, Art));
            for (var i = 0; i < shot.Pieces.Length; i++)
            {
                if (Of.State != "play" && i > 0) break;                    // (the puddle is always the first)
                var cut = Of._tape.Cuts[shot.Pieces[i].Id];
                DrawTextureRectRegion(Of._sheet, new Rect2(shot.Pieces[i].At + (i == shot.Guest ? Of.Drift : Vector2.Zero), cut.Size), cut, Colors.White with { A = 1 - Of._fade });
            }
            DrawSetTransform(Vector2.Zero);
        }
    }
}
