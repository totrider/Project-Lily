using System.Collections.Generic;
using Godot;
using Lily.Behavior;
using Lily.Contract;

namespace Lily.App;

/// <summary>The settings sheet's tab 'Seasons': a tick for all special days, and one for each (Brain.Seasons.cs, assets/data/seasons.json).</summary>
public partial class SettingsWindow
{
    /// <summary>Whose special days these are (set by the app; null = no such tab).</summary>
    public Brain? Seasons { get; set; }
    public TickBox? AllSeasonsTick { get; private set; }
    /// <summary>The tick of each special day, by its id.</summary>
    public IReadOnlyDictionary<string, TickBox> SeasonTicks => _seasonTicks;

    readonly Dictionary<string, TickBox> _seasonTicks = new();
    readonly Dictionary<string, Control> _seasonRows = new();

    void BuildSeasons(Container list)
    {
        var words = _words.ContainsKey("seasons") ? _words["seasons"].AsGodotDictionary() : new Godot.Collections.Dictionary();
        Heading(list, Word(words, "heading", "Seasonal events"));
        (Control Row, TickBox Tick) Row(string name, string note, bool under)
        {
            var row = new HBoxContainer { MouseFilter = Control.MouseFilterEnum.Pass };
            row.AddThemeConstantOverride("separation", F(10));
            list.AddChild(row);
            if (under) row.AddChild(new Control { CustomMinimumSize = new Vector2(F(26), 0), MouseFilter = Control.MouseFilterEnum.Ignore });
            var tick = new TickBox(F(26)) { SizeFlagsVertical = Control.SizeFlags.ShrinkBegin };
            var cell = new CenterContainer { CustomMinimumSize = new Vector2(F(46), 0), MouseFilter = Control.MouseFilterEnum.Pass };
            cell.AddChild(tick);
            row.AddChild(cell);
            var names = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, MouseFilter = Control.MouseFilterEnum.Ignore };
            names.AddThemeConstantOverride("separation", -F(2));
            names.AddChild(Text(name, 19, true));
            names.AddChild(Text(note, 13, false, true, HorizontalAlignment.Left, true, 0.7f));
            row.AddChild(names);
            return (row, tick);
        }
        AllSeasonsTick = Row(Word(words, "all", "Celebrate the seasons"), Word(words, "all_note", ""), false).Tick;
        AllSeasonsTick.Toggled += on => { Seasons!.SetEventsOn(on); MarkSeasons(); };
        list.AddChild(new ColorRect { Color = new Color(TickBox.Ink, 0.25f), CustomMinimumSize = new Vector2(0, 1), MouseFilter = Control.MouseFilterEnum.Ignore });
        foreach (var day in Seasons!.Events)
        {
            var id = day.Id;
            var (row, tick) = Row(day.Name, day.Note, day.Under.Length > 0);
            tick.Toggled += on => { Seasons.SetEventOn(id, on); MarkSeasons(); };
            (_seasonRows[id], _seasonTicks[id]) = (row, tick);
        }
        list.AddChild(new Control { CustomMinimumSize = new Vector2(0, F(10)), MouseFilter = Control.MouseFilterEnum.Ignore });
    }

    /// <summary>Each keeps its own tick; one that is off because of the one above it is faint.</summary>
    void MarkSeasons()
    {
        if (Seasons == null || AllSeasonsTick == null) return;
        AllSeasonsTick.Set(Seasons.EventsOn);
        foreach (var (id, tick) in _seasonTicks)
        {
            tick.Set(Seasons.EventTicked(id));
            _seasonRows[id].Modulate = new Color(1, 1, 1, Seasons.EventOn(id) || !Seasons.EventTicked(id) && Seasons.EventsOn ? 1f : 0.45f);
        }
    }
}
