using System.Linq;
using Godot;

namespace Lily.Chat;

/// <summary>The technical side of talking with her, from assets/data/chat.json (see the file's own description).</summary>
public sealed class ChatConfig
{
    public const string Path = "res://assets/data/chat.json";

    public int MaxTokens = 160;
    public double Temperature = 0.7;
    public int HistoryTurns = 6;
    public double ReplyTimeoutSeconds = 120;

    public int Context = 4096;
    public string[] ExtraArgs = { "--no-webui", "-np", "1" };
    public string ReadyText = "listening on";
    public double StartTimeoutSeconds = 90;
    public double IdleMinutes = 5;

    /// <summary>Her own remarks about windows (chat.json, "remark"): who she is told to be ({mood}, {you}), the words for each mischief choice, and how long she may think.</summary>
    public string RemarkSystem = "";
    public System.Collections.Generic.Dictionary<string, string> RemarkMoods = new();
    /// <summary>Example windows with a good remark about each (a small model learns the tone from these better than from rules).</summary>
    public System.Collections.Generic.List<(string Title, string Remark)> RemarkExamples = new();
    public double RemarkTimeoutSeconds = 25, RemarkTemperature = 0.9;
    public int RemarkMaxTokens = 60;

    // the words on the note
    public string WindowTitle = "Talk to Lily", Placeholder = "write to her, then press Enter", YouLabel = "you", HerLabel = "Lily", Thinking = "...", Greeting = "";
    /// <summary>What an empty note says (one is picked each time), and what she says in her speech bubble when the note is opened.</summary>
    public string[] Greetings = System.Array.Empty<string>(), OpenSay = System.Array.Empty<string>();
    /// <summary>The note's link to the setup wizard.</summary>
    public string SetupLink = "Set her up...";

    /// <summary>Looking things up: what the model is told when it chooses the search words, the words before the passages it is given, the encyclopedia's address,
    /// how many articles are read and about how many characters of them she gets; and the note's words while she looks and under an answer ({source}).</summary>
    public string LookupChooser = "", LookupIntro = "Looked up just now for this question:", LookupApi = "https://en.wikipedia.org/w/api.php", LookingUp = "(looking it up...)", LookedUp = "looked up: {source}";
    public int LookupArticles = 1, LookupBudget = 1600;

    /// <summary>What the setup wizard may fetch (chat.json, "setup"): empty until the helper program and a model are pinned down.</summary>
    public SetupItem[] SetupItems = System.Array.Empty<SetupItem>();
    /// <summary>The terms linked beside the wizard's tick, and the words on its sheet.</summary>
    public System.Collections.Generic.List<(string Label, string Url)> SetupTerms = new();
    public System.Collections.Generic.Dictionary<string, string> SetupWords = new();

    /// <summary>One of the greetings, or the single old one.</summary>
    public string PickGreeting() => Greetings.Length > 0 ? Greetings[(int)(GD.Randi() % (uint)Greetings.Length)] : Greeting;

    public static ChatConfig Load(string path = Path)
    {
        var c = new ChatConfig();
        if (!FileAccess.FileExists(path)) return c;
        var d = Json.ParseString(FileAccess.GetFileAsString(path)).AsGodotDictionary();
        if (d.ContainsKey("window"))
        {
            var w = d["window"].AsGodotDictionary();
            string Text(string key, string or) => w.ContainsKey(key) ? w[key].AsString() : or;
            c.WindowTitle = Text("title", c.WindowTitle);
            c.Placeholder = Text("placeholder", c.Placeholder);
            c.YouLabel = Text("you", c.YouLabel);
            c.HerLabel = Text("her", c.HerLabel);
            c.Thinking = Text("thinking", c.Thinking);
            c.Greeting = Text("greeting", c.Greeting);
            string[] List(string key) => w.ContainsKey(key) ? System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Select(w[key].AsGodotArray(), x => x.AsString())) : System.Array.Empty<string>();
            c.Greetings = List("greetings");
            c.OpenSay = List("open_say");
            c.SetupLink = Text("setup_link", c.SetupLink);
            c.LookingUp = Text("looking_up", c.LookingUp);
            c.LookedUp = Text("looked_up", c.LookedUp);
        }
        if (d.ContainsKey("reply"))
        {
            var r = d["reply"].AsGodotDictionary();
            if (r.ContainsKey("max_tokens")) c.MaxTokens = r["max_tokens"].AsInt32();
            if (r.ContainsKey("temperature")) c.Temperature = r["temperature"].AsDouble();
            if (r.ContainsKey("history_turns")) c.HistoryTurns = r["history_turns"].AsInt32();
            if (r.ContainsKey("timeout_seconds")) c.ReplyTimeoutSeconds = r["timeout_seconds"].AsDouble();
        }
        if (d.ContainsKey("remark"))
        {
            var m = d["remark"].AsGodotDictionary();
            if (m.ContainsKey("system")) c.RemarkSystem = string.Join("\n", m["system"].AsGodotArray().Select(x => x.AsString()));
            if (m.ContainsKey("examples")) foreach (var x in m["examples"].AsGodotArray()) c.RemarkExamples.Add((x.AsGodotArray()[0].AsString(), x.AsGodotArray()[1].AsString()));
            if (m.ContainsKey("moods")) foreach (var (k, v) in m["moods"].AsGodotDictionary()) c.RemarkMoods[k.AsString()] = v.AsString();
            if (m.ContainsKey("timeout_seconds")) c.RemarkTimeoutSeconds = m["timeout_seconds"].AsDouble();
            if (m.ContainsKey("temperature")) c.RemarkTemperature = m["temperature"].AsDouble();
            if (m.ContainsKey("max_tokens")) c.RemarkMaxTokens = m["max_tokens"].AsInt32();
        }
        if (d.ContainsKey("lookup"))
        {
            var l = d["lookup"].AsGodotDictionary();
            if (l.ContainsKey("chooser")) c.LookupChooser = string.Join("\n", l["chooser"].AsGodotArray().Select(x => x.AsString()));
            if (l.ContainsKey("intro")) c.LookupIntro = l["intro"].AsString();
            if (l.ContainsKey("api")) c.LookupApi = l["api"].AsString();
            if (l.ContainsKey("articles")) c.LookupArticles = l["articles"].AsInt32();
            if (l.ContainsKey("budget")) c.LookupBudget = l["budget"].AsInt32();
        }
        if (d.ContainsKey("setup"))
        {
            var items = new System.Collections.Generic.List<SetupItem>();
            foreach (var x in d["setup"].AsGodotDictionary().TryGetValue("items", out var list) ? list.AsGodotArray() : new Godot.Collections.Array())
            {
                var e = x.AsGodotDictionary();
                string Text(string key) => e.ContainsKey(key) ? e[key].AsString() : "";
                items.Add(new SetupItem(Text("id"), Text("kind"), Text("name"), Text("folder"), Text("file"), Text("url"), Text("sha256"), e.ContainsKey("size") ? (long)e["size"].AsDouble() : 0));
            }
            c.SetupItems = items.ToArray();
            var setup = d["setup"].AsGodotDictionary();
            if (setup.ContainsKey("terms")) foreach (var x in setup["terms"].AsGodotArray()) c.SetupTerms.Add((x.AsGodotArray()[0].AsString(), x.AsGodotArray()[1].AsString()));
            if (setup.ContainsKey("words")) foreach (var (k, v) in setup["words"].AsGodotDictionary()) c.SetupWords[k.AsString()] = v.AsString();
        }
        if (d.ContainsKey("helper"))
        {
            var h = d["helper"].AsGodotDictionary();
            if (h.ContainsKey("context")) c.Context = h["context"].AsInt32();
            if (h.ContainsKey("extra_args")) c.ExtraArgs = h["extra_args"].AsGodotArray().Select(x => x.AsString()).ToArray();
            if (h.ContainsKey("ready_text")) c.ReadyText = h["ready_text"].AsString();
            if (h.ContainsKey("start_timeout_seconds")) c.StartTimeoutSeconds = h["start_timeout_seconds"].AsDouble();
            if (h.ContainsKey("idle_minutes")) c.IdleMinutes = h["idle_minutes"].AsDouble();
        }
        return c;
    }
}

