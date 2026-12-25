namespace Lily.App;

public partial class DebugWindow
{
    void BuildTraps()
    {
        var box = Section("traps", "Window traps (needs 'pretend' or a signed contract)");
        Sub(box, "She has to stand on a window; from the ground she hops up first.");
        Button(box, "Rig a bucket", () => Run(() => _brain.DebugTrap("bucket")));
        Button(box, "Rig a party popper", () => Run(() => _brain.DebugTrap("popper")));
        Button(box, "Rig a jack-in-the-box", () => Run(() => _brain.DebugTrap("jack")));
        Button(box, "Rig a pie catapult", () => Run(() => _brain.DebugTrap("pie")));
        Button(box, "Rig a water balloon", () => Run(() => _brain.DebugTrap("balloon")));
        Button(box, "Take the trap down", () => Run(_brain.DebugPackTrap));
        Button(box, "Pull a hand-held party popper", () => Run(_brain.DebugPopper));
    }
}
