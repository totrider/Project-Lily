using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Net;
using System.Net.Http;
using System.Security.Cryptography;
using System.Threading;
using System.Threading.Tasks;

namespace Lily.Chat;

/// <summary>Why setting chat up stopped (see <see cref="SetupResult"/>).</summary>
public static class SetupProblem
{
    public const string None = "";
    public const string NotPinned = "not_pinned";       // the build names no download (or one without address, size or checksum): nothing is fetched on trust
    public const string NoSpace = "no_space";           // not enough room on the disk
    public const string Download = "download";          // no connection, the server refused, the connection broke
    public const string BadChecksum = "bad_checksum";   // what came is not what was promised: it is thrown away
    public const string BadArchive = "bad_archive";     // the helper's zip could not be unpacked
    public const string Write = "write";                // the folder cannot be written (rights, antivirus)
    public const string Cancelled = "cancelled";        // the user stopped it; a half-done download is kept to be resumed
}

/// <summary>One thing to fetch: the helper program (a zip that is unpacked into <see cref="Folder"/>) or a model file.</summary>
/// <param name="Id">Short name, for the words and the log.</param>
/// <param name="Kind">"helper" or "model".</param>
/// <param name="Folder">Below the chat folder: "vulkan", "cpu" or "models".</param>
/// <param name="File">Model: its file name in the folder. Helper: the program that must be there afterwards (llama-server.exe).</param>
/// <param name="Url">https address.</param>
/// <param name="Sha256">Checksum of the downloaded file (hex). Nothing without one is fetched.</param>
/// <param name="Size">Bytes of the downloaded file, as promised (for the disk check and the progress bar).</param>
public sealed record SetupItem(string Id, string Kind, string Name, string Folder, string File, string Url, string Sha256, long Size)
{
    public const string Helper = "helper", Model = "model";

    public bool IsHelper => Kind == Helper;

    /// <summary>Complete enough to be fetched: an https address, a size and a 64-digit checksum.</summary>
    public bool Pinned => Url.StartsWith("https://", StringComparison.OrdinalIgnoreCase) && Size > 0
        && Sha256.Length == 64 && Sha256.All(Uri.IsHexDigit) && Folder.Length > 0 && File.Length > 0;
}

/// <summary>Where each progress report stands: the item being fetched (1-based of how many), and its bytes.</summary>
public readonly record struct SetupProgress(int Number, int Count, string Name, long Bytes, long Total, string Stage);

public readonly record struct SetupResult(bool Ok, string Problem = SetupProblem.None, string Detail = "")
{
    public static SetupResult Done => new(true);
}

public sealed class SetupException : Exception
{
    public string Problem { get; }
    public SetupException(string problem, string detail) : base(detail) => Problem = problem;
}

/// <summary>Fetches one file into a ".part" file, continuing it if some of it is already there.</summary>
public interface IFileFetcher
{
    Task FetchAsync(string url, string partFile, long expectedSize, Action<long> progress, CancellationToken cancel);
}

/// <summary>The real fetcher: HTTPS GET, resuming with a Range request. Throws <see cref="SetupException"/>.</summary>
public sealed class HttpFileFetcher : IFileFetcher
{
    // no overall timeout (a model is large); a stalled connection is given up on instead
    static readonly HttpClient Http = new(new SocketsHttpHandler { ConnectTimeout = TimeSpan.FromSeconds(15), AllowAutoRedirect = true, MaxAutomaticRedirections = 5 })
        { Timeout = Timeout.InfiniteTimeSpan };
    const int StallSeconds = 30;

