namespace Lily.App;

public partial class DebugWindow
{
    void BuildThief()
    {
        var box = Section("thief", "Thieving birds");
        Sub(box, "The magpie really takes the thing if it gets away.");
        Button(box, "Send the magpie now", () => Run(_brain.DebugThief));
        Button(box, "Golden seagull: she finds fries, and it comes for them", () => Run(_brain.DebugGoldenGull));
    }
}
