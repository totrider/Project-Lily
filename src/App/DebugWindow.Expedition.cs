namespace Lily.App;

public partial class DebugWindow
{
    void BuildExpeditions()
    {
        var box = Section("expedition", "Expeditions");
        Sub(box, "By herself she goes when you have been away for 20 minutes.");
        Button(box, "Send her off now (short trip)", () => Run(() => _brain.DebugExpedition()));
        Button(box, "Send her off (long trip, big haul)", () => Run(() => _brain.DebugExpedition(3)));
    }
}
