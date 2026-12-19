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

            // the build's own manifest: empty until files are chosen, and never fetches anything on its own
            var config = ChatConfig.Load();
            Check(config.SetupItems.All(i => i.Pinned), $"setup: every item listed in chat.json is complete enough to be fetched ({config.SetupItems.Length} items)");
        }
        finally
        {
            try { Directory.Delete(root, true); } catch (Exception) { }
        }
    }
}
