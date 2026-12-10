using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;

namespace Lily.Contract;

/// <summary>
/// What she calls the person at the screen and everybody else. Both are the user's own choices on the scroll (the line "you" and
/// the drop-down "others" of the naming clause in contract.json), kept in the saved contract and nowhere else. Lines anywhere in
/// her data may use the tokens <see cref="Fill"/> replaces:
/// {you} {You} = the word as written / with a capital; {the_You} {The_You} = for the scroll's formal voice ("the Big One", or just
/// "Mira" for a name); {other} {Other} {others} {Others} = one / several other people (when the user's own word is the same,
/// "other lord" / "other lords", so a line still tells them apart); {plain_other} {plain_others} = the word as chosen, never
/// prefixed (for lines that are about the two words being the same).
/// </summary>
public sealed class Names
{
    public const string YouField = "you", OthersSelect = "others";

    readonly ContractClause? _you, _others;
    readonly Func<ContractState?> _state;

    public Names(ContractText text, Func<ContractState?> state)
    {
        _state = state;
        _you = text.Clauses.Find(c => c.FieldId == YouField);
        _others = text.Clauses.Find(c => c.SelectId == OthersSelect);
    }

    /// <summary>
    /// While this says yes (streamer mode), she uses her default word for the user instead of what is written on the scroll:
    /// a written name may be a real one, and what she says can end up in a recording.
    /// </summary>
    public Func<bool>? Discreet { get; set; }

    string DefaultYou => _you is { FieldDefault.Length: > 0 } c ? c.FieldDefault : "big one";

    /// <summary>What she calls the user: what is written on the scroll, tidied; her own default while the line is empty.</summary>
    public string You
    {
        get
        {
            if (Discreet?.Invoke() == true) return DefaultYou;
            var written = Tidy(_state()?.Field(YouField) ?? "", _you?.FieldMax ?? 24);
            return written.Length > 0 ? written : DefaultYou;
        }
    }

    /// <summary>Is the user's word still her own default?</summary>
    public bool YouIsDefault => string.Equals(You, DefaultYou, StringComparison.OrdinalIgnoreCase);

    (string Id, string One, string Many) OtherWords
    {
        get
        {
            if (_others == null || _others.SelectOptions.Count == 0) return ("", "big one", "big ones");
            var id = _state()?.Choices.GetValueOrDefault(OthersSelect) ?? _others.SelectDefault;
            var i = _others.SelectOptions.FindIndex(o => o.Id == id);
            if (i < 0) i = Math.Max(0, _others.SelectOptions.FindIndex(o => o.Id == _others.SelectDefault));
            return _others.SelectOptions[i];
        }
    }

    public string Other => OtherWords.One;
    public string Others => OtherWords.Many;

    /// <summary>The user is called the same as everybody else (she has something to say about that).</summary>
    public bool SameWord => string.Equals(You, Other, StringComparison.OrdinalIgnoreCase) || string.Equals(You, Others, StringComparison.OrdinalIgnoreCase);

    /// <summary>One of the offered words that the scroll writes with "the" in front; anything else is taken for a name.</summary>
    bool TakesThe => _you != null && _you.FieldSuggestions.Exists(s => s.The && string.Equals(s.Text, You, StringComparison.OrdinalIgnoreCase));

    /// <summary>The line with every name token replaced.</summary>
    public string Fill(string line)
    {
        if (line.IndexOf('{') < 0) return line;
        var you = You;
        var formal = TitleCase(you);
        var the = TakesThe;
        // the user's word and everybody else's are the same: the others become "other lords", so a line still tells them apart
        var same = SameWord;
        var others = same ? "other " + Others : Others;
        var other = same ? "other " + Other : Other;
        return line
            .Replace("{the_You}", the ? "the " + formal : formal).Replace("{The_You}", the ? "The " + formal : formal)
            .Replace("{you}", you).Replace("{You}", Capital(you))
            .Replace("{plain_others}", Others).Replace("{plain_other}", Other)
            .Replace("{others}", others).Replace("{Others}", Capital(others))
            .Replace("{other}", other).Replace("{Other}", Capital(other));
    }

    /// <summary>What was typed, made safe to put into a line: one row, single spaces, no braces (they would read as tokens), not too long.</summary>
    public static string Tidy(string written, int max)
    {
        var b = new StringBuilder();
        foreach (var ch in written.Trim())
        {
            if (ch is '{' or '}' || char.IsControl(ch)) continue;
            if (char.IsWhiteSpace(ch)) { if (b.Length > 0 && b[^1] != ' ') b.Append(' '); continue; }
            b.Append(ch);
        }
        var s = b.ToString().Trim();
        if (s.Length > max) s = new StringInfo(s).SubstringByTextElements(0, Math.Min(max, new StringInfo(s).LengthInTextElements)).Trim();
        return s;
    }

    static string Capital(string s) => s.Length == 0 ? s : char.ToUpper(s[0], CultureInfo.CurrentCulture) + s[1..];

    /// <summary>A capital on each word, also after a hyphen ("hoard-keeper" is "Hoard-Keeper" on the scroll).</summary>
    static string TitleCase(string s)
    {
        var b = new StringBuilder(s.Length);
        var start = true;
        foreach (var ch in s)
        {
            b.Append(start ? char.ToUpper(ch, CultureInfo.CurrentCulture) : ch);
            start = ch is ' ' or '-';
        }
        return b.ToString();
    }
}
