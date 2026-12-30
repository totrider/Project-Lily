using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.App;

// Undo in the Wardrobe: every change of an outfit, and of what is only tried on, can be taken back, the last one first, also on
// another outfit than the one showing. Kept until the game is closed.
public partial class CharacterWindow
{
    const int MostUndo = 100;

    /// <summary>How an outfit was before a change; Items null = as it was made (or empty, one of her own).</summary>
    sealed record Before(string Outfit, string Part, IReadOnlyList<string>? Items, string[] Tried, string Cosmetic);

    readonly List<Before> _undo = new();

    public Button UndoButton { get; private set; } = null!;
    /// <summary>How many changes can be taken back.</summary>
    public int UndoSteps => _undo.Count;

    Before Now() => new(Editing, Part, Her!.OutfitRecord(Editing)?.ToArray(), _trying.ToArray(), Cosmetic);

    static bool Same(IReadOnlyList<string>? a, IReadOnlyList<string>? b) => a == null || b == null ? a == b : a.SequenceEqual(b);

    /// <summary>Does something to the outfit being changed or to what is tried on, so that it can be undone.</summary>
    void Change(Action change)
    {
        var before = Now();
        change();
        var after = Now();
        if (!Same(before.Items, after.Items) || !before.Tried.SequenceEqual(after.Tried))
        {
            _undo.Add(before);
            if (_undo.Count > MostUndo) _undo.RemoveAt(0);
        }
        FillWardrobe();
    }

    /// <summary>Takes the last change back and shows where it was.</summary>
    public void Undo()
    {
        if (!_built || Page != WardrobePage || _undo.Count == 0) return;
        var before = _undo[^1];
        _undo.RemoveAt(_undo.Count - 1);
        Editing = before.Outfit;
        Part = before.Part;
        _lastPart[Section] = Part;
        _trying.Clear();
        _trying.AddRange(before.Tried);
        Cosmetic = before.Cosmetic;
        _cosRefusal = "";
        Her!.RestoreOutfit(before.Outfit, before.Items);
        FillWardrobe();
    }

    void ShowUndo()
    {
        UndoButton.Disabled = _undo.Count == 0;
        UndoButton.TooltipText = _undo.Count == 0 ? "nothing to undo" : $"take back the last change ({OutfitTitle(_undo[^1].Outfit)}), or press Ctrl+Z";
    }
}
