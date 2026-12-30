namespace Lily.App;

public partial class DebugWindow
{
    void BuildExpeditions()
    {
        var box = Section("expedition", "Expeditions");
        Sub(box, "By herself she goes when you have been away for 20 minutes, and comes home with a full sack.");
        Button(box, "Send her off now", () => Run(() => _brain.DebugExpedition()));
        Button(box, "Send her off, nearly done (full sack)", () => Run(() => _brain.DebugExpedition(true)));
        Button(box, "The sign: she finds something (it shows itself)", () => Run(() => _brain.DebugSign(true)));
        Button(box, "The sign: shrink and fade now, or back", () => Run(() => _brain.DebugSign(false)));
    }
}
