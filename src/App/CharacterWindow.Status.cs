using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Behavior;
using Lily.Body;

namespace Lily.App;

// The Status page: how she is right now. Her energy, her mood, what her own cooking is doing for her and how much of it is
// left, and what she ate last. Only looked at while it is showing.
public partial class CharacterWindow
{
    ProgressBar _energyBar = null!;
    ColorRect _fullMark = null!;             // where the usual full bar ends, when there is room for more
    Label _energyIs = null!, _energyWords = null!, _sees = null!;
    readonly Dictionary<string, (ProgressBar Bar, Label Is)> _moods = new();
    VBoxContainer _buffRows = null!;
    HBoxContainer _meals = null!;
    Label _mealWords = null!;
    string _statusState = "?";

    /// <summary>What the page says, for the self-test: her energy, and a line per buff.</summary>
    public string EnergyText => _built && Her != null ? $"{_energyIs.Text} {_energyWords.Text}" : "";
    public List<string> BuffLines { get; } = new();
    public int MealsShown => _built && Her != null ? _meals.GetChildCount() : 0;
    public double EnergyShown => _energyBar.Value / _energyBar.MaxValue;

    VBoxContainer Card(Container page, string title, out Label right)
    {
        var card = new PanelContainer { MouseFilter = Control.MouseFilterEnum.Pass };
        card.AddThemeStyleboxOverride("panel", Box(Panel, Gold, 1, 10));
        page.AddChild(card);
        var lines = new VBoxContainer { MouseFilter = Control.MouseFilterEnum.Pass };
        lines.AddThemeConstantOverride("separation", U(5));
        card.AddChild(lines);
        var head = new HBoxContainer();
        lines.AddChild(head);
        var name = Text(title, 20, Ink);
        name.SizeFlagsHorizontal = Control.SizeFlags.ExpandFill;
        head.AddChild(name);
        head.AddChild(right = Text("", 20, Gold, HorizontalAlignment.Right));
        return lines;
    }

    ProgressBar Gauge(float height, Color colour)
    {
        var bar = new ProgressBar { ShowPercentage = false, CustomMinimumSize = new Vector2(0, U(height)), MaxValue = 1, Step = 0.001,
            SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, SizeFlagsVertical = Control.SizeFlags.ShrinkCenter, MouseFilter = Control.MouseFilterEnum.Ignore };
        bar.AddThemeStyleboxOverride("background", Box(Back, Back, 0, 0, 3));
        bar.AddThemeStyleboxOverride("fill", Box(colour, colour, 0, 0, 3));
        return bar;
    }

    Label Words(int size = 13)
    {
        var words = Text("", size, Faint);
        words.AutowrapMode = TextServer.AutowrapMode.WordSmart;
        return words;
    }

    void BuildStatus(VBoxContainer outer)
    {
        var scroll = new ScrollContainer { SizeFlagsVertical = Control.SizeFlags.ExpandFill, HorizontalScrollMode = ScrollContainer.ScrollMode.Disabled };
        outer.AddChild(scroll);
        var page = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
        page.AddThemeConstantOverride("separation", U(8));
        scroll.AddChild(page);

        var energy = Card(page, "Energy", out _energyIs);
        _energyBar = Gauge(18, Gold);
        energy.AddChild(_energyBar);
        _fullMark = new ColorRect { Color = Ink, MouseFilter = Control.MouseFilterEnum.Ignore };
        _energyBar.AddChild(_fullMark);
        energy.AddChild(_energyWords = Words());

        var mood = Card(page, "Mood", out _);
        foreach (var (id, name) in new[] { ("interest", "Watching you"), ("boredom", "Bored"), ("naughtiness", "Naughty") })
        {
            var row = new HBoxContainer();
            row.AddThemeConstantOverride("separation", U(10));
            mood.AddChild(row);
            var label = Text(name, 14, Ink);
            label.CustomMinimumSize = new Vector2(U(110), 0);
            row.AddChild(label);
            var bar = Gauge(8, Gold);
            row.AddChild(bar);
            var number = Text("", 14, Gold, HorizontalAlignment.Right);
            number.CustomMinimumSize = new Vector2(U(48), 0);
            row.AddChild(number);
            _moods[id] = (bar, number);
        }
        mood.AddChild(_sees = Words());

        var buffs = Card(page, "From her own cooking", out _);
        _buffRows = new VBoxContainer();
        _buffRows.AddThemeConstantOverride("separation", U(8));
        buffs.AddChild(_buffRows);

        var meals = Card(page, "Last meals", out _);
        _meals = new HBoxContainer();
        _meals.AddThemeConstantOverride("separation", U(8));
        meals.AddChild(_meals);
        meals.AddChild(_mealWords = Words());
    }

