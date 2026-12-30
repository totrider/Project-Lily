namespace Lily.App;

public partial class DebugWindow
{
    void BuildThief()
    {
        var box = Section("thief", "Thieving birds, and a squirrel");
        Sub(box, "The magpie really takes the thing if it gets away.");
        Button(box, "Send the magpie now", () => Run(_brain.DebugThief));
        Button(box, "Send the squirrel now (it wants an acorn; one is given)", () => Run(_brain.DebugSquirrel));
        Button(box, "Golden seagull: she finds fries, and it comes for them", () => Run(_brain.DebugGoldenGull));
        Button(box, "Acorns: one where she dug", () => Run(() => _brain.BuriedAcorn(true) ? "an acorn for the larder" : "no larder in this mode"));
        Button(box, "Acorns: some in her sack after a trip", () => Run(() => $"{_brain.TripAcorns(true)} acorns for the larder"));
    }
}
