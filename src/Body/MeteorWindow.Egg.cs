using System;
using Godot;

namespace Lily.Body;

// The leathery egg: a meteor that is not cracked but opens by itself (Brain.Egg.cs). Here is the egg, and the clock of its scene
// (EggTape): shut, it stirs now and then; open, it plays to its end. What sticks in it lies between its back and its front.
public partial class MeteorWindow
{
    const int EggHigh = 82;                      // with its petals out, art px

    Texture2D? _shell, _shellFront, _shellHot;
    EggTape _tape = new();
    bool _eggPlays;
    float _eggClock;
    int _eggUntil;

    public bool IsEgg => _kind == "egg";
    /// <summary>Which side of it she stands on (-1 left, 1 right): that way it leaps. The drawings are for the left; the other is mirrored.</summary>
    public int EggSide { get; set; } = -1;
    /// <summary>It has begun to open.</summary>
    public bool EggOpen { get; private set; }
    public bool EggPlaying => _eggPlays && EggOpen;
    public int EggShot { get; private set; }
    /// <summary>The picture of the moment has changed or moved on: which shot, and how far to the next (0..1).</summary>
    public event Action<int, float>? EggMoved;
    /// <summary>A new part of the scene begins (<see cref="EggTape.Beats"/>).</summary>
    public event Action<string>? EggBeat;
    public event Action? EggOver;

    bool HasEgg()
    {
        _shell = BodySprite.Part("meteor_eggshell_00.png");
        _shellFront = BodySprite.Part("meteor_eggfront_00.png");
        _shellHot = BodySprite.Part("meteor_egghot_00.png");
        _tape = EggTape.Load();
        return _shell != null && _shellFront != null && _shellHot != null && _tape.Shots.Count > 0;
    }

    void ResetEgg() => (EggOpen, _eggPlays, _eggClock, EggShot, _eggUntil) = (false, false, 0, 0, 0);

    /// <summary>Something in there moves.</summary>
    void StirEgg() => (_eggPlays, _eggClock, EggShot, _eggUntil) = (true, 0, _tape.Beats["twitch"], _tape.Beats["open"]);

    /// <summary>A knock on it.</summary>
    public void KnockEgg()
    {
        if (State != "rock" || EggOpen) return;
        _jolt = 1;
        StirEgg();
        SetProcess(true);
    }

    /// <summary>It opens; the rest follows by itself.</summary>
    public void OpenEgg()
    {
        if (State != "rock" || EggOpen || !IsEgg) return;
        (EggOpen, _eggPlays, _eggClock, EggShot, _eggUntil) = (true, true, 0, _tape.Beats["open"], _tape.Shots.Count);
        SetProcess(true);
    }

    /// <summary>What came out of it is off the screen: that was all.</summary>
    public void EndEgg()
    {
        if (!EggPlaying) return;
        _eggPlays = false;
        Refresh();
        EggOver?.Invoke();
    }

    /// <summary>Something sticks in it, <paramref name="aside"/> art px off its middle.</summary>
    public Loot Tuck(Texture2D picture, string find, float aside)
    {
        var loot = new Loot { Picture = picture, Find = find, X = Foot.X + aside * Art, Fly = 1, Tucked = true };
        Lying.Add(loot);
        Refresh();
        return loot;
    }

    /// <summary>False if it was put away meanwhile.</summary>
    bool TickEgg(float dt)
    {
        if (!_eggPlays) return true;
        _eggClock += dt;
        while (_eggPlays && _eggClock >= _tape.Shots[EggShot].Seconds)
        {
            _eggClock -= _tape.Shots[EggShot].Seconds;
            if (EggShot + 1 >= _eggUntil)
            {
                if (EggOpen) { EndEgg(); return InUse; }
                (_eggPlays, EggShot) = (false, 0);
                return true;
            }
            EggShot++;
            if (!EggOpen) continue;
            foreach (var (name, at) in _tape.Beats) if (at == EggShot) EggBeat?.Invoke(name);
            if (!InUse) return false;
        }
        if (EggOpen && _eggPlays) EggMoved?.Invoke(EggShot, Math.Clamp(_eggClock / _tape.Shots[EggShot].Seconds, 0, 1));
        return InUse;
    }

    sealed partial class Painter
    {
        void DrawEgg(Vector2 shake, float fade)
        {
            Put(Of._crater, Of.Foot - new Vector2(0, High * Art / 2), 1, fade);
            var tint = Colors.White with { A = fade };
            void Shell(Texture2D? sheet, int state, Color colour)
            {
                if (sheet == null) return;
                DrawSetTransform((Of.Foot - Of.Position + shake).Round(), 0, new Vector2(Of.EggSide < 0 ? Art : -Art, Art));
                DrawTextureRectRegion(sheet, new Rect2(-EggTape.Cell.X / 2, -EggTape.Ground, EggTape.Cell),
                    new Rect2(state % EggTape.Row * EggTape.Cell.X, state / EggTape.Row * EggTape.Cell.Y, EggTape.Cell), colour);
                DrawSetTransform(Vector2.Zero);
            }
            Shell(Of._shell, Of._tape.Shots[Of.EggShot].Shell, tint);
            var inside = false;
            foreach (var l in Of.Lying)
                if (l is { Tucked: true, To: null, Gone: < 0 }) { Put(l.Picture, Of.Place(l), 1, fade); inside = true; }
            if (inside) Shell(Of._shellFront, 0, tint);
            if (Of.State == "rock" && Of.Heat > 0) Shell(Of._shellHot, 0, Colors.White with { A = Math.Clamp(Of.Heat * 1.35f, 0, 1) * (0.93f + 0.07f * Mathf.Sin(Of._clock * 5)) });
        }
    }
}
