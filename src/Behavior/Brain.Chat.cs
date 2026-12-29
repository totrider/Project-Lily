using System.Collections.Generic;
using Lily.Chat;

namespace Lily.Behavior;

// What the conversation (the note) may know from her: her mood, and of the moment only what the signed contract already
// lets her see. Talking itself needs no contract: the user starts it.
public partial class Brain
{
    /// <summary>Her mischief choice, or "unsigned" while there is no signed contract.</summary>
    public string ChatMood => Active == null ? Persona.Unsigned : Mischief;

    /// <summary>
    /// What she may be told about the moment when she is asked something. The title of the window in front only under Clause 3
    /// (it is the one she already looked at; nothing new is read here). These go to the language model, so anything added here
    /// must be something the contract lets her see; and before a model outside this computer is ever offered, this needs a rule of its own.
    /// </summary>
    public IEnumerable<string> ChatFacts()
    {
        if (Active?.Allows("windows") == true && _frontInfo is { Title.Length: > 0 } front)
            yield return $"The window the user has in front is called \"{front.Title}\" (program: {front.Program}).";
    }

    /// <summary>
    /// The note was opened: she says one of the lines about it (if any), and being talked to is not being ignored. While the
    /// note is open she makes no remarks about anything else (see Say): the conversation has her attention.
    /// </summary>
    public void ChatOpened(IReadOnlyList<string> lines)
    {
        ScheduleIgnored();
        CancelComposing();                   // the model is wanted for the conversation now
        if (_body.Asleep || lines.Count == 0) return;
        _bubble.Say(lines[_rng.RandiRange(0, lines.Count - 1)]);
    }

    /// <summary>The note was put away: the count toward feeling ignored starts anew.</summary>
    public void ChatClosed() => ScheduleIgnored();

    /// <summary>The face of a chat moment ("chat_thinking", "chat_answer", "chat_problem").</summary>
    public bool ChatFace(string moment) => Face(moment);
}
