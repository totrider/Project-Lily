using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Behavior;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// The coins that pop out when she earns Drack: they burst up, bounce, then zip into her pouch while the amount floats up. One
/// click-through window following the window region rule (see <see cref="HookWindow"/>): shown once, held while unused and
/// while it is moved, and only a box around what is drawn is let through. Frame callback only while coins are about.
/// </summary>
public partial class CoinWindow : OverlayWindow
{
    static readonly string[] Metals = { "gold", "silver", "copper" };
    static readonly Color[] Tones = { new("f2c53a"), new("c9d2dc"), new("d8814a") };
    const float Lead = 40f;

    sealed class Coin
    {
        public Vector2 At, Vel, From;
        public float Floor, Age, Go;
        public int Metal;
    }

    sealed class Sum
    {
        public Vector2 At;
        public float Age;
        public long Copper;
    }

    readonly Painter _painter;
    readonly float _art;
    readonly List<Coin> _coins = new();
    readonly List<Sum> _sums = new();
    readonly RandomNumberGenerator _dice = new();
    Func<Vector2> _pouch = () => Vector2.Zero;
    bool _active, _ready;

    public CoinWindow(float artScale)
    {
        _art = artScale;
        _painter = new Painter { Owner_ = this, TextureFilter = CanvasItem.TextureFilterEnum.Nearest };
        for (var m = 0; m < Metals.Length; m++)
            for (var i = 0; i < 4; i++)
                _painter.Frames[m, i] = GD.Load<Texture2D>($"res://assets/ui/drackpop_{Metals[m]}_{i}.png");
        AddChild(_painter);
        SetProcess(false);
    }

    /// <summary>Coins still about.</summary>
    public int Count => _coins.Count;
    public bool Busy => _active;

    /// <summary>
    /// <paramref name="copper"/> pops out at <paramref name="from"/> (desktop pixels), falls to <paramref name="floor"/> and then
    /// flies to <paramref name="pouch"/> (asked every frame: she may move). <paramref name="shower"/>: a whole lot of coins, whatever the sum.
    /// </summary>
    public void Burst(Vector2 from, float floor, Func<Vector2> pouch, int copper, bool shower = false)
    {
        var k = BodySprite.UiFactor;
        _pouch = pouch;
        var (g, s, c) = Drack.Split(copper);
        var metals = new List<int>();
        for (var i = 0; i < Math.Min(g, 4); i++) metals.Add(0);
        for (var i = 0; i < (s > 0 ? 1 + Math.Min(3, s / 20) : 0); i++) metals.Add(1);
        for (var i = 0; i < (c > 0 ? 1 + Math.Min(5, c / 5) : 0); i++) metals.Add(2);
        if (shower)                                                       // the same money in small change: more to see
        {
            while (metals.Count(m => m == 1) < 7) metals.Add(1);
            while (metals.Count < 18) metals.Add(2);
        }
        for (var i = 0; i < metals.Count; i++)
            _coins.Add(new Coin
            {
                At = from, From = from, Floor = Math.Max(floor, from.Y), Metal = metals[i],
                Vel = new Vector2(_dice.RandfRange(-110, 110), -_dice.RandfRange(260, 420)) * k,
                Age = -0.2f - i * 0.04f,                                   // (the window needs a moment; then one after another)
                Go = 1.0f + i * 0.06f,
            });
        _sums.Add(new Sum { At = from + new Vector2(0, -70 * k), Copper = copper });
        Cover(from, floor, pouch());
        SetProcess(true);
    }

    /// <summary>Makes sure the window holds the whole pop; it moves only when it must.</summary>
    async void Cover(Vector2 from, float floor, Vector2 pouch)
    {
        var k = BodySprite.UiFactor;
        var box = new Rect2(from - new Vector2(220, 260) * k, new Vector2(440, 260) * k + new Vector2(0, Math.Max(floor, from.Y) - from.Y + 40 * k));
        box = box.Merge(new Rect2(pouch - new Vector2(420, 250) * k, new Vector2(840, 330) * k));      // (wide: she may be running off with the pointer)
        var want = Fit(new Rect2I((Vector2I)box.Position, (Vector2I)box.Size));
        var have = new Rect2I(Position, Size);
        if (_active && have.Encloses(want)) return;
        if (_active) want = want.Merge(have);
        var generation = Restart();
        _active = true;
        _ready = false;
        Hold();
        _painter.QueueRedraw();
        Position = want.Position;
        Size = want.Size;
        if (!await Settle(generation)) return;
        _ready = true;
    }

