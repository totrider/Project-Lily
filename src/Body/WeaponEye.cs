using System;
using Godot;

namespace Lily.Body;

/// <summary>
/// The eye of a living weapon, drawn over the weapon's picture in the weapon's window (a child of that picture, so it goes wherever the
/// weapon goes). It is shut as the weapon comes out, wakes in her hands, glances about, now and then follows the pointer for a while (all the
/// time in a fight, and whenever the pointer is near), blinks, flies open during a fast swing and shuts again before the weapon is put away.
/// Its pictures are one sheet: a column per look (0 = straight ahead, then eight ways round from the weapon's point by way of its edge), a row
/// per <see cref="Lids"/>. It has a frame step only while such a weapon is out.
/// </summary>
public partial class WeaponEye : Sprite2D
{
    public enum Lids { Open, Wide, Half, Shut }

    const int Looks = 9;
    /// <summary>Nearer than this (desktop px) the pointer always has its attention; nearer than <see cref="Close"/> it looks straight ahead at it.</summary>
    const float Near = 170f, Close = 16f;
    const float WakeAfter = 0.35f, WakeFor = 0.16f, Startled = 0.4f, LidStep = 0.055f, ShutFor = 0.08f;

    Vector2 _cell;
    float _awakeFor, _startled, _mode, _glance, _blinkIn, _blink = -1f;
    bool _twice;

    /// <summary>Where the pointer is, desktop px.</summary>
    public Func<Vector2> Pointer { get; set; } = () => DisplayServer.MouseGetPosition();
    /// <summary>A fight: it never takes its eye off the pointer.</summary>
    public bool Hunting { get; set; }
    /// <summary>True while the weapon is swung fast.</summary>
    public Func<bool> Swung { get; set; } = () => false;
    /// <summary>True while the weapon is wholly out (not coming out or going away).</summary>
    public Func<bool> Out { get; set; } = () => true;

    /// <summary>Set when the weapon starts on its way back behind her: the lid comes down and stays down.</summary>
    public bool Closing { get; set; }

    /// <summary>Which way it looks (0 = straight ahead, 1-8 round), how far open it is, whether it follows the pointer, and its blinks so far.</summary>
    public int Look { get; private set; }
    public Lids Lid { get; private set; } = Lids.Shut;
    public bool Watching { get; private set; }
    public int Blinks { get; private set; }

    public WeaponEye()
    {
        Centered = false;
        TextureFilter = TextureFilterEnum.Nearest;
        RegionEnabled = true;
        Visible = false;
        SetProcess(false);
    }

    /// <summary>The weapon now out has this eye: its sheet, a cell's size and where a cell lies on the weapon (from her fist).</summary>
    public void Wake(Texture2D sheet, Vector2 cell, Vector2 at, bool hunting)
    {
        (Texture, _cell, Position, Hunting) = (sheet, cell, at, hunting);
        (_awakeFor, _startled, _mode, _glance, _blink, _twice) = (0f, 0f, 0f, 0f, -1f, false);
        _blinkIn = (float)GD.RandRange(1.2, 3.0);
        (Look, Lid, Watching, Blinks) = (0, Lids.Shut, false, 0);
        Closing = false;
        Show(Lids.Shut);
        Visible = true;
        SetProcess(true);
    }

    /// <summary>Put away, or a weapon without an eye.</summary>
    public void Rest()
    {
        Visible = false;
        Hunting = false;
        SetProcess(false);
    }

    /// <summary>The way from the eye to a place, as one of the sheet's looks. <paramref name="to"/> is in the weapon's own directions (its point is to the left).</summary>
    public static int LookToward(Vector2 to) =>
        1 + Mathf.PosMod(Mathf.RoundToInt(Mathf.Atan2(to.Y, -to.X) / (Mathf.Tau / 8f)), 8);

    public override void _Process(double delta)
    {
        var dt = (float)delta;
        if (Closing || !Out())
        {
            // on its way out it has not woken yet; on its way back the lid is down before it is gone
            Show(_awakeFor > 0f && Lid is Lids.Open or Lids.Wide ? Lids.Half : Lids.Shut);
            _awakeFor = 0f;
            return;
        }
        _awakeFor += dt;
        if (_awakeFor < WakeAfter) { Show(Lids.Shut); return; }
        if (_awakeFor < WakeAfter + WakeFor) { Show(Lids.Half); return; }

        if (Swung()) _startled = Startled;
        if (_startled > 0f)
        {
            _startled -= dt;
            _blink = -1f;
            Look = 1;                                                      // along the blade, at whatever is about to be hit
            Show(Lids.Wide);
            return;
        }

        var place = GlobalTransform;
        var gap = Pointer() - (Vector2)GetWindow().Position - place * (_cell / 2f);
        _mode -= dt;
        if (_mode <= 0f)
        {
            Watching = !Watching;
            _mode = (float)(Watching ? GD.RandRange(1.8, 4.5) : GD.RandRange(1.5, 3.5));
        }
        if (Hunting || Watching || gap.Length() < Near)
        {
            Look = gap.Length() < Close ? 0 : LookToward(place.AffineInverse().BasisXform(gap));
            _glance = 0f;
        }
        else if ((_glance -= dt) <= 0f)
        {
            Look = (Look + GD.RandRange(1, Looks - 1)) % Looks;            // (always somewhere else than now)
            _glance = GD.Randf() < 0.35f ? (float)GD.RandRange(0.12, 0.25) : (float)GD.RandRange(0.4, 1.2);
        }

        if (_blink < 0f && (_blinkIn -= dt) <= 0f)
        {
            _blink = 0f;
            Blinks++;
        }
        if (_blink < 0f) { Show(Lids.Open); return; }
        _blink += dt;
        Show(_blink < LidStep || _blink >= LidStep + ShutFor ? Lids.Half : Lids.Shut);
        if (_blink < LidStep * 2f + ShutFor) return;
        _blink = -1f;
        _twice = !_twice && GD.Randf() < 0.25f;
        _blinkIn = _twice ? 0.09f : (float)GD.RandRange(1.6, 4.5);
    }

    void Show(Lids lid)
    {
        Lid = lid;
        RegionRect = new Rect2(new Vector2(Look * _cell.X, (int)lid * _cell.Y), _cell);
    }
}
