using System.Diagnostics;
using System.Runtime.InteropServices;

namespace LilyLauncher;

/// <summary>
/// Pin this to the taskbar. Click it and it (1) builds the project so the newest code runs, (2) starts the game from the project
/// folder. Extra arguments are passed to the game (for example --screen=1 --debug). "--nobuild" skips the build.
///
/// It finds the project by walking up from its own folder to project.godot. Where Godot is comes from Lily.launch.cfg next to the
/// exe ("godot=C:\path\to\Godot.exe", a local file that is not part of the repository) or the GODOT_EXE environment variable.
/// </summary>
static class Launcher
{
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    static extern int MessageBoxW(IntPtr hwnd, string text, string caption, uint type);

    static void Tell(string text) => MessageBoxW(IntPtr.Zero, text, "Lily", 0x10);   // MB_ICONERROR

    static int Main(string[] args)
    {
        var here = AppContext.BaseDirectory;
        var project = Up(here, "project.godot");
        if (project == null) { Tell("Could not find project.godot above\n" + here); return 1; }

        var godot = ReadSetting(Path.Combine(here, "Lily.launch.cfg"), "godot") ?? Environment.GetEnvironmentVariable("GODOT_EXE");
        if (godot == null || !File.Exists(godot))
        {
            Tell("Godot was not found. Create Lily.launch.cfg next to this exe with one line:\n\ngodot=C:\\path\\to\\Godot_v4.7.2-stable_mono_win64.exe");
            return 1;
        }

        var passThrough = args.Where(a => a != "--nobuild").ToList();
        if (!args.Contains("--nobuild"))
        {
            var build = Process.Start(new ProcessStartInfo("dotnet", "build Lily.csproj --nologo -v q")
            {
                WorkingDirectory = project, CreateNoWindow = true, UseShellExecute = false,
                RedirectStandardOutput = true, RedirectStandardError = true,
            })!;
            var output = build.StandardOutput.ReadToEndAsync();
            var errors = build.StandardError.ReadToEndAsync();
            build.WaitForExit();
            if (build.ExitCode != 0)
            {
                var lines = (output.Result + "\n" + errors.Result).Split('\n').Where(l => l.Contains("error")).Distinct().Take(12);
                Tell("The build failed, so she was not started:\n\n" + string.Join("\n", lines));
                return 1;
            }
        }

        var start = new ProcessStartInfo(godot) { WorkingDirectory = project, UseShellExecute = false };
        start.ArgumentList.Add("--path");
        start.ArgumentList.Add(project);
        if (passThrough.Count > 0)
        {
            start.ArgumentList.Add("--");
            foreach (var a in passThrough) start.ArgumentList.Add(a);
        }
        Process.Start(start);
        return 0;
    }

    static string? Up(string from, string file)
    {
        for (var d = new DirectoryInfo(from); d != null; d = d.Parent)
            if (File.Exists(Path.Combine(d.FullName, file))) return d.FullName;
        return null;
    }

    static string? ReadSetting(string path, string key)
    {
        if (!File.Exists(path)) return null;
        foreach (var line in File.ReadAllLines(path))
        {
            var i = line.IndexOf('=');
            if (i > 0 && line[..i].Trim() == key) return line[(i + 1)..].Trim().Trim('"');
        }
        return null;
    }
}
