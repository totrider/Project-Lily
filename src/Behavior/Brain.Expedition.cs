using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// Expeditions (assets/data/expedition.json): while the user is away she walks off the screen and leaves a signpost that shows how
/// much she has found. She comes home by herself when her sack is full, or earlier with less at a click on the sign. All it knows of the user is how long since the last input
/// (<see cref="IdleFor"/>), so it needs no contract. Nothing is saved: quitting while she is out costs nothing.
/// </summary>
public partial class Brain
{
    public enum Expedition { Home, Leaving, Out, Returning }

    SignWindow? _sign;
    Timer? _expeditionCheck;
    readonly Dictionary<string, string[]> _expeditionLines = new();
    string[] _places = { "somewhere far" };
    double _awaySeconds = 1200, _expeditionCooldown = 7200;
    double _expeditionDone = -1e9, _leftAt;
    int _haulCount;
    bool _wentThisAbsence, _nearlyFull;        // one trip each time the user is away, not one after another all night
    string _place = "";

    public Expedition Trip
    {
        get => _trip;
        private set
        {
            if (_trip == value) return;
            _trip = value;
            TripChanged?.Invoke();
        }
    }
    Expedition _trip = Expedition.Home;
    /// <summary>She left, or is back (or on her way).</summary>
    public event Action? TripChanged;
    double _leavingSince;
    bool _heldUp;                              // picked up (or stopped) on the way out or home: she carries on when she can
    /// <summary>Something stopped her on her way; she carries on by herself.</summary>
    public bool HeldUp => _heldUp;
    /// <summary>Seconds of a trip for each thing she finds, and how many her sack takes.</summary>
    public double ExpeditionItemSeconds { get; set; } = 300;
    public int ExpeditionItems { get; set; } = 12;
    /// <summary>How many things are in the sack: while out, as of now.</summary>
    public int Carried => Trip == Expedition.Out ? Math.Clamp(1 + (int)((Seconds() - _leftAt) / ExpeditionItemSeconds), 1, ExpeditionItems) : _haulCount;
    /// <summary>Seconds since the user last touched mouse or keyboard; without this she never sets out by herself.</summary>
    public Func<double>? IdleFor { get; set; }
    /// <summary>Takes her window off the screen (true) and puts it back (false).</summary>
    public Action<bool>? Vanish { get; set; }
    /// <summary>What the last trip brought home.</summary>
    public IReadOnlyList<Finds.Find> LastHaul { get; private set; } = Array.Empty<Finds.Find>();
    public string LastExpeditionLine { get; private set; } = "";

    public void StartExpeditions(SignWindow sign, string path = "res://assets/data/expedition.json")
    {
        _sign = sign;
        var parsed = Json.ParseString(FileAccess.GetFileAsString(path));
        if (parsed.VariantType != Variant.Type.Dictionary) { GD.PushWarning($"Lily: cannot read {path}"); return; }
        var d = parsed.AsGodotDictionary();
        double Num(string key, double fallback) => d.ContainsKey(key) ? d[key].AsDouble() : fallback;
        var check = Num("check_seconds", 5);
        _awaySeconds = Num("away_seconds", _awaySeconds);
        _expeditionCooldown = Num("cooldown", _expeditionCooldown);
        ExpeditionItemSeconds = Num("per_item_seconds", ExpeditionItemSeconds);
        ExpeditionItems = (int)Num("max_items", ExpeditionItems);
        if (d.ContainsKey("places")) _places = d["places"].AsGodotArray().Select(x => x.AsString()).ToArray();
        if (d.ContainsKey("say"))
            foreach (var (k, v) in d["say"].AsGodotDictionary())
                _expeditionLines[k.AsString()] = v.AsGodotArray().Select(x => x.AsString()).ToArray();
        _expeditionCheck = new Timer { WaitTime = check, Autostart = true };
        _expeditionCheck.Timeout += OnExpeditionCheck;
        AddChild(_expeditionCheck);
        sign.Clicked += ComeHome;
    }

    /// <summary>The chance that a reference takes the place of one of her lines about a trip (moments "trip_leave", "trip_resume", "trip_back", "trip_tale").</summary>
    public double TripReferenceChance { get; set; } = 0.4;
    string _tripFranchise = "";                // what she set out with a nod to: she comes home with the end of the same joke

