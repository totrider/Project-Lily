using System;
using System.Collections.Generic;
using Godot;
using Lily.Behavior;
using Lily.Body;

namespace Lily.App;

/// <summary>
/// The wish: the great dragon that rises when she has all seven star orbs, the orbs circling it, and under it a piece of
/// parchment on which the user picks what she wishes for. Then the same parchment shows what came of it. Its own borderless
/// window; closing it (Escape, 'not yet') keeps the orbs for another time. Frame callback only while it is open.
/// </summary>
public partial class WishWindow : Window
{
    const string Dragon = "res://assets/ui/wish_dragon.png";
    static readonly Color Ink = new("4a2c14"), Paper = new("ead3a2"), Edge = new("8a6430"), Gold = new("ffd23f");

    readonly float _u;
    readonly Control _root = new() { MouseFilter = Control.MouseFilterEnum.Ignore };
    readonly TextureRect _dragon;
    readonly List<TextureRect> _orbs = new();
    readonly VBoxContainer _page = new();
    readonly PanelContainer _panel = new();
    double _age;

    /// <summary>Raises the window above her other always-on-top windows (set by the app).</summary>
    public Action<long>? Raise { get; set; }
    /// <summary>The user picked a wish (its id); the answer is what she got, to be shown (empty = nothing to show).</summary>
    public Func<string, IReadOnlyList<Finds.Find>?>? Chosen { get; set; }

    /// <summary>For the self-test: the wish buttons showing, by id.</summary>
    public Dictionary<string, Button> Choices { get; } = new();

    public WishWindow(int screenHeight = 1080)
    {
        _u = Math.Max(0.67f, screenHeight / 1080f);
        Visible = false;
        Borderless = true;
        Transparent = true;
        TransparentBg = true;
        AlwaysOnTop = true;
        Unresizable = true;
        Title = "Lily's wish";
        Size = new Vector2I(U(420), U(740));
        CloseRequested += Close;
        AddChild(_root);
        _dragon = new TextureRect
        {
            Texture = GD.Load<Texture2D>(Dragon), ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
            StretchMode = TextureRect.StretchModeEnum.Scale, TextureFilter = CanvasItem.TextureFilterEnum.Nearest,
            Position = new Vector2(U(18), U(4)), Size = new Vector2(U(384), U(320)), MouseFilter = Control.MouseFilterEnum.Ignore,
        };
        _root.AddChild(_dragon);
        _panel.Position = new Vector2(U(20), U(330));
        _panel.Size = new Vector2(U(380), U(390));
        var style = new StyleBoxFlat { BgColor = Paper, BorderColor = Edge };
        style.SetBorderWidthAll(U(4));
        style.SetCornerRadiusAll(U(6));
        style.SetContentMarginAll(U(12));
        _panel.AddThemeStyleboxOverride("panel", style);
        _root.AddChild(_panel);
        _page.AddThemeConstantOverride("separation", U(6));
        _panel.AddChild(_page);
        SetProcess(false);
    }

    int U(float v) => Mathf.RoundToInt(v * _u);

    Label Words(string text, int size, float alpha = 1f)
    {
        var label = new Label { Text = text, HorizontalAlignment = HorizontalAlignment.Center, AutowrapMode = TextServer.AutowrapMode.WordSmart };
        label.AddThemeFontSizeOverride("font_size", U(size));
        label.AddThemeColorOverride("font_color", new Color(Ink, alpha));
        return label;
    }

    Button Choice(string text, Action pressed)
    {
        var button = new Button { Text = text, FocusMode = Control.FocusModeEnum.None, MouseDefaultCursorShape = Control.CursorShape.PointingHand, CustomMinimumSize = new Vector2(0, U(44)) };
        button.AddThemeFontSizeOverride("font_size", U(16));
        foreach (var colour in new[] { "font_color", "font_hover_color", "font_pressed_color" }) button.AddThemeColorOverride(colour, Ink);
        StyleBoxFlat Box(Color fill)
        {
            var box = new StyleBoxFlat { BgColor = fill, BorderColor = Edge };
            box.SetBorderWidthAll(U(2));
            box.SetCornerRadiusAll(U(4));
            return box;
        }
        button.AddThemeStyleboxOverride("normal", Box(Paper.Darkened(0.06f)));
        button.AddThemeStyleboxOverride("hover", Box(Gold.Lerp(Paper, 0.5f)));
        button.AddThemeStyleboxOverride("pressed", Box(Gold));
        button.Pressed += pressed;
        return button;
    }

