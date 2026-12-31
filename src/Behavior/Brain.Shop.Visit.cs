using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// The travelling shop's visits (assets/data/shop.json): when it comes, its sign on the ground, and her part in it. She walks over
/// and stays a few seconds, calls out once more before it packs up, and comes when the user opens it.
/// The user must not lose a visit without knowing: it only comes while they are about, it waits while something full screen (or
/// hiding her) keeps the sign out of sight, and once the shop is open it stays until the user leaves it. She has to be home for it, and does not set
/// out on an expedition while it is here.
/// </summary>
public partial class Brain
{
    /// <summary>Seconds a visit still lasts at least once the sign can be seen again, and while the sheet is open.</summary>
    const double ShopSeenAgain = 300, ShopSheetStay = 60;
    const double ShopRetry = 60, ShopCallPatience = 120;
    const float ShopWalkSpeed = 2.2f;

    ShopSignWindow? _shopSign;
    Timer? _shopClock, _shopWalk, _shopStay;
    Vector2I _shopFoot;
    string _shopCall = "";                       // what she is on her way to the sign for
    double _shopCallUntil;
    bool _shopCalledLast, _shopUnseen, _shopNear;

    /// <summary>Opens the sheet and closes it (set by the app), and whether it is open.</summary>
    public Action? OpenShopSheet { get; set; }
    public Action? CloseShopSheet { get; set; }
    public bool ShopSheetOpen { get; private set; }
    /// <summary>The shop is here (or only out of sight for now).</summary>
    public bool ShopHere => _shopSign != null && Shop.Visiting;
    /// <summary>She is at the sign, or on her way.</summary>
    public bool AtShop => _shopNear;
    public string LastShopLine { get; private set; } = "";

    public void StartShop(ShopSignWindow sign)
    {
        _shopSign = sign;
        Timer Once(Action then)
        {
            var timer = new Timer { OneShot = true };
            timer.Timeout += then;
            AddChild(timer);
            return timer;
        }
        _shopClock = Once(CheckShop);
        _shopWalk = Once(WalkToShop);
        _shopStay = Once(ShopStayOver);
        sign.Clicked += () => OpenShopSheet?.Invoke();
        sign.Dismissed += () => EndShop("dismissed");
        _sensor.ForegroundChanged += ShopForeground;
        TreeExiting += () => _sensor.ForegroundChanged -= ShopForeground;
        if (!Shop.Visiting && Shop.Next <= 0) Shop.PlanNext(_shopDice.Randf, first: true);
        if (!Shop.Visiting && Shop.Looks.Count > Shop.Data.LooksMost) PlanLooks();      // (the visit ended while she was closed)
        _shopUnseen = Shop.Visiting;             // left standing when she was closed: it is put up again
        _shopClock.Start(ShopRetry);             // (she has only just arrived herself)
    }

    void ShopForeground(Platform.WindowId id) => SyncShop();

    /// <summary>Can its sign be seen now?</summary>
    bool ShopCanShow => !_body.Asleep && !_sensor.IsFullscreen(_sensor.GetForeground());

    int ShopSignWidth => (int)(ShopSignWindow.Wide * BodySprite.ArtScale);
    /// <summary>From the post to the middle of the whole sign (desktop px).</summary>
    static int ShopSignMiddle => (int)((ShopSignWindow.Wide / 2f - 9) * BodySprite.ArtScale);

    // ---- the clock ----

    void SetShopClock()
    {
        if (_shopClock == null) return;
        var at = !Shop.Visiting ? Shop.Next : _shopCalledLast ? Shop.Until : Shop.Until - Shop.Data.LastCall;
        var wait = at - Shop.Now();
        _shopClock.Start(wait <= 0 ? ShopRetry : Math.Clamp(wait, 1, 3600));
    }

