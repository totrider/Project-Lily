using System;
using System.Collections.Generic;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// One foam dart in flight: a small click-through window that follows the dart across the desktop (the way the arrow's window follows
/// the arrow), drawn in code as art pixels: a dark blue foam body with an orange tip. It flies the way the gun pointed, sags under
/// gravity, and keeps going until it meets something: the pointer, the floor or a wall (the edges of the usable area). It bounces off
/// that, spins a little and fades out. Shown once, tiny, and never hidden (see OverlayWindow); a pool of these serves a burst.
/// </summary>
public partial class DartWindow : OverlayWindow
{
    const int Box = 140;
    public const float Speed = 1100f;
    public const float Gravity = 900f;
    const float Restitution = 0.45f, FadeSeconds = 0.7f, MaxSeconds = 6f;

    /// <summary>What a gun sends: a foam dart (sags under gravity), the hole gun's orb or the junk flinger's beam (both fly dead straight, and faster).</summary>
    /// <summary>Instruments send the last five: a floating note, a sound wave, a gust, a little rain cloud and a sparkle.</summary>
    public enum Ammo { Dart, Hole, Beam, Spell, Pea, Disc, Note, Wave, Gust, Rain, Spark }
    /// <summary>What leaves each instrument, and its colours (her guitar throws lightning: it is with the spells).</summary>
    public static readonly IReadOnlyDictionary<string, (Ammo Ammo, Color A, Color B)> Tunes = new Dictionary<string, (Ammo, Color, Color)>
    {
        ["w_ocarina"] = (Ammo.Note, new("5a9cff"), new("c8e8ff")), ["w_dream_flute"] = (Ammo.Note, new("c89cff"), new("ffc8ee")),
        ["w_war_horn"] = (Ammo.Wave, new("f0d8a0"), new("ffffff")), ["w_skull_trumpet"] = (Ammo.Note, new("f4f0dc"), new("ffffff")),
        ["w_wind_baton"] = (Ammo.Gust, new("8ae0c0"), new("e8fff6")), ["w_banjo"] = (Ammo.Note, new("ff9a30"), new("ffd860")),
        ["w_lute"] = (Ammo.Note, new("ff6a9c"), new("ffd0e0")), ["w_keytar"] = (Ammo.Note, new("ff30c8"), new("30f0ff")),
        ["w_harp"] = (Ammo.Spark, new("ffd040"), new("fff8c0")), ["w_bongos"] = (Ammo.Note, new("e05040"), new("ffc890")),
        ["w_triangle"] = (Ammo.Spark, new("dce8ff"), new("ffffff")),
    };
    /// <summary>The staffs and rods: each spell's glow and its heart (the same list as lily_weapons2.CASTERS).</summary>
    public static readonly IReadOnlyDictionary<string, (Color Glow, Color Core)> Spells = new Dictionary<string, (Color, Color)>
    {
        ["w_white_staff"] = (new("fff2b0"), new("ffffff")), ["w_grey_staff"] = (new("8ac8ff"), new("eaf6ff")), ["w_black_staff"] = (new("8a30c8"), new("e0b0ff")),
        ["w_sky_staff"] = (new("3c8cff"), new("c8e8ff")), ["w_triangle_staff"] = (new("f0b818"), new("fff4b0")), ["w_puppet_rod"] = (new("e8e060"), new("fffef0")),
        ["w_fire_rod"] = (new("f0381c"), new("ffc040")),
        ["w_metal_guitar"] = (new("9a70ff"), new("f4ecff")),
        // the basic wands and staffs (lily_basic_magic.CASTERS)
        ["w_wood_wand"] = (new("f0c050"), new("fff4c0")), ["w_bronze_wand"] = (new("3cc8a8"), new("d0fff4")), ["w_steel_wand"] = (new("5aa8ff"), new("f0f8ff")),
        ["w_gold_wand"] = (new("ff4a6c"), new("ffe0d8")), ["w_gem_wand"] = (new("9a80ff"), new("f0eaff")),
        ["w_wood_staff"] = (new("7cd060"), new("e8ffd8")), ["w_bronze_staff"] = (new("28b0a0"), new("ffe6b0")), ["w_steel_staff"] = (new("3a88f0"), new("dceeff")),
        ["w_gold_staff"] = (new("ffa820"), new("fff4b0")), ["w_gem_staff"] = (new("a8e4ff"), new("ffffff")),
        // the themed sets (lily_sets.CASTERS)
        ["w_norse_wand"] = (new("58d8f0"), new("f2ffff")), ["w_norse_staff"] = (new("4a9cff"), new("e0fbff")),
        ["w_roman_wand"] = (new("ffc83c"), new("fffbe0")), ["w_roman_staff"] = (new("ff6a3c"), new("fff0b0")),
        ["w_japanese_wand"] = (new("ff7aa8"), new("fff0f6")), ["w_japanese_staff"] = (new("5ad8ff"), new("ffffff")),
        ["w_egyptian_wand"] = (new("44e8c8"), new("f0fffa")), ["w_egyptian_staff"] = (new("ff8a3c"), new("fff4c0")),
        ["w_dwarven_wand"] = (new("6cd8ff"), new("f4ffff")), ["w_dwarven_staff"] = (new("ffb42c"), new("fffbd8")),
        ["w_elven_wand"] = (new("b88cff"), new("fdf6ff")), ["w_elven_staff"] = (new("a8d8ff"), new("ffffff")),
        ["w_scifi_wand"] = (new("ff3c48"), new("ffe8e0")), ["w_scifi_staff"] = (new("3ce8d0"), new("f0fffb")),
        // the special wands (lily_wands.CASTERS); what flies from them is their own: WandSpells
        ["w_elder_wand"] = (new("8cd4ff"), new("f4fcff")), ["w_feather_wand"] = (new("ff8c28"), new("ffe070")), ["w_vine_wand"] = (new("6cae48"), new("c8ec80")),
        ["w_mended_wand"] = (new("9464e0"), new("ecdcff")), ["w_claw_wand"] = (new("40c858"), new("d0ffb8")), ["w_star_wand"] = (new("f0c040"), new("fff6b4")),
        ["w_mint_wand"] = (new("e03c40"), new("ffffff")), ["w_conjurer_wand"] = (new("d8b8ff"), new("ffffff")),
    };
    /// <summary>A wand: held in one hand, its spells smaller and gentler than a staff's.</summary>
    public static bool IsWand(string weapon) => weapon.EndsWith("_wand");
    /// <summary>What throws lightning instead of a ball of light.</summary>
    public static bool IsLightning(string weapon) => weapon == "w_metal_guitar";
    public static Ammo AmmoOf(string weapon) => weapon switch
    {
        "w_portal_gun" => Ammo.Hole, "w_gravity_gun" => Ammo.Beam,
        _ => Spells.ContainsKey(weapon) ? Ammo.Spell : Tunes.TryGetValue(weapon, out var tune) ? tune.Ammo : Ammo.Dart,
    };
    public static float SpeedOf(Ammo ammo) => ammo switch
    {
        Ammo.Pea => 620f, Ammo.Disc => 640f, Ammo.Spell => 1300f, Ammo.Hole => 1700f, Ammo.Beam => 2300f, Ammo.Note => 70f, Ammo.Spark => 55f, Ammo.Wave => 620f,
        Ammo.Gust => 820f, Ammo.Rain => 1f, _ => Speed,
    };
    public static float GravityOf(Ammo ammo) => ammo switch { Ammo.Dart => Gravity, Ammo.Disc => 430f, _ => 0f };

