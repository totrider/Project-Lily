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

        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => Screen);
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://jokes_selftest_contract.json");
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0 };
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

        bubble.QueueFree();
        brain.QueueFree();
        await Delay(0.2);
    }
}
