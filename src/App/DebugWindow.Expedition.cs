namespace Lily.App;

public partial class DebugWindow
{
    void BuildExpeditions()
    {
        var box = Section("expedition", "Expeditions");
        Sub(box, "By herself she goes when you have been away for 20 minutes, and comes home with a full sack.");
        Button(box, "Send her off now", () => Run(() => _brain.DebugExpedition()));
        Button(box, "Send her off, nearly done (full sack)", () => Run(() => _brain.DebugExpedition(true)));
    }
}