/// <summary>
/// The user's own choices for talking with her, in user://settings.cfg under [chat]: where the helper program and the models are
/// kept (they are large, so the folder can be anywhere), which model, whether she thinks on the graphics card or the processor,
/// and after how many idle minutes the helper is stopped.
/// </summary>
public sealed class ChatSettings
{
    public const string DefaultFile = "user://settings.cfg";
    public const string Graphics = "graphics", Processor = "processor";

    /// <summary>Folder with the helper program (in "vulkan" and/or "cpu") and the models (in "models"). Default: "chat" in her user data folder.</summary>
    public string Folder = "";
    /// <summary>File name of the model in the models folder; empty = the first one found.</summary>
    public string Model = "";
    public string Use = Graphics;
    /// <summary>0 or less = the default from chat.json.</summary>
    public double IdleMinutes;
    /// <summary>She may look things up in an online encyclopedia before answering (the search words are sent there). Off until the user ticks it.</summary>
    public bool Lookup;
    /// <summary>She may write her own remarks about windows with the model (it stays on this computer). On unless the user unticks it.</summary>
    public bool Remarks = true;

    (string Folder, string Model)? _kept;              // what is saved while she pretends not to know

    /// <summary>She pretends to know no model (to rehearse the setup). Nothing is saved: what was saved stays, and a restart brings it back.</summary>
    public void Forget(string emptyFolder)
    {
        _kept ??= (Folder, Model);
        Folder = emptyFolder;
        Model = "";
    }

    /// <summary>She knows where it is again: this folder and model (empty folder = what she knew before).</summary>
    public void Remember(string folder = "", string model = "")
    {
        if (folder.Length == 0) (folder, model) = _kept ?? (Folder, Model);
        _kept = null;
        Folder = folder;
        Model = model;
    }

    public bool Forgotten => _kept != null;

    public static ChatSettings Load(string file = DefaultFile)
    {
        var cfg = new ConfigFile();
        cfg.Load(file);
        var s = new ChatSettings
        {
            Folder = (string)cfg.GetValue("chat", "folder", ""),
            Model = (string)cfg.GetValue("chat", "model", ""),
            Use = (string)cfg.GetValue("chat", "use", Graphics),
            IdleMinutes = (double)cfg.GetValue("chat", "idle_minutes", 0.0),
            Lookup = (bool)cfg.GetValue("chat", "lookup", false),
            Remarks = (bool)cfg.GetValue("chat", "remarks", true),
        };
        if (s.Folder.Length == 0) s.Folder = ProjectSettings.GlobalizePath("user://chat");
        if (s.Use != Processor) s.Use = Graphics;
        return s;
    }

    public void Save(string file = DefaultFile)
    {
        var cfg = new ConfigFile();
        cfg.Load(file);
        cfg.SetValue("chat", "folder", _kept?.Folder ?? Folder);
        cfg.SetValue("chat", "model", _kept?.Model ?? Model);
        cfg.SetValue("chat", "use", Use);
        cfg.SetValue("chat", "idle_minutes", IdleMinutes);
        cfg.SetValue("chat", "lookup", Lookup);
        cfg.SetValue("chat", "remarks", Remarks);
        cfg.Save(file);
    }
}
