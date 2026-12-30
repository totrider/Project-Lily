using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Chat;
using Lily.Contract;

namespace Lily.App;

public partial class AppQuietTest
{
    // jokes: the deck, the setup and its punchline in the bubble, and being asked for one in the note
    async Task TestJokes()
    {
        var jokes = Jokes.Load();
        Check(jokes.All.Count >= 100 && jokes.All.All(j => j.Setup.Length > 0 && !j.Whole.Contains('{')), $"jokes: at least a hundred, none empty, no name tokens ({jokes.All.Count})");
        Check(jokes.All.Select(j => j.Whole).Distinct().Count() == jokes.All.Count, "jokes: none is written twice");
        var run = Enumerable.Range(0, 2000).Select(_ => jokes.Next()!).ToList();
        Check(run.Zip(run.Skip(1)).All(p => p.First != p.Second), "jokes: never the same one twice in a row");
        var counts = jokes.All.Select(j => run.Count(r => r == j)).ToList();
        Check(counts.Max() <= 3 * run.Count / jokes.All.Count && Enumerable.Range(0, jokes.All.Count).All(i => jokes.Weight(i) > 0 && jokes.Weight(i) <= 1),
            $"jokes: told ones become less likely, so they even out, and none becomes impossible (most told {counts.Max()}, least {counts.Min()} of {run.Count})");
        const string memory = "user://jokes_selftest_told.json";
        DirAccess.RemoveAbsolute(memory);
        var before = Jokes.Load();
        before.Remember(memory);
        var heard = before.Next()!;
        var after = Jokes.Load();
        after.Remember(memory);
        var at = after.All.ToList().IndexOf(heard);
        Check(at >= 0 && after.Told(at) == 1 && after.Weight(at) == 0.25 && after.Next() != heard, $"jokes: she remembers what she told after a restart ({heard.Setup})");
        DirAccess.RemoveAbsolute(memory);
        Check(new[] { "tell me a joke", "Lily, can you tell me another pun please?", "joke?", "got any jokes", "do you know a good joke?" }.All(Jokes.IsAskedFor), "jokes: asking for one is understood");
        Check(!new[] { "that joke was terrible", "what is a pun?", "tell me about jupiter", "why is that joke funny" }.Any(Jokes.IsAskedFor), "jokes: talk about jokes is left to the model");

        var today = new System.DateTime(2026, 7, 1, 12, 0, 0);
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => Screen);
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://jokes_selftest_contract.json");
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0, Now = () => today };
        AddChild(brain);

        var told = false;
        for (var i = 0; i < 30 && !told; i++)
        {
            told = brain.TellJoke() && brain.Jokes.All.Any(j => j.Setup == bubble.Text && j.Punchline.Length > 0);
        }
        var joke = brain.Jokes.All.FirstOrDefault(j => j.Setup == bubble.Text);
        Check(told && joke != null, $"jokes: she says the setup ({bubble.Text})");
        await WaitUntil(() => bubble.Text == joke?.Punchline, 20);
        Check(bubble.Text == joke?.Punchline, $"jokes: then the punchline ({bubble.Text})");

        var model = new ChatBrainFake { Reply = "boxes." };
        var director = new ChatDirector(model, Persona.Load()) { Ready = brain.JokeFor };
        var turn = await director.Ask("tell me a joke");
        Check(turn is { Ok: true } && model.Asked == 0 && brain.Jokes.All.Any(j => j.Whole == turn.Answer) && director.History.Count == 2, $"jokes: the note gets one from her list, not from the model ({turn?.Answer})");

        // "hi hungry, I'm Lily!": only for light words, in front of the real answer, and the model does not remember it
        Check(new[] { ("I'm hungry", "hungry"), ("i am so tired...", "so tired"), ("I\u2019m back, Lily!", "back"), ("I'm a dragon", "a dragon"), ("I'm Lily", "lily") }.All(c => jokes.HiName(c.Item1) == c.Item2), "dad jokes: the opening is understood");
        Check(!new[] { "I'm sad", "I'm so scared", "I'm sick", "I'm tired of everything", "I'm not hungry", "I'm hungry, what can I cook?", "hungry", "I'm sorry", "I'm lonely", "I'm a failure" }.Any(q => jokes.HiName(q) != null), "dad jokes: nothing sad or serious is joked about");
        brain.Refs = References.Load();
        brain.HiChance = 1;
        director.Opening = brain.HiFor;
        var firstShown = "";
        director.Writing += t => { if (firstShown.Length == 0) firstShown = t; };
        turn = await director.Ask("I'm sleepy");
        Check(turn is { Ok: true } && turn.Answer.Contains("hi sleepy") && turn.Answer.EndsWith("\nboxes.") && firstShown.Contains("hi sleepy") && !firstShown.Contains("boxes") && brain.Refs.Told("hi_im") == 1
            && director.History[^1].Text == "boxes.", $"dad jokes: hi sleepy, I'm Lily, at once and in front of her answer ({turn?.Answer.Replace("\n", " / ")})");
        var asked = model.Asked;
        turn = await director.Ask("Ugh.");
        Check(model.Asked == asked && jokes.Groaned.Contains(turn!.Answer), $"dad jokes: a groan gets its answer ({turn?.Answer})");
        turn = await director.Ask("I'm thirsty");
        Check(turn!.Answer == "boxes." && model.Asked == asked + 1, "dad jokes: then she gives it a rest");
        turn = await director.Ask("ugh");
        Check(turn!.Answer == "boxes.", "dad jokes: a groan about something else goes to the model");
        turn = await director.Ask("I'm Lily");
        Check(jokes.HiSpecial("lily").Any(l => turn!.Answer.StartsWith(l)), $"dad jokes: another Lily is always answered ({turn?.Answer.Replace("\n", " / ")})");

        // a knock-knock joke of the user's
        asked = model.Asked;
        var there = (await director.Ask("Knock knock!"))!.Answer;
        var who = (await director.Ask("Lettuce."))!.Answer;
        var laugh = (await director.Ask("Lettuce in, it's cold out here!"))!.Answer;
        Check(jokes.KnockThere.Contains(there) && who == "Lettuce who?" && jokes.KnockLaugh.Contains(laugh) && model.Asked == asked, $"dad jokes: she plays her part in a knock-knock joke ({there} / {who} / {laugh})");
        await director.Ask("knock knock");
        turn = await director.Ask("what is the capital of France?");
        Check(turn!.Answer == "boxes.", "dad jokes: a real question ends the knock-knock joke");
        turn = await director.Ask("Make me a sandwich!");
        Check(turn!.Answer.StartsWith("poof!"), $"dad jokes: some things she takes literally ({turn.Answer})");
        Check(jokes.Literals.All(l => l.Say.Length > 0 && l.Ask.All(a => a == Jokes.Plain(a))) && jokes.Laughs.Concat(jokes.Groans).Concat(jokes.Stops).All(a => a == Jokes.Plain(a)), "dad jokes: what the user may type is written plain in the data");

        // picked up right after a pun, and between setup and punchline
        state.Signed = true;
        for (var i = 0; i < 60; i++) if (brain.TellJoke() && brain.Jokes.All.Any(j => j.Setup == bubble.Text && j.Punchline.Length == 0)) break;
        _body.BeginCarry();
        await WaitUntil(() => jokes.Groan.Contains(bubble.Text), 5);
        Check(jokes.Groan.Contains(bubble.Text), $"dad jokes: picked up after a pun, she takes the hint ({bubble.Text})");
        _body.EndCarry();
        await WaitUntil(() => _body.State != BodyController.BodyState.Carried && _body.State != BodyController.BodyState.Falling, 10);
        for (var i = 0; i < 60; i++) if (brain.TellJoke() && brain.Jokes.All.Any(j => j.Setup == bubble.Text && j.Punchline.Length > 0)) break;
        _body.BeginCarry();
        await WaitUntil(() => jokes.Unfinished.Contains(bubble.Text), 5);
        Check(jokes.Unfinished.Contains(bubble.Text), $"dad jokes: picked up before the punchline, she complains ({bubble.Text})");
        _body.EndCarry();
        await WaitUntil(() => _body.State != BodyController.BodyState.Carried && _body.State != BodyController.BodyState.Falling, 10);

        // 1 April: more jokes, some of them the day's own, more "hi hungry" and more puns; the day after it is over
        var fools = jokes.Days.FirstOrDefault(d => d.Season == "april_fools");
        Check(fools != null && fools.Jokes.Count >= 10 && fools.Jokes.All(j => j.Setup.Length > 0 && !j.Whole.Contains('{') && jokes.All.All(o => o.Whole != j.Whole)), $"april fools: the day has jokes of its own ({fools?.Jokes.Count})");
        Check(jokes.Days.All(d => brain.Refs.Seasons.Contains(d.Season)), "april fools: every joke day has its date in the references' seasons");
        Check(brain.JokeDay == null && brain.JokeEveryMinutes == jokes.EveryMinutes && run.All(jokes.All.Contains), "april fools: an ordinary day keeps the ordinary pace and none of the day's jokes");
        double Puns() => Enumerable.Range(0, 400).Select(_ => brain.PickForTest("grabbed")).Count(e => e?.Franchise is "Dad jokes" or "Wordplay" or "April Fools") / 400.0;
        var punsBefore = Puns();
        today = new System.DateTime(2027, 4, 1, 12, 0, 0);
        Check(brain.JokeDay?.Season == "april_fools" && brain.JokeEveryMinutes.Max < jokes.EveryMinutes.Min, $"april fools: on 1 April a joke every {brain.JokeEveryMinutes.Min}-{brain.JokeEveryMinutes.Max} minutes");
        var punsOn = Puns();
        Check(punsOn > punsBefore, $"april fools: puns and the day's lines come up more ({punsBefore:0.00} -> {punsOn:0.00})");
        var own = Enumerable.Range(0, 1000).Count(_ => fools!.Jokes.Contains(jokes.Next(fools)!)) / 1000.0;
        Check(own > fools!.Share - 0.1 && own < fools.Share + 0.1, $"april fools: about its share of the jokes is about the day ({own:0.00})");
        today = new System.DateTime(2027, 4, 2, 12, 0, 0);
        Check(brain.JokeDay == null, "april fools: over the day after");
        var said = brain.DebugAprilFools(true);
        Check(brain.JokeDay != null && said.Contains("1 April"), $"april fools: the debug button pretends it is the day ({said})");
        brain.DebugAprilFools(false);
        Check(brain.JokeDay == null, "april fools: and back to today");

        bubble.QueueFree();
        brain.QueueFree();
        await Delay(0.2);
    }
}
