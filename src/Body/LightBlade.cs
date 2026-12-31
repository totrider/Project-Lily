using System;
using System.Linq;
using Godot;

namespace Lily.Body;

/// <summary>
/// A sword that folds open round a beam of light, drawn in place of the weapon's picture in the weapon's window (a child of that picture, so it
/// goes wherever the weapon goes). It wakes in her hands (the ring lights up, the halves spring apart, the beam bursts out), its beam runs while it
/// is out, and it folds shut again before it is put away. The ring is empty and only glows; when she uses an art its sign flares up in it, stays
/// while the art lasts and goes out. Its pictures are one sheet (Art/Pipeline/lily_light_swords.py): a row for the sword as it opens, two for the
/// beam's loop (plain, and thicker while an art is on), one for the beam bursting out, two for the signs (calm, flaring).
/// The third stage does not fold: the first row is it brightening, and its lit pictures are the whole sword (<c>whole</c>).
/// The core blades (fire, light, smoke round the metal) and the crossed key sword are the same without arts; the key sword is never asleep, so it starts
/// lit (Art/Pipeline/lily_lit.py). How many pictures the loop has goes by the sheet's width.
/// It has a frame step only while such a weapon is awake.
/// </summary>
public partial class LightBlade : Node2D
{
    const int Open = 5;
    // waking: how long each step lasts, the sword's picture in it, and the beam's (-1 = none yet)
    static readonly (float Seconds, int Body, int Burst)[] Steps =
    {
        (0.14f, 1, -1), (0.05f, 2, -1), (0.05f, 3, -1), (0.06f, 4, -1), (0.10f, Open, -1), (0.05f, Open, 0), (0.05f, Open, 1), (0.05f, Open, 2), (0.06f, Open, 3),
    };
    const float FlareFor = 0.22f, FadeFor = 0.3f;
    /// <summary>How long it takes to open, and to shut (seconds at speed 1).</summary>
    public static readonly float WakeSeconds = Steps.Sum(s => s.Seconds);

    readonly Sprite2D _beam, _body, _sign;
    Vector2 _cell;
    string[] _arts = Array.Empty<string>();
    float _fps = 14f, _at, _run, _artAt, _fade;
    int _art = -1, _loop = 8;
    bool _closing, _whole;

    /// <summary>True from waking until it is shut again: the sword is drawn by this, not by the weapon's own picture.</summary>
    public bool On => Visible;
    /// <summary>True once the beam is wholly out (and not going in again).</summary>
    public bool Lit => On && !_closing && _at >= WakeSeconds;
    /// <summary>The art whose sign shows ("" = the ring is empty), and how many have shown since it woke.</summary>
    public string Sign => _art >= 0 ? _arts[_art] : "";
    public int Signs { get; private set; }
    /// <summary>Which picture of the sword and of the beam shows now (the beam: -1 = none), for the self-test.</summary>
    public int BodyFrame { get; private set; }
    public int BeamFrame { get; private set; } = -1;
    public float Speed { get; set; } = 1f;

    public LightBlade()
    {
        Sprite2D Part() { var s = new Sprite2D { Centered = false, TextureFilter = TextureFilterEnum.Nearest, RegionEnabled = true }; AddChild(s); return s; }
        (_beam, _body, _sign) = (Part(), Part(), Part());
        Visible = false;
        SetProcess(false);
    }

    /// <summary>It wakes: its sheet, and where a cell's corner lies from the middle of her fist. lit = it is burning already.</summary>
    public void Wake(Texture2D sheet, Vector2 cell, Vector2 at, float fps, string[] arts, bool whole, float speed, bool lit = false)
    {
        _whole = whole;
        _loop = Math.Max(1, (int)(sheet.GetSize().X / cell.X));
        _beam.Texture = _body.Texture = _sign.Texture = sheet;
        (_cell, Position, _fps, _arts, Speed) = (cell, at, fps, arts, speed);
        (_at, _run, _art, _fade, _closing, Signs) = (lit ? WakeSeconds : 0f, 0f, -1, 0f, false, 0);
        Visible = true;
        SetProcess(true);
        Look();
    }

    /// <summary>It folds shut (the caller waits <see cref="WakeSeconds"/> and then calls <see cref="Rest"/>).</summary>
    public void Shut()
    {
        if (!On || _closing) return;
        EndArt();
        _at = Math.Min(_at, WakeSeconds);
        _closing = true;
    }

    /// <summary>Put away, or a weapon that does not fold.</summary>
    public void Rest()
    {
        Visible = false;
        _art = -1;
        SetProcess(false);
    }

    /// <summary>She uses an art: its sign flares up in the ring and stays until <see cref="EndArt"/>.</summary>
    public void StartArt(string art)
    {
        var i = Array.IndexOf(_arts, art);
        if (!On || _closing || i < 0) return;
        (_art, _artAt, _fade) = (i, 0f, 0f);
        Signs++;
    }

    /// <summary>The art is over: the sign goes out.</summary>
    public void EndArt()
    {
        if (_art >= 0 && _fade <= 0f) _fade = FadeFor;
    }

    public override void _Process(double delta)
    {
        var dt = (float)delta;
        _at += (_closing ? -dt : dt) * Speed;
        _run += dt;                                                        // (the light keeps its own pace)
        _artAt += dt;
        if (_fade > 0f && (_fade -= dt) <= 0f) _art = -1;
        Look();
    }

    void Look()
    {
        var (body, burst, t) = (_closing ? 0 : 1, -1, Math.Max(0f, _at));
        foreach (var s in Steps)
        {
            if (_closing && _at <= 0f) break;
            (body, burst) = (s.Body, s.Burst);
            if ((t -= s.Seconds) < 0f) break;
        }
        var lit = Lit;
        BodyFrame = body;
        Cell(_body, 0, body);
        var beam = (int)(_run * _fps) % _loop;
        BeamFrame = lit ? beam : burst;
        _beam.Visible = BeamFrame >= 0;
        _body.Visible = !(_whole && _beam.Visible);
        if (_beam.Visible) Cell(_beam, lit ? _art >= 0 && _fade <= 0f ? 2 : 1 : 3, BeamFrame);
        _sign.Visible = _art >= 0;
        if (_art < 0) return;
        var flares = _artAt < FlareFor;
        Cell(_sign, flares ? 5 : 4, _art);
        _sign.Modulate = new Color(1f, 1f, 1f, _fade > 0f ? _fade / FadeFor : Math.Min(1f, 0.4f + _artAt * 8f));
    }

    void Cell(Sprite2D s, int row, int column) => s.RegionRect = new Rect2(new Vector2(column * _cell.X, row * _cell.Y), _cell);
}