    /// <summary>
    /// The angle (radians above level, 0 to pi/2) a dart must leave <paramref name="from"/> at to land on <paramref name="to"/>, allowing for
    /// its drop (the flatter of the two arcs); 45 degrees, the longest throw, when the target is out of range. <paramref name="to"/> is ahead
    /// of <paramref name="from"/> by <c>Math.Abs(to.X - from.X)</c>, whichever side it is on.
    /// </summary>
    public static float LaunchAngle(Vector2 from, Vector2 to, Ammo ammo = Ammo.Dart)
    {
        var d = Math.Max(30f, Math.Abs(to.X - from.X));
        var h = from.Y - to.Y;                                                           // up is more
        if (ammo != Ammo.Dart) return Mathf.Atan2(h, d);                                 // (no drop: straight at it)
        var v2 = Speed * Speed;
        var disc = v2 * v2 - Gravity * (Gravity * d * d + 2f * h * v2);
        return disc < 0f ? Mathf.Pi / 4f : Mathf.Atan((v2 - Mathf.Sqrt(disc)) / (Gravity * d));
    }

    readonly Node2D _art = new();
    Vector2 _pos, _vel, _shift;
    float _age, _fadeFrom = -1f, _angle, _spin;
    bool _awake, _prepared, _hitDone;
    int _wake, _shots;
    Ammo _ammo;
    (Color Glow, Color Core) _spell;
    /// <summary>The next spell is a bolt of lightning.</summary>
    public bool Lightning { get; set; }
    /// <summary>How big the next spell is drawn (1 = a staff's).</summary>
    public float SpellSize { get; set; } = 1f;
    /// <summary>The next note or sparkle is thrown at something: it flies fast and far instead of floating.</summary>
    public bool Flung { get; set; }
    const float FlungSpeed = 650f, FlungSeconds = 2f;
    /// <summary>The colours of the next note, wave, gust, cloud or sparkle.</summary>
    public (Color A, Color B) Tint { get; set; } = (Colors.White, Colors.White);
    /// <summary>The colours of the next spell.</summary>
    public (Color Glow, Color Core) Spell { set => _spell = value; }
    float _speed = Speed, _gravity = Gravity;
    bool _blue;
    Rect2 _bounds;
    Func<Vector2>? _pointer;
    float _radius;
    Action<Vector2, Vector2>? _hit;