    string? TripReference(string moment)
    {
        if (moment is not ("leave" or "resume" or "back" or "tale")) return null;
        var on = "trip_" + moment;
        if (moment == "leave") _tripFranchise = "";
        var e = moment is "resume" or "back" && _tripFranchise.Length > 0 ? Reference(on, 1, franchise: _tripFranchise) : null;
        e ??= Reference(on, TripReferenceChance);
        if (e != null && moment == "leave") _tripFranchise = e.Franchise;
        return e?.Say[_rng.RandiRange(0, e.Say.Length - 1)];
    }

    string ExpeditionLine(string moment)
    {
        if (TripReference(moment) is { } nod) return nod.Replace("{place}", _place);
        if (!_expeditionLines.TryGetValue(moment, out var lines) || lines.Length == 0) return "";
        return lines[_rng.RandiRange(0, lines.Length - 1)].Replace("{place}", _place);
    }

    bool FreeToLeave => !ShopHere && !MeteorHere && !WalkerHere && !_body.Asleep && !_busy && !_bubble.Showing && !Unwrapping && ThiefLoot == null && _body.IdleOnGround && !_body.Digging && !_body.Wielding
        && !StreamerOn && !_sensor.IsFullscreen(_sensor.GetForeground());

    void OnExpeditionCheck()
    {
        // something held her up on the way out for good (a walk that is cut short does not always say so)
        if (Trip == Expedition.Leaving && !_heldUp && Seconds() - _leavingSince > 90) HoldUp();
        if (_heldUp) CarryOn();
        var idle = IdleFor?.Invoke() ?? 0;
        switch (Trip)
        {
            case Expedition.Home:
                if (idle < _awaySeconds) _wentThisAbsence = false;
                else if (!_wentThisAbsence && Seconds() - _expeditionDone >= _expeditionCooldown && FreeToLeave && SetOut()) _wentThisAbsence = true;
                break;
            case Expedition.Out:
                _sign?.Show(Carried, ExpeditionItems);
                // full: home she goes, whatever the user is at, but not over a fullscreen window or a stream
                if (Seconds() - _leftAt >= ExpeditionItemSeconds * ExpeditionItems && !StreamerOn && !_sensor.IsFullscreen(_sensor.GetForeground())) ComeHome();
                break;
        }
    }

    /// <summary>Off she goes: nearly to the nearer edge of her screen, where she sets up her sign; then on to the edge, and she is gone.</summary>
    bool SetOut(bool nearlyFull = false)
    {
        var room = _body.UsableRect();
        var right = _body.CentreX >= room.Position.X + room.Size.X / 2;
        var edge = right ? room.End.X : room.Position.X;
        // the sign stands a body's width inside of where she disappears, and she an arm's length short of that
        var stop = edge - (right ? 1 : -1) * (BodySprite.WindowSize.X / 2 + (int)(110 * BodySprite.ArtScale));
        if (!_body.Chase(() => stop, 4, 60, null, there => { if (there) SetUpSign(right, edge); else HoldUp(); }, false, 1.3f)) return false;
        var again = Trip == Expedition.Leaving;                        // held up before she had set up the sign
        Trip = Expedition.Leaving;
        _heldUp = false;
        _leavingSince = Seconds();
        if (!again)
        {
            _nearlyFull = nearlyFull;
            _place = _places[_rng.RandiRange(0, _places.Length - 1)];
        }
        LastExpeditionLine = ExpeditionLine(again ? "resume" : "leave");
        return true;
    }

    void SetUpSign(bool right, int edge)
    {
        if (Trip != Expedition.Leaving) return;
        void Line() => SayWithFace(LastExpeditionLine, "dig_keep");
        void Prepare(Vector2I foot, float lift) => _sign?.Stand(foot, 0, ExpeditionItems, !right, lift);
        if (BodySprite.ExpeditionPicture("sign") is { } picture)
        {
            // in her hand the arrow points ahead of her: the rig is drawn facing left and mirrored for the right
            var image = (Image)picture.GetImage().Duplicate();             // (a copy: the picture itself must stay as it is)
            if (image.IsCompressed()) image.Decompress();
            image.FlipX();
            var plan = new BodyController.PropPlan(ImageTexture.CreateFromImage(image), 1.2, Line, done => { if (done) WalkOff(edge); else HoldUp(); },
                Post: new BodyController.PostPlan(right, SignWindow.HeldGrip, SignWindow.GripHeight, Prepare, () => _sign?.Plant()));
            if (_body.ShowProp(plan)) return;
        }
        // without the art for it the sign is simply there
        Line();
        Prepare(new Vector2I(_body.CentreX, _body.UsableRect().End.Y), 0);
        _sign?.Plant();
        WalkOff(edge);
    }

