namespace Lily.Behavior;

/// <summary>
/// Where her acorns come from, besides the ice pond (fishing.json) and the little oak on the taskbar (plants.json): now and then
/// one lies buried where she digs (a squirrel forgot it), and a trip may bring a few home. Numbers and lines: cooking.json 'acorns'
/// and 'say'. A squirrel may come to take one back (Brain.Thief.cs).
/// </summary>
public partial class Brain
{
    public const string Acorn = "acorn";

    /// <summary>After a dig of her own. <paramref name="sure"/>: whatever the dice. Returns whether there was one.</summary>
    public bool BuriedAcorn(bool sure = false)
    {
        if (!_cookWired || CookingData.ById(Acorn) == null || !sure && _rng.Randf() >= CookingData.AcornDig) return false;
        Pantry.AddStock(Acorn);
        SayAfter(CookLine("acorn_dig"));
        Changed?.Invoke();
        return true;
    }

    /// <summary>After a trip has been unpacked. Returns how many there were.</summary>
    public int TripAcorns(bool sure = false)
    {
        if (!_cookWired || CookingData.ById(Acorn) == null || !sure && _rng.Randf() >= CookingData.AcornTrip) return 0;
        var n = _rng.RandiRange(CookingData.AcornCount.Min, CookingData.AcornCount.Max);
        for (var i = 0; i < n; i++) Pantry.AddStock(Acorn);
        SayAfter(CookLine(n == 1 ? "acorn_trip_one" : "acorn_trip").Replace("{n}", n.ToString()));
        Changed?.Invoke();
        return n;
    }
}