    public DartWindow()
    {
        AddChild(_art);
        _art.Visible = false;
        _art.Draw += Draw;
        SetProcess(false);
    }

    /// <summary>True from <see cref="Launch"/> until the dart has faded out.</summary>
    public bool Busy => _awake;
    /// <summary>True once the window has grown to its size and drawn itself empty.</summary>
    public bool Prepared => _prepared;
    /// <summary>True once the dart has struck something and is fading.</summary>
    public bool Bounced => _fadeFrom >= 0f;
    public Vector2 Where => _pos;

    /// <summary>Call once, after adding it to the tree.</summary>
    public async void Prepare(Vector2I at)
    {
        Open(at);
        var generation = Restart();
        var want = new Rect2I(Keep(new Rect2I(at, new Vector2I(Box, Box))), new Vector2I(Box, Box));
        Position = want.Position;
        Size = want.Size;
        if (DisplayServer.GetName() == "headless") { _prepared = true; return; }       // (nothing is drawn, so there is nothing to wait for)
        if (!await Settle(generation)) return;
        _prepared = true;
    }

    /// <summary>
    /// The dart leaves <paramref name="from"/> (desktop px) the way <paramref name="dir"/> points. It stops at the edges of
    /// <paramref name="bounds"/>; where it passes within <paramref name="radius"/> of <paramref name="pointer"/> it hits it:
    /// <paramref name="hit"/> gets the place and the way it was flying.
    /// </summary>
    public bool Launch(Vector2 from, Vector2 dir, Rect2 bounds, Func<Vector2>? pointer, float radius, Action<Vector2, Vector2>? hit, Ammo ammo = Ammo.Dart, bool? blue = null)
    {
        if (_awake || !_prepared) return false;
        (_ammo, _speed, _gravity) = (ammo, Flung && ammo is Ammo.Note or Ammo.Spark ? FlungSpeed : SpeedOf(ammo), GravityOf(ammo));
        if (ammo == Ammo.Spell && Wand is { } wand) _speed = wand.Speed;
        _puff = false;
        _dotNext = 0f;
        _blue = blue ?? (++_shots & 1) == 0;                                                     // the hole gun's orbs come orange and blue in turn
        (_pos, _vel, _bounds, _pointer, _radius, _hit) = (from, dir.Normalized() * _speed, bounds, pointer, radius, hit);
        (_age, _fadeFrom, _hitDone, _spin) = (0f, -1f, false, 0f);
        _angle = _vel.Angle();
        _awake = true;
        Put();
        _art.Visible = true;
        _art.QueueRedraw();
        SetProcess(true);
        var wake = ++_wake;
        Region(wake);
        return true;
    }

