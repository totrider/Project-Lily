using System;
using System.Collections.Generic;
using Godot;

namespace Lily.App;

// The pages of the window, and the Skills page: each skill's level and how far to the next.
public partial class CharacterWindow
{
    public const string InventoryPage = "inventory", SkillsPage = "skills", WardrobePage = "wardrobe", CosmeticsPage = "cosmetics";

    /// <summary>The page showing.</summary>
    public string Page { get; private set; } = InventoryPage;
    public Dictionary<string, Button> PageButtons { get; } = new();
    readonly Dictionary<string, Control> _pages = new();

    /// <summary>Each skill's line: its level, the bar to the next, and the words under them (for the self-test).</summary>
    public Dictionary<string, (Label Level, ProgressBar Bar, Label Words)> SkillRows { get; } = new();

    /// <summary>The strip of page buttons and the three pages under it; returns the inventory's page to fill.</summary>
    VBoxContainer BuildPages(VBoxContainer window)
    {
        var strip = new HBoxContainer();
        strip.AddThemeConstantOverride("separation", U(4));
        window.AddChild(strip);
        VBoxContainer NewPage(string id, string name)
        {
            var button = new Button { Text = name, CustomMinimumSize = new Vector2(0, U(36)), SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
            button.AddThemeFontSizeOverride("font_size", U(17));
            button.Pressed += () => ShowPage(id);
            strip.AddChild(button);
            PageButtons[id] = button;
            var page = new VBoxContainer { SizeFlagsVertical = Control.SizeFlags.ExpandFill, Visible = false };
            page.AddThemeConstantOverride("separation", U(8));
            window.AddChild(page);
            _pages[id] = page;
            return page;
        }
        var inventory = NewPage(InventoryPage, "Inventory");
        var skills = NewPage(SkillsPage, "Skills");
        var wardrobe = NewPage(WardrobePage, "Wardrobe");
        var cosmetics = NewPage(CosmeticsPage, "Cosmetics");
        if (Her != null) BuildSkills(skills);
        if (Her?.Wardrobe != null && Wearer != null) BuildWardrobe(wardrobe);
        if (Her != null) BuildCosmetics(cosmetics);
        PageButtons[SkillsPage].Visible = Her != null;
        PageButtons[CosmeticsPage].Visible = Her != null && _finds.Cosmetics.Count > 0;
        PageButtons[WardrobePage].Visible = Her?.Wardrobe != null && Wearer != null;
        return inventory;
    }

    /// <summary>Shows a page. One the window does not have leaves things as they are.</summary>
    public void ShowPage(string id)
    {
        if (!_built || !_pages.ContainsKey(id) || !PageButtons[id].Visible && Visible) return;
        Page = id;
        foreach (var (key, page) in _pages)
        {
            page.Visible = key == id;
            Plain(PageButtons[key], Box(key == id ? Slot : Panel, key == id ? Gold : Panel, 2, 4), Box(Slot, Gold, 2, 4));
        }
        if (id == SkillsPage) RefreshSkills();
        if (id == WardrobePage) FillWardrobe();
        if (id == CosmeticsPage) FillCosmetics();
    }

    void BuildSkills(VBoxContainer page)
    {
        foreach (var skill in Her!.Skills.All)
        {
            var card = new PanelContainer();
            card.AddThemeStyleboxOverride("panel", Box(Panel, Gold, 1, 10));
            page.AddChild(card);
            var lines = new VBoxContainer();
            lines.AddThemeConstantOverride("separation", U(4));
            card.AddChild(lines);
            var head = new HBoxContainer();
            lines.AddChild(head);
            var name = Text(skill.Name, 20, Ink);
            name.SizeFlagsHorizontal = Control.SizeFlags.ExpandFill;
            head.AddChild(name);
            var level = Text("", 20, Gold, HorizontalAlignment.Right);
            head.AddChild(level);
            var bar = new ProgressBar { ShowPercentage = false, CustomMinimumSize = new Vector2(0, U(8)), MaxValue = 1, Step = 0.001 };
            bar.AddThemeStyleboxOverride("background", Box(Back, Back, 0, 0, 3));
            bar.AddThemeStyleboxOverride("fill", Box(Gold, Gold, 0, 0, 3));
            lines.AddChild(bar);
            var words = Text("", 13, Faint);
            words.AutowrapMode = TextServer.AutowrapMode.WordSmart;
            lines.AddChild(words);
            SkillRows[skill.Id] = (level, bar, words);
        }
    }

    /// <summary>Brings the Skills page up to date.</summary>
    public void RefreshSkills()
    {
        if (!_built || Her == null || Page != SkillsPage) return;
        foreach (var skill in Her.Skills.All)
        {
            var (label, bar, words) = SkillRows[skill.Id];
            var level = Her.SkillLevel(skill.Id);
            var xp = Her.SkillXp(skill.Id);
            var from = _finds.XpFor(level);
            var top = level >= _finds.MaxLevel;
            label.Text = $"level {level}";
            bar.Value = top ? 1 : Math.Clamp((xp - from) / Math.Max(1, _finds.XpFor(level + 1) - from), 0, 1);
            words.Text = $"{skill.How}   ·   " + (top ? "the highest level" : $"{Math.Ceiling(_finds.XpFor(level + 1) - xp):N0} experience to level {level + 1}");
        }
    }
}