    static string EnergyWord(double energy) => energy switch
    {
        <= 0.1 => "worn out",
        < 0.4 => "tired",
        < 0.75 => "doing fine",
        <= 1 => "rested",
        _ => "bursting with energy",
    };

    /// <summary>Brings the Status page up to date.</summary>
    public void RefreshStatus()
    {
        if (!_built || Her == null || Page != StatusPage) return;
        var (energy, most, interest, boredom, naughty) = Her.MoodNow();
        _energyBar.MaxValue = most;
        _energyBar.Value = energy;
        _fullMark.Visible = most > 1;
        (_fullMark.AnchorLeft, _fullMark.AnchorRight, _fullMark.AnchorBottom) = ((float)(1 / most), (float)(1 / most), 1);
        (_fullMark.OffsetLeft, _fullMark.OffsetRight) = (0, Math.Max(1, U(2)));
        _energyIs.Text = $"{Math.Round(energy * 100)} %";
        _energyWords.Text = Her.MoodOn ? $"She is {EnergyWord(energy)}. The mark is a full bar; a nap or a good meal can take her up to {Math.Round(most * 100)} %." : "Her mood is switched off: nothing tires her.";
        foreach (var (id, value) in new[] { ("interest", interest), ("boredom", boredom), ("naughtiness", naughty) })
        {
            _moods[id].Bar.Value = value;
            _moods[id].Is.Text = $"{Math.Round(value * 100)} %";
        }
        _sees.Text = "As she sees it, you are " + Her.MoodContext switch
        {
            "game" => "playing a game.", "video" => "watching something.", "fullscreen" => "busy with something big.",
            "typing" => "typing.", "idle" => "away.", _ => "doing nothing special.",
        } + (Her.Restless ? " She has sat still for long enough." : "");

        var buffs = Her.Buffs.ToList();
        var lately = Her.Pantry.Lately;
        var state = string.Join(",", buffs.Select(b => $"{b.Buff.Id}{b.Uses}")) + "|" + string.Join(",", lately);
        if (state == _statusState) return;
        _statusState = state;

        foreach (var child in _buffRows.GetChildren()) { _buffRows.RemoveChild(child); child.QueueFree(); }
        BuffLines.Clear();
        foreach (var (buff, uses) in buffs)
        {
            var row = new VBoxContainer();
            row.AddThemeConstantOverride("separation", U(2));
            _buffRows.AddChild(row);
            var head = new HBoxContainer();
            row.AddChild(head);
            var name = Text(Capital(buff.Name), 16, Gold);
            name.SizeFlagsHorizontal = Control.SizeFlags.ExpandFill;
            head.AddChild(name);
            head.AddChild(Text(buff.Left(uses), 14, Ink, HorizontalAlignment.Right));
            var bar = Gauge(6, Gold);
            bar.Value = (double)uses / Her.FoodData.MostUses(buff);
            row.AddChild(bar);
            var does = Words();
            does.Text = Capital(buff.Does) + ".";
            row.AddChild(does);
            BuffLines.Add($"{name.Text}: {buff.Left(uses)}");
        }
        if (buffs.Count == 0)
        {
            var none = Words();
            none.Text = "Nothing right now. Every dish she cooks herself does something for her when she eats it.";
            _buffRows.AddChild(none);
        }

        foreach (var child in _meals.GetChildren()) { _meals.RemoveChild(child); child.QueueFree(); }
        foreach (var id in lately)
        {
            var picture = Picture(Brain.StashPicture(id, _have));
            picture.CustomMinimumSize = new Vector2(U(48), U(48));
            picture.MouseFilter = Control.MouseFilterEnum.Pass;
            picture.TooltipText = Her.FoodData.ById(id)?.Name ?? "";
            _meals.AddChild(picture);
        }
        _meals.Visible = lately.Count > 0;
        _mealWords.Text = lately.Count > 0 ? "The newest first. She likes a change, so she would rather have something else next." : "She has not eaten yet.";
    }

    static string Capital(string words) => words.Length == 0 ? "" : char.ToUpper(words[0]) + words[1..];
}
