using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// Space junk (Design/meteors.md), a kind of meteor: one of eight things somebody once sent up. It blinks before it falls and comes down head
/// over heels; cooled, she knocks it apart part by part and what is in it is hers, as with any other. Two are different: she has to sit on the
/// car first, and the black slab she only looks at, until it is not there any more.
/// </summary>
public partial class Brain
{
    const string Slab = "slab", Car = "car";
    const float DriveSeconds = 6.5f;

    string _junkNext = "";                       // (debug)
    bool _junkSat;
    int _stare;

    /// <summary>Which piece of junk is here; "" = none.</summary>
    public string Junk { get; private set; } = "";
    JunkArt.Piece? JunkPiece => Junk.Length > 0 ? JunkArt.Load().Pieces.GetValueOrDefault(Junk) : null;

    bool JunkCan(MeteorData.Kind kind) => kind.Pieces.All(p => MeteorWindow.HasJunk(p.Id));

    /// <summary>How far it reaches from its middle on one side (-1 = left), art px; <paramref name="plain"/> for a rock.</summary>
    float JunkEdge(int side, float plain) => JunkPiece is { } p ? side < 0 ? -p.Left : p.Right : plain;

    /// <summary>Her side of what lies there.</summary>
    int MeteorSide => _body.CentreX < _meteorFoot.X ? -1 : 1;

    /// <summary>Which one it is this time. The kind with as many blows as that one takes.</summary>
    MeteorData.Kind PickJunk(MeteorData.Kind kind)
    {
        (Junk, _junkSat) = ("", false);
        if (kind.Pieces.Length == 0) return kind;
        var roll = _rng.Randf() * kind.Pieces.Sum(p => p.Weight);
        var piece = kind.Pieces.FirstOrDefault(p => p.Id == _junkNext) ?? kind.Pieces.FirstOrDefault(p => (roll -= p.Weight) <= 0) ?? kind.Pieces[^1];
        Junk = _meteor!.Junk = _sky!.Junk = piece.Id;
        return kind with { Strikes = Math.Max(1, JunkPiece?.Blows ?? 1) };
    }

    /// <summary>What is in it: the thing it is known for, unless she has that already (then only now and then), and something for each of "also".</summary>
    IEnumerable<string> JunkFinds(MeteorData.Kind kind)
    {
        if (kind.Pieces.FirstOrDefault(p => p.Id == Junk) is not { } piece) yield break;
        var also = piece.Also.ToList();
        if (piece.Keep.Length > 0)
        {
            var keep = piece.Keep.Where(id => BodySprite.HasFindPicture(id) && Collection.Count(id) == 0).DefaultIfEmpty(piece.Keep[_rng.RandiRange(0, piece.Keep.Length - 1)]).ToArray();
            var it = keep[_rng.RandiRange(0, keep.Length - 1)];
            if (Collection.Count(it) == 0 || _rng.Randf() < MeteorData.Again) yield return it;
            else also.Add(also.Count > 0 ? also[0] : "treasure");
        }
        foreach (var category in also)
            for (var i = 0; i < 8; i++)
                if (Finds.Toward(Finds.Pick(_rng.Randf, category: category, luck: piece.Luck), Collection, _rng.Randf, new[] { category }) is { } find && BodySprite.HasFindPicture(find.Id))
                {
                    yield return find.Id;
                    break;
                }
    }

    void JunkLater(double seconds, Action then)
    {
        var run = _meteorRun;
        GetTree().CreateTimer(seconds / Math.Max(0.1f, _body.PlantSpeed)).Timeout += () => { if (run == _meteorRun && MeteorHere && IsInstanceValid(this)) then(); };
    }

    /// <summary>Before she takes a pickaxe to it. False: nothing special about this one.</summary>
    bool JunkFirst(out bool began)
    {
        began = false;
        if (Junk == Slab) { began = BeginStare(); return true; }
        if (Junk != Car || _junkSat || _meteorBlows > 0) return false;
        began = BeginDrive();
        return true;
    }

