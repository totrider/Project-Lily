using System;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// The dinosaur's egg (Design/meteors.md), a kind of meteor. Cracked open, the stone falls to pieces and a warm speckled egg stands in the
/// crater. She sits on it until it hatches; clicks warm it too. The baby comes out, she keeps the shell, and it follows her about for a few
/// minutes. Then it runs off, brings her something, and trots away. Not a scene: picked up or busy, egg and baby wait. What it brings and
/// the shell were settled when the light appeared (Owed), so they are hers however it ends.
/// </summary>
public partial class Brain
{
    const string ShellFind = "dino_shell_";

    NestWindow? _nest;
    Timer? _brooding;
    string _dino = "";
    float _dinoLean;
    bool _dinoPetted, _dinoHelped;

    /// <summary>"egg" (nobody sits on it), "sit", "hatch", "shell" (she is to pick it up), "follow", "fetch", "gift" (it stands there with it), "bye"; "" = no egg here.</summary>
    public string DinoPhase { get; private set; } = "";
    /// <summary>Which one it is (dinos.json).</summary>
    public string Dino => DinoPhase.Length > 0 ? _dino : "";
    /// <summary>How warm the egg is: at <see cref="MeteorData.Warm"/> it hatches.</summary>
    public double DinoWarmth { get; private set; }

    /// <summary>Gives the egg its window (after <see cref="UseMeteors"/>).</summary>
    public void UseNest(NestWindow nest)
    {
        _nest = nest;
        nest.Her = () => (_body.CentreX, _body.UsableRect());
        nest.EggClicked += WarmByHand;
        nest.BabyClicked += PetDino;
        nest.Moment += OnDinoMoment;
        nest.Stepped += DinoStep;
        AddChild(_brooding = new Timer());
        _brooding.Timeout += () =>
        {
            if (DinoPhase == "sit") Warm(MeteorData.Tick);
            else _brooding!.Stop();
        };
    }

    bool DinoCan(MeteorData.Kind kind) => kind.Babies.Length == 0 || _nest != null && kind.Babies.All(b => _nest.Has(b.Id) && BodySprite.HasFindPicture(ShellFind + b.Id));

    /// <summary>What it will bring, and the shell of the one that is in it.</summary>
    string[] DinoFinds(MeteorData.Kind kind)
    {
        var roll = _rng.Randf() * kind.Babies.Sum(b => b.Weight);
        var baby = kind.Babies.FirstOrDefault(b => (roll -= b.Weight) <= 0).Id ?? kind.Babies[^1].Id;
        for (var i = 0; i < 8; i++)
        {
            var gifts = kind.Gifts;
            if (Finds.Toward(Finds.Pick(_rng.Randf, category: gifts[_rng.RandiRange(0, gifts.Length - 1)], luck: kind.Luck), Collection, _rng.Randf, gifts) is { } gift
                && BodySprite.HasFindPicture(gift.Id)) return new[] { gift.Id, ShellFind + baby };
        }
        return new[] { ShellFind + baby };
    }

    /// <summary>The side of it she hops up from and watches from; 0 = no room.</summary>
    int BroodSide(Vector2 foot)
    {
        var screen = _body.Screens().FirstOrDefault(s => foot.X >= s.Position.X && foot.X < s.End.X, _body.UsableRect());
        bool Room(int side) => foot.X + side * 110 * BodySprite.ArtScale is var x && x > screen.Position.X && x < screen.End.X;
        var hers = _body.CentreX < foot.X ? -1 : 1;
        return Room(hers) ? hers : Room(-hers) ? -hers : 0;
    }

    void DinoLater(double seconds, Action then)
    {
        var run = _meteorRun;
        GetTree().CreateTimer(seconds / Math.Max(0.1f, _body.PlantSpeed)).Timeout += () => { if (run == _meteorRun && DinoPhase.Length > 0 && IsInstanceValid(this)) then(); };
    }

    // ---- the egg ---------------------------------------------------------------------------------

    /// <summary>The stone is in pieces, and there it stands.</summary>
    void BeginNest()
    {
        var finds = Owed.For(MeteorScene)?.Finds ?? Array.Empty<string>();
        if (_nest == null || finds.FirstOrDefault(f => f.StartsWith(ShellFind)) is not { } shell) { FinishMeteor(); return; }
        (_dino, DinoPhase, MeteorPhase, DinoWarmth, _dinoPetted, _dinoHelped) = (shell[ShellFind.Length..], "egg", "dino", 0, false, false);
        var screen = _body.Screens().FirstOrDefault(s => _meteorFoot.X >= s.Position.X && _meteorFoot.X < s.End.X, _body.UsableRect());
        _nest.Speed = _meteor!.Speed;
        _meteor.Burst();
        _nest.Begin(_dino, _meteorFoot, screen);
        RaiseMeteor();
        SayMeteor("nest");
        Face("meteor_nest");
        Changed?.Invoke();
        GoToMeteor();
    }

