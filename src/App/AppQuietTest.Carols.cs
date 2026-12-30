using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;

namespace Lily.App;

public partial class AppQuietTest
{
    // the December humming: the snippets load, and she hums them in her bubble, never the same one twice in a row
    async Task TestCarols()
    {
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => Screen);
        AddChild(bubble);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://carols_selftest_contract.json");
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0, RemarkChance = 0 };
        AddChild(brain);
        brain.StartCarols();
        Check(brain.Carols.Count >= 10 && brain.Carols.All(c => c.StartsWith('♪') && !c.Contains('{')), $"carols: the snippets load ({brain.Carols.Count})");

        var heard = Enumerable.Range(0, 50).Select(_ => brain.HumCarol() ? bubble.Text : "").ToList();
        Check(heard.All(brain.Carols.Contains) && heard.Zip(heard.Skip(1)).All(p => p.First != p.Second), $"carols: she hums them, never one twice in a row ({bubble.Text})");

        var day = new System.DateTime(2027, 11, 30, 12, 0, 0);
        brain.Now = () => day;
        bool On(int month, int date) { day = new System.DateTime(2027, month, date, 12, 0, 0); return brain.CarolDay; }
        Check(!On(11, 30) && On(12, 1) && On(12, 25) && !On(12, 26) && !On(12, 31) && !On(1, 1), "carols: from 1 to 25 December, not a day longer");

        bubble.QueueFree();
        brain.QueueFree();
        await Delay(0.2);
    }
}