    void WalkOff(int edge)
    {
        if (Trip == Expedition.Leaving && !_body.Chase(() => edge, 4, 60, null, LeftTheScreen, false, 1.3f)) HoldUp();
    }

    /// <summary>
    /// Something stopped her on her way out or home, mostly the user picking her up, who cannot know what she was about to do. The trip
    /// is not lost: she carries on once she is free. A sign that stands already stays; one still in her hand goes back in the pouch.
    /// </summary>
    void HoldUp()
    {
        if (Trip is not (Expedition.Leaving or Expedition.Returning)) return;
        _heldUp = true;
        if (Trip == Expedition.Leaving && _sign is { Planted: false }) _sign.PutAway();
    }

    void CarryOn()
    {
        // put down on a window: she comes down first
        if (_body.State == BodyController.BodyState.Perched && _body.CanAct && !_busy && !_bubble.Showing) { _body.DropDown(_ => { }); return; }
        if (Trip == Expedition.Returning)
        {
            if (_body.Asleep || _busy || !_body.IdleOnGround || _body.IsChasing) return;
            _heldUp = false;
            Unpack();
            return;
        }
        if (Trip != Expedition.Leaving) { _heldUp = false; return; }
        if (!FreeToLeave) return;
        var room = _body.UsableRect();
        if (_sign is { Planted: true } sign && room.HasPoint(sign.Position + sign.Size / 2))
        {
            _heldUp = false;
            _leavingSince = Seconds();
            SayWithFace(LastExpeditionLine = ExpeditionLine("resume"), "dig_keep");
            WalkOff(sign.PointsLeft ? room.Position.X : room.End.X);
            return;
        }
        // no sign yet, or it is on another monitor than she is now: from the start
        _sign?.PutAway();
        SetOut(_nearlyFull);
    }

    void LeftTheScreen(bool arrived)
    {
        if (Trip != Expedition.Leaving) return;
        // at the edge the chase's goal is clamped half a window short of it, so "arrived" is not asked of it
        var room = _body.UsableRect();
        var nearest = Math.Min(_body.CentreX - room.Position.X, room.End.X - _body.CentreX);
        if (!arrived && nearest > BodySprite.WindowSize.X) { HoldUp(); return; }      // stopped on the way
        Trip = Expedition.Out;
        _bubble.Fade();
        Vanish?.Invoke(true);
        _body.Sleep();
        _leftAt = Seconds() - (_nearlyFull ? Math.Max(0, ExpeditionItemSeconds * ExpeditionItems - 20) : 0);
        _sign?.Show(Carried, ExpeditionItems);
        _sign?.Leave();
        SyncPlants();                                 // nobody to pick it: the patch is out of sight until she is back
    }

    /// <summary>Debug: one more thing in the sack, or the sign put to rest / woken.</summary>
    public string DebugSign(bool find)
    {
        if (Trip != Expedition.Out || _sign == null) return "She is not out, so no sign is standing.";
        if (find)
        {
            if (Carried >= ExpeditionItems) return "Her sack is full already.";
            _leftAt -= ExpeditionItemSeconds;
            _sign.Show(Carried, ExpeditionItems);
            return $"She found something: {Carried} of {ExpeditionItems}.";
        }
        if (_sign.Resting) { _sign.Rouse(SignWindow.FirstSeconds); return "The sign is back to full size."; }
        if (!SignRest.Expedition.Any) return "Shrinking and fading are both off on the settings sheet.";
        _sign.Rest();
        return "The sign goes to rest.";
    }

    /// <summary>She walks back in with the sack.</summary>
    void ComeHome()
    {
        if (Trip != Expedition.Out) return;
        _haulCount = Carried;
        Trip = Expedition.Returning;
        _heldUp = false;
        _sign?.PutAway();
        Vanish?.Invoke(false);
        _body.Wake();
        SyncPlants();
        var room = _body.UsableRect();
        var inward = _body.CentreX < room.Position.X + room.Size.X / 2 ? 1 : -1;
        var x = _body.CentreX + inward * (int)(130 * BodySprite.ArtScale);
        if (!_body.Chase(() => x, 8, 30, null, _ => Unpack(), false, 1.3f)) Unpack();
    }