    /// <summary>What there is for her to do about it now; false = nothing, or she cannot.</summary>
    bool BeginDino() => DinoPhase switch
    {
        "egg" => _meteor!.Out && BeginBrood(),
        "shell" => _meteor!.Out && FetchShell(),
        "gift" => FetchGift(),
        _ => false,
    };

    bool BeginBrood()
    {
        if (!_body.Brood(new BodyController.BroodPlan(_meteorFoot, BroodSide(_meteorFoot) is 0 or -1 ? -1 : 1, () => DinoPhase == "egg", () =>
            {
                DinoPhase = "sit";
                _brooding!.Start(MeteorData.Tick / Math.Max(0.1f, _body.PlantSpeed));
                Face("meteor_sit");
                SayMeteor("sit");
                Changed?.Invoke();
            }, _ =>
            {
                if (DinoPhase == "sit") DinoPhase = "egg";                 // (called away: it keeps what warmth it has)
                SyncMeteor();
            }))) return false;
        RaiseMeteor();                                                     // she sits in front of it
        return true;
    }

    void WarmByHand()
    {
        if (DinoPhase is not ("egg" or "sit") || _nest == null) return;
        _nest.EggLove();
        if (!_dinoHelped) { _dinoHelped = true; SayMeteor("warm"); }
        Warm(MeteorData.WarmClick);
    }

    void Warm(double by)
    {
        if (_nest == null || DinoPhase is not ("egg" or "sit")) return;
        var before = DinoWarmth / MeteorData.Warm;
        DinoWarmth += by;
        var now = DinoWarmth / MeteorData.Warm;
        if (now >= 1) { HatchDino(); return; }
        if (before < 0.6 && now >= 0.6)
        {
            _nest.Crack();
            Face("meteor_stir");
            SayMeteor("stir");
        }
        if (now >= 0.6 || _rng.Randf() < 0.12) _nest.Stir(now >= 0.6);
        else if (DinoPhase == "sit" && _rng.Randf() < 0.3) _nest.EggLove();
    }

    void HatchDino()
    {
        if (_nest == null) return;
        var sat = DinoPhase == "sit";
        DinoPhase = "hatch";
        _brooding!.Stop();
        _dinoLean = 0;
        _nest.Crack();
        if (sat && _body.BroodDown(() => { if (DinoPhase == "hatch") Open(); })) return;
        Open();

        void Open() => _nest.Hatch(_body.CentreX < _meteorFoot.X ? -1 : 1);
    }

    void OnDinoMoment(string moment)
    {
        if (DinoPhase.Length == 0) return;
        switch (moment)
        {
            case "cap":
                Face("meteor_hatch");
                break;
            case "hello":
                SayMeteor("hatch");
                break;
            case "out":
                DinoPhase = "shell";
                _body.BroodOver();
                Changed?.Invoke();
                GoToMeteor();
                break;
            case "gone":
                DinoLater(_rng.RandfRange(1.5f, 4), BringGift);
                break;
            case "back" when DinoPhase == "fetch":                           // (not if the user has taken it already)
                DinoPhase = "gift";
                SayMeteor("gift");
                Face("meteor_gift");
                Changed?.Invoke();
                GoToMeteor();
                break;
            case "look":
                Face("meteor_bye");
                SayMeteor("bye");
                break;
            case "bye":
                HandOver(MeteorScene);
                Practise(Skills.Scavenging, "harvest");
                EndMeteor(0);
                break;
        }
    }

    // ---- what it leaves and what it brings -------------------------------------------------------

    string? GiftFind => Owed.For(MeteorScene)?.Finds.FirstOrDefault(f => !f.StartsWith(ShellFind));

    bool FetchShell()
    {
        if (_nest == null || BodySprite.FindPicture(ShellFind + _dino) is not { } picture) { ShellTaken(false); return false; }
        return _body.Haul(new BodyController.HaulPlan(
            () => DinoPhase == "shell" ? new BodyController.GatherTarget(_nest.Foot.X, () => true, () => DinoPhase == "shell") : null,
            () =>
            {
                if (_nest.Tossing) return false;
                var to = _body.Reach(picture);
                _nest.Toss(picture, _nest.ShellAt, to, () => ShowDinoFind(ShellFind + _dino, picture, () => ShellTaken(true)));
                _nest.ShowShell(false);
                return true;
            },
            done => { if (!done && DinoPhase == "shell") { _nest.Drop(); _nest.ShowShell(true); } SyncMeteor(); }));
    }

    void ShellTaken(bool shown)
    {
        if (DinoPhase != "shell" || _nest == null) return;
        KeepFromDino(ShellFind + _dino);
        _nest.ShowShell(false);
        _meteor!.Leave();                                                  // the crater goes with it
        DinoPhase = "follow";
        _nest.Joy();
        DinoLater(_rng.RandfRange((float)MeteorData.Follow.Min, (float)MeteorData.Follow.Max), FetchNow);
        DinoLater(shown ? 9 : 2, () => { if (DinoPhase == "follow") SayMeteor("follow"); });
        Changed?.Invoke();
    }

