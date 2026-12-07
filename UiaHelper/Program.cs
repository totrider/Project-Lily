using System.IO;
using System.Globalization;
using System.Runtime.InteropServices;
using System.Text;
using System.Windows.Automation;

// LilyUia: answers "where are the parts of this window?" for the game.
//
// One request per line on standard input:   <window handle as a number>
// The answer on standard output:            E <kind> <left> <top> <width> <height>     (one per element, desktop pixels)
//                                           END <window handle>
//
// Only the kind of an element (button, edit, group, ...) and its rectangle are read: never a name, a value or any text.
// Lists, tables and text fields are not looked into at all. For the taskbar itself small parts are told too (its buttons). The helper ends when its input closes (the game went away).

internal static class Program
{
    const int MaxDepth = 18;
    const int MaxNodes = 4000;
    const int MinWidth = 100;
    const int MinHeight = 16;

    // what is inside these is content (messages, rows, typed text), not layout: never entered
    static readonly HashSet<ControlType> Closed = new()
    {
        ControlType.List, ControlType.Tree, ControlType.DataGrid, ControlType.Table, ControlType.Edit, ControlType.ComboBox, ControlType.Menu,
    };

    [DllImport("user32.dll")] static extern bool SetProcessDpiAwarenessContext(IntPtr value);
    [DllImport("user32.dll")] static extern bool IsWindow(IntPtr hwnd);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetClassNameW(IntPtr hwnd, StringBuilder text, int max);

    // The taskbar's parts are small (a button per program, the tray's icons): there, everything down to this size is told.
    const int TaskbarMinSize = 6;
    static int _minWidth = MinWidth, _minHeight = MinHeight;

    static bool IsTaskbar(IntPtr hwnd)
    {
        var cls = new StringBuilder(64);
        GetClassNameW(hwnd, cls, cls.Capacity);
        return cls.ToString() is "Shell_TrayWnd" or "Shell_SecondaryTrayWnd";
    }

    [STAThread]
    static void Main()
    {
        SetProcessDpiAwarenessContext(new IntPtr(-4));        // per monitor: rectangles in real desktop pixels, as the game sees them
        var input = new StreamReader(Console.OpenStandardInput(), Encoding.UTF8);
        var output = new StreamWriter(Console.OpenStandardOutput(), new UTF8Encoding(false)) { AutoFlush = false, NewLine = "\n" };
        string? line;
        while ((line = input.ReadLine()) != null)
        {
            if (!long.TryParse(line.Trim(), NumberStyles.Integer, CultureInfo.InvariantCulture, out var handle)) continue;
            try
            {
                var hwnd = new IntPtr(handle);
                if (IsWindow(hwnd))
                {
                    var taskbar = IsTaskbar(hwnd);
                    _minWidth = taskbar ? TaskbarMinSize : MinWidth;
                    _minHeight = taskbar ? TaskbarMinSize : MinHeight;
                    var count = 0;
                    Walk(AutomationElement.FromHandle(hwnd), 0, output, ref count);
                }
            }
            catch { /* the window went away mid-look, or the program does not answer: the answer is just shorter */ }
            output.Write("END ");
            output.Write(handle.ToString(CultureInfo.InvariantCulture));
            output.Write('\n');
            output.Flush();
        }
    }

    static void Walk(AutomationElement element, int depth, StreamWriter output, ref int count)
    {
        if (depth > MaxDepth || count >= MaxNodes) return;
        var walker = TreeWalker.ControlViewWalker;
        AutomationElement? child;
        try { child = walker.GetFirstChild(element); } catch { return; }
        while (child != null && count < MaxNodes)
        {
            count++;
            try
            {
                var current = child.Current;
                var type = current.ControlType;
                var r = current.BoundingRectangle;
                if (!r.IsEmpty && r.Width >= _minWidth && r.Height >= _minHeight && !current.IsOffscreen)
                {
                    var kind = type.ProgrammaticName.Replace("ControlType.", "").ToLowerInvariant();
                    output.Write(string.Create(CultureInfo.InvariantCulture, $"E {kind} {(int)r.Left} {(int)r.Top} {(int)r.Width} {(int)r.Height}\n"));
                }
                if (!Closed.Contains(type)) Walk(child, depth + 1, output, ref count);
            }
            catch { /* an element that vanished while we looked */ }
            try { child = walker.GetNextSibling(child); } catch { child = null; }
        }
    }
}
