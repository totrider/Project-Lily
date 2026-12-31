using Godot;

namespace Lily.Body;

// How her bow, her pickaxe, her claw line and her fishing rod look. A bow too long for her window has a second window for what sticks out of hers; it is there from the
// moment the bow leaves the pouch until it is back in.
public partial class BodyController
{
    BowWindow? _bowWin;
    Vector2I _bowWinFor;

    /// <summary>The window of a very long bow (null until she has used one; for the self-test).</summary>
    public BowWindow? LongBowWindow => _bowWin;

    /// <summary>The bow and string she uses from now on (GearArt ids; the change waits while she holds the bow).</summary>
    public void WearGear(string bow, string strip)
    {
        if (_sprite.Rig is not { } rig) return;
        rig.Posed -= ShowLongBow;
        rig.Posed += ShowLongBow;
        rig.SetGear(bow, strip);
    }

    GearArt.Pickaxe? _nextPick;

    /// <summary>The pickaxe she digs with from now on (GearArt ids); while she digs the change waits for the next dig.</summary>
    public void WearPick(string shaft, string core, string left, string right)
    {
        _nextPick = GearArt.PutTogether(shaft, core, left, right);
        if (!_digging) TakePick();
    }

    void TakePick()
    {
        if (_nextPick is not { } pick) return;
        _nextPick = null;
        if (_sprite.Swinger?.Look?.Pick != pick) _sprite.SetPick(pick);
    }

    GearArt.ClawLine? _nextClaw;

    /// <summary>The claw line she uses from now on (GearArt ids); while she has it out, or is putting it away, the change waits for the next time.</summary>
    public void WearClaw(string handle, string barrel, string hook, string cord)
    {
        _nextClaw = GearArt.Rigged(handle, barrel, hook, cord);
        if (!_hookActive && !_pouching) TakeClaw();
    }

    void TakeClaw()
    {
        if (_nextClaw is not { } claw) return;
        _nextClaw = null;
        if (_sprite.Rig is { } rig && rig.Claw != claw) rig.SetClaw(claw);
    }

    GearArt.Tackle? _tackle, _nextTackle;

    /// <summary>The fishing rod she has now (null: none given yet).</summary>
    public GearArt.Tackle? FishingRod => _tackle;

    /// <summary>The rod, line and bobber she fishes with from now on (GearArt ids); while she sits at the pond the change waits for the next time.</summary>
    public void WearRod(string rod, string line, string bobber)
    {
        _nextTackle = GearArt.Tackled(rod, line, bobber);
        if (!_fishing) TakeRod();
    }

    void TakeRod() => (_tackle, _nextTackle) = (_nextTackle ?? _tackle ?? GearArt.Tackled("", "", ""), null);

    /// <summary>The window of hook and cord (null until she has used the claw line; for the self-test).</summary>
    public HookWindow? ClawWindow => _hookWin;

    void ShowLongBow()
    {
        if (_sprite.Rig is not { } rig) return;
        if (!rig.LongBow || !rig.BowInView || Asleep)
        {
            if (_bowWin is not { Active: true }) return;
            _bowWin.End();
            _sprite.WholeWindow = false;
            return;
        }
        if (_bowWin == null)
        {
            _bowWin = new BowWindow();
            AddChild(_bowWin);
            _bowWin.Open(_win.Position);
        }
        if (!_bowWin.Active || _bowWinFor != _win.Position)
        {
            _bowWinFor = _win.Position;
            // round her shoulder, whichever way she faces
            var reach = rig.BowReach * BodySprite.ArtScale + 30f;
            var one = _sprite.RigPointInWindow(rig.NearShoulder);
            var other = new Vector2(BodySprite.WindowSize.X - one.X, one.Y);
            var box = new Rect2(one, Vector2.Zero).Expand(other).Grow(reach);
            _bowWin.Begin(new Rect2I(_win.Position + (Vector2I)box.Position.Floor(), (Vector2I)box.Size.Ceil()));
            _sprite.WholeWindow = true;
        }
        _bowWin.Set(rig, new Rect2I(_win.Position, BodySprite.WindowSize), new Transform2D(0f, rig.Front.Scale, 0f, rig.Front.Position));
    }
}