    /// <summary>What the time says: it comes, she calls out once more, it packs up.</summary>
    public void CheckShop()
    {
        var now = Shop.Now();
        if (Shop.Visiting)
        {
            ClearPlushies();
            SyncShop();
            var left = Shop.Until - now;
            if (left <= 0)
            {
                if (ShopSheetOpen) Shop.StayFor(ShopSheetStay);
                else if (_shopUnseen) { _shopClock!.Start(ShopRetry); return; }     // it waits to be seen again
                else { EndShop("gone"); return; }
            }
            else if (!_shopCalledLast && left <= Shop.Data.LastCall + 1)
            {
                _shopCalledLast = true;
                if (!ShopSheetOpen && !_shopUnseen) CallToShop("last");
            }
        }
        else if (now >= Shop.Next && (IdleFor?.Invoke() ?? 0) < Shop.Data.PresentSeconds) ShopComes();
        SetShopClock();
    }

    /// <summary>Why it cannot come just now; "" = it can.</summary>
    string ShopWaits => _shopSign == null ? "no shop in this mode"
        : Trip != Expedition.Home ? "she is not home; it waits until she is back"
        : _body.Digging ? "she is busy; it waits"
        : _body.StayingNear && !_shopNear ? "she is being introduced; it waits"
        : MeteorHere ? "a meteor has come down; it waits"
        : WalkerHere ? "the walking machine is here; it waits"
        : !ShopCanShow ? "she is hidden, or something full screen is in front; it waits" : "";

    bool ShopComes()
    {
        if (ShopWaits.Length > 0 || !PlaceShopFoot()) return false;
        if (!OpenShop()) return false;
        _shopCalledLast = _shopUnseen = _shopTurned = false;
        _shopSign!.Appear(_shopFoot, ShopUpsideDown);
        CallToShop("come");
        return true;
    }

    bool PlaceShopFoot()
    {
        if (_body.SignSpot(ShopSignWidth, _shopDice.Randf) is not { } x) return false;
        _shopFoot = new Vector2I(x - ShopSignMiddle, _body.UsableRect().End.Y);
        return true;
    }

    /// <summary>Its sign goes out of sight with her, and under something full screen, and comes back after.</summary>
    public void SyncShop()
    {
        if (_shopSign == null || !Shop.Visiting) return;
        if (!ShopCanShow)
        {
            if (_shopUnseen) return;
            _shopUnseen = true;
            _shopSign.PutAway();
            LeaveShopSide();
            return;
        }
        if (!_shopUnseen) return;
        if (_shopFoot == default || !_body.SignSpotClear(_shopFoot.X + ShopSignMiddle, ShopSignWidth) || _shopFoot.Y != _body.UsableRect().End.Y)
            if (!PlaceShopFoot()) return;                                    // (tried again when a window changes, and by the clock)
        _shopUnseen = false;
        Shop.StayFor(ShopSeenAgain);
        _shopCalledLast = false;
        _shopSign.Appear(_shopFoot, ShopUpsideDown);
        SetShopClock();
    }

    /// <summary>The visit is over: its time is up, or the user has sent it away.</summary>
    void EndShop(string moment)
    {
        if (!Shop.Visiting) return;
        Shop.Leave();
        PlanLooks();
        Shop.PlanNext(_shopDice.Randf);
        _shopSign?.PackUp();
        _shopUnseen = false;
        CloseShopSheet?.Invoke();
        LeaveShopSide();
        ShopSay(moment, "released");
        SetShopClock();
        Changed?.Invoke();
    }

    // ---- her part ----

    void ShopSay(string moment, string face, string name = "")
    {
        if (_body.Asleep || (PrankShopLines(moment) ?? PlushShopLines(moment) ?? Shop.Data.Say.GetValueOrDefault(moment)) is not { Length: > 0 } lines) return;
        LastShopLine = lines[_shopDice.RandiRange(0, lines.Length - 1)].Replace("{name}", name);
        SayWithFace(LastShopLine, face);
    }

