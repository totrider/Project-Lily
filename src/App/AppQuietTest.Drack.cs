using System.Collections.Generic;
using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;

namespace Lily.App;

public partial class AppQuietTest
{
    // Drack: the purse, what things pay, the scavenging bonus, drops off the pointer and the coin pop
    async Task TestDrack()
    {
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => _body.UsableRect());
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://drack_selftest_contract.json");
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0 };
        AddChild(brain);
        brain.Skills = new Skills("user://drack_selftest_skills.json");
        brain.Skills.Set(Skills.Scavenging, 0);
        brain.Skills.Set(Skills.Cooking, 0);
        var purse = new Drack("user://drack_selftest.json");
        purse.Empty();
        brain.Drack = purse;
        var paid = new List<(int Copper, Vector2? At)>();
        brain.CoinsEarned += (copper, at) => paid.Add((copper, at));

        Check(Drack.Words(0) == "0c" && Drack.Words(10230) == "1g 2s 30c" && Drack.Words(200) == "2s", "amounts read as gold, silver and copper");

        var dish = purse.Acts["cooking.dish"];
        brain.Practise(Skills.Cooking, "dish", 0.01);
        Check(brain.LastCoinsFor != "level up" && purse.Purse >= 0, "cooking runs through the purse");
        brain.Skills.Set(Skills.Cooking, brain.Finds.XpFor(50));
        var before = purse.Purse;
        brain.Practise(Skills.Cooking, "dish");
        var plain = purse.Purse - before;
        Check(plain >= dish.Least && plain <= dish.Most, $"a dish pays what drack.json says ({plain})");

        brain.Skills.Set(Skills.Scavenging, brain.Finds.XpFor(51));
        Check(System.Math.Abs(brain.CoinBonus - 2) < 0.001, $"scavenging 51 doubles what she earns (x{brain.CoinBonus})");
        before = purse.Purse;
        brain.Practise(Skills.Cooking, "dish");
        var raised = purse.Purse - before;
        Check(raised >= dish.Least * 2 && raised <= dish.Most * 2, $"the bonus is paid ({raised})");

        before = purse.Purse;
        brain.Practise(Skills.Fishing, "fish", rarity: "legendary");
        Check(purse.Purse - before >= purse.Catch["legendary"].Least, "a catch pays by its rarity");

        brain.Skills.Set(Skills.Cooking, brain.Finds.XpFor(2) - 1);
        paid.Clear();
        brain.Practise(Skills.Cooking, "dish");
        Check(brain.SkillLevel(Skills.Cooking) == 2 && paid.Exists(p => p.Copper == purse.LevelPay * 2), "a new level pays by its number");

        _pointer = new Vector2I(700, 400);
        paid.Clear();
        brain.DebugDrop();
        Check(paid.Count == 1 && paid[0].At == new Vector2(700, 400), "coins drop off the pointer, where it is");
        Check(new Drack("user://drack_selftest.json").Purse == purse.Purse, "the purse is kept");

        var coins = new CoinWindow(2);
        AddChild(coins);
        coins.Open(Screen.Position);
        coins.Burst(new Vector2(700, 400), 490, () => new Vector2(500, 450), 10230);
        Check(coins.Count >= 3, $"coins pop out ({coins.Count})");
        for (var i = 0; i < 40 && coins.Busy; i++) await Delay(0.2);
        Check(!coins.Busy && coins.Count == 0, "they all reach her and the window is put away");

        coins.QueueFree();
        brain.QueueFree();
        bubble.QueueFree();
    }
}
