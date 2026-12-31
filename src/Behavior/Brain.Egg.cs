using System;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// The leathery egg (Design/meteors.md), a kind of meteor. Cold, it is not cracked: she goes up to it (or the user knocks on it often
/// enough) and it opens like a flower. What is in it leaps at her, misses, is very sure it has caught her, finds out, tries again, and
/// runs. It never touches her. Clicked, it drops coins. What sticks in the egg is hers. The scene itself is data (<see cref="EggTape"/>).
/// </summary>
public partial class Brain
{
    const float EggRun = 262;                    // from the egg to past where it lands, art px: that much room it needs on her side

    LeaperWindow? _leaper;
    int _eggSide = -1, _eggPokes;

    /// <summary>Gives the egg its creature (after <see cref="UseMeteors"/>).</summary>
    public void UseEgg(LeaperWindow leaper)
    {
        _leaper = leaper;
        _meteor!.EggMoved += OnEggMoved;
        _meteor.EggBeat += OnEggBeat;
        _meteor.EggOver += OnEggOver;
        leaper.Clicked += PokeLeaper;
    }

    /// <summary>The side of it she will stand on: the one she is on, if there is room for the leap. 0 = no room on either.</summary>
    int EggSide(Vector2 foot)
    {
        var screens = _body.Screens();
        var screen = screens.FirstOrDefault(s => foot.X >= s.Position.X && foot.X < s.End.X, _body.UsableRect());
        bool Room(int side) => foot.X + side * EggRun * BodySprite.ArtScale is var x && x > screen.Position.X && x < screen.End.X;
        var hers = _body.CentreX < foot.X ? -1 : 1;
        return Room(hers) ? hers : Room(-hers) ? -hers : 0;
    }

    /// <summary>She goes up to it for a closer look, and that is enough.</summary>
    bool BeginEgg()
    {
        if (!_body.PeerAt(new BodyController.PeerPlan(_meteorFoot, _eggSide, () => MeteorPhase == "cool", OpenEgg, _ => SyncMeteor()))) return false;
        SayMeteor("peek");
        return true;
    }

    void OpenEgg()
    {
        if (MeteorPhase != "cool" || Meteor is not { Egg: true } || _meteor == null || _leaper == null) return;
        MeteorPhase = "opening";
        _eggPokes = 0;
        var screen = _body.Screens().FirstOrDefault(s => _meteorFoot.X >= s.Position.X && _meteorFoot.X < s.End.X, _body.UsableRect());
        _leaper.Speed = _meteor.Speed;
        _leaper.Begin(_meteorFoot, _eggSide, screen);
        _meteor.OpenEgg();
        RaiseMeteor();
        SayMeteor("open");
        Changed?.Invoke();
    }

    void OnEggMoved(int shot, float part)
    {
        if (MeteorPhase != "opening" || _leaper == null || _meteor == null) return;
        var tape = EggTape.Load();
        _leaper.Show(shot, part);
        _body.PeerStep(tape.Shots[shot].Her, tape.Shots[Math.Min(shot + 1, tape.Shots.Count - 1)].Her, part);
        if (shot >= tape.Beats["leap"] + 3) FillEgg();
        if (_leaper.Gone) _meteor.EndEgg();
    }

    /// <summary>What it leaves behind shows as soon as it is out.</summary>
    void FillEgg()
    {
        if (_meteor!.Lying.Count > 0) return;
        var finds = (Owed.For(MeteorScene)?.Finds ?? Array.Empty<string>()).Where(id => BodySprite.FindPicture(id) != null).ToList();
        for (var i = 0; i < finds.Count; i++) _meteor.Tuck(BodySprite.FindPicture(finds[i])!, finds[i], finds.Count == 1 ? 0 : -7 + 13f * i / (finds.Count - 1));
    }

    void OnEggBeat(string beat)
    {
        if (MeteorPhase != "opening") return;
        if (beat == "splat") { SayMeteor("miss"); Face("meteor_miss"); }
        if (beat == "come" && _body.Peering.Length > 0) SayMeteor("loom");
    }

    void OnEggOver()
    {
        if (MeteorPhase != "opening") return;
        MeteorPhase = "open";
        _leaper?.Rest();
        FillEgg();
        if (Owed.For(MeteorScene) is { Copper: > 0 } prize)
        {
            Owed.Promise(MeteorScene, prize with { Copper = 0 });         // (saved before it is paid: never twice)
            _meteorEarned += prize.Copper;
            Pay(prize.Copper, "meteor", _meteorFoot - new Vector2(0, 36 * BodySprite.ArtScale));
        }
        _body.PeerOver(true);
        Face("meteor_egg");
        if (_meteor!.Lying.Count == 0) { FinishMeteor(); return; }
        SayMeteor("bolt");
        Changed?.Invoke();
        GoToMeteor();
    }

    /// <summary>The user got it: it drops something. Not for ever.</summary>
    void PokeLeaper(Vector2 at)
    {
        if (MeteorPhase != "opening" || Meteor is not { } kind || _eggPokes >= MeteorData.Pokes) return;
        if (_eggPokes++ == 0) SayMeteor("poke");
        var copper = Roll(kind.Poke);
        _meteorEarned += copper;
        Pay(copper, "meteor", at);
    }

    /// <summary>Debug: it opens now, whether she is there or not.</summary>
    public string DebugOpenEgg()
    {
        if (Meteor is not { Egg: true }) return "no egg here (Meteors > This kind: egg)";
        if (MeteorPhase == "hot") return "still too hot";
        if (MeteorPhase != "cool") return $"it is {MeteorPhase}";
        OpenEgg();
        return "it opens";
    }
}
