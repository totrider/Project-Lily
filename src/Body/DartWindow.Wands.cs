using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

/// <summary>
/// The special wands' spells in the air and where they strike (which is which: WandSpells; the pictures: lily_wand_spells.py): a beam of cold light,
/// a bird of fire, a ball of vine that closes round the pointer, a green snake, a star with hearts behind it, a peppermint, a playing card that ends
/// in flowers, and the mended wand's crooked sparks. Everything stays inside the dart's own small window.
/// </summary>
public partial class DartWindow
{
    /// <summary>The special spell the next launch is (null = an ordinary ball of light).</summary>
    public WandSpells.Spell? Wand { get; set; }
    /// <summary>The next spell bends its way to the pointer.</summary>
    public bool Homing { get; set; }
    bool _puff;

    /// <summary>How long it shows after it struck.</summary>
    float Fades => _ammo == Ammo.Spell && Wand is { } w ? w.Rest : FadeSeconds;

    /// <summary>Where it is and the way it flies (for the self-test).</summary>
    public (Vector2 At, Vector2 Dir) Flight => (_pos, _vel.Normalized());

    /// <summary>Nothing flies: it goes up in smoke where it is (a sweet: only its crumbs).</summary>
    public void Fizzle()
    {
        if (!_awake) return;
        _puff = Wand is not { Look: "mint" };
        Struck();
    }

    /// <summary>The vine lets go early: its leaves fall now.</summary>
    public void LetGo()
    {
        if (_awake && Bounced && _hitDone && Wand is { Look: "vine" } w) _age = Math.Max(_age, _fadeFrom + w.Rest - VineFalls);
    }

    const float VineFalls = 0.35f, HomeTurn = 7f;

    void Home(float dt)
    {
        if (!Homing || Bounced || _pointer == null || _ammo != Ammo.Spell) return;
        var way = _pointer() - _pos;
        var most = Math.Max(HomeTurn, 2.5f * _speed / Math.Max(way.Length(), 1f)) * dt;            // (the nearer the sharper, so it never circles)
        _vel = _vel.Rotated(Mathf.Clamp(Mathf.AngleDifference(_vel.Angle(), way.Angle()), -most, most));
    }

    static readonly Dictionary<string, Texture2D?[]> _wandPictures = new();
    static Texture2D? WandPicture(string what, int i)
    {
        if (!_wandPictures.TryGetValue(what, out var all))
        {
            var n = what switch { "star" => 2, "wrap" or "flower" or "crumb" => 3, "leaf" or "heart" or "flake" => 1, _ => 4 };
            all = new Texture2D?[n];
            for (var k = 0; k < n; k++) all[k] = BodySprite.Part($"wandspell_{what}_{k:00}.png");
            _wandPictures[what] = all;
        }
        return all[Math.Abs(i) % all.Length];
    }

    /// <summary>One picture with its middle at a place (art px from the spell's own), never turned.</summary>
    void Stamp(string what, int i, Vector2 at, float px, float alpha = 1f, bool mirror = false)
    {
        if (WandPicture(what, i) is not { } picture) return;
        var size = picture.GetSize() * px;
        var corner = ((at - picture.GetSize() / 2f).Round() * px).Round();
        _art.DrawTextureRect(picture, new Rect2(corner, new Vector2(mirror ? -size.X : size.X, size.Y)), false, new Color(1f, 1f, 1f, alpha));
    }

    /// <summary>Bits thrown out from where it struck: they slow down, sink and go out one after the other. t = seconds since, over = the last one's end.</summary>
    void Scatter(string[] what, int count, float reach, float sink, float t, float over, float px)
    {
        var most = Box / 2f / px - 6f;                                               // (the window's edge)
        count = Effects.Few(count);
        for (var i = 0; i < count; i++)
        {
            var ends = over * (0.6f + 0.4f * ((i * 7 + _shots) % count) / Math.Max(1, count - 1));
            if (t > ends) continue;
            var far = reach * (0.55f + 0.45f * ((i * 5 + 3) % 7) / 6f) * (1f - Mathf.Exp(-5f * t));
            var at = Vector2.FromAngle(i * Mathf.Tau / count + _shots * 0.9f) * far + new Vector2(0, sink * t * t);
            at = new Vector2(Mathf.Clamp(at.X, -most, most), Mathf.Clamp(at.Y, -most, most));
            Stamp(what[i % what.Length], i + _shots + (int)(t * 8f), at, px, Mathf.Clamp((ends - t) / 0.15f, 0f, 1f));
        }
    }

