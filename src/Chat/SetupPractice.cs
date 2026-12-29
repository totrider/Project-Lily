using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Security.Cryptography;
using System.Threading;
using System.Threading.Tasks;

namespace Lily.Chat;

/// <summary>
/// A practice run of the setup wizard: the real sheet with the real names and sizes, but the "download" is a few pretend
/// seconds and tiny stand-in files. Everything lands in a throw-away folder of its own, whatever folder is chosen on the
/// sheet, and the user's chat settings and the running model are not touched. Stop and going on work as in the real one.
/// </summary>
public sealed class PracticeFetcher : IFileFetcher
{
    /// <summary>How long each file pretends to take.</summary>
    public double SecondsPerFile = 8;

    readonly Dictionary<string, byte[]> _files = new();
    readonly Dictionary<string, int> _done = new();          // steps already "arrived", so that Stop keeps them
    const int Steps = 80;

    /// <summary>Stand-ins for these items: the same names and sizes on the sheet, with checksums of the tiny files.</summary>
    public SetupItem[] StandIns(IEnumerable<SetupItem> real) => real.Select(item =>
    {
        var bytes = item.IsHelper ? Zip("practice.txt") : new byte[] { 1, 2, 3, 4 };
        _files[item.Url] = bytes;
        return item with { File = item.IsHelper ? "practice.txt" : item.File, Sha256 = Convert.ToHexString(SHA256.HashData(bytes)) };
    }).ToArray();

    public async Task FetchAsync(string url, string partFile, long expectedSize, Action<long> progress, CancellationToken cancel)
    {
        for (var step = _done.GetValueOrDefault(url); step < Steps; step++)
        {
            await Task.Delay(TimeSpan.FromSeconds(SecondsPerFile / Steps), cancel);
            _done[url] = step + 1;
            progress(expectedSize * (step + 1) / Steps);
        }
        await File.WriteAllBytesAsync(partFile, _files[url], cancel);
        _done.Remove(url);
    }

    static byte[] Zip(string name)
    {
        using var memory = new MemoryStream();
        using (var zip = new ZipArchive(memory, ZipArchiveMode.Create, true))
        using (var writer = new StreamWriter(zip.CreateEntry(name).Open()))
            writer.Write("a stand-in for the practice run");
        return memory.ToArray();
    }
}