    async void Region(int wake)
    {
        await ToSignal(RenderingServer.Singleton, RenderingServer.SignalName.FramePostDraw);
        if (wake != _wake || !_awake || !IsInsideTree()) return;
        var s = (Vector2)Size;
        DisplayServer.WindowSetMousePassthrough(new[] { new Vector2(0, 0), new Vector2(s.X, 0), s, new Vector2(0, s.Y) }, GetWindowId());
    }

    void Put()
    {
        var want = new Vector2I(Mathf.RoundToInt(_pos.X - Box / 2f), Mathf.RoundToInt(_pos.Y - Box / 2f));
        var actual = Keep(new Rect2I(want, new Vector2I(Box, Box)));
        _shift = want - actual;
        Position = actual;
        _art.Position = new Vector2(Box, Box) / 2f + _shift;
    }

    void Park()
    {
        _awake = false;
        _wake++;
        SetProcess(false);
        _art.Visible = false;
        _art.QueueRedraw();
        Hold();
    }

    public override void _Process(double delta)
    {
        if (!_awake) return;
        var dt = (float)delta;
        _age += dt;
        _vel.Y += _gravity * dt;
        if (_ammo == Ammo.Rain)
        {
            // the cloud drifts to hang just over the pointer and follows it about
            if (_pointer != null) _pos = _pos.Lerp(_pointer() + new Vector2(0, -28f * Body.BodySprite.ArtScale), 1f - Mathf.Exp(-4f * dt));
            if (_age > RainSeconds) Struck();
            if (Bounced && _age - _fadeFrom >= FadeSeconds) { Park(); return; }
            Put();
            _art.QueueRedraw();
            return;
        }
        // a note or a sound only lasts a little while
        if (_ammo is Ammo.Note or Ammo.Spark && _age > (Flung ? FlungSeconds : 1.1f) || _ammo is Ammo.Wave or Ammo.Gust && _age > 0.9f) Struck();
        Home(dt);
        var before = _pos;
        _pos += _vel * dt;
        Scurry(dt);
        // the pointer (the whole way it came this frame: a fast bolt would otherwise skip over it)
        if (!_hitDone && _pointer != null && _radius > 0)
        {
            var p = _pointer();
            var nearest = Geometry2D.GetClosestPointToSegment(p, before, _pos);
            var away = nearest - p;
            if (away.Length() <= _radius)
            {
                _hitDone = true;
                _pos = nearest;
                var flying = _vel.Normalized();
                _hit?.Invoke(_pos, flying);
                var normal = away.LengthSquared() > 1f ? away.Normalized() : -flying;
                _vel = _vel.Bounce(normal) * Restitution + normal * 120f;
                Struck();
                if (_ammo != Ammo.Dart) _pos = p;                                        // (a bolt ends where it found the pointer)
            }
        }
        // the floor, the walls and the ceiling
        var b = _bounds;
        if (_pos.Y > b.End.Y) { _pos.Y = b.End.Y; _vel = new Vector2(_vel.X * 0.8f, -Math.Abs(_vel.Y) * Restitution); Struck(); }
        else if (_pos.Y < b.Position.Y) { _pos.Y = b.Position.Y; _vel = new Vector2(_vel.X * 0.8f, Math.Abs(_vel.Y) * Restitution); Struck(); }
        if (_pos.X > b.End.X) { _pos.X = b.End.X; _vel = new Vector2(-Math.Abs(_vel.X) * Restitution, _vel.Y); Struck(); }
        else if (_pos.X < b.Position.X) { _pos.X = b.Position.X; _vel = new Vector2(Math.Abs(_vel.X) * Restitution, _vel.Y); Struck(); }
        if (Bounced) _angle += _spin * dt; else if (_vel.LengthSquared() > 100f) _angle = _vel.Angle();
        if (Bounced && _age - _fadeFrom >= Fades || _age >= MaxSeconds) { Park(); return; }
        Put();
        _art.QueueRedraw();
    }