    public async Task FetchAsync(string url, string partFile, long expectedSize, Action<long> progress, CancellationToken cancel)
    {
        try
        {
            var have = File.Exists(partFile) ? new FileInfo(partFile).Length : 0;
            if (have > expectedSize) { File.Delete(partFile); have = 0; }
            if (have == expectedSize) { progress(have); return; }      // all of it is there; the checksum decides
            using var request = new HttpRequestMessage(HttpMethod.Get, url);
            request.Headers.UserAgent.ParseAdd("Lily-Setup");           // generic: nothing about the user
            if (have > 0) request.Headers.Range = new System.Net.Http.Headers.RangeHeaderValue(have, null);
            using var response = await Http.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, cancel);
            if (response.StatusCode == HttpStatusCode.RequestedRangeNotSatisfiable) { File.Delete(partFile); throw new SetupException(SetupProblem.Download, "the server would not continue the download; try again"); }
            if (!response.IsSuccessStatusCode) throw new SetupException(SetupProblem.Download, $"the server answered {(int)response.StatusCode}");
            var resumed = response.StatusCode == HttpStatusCode.PartialContent;
            if (!resumed) have = 0;                                    // it sent everything again
            await using var input = await response.Content.ReadAsStreamAsync(cancel);
            await using var output = new FileStream(partFile, resumed ? FileMode.Append : FileMode.Create, FileAccess.Write, FileShare.Read);
            var buffer = new byte[128 * 1024];
            var total = have;
            while (true)
            {
                using var stall = CancellationTokenSource.CreateLinkedTokenSource(cancel);
                stall.CancelAfter(TimeSpan.FromSeconds(StallSeconds));
                int n;
                try { n = await input.ReadAsync(buffer, stall.Token); }
                catch (OperationCanceledException) when (!cancel.IsCancellationRequested) { throw new SetupException(SetupProblem.Download, "the connection stalled"); }
                if (n == 0) break;
                await output.WriteAsync(buffer.AsMemory(0, n), cancel);
                total += n;
                progress(total);
            }
        }
        catch (SetupException) { throw; }
        catch (OperationCanceledException) { throw; }
        catch (HttpRequestException e) { throw new SetupException(SetupProblem.Download, e.Message); }
        catch (IOException e) { throw new SetupException(SetupProblem.Write, e.Message); }
        catch (UnauthorizedAccessException e) { throw new SetupException(SetupProblem.Write, e.Message); }
    }
}

/// <summary>
/// Sets chat up on this computer: finds what is missing in the chat folder (helper program, model), fetches it, checks it against
/// the promised checksum and puts it in place. Does nothing without the user: the caller asks first and passes only what the user
/// agreed to. Nothing is fetched that the manifest (chat.json, "setup") does not pin down with an https address, size and checksum.
/// The caller stops the helper program first if it runs (a running program cannot be replaced).
/// </summary>
public static class ChatSetup
{
    /// <summary>Largest unpacked size taken from a helper zip (a guard against zip bombs).</summary>
    public const long MaxUnpacked = 3L * 1024 * 1024 * 1024;

    /// <summary>The items not yet in the chat folder. A helper counts as there when its program exists; a model when any .gguf is there
    /// (or the named file, if the user's settings name one that is missing, it is the default model that is offered).</summary>
    public static List<SetupItem> Missing(string folder, IEnumerable<SetupItem> manifest)
    {
        var missing = new List<SetupItem>();
        foreach (var item in manifest)
        {
            var where = Path.Combine(folder, item.Folder);
            var there = item.IsHelper ? File.Exists(Path.Combine(where, item.File))
                : Directory.Exists(where) && Directory.EnumerateFiles(where, "*.gguf").Any();
            if (!there) missing.Add(item);
        }
        return missing;
    }

    /// <summary>The bytes the disk needs for these items: the downloads, and for a zip room to unpack it too.</summary>
    public static long BytesNeeded(IEnumerable<SetupItem> items) => items.Sum(i => i.IsHelper ? i.Size * 3 : i.Size);

