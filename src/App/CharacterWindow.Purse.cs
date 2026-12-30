using Godot;
using Lily.Behavior;

namespace Lily.App;

public partial class CharacterWindow
{
    readonly Label[] _purse = new Label[3];
    readonly Control[] _purseParts = new Control[3];

    /// <summary>Her Drack, in the top bar: her bag (as in the shop), then a number and its coin for gold, silver and copper.</summary>
    Control BuildPurse()
    {
        var row = new HBoxContainer { MouseFilter = Control.MouseFilterEnum.Ignore, TooltipText = "Drack" };
        row.AddThemeConstantOverride("separation", U(8));
        // the bag at the most whole pixels that fit the bar (give or take a hair), so it stays in proportion to the coins
        var picture = GD.Load<Texture2D>("res://assets/ui/purse.png");
        var size = picture.GetSize() * Mathf.Max(1, Mathf.FloorToInt(U(34) / picture.GetSize().Y));
        var place = new Control { CustomMinimumSize = new Vector2(size.X, U(30)), SizeFlagsVertical = Control.SizeFlags.ShrinkCenter, MouseFilter = Control.MouseFilterEnum.Ignore };
        PurseBag = Picture(picture);
        PurseBag.Size = size;
        PurseBag.Position = new Vector2(0, Mathf.Round((U(30) - size.Y) / 2));
        place.AddChild(PurseBag);
        row.AddChild(place);
        var metals = new[] { "gold", "silver", "copper" };
        for (var i = 0; i < 3; i++)
        {
            var part = new HBoxContainer { MouseFilter = Control.MouseFilterEnum.Ignore };
            part.AddThemeConstantOverride("separation", U(3));
            _purse[i] = Text("", 16, Ink);
            part.AddChild(_purse[i]);
            part.AddChild(new TextureRect
            {
                Texture = GD.Load<Texture2D>($"res://assets/ui/drackpop_{metals[i]}_0.png"),
                CustomMinimumSize = new Vector2(U(18), U(18)), ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
                StretchMode = TextureRect.StretchModeEnum.KeepAspectCentered, TextureFilter = CanvasItem.TextureFilterEnum.Nearest,
                SizeFlagsVertical = Control.SizeFlags.ShrinkCenter, MouseFilter = Control.MouseFilterEnum.Ignore,
            });
            row.AddChild(part);
            _purseParts[i] = part;
        }
        ShowPurse();
        return row;
    }

    /// <summary>For the self-test: her bag beside her money.</summary>
    public TextureRect? PurseBag { get; private set; }
    /// <summary>What the purse line reads, for the self-test.</summary>
    public string PurseShown { get; private set; } = "";

    void ShowPurse()
    {
        if (Her == null || _purse[0] == null) return;
        var (g, s, c) = Drack.Split(Her.Drack.Purse);
        var amounts = new[] { g, s, c };
        for (var i = 0; i < 3; i++)
        {
            _purse[i].Text = amounts[i].ToString();
            _purseParts[i].Visible = amounts[i] > 0 || i == 2;
        }
        PurseShown = Drack.Words(Her.Drack.Purse);
    }
}
