using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Security.Cryptography;
using System.Threading;
using System.Threading.Tasks;
using Lily.Chat;

namespace Lily.App;

// Setting chat up (ChatSetup.cs): fakes only, nothing goes to the network.
public partial class AppQuietTest
{
    sealed class FetcherFake : IFileFetcher
    {
        public readonly Dictionary<string, byte[]> Files = new();
        public readonly List<string> Asked = new();
        public string? Fail;               // a problem to throw instead of answering
        public bool CancelHalfway;         // writes half of the file, then the user stops it

        public Task FetchAsync(string url, string partFile, long expectedSize, Action<long> progress, CancellationToken cancel)
        {
            Asked.Add(url);
            if (Fail != null) throw new SetupException(Fail, "pretend trouble");
            var bytes = Files[url];
            if (CancelHalfway)
            {
                File.WriteAllBytes(partFile, bytes.Take(bytes.Length / 2).ToArray());
                throw new OperationCanceledException();
            }
            File.WriteAllBytes(partFile, bytes);
            progress(bytes.Length / 2);
            progress(bytes.Length);
            return Task.CompletedTask;
        }
    }

    static string Sha(byte[] bytes) => Convert.ToHexString(SHA256.HashData(bytes));

    static byte[] MakeZip(params (string Name, string Text)[] entries)
    {
        using var memory = new MemoryStream();
        using (var zip = new ZipArchive(memory, ZipArchiveMode.Create, true))
            foreach (var (name, text) in entries)
            {
                using var writer = new StreamWriter(zip.CreateEntry(name).Open());
                writer.Write(text);
            }
        return memory.ToArray();
    }