    void Struck()
    {
        if (Bounced) return;
        _fadeFrom = _age;
        if (_ammo is Ammo.Note or Ammo.Spark or Ammo.Rain) return;                        // (they drift on as they fade)
        if (_ammo != Ammo.Dart) { _vel = Vector2.Zero; _spin = 0f; return; }              // an orb or a beam just stops and fades
        _spin = (GD.Randf() < 0.5f ? -1f : 1f) * (8f + GD.Randf() * 8f);
    }

    const float RainSeconds = 4f;

    void DrawSound(float px, float fade, Vector2 dir)
    {
        var (a, b) = (new Color(Tint.A, fade), new Color(Tint.B, fade));
        var dark = new Color(0.08f, 0.08f, 0.14f, 0.85f * fade);
        void Dot(float x, float y, float w, float h, Color c) => _art.DrawRect(new Rect2(new Vector2(x, y) * px, new Vector2(w, h) * px), c);
        switch (_ammo)
        {
            case Ammo.Note:
            {
                // a little quaver that sways as it drifts, edged dark so it shows on anything
                var x = Mathf.Round(Mathf.Sin(_age * 6f) * 2.5f);
                foreach (var (ox, oy, c) in new[] { (-1f, 0f, dark), (1f, 0f, dark), (0f, -1f, dark), (0f, 1f, dark), (0f, 0f, a) })
                {
                    Dot(x - 2 + ox, 1 + oy, 3, 2, c);
                    Dot(x + ox, -4 + oy, 1, 6, c);
                    Dot(x + 1 + ox, -4 + oy, 2, 1, c);
                    Dot(x + 2 + ox, -3 + oy, 1, 2, c);
                }
                Dot(x - 1, 1, 1, 1, b);
                break;
            }
            case Ammo.Spark:
            {
                var r = 2f + Mathf.Round(Mathf.Abs(Mathf.Sin(_age * 8f)) * 3f);
                Dot(-r, 0, r * 2 + 1, 1, a);
                Dot(0, -r, 1, r * 2 + 1, a);
                Dot(-1, -1, 3, 3, b);
                break;
            }
            case Ammo.Wave:
            {
                // arcs of sound, wider the further they have gone
                var turn = dir.Angle();
                var grow = 1f + _age * 2.2f;
                for (var i = 0; i < 3; i++)
                {
                    var r = (4f + i * 5f) * grow * px;
                    _art.DrawArc(-dir * 10f * px, r, turn - 0.8f, turn + 0.8f, 10, new Color(i == 1 ? b : a, fade * (1f - i * 0.2f)), 1.6f * px);
                }
                break;
            }
            case Ammo.Gust:
            {
                var side = dir.Orthogonal();
                for (var i = -1; i <= 1; i++)
                {
                    var last = -dir * (26f - Math.Abs(i) * 6f) * px + side * i * 6f * px;
                    for (var k = 1; k <= 8; k++)
                    {
                        var at = -dir * (26f - Math.Abs(i) * 6f) * (1f - k / 8f) * px + side * (i * 6f + Mathf.Sin(k * 0.8f + _age * 14f) * 2f) * px;
                        _art.DrawLine(last, at, new Color(i == 0 ? b : a, fade * k / 8f), 1.2f * px);
                        last = at;
                    }
                }
                break;
            }
            case Ammo.Rain:
            {
                var (cloud, light, drop) = (new Color(0.45f, 0.5f, 0.62f, fade), new Color(0.68f, 0.73f, 0.84f, fade), new Color(0.4f, 0.68f, 1f, fade));
                Dot(-10, -1, 20, 4, cloud);
                Dot(-7, -4, 7, 3, cloud);
                Dot(0, -6, 7, 5, cloud);
                Dot(-6, -4, 5, 1, light);
                Dot(1, -6, 4, 1, light);
                for (var i = 0; i < 6; i++) Dot(-9 + i * 3.5f, 4 + Mathf.Round((_age * 34f + i * 7f) % 22f), 1, 3, drop);
                break;
            }
        }
    }

