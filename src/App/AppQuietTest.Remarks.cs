using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Chat;
using Lily.Contract;
using Lily.Platform;

namespace Lily.App;

public partial class AppQuietTest
{
    // what she says about a window: the name she picks out of a title, the lines for its kind, and the ones the model writes
    async Task TestRemarks()
    {
        var remarks = Remarks.Load();
        (string Title, string Program, string Name)[] titles =
        {
            ("Budget.xlsx - Excel", "EXCEL", "Budget.xlsx"),
            ("Ten hours of rain - YouTube - Google Chrome", "chrome", "Ten hours of rain"),
            ("main.cs - MyProject - Visual Studio Code", "Code", "main.cs"),
            ("\u2733 Fix the window remarks", "WindowsTerminal", "Fix the window remarks"),
            ("(3) #general | Kobolds - Discord", "Discord", "#general - Kobolds"),
            ("Claude", "claude", ""),
            ("A rather long title about how kobolds keep their hoards tidy through the winter months", "chrome", "A rather long title about how kobolds keep their hoards tidy through the winter months"),
        };
        foreach (var (title, program, name) in titles)
        {
            var got = remarks.Name(new WindowInfo(title, program)).Name;
            Check(got == name, $"remarks: \"{title}\" is about \"{name}\" ({got})");
        }
        string Kind(string title, string program) => remarks.ForWindow(new WindowInfo(title, program))?.Kind ?? "";
        Check(Kind("Ten hours of rain - YouTube - Google Chrome", "chrome") == "video" && Kind("How to use Excel - Google Chrome", "chrome") == "browser"
            && Kind("Budget.xlsx - Excel", "EXCEL") == "sheet" && Kind("Claude", "claude") == "ai" && Kind("Something", "unknownprogram") == "",
            "remarks: the kind of window goes by the program and site first");

        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => Screen);
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://remarks_selftest_contract.json");
        state.Signed = true;
        state.Ticks["windows"] = true;
        var model = new ChatBrainFake { Reply = "*tilts head* \"ooh, your boxes again.\"" };
        var config = ChatConfig.Load();
        var on = true;
        var writer = new RemarkWriter(model, config, () => on);
        var brain = new Brain(_desk, _body, bubble, () => state, remarks) { RemarkCooldown = 0, RemarkChance = 1, UrgeScale = 0, Writer = writer };
        AddChild(brain);
        var window = _desk.Open(new DesktopRect(200, 400, 600, 400));
        async Task Show(string title, string program)
        {
            bubble.Fade();
            await WaitUntil(() => !bubble.Visible, 3);
            _desk.SetInfo(window, title, program);
            _desk.Focus(window);
        }

        await Show("Budget.xlsx - Excel", "EXCEL");
        Check(bubble.Text == "ooh, your boxes again.", $"remarks: the model writes it, without stage marks and quotes ({bubble.Text})");
        var asked = model.LastMessages;
        Check(asked[^1].Text.Contains("Budget.xlsx") && asked[^1].Text.Contains("a spreadsheet") && !asked[0].Text.Contains('{'),
            "remarks: it is told the name, the kind and her mood");

        Check(RemarkWriter.Clean("*wags* you are *doomed*.") == "you are doomed.", $"remarks: an action goes, a stressed word stays ({RemarkWriter.Clean("*wags* you are *doomed*.")})");

        model.Problem = ChatProblem.NoAnswer;
        await Delay(0.05);
        await Show("Budget.xlsx - Excel", "EXCEL");
        var sheet = remarks.ForWindow(new WindowInfo("Budget.xlsx - Excel", "EXCEL"))!.Say.Select(l => l.Replace("{title}", "Budget.xlsx")).ToArray();
        Check(sheet.Contains(bubble.Text), $"remarks: no answer: a line for that kind of window ({bubble.Text})");
        model.Problem = ChatProblem.None;

        on = false;
        var before = model.Asked;
        var longName = string.Join(" ", Enumerable.Repeat("kobolds and their hoards", 20));
        await Show(longName + " - Google Chrome", "chrome");
        Check(model.Asked == before && bubble.Showing && !bubble.Text.Contains("hoards"), $"remarks: too long to quote whole: a line without it, nothing cut ({bubble.Text})");
        on = true;

        model.Hold = new TaskCompletionSource();
        await Show("Budget.xlsx - Excel", "EXCEL");
        Check(brain.Composing && !bubble.Showing, "remarks: she is quiet while the line is being written");
        brain.ChatOpened(System.Array.Empty<string>());
        model.Hold.SetResult();
        await Delay(0.2);
        Check(!brain.Composing && !bubble.Showing, "remarks: the note opening drops it");
        model.Hold = null;

        _desk.Fullscreen.Add(window.Value);
        before = model.Asked;
        await Show("A game of sorts", "somegame");
        Check(model.Asked == before && bubble.Showing, "remarks: the model is left alone under a full-screen program");
        _desk.Fullscreen.Remove(window.Value);

        _desk.Close(window);
        bubble.QueueFree();
        brain.QueueFree();
        await Delay(0.2);
    }
}
