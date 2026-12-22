using Godot;

namespace Lily.App;

public partial class DebugWindow
{
    void BuildPresents()
    {
        var box = Section("presents", "December presents");
        Button(box, "Which are waiting?", () => Run(_brain.PresentSummary));
        Button(box, "Only the big box of the 24th (pretend, nothing is remembered)", () => Run(_brain.DebugSpecialPresent));
        Sub(box, "Pretend it is December ... (nothing is remembered)");
        var day = new SpinBox { MinValue = 1, MaxValue = 31, Value = 1 };
        box.AddChild(day);
        Button(box, "Pretend that day", () => Run(() => _brain.DebugPresentDay((int)day.Value)));
        Button(box, "Back to the real date", () => Run(() => _brain.DebugPresentDay(0)));
        Button(box, "Forget what has been opened (all of them wait again)", () => Run(_brain.DebugForgetPresents));
    }
}
