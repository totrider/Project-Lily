using System;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// The mandrake (an event plant of the taskbar garden; plants.json "pull"). It grows like any crop, then sleeps in the ground until she
/// pulls it out (BodyController.Pull.cs): it screams, and she is dizzy from it, unless she wears something over her ears. Either way she
/// keeps its root, a find that comes from nowhere else, and what lay under it; settled at the watering (Owed).
/// </summary>
public partial class Brain
{
    bool _pulled;

    /// <summary>How the last one went: "dizzy", "muffled" or "cut"; "" before any.</summary>
    public string LastPull { get; private set; } = "";
    /// <summary>Debug and self-test: she can hear it or not whatever she wears; null = as she is dressed.</summary>
    public bool? MuffledOverride { get; set; }

    PlantData.PullSpec? PullCrop => PlantStage >= 0 ? PlantData.Crops.FirstOrDefault(c => c.Id == Crop)?.Pull : null;

    /// <summary>Something she has on keeps the scream out.</summary>
    public bool EarsCovered => MuffledOverride ?? (PullCrop?.Muffs ?? Array.Empty<string>()).Any(_body.Wears);

    Owed.Prize PullPrize(PlantData.PullSpec spec) => new(Roll(spec.Pays), new[] { spec.Find });

    BodyController.PullPlan? PlanPull()
    {
        if (PullCrop is not { } spec || !BodyController.HasMandrake || BodySprite.FindPicture(spec.Find) is not { } root) return null;
        _pulled = false;
        var muffled = false;
        return new BodyController.PullPlan(() => muffled, moment =>
        {
            switch (moment)
            {
                case "wake":
                    SayPlant("man_wake");
                    break;
                case "out":
                    _pulled = true;
                    muffled = EarsCovered;
                    _fade!.Stop();
                    _fetchRipe!.Stop();
                    SetPlantStage(4);
                    Face(muffled ? "mandrake_muffled" : "mandrake_scream");
                    Changed?.Invoke();
                    break;
                case "scream":
                    SayPlant(muffled ? "man_muffled" : "man_scream");
                    break;
                case "hush":
                    SayPlant("man_hush");
                    if (muffled) Face("mandrake_muffled"); else _body.ShowFace(null);      // the noise is over, so is the pained face
                    break;
                case "kept":
                    Practise(Skills.Scavenging, "harvest");
                    LastPlant = "picked";
                    LastPull = muffled ? "muffled" : "dizzy";
                    SayPlant("man_kept", HandOver(PlantScene) ?? "");
                    if (muffled) Face("dig_keep");
                    Changed?.Invoke();
                    break;
                case "dizzy":
                    Face("mandrake_dizzy");
                    SayPlant("man_dizzy");
                    break;
                case "over":
                    _pulled = false;
                    _clearSoil!.Start(5);
                    break;
            }
        }, root);
    }

    /// <summary>She was called away. Before it was out it simply sleeps on; after that the root is hers all the same.</summary>
    void PullEnded(bool done)
    {
        if (done || PullCrop == null) return;
        if (_pulled)
        {
            _pulled = false;
            if (Owed.For(PlantScene) != null) LastPull = "cut";
            HandOverLate(PlantScene);
            _clearSoil!.Start(5);
        }
        else if (PlantStage == 3 && _plot != null) { (_plot.Show.Plant, _plot.Show.PlantSquash) = (PlantPicture(3), Vector2.One); _plot.Redraw(); }
    }

    /// <summary>Debug: full grown now; <paramref name="muffled"/>: with or without the scream getting through.</summary>
    public string DebugMandrake(bool? muffled)
    {
        MuffledOverride = muffled;
        if (PullCrop == null && DebugSprout("mandrake") is var said && PullCrop == null) return said;
        if (PlantStage == 0) WaterPlant();
        while (PlantStage is >= 0 and < 3) GrowOn();
        if (PlantStage != 3) return "it is out of the ground already";
        return BeginTend() ? "off she goes" : "it is ready, but she cannot right now (on the ground, on its screen, doing nothing else)";
    }
}
