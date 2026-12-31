using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.App;

// The colours of a piece that can be dyed, under the things in the Wardrobe: a row for its main cloth and one for its trim. They
// show while the outfit being changed has such a piece on the tab showing; a click dyes it, in that outfit only.
public partial class CharacterWindow
{
    static readonly string[] DyeRows = { "Cloth", "Trim" };

    VBoxContainer _dyeBox = null!;
    readonly List<Dictionary<string, Button>> _dyeButtons = new();
    readonly List<HBoxContainer> _dyeRows = new();

    /// <summary>The colour buttons of each row (cloth, trim) by swatch, and whether they show (for the self-test).</summary>
    public IReadOnlyList<IReadOnlyDictionary<string, Button>> DyeButtons => _dyeButtons;
    /// <summary>How many rows show: a piece of one colour has no trim.</summary>
    public int DyeRowsShown => DyesShown ? _dyeRows.Count(r => r.Visible) : 0;
    public bool DyesShown => _built && _dyeBox.Visible;
    /// <summary>How wide the rows are, and how much room there is for them (for the self-test).</summary>
    public (float Need, float Room) DyeWidth => (_dyeBox.GetCombinedMinimumSize().X, _things.Size.X);
    public string PieceText => _built ? _pieceName.Text : "";

    void BuildDyes(VBoxContainer page)
    {
        _dyeBox = new VBoxContainer { Visible = false };
        _dyeBox.AddThemeConstantOverride("separation", U(4));
        page.AddChild(_dyeBox);
        for (var part = 0; part < DyeRows.Length; part++)
        {
            var row = new HBoxContainer();
            row.AddThemeConstantOverride("separation", U(2));
            _dyeBox.AddChild(row);
            var name = Text(DyeRows[part], 14, Ink);
            name.CustomMinimumSize = new Vector2(U(44), 0);
            row.AddChild(name);
            var buttons = new Dictionary<string, Button>();
            foreach (var swatch in Dyes.Names)
            {
                var button = new Button { CustomMinimumSize = new Vector2(U(21), U(24)) };
                var (which, colour) = (part, swatch);
                button.Pressed += () => Change(() =>
                {
                    if (Dyeable() is { } piece) Her!.SetDye(Editing, piece, which, colour);
                });
                row.AddChild(button);
                buttons[swatch] = button;
            }
            _dyeButtons.Add(buttons);
            _dyeRows.Add(row);
        }
    }

    /// <summary>The piece of the outfit on this tab that can be dyed, as its list has it, or her own thing there (null: none, or something is tried on over it).</summary>
    string? Dyeable()
    {
        if (CosmeticPart || _trying.Any(InPart)) return null;
        var piece = Her!.OutfitItems(Editing).FirstOrDefault(i => Clothes.Find(i)?.Slots.Contains(Part) == true) ?? Clothes.Always.GetValueOrDefault(Part);
        return piece != null && Clothes.Find(piece)!.CanDye ? piece : null;
    }

    void FillDyes()
    {
        var piece = Dyeable();
        _dyeBox.Visible = piece != null;
        if (piece == null) return;
        var now = Clothes.Find(piece)!.Dye!;
        var made = Clothes.Find(Clothes.BaseId(piece))!.Dye!;
        for (var part = 0; part < _dyeRows.Count; part++) _dyeRows[part].Visible = part < now.Length;
        for (var part = 0; part < now.Length; part++)
            foreach (var (swatch, button) in _dyeButtons[part])
            {
                var tones = Dyes.Tones(swatch);
                var picked = now[part] == swatch;
                Plain(button, Box(tones[1], picked ? Ink : tones[3], picked ? 3 : 1, 0, 3), Box(tones[0], picked ? Ink : Gold, picked ? 3 : 2, 0, 3));
                foreach (var old in button.GetChildren()) { button.RemoveChild(old); old.QueueFree(); }
                if (picked)
                {
                    // a dot as well: a pale edge hardly shows on a pale colour
                    var dot = new ColorRect { Color = tones[1].Luminance > 0.4f ? tones[3] : tones[0], MouseFilter = Control.MouseFilterEnum.Ignore };
                    dot.SetAnchorsPreset(Control.LayoutPreset.Center);
                    var half = U(3);
                    (dot.OffsetLeft, dot.OffsetTop, dot.OffsetRight, dot.OffsetBottom) = (-half, -half, half, half);
                    button.AddChild(dot);
                }
                button.TooltipText = $"{DyeRows[part].ToLowerInvariant()}: {swatch}{(made[part] == swatch ? " (as it was made)" : "")}";
            }
        _pieceName.Text += $"   ({string.Join(" and ", now)})";
    }
}