    /// <summary>Single art pixels scattered along the way it came: a trail that thins out.</summary>
    void Trail(Vector2 dir, float length, int count, Color a, Color b, float px)
    {
        var side = dir.Orthogonal();
        count = Effects.Few(count);
        for (var i = 0; i < count; i++)
        {
            var back = (i + _age * 14f % 1f) / count;
            var at = -dir * length * back + side * Mathf.Sin(i * 2.7f + Mathf.Floor(_age * 14f)) * 3f * back;
            var big = back < 0.4f ? 2f : 1f;
            _art.DrawRect(new Rect2(at.Round() * px, new Vector2(big, big) * px), new Color(i % 2 == 0 ? a : b, 1f - 0.7f * back));
        }
    }

    void DrawWand(WandSpells.Spell spell, float px, Vector2 dir)
    {
        var t = Bounced ? _age - _fadeFrom : 0f;
        var left = 1f - Mathf.Clamp(t / spell.Rest, 0f, 1f);
        var (glow, core) = _spell;
        var frame = (int)(_age * 10f);
        void Dot(Vector2 at, float w, Color c) => _art.DrawRect(new Rect2((at - new Vector2(w - 1f, w - 1f) / 2f).Round() * px, new Vector2(w, w) * px), c);
        if (_puff) { if (t < 0.6f) Stamp("smoke", (int)(t / 0.15f), new Vector2(0, -t * 14f), px, Mathf.Clamp((0.6f - t) / 0.2f, 0f, 1f)); return; }
        switch (spell.Look)
        {
            case "light":
                if (!Bounced)
                {
                    // a needle of cold light: thin and long, with a bright cross at its point
                    for (var i = 30; i >= 0; i--) Dot(-dir * i, i < 10 ? 3f : i < 20 ? 2f : 1f, new Color(glow, 0.6f * (1f - i / 34f)));
                    for (var i = 24; i >= 0; i--) Dot(-dir * i, 1f, core);
                    for (var i = -4; i <= 4; i++) { Dot(new Vector2(i, 0), 1f, core); Dot(new Vector2(0, i), 1f, core); }
                    Dot(Vector2.Zero, 3f, Colors.White);
                    break;
                }
                if (t < 0.18f) for (var i = 0; i < 8; i++)                               // a flash of eight rays, then flakes
                    _art.DrawLine(Vector2.FromAngle(i * Mathf.Pi / 4f) * 4f * px, Vector2.FromAngle(i * Mathf.Pi / 4f) * (12f + 80f * t) * px, new Color(core, 1f - t / 0.18f), 1.4f * px);
                Scatter(new[] { "flake" }, 9, 24f, 14f, t, spell.Rest, px);
                break;
            case "bird":
                if (!Bounced)
                {
                    Trail(dir, 26f, 10, glow, new Color("e03c40"), px);
                    Stamp("bird", (int)(_age * 12f), new Vector2(0, Mathf.Round(Mathf.Sin(_age * 9f) * 2f)), px, 1f, dir.X > 0f);
                    break;
                }
                // it goes up like a flame: the bird rises out of a ring of embers
                for (var i = 0; i < Effects.Few(14); i++)
                {
                    var at = Vector2.FromAngle(i * Mathf.Tau / 14f + _shots) * (6f + 26f * (1f - left)) + new Vector2(0, -10f * t);
                    Dot(at, left > 0.5f ? 2f : 1f, new Color(i % 3 == 0 ? core : i % 3 == 1 ? glow : new Color("e03c40"), left));
                }
                if (t < 0.6f) Stamp("bird", (int)(_age * 16f), new Vector2(0, -26f * t), px, Mathf.Clamp((0.6f - t) / 0.25f, 0f, 1f), _shots % 2 == 0);
                break;
            case "vine":
                if (!Bounced) { Trail(dir, 20f, 6, glow, new Color("38703a"), px); Stamp("tangle", frame, Vector2.Zero, px); break; }
                if (_hitDone && t < spell.Rest - VineFalls) Stamp("wrap", Math.Min(2, (int)(t / 0.07f)), Vector2.Zero, px);
                else Scatter(new[] { "leaf" }, 9, 18f, 60f, _hitDone ? t - (spell.Rest - VineFalls) : t, VineFalls + (_hitDone ? 0f : 0.3f), px);
                break;
            case "snake":
                if (!Bounced)
                {
                    // a snake of green light, wriggling along its own way
                    var side = dir.Orthogonal();
                    for (var i = 26; i >= 0; i--)
                    {
                        var at = -dir * i + side * Mathf.Sin(i * 0.42f - _age * 22f) * (1f + 0.12f * i);
                        Dot(at, i < 3 ? 5f : i < 16 ? 4f : 3f, new Color("0c3420"));
                    }
                    for (var i = 26; i >= 0; i--)
                    {
                        var at = -dir * i + side * Mathf.Sin(i * 0.42f - _age * 22f) * (1f + 0.12f * i);
                        Dot(at, i < 3 ? 3f : i < 16 ? 2f : 1f, i % 6 < 2 ? core : glow);
                    }
                    if (frame % 4 < 2) { Dot(dir * 4f + side, 1f, new Color("e03c40")); Dot(dir * 4f - side, 1f, new Color("e03c40")); Dot(dir * 3f, 1f, new Color("e03c40")); }
                    Dot(side * (dir.X > 0f ? -1f : 1f), 1f, new Color("0c3420"));
                    break;
                }
                for (var k = 0; k < 2; k++)                                               // two rings of sickly light that shiver
                {
                    var r = 6f + 22f * (1f - left) - k * 5f;
                    if (r < 3f) continue;
                    for (var i = 0; i < 28; i++) Dot(Vector2.FromAngle(i * Mathf.Tau / 28f) * (r + (i + frame) % 2 * 2f), 2f, new Color(k == 0 ? glow : core, left));
                }
                break;
            case "star":
                if (!Bounced)
                {
                    for (var i = 1; i <= 3; i++)
                        Stamp(i == 2 ? "star" : "heart", 1, -dir * i * 9f + dir.Orthogonal() * Mathf.Sin(_age * 8f + i * 2f) * 3f, px, 1f - i * 0.2f);
                    Stamp("star", frame / 2, Vector2.Zero, px);
                    break;
                }
                Scatter(new[] { "star", "heart" }, 10, 26f, 10f, t, spell.Rest, px);
                break;
            case "mint":
                if (!Bounced) { Trail(dir, 16f, 5, core, glow, px); Stamp("mint", (int)(_age * 18f), Vector2.Zero, px); break; }
                Scatter(new[] { "crumb" }, 16, 26f, 60f, t, spell.Rest, px);
                break;
            case "card":
                if (!Bounced) { Stamp("card", (int)(_age * 12f), new Vector2(0, Mathf.Round(Mathf.Sin(_age * 11f) * 2f)), px); break; }
                Scatter(new[] { "flower", "flower", "leaf" }, 12, 24f, 26f, t, spell.Rest, px);
                break;
            default:
            {
                // the mended wand's: sparks that cannot agree on a direction
                for (var i = 0; i < Effects.Few(9); i++)
                {
                    var reach = Bounced ? 5f + 18f * (1f - left) : 2f + i % 4 * 2f;
                    var at = Vector2.FromAngle(i * 2.4f + Mathf.Floor(_age * 20f) * 1.7f) * reach - (Bounced ? Vector2.Zero : dir * i * 2f);
                    Dot(at, i % 3 == 0 ? 2f : 1f, new Color(i % 2 == 0 ? core : glow, left));
                }
                if (!Bounced) { Dot(Vector2.Zero, 5f, new Color(glow, 0.7f)); Dot(Vector2.Zero, 3f, core); }
                break;
            }
        }
    }
}
