using System;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text;
using System.Windows.Forms;

namespace WorkspaceDeckWatcher
{
    /// <summary>
    /// Event-driven Win32 foreground window & title change watcher.
    /// Uses SetWinEventHook (0% idle CPU, instant tab-switch detection across Chrome, Edge,
    /// Brave, Firefox, Vivaldi, Opera, Arc, Zen, and installed Google Workspace PWAs).
    /// Writes one compact JSON line per foreground change to UTF-8 stdout.
    /// </summary>
    internal static class Program
    {
        private const uint EVENT_SYSTEM_FOREGROUND = 0x0003;
        private const uint EVENT_OBJECT_NAMECHANGE = 0x800C;
        private const uint WINEVENT_OUTOFCONTEXT = 0x0000;
        private const uint WINEVENT_SKIPOWNPROCESS = 0x0002;
        private const int OBJID_WINDOW = 0;

        private delegate void WinEventDelegate(
            IntPtr hWinEventHook,
            uint eventType,
            IntPtr hwnd,
            int idObject,
            int idChild,
            uint dwEventThread,
            uint dwmsEventTime);

        [DllImport("user32.dll")]
        private static extern IntPtr SetWinEventHook(
            uint eventMin,
            uint eventMax,
            IntPtr hmodWinEventProc,
            WinEventDelegate lpfnWinEventProc,
            uint idProcess,
            uint idThread,
            uint dwFlags);

        [DllImport("user32.dll")]
        private static extern bool UnhookWinEvent(IntPtr hWinEventHook);

        [DllImport("user32.dll")]
        private static extern IntPtr GetForegroundWindow();

        [DllImport("user32.dll", CharSet = CharSet.Unicode)]
        private static extern int GetWindowText(IntPtr hWnd, StringBuilder text, int maxCount);

        [DllImport("user32.dll", CharSet = CharSet.Unicode)]
        private static extern int GetWindowTextLength(IntPtr hWnd);

        [DllImport("user32.dll")]
        private static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint processId);

        private static WinEventDelegate _hookDelegate;
        private static string _lastProc = "";
        private static string _lastTitle = "";

        [STAThread]
        private static void Main()
        {
            Console.OutputEncoding = new UTF8Encoding(false);

            // Emit current foreground window immediately on startup
            EmitForeground();

            _hookDelegate = OnWinEvent;
            IntPtr hookFg = SetWinEventHook(
                EVENT_SYSTEM_FOREGROUND,
                EVENT_SYSTEM_FOREGROUND,
                IntPtr.Zero,
                _hookDelegate,
                0,
                0,
                WINEVENT_OUTOFCONTEXT | WINEVENT_SKIPOWNPROCESS);

            IntPtr hookTitle = SetWinEventHook(
                EVENT_OBJECT_NAMECHANGE,
                EVENT_OBJECT_NAMECHANGE,
                IntPtr.Zero,
                _hookDelegate,
                0,
                0,
                WINEVENT_OUTOFCONTEXT | WINEVENT_SKIPOWNPROCESS);

            try
            {
                Application.Run();
            }
            finally
            {
                if (hookFg != IntPtr.Zero) UnhookWinEvent(hookFg);
                if (hookTitle != IntPtr.Zero) UnhookWinEvent(hookTitle);
            }
        }

        private static void OnWinEvent(
            IntPtr hWinEventHook,
            uint eventType,
            IntPtr hwnd,
            int idObject,
            int idChild,
            uint dwEventThread,
            uint dwmsEventTime)
        {
            if (eventType == EVENT_OBJECT_NAMECHANGE)
            {
                if (idObject != OBJID_WINDOW || hwnd == IntPtr.Zero) return;
                if (hwnd != GetForegroundWindow()) return;
            }
            EmitForeground();
        }

        private static void EmitForeground()
        {
            IntPtr hwnd = GetForegroundWindow();
            if (hwnd == IntPtr.Zero) return;

            int len = GetWindowTextLength(hwnd);
            string title = "";
            if (len > 0)
            {
                var sb = new StringBuilder(len + 1);
                GetWindowText(hwnd, sb, sb.Capacity);
                title = sb.ToString();
            }

            string procName = "";
            try
            {
                uint pid;
                GetWindowThreadProcessId(hwnd, out pid);
                if (pid != 0)
                {
                    using (var proc = Process.GetProcessById((int)pid))
                    {
                        procName = proc.ProcessName ?? "";
                    }
                }
            }
            catch
            {
                // Process may have exited or be protected
            }

            if (procName == _lastProc && title == _lastTitle) return;
            _lastProc = procName;
            _lastTitle = title;

            Console.WriteLine(
                "{\"process\":\"" + EscapeJson(procName) + "\",\"title\":\"" + EscapeJson(title) + "\"}"
            );
            Console.Out.Flush();
        }

        private static string EscapeJson(string s)
        {
            if (string.IsNullOrEmpty(s)) return "";
            var sb = new StringBuilder(s.Length + 8);
            foreach (char c in s)
            {
                switch (c)
                {
                    case '\\': sb.Append("\\\\"); break;
                    case '"':  sb.Append("\\\""); break;
                    case '\b': sb.Append("\\b"); break;
                    case '\f': sb.Append("\\f"); break;
                    case '\n': sb.Append("\\n"); break;
                    case '\r': sb.Append("\\r"); break;
                    case '\t': sb.Append("\\t"); break;
                    default:
                        if (c < 0x20)
                            sb.AppendFormat("\\u{0:x4}", (int)c);
                        else
                            sb.Append(c);
                        break;
                }
            }
            return sb.ToString();
        }
    }
}
