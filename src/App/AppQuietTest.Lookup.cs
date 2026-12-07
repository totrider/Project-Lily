using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Chat;

namespace Lily.App;

// Looking things up before she answers (Lookup.cs, ChatDirector): fakes only, nothing goes to the network.
public partial class AppQuietTest
{
    async Task TestLookup()
    {
        // what the model answers when asked for search words
        Check(ChatDirector.SearchWords("Boiled egg") == "Boiled egg" && ChatDirector.SearchWords("\"Paris population\".\n\nBecause it is a city.") == "Paris population"
            && ChatDirector.SearchWords("how long? -> Boiled egg") == "Boiled egg" && ChatDirector.SearchWords("Search words: Mona Lisa") == "Mona Lisa"
            && ChatDirector.SearchWords("NONE") == null && ChatDirector.SearchWords("none.") == null && ChatDirector.SearchWords("") == null
            && ChatDirector.SearchWords("well I think the user would like to know a great many things about eggs today") == null,
            "lookup: search words are read from the model's answer; NONE, nothing and rambling mean no look-up");

        // choosing the passages of a long article
        var filler = string.Join("\n", Enumerable.Range(0, 30).Select(i => $"The garden has many beds and paths, and bed number {i} is tended by the gardeners of the moon garden every single morning."));
        var article = "Moon Garden is a made-up game about a garden on the moon. It was written for this test and nothing else in the world.\n"
            + "\n== Characters ==\n" + filler + "\n"
            + "\n=== Mira ===\nMira is the gardener who waters the silver trees. She is nobody's enemy, though the first chapter makes her look like one.\n"
            + "\n=== Brann ===\nBrann is the keeper of the gate and the real villain of the story, a fact the game hides until its last chapter.\n"
            + "\n== References ==\nMira, Mira, Mira: a long list of footnotes about Mira that nobody should be given, repeated to be long enough to count.\n";
        var pieces = LookupWikipedia.Pick(new[] { ("Moon Garden", article) }, "Mira Moon Garden", "is Mira really a villain?", 1600);
        Check(pieces.Count >= 2 && pieces[0].Text.StartsWith("Moon Garden is") && pieces.Any(p => p.Section == "Mira" && p.Text.Contains("silver trees"))
            && pieces.Count <= 5 && !pieces.Any(p => p.Text.Contains("bed number")) && !pieces.Any(p => p.Text.Contains("footnotes")) && pieces.Sum(p => p.Text.Length) <= 1600,
            $"lookup: of a long article she gets its opening and the passages about what was asked, not the padding or the footnotes ({pieces.Count} passages, {pieces.Sum(p => p.Text.Length)} characters)");
        var tight = LookupWikipedia.Pick(new[] { ("Moon Garden", article) }, "Mira Moon Garden", "", 300);
        Check(tight.Count >= 1 && tight.Sum(p => p.Text.Length) <= 300, "lookup: the passages keep to the room she has");
        Check(LookupWikipedia.Pick(Array.Empty<(string, string)>(), "x", "y", 500).Count == 0, "lookup: nothing found gives nothing");

        // the conversation: off by default, then the model picks the words, the shelf is asked, the passages go before the question
        var config = ChatConfig.Load();
        Check(config.LookupChooser.Contains("NONE") && config.LookupIntro.Length > 0 && config.LookupApi.StartsWith("https://") && config.LookedUp.Contains("{source}"),
            "lookup: its texts and address load from data");
        var shelf = new LookupFake();
        shelf.Pages["Mira Moon Garden"] = ("Moon Garden", article);
        var brain = new ChatBrainFake { Reply = "mira waters the silver trees. she is no villain." };
        var words = "Mira Moon Garden";
        brain.ReplyFor = m => m[0].Text == config.LookupChooser ? words : null;
        var allowed = false;
        var looking = new List<string>();
        var director = new ChatDirector(brain, Persona.Load()) { Lookup = shelf, MayLookUp = () => allowed, LookupChooser = config.LookupChooser, LookupIntro = config.LookupIntro };
        director.LookingUp += looking.Add;

        var plain = await director.Ask("is Mira from Moon Garden a villain?");
        Check(plain is { Ok: true, Source: "" } && brain.Asked == 1 && shelf.Asked.Count == 0 && looking.Count == 0, "lookup: without the user's tick nothing is looked up and the model is asked once");

        allowed = true;
        var turn = await director.Ask("is Mira really a villain?");
        var chooser = brain.All[^2];
        var final = brain.All[^1];
        Check(turn is { Ok: true } && brain.Asked == 3 && chooser[0].Text == config.LookupChooser && chooser[^1].Text.Contains("is Mira really a villain?") && chooser[^1].Text.Contains("Moon Garden"),
            "lookup: with the tick, the model first picks search words from the question and the conversation so far");
        Check(shelf.Asked.SequenceEqual(new[] { "Mira Moon Garden" }) && looking.SequenceEqual(new[] { "Mira Moon Garden" }) && director.LastLookupQuery == "Mira Moon Garden" && director.LastLookup != null,
            "lookup: the shelf is asked for those words, and the note is told she is looking");
        Check(final[^1].Role == "user" && final[^1].Text.StartsWith(config.LookupIntro) && final[^1].Text.Contains("silver trees") && final[^1].Text.Contains("[Moon Garden, Mira]")
            && final[^1].Text.TrimEnd().EndsWith("is Mira really a villain?"), "lookup: the passages are put before the question she answers");
        Check(turn!.Source == "the fake shelf: Moon Garden" && director.History[^2].Text == "is Mira really a villain?" && !director.History.Any(h => h.Text.Contains("silver trees") && h.Role == "user"),
            $"lookup: the answer names its source, and only the question itself is remembered ({turn.Source})");

        // the model says nothing needs looking up
        words = "NONE";
        var before = shelf.Asked.Count;
        var chat = await director.Ask("how are you today?");
        Check(chat is { Ok: true, Source: "" } && shelf.Asked.Count == before && director.LastLookupQuery == "" && brain.All[^1][^1].Text == "how are you today?",
            "lookup: small talk is not looked up");

        // nothing on the shelf, and a shelf that cannot be reached: she answers from her own head
        words = "Unknown Thing";
        var none = await director.Ask("what is the unknown thing?");
        Check(none is { Ok: true, Source: "" } && director.LastLookupQuery == "Unknown Thing" && director.LastLookup == null && brain.All[^1][^1].Text == "what is the unknown thing?",
            "lookup: nothing found = she answers without it");
        shelf.Fails = true;
        var broken = await director.Ask("and the other unknown thing?");
        Check(broken is { Ok: true, Source: "" } && director.LastLookupTrouble.Length > 0, $"lookup: a source that cannot be reached does not stop her answering ({director.LastLookupTrouble})");
        shelf.Fails = false;

        // the note shows where an answer came from
        words = "Mira Moon Garden";
        var note = new ChatWindow(director, config);
        AddChild(note);
        note.Open(new Vector2I(Screen.Position.X + 400, Screen.Position.Y + 400), Screen);
        await Delay(0.3);
        note.Submit("who is Mira in Moon Garden?");
        await Delay(0.2);
        Check(note.Transcript.Contains(config.LookedUp.Replace("{source}", "the fake shelf: Moon Garden")), "lookup: the note has a small line saying where the answer was looked up");
        note.Close();
        await Delay(0.4);
        note.QueueFree();

        // the user's switch is off until ticked, and remembered
        const string file = "user://lookup_selftest.cfg";
        DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(file));
        var fresh = ChatSettings.Load(file);
        var wasOff = !fresh.Lookup;
        fresh.Lookup = true;
        fresh.Save(file);
        Check(wasOff && ChatSettings.Load(file).Lookup, "lookup: off until the user switches it on, then remembered");
        DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(file));
    }
}