    async Task TestSetup()
    {
        var root = Path.Combine(Path.GetTempPath(), "lily_setup_selftest_" + Guid.NewGuid().ToString("N")[..8]);
        try
        {
            var model = System.Text.Encoding.UTF8.GetBytes("pretend model, long enough to be cut in half");
            var zip = MakeZip(("bin/llama-server.exe", "pretend program"), ("ggml.dll", "pretend library"), ("../escape.txt", "must not leave the folder"));
            var item = (string id, string kind, string folder, string file, string url, byte[] bytes) => new SetupItem(id, kind, id, folder, file, url, Sha(bytes), bytes.Length);
            var helper = item("helper", SetupItem.Helper, "vulkan", "llama-server.exe", "https://example.test/helper.zip", zip);
            var gguf = item("model", SetupItem.Model, "models", "tiny.gguf", "https://example.test/tiny.gguf", model);
            var fetcher = new FetcherFake();
            fetcher.Files[helper.Url] = zip;
            fetcher.Files[gguf.Url] = model;
            var plenty = (string _) => long.MaxValue;
            var seen = new List<SetupProgress>();
            var never = CancellationToken.None;

            // what is missing
            var folder = Path.Combine(root, "a");
            Check(ChatSetup.Missing(folder, new[] { helper, gguf }).Count == 2, "setup: in an empty folder both the helper program and a model are missing");

            // nothing unpinned is fetched
            var loose = gguf with { Sha256 = "" };
            var refused = await ChatSetup.RunAsync(folder, new[] { loose }, fetcher, seen.Add, never, plenty);
            var plain = await ChatSetup.RunAsync(folder, new[] { gguf with { Url = "http://example.test/tiny.gguf" } }, fetcher, seen.Add, never, plenty);
            Check(refused is { Ok: false, Problem: SetupProblem.NotPinned } && plain.Problem == SetupProblem.NotPinned && fetcher.Asked.Count == 0, "setup: an item without checksum, or without https, is never fetched");

            // not enough room: nothing is fetched
            var cramped = await ChatSetup.RunAsync(folder, new[] { helper, gguf }, fetcher, seen.Add, never, _ => 10);
            Check(cramped is { Ok: false, Problem: SetupProblem.NoSpace } && fetcher.Asked.Count == 0, "setup: too little room on the disk stops it before anything is fetched");

            // the whole thing
            var done = await ChatSetup.RunAsync(folder, new[] { helper, gguf }, fetcher, seen.Add, never, plenty);
            var program = File.Exists(Path.Combine(folder, "vulkan", "llama-server.exe")) && File.Exists(Path.Combine(folder, "vulkan", "ggml.dll"));
            Check(done.Ok && program && File.ReadAllBytes(Path.Combine(folder, "models", "tiny.gguf")).SequenceEqual(model), "setup: the helper program is unpacked and the model put in place");
            Check(!File.Exists(Path.Combine(folder, "escape.txt")) && File.Exists(Path.Combine(folder, "vulkan", "escape.txt")) && !Directory.Exists(Path.Combine(folder, "vulkan", ".unpack")),
                "setup: a zip is unpacked flat, so nothing lands outside its folder, and no scraps stay");
            Check(!Directory.EnumerateFiles(folder, "*.part", SearchOption.AllDirectories).Any() && ChatSetup.Missing(folder, new[] { helper, gguf }).Count == 0, "setup: no half files stay, and nothing is missing afterwards");
            Check(seen.Count > 0 && seen.Any(p => p.Number == 2 && p.Count == 2 && p.Stage == "download" && p.Bytes > 0) && seen[^1].Stage == "place" && seen[^1].Number == 2, $"setup: progress says which of the files it is on and how far ({seen.Count} reports)");

            // what came is not what was promised
            var badFolder = Path.Combine(root, "b");
            var wrong = gguf with { Sha256 = Sha(new byte[] { 1, 2, 3 }) };
            var bad = await ChatSetup.RunAsync(badFolder, new[] { wrong }, fetcher, seen.Add, never, plenty);
            Check(bad is { Ok: false, Problem: SetupProblem.BadChecksum } && !File.Exists(Path.Combine(badFolder, "models", "tiny.gguf")) && !File.Exists(Path.Combine(badFolder, "models", "tiny.gguf.part")),
                "setup: a download with the wrong checksum is thrown away, not used and not kept");

            // a zip without the program
            var emptyZip = MakeZip(("readme.txt", "no program here"));
            fetcher.Files["https://example.test/empty.zip"] = emptyZip;
            var hollow = await ChatSetup.RunAsync(badFolder, new[] { item("helper", SetupItem.Helper, "vulkan", "llama-server.exe", "https://example.test/empty.zip", emptyZip) }, fetcher, seen.Add, never, plenty);
            Check(hollow is { Ok: false, Problem: SetupProblem.BadArchive } && !File.Exists(Path.Combine(badFolder, "vulkan", "readme.txt")), "setup: a zip without the program in it is refused and leaves nothing");

            // the connection fails
            var offline = new FetcherFake { Fail = SetupProblem.Download };
            var cut = await ChatSetup.RunAsync(Path.Combine(root, "c"), new[] { gguf }, offline, seen.Add, never, plenty);
            Check(cut is { Ok: false, Problem: SetupProblem.Download }, "setup: a failed download is reported as such");

            // the user stops it: the half file stays, to be continued
            var stopFolder = Path.Combine(root, "d");
            var stopping = new FetcherFake { CancelHalfway = true };
            stopping.Files[gguf.Url] = model;
            var stopped = await ChatSetup.RunAsync(stopFolder, new[] { gguf }, stopping, seen.Add, never, plenty);
            Check(stopped is { Ok: false, Problem: SetupProblem.Cancelled } && File.Exists(Path.Combine(stopFolder, "models", "tiny.gguf.part")) && !File.Exists(Path.Combine(stopFolder, "models", "tiny.gguf")),
                "setup: stopping it keeps the half download for later and installs nothing");

            // another model lying in the folder is not the one the wizard promises
            var other = Path.Combine(root, "e");
            Directory.CreateDirectory(Path.Combine(other, "models"));
            File.WriteAllText(Path.Combine(other, "models", "weak.gguf"), "x");
            Check(ChatSetup.Missing(other, new[] { gguf }).Count == 1, "setup: a different model in the folder does not count");
            Check(SetupWindow.FolderFor(other) == Path.GetFullPath(other) && SetupWindow.FolderFor(root) == Path.Combine(Path.GetFullPath(root), "Lily chat"),
                "setup: her own folder is used as it is, a folder with other things gets one of hers inside");

            // the build's own manifest
            var config = ChatConfig.Load();
            Check(config.SetupItems.Length == 2 && config.SetupItems.All(i => i.Pinned) && config.SetupItems.Count(i => i.IsHelper) == 1 && config.SetupTerms.Count >= 2,
                $"setup: chat.json pins the helper program and a model, and links the terms ({config.SetupItems.Length} items)");

            // the wizard: nothing without the tick, then both files, and the folder and model are remembered
            const string saved = "user://setup_selftest_settings.cfg";
            Godot.DirAccess.RemoveAbsolute(saved);
            config.SetupItems = new[] { helper, gguf };
            var chosen = Path.Combine(root, "wizard");
            var helperFake = new ModelHelperFake();
            var fetched = new FetcherFake();
            fetched.Files[helper.Url] = zip;
            fetched.Files[gguf.Url] = model;
            var wizard = new SetupWindow(config, new ChatSettings { Folder = chosen }, helperFake, fetcher: fetched, settingsFile: saved);
            AddChild(wizard);
            var installed = false;
            wizard.Installed += () => installed = true;
            wizard.Open(new Godot.Rect2I(0, 0, 1920, 1080));
            Check(!wizard.CanStart, "setup: the button waits for the terms to be accepted");
            await wizard.Run();
            Check(fetched.Asked.Count == 0, "setup: nothing is fetched without the tick");
            wizard.Accepted = true;
            Check(wizard.CanStart, "setup: ticked, it can start");
            await wizard.Run();
            var after = ChatSettings.Load(saved);
            Check(installed && fetched.Asked.Count == 2 && ChatSetup.Missing(chosen, config.SetupItems).Count == 0 && after.Folder == chosen && after.Model == "tiny.gguf",
                $"setup: the wizard fetches both and remembers the folder and the model ({wizard.Status})");
            // the practice run: real names and sizes, tiny stand-ins, in its own folder whatever the sheet says
            var practising = new PracticeFetcher { SecondsPerFile = 0.3 };
            var pretend = ChatConfig.Load();
            pretend.SetupItems = practising.StandIns(pretend.SetupItems);
            var sandbox = Path.Combine(root, "sandbox");
            var picked = Path.Combine(root, "picked");
            var knows = new ChatSettings { Folder = chosen, Model = "tiny.gguf" };
            knows.Forget(picked);
            knows.Save(saved);
            Check(knows.Forgotten && ChatSettings.Load(saved) is { Folder: var f, Model: "tiny.gguf" } && f == chosen, "setup: forgetting for a rehearsal is not saved");
            var trial = new SetupWindow(pretend, knows, new ModelHelperFake(), fetcher: practising, settingsFile: saved) { PracticeFolder = sandbox };
            AddChild(trial);
            trial.Open(new Godot.Rect2I(0, 0, 1920, 1080));
            trial.Accepted = true;
            await trial.Run();
            Check(ChatSetup.Missing(sandbox, pretend.SetupItems).Count == 0 && !Directory.Exists(picked) && knows.Forgotten && trial.Status.StartsWith("Rehearsal"),
                $"setup: a rehearsal into an empty folder downloads nothing into it and she still knows no model ({trial.Status})");
            var have = Path.Combine(root, "have");
            Directory.CreateDirectory(Path.Combine(have, "vulkan"));
            Directory.CreateDirectory(Path.Combine(have, "models"));
            File.WriteAllText(Path.Combine(have, "vulkan", "llama-server.exe"), "x");
            File.WriteAllText(Path.Combine(have, "models", "gemma-3-1b.gguf"), "x");
            File.WriteAllText(Path.Combine(have, "models", "gemma-3-4b.gguf"), "x");
            trial.Folder = have;
            await trial.Run();
            Check(!knows.Forgotten && knows.Folder == have && knows.Model == "gemma-3-4b.gguf" && ChatSettings.Load(saved).Folder == have && Directory.GetFiles(Path.Combine(have, "models")).Length == 2,
                $"setup: a rehearsal over a folder with the files takes them into use and writes nothing there ({trial.Status})");
            trial.QueueFree();
            // the folder list on the sheet
            wizard.Folder = chosen;
            wizard.ChooseFolderForTest();
            Check(wizard.Browsing && wizard.BrowsePath == Path.GetFullPath(chosen) && wizard.BrowseEntries.Contains("models"), "setup: the folder list opens where the line points and shows what is in it");
            wizard.Browse(root);
            wizard.Browse(Path.Combine(root, "have"));
            wizard.PickHere();
            Check(!wizard.Browsing && wizard.Folder == Path.Combine(Path.GetFullPath(root), "have"), $"setup: picking a folder puts it on the line and goes back to the sheet ({wizard.Folder})");
            wizard.Folder = "not a full path";
            Check(!wizard.CanStart, "setup: a folder that is no full path is not used");
            wizard.QueueFree();
            await Delay(0.2);
            Godot.DirAccess.RemoveAbsolute(saved);
        }
        finally
        {
            try { Directory.Delete(root, true); } catch (Exception) { }
        }
    }
}