    static readonly Texture2D?[] PeaPicture = { BodySprite.Part("peashooter_pea_00.png") };
    static readonly Texture2D?[] Splat = Four("splat"), Disc = Four("disc"), Shards = Four("shards");
    static Texture2D?[] Four(string what)
    {
        var all = new Texture2D?[4];
        for (var i = 0; i < 4; i++) all[i] = BodySprite.Part($"peashooter_{what}_{i:00}.png");
        return all;
    }

    /// <summary>The pea shooter's: a round pea, or a clay disc turning over; where it strikes or is struck it bursts (lily_peashooter.py).</summary>
    void DrawThrown(float px)
    {
        var broken = Bounced ? (int)((_age - _fadeFrom) / 0.12f) : -1;
        if (broken > 3) return;
        var (whole, bits) = _ammo == Ammo.Pea ? (PeaPicture, Splat) : (Disc, Shards);
        if ((broken >= 0 ? bits[broken] : whole[(int)(_age * 9f) % whole.Length]) is not { } picture) return;
        var size = picture.GetSize() * px;
        _art.DrawTextureRect(picture, new Rect2((-size / 2f).Round(), size), false);
    }

    /// <summary>A disc is hit: it goes to pieces where it is.</summary>
    public void Shatter() { if (_awake) Struck(); }

    /// <summary>Where it will be in so many seconds, if nothing stops it.</summary>
    public Vector2 In(float seconds) => _pos + _vel * seconds + new Vector2(0, _gravity * seconds * seconds / 2f);