    void Empty()
    {
        Choices.Clear();
        foreach (var child in _page.GetChildren()) { _page.RemoveChild(child); child.QueueFree(); }
    }

    /// <summary>The dragon rises and asks. <paramref name="orbs"/> = the orbs' pictures, to circle it.</summary>
    public async void Open(Rect2I screen, IReadOnlyList<Finds.Wish> wishes, IReadOnlyList<Texture2D?> orbs)
    {
        Empty();
        _page.AddChild(Words("\"YOU HAVE GATHERED ALL SEVEN.\nSPEAK YOUR WISH.\"", 18));
        foreach (var wish in wishes)
        {
            var id = wish.Id;
            var button = Choice($"{wish.Name}\n{wish.Note}", () => Pick(id));
            Choices[id] = button;
            _page.AddChild(button);
        }
        _page.AddChild(Choice("Not yet (keep the orbs)", Close));
        foreach (var orb in _orbs) orb.QueueFree();
        _orbs.Clear();
        foreach (var picture in orbs)
        {
            if (picture == null) continue;
            var orb = new TextureRect
            {
                Texture = picture, ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize, StretchMode = TextureRect.StretchModeEnum.Scale,
                TextureFilter = CanvasItem.TextureFilterEnum.Nearest, Size = new Vector2(U(42), U(42)), MouseFilter = Control.MouseFilterEnum.Ignore,
            };
            _root.AddChild(orb);
            _orbs.Add(orb);
        }
        _root.MoveChild(_panel, -1);
        Position = new Vector2I(screen.Position.X + (screen.Size.X - Size.X) / 2, screen.Position.Y + Math.Max(0, (screen.Size.Y - Size.Y) / 2));
        _age = 0;
        Place();
        _root.Modulate = new Color(1, 1, 1, 0);
        Visible = true;
        SetProcess(true);
        // as with her other windows: draw a few frames first, or it flashes white
        await ToSignal(RenderingServer.Singleton, RenderingServer.SignalName.FramePostDraw);
        await ToSignal(RenderingServer.Singleton, RenderingServer.SignalName.FramePostDraw);
        if (!Visible) return;
        if (Raise != null) Raise(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, GetWindowId()));
        CreateTween().TweenProperty(_root, "modulate:a", 1f, 0.8);
    }

    /// <summary>Picks a wish (the buttons' action).</summary>
    public void Pick(string id)
    {
        var got = Chosen?.Invoke(id);
        if (got == null) { Close(); return; }
        foreach (var orb in _orbs) orb.Visible = false;            // the orbs have flown off
        Empty();
        _page.AddChild(Words("\"IT IS DONE.\"", 20));
        if (got.Count > 0)
        {
            var grid = new GridContainer { Columns = 4, SizeFlagsHorizontal = Control.SizeFlags.ShrinkCenter };
            foreach (var find in got)
            {
                var cell = new TextureRect
                {
                    Texture = BodySprite.FindPicture(find.Id), ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
                    StretchMode = TextureRect.StretchModeEnum.KeepAspectCentered, TextureFilter = CanvasItem.TextureFilterEnum.Nearest,
                    CustomMinimumSize = new Vector2(U(64), U(64)), TooltipText = find.Name,
                };
                grid.AddChild(cell);
            }
            _page.AddChild(grid);
        }
        _page.AddChild(Choice("Thank you, great one", Close));
    }

    void Place()
    {
        _dragon.Position = new Vector2(U(18), U(4) + (float)Math.Sin(_age * 1.6) * U(6));
        for (var i = 0; i < _orbs.Count; i++)
        {
            var a = _age * 0.9 + i * Math.Tau / _orbs.Count;
            _orbs[i].Position = new Vector2(U(210 - 21) + (float)Math.Cos(a) * U(180), U(165 - 21) + (float)Math.Sin(a) * U(130));
        }
    }

    public override void _Process(double delta)
    {
        _age += delta;
        Place();
    }

    public void Close()
    {
        Visible = false;
        SetProcess(false);
    }

    public override void _Input(InputEvent e)
    {
        if (Visible && e is InputEventKey { Pressed: true, Keycode: Key.Escape }) Close();
    }
}