    /// <summary>A click on it that is not a blow. False: it is one.</summary>
    bool PokeJunk()
    {
        if (Junk == Car && _body.Brooding is "up" or "sit" or "down")        // (not under her)
        {
            _meteor!.Jolt();
            _body.BroodLift(3);
            JunkLater(0.15, () => _body.BroodLift(0));
            return true;
        }
        if (Junk != Slab) return false;
        _meteor!.Hum(1);
        if (_body.Peering.Length > 0) return true;
        if (++_meteorBlows >= MeteorData.Knocks) { SlabGone(); JunkLater(0.8, OpenSlab); }
        else JunkLater(1.6, () => { if (_body.Peering.Length == 0) _meteor?.Hum(0); });
        return true;
    }

    // ---- the car -----------------------------------------------------------------------------------

    /// <summary>A car! Up she gets, on the bonnet or the boot, whichever is on her side.</summary>
    bool BeginDrive()
    {
        var side = BroodSide(_meteorFoot);
        if (side == 0) { _junkSat = true; return false; }
        if (!_body.Brood(new BodyController.BroodPlan(_meteorFoot, side, () => MeteorPhase == "cool" && _meteorBlows == 0, Drive,
                done => { SyncMeteor(); if (done) GoToMeteor(); },
                Beside: JunkEdge(side, 30) + 20, High: side < 0 ? 22 : 25, Off: side < 0 ? -19 : 22))) return false;
        RaiseMeteor();
        SayMeteor("find");
        return true;
    }

    void Drive()
    {
        _junkSat = true;
        SayMeteor("drive");
        Face("meteor_sit");
        for (var i = 0; i < 9; i++)                                       // (it does not move. she does)
        {
            var up = i % 2 == 0 ? 1.5f : 0;
            JunkLater(1 + i * 0.22, () => _body.BroodLift(up));
        }
        JunkLater(DriveSeconds, () => _body.BroodDown(() => JunkLater(0.7, _body.BroodOver)));
    }

    // ---- the slab ----------------------------------------------------------------------------------

    /// <summary>Up to it, and there she stands.</summary>
    bool BeginStare()
    {
        var side = BroodSide(_meteorFoot);
        if (side == 0) side = MeteorSide;
        if (!_body.PeerAt(new BodyController.PeerPlan(_meteorFoot, side, () => MeteorPhase == "cool", Stare, _ =>
            {
                _stare++;
                if (MeteorPhase == "staring") { MeteorPhase = "cool"; _meteor?.Hum(0); }      // called away: it waits
                SyncMeteor();
            }, Beside: JunkEdge(side, 20) + 34))) return false;
        SayMeteor("find");
        return true;
    }

    void Stare()
    {
        MeteorPhase = "staring";
        var stare = ++_stare;
        void At(double seconds, Action act) => JunkLater(seconds, () => { if (stare == _stare && MeteorPhase == "staring") act(); });
        SayMeteor("stare");
        At(3.2, () => { _body.PeerLook("to", 7, 1.4); _meteor!.Hum(1); });
        At(5.0, () => SayMeteor("hum"));
        At(9.5, () => { _body.PeerLook("away", 0, 0.25); _meteor!.Hum(0.35f); SayMeteor("away"); });
        At(11.6, SlabGone);
        At(12.9, () => _body.PeerLook("to", 10, 0.4));
        At(13.6, () => { Face("meteor_miss"); SayMeteor("gone"); });
        At(15.2, OpenSlab);
    }

    void SlabGone() => _meteor!.Vanish();

    /// <summary>What it has left where it stood.</summary>
    void OpenSlab()
    {
        if (MeteorPhase is not ("staring" or "cool") || Junk != Slab || _meteor == null) return;
        MeteorPhase = "open";
        if (Owed.For(MeteorScene) is { Copper: > 0 } prize)
        {
            Owed.Promise(MeteorScene, prize with { Copper = 0 });         // (saved before it is paid: never twice)
            _meteorEarned += prize.Copper;
            Pay(prize.Copper, "meteor", _meteorFoot - new Vector2(0, 20 * BodySprite.ArtScale));
        }
        _body.PeerOver(true);
        SpillMeteor();
        if (MeteorPhase == "open") GoToMeteor();
    }

    /// <summary>Debug: this piece comes down now.</summary>
    public string DebugJunk(string id)
    {
        _junkNext = id;
        var said = DebugMeteor("junk");
        _junkNext = "";
        return said;
    }
}
