using Lily.Behavior;

namespace Lily.App;

public partial class DebugWindow
{
    void BuildLunar()
    {
        var box = Section("lunar", "Chinese New Year (talking needs 'pretend' or a signed contract)");
        Button(box, "When is it, and whose year?", () => Run(_brain.LunarSummary));
        Button(box, "Pretend it is the eve", () => Run(() => _brain.DebugLunarDay(-1)));
        Button(box, "Pretend it is New Year's Day", () => Run(() => _brain.DebugLunarDay(0)));
        Button(box, "Pretend it is day 6 (no party, still the festival)", () => Run(() => _brain.DebugLunarDay(5)));
        Button(box, "Pretend it is the Lantern Festival (day 15)", () => Run(() => _brain.DebugLunarDay(14)));
        Button(box, "Today again", () => Run(() => _brain.DebugDate(null)));
        var acts = Group(box, "What she does on it");
        Button(acts, "Give you the red envelope", () => Run(_brain.DebugEnvelope));
        Button(acts, "Has this year's envelope been given?", () => Run(_brain.EnvelopeSummary));
        Button(acts, "The travelling shop comes, with plushies of the other animals", () => Run(_brain.DebugPlushShop));
        Button(acts, "Let a paper lantern fly", () => Run(() => _brain.DebugLantern("hand")));
        Button(acts, "A paper lantern drifts by", () => Run(() => _brain.DebugLantern("drift")));
        Button(acts, "The whole flock of lanterns", () => Run(() => _brain.DebugLantern("flock")));
        Button(acts, "Make dumplings and eat them (pan and ingredients given)", () => Run(() => _brain.DebugDumplings(false)));
        Button(acts, "Make dumplings, with a coin in one", () => Run(() => _brain.DebugDumplings(true)));
        Button(acts, "Say a line of the festival", () => Run(() => _brain.DebugLunarLine(false)));
        Button(acts, "Say a line about the year's animal", () => Run(() => _brain.DebugLunarLine(true)));
        Button(acts, "Pull a party popper (red and gold on a party day)", () => Run(_brain.DebugPopper));
        Button(acts, "Open a fortune cookie for you", () => Run(_brain.DebugOfferCookie));
        var years = Group(box, "Pretend it is New Year's Day in the year of the ...");
        foreach (var animal in LunarYear.Animals)
            Button(years, char.ToUpperInvariant(animal[0]) + animal[1..], () => Run(() => _brain.DebugAnimalYear(animal)));
    }
}