    void Draw()
    {
        if (!_awake) return;
        var px = Body.BodySprite.ArtScale;
        var fade = Bounced ? Mathf.Clamp(1f - (_age - _fadeFrom) / FadeSeconds, 0f, 1f) : 1f;
        var dir = Vector2.FromAngle(_angle);
        if (_ammo >= Ammo.Note) { DrawSound(px, fade, dir); return; }
        if (_ammo is Ammo.Pea or Ammo.Disc) { DrawThrown(px); return; }
        if (_ammo == Ammo.Spell && Wand is { } wand) { DrawWand(wand, px, dir); return; }
        if (_ammo == Ammo.Spell)
        {
            // a ball of light with a tail and a few sparks circling it; where it stops it widens into a ring as it fades
            var (glow, core) = _spell;
            px *= SpellSize;
            var burst = Bounced ? (_age - _fadeFrom) / FadeSeconds : 0f;
            if (Lightning)
            {
                // a jagged bolt behind a bright point, its kinks new many times a second; where it stops, short forks flash out
                var side = dir.Orthogonal();
                var seed = (int)(_age * 24f);
                float Kink(int i) => ((seed * 31 + i * 17) % 9 - 4) * px;
                void Bolt(Vector2 from, Vector2 to, int salt)
                {
                    var last = from;
                    for (var i = 1; i <= 5; i++)
                    {
                        var next = from.Lerp(to, i / 5f) + (i < 5 ? side * Kink(i + salt) : Vector2.Zero);
                        _art.DrawLine(last, next, new Color(glow, 0.55f * fade), 2.2f * px);
                        _art.DrawLine(last, next, new Color(core, fade), 0.8f * px);
                        last = next;
                    }
                }
                if (!Bounced) Bolt(-dir * 34f * px, Vector2.Zero, 0);
                else for (var i = 0; i < 4; i++) Bolt(Vector2.Zero, Vector2.FromAngle(i * Mathf.Pi / 2f + 0.6f) * (8f + 12f * burst) * px, i * 3);
                _art.DrawCircle(Vector2.Zero, 2f * px * fade, new Color(core, fade));
                return;
            }
            if (!Bounced) _art.DrawLine(-dir * 14f * px, Vector2.Zero, new Color(glow, 0.4f), 2.6f * px);
            _art.DrawCircle(Vector2.Zero, (5f + 6f * burst) * px, new Color(glow, 0.3f * fade));
            _art.DrawCircle(Vector2.Zero, 3f * px * fade, new Color(glow, fade));
            _art.DrawCircle(Vector2.Zero, 1.6f * px * fade, new Color(core, fade));
            for (var i = 0; i < 4; i++)
            {
                var spark = Vector2.FromAngle(_age * 9f + i * Mathf.Pi / 2f) * (6f + 12f * burst) * px;
                _art.DrawRect(new Rect2((spark / px).Round() * px, new Vector2(px, px)), new Color(i % 2 == 0 ? core : glow, fade));
            }
            return;
        }
        if (_ammo == Ammo.Hole)
        {
            // an orb with a short tail: orange or blue, a white heart
            var (halo, core) = _blue ? (new Color(0.25f, 0.6f, 1f), new Color(0.55f, 0.85f, 1f)) : (new Color(1f, 0.55f, 0.1f), new Color(1f, 0.8f, 0.4f));
            _art.DrawLine(-dir * 9f * px, Vector2.Zero, new Color(halo, 0.45f * fade), 3.2f * px);
            _art.DrawCircle(Vector2.Zero, 4.2f * px, new Color(halo, 0.35f * fade));
            _art.DrawCircle(Vector2.Zero, 2.8f * px, new Color(halo, fade));
            _art.DrawCircle(Vector2.Zero, 1.9f * px, new Color(core, fade));
            _art.DrawCircle(Vector2.Zero, 0.9f * px, new Color(1f, 1f, 1f, fade));
            return;
        }
        if (_ammo == Ammo.Beam)
        {
            // a bright orange bolt with a gold heart and a glowing head
            _art.DrawLine(-dir * 16f * px, dir * 2f * px, new Color(1f, 0.5f, 0.05f, 0.5f * fade), 4.4f * px);
            _art.DrawLine(-dir * 14f * px, dir * 2f * px, new Color(1f, 0.82f, 0.3f, fade), 2.2f * px);
            _art.DrawLine(-dir * 10f * px, dir * 2f * px, new Color(1f, 1f, 0.9f, fade), 0.9f * px);
            _art.DrawCircle(dir * 2f * px, 2.6f * px, new Color(1f, 0.62f, 0.12f, fade));
            _art.DrawCircle(dir * 2f * px, 1.3f * px, new Color(1f, 0.95f, 0.7f, fade));
            return;
        }
        var head = dir * 2.5f * px;
        var tail = -dir * 4f * px;
        _art.DrawLine(tail, head, new Color(0.13f, 0.22f, 0.62f, fade), 2.4f * px);                                  // the dark blue foam body
        _art.DrawLine(head - dir * 1.2f * px, head + dir * 0.4f * px, new Color(0.98f, 0.45f, 0.1f, fade), 2.8f * px);  // the orange tip
    }
}