    /// <summary>She says so and goes over to the sign, as soon as she is free to.</summary>
    void CallToShop(string moment)
    {
        if (_shopSign is not { Standing: true }) return;
        ShopSay(moment, "dig_ponder");
        _shopCall = moment;
        _shopCallUntil = Seconds() + ShopCallPatience;
        WalkToShop();
    }

    void WalkToShop()
    {
        if (_shopCall.Length == 0) return;
        if (_shopSign is not { Standing: true } || Seconds() > _shopCallUntil) { _shopCall = ""; return; }
        _shopWalk!.Start(2);                     // looked at again: picked up on the way, she sets off again once she is put down
        if (_busy || _body.IsChasing) return;
        if (_body.State == BodyController.BodyState.Perched && _body.CanAct) { _body.DropDown(_ => { }); return; }
        if (!_body.IdleOnGround) return;
        // beside it, on the side she comes from
        var middle = _shopFoot.X + ShopSignMiddle;
        var off = ShopSignWidth / 2 + (int)(38 * BodySprite.ArtScale);
        var x = _body.CentreX <= middle ? middle - off : middle + off;
        if (Math.Abs(_body.CentreX - x) <= 16) { ReachedShop(x); return; }
        _body.Chase(() => x, 12, 60, null, arrived => { if (arrived) ReachedShop(x); }, false, ShopWalkSpeed);
    }

    void ReachedShop(int x)
    {
        if (_shopCall.Length == 0) return;
        var moment = _shopCall;
        _shopCall = "";
        _shopWalk!.Stop();
        _shopNear = true;
        _body.StayNear(x, (int)(20 * BodySprite.ArtScale));
        if (moment == "come") ShopSay("look", "dig_keep");
        _shopStay!.Start(Mathf.Lerp(Shop.Data.Stay.Least, Shop.Data.Stay.Most, _shopDice.Randf()));
    }

    void ShopStayOver()
    {
        if (ShopSheetOpen) { _shopStay!.Start(5); return; }
        LeaveShopSide();
    }

    void LeaveShopSide()
    {
        _shopCall = "";
        _shopWalk?.Stop();
        _shopStay?.Stop();
        if (!_shopNear) return;
        _shopNear = false;
        _body.RoamFreely();
    }

    // ---- the sheet ----

    /// <summary>The user has opened the shop: what is on offer is no secret any more, and she comes over.</summary>
    public void ShopSheetOpened()
    {
        ShopSheetOpen = true;
        ClearPlushies();
        Collection.See(Shop.Offers.Select(o => o.Id));
        Shop.StayFor(ShopSheetStay);
        CallToShop("open");
    }

    public void ShopSheetClosed() => ShopSheetOpen = false;

    /// <summary>The user leaves the shop (and has said yes to it): the visit is over, whatever time it had left.</summary>
    public void LeaveShop() => EndShop("left");

    // ---- debug ----

    /// <summary>Debug: the sign to rest, or back.</summary>
    public string DebugShopSign()
    {
        if (_shopSign is not { Standing: true }) return "no shop sign is standing";
        if (_shopSign.Resting) { _shopSign.Rouse(RestingSign.FirstSeconds); return "the sign is back to full size"; }
        if (!SignRest.Shop.Any) return "shrinking and fading are both off on the settings sheet";
        _shopSign.Rest();
        return "the sign goes to rest";
    }

    /// <summary>Debug: she calls out once more, and it packs up soon after.</summary>
    public string DebugShopLastCall()
    {
        if (!ShopHere) return "no shop now";
        Shop.CutTo(30);
        _shopCalledLast = true;
        CallToShop("last");
        SetShopClock();
        return "last call: it packs up in 30 seconds";
    }

    /// <summary>Debug: opens the sheet as a click on the sign does.</summary>
    public string DebugShopSheet()
    {
        if (!Shop.IsOpen) return "no shop now: make it come first";
        if (OpenShopSheet == null) return "no sheet in this mode";
        OpenShopSheet();
        return "the sheet is open";
    }
}
