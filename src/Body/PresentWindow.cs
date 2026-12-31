using System;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// The presents waiting on the ground: a small stack with the one to open in front and how many there are. The one click window
/// among the effect windows: only the stack itself catches clicks. It follows the rules of <see cref="OverlayWindow"/>: shown
/// once and never hidden again; held (a tiny triangle) while there is nothing to show.
/// </summary>
public partial class PresentWindow : OverlayWindow
{
    protected override bool CatchesClicks => true;
    readonly Painter _painter = new() { TextureFilter = CanvasItem.TextureFilterEnum.Nearest };
    Tween? _shake;
    (Texture2D? Front, Texture2D? Behind, int Count) _wanted;      // what was last asked for (drawn once the window has settled)

    /// <summary>A left click on the stack.</summary>
    public event Action? Clicked;

    public PresentWindow()
    {
        AddChild(_painter);
    }

    static float Art => BodySprite.ArtScale;
    static Vector2I Box => (Vector2I)(new Vector2(46, 44) * Art).Ceil();

    /// <summary>True from <see cref="Put"/> to <see cref="Clear"/>.</summary>
    public bool Active { get; private set; }
    /// <summary>The stack's middle (desktop x), where she goes to.</summary>
    public int SpotX => Position.X + Box.X / 2;
    public int Count => _wanted.Count;

    static int LabelSize => (int)(9 * Art);
    static int LabelOutline => (int)Math.Max(2, 3 * Art);

    /// <summary>Where the number of presents starts (window px, on the baseline): centred above the stack.</summary>
    static Vector2 LabelAt(int count)
    {
        var width = ThemeDB.FallbackFont.GetStringSize($"x{count}", HorizontalAlignment.Left, -1, LabelSize).X;
        return new Vector2((Box.X - width) / 2f, Box.Y - 29 * Art).Round();
    }

    /// <summary>All the number covers, its outline included (window px).</summary>
    public static Rect2 LabelRect(int count)
    {
        var font = ThemeDB.FallbackFont;
        var size = font.GetStringSize($"x{count}", HorizontalAlignment.Left, -1, LabelSize);
        return new Rect2(LabelAt(count) - new Vector2(0, font.GetAscent(LabelSize)), size).Grow(LabelOutline);
    }

    /// <summary>The part of the window that is let through (window px): nothing outside it is drawn or clicked.</summary>
    public static Rect2 ShownRect(int count)
    {
        var stack = new Rect2(Box.X / 2f - 22 * Art, Box.Y - 30 * Art, 44 * Art, 30 * Art);
        return (count < 2 ? stack : stack.Merge(LabelRect(count))).Intersection(new Rect2(Vector2.Zero, Box));
    }

    /// <summary>Sets the stack down with its bottom middle at (<paramref name="x"/>, <paramref name="groundY"/>), or updates what it shows where it is.</summary>
    public async void Put(int x, int groundY, Texture2D front, Texture2D? behind, int count)
    {
        var at = Keep(new Rect2I(new Vector2I(x - Box.X / 2, groundY - Box.Y), Box));
        if (Active && at == Position && _wanted == (front, behind, count)) return;
        _wanted = (front, behind, count);
        var generation = Restart();
        Active = true;
        Hold();
        _painter.Front = null;
        _painter.QueueRedraw();
        Position = at;
        Size = Box;
        if (!await Settle(generation)) return;
        _painter.Front = front;
        _painter.Behind = behind;
        _painter.Count = count;
        _painter.QueueRedraw();
        MousePassthrough = false;
        var r = ShownRect(count);
        DisplayServer.WindowSetMousePassthrough(new[] { r.Position, new Vector2(r.End.X, r.Position.Y), r.End, new Vector2(r.Position.X, r.End.Y) }, GetWindowId());
    }

    public void Clear()
    {
        if (!Active) return;
        Cancel();
        _shake?.Kill();
        Active = false;
        _wanted = default;
        Hold();
        _painter.Front = null;
        _painter.Count = 0;
        _painter.QueueRedraw();
        Size = IdleSize;
    }

    /// <summary>The front present rattles.</summary>
    public void Shake()
    {
        _shake?.Kill();
        _shake = CreateTween();
        _shake.TweenMethod(Callable.From<float>(f =>
        {
            _painter.Tilt = Mathf.Sin(f * Mathf.Tau * 3f) * 0.22f * (1f - f);
            _painter.QueueRedraw();
        }), 0f, 1f, 0.45);
    }

    public override void _Input(InputEvent e)
    {
        if (Active && e is InputEventMouseButton { ButtonIndex: MouseButton.Left, Pressed: true }) Clicked?.Invoke();
    }

    sealed partial class Painter : Node2D
    {
        public Texture2D? Front, Behind;
        public int Count;
        public float Tilt;

        public override void _Draw()
        {
            if (Front == null) return;
            var zoom = new Vector2(Art, Art);
            var foot = new Vector2(Box.X / 2f, Box.Y - 2);
            void Present(Texture2D picture, Vector2 at, float turn)
            {
                DrawSetTransform((foot + at).Round(), turn, zoom);
                DrawTexture(picture, new Vector2(-picture.GetWidth() / 2f, -picture.GetHeight()).Round());
            }
            if (Behind != null && Count > 2) Present(Behind, new Vector2(10, 0) * Art, 0f);
            if (Behind != null && Count > 1) Present(Behind, new Vector2(-10, -1) * Art, 0f);
            Present(Front, Vector2.Zero, Tilt);
            DrawSetTransform(Vector2.Zero, 0f, Vector2.One);
            if (Count < 2) return;
            var font = ThemeDB.FallbackFont;
            var text = $"x{Count}";
            var pos = LabelAt(Count);
            DrawStringOutline(font, pos, text, HorizontalAlignment.Left, -1, LabelSize, LabelOutline, new Color("2a1208"));
            DrawString(font, pos, text, HorizontalAlignment.Left, -1, LabelSize, new Color("fff3a0"));
        }
    }
}