    /// <summary>Fetches and installs <paramref name="items"/> in order. Stops at the first trouble. Items already done stay done.</summary>
    public static async Task<SetupResult> RunAsync(string folder, IReadOnlyList<SetupItem> items, IFileFetcher fetcher, Action<SetupProgress> report,
        CancellationToken cancel, Func<string, long>? freeBytes = null)
    {
        if (items.Count == 0) return SetupResult.Done;
        var unpinned = items.FirstOrDefault(i => !i.Pinned);
        if (unpinned != null) return new SetupResult(false, SetupProblem.NotPinned, unpinned.Id);
        try
        {
            Directory.CreateDirectory(folder);
            var free = (freeBytes ?? FreeBytes)(folder);
            var need = BytesNeeded(items);
            if (free >= 0 && free < need) return new SetupResult(false, SetupProblem.NoSpace, $"{need}|{free}");
            for (var i = 0; i < items.Count; i++)
            {
                cancel.ThrowIfCancellationRequested();
                var item = items[i];
                var where = Path.Combine(folder, item.Folder);
                Directory.CreateDirectory(where);
                var part = Path.Combine(where, item.File + ".part");
                void At(long bytes, string stage = "download") => report(new SetupProgress(i + 1, items.Count, item.Name, bytes, item.Size, stage));
                At(0);
                await fetcher.FetchAsync(item.Url, part, item.Size, b => At(b), cancel);
                At(item.Size, "check");
                if (!await HashIs(part, item.Sha256, cancel))
                {
                    TryDelete(part);                                   // not what was promised: not kept, not resumed
                    return new SetupResult(false, SetupProblem.BadChecksum, item.Id);
                }
                At(item.Size, "place");
                if (item.IsHelper) Unpack(part, where, item);
                else
                {
                    var target = Path.Combine(where, item.File);
                    File.Move(part, target, true);
                }
                TryDelete(part);
            }
            return SetupResult.Done;
        }
        catch (OperationCanceledException) { return new SetupResult(false, SetupProblem.Cancelled); }
        catch (SetupException e) { return new SetupResult(false, e.Problem, e.Message); }
        catch (IOException e) { return new SetupResult(false, SetupProblem.Write, e.Message); }
        catch (UnauthorizedAccessException e) { return new SetupResult(false, SetupProblem.Write, e.Message); }
    }

    static long FreeBytes(string folder)
    {
        try { return new DriveInfo(Path.GetPathRoot(Path.GetFullPath(folder))!).AvailableFreeSpace; }
        catch (Exception) { return -1; }                               // unknown: let it try
    }

    static async Task<bool> HashIs(string file, string expected, CancellationToken cancel)
    {
        await using var stream = new FileStream(file, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 16, true);
        var hash = await SHA256.HashDataAsync(stream, cancel);
        return Convert.ToHexString(hash).Equals(expected, StringComparison.OrdinalIgnoreCase);
    }

    /// <summary>Unpacks a helper zip flat into <paramref name="where"/>: only files (any folders in the zip are dropped, so nothing can
    /// land outside the folder), nothing if the program the item promises is not among them. Written beside first and moved in.</summary>
    static void Unpack(string zipFile, string where, SetupItem item)
    {
        var staging = Path.Combine(where, ".unpack");
        if (Directory.Exists(staging)) Directory.Delete(staging, true);
        Directory.CreateDirectory(staging);
        try
        {
            using (var zip = ZipFile.OpenRead(zipFile))
            {
                long total = 0;
                foreach (var entry in zip.Entries)
                {
                    var name = Path.GetFileName(entry.FullName);
                    if (name.Length == 0 || name.StartsWith('.')) continue;     // a folder entry
                    total += entry.Length;
                    if (total > MaxUnpacked) throw new SetupException(SetupProblem.BadArchive, "the zip unpacks to too much");
                    entry.ExtractToFile(Path.Combine(staging, name), true);
                }
            }
            if (!File.Exists(Path.Combine(staging, item.File))) throw new SetupException(SetupProblem.BadArchive, $"{item.File} is not in the zip");
            foreach (var file in Directory.EnumerateFiles(staging))
                File.Move(file, Path.Combine(where, Path.GetFileName(file)), true);
        }
        catch (InvalidDataException e) { throw new SetupException(SetupProblem.BadArchive, e.Message); }
        finally { try { Directory.Delete(staging, true); } catch (IOException) { } }
    }

    static void TryDelete(string file)
    {
        try { if (File.Exists(file)) File.Delete(file); } catch (IOException) { } catch (UnauthorizedAccessException) { }
    }
}
