using System;
using Lily.Platform;

namespace Lily.Behavior;

/// <summary>
/// Whose game is it? What she knows about the user's Steam games beyond the page in front: which are theirs, which is
/// running, which was played last (all from <see cref="ISteamWatch"/>), and what she herself saw in this run: the last
/// game looked at in the shop that is not theirs, and the last one that went into the cart. Nothing of it is saved.
/// </summary>
public partial class Brain
{
    /// <summary>The name used by the debug buttons when there is no real game to take as the example.</summary>
    public const string SteamSampleName = "Sample Game";

    int _steamPlayingId;
    string _steamSeen = "";
    (int Id, string Name) _steamCart = (0, "");

    /// <summary>The last game she saw in the shop that is not the user's ("" = none yet), and the last she saw go into the cart.</summary>
    public string SteamSeenInShop => _steamSeen;
    public string SteamSeenInCart => _steamCart.Name;

    SteamPages.Facts SteamFacts()
    {
        var steam = Steam!;
        if (_steamCart.Id > 0 && steam.Owns(_steamCart.Id)) _steamCart = (0, "");   // it was bought since: no longer "in the cart"
        return new SteamPages.Facts
        {
            AppName = steam.AppName,
            Owns = steam.Owns,
            LastPlayed = steam.LastPlayed,
            Playing = _steamPlayingId,
            Recent = SteamRecentName(SteamData.RecentDays),
            InCart = _steamCart.Name,
        };
    }

    // the game played last that she can name, if that was within so many days
    string SteamRecentName(double days)
    {
        if (Steam == null) return "";
        foreach (var id in Steam.RecentlyPlayed(8))
        {
            if (Steam.LastPlayed(id) is not { } when || (DateTime.UtcNow - when).TotalDays > days) break;
            if (Steam.AppName(id) is { Length: > 0 } name) return name;
        }
        return "";
    }

    // what she keeps of a page she noticed
    void SteamRemember(SteamPages.Page page, string name)
    {
        if (name.Length == 0 || name.EndsWith("...", StringComparison.Ordinal)) return;
        if (page.WithGame) _steamCart = (SteamPages.AppIdOf(_steamView.From), name);
        else if (!page.Yours && (page.Other || page.Name == "app") && (_steamView.Address.Length == 0 || _steamView.Address.StartsWith("store.", StringComparison.OrdinalIgnoreCase))) _steamSeen = name;
    }

    /// <summary>
    /// An example name for the debug buttons, real where there is one: for a kind about the user's own games the game they
    /// played last (that she can name), for a kind about the shop the last game she saw there in this run that is not
    /// theirs. Never a shop game for a kind about owned games or the other way round.
    /// </summary>
    (string Name, string Whose) SteamSample(bool yours)
    {
        if (yours) return SteamRecentName(double.MaxValue) is { Length: > 0 } played ? (played, "the game you played last") : (SteamSampleName, "a made-up name");
        return _steamSeen.Length > 0 ? (_steamSeen, "the last game she saw you look at in the shop") : (SteamSampleName, "a made-up name");
    }
}