    /// <summary>As many finds as the sack held when she turned for home.</summary>
    List<Finds.Find> Haul()
    {
        var count = _haulCount;
        var pool = Finds.All.Where(f => !f.Made && !f.Sky && BodySprite.FindPicture(f.Id) != null).ToList();
        var haul = new List<Finds.Find>();
        while (haul.Count < count && pool.Count > 0)
        {
            // each step rarer is a good deal less likely
            var total = pool.Sum(f => Math.Pow(0.4, f.Rarity));
            var roll = _rng.Randf() * total;
            var pick = pool.FirstOrDefault(f => (roll -= Math.Pow(0.4, f.Rarity)) <= 0) ?? pool[^1];
            haul.Add(Finds.Toward(pick, Collection, _rng.Randf, batch: haul)!);
        }
        return haul.OrderBy(f => f.Rarity).ToList();
    }

    /// <summary>What was in the sack is hers.</summary>
    void Keep(List<Finds.Find> haul)
    {
        foreach (var f in haul) Collection.Add(f.Id);
        Practise(Skills.Adventuring, "trip");
        Practise(Skills.Adventuring, "haul", haul.Count);
        Changed?.Invoke();
    }

    void Unpack()
    {
        if (Trip != Expedition.Returning) return;
        Trip = Expedition.Home;
        _expeditionDone = Seconds();
        var haul = Haul();
        if (haul.Count == 0) return;
        LastHaul = haul;
        var taken = false;
        void Take()
        {
            if (taken) return;
            taken = true;
            Keep(haul);
        }
        var tale = LastExpeditionLine = ExpeditionLine("tale");
        var each = Math.Min(1.6, 12.0 / haul.Count);                   // a full sack is not a minute of holding things up
        var items = haul.Select(f =>
        {
            var said = $"{f.Name}!";
            return new BodyController.DigItem(BodySprite.FindPicture(f.Id)!, each, () =>
            {
                _bubble.Say(said, each - 0.1, _body.FindLift);
                Face($"dig_{Finds.RarityOf(f).Id}");
            }, Finds.RarityOf(f).Colour, Finds.Excitement(f));
        }).ToList();
        var closed = BodySprite.ExpeditionPicture("sack");
        var back = ExpeditionLine("back");
        var started = closed != null && _body.Unwrap(new BodyController.DigPlan(0, closed, true, Math.Max(0.9, SpeechBubble.ReadTime(back)),
            Excitement: 1,
            Glow: Finds.LevelColour,
            Loot: items,
            Opened: BodySprite.ExpeditionPicture("sack_open"),
            Shown: () => { if (back.Length > 0) _bubble.Say(back, 2.5, _body.FindLift); },
            Opening: () => { Take(); Face("dig_ponder"); },
            Emptied: () => SayWithFace(tale + " " + ExpeditionLine("done"), "dig_keep"),
            Ended: _ => { Take(); TripAcorns(); }));
        if (started) return;
        Take();
        SayWithFace(back + " " + tale, "dig_keep");
    }

    /// <summary>The trip is over: the user has hidden her, or shown her again. What she had found by then she keeps, only without the show.</summary>
    public void CancelExpedition()
    {
        if (Trip == Expedition.Home) return;
        if (Trip is Expedition.Out or Expedition.Returning)
        {
            _haulCount = Carried;
            LastHaul = Haul();
            Keep((List<Finds.Find>)LastHaul);
        }
        _heldUp = false;
        Trip = Expedition.Home;
        _expeditionDone = Seconds();
        _sign?.PutAway();
    }

    // ---- debug ----

    /// <summary>Debug: she sets out now. <paramref name="nearlyFull"/>: as if nearly done, so she is home with a full sack soon after.</summary>
    public string DebugExpedition(bool nearlyFull = false)
    {
        if (_sign == null) return "no expeditions in this mode";
        if (Trip == Expedition.Out) { ComeHome(); return "she is coming home"; }
        if (Trip != Expedition.Home) return "she is on her way already";
        if (ShopHere) return "not while the shop is here";
        if (!_body.IdleOnGround) return "she has to be standing idle on the ground";
        if (!SetOut(nearlyFull)) return "she cannot set out just now";
        return nearlyFull ? "she is off; home with a full sack in about twenty seconds" : "she is off; the sign fills as she finds things, click it to call her back";
    }
}