    public override void _Process(double delta)
    {
        var dt = (float)Math.Clamp(delta, 0.001, 0.05);
        var k = BodySprite.UiFactor;
        var pouch = _pouch();
        for (var i = _coins.Count - 1; i >= 0; i--)
        {
            var coin = _coins[i];
            coin.Age += dt;
            if (coin.Age < 0) continue;
            if (coin.Age < coin.Go)
            {
                coin.Vel.Y += 1300 * k * dt;
                coin.At += coin.Vel * dt;
                if (coin.At.Y > coin.Floor && coin.Vel.Y > 0)
                {
                    coin.At.Y = coin.Floor;
                    coin.Vel = new Vector2(coin.Vel.X * 0.6f, -coin.Vel.Y * 0.45f);
                    if (Math.Abs(coin.Vel.Y) < 80 * k) coin.Vel = Vector2.Zero;
                }
                coin.From = coin.At;
                continue;
            }
            var u = (coin.Age - coin.Go) / 0.35f;
            if (u >= 1) { _coins.RemoveAt(i); continue; }
            coin.At = coin.From.Lerp(pouch, u * u) + new Vector2(0, -MathF.Sin(u * MathF.PI) * 50 * k);
        }
        for (var i = _sums.Count - 1; i >= 0; i--)
            if ((_sums[i].Age += dt) > 1.6f) _sums.RemoveAt(i);
        if (_coins.Count == 0 && _sums.Count == 0) { End(); return; }
        _painter.QueueRedraw();
        ApplyRegion();
    }

    void ApplyRegion()
    {
        if (!_ready) return;
        var k = BodySprite.UiFactor;
        var origin = (Vector2)Position;
        Rect2? all = null;
        foreach (var coin in _coins)
            if (coin.Age >= 0) Take(new Rect2(coin.At - origin, Vector2.Zero).Grow(9 * _art / 2));
        foreach (var sum in _sums)
            Take(new Rect2(sum.At - origin - new Vector2(90, 50) * k, new Vector2(180, 70) * k));
        void Take(Rect2 r) => all = all?.Merge(r) ?? r;
        if (all is not { } box) { Hold(); return; }
        box = box.Grow(Lead);
        DisplayServer.WindowSetMousePassthrough(new[] { box.Position, new Vector2(box.End.X, box.Position.Y), box.End, new Vector2(box.Position.X, box.End.Y) }, GetWindowId());
    }

    /// <summary>Everything gone: held and small again.</summary>
    public void End()
    {
        Cancel();
        _coins.Clear();
        _sums.Clear();
        _active = false;
        _ready = false;
        SetProcess(false);
        Hold();
        _painter.QueueRedraw();
        Size = IdleSize;
    }

    sealed partial class Painter : Node2D
    {
        public CoinWindow Owner_ = null!;
        public readonly Texture2D[,] Frames = new Texture2D[3, 4];

        public override void _Draw()
        {
            var w = Owner_;
            if (!w._ready) return;
            var k = BodySprite.UiFactor;
            var origin = (Vector2)w.Position;
            foreach (var coin in w._coins)
            {
                if (coin.Age < 0) continue;
                var turning = coin.Vel != Vector2.Zero || coin.Age >= coin.Go;
                var frame = turning ? new[] { 0, 1, 2, 3, 2, 1 }[(int)(coin.Age * 14 + coin.Go * 40) % 6] : 0;
                var size = Frames[coin.Metal, frame].GetSize() * w._art;
                DrawTextureRect(Frames[coin.Metal, frame], new Rect2((coin.At - origin - size / 2).Round(), size), false);
            }
            var font = ThemeDB.FallbackFont;
            var height = (int)(18 * k);
            foreach (var sum in w._sums)
            {
                var (g, s, c) = Drack.Split(sum.Copper);
                var parts = new List<(string Text, int Metal)>();
                if (g > 0) parts.Add(($"{g}", 0));
                if (s > 0) parts.Add(($"{s}", 1));
                if (c > 0) parts.Add(($"{c}", 2));
                if (parts.Count == 0) continue;
                parts[0] = ("+" + parts[0].Text, parts[0].Metal);
                var icon = 9 * w._art;
                var width = 0f;
                foreach (var (text, _) in parts) width += font.GetStringSize(text, HorizontalAlignment.Left, -1, height).X + icon + 7;
                var at = sum.At - origin + new Vector2(-width / 2, -sum.Age * 26 * k);
                var alpha = Math.Clamp((1.6f - sum.Age) / 0.4f, 0, 1);
                foreach (var (text, metal) in parts)
                {
                    DrawStringOutline(font, at.Round(), text, HorizontalAlignment.Left, -1, height, 5, new Color(0.08f, 0.08f, 0.1f, alpha));
                    DrawString(font, at.Round(), text, HorizontalAlignment.Left, -1, height, new Color(Tones[metal], alpha));
                    at.X += font.GetStringSize(text, HorizontalAlignment.Left, -1, height).X + 2;
                    DrawTextureRect(Frames[metal, 0], new Rect2((at - new Vector2(0, icon - 2)).Round(), new Vector2(icon, icon)), false, new Color(1, 1, 1, alpha));
                    at.X += icon + 5;
                }
            }
        }
    }
}