    /// <summary>It has had an idea.</summary>
    void FetchNow()
    {
        if (DinoPhase != "follow" || _nest == null) return;
        DinoPhase = "fetch";
        SayMeteor("fetch");
        _nest.RunOff();
    }

    void BringGift()
    {
        if (DinoPhase != "fetch" || _nest == null) return;
        if (GiftFind is { } gift && BodySprite.FindPicture(gift) is { } picture) { _nest.ComeBack(picture); RaiseMeteor(); }
        else EndMeteorQuietly();

        void EndMeteorQuietly() { HandOver(MeteorScene); EndMeteor(0); }
    }

    bool FetchGift()
    {
        if (_nest is not { Item: { } picture } || GiftFind is not { } gift) return false;
        return _body.Haul(new BodyController.HaulPlan(
            () => DinoPhase == "gift" ? new BodyController.GatherTarget(_nest.BabyX, () => !_nest.Tossing, () => DinoPhase == "gift") : null,
            () =>
            {
                if (_nest.Tossing || _nest.State != "follow") return false;
                var from = _nest.ItemAt(picture);
                _nest.Toss(picture, from, _body.Reach(picture), () => ShowDinoFind(gift, picture, () => GiftTaken(true)));
                return true;
            },
            done => { if (!done) _nest.Drop(); SyncMeteor(); }));
    }

    /// <summary>Over her head with it.</summary>
    void ShowDinoFind(string id, Texture2D picture, Action taken)
    {
        if (Finds.ById(id) is not { } find) { taken(); return; }
        var tier = Finds.RarityOf(find);
        _body.Caught(picture, tier.Colour, tier.Excitement, () =>
        {
            var line = Finds.Line(find, Collection.Count(find.Id) + 1, _rng.Randf);
            taken();
            Face($"dig_{tier.Id}");
            if (line.Length == 0 || _body.Asleep) return 2.2;
            var seconds = SpeechBubble.ReadTime(line) + 0.3;
            _bubble.Say(line, seconds, _body.FindLift);
            return seconds;
        });
    }

    void KeepFromDino(string id)
    {
        if (Owed.For(MeteorScene) is not { } prize) return;
        var left = prize.Finds.ToList();
        if (!left.Remove(id)) return;
        Owed.Promise(MeteorScene, prize with { Finds = left.ToArray() });     // (saved before she has it: never twice)
        Collection.Add(id);
    }

    void GiftTaken(bool caught)
    {
        if (DinoPhase is not ("gift" or "fetch") || _nest == null || GiftFind is not { } gift) return;
        KeepFromDino(gift);
        _nest.Item = null;
        DinoPhase = "bye";
        if (!caught) { Face("dig_keep"); SayMeteor("caught_dino"); }
        _nest.Joy(3);
        DinoLater(caught ? 8 : 5, () => { if (DinoPhase == "bye") _nest.Leave(); });
        Changed?.Invoke();
    }

    /// <summary>The user pats it; or takes what it has brought.</summary>
    void PetDino()
    {
        if (_nest == null || DinoPhase.Length == 0) return;
        if (_nest.Item != null && !_nest.Tossing && DinoPhase is "gift" or "fetch") { if (_nest.Item != null) GiftTaken(false); return; }
        _nest.Love(2);
        _nest.Joy();
        if (_dinoPetted) return;
        _dinoPetted = true;
        SayMeteor("pet");
    }

    // ---- while it is here ------------------------------------------------------------------------

    /// <summary>Frame by frame while she sits on it or watches: she goes up and down with it, and bends to look.</summary>
    void DinoStep(double delta)
    {
        if (_nest == null) return;
        if (DinoPhase == "sit") _body.BroodLift(_nest.EggUp);
        else if (DinoPhase == "hatch" && _body.Brooding == "watch" && _nest.BabyThere)
            _body.BroodLean(_dinoLean = Math.Min(6, _dinoLean + (float)delta * 14));
    }

    void EndDino()
    {
        if (DinoPhase.Length == 0) return;
        DinoPhase = "";
        _brooding?.Stop();
        _body.BroodOver();
        _nest?.PutAway();
    }

    /// <summary>Debug: an egg with this one in it comes down now.</summary>
    public string DebugDino(string id)
    {
        var said = DebugMeteor("dino");
        if (!said.StartsWith("look up") || Owed.For(MeteorScene) is not { } prize) return said;
        Owed.Promise(MeteorScene, prize with { Finds = prize.Finds.Select(f => f.StartsWith(ShellFind) ? ShellFind + id : f).ToArray() });
        return said + $", with the {id} in it";
    }

    /// <summary>Debug: on to the next part of it.</summary>
    public string DebugDinoNext()
    {
        switch (DinoPhase)
        {
            case "": return "no dinosaur egg here (Meteors > This kind: dino, and crack it)";
            case "egg" or "sit": Warm(MeteorData.Warm); return "it hatches";
            case "shell": ShellTaken(false); return "she has the shell; it follows her";
            case "follow": FetchNow(); return "it runs off for something";
            case "gift": GiftTaken(false); return "it is hers";
            default: return $"it is busy ({DinoPhase}); wait a moment";
        }
    }
}
