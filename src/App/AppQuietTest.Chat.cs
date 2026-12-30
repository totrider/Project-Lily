using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Chat;

namespace Lily.App;

// Talking with her: the conversation logic, with a pretend brain and a pretend helper. No program is started and nothing
// touches the network; the real helper is only asked about a folder that does not exist.
public partial class AppQuietTest
{
    async Task TestChat()
    {
        // who she is: data
        var persona = Persona.Load();
        var evening = new DateTime(2026, 12, 5, 20, 0, 0);        // a Saturday
        var system = persona.System("cheeky", "boss", evening);
        Check(system.Contains("Lily") && system.Contains("playful") && system.Contains("Saturday evening") && system.Contains("\"boss\""),
            "chat: what the model is told names her, her mood, the time of day and what she calls the user");
        Check(system.Contains("Q: ") && system.Contains("A: ") && system.Contains("helpful") && system.Contains("what was just said"),
            "chat: she is told to be helpful, to read a short question as a follow-up, and is shown example conversations");
        Check(new[] { Persona.Unsigned, "angelic", "cheeky", "gremlin" }.All(m => persona.Moods.Contains(m)) && persona.System("gremlin", "boss", evening) != system,
            "chat: every mischief choice (and no signed contract) has a mood of its own");
        Check(!system.Contains("Notepad") && persona.System("cheeky", "boss", evening, new[] { "The window in front is called Notepad." }).Contains("Notepad"),
            "chat: she is told about the moment only what the caller hands over");
        Check(Persona.DayPart(new DateTime(2026, 1, 1, 3, 0, 0)) == "night" && Persona.DayPart(new DateTime(2026, 1, 1, 9, 0, 0)) == "morning"
            && Persona.DayPart(new DateTime(2026, 1, 1, 14, 0, 0)) == "afternoon", "chat: the hours are told as night, morning, afternoon, evening");
        foreach (var kind in new[] { ChatProblem.NotSetUp, ChatProblem.ProgramMissing, ChatProblem.ProgramBlocked, ChatProblem.ModelMissing, ChatProblem.DiedOnStart, ChatProblem.StartTimeout, ChatProblem.NoAnswer })
        {
            var (say, hint) = persona.Problem(kind, "X:/there");
            Check(say.Length > 0 && hint.Length > 0 && !hint.Contains("{path}"), $"chat: the problem '{kind}' has a line of hers and a plain hint");
        }

        var config = ChatConfig.Load();
        Check(config.MaxTokens > 0 && config.HistoryTurns > 0 && config.ReadyText.Length > 0 && config.IdleMinutes > 0, "chat: the technical settings load from data");

        // a question and its answer
        var brain = new ChatBrainFake { Reply = "I am fine. you are late." };
        var faces = new List<string>();
        var written = new List<string>();
        var asked = new List<string>();
        ChatTurn? last = null;
        var director = new ChatDirector(brain, persona) { Mood = () => "cheeky", You = () => "boss", Now = () => evening, Face = faces.Add, HistoryTurns = 2 };
        director.Asked += asked.Add;
        director.Writing += written.Add;
        director.Answered += t => last = t;

        var turn = await director.Ask("  how are you?  ");
        Check(turn is { Ok: true, Answer: "I am fine. you are late.", Question: "how are you?" } && last == turn && asked.SequenceEqual(new[] { "how are you?" }),
            "chat: a question gets her answer");
        Check(written.Count >= 2 && written[0].StartsWith("I") && written[^1].Trim() == "I am fine. you are late.", $"chat: the answer arrives while it is written ({written.Count} pieces)");
        Check(faces.SequenceEqual(new[] { "chat_thinking", "chat_answer" }), $"chat: a thinking face, then an answering one ({string.Join(", ", faces)})");
        Check(brain.LastMessages.Count == 2 && brain.LastMessages[0].Role == "system" && brain.LastMessages[1] == new ChatMessage("user", "how are you?"),
            "chat: the model is given who she is, then the question");
        Check(director.History.Count == 2 && !director.Busy, "chat: the exchange is remembered");

        // the conversation so far goes along, up to a limit
        brain.Reply = "red.";
        await director.Ask("favourite colour?");
        Check(brain.LastMessages.Count == 4 && brain.LastMessages[1].Text == "how are you?" && brain.LastMessages[2] == new ChatMessage("assistant", "I am fine. you are late."),
            "chat: the next question carries the conversation so far");
        await director.Ask("and food?");
        Check(director.History.Count == 4 && director.History[0].Text == "favourite colour?", "chat: only the last few exchanges are kept in mind");

        // empty questions, and one at a time
        Check(await director.Ask("   ") == null && brain.Asked == 3, "chat: an empty question asks nothing");
        brain.Hold = new TaskCompletionSource();
        var slow = director.Ask("think hard");
        Check(director.Busy && await director.Ask("and another") == null && brain.Asked == 4, "chat: while she is answering, a second question is not taken");
        brain.Hold.SetResult();
        Check((await slow) is { Ok: true } && !director.Busy, "chat: the held answer arrives");

        // closing the window in the middle
        var before = director.History.Count;
        last = null;
        brain.Hold = new TaskCompletionSource();
        var dropped = director.Ask("never mind");
        director.Cancel();
        Check(!director.Busy, "chat: cancelling frees her at once");
        brain.Hold.SetResult();
        Check(await dropped == null && last == null && director.History.Count == before, "chat: a cancelled question leaves no answer and no memory");
        brain.Hold = null;

        // trouble: she says so in her own words, the user gets a plain hint
        faces.Clear();
        brain.Problem = ChatProblem.ProgramMissing;
        brain.Detail = "X:/chat/vulkan/llama-server.exe";
        var trouble = await director.Ask("hello?");
        Check(trouble is { Ok: false, Problem: ChatProblem.ProgramMissing } && trouble.Answer.Length > 0 && trouble.Hint.Contains("X:/chat/vulkan/llama-server.exe") && trouble.Hint.Contains("antivirus"),
            "chat: a missing helper program is explained (her line, and a hint that names the file and the antivirus)");
        Check(faces.SequenceEqual(new[] { "chat_thinking", "chat_problem" }) && director.History.Count == before, "chat: a problem gets its own face and is not remembered as conversation");
        brain.Problem = ChatProblem.None;

        director.Forget();
        Check(director.History.Count == 0, "chat: she can forget the conversation");

        // tidying an answer
        Check(ChatDirector.Tidy("\"hello there.\"") == "hello there." && ChatDirector.Tidy("one.\n\n two.") == "one.\ntwo."
            && ChatDirector.Tidy("I like boxes. They are very good and I thi", cutShort: true) == "I like boxes." && ChatDirector.Tidy("hmm, ok") == "hmm, ok"
            && ChatDirector.Tidy("hmm, ok", cutShort: true) == "hmm, ok"
            && ChatDirector.Tidy("paris is the capital. would you like to hear more?") == "paris is the capital."
            && ChatDirector.Tidy("do you want tea?") == "do you want tea?" && ChatDirector.Tidy("it is red. why do you ask?") == "it is red. why do you ask?"
            && ChatDirector.Tidy("you are right. i am so, so sorry. it is jupiter.") == "you are right. it is jupiter." && ChatDirector.Tidy("oh no. i am so sorry! it is red.") == "oh no. it is red."
            && ChatDirector.Tidy("i am so sorry.") == "i am so sorry." && ChatDirector.Tidy("sorry, let me try again. it is a box.") == "sorry, let me try again. it is a box."
            && ChatDirector.Tidy("a kobold hug! \U0001F60A") == "a kobold hug!"
            && ChatDirector.Tidy("like *this*:\n```python\nfor i in range(5):\n```\n`done`.") == "like this:\nfor i in range(5):\ndone.",
            "chat: an answer is tidied (no wrapping quotes, no blank lines, no half sentence when the model ran out of room)");
        brain.Reply = "boxes are good. and another thing I wanted to";
        brain.CutShort = true;
        Check((await director.Ask("boxes?")) is { Answer: "boxes are good." }, "chat: an answer that ran out of room ends on its last whole sentence");
        brain.CutShort = false;
        director.Forget();

        // the faces of the chat moments exist in the art
        var moments = Lily.Behavior.FaceMoments.Load();
        var known = _sprite.FaceNames.Append("normal").ToHashSet();
        var unknown = new[] { "chat_thinking", "chat_answer", "chat_problem" }.SelectMany(m => new[] { "angelic", "cheeky", "gremlin" }.SelectMany(l => moments.FacesFor(m, l))).Where(f => !known.Contains(f)).Distinct().ToList();
        Check(moments.FacesFor("chat_thinking", "cheeky").Length > 0 && unknown.Count == 0, $"chat: the chat moments have faces that exist ({string.Join(", ", unknown)})");

        // reading the answer stream
        Check(ChatBrainOpenAi.ReadLine("data: {\"choices\":[{\"delta\":{\"content\":\"hi \"}}]}") is { Piece: "hi ", Done: false, Error: "", CutShort: false },
            "chat: a piece of the answer stream is read");
        Check(ChatBrainOpenAi.ReadLine("data: {\"choices\":[{\"delta\":{\"role\":\"assistant\",\"content\":null}}]}") is { Piece: "", Done: false },
            "chat: a stream line without text is nothing to say");
        Check(ChatBrainOpenAi.ReadLine("data: [DONE]") is { Done: true } && ChatBrainOpenAi.ReadLine("") == null && ChatBrainOpenAi.ReadLine(": keep-alive") == null
            && ChatBrainOpenAi.ReadLine("data: {broken") == null, "chat: the end of the stream is seen; blank lines, comments and rubbish are skipped");
        Check(ChatBrainOpenAi.ReadLine("data: {\"error\":{\"message\":\"no room\"}}") is { Error: "no room" }, "chat: an error in the stream is reported");
        Check(ChatBrainOpenAi.ReadLine("data: {\"choices\":[{\"delta\":{},\"finish_reason\":\"length\"}]}") is { CutShort: true }
            && ChatBrainOpenAi.ReadLine("data: {\"choices\":[{\"delta\":{},\"finish_reason\":\"stop\"}]}") is { CutShort: false }, "chat: the stream says when the model ran out of room");

        // the client and the helper together (pretend helper: nothing is started)
        var helper = new ModelHelperFake { Endpoint = new ChatEndpoint("", Problem: ChatProblem.ModelMissing, Detail: "X:/chat/models") };
        var answer = await new ChatBrainOpenAi(helper).AskAsync(new[] { new ChatMessage("user", "hi") }, null, default);
        Check(answer is { Ok: false, Problem: ChatProblem.ModelMissing, Detail: "X:/chat/models" } && helper.Uses == 1 && helper.Starts == 0,
            "chat: when the helper cannot start, the question ends with its reason and nothing is sent");

        // the real helper, pointed at a folder that is not there: it says so and starts nothing
        var nowhere = new ChatSettings { Folder = ProjectSettings.GlobalizePath("user://chat_selftest_missing"), Use = ChatSettings.Graphics };
        using var real = new ModelHelper(nowhere, config);
        var endpoint = await real.EnsureAsync();
        Check(!endpoint.Ok && endpoint.Problem == ChatProblem.NotSetUp && endpoint.Detail == nowhere.Folder && !real.Running && real.Status.Contains("not running"),
            "chat: with nothing installed the helper says so and starts nothing");

        // the user's settings
        const string file = "user://chat_selftest.cfg";
        DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(file));
        var fresh = ChatSettings.Load(file);
        Check(fresh.Use == ChatSettings.Graphics && fresh.Folder.Replace('\\', '/').EndsWith("/chat") && fresh.Model.Length == 0, "chat: fresh settings: graphics card, the folder in her user data");
        fresh.Folder = "X:/models here"; fresh.Use = ChatSettings.Processor; fresh.IdleMinutes = 2;
        fresh.Save(file);
        var again = ChatSettings.Load(file);
        Check(again.Folder == "X:/models here" && again.Use == ChatSettings.Processor && Math.Abs(again.IdleMinutes - 2) < 1e-6, "chat: the settings are remembered");
        DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(file));

        await TestLilyMenu();
        await TestChatWindow(persona, config);
    }

    // the menu a right-click on her opens
    async Task TestLilyMenu()
    {
        if (_tray.Hidden) _tray.SetHidden(false);
        _body.StartOnGround();
        await WaitUntil(() => _body.State == Lily.Body.BodyController.BodyState.Ground, 4);
        int talks = 0, characters = 0;
        string? why = null;
        var menu = new LilyMenu(_desk, _body);
        menu.Add("Talk to Lily", () => talks++, () => why);
        menu.Add("Character...", () => characters++);
        AddChild(menu);
        void RightClick() => _sprite.EmitSignal(Control.SignalName.GuiInput, new InputEventMouseButton { ButtonIndex = MouseButton.Right, Pressed = true });
        async Task Open() { await Delay(1.2); RightClick(); await Delay(0.05); }     // (longer than the moment after closing in which a click only closes)

        await Open();
        Check(menu.Menu.Visible && menu.Menu.ItemCount == 2 && talks == 0, "her menu: a right-click opens it with its two entries, and nothing is chosen yet");
        Check(_body.HeldStill && !_body.CanAct && !_body.Listening && _desk.EscapeWatch, "her menu: while it is open she starts nothing, but is not being talked to");
        menu.Menu.EmitSignal(PopupMenu.SignalName.IdPressed, 0);
        menu.Menu.EmitSignal(PopupMenu.SignalName.IdPressed, 1);
        Check(talks == 1 && characters == 1, "her menu: each entry does its own thing");
        RightClick();
        Check(!menu.Menu.Visible && !_body.HeldStill && _body.CanAct && !_desk.EscapeWatch, "her menu: a second right-click closes it, and she is free again");
        RightClick();
        Check(!menu.Menu.Visible, "her menu: the click that closed it does not open it again");

        await Open();
        _desk.PressEscape();
        Check(!menu.Menu.Visible, "her menu: Escape closes it");
        await Open();
        _body.BeginCarry();
        Check(!menu.Menu.Visible && !_body.HeldStill, "her menu: picking her up closes it");
        _body.EndCarry();
        await WaitUntil(() => _body.CanAct && _win.Position.Y == GroundY, 8);

        why = "not yet";
        await Open();
        Check(menu.Menu.IsItemDisabled(0) && menu.Menu.GetItemText(0).Contains("not yet") && !menu.Menu.IsItemDisabled(1), "her menu: an entry that cannot be used now is greyed and says why");
        menu.Menu.EmitSignal(PopupMenu.SignalName.IdPressed, 0);
        Check(talks == 1, "her menu: and it does nothing");
        menu.Close();

        // a stroll is broken off, and goes on being possible afterwards
        var (wandered, pause) = (_body.WanderEnabled, _body.WanderPause);
        _body.WanderPause = (0.05, 0.1);
        _body.StayNear(Screen.GetCenter().X, 500);
        _body.SetWandering(true);
        var x = _win.Position.X;
        await WaitUntil(() => Math.Abs(_win.Position.X - x) > 8, 20);
        await Open();
        x = _win.Position.X;
        await Delay(1.5);
        Check(menu.Menu.Visible && _win.Position.X == x, $"her menu: she stands still while it is open ({x} to {_win.Position.X})");
        menu.Close();
        await WaitUntil(() => _win.Position.X != x, 30);
        Check(_win.Position.X != x, "her menu: closed, she strolls again");
        _body.RoamFreely();
        _body.SetWandering(wandered);
        _body.WanderPause = pause;

        // a nap goes on
        _body.StartOnGround();
        var lying = false;
        await WaitUntil(() => lying = _body.Nap(60), 8);                      // (the stroll may still be ending)
        if (lying)
        {
            await WaitUntil(() => _body.NapAsleep, 5);
            await Open();
            menu.Menu.EmitSignal(PopupMenu.SignalName.IdPressed, 1);
            menu.Close();
            Check(_body.NapAsleep, "her menu: opening it does not wake her");
        }
        else Check(false, "her menu: she lies down for the test");
        _body.StartOnGround();

        var screen = new Rect2I(1920, 0, 1920, 1040);
        Check(PopupPlace.For(new Vector2I(3830, 10), new Vector2I(180, 60), screen) == new Vector2I(3660, 0) && PopupPlace.For(new Vector2I(2000, 900), new Vector2I(180, 60), screen) == new Vector2I(2000, 840),
            "her menu: it opens above the pointer and stays inside that screen");
        menu.QueueFree();
    }

    // the note, the right-click that asks for it, and her standing still while it is open
    async Task TestChatWindow(Persona persona, ChatConfig config)
    {
        if (_tray.Hidden) _tray.SetHidden(false);
        _body.StartOnGround();
        await WaitUntil(() => _body.State == Lily.Body.BodyController.BodyState.Ground, 4);

        // a right-click on her asks for her menu; not while she is held
        var asked = 0;
        void OnAsked(Vector2I at) => asked++;
        _body.AskedForMenu += OnAsked;
        void RightClick() => _sprite.EmitSignal(Control.SignalName.GuiInput, new InputEventMouseButton { ButtonIndex = MouseButton.Right, Pressed = true });
        RightClick();
        Check(asked == 1, "chat: a right-click on her asks for her menu");
        _sprite.EmitSignal(Control.SignalName.GuiInput, new InputEventMouseButton { ButtonIndex = MouseButton.Right, Pressed = false });
        Check(asked == 1 && _body.State == Lily.Body.BodyController.BodyState.Ground, "chat: letting the right button go does nothing, and she is not picked up");
        MovePointer(_win.Position + _win.Size / 2);
        Button(true);
        var held = _body.State == Lily.Body.BodyController.BodyState.Carried;
        RightClick();
        Check(held && asked == 1, "chat: while she is held, a right-click asks for nothing");
        Button(false);
        await WaitUntil(() => _body.State == Lily.Body.BodyController.BodyState.Ground, 6);
        await Delay(0.3);
        Check(_body.DebugMenu().Contains("menu") && asked == 2, "chat: the debug button does what a right-click does");

        // the tray's entry
        var fromTray = 0;
        void OnTray() => fromTray++;
        _tray.TalkRequested += OnTray;
        _tray.Menu.EmitSignal(PopupMenu.SignalName.IdPressed, AppTray.TalkItem);
        Check(fromTray == 1, "chat: the tray has 'Talk to Lily'");

        // listening: she starts nothing by herself
        Check(_body.CanAct && _body.IdleOnGround, "chat: before the note opens she is free to act");
        _body.Listen(true);
        Check(_body.Listening && !_body.CanAct && !_body.IdleOnGround, "chat: while the note is open she starts nothing by herself");
        _body.Listen(false);
        Check(!_body.Listening && _body.CanAct, "chat: with the note put away she is free again");

        // the note itself (a pretend brain)
        var brain = new ChatBrainFake { Reply = "boxes. always boxes." };
        var director = new ChatDirector(brain, persona) { Mood = () => "cheeky" };
        var note = new ChatWindow(director, config, 1080);
        AddChild(note);
        int opened = 0, closed = 0;
        note.Opened += () => { opened++; _body.Listen(true); };
        note.Closed += () => { closed++; _body.Listen(false); };
        var leftHead = new Vector2I(Screen.Position.X + 200, Screen.End.Y - 250);
        note.Open(leftHead, Screen);
        Check(note.Showing && opened == 1 && _body.Listening, "chat: the note opens, and she listens");
        Check(note.Position.X > leftHead.X && Screen.Encloses(new Rect2I(note.Position, note.Size)), $"chat: with her on the left the note opens to her right, inside the screen ({note.Position})");
        var rightSide = note.PlaceFor(new Vector2I(Screen.End.X - 200, Screen.End.Y - 250), Screen);
        var corner = note.PlaceFor(new Vector2I(Screen.Position.X + 5, Screen.Position.Y + 5), Screen);
        Check(rightSide.X + note.Size.X < Screen.End.X - 200 && Screen.Encloses(new Rect2I(rightSide, note.Size)) && Screen.Encloses(new Rect2I(corner, note.Size)),
            "chat: with her on the right the note opens to her left; in a corner it stays inside the screen");
        Check(note.Greeting.Length > 0 && config.Greetings.Contains(note.Greeting) && note.Transcript.Contains(note.Greeting), $"chat: an empty note greets with one of its lines ({note.Greeting})");

        note.Written = "what do you like?";
        note.Submit(note.Written);
        await Delay(0.1);
        Check(note.Transcript.Contains($"{config.YouLabel}: what do you like?") && note.Transcript.Contains($"{config.HerLabel}: boxes. always boxes.") && note.Written.Length == 0 && !note.Transcript.Contains(config.Greeting),
            "chat: a written question and her answer stand on the note, and the writing line is empty again");

        // while she thinks: a waiting mark, and a second question is not sent
        brain.Hold = new TaskCompletionSource();
        note.Submit("think about it");
        Check(note.Transcript.TrimEnd().EndsWith($"{config.HerLabel}: {config.Thinking}"), "chat: while she thinks the note shows that she is thinking");
        note.Written = "and another";
        note.Submit(note.Written);
        Check(brain.Asked == 2 && note.Written == "and another", "chat: a question written while she is thinking is not sent and stays on the line");
        note.Written = "";

        // putting the note away in the middle drops the question
        note.Close();
        Check(!note.Showing && !director.Busy && !note.Transcript.Contains("think about it"), "chat: putting the note away drops the question in the air");
        brain.Hold.SetResult();
        brain.Hold = null;
        await WaitUntil(() => !note.Visible, 3);
        Check(!note.Visible && closed == 1 && !_body.Listening && director.History.Count == 2, "chat: the note is gone, she is free, and only the answered question is remembered");

        // opened again: the conversation is still there
        note.Open(leftHead, Screen);
        Check(note.Showing && note.Transcript.Contains("boxes. always boxes."), "chat: opened again, the note still holds the conversation");

        // trouble shows her line and the plain hint; odd characters are shown as they are
        brain.Problem = ChatProblem.ProgramBlocked;
        brain.Detail = "X:/chat/vulkan/llama-server.exe";
        note.Submit("hello [b]there[/b]");
        await Delay(0.1);
        Check(note.Transcript.Contains("hello [b]there[/b]") && note.Transcript.Contains("X:/chat/vulkan/llama-server.exe") && note.Transcript.Contains(persona.Problem(ChatProblem.ProgramBlocked, "").Say),
            "chat: a problem shows her line and the hint; brackets in a question are shown as written");
        brain.Problem = ChatProblem.None;

        director.Forget();
        note.Clear();
        Check(note.Transcript.Contains(note.Greeting) && !note.Transcript.Contains("hr ") && director.History.Count == 0, "chat: forgetting wipes the note");
        note.Close();
        await WaitUntil(() => !note.Visible, 3);
        Check(!note.Visible && closed == 2 && !_body.Listening, "chat: closed, she roams again");

        _body.AskedForMenu -= OnAsked;
        _tray.TalkRequested -= OnTray;
        note.QueueFree();
    }
}
