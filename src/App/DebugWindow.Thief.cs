namespace Lily.App;

public partial class DebugWindow
{
    void BuildThief()
    {
        var box = Section("thief", "Hoard thief");
        Sub(box, "It really takes the thing if it gets away.");
        Button(box, "Send the magpie now", () => Run(_brain.DebugThief));
    }
}
