using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;

// [LAW:effects-at-boundaries] All console and pseudoconsole effects are confined to
// fresh child sessions created by this collector; the workflow shell handles are read only.
public static class NativeHost
{
    const int STD_INPUT_HANDLE = -10;
    const int STD_OUTPUT_HANDLE = -11;
    const int STD_ERROR_HANDLE = -12;
    const uint CREATE_NEW_CONSOLE = 0x00000010;
    const uint EXTENDED_STARTUPINFO_PRESENT = 0x00080000;
    const uint CREATE_UNICODE_ENVIRONMENT = 0x00000400;
    const uint PROC_THREAD_ATTRIBUTE_PSEUDOCONSOLE = 0x00020016;
    const uint GENERIC_READ = 0x80000000;
    const uint GENERIC_WRITE = 0x40000000;
    const uint FILE_SHARE_READ = 1;
    const uint FILE_SHARE_WRITE = 2;
    const uint OPEN_EXISTING = 3;
    const uint HANDLE_FLAG_INHERIT = 1;
    const uint WAIT_OBJECT_0 = 0;
    const uint WAIT_TIMEOUT = 0x00000102;
    const uint INFINITE = 0xffffffff;
    const uint ENABLE_PROCESSED_INPUT = 0x0001;
    const uint ENABLE_LINE_INPUT = 0x0002;
    const uint ENABLE_ECHO_INPUT = 0x0004;
    const uint ENABLE_VIRTUAL_TERMINAL_INPUT = 0x0200;
    const uint ENABLE_PROCESSED_OUTPUT = 0x0001;
    const uint ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004;
    const uint ENABLE_LVB_GRID_WORLDWIDE = 0x0010;
    const uint KEY_EVENT = 1;
    const uint KEY_EVENT_KEY_DOWN = 1;

    [StructLayout(LayoutKind.Sequential)]
    struct COORD { public short X; public short Y; public COORD(short x, short y) { X = x; Y = y; } }
    [StructLayout(LayoutKind.Sequential)]
    struct SMALL_RECT { public short Left; public short Top; public short Right; public short Bottom; }
    [StructLayout(LayoutKind.Sequential)]
    struct CONSOLE_SCREEN_BUFFER_INFO
    {
        public COORD dwSize;
        public COORD dwCursorPosition;
        public ushort wAttributes;
        public SMALL_RECT srWindow;
        public COORD dwMaximumWindowSize;
    }
    [StructLayout(LayoutKind.Sequential)]
    struct KEY_EVENT_RECORD
    {
        [MarshalAs(UnmanagedType.Bool)] public bool bKeyDown;
        public ushort wRepeatCount;
        public ushort wVirtualKeyCode;
        public ushort wVirtualScanCode;
        public char UnicodeChar;
        public uint dwControlKeyState;
    }
    [StructLayout(LayoutKind.Explicit)]
    struct INPUT_RECORD_UNION { [FieldOffset(0)] public KEY_EVENT_RECORD KeyEvent; }
    [StructLayout(LayoutKind.Sequential)]
    struct INPUT_RECORD { public ushort EventType; public INPUT_RECORD_UNION Event; }
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct STARTUPINFO
    {
        public int cb;
        public string lpReserved;
        public string lpDesktop;
        public string lpTitle;
        public uint dwX, dwY, dwXSize, dwYSize, dwXCountChars, dwYCountChars, dwFillAttribute, dwFlags;
        public ushort wShowWindow, cbReserved2;
        public IntPtr lpReserved2, hStdInput, hStdOutput, hStdError;
    }
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct STARTUPINFOEX { public STARTUPINFO StartupInfo; public IntPtr lpAttributeList; }
    [StructLayout(LayoutKind.Sequential)]
    struct PROCESS_INFORMATION { public IntPtr hProcess, hThread; public uint dwProcessId, dwThreadId; }
    [StructLayout(LayoutKind.Sequential)]
    struct SECURITY_ATTRIBUTES { public int nLength; public IntPtr lpSecurityDescriptor; public int bInheritHandle; }
    [StructLayout(LayoutKind.Sequential)]
    struct RECT { public int Left, Top, Right, Bottom; }

    [DllImport("kernel32.dll", SetLastError = true)] static extern bool GetConsoleMode(IntPtr h, out uint mode);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool SetConsoleMode(IntPtr h, uint mode);
    [DllImport("kernel32.dll", SetLastError = true)] static extern IntPtr GetStdHandle(int which);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool GetConsoleScreenBufferInfo(IntPtr h, out CONSOLE_SCREEN_BUFFER_INFO info);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool SetConsoleScreenBufferSize(IntPtr h, COORD size);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool SetConsoleWindowInfo(IntPtr h, bool absolute, ref SMALL_RECT rect);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool ReadConsoleOutputCharacterW(IntPtr h, StringBuilder chars, uint length, COORD at, out uint read);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool ReadConsoleOutputAttribute(IntPtr h, [Out] ushort[] attrs, uint length, COORD at, out uint read);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool ReadConsoleInputW(IntPtr h, [Out] INPUT_RECORD[] records, uint length, out uint read);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool WriteConsoleInputW(IntPtr h, INPUT_RECORD[] records, uint length, out uint written);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool WriteFile(IntPtr h, byte[] bytes, uint length, out uint written, IntPtr overlapped);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool ReadFile(IntPtr h, [Out] byte[] bytes, uint length, out uint read, IntPtr overlapped);
    [DllImport("kernel32.dll", SetLastError = true)] static extern uint WaitForSingleObject(IntPtr h, uint milliseconds);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool CreatePipe(out IntPtr read, out IntPtr write, ref SECURITY_ATTRIBUTES attrs, uint size);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool SetHandleInformation(IntPtr h, uint mask, uint flags);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool PeekNamedPipe(IntPtr h, IntPtr buffer, uint size, IntPtr read, out uint available, IntPtr left);
    [DllImport("kernel32.dll", SetLastError = true)] static extern int CreatePseudoConsole(COORD size, IntPtr input, IntPtr output, uint flags, out IntPtr console);
    [DllImport("kernel32.dll", SetLastError = true)] static extern int ResizePseudoConsole(IntPtr console, COORD size);
    [DllImport("kernel32.dll")] static extern void ClosePseudoConsole(IntPtr console);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool InitializeProcThreadAttributeList(IntPtr list, int count, int flags, ref IntPtr bytes);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool UpdateProcThreadAttribute(IntPtr list, uint flags, IntPtr attribute, IntPtr value, IntPtr size, IntPtr previous, IntPtr returned);
    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern bool CreateProcessW(string app, StringBuilder command, IntPtr procAttr, IntPtr threadAttr, bool inherit,
        uint flags, IntPtr env, string cwd, ref STARTUPINFOEX startup, out PROCESS_INFORMATION process);
    [DllImport("kernel32.dll", EntryPoint = "CreateProcessW", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern bool CreateProcessSimpleW(string app, StringBuilder command, IntPtr procAttr, IntPtr threadAttr, bool inherit,
        uint flags, IntPtr env, string cwd, ref STARTUPINFO startup, out PROCESS_INFORMATION process);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool GetExitCodeProcess(IntPtr process, out uint code);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool TerminateProcess(IntPtr process, uint code);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool CloseHandle(IntPtr h);
    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)] static extern IntPtr CreateFileW(string name, uint access, uint share, IntPtr security, uint creation, uint flags, IntPtr template);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool GetConsoleScreenBufferInfoEx(IntPtr h, IntPtr info);
    [DllImport("kernel32.dll")] static extern IntPtr GetConsoleWindow();
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool GetWindowRect(IntPtr hwnd, out RECT rect);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr hwnd);
    [DllImport("user32.dll", SetLastError = true)] static extern bool SetForegroundWindow(IntPtr hwnd);
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll", SetLastError = true)] static extern bool PostMessageW(IntPtr hwnd, uint message, IntPtr wparam, IntPtr lparam);
    [DllImport("user32.dll", SetLastError = true)] static extern uint SendInput(uint count, INPUT[] inputs, int size);
    [DllImport("user32.dll")] static extern short VkKeyScanW(char ch);
    [DllImport("user32.dll")] static extern uint MapVirtualKeyW(uint code, uint mapType);
    [DllImport("user32.dll", CharSet = CharSet.Unicode, SetLastError = true)] static extern int GetWindowTextW(IntPtr hwnd, StringBuilder text, int maxCount);
    [DllImport("user32.dll")] static extern bool EnumWindows(EnumWindowsProc callback, IntPtr parameter);
    delegate bool EnumWindowsProc(IntPtr hwnd, IntPtr parameter);
    [StructLayout(LayoutKind.Sequential)] struct INPUT { public uint type; public INPUT_UNION data; }
    [StructLayout(LayoutKind.Explicit)] struct INPUT_UNION { [FieldOffset(0)] public KEYBDINPUT keyboard; }
    [StructLayout(LayoutKind.Sequential)] struct KEYBDINPUT { public ushort virtualKey, scanCode; public uint flags, time; public IntPtr extraInfo; }
    const uint INPUT_KEYBOARD = 1, KEYEVENTF_KEYUP = 0x0002, WM_CLOSE = 0x0010;
    [DllImport("user32.dll", SetLastError = true)] static extern uint GetWindowThreadProcessId(IntPtr hwnd, out uint processId);
    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)] static extern bool QueryFullProcessImageNameW(IntPtr process, uint flags, StringBuilder path, ref uint size);
    [DllImport("kernel32.dll", SetLastError = true)] static extern IntPtr OpenProcess(uint access, bool inherit, uint pid);
    [DllImport("kernel32.dll")] static extern uint GetLastError();
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool AllocConsole();
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool FreeConsole();

    static Dictionary<string, object> Handle(IntPtr value)
    {
        uint mode = 0;
        bool ok = value != IntPtr.Zero && GetConsoleMode(value, out mode);
        var result = new Dictionary<string, object>();
        result["get_console_mode"] = ok;
        result["mode_flags"] = ok ? (object)mode : null;
        result["error_code"] = ok ? (object)null : Marshal.GetLastWin32Error();
        return result;
    }

    public static Dictionary<string, object> ObserveProcessHandles()
    {
        return new Dictionary<string, object> {
            ["stdin"] = Handle(GetStdHandle(STD_INPUT_HANDLE)),
            ["stdout"] = Handle(GetStdHandle(STD_OUTPUT_HANDLE)),
            ["stderr"] = Handle(GetStdHandle(STD_ERROR_HANDLE))
        };
    }

    static Dictionary<string, object> Cells(IntPtr h)
    {
        CONSOLE_SCREEN_BUFFER_INFO info;
        if (h == IntPtr.Zero || !GetConsoleScreenBufferInfo(h, out info)) return null;
        return new Dictionary<string, object> {
            ["buffer_columns"] = info.dwSize.X,
            ["buffer_rows"] = info.dwSize.Y,
            ["window_columns"] = info.srWindow.Right - info.srWindow.Left + 1,
            ["window_rows"] = info.srWindow.Bottom - info.srWindow.Top + 1,
            ["cursor_column"] = info.dwCursorPosition.X,
            ["cursor_row"] = info.dwCursorPosition.Y
        };
    }

    static Dictionary<string, object> Window(IntPtr h)
    {
        var result = new Dictionary<string, object> { ["available"] = h != IntPtr.Zero };
        if (h == IntPtr.Zero) return result;
        RECT rect;
        result["visible"] = IsWindowVisible(h);
        if (!GetWindowRect(h, out rect)) {
            result["geometry_status"] = "failed_setup";
            result["error_code"] = Marshal.GetLastWin32Error();
            return result;
        }
        result["geometry_status"] = "observed";
        result["screen_left"] = rect.Left;
        result["screen_top"] = rect.Top;
        result["pixel_width"] = rect.Right - rect.Left;
        result["pixel_height"] = rect.Bottom - rect.Top;
        uint pid;
        GetWindowThreadProcessId(h, out pid);
        IntPtr process = OpenProcess(0x1000, false, pid);
        if (process != IntPtr.Zero) {
            try {
                var path = new StringBuilder(1024);
                uint size = (uint)path.Capacity;
                if (QueryFullProcessImageNameW(process, 0, path, ref size)) {
                    string basename = Path.GetFileName(path.ToString());
                    result["serving_process"] = basename;
                    try { result["serving_process_version"] = FileVersionInfo.GetVersionInfo(path.ToString()).FileVersion; }
                    catch { result["serving_process_version"] = null; }
                }
            }
            finally { CloseHandle(process); }
        }
        return result;
    }

    static Dictionary<string, object> ReadControlSample(IntPtr output)
    {
        byte[] bytes = Encoding.ASCII.GetBytes("\u001b[31mC8_A2_CELL\u001b[0m");
        uint written;
        bool writeOk = WriteFile(output, bytes, (uint)bytes.Length, out written, IntPtr.Zero);
        var result = new Dictionary<string, object> {
            ["stimulus_hex"] = BitConverter.ToString(bytes).Replace("-", "").ToLowerInvariant(),
            ["write_status"] = writeOk && written == bytes.Length ? "observed" : "failed_setup",
            ["written_bytes"] = written
        };
        var text = new StringBuilder(32);
        uint read;
        bool textOk = ReadConsoleOutputCharacterW(output, text, 16, new COORD(0, 0), out read);
        ushort[] attrs = new ushort[16];
        uint attrRead;
        bool attrOk = ReadConsoleOutputAttribute(output, attrs, 16, new COORD(0, 0), out attrRead);
        result["screen_text"] = textOk ? text.ToString(0, (int)read).TrimEnd('\0') : null;
        result["screen_attributes"] = attrOk ? attrs : null;
        result["surface_status"] = textOk && attrOk ? "observed" : "failed_setup";
        return result;
    }

    static Dictionary<string, object> ReadInput(IntPtr input, int timeoutMs)
    {
        uint waited = WaitForSingleObject(input, (uint)timeoutMs);
        if (waited == WAIT_TIMEOUT) return new Dictionary<string, object> { ["status"] = "silent", ["response_hex"] = "" };
        if (waited != WAIT_OBJECT_0) return new Dictionary<string, object> { ["status"] = "failed_setup", ["error_code"] = Marshal.GetLastWin32Error() };
        byte[] data = new byte[4096];
        uint count;
        bool ok = ReadFile(input, data, (uint)data.Length, out count, IntPtr.Zero);
        return new Dictionary<string, object> {
            ["status"] = ok && count > 0 ? "observed" : "failed_setup",
            ["response_hex"] = ok ? BitConverter.ToString(data, 0, (int)count).Replace("-", "").ToLowerInvariant() : "",
            ["error_code"] = ok ? (object)null : Marshal.GetLastWin32Error()
        };
    }

    public static Dictionary<string, object> CaptureCurrentConsole(string outputFile)
    {
        var result = new Dictionary<string, object> {
            ["case"] = "windows-new-console",
            ["status"] = "failed_setup",
            ["input_events"] = new Dictionary<string, object> { ["status"] = "not_attempted" },
            ["queries"] = new Dictionary<string, object>(),
            ["cleanup"] = new Dictionary<string, object> { ["status"] = "not_started" }
        };
        IntPtr input = CreateFileW("CONIN$", GENERIC_READ | GENERIC_WRITE, FILE_SHARE_READ | FILE_SHARE_WRITE, IntPtr.Zero, OPEN_EXISTING, 0, IntPtr.Zero);
        IntPtr output = CreateFileW("CONOUT$", GENERIC_READ | GENERIC_WRITE, FILE_SHARE_READ | FILE_SHARE_WRITE, IntPtr.Zero, OPEN_EXISTING, 0, IntPtr.Zero);
        if (input == new IntPtr(-1) || output == new IntPtr(-1)) {
            result["error_code"] = Marshal.GetLastWin32Error();
            return result;
        }
        uint inBefore, outBefore;
        bool inModeOk = GetConsoleMode(input, out inBefore);
        bool outModeOk = GetConsoleMode(output, out outBefore);
        if (!inModeOk || !outModeOk) {
            result["error_code"] = Marshal.GetLastWin32Error();
            CloseHandle(input); CloseHandle(output);
            return result;
        }
        result["status"] = "observed";
        result["handles"] = new Dictionary<string, object> {
            ["stdin"] = Handle(GetStdHandle(STD_INPUT_HANDLE)),
            ["stdout"] = Handle(GetStdHandle(STD_OUTPUT_HANDLE)),
            ["stderr"] = Handle(GetStdHandle(STD_ERROR_HANDLE)),
            ["console_input"] = Handle(input), ["console_output"] = Handle(output)
        };
        result["dimensions_before"] = Cells(output);
        IntPtr hwnd = GetConsoleWindow();
        result["window"] = Window(hwnd);
        var queryResults = (Dictionary<string, object>)result["queries"];
        uint inChanged = inBefore | ENABLE_VIRTUAL_TERMINAL_INPUT;
        uint outChanged = outBefore | ENABLE_VIRTUAL_TERMINAL_PROCESSING | ENABLE_PROCESSED_OUTPUT | ENABLE_LVB_GRID_WORLDWIDE;
        bool inSet = SetConsoleMode(input, inChanged);
        bool outSet = SetConsoleMode(output, outChanged);
        result["control_sample"] = outSet ? ReadControlSample(output) : new Dictionary<string, object> { ["surface_status"] = "failed_setup", ["reason"] = "vt_mode_unavailable" };
        result["mode_experiment"] = new Dictionary<string, object> {
            ["input_before"] = inBefore, ["output_before"] = outBefore,
            ["input_set_succeeded"] = inSet, ["output_set_succeeded"] = outSet
        };
        if (inSet && outSet) {
            string[] labels = { "cursor_position", "device_attributes", "terminal_version", "foreground_color", "background_color", "unknown_private" };
            string[] hex = { "1b5b366e", "1b5b63", "1b5b3e71", "1b5d31303b3f1b5c", "1b5d31313b3f1b5c", "1b5d3939393b43382d636f6e74726f6c1b5c" };
            for (int i = 0; i < labels.Length; i++) {
                byte[] stimulus = new byte[hex[i].Length / 2];
                for (int j = 0; j < stimulus.Length; j++) stimulus[j] = Convert.ToByte(hex[i].Substring(j * 2, 2), 16);
                uint written;
                var started = Stopwatch.GetTimestamp();
                bool wrote = WriteFile(output, stimulus, (uint)stimulus.Length, out written, IntPtr.Zero);
                var observed = wrote && written == stimulus.Length ? ReadInput(input, 250) : new Dictionary<string, object> { ["status"] = "invalid_control", ["response_hex"] = "" };
                observed["stimulus_hex"] = hex[i];
                observed["elapsed_ticks"] = Stopwatch.GetTimestamp() - started;
                queryResults[labels[i]] = observed;
            }
        } else {
            foreach (string label in new[] { "cursor_position", "device_attributes", "terminal_version", "foreground_color", "background_color", "unknown_private" })
                queryResults[label] = new Dictionary<string, object> { ["status"] = "failed_setup", ["reason"] = "mode_change_failed" };
        }

        // Synthetic input is injected only into this new console's input buffer.
        var key = new INPUT_RECORD[1];
        key[0].EventType = (ushort)KEY_EVENT;
        key[0].Event.KeyEvent = new KEY_EVENT_RECORD { bKeyDown = true, wRepeatCount = 1, wVirtualKeyCode = 88, wVirtualScanCode = 0x2d, UnicodeChar = 'x', dwControlKeyState = 0 };
        uint injected;
        bool injectOk = WriteConsoleInputW(input, key, 1, out injected);
        var received = new INPUT_RECORD[1];
        uint receivedCount = 0;
        bool receiveOk = false;
        bool matchingEvent = false;
        var inputDeadline = Stopwatch.GetTimestamp() + Stopwatch.Frequency;
        while (injectOk && Stopwatch.GetTimestamp() < inputDeadline && !matchingEvent) {
            uint waited = WaitForSingleObject(input, 50);
            if (waited != WAIT_OBJECT_0) continue;
            if (!ReadConsoleInputW(input, received, 1, out receivedCount) || receivedCount != 1) break;
            receiveOk = true;
            matchingEvent = received[0].EventType == KEY_EVENT && received[0].Event.KeyEvent.bKeyDown && received[0].Event.KeyEvent.UnicodeChar == 'x';
        }
        result["input_events"] = new Dictionary<string, object> {
            ["status"] = injectOk && matchingEvent ? "observed" : "failed_setup",
            ["stimulus_hex"] = "78", ["response_hex"] = matchingEvent ? "78" : "",
            ["nonmatching_events_skipped"] = receiveOk && !matchingEvent,
            ["synthetic_console_api_event"] = true
        };

        uint currentIn, currentOut;
        bool readIn = GetConsoleMode(input, out currentIn);
        bool readOut = GetConsoleMode(output, out currentOut);
        bool restoreIn = SetConsoleMode(input, inBefore);
        bool restoreOut = SetConsoleMode(output, outBefore);
        uint afterIn, afterOut;
        bool verifiedIn = GetConsoleMode(input, out afterIn) && afterIn == inBefore;
        bool verifiedOut = GetConsoleMode(output, out afterOut) && afterOut == outBefore;
        result["mode_restoration"] = new Dictionary<string, object> {
            ["input_before"] = inBefore, ["output_before"] = outBefore,
            ["input_during"] = readIn ? (object)currentIn : null, ["output_during"] = readOut ? (object)currentOut : null,
            ["input_restore_call"] = restoreIn, ["output_restore_call"] = restoreOut,
            ["input_after"] = verifiedIn ? (object)afterIn : null, ["output_after"] = verifiedOut ? (object)afterOut : null,
            ["exactly_restored"] = verifiedIn && verifiedOut
        };
        result["dimensions_after"] = Cells(output);
        result["cleanup"] = new Dictionary<string, object> { ["status"] = verifiedIn && verifiedOut ? "completed" : "failed", ["handles_closed"] = true };
        if (!verifiedIn || !verifiedOut) result["status"] = "invalid_control";
        CloseHandle(input); CloseHandle(output);
        return result;
    }

    public static Dictionary<string, object> CaptureWindowsConPtyChild(string readyFile)
    {
        var result = new Dictionary<string, object> {
            ["case"] = "windows-child-conpty", ["status"] = "failed_setup",
            ["queries"] = new Dictionary<string, object>(),
            ["cleanup"] = new Dictionary<string, object> { ["status"] = "not_started" }
        };
        IntPtr input = GetStdHandle(STD_INPUT_HANDLE), output = GetStdHandle(STD_OUTPUT_HANDLE), error = GetStdHandle(STD_ERROR_HANDLE);
        result["handles"] = new Dictionary<string, object> {
            ["stdin"] = Handle(input), ["stdout"] = Handle(output), ["stderr"] = Handle(error)
        };
        uint inputBefore, outputBefore, errorBefore;
        bool inputModeOk = GetConsoleMode(input, out inputBefore);
        bool outputModeOk = GetConsoleMode(output, out outputBefore);
        bool errorModeOk = GetConsoleMode(error, out errorBefore);
        result["dimensions_before"] = Cells(output);
        if (!inputModeOk || !outputModeOk) {
            result["status"] = "failed_setup";
            result["mode_error_code"] = Marshal.GetLastWin32Error();
            result["cleanup"] = new Dictionary<string, object> { ["status"] = "not_applicable" };
            return result;
        }
        uint inputChanged = inputBefore | ENABLE_VIRTUAL_TERMINAL_INPUT;
        uint outputChanged = outputBefore | ENABLE_VIRTUAL_TERMINAL_PROCESSING | ENABLE_PROCESSED_OUTPUT;
        bool setInput = SetConsoleMode(input, inputChanged);
        bool setOutput = SetConsoleMode(output, outputChanged);
        result["mode_experiment"] = new Dictionary<string, object> {
            ["input_before"] = inputBefore, ["output_before"] = outputBefore,
            ["stderr_get_console_mode"] = errorModeOk,
            ["stderr_mode_flags"] = errorModeOk ? (object)errorBefore : null,
            ["input_set_succeeded"] = setInput, ["output_set_succeeded"] = setOutput
        };
        if (!setInput || !setOutput) {
            result["status"] = "failed_setup";
            bool restoreInput = !setInput || SetConsoleMode(input, inputBefore);
            bool restoreOutput = !setOutput || SetConsoleMode(output, outputBefore);
            uint afterInput = 0, afterOutput = 0;
            bool exact = restoreInput && restoreOutput && GetConsoleMode(input, out afterInput) && afterInput == inputBefore &&
                GetConsoleMode(output, out afterOutput) && afterOutput == outputBefore;
            result["cleanup"] = new Dictionary<string, object> { ["status"] = exact ? "completed" : "failed", ["modes_restored"] = exact };
            return result;
        }
        string[] labels = { "cursor_position", "device_attributes", "terminal_version", "foreground_color", "background_color", "unknown_private" };
        string[] hex = { "1b5b366e", "1b5b63", "1b5b3e71", "1b5d31303b3f1b5c", "1b5d31313b3f1b5c", "1b5d3939393b43382d636f6e74726f6c1b5c" };
        var queries = (Dictionary<string, object>)result["queries"];
        try {
            for (int i = 0; i < labels.Length; i++) {
                byte[] stimulus = new byte[hex[i].Length / 2];
                for (int j = 0; j < stimulus.Length; j++) stimulus[j] = Convert.ToByte(hex[i].Substring(j * 2, 2), 16);
                uint written;
                long started = Stopwatch.GetTimestamp();
                bool wrote = WriteFile(output, stimulus, (uint)stimulus.Length, out written, IntPtr.Zero);
                var observation = wrote && written == stimulus.Length ? ReadInput(input, 250) : new Dictionary<string, object> { ["status"] = "invalid_control", ["response_hex"] = "" };
                observation["stimulus_hex"] = hex[i];
                observation["elapsed_ticks"] = Stopwatch.GetTimestamp() - started;
                queries[labels[i]] = observation;
            }
            byte[] style = Encoding.UTF8.GetBytes("\u001b]0;C8_WINDOWS_CHILD\u0007\u001b[H\u001b[2J\u001b[48;2;27;77;115m    \u001b[0m \u001b[38;2;250;190;70mC8_FG\u001b[0m \u001b]8;;https://example.org/c8\u001b\\C8_LINK\u001b]8;;\u001b\\\r\nC8_INPUT_READY\r\n");
            uint styleWritten;
            bool styleOk = WriteFile(output, style, (uint)style.Length, out styleWritten, IntPtr.Zero);
            result["visual_stimulus_hex"] = BitConverter.ToString(style).Replace("-", "").ToLowerInvariant();
            result["visual_stimulus_status"] = styleOk && styleWritten == style.Length ? "observed" : "failed_setup";
            if (styleOk && styleWritten == style.Length && !String.IsNullOrEmpty(readyFile)) {
                File.WriteAllText(readyFile, "ready\n", new UTF8Encoding(false));
            }
            var inputResult = ReadInput(input, 5000);
            result["input"] = new Dictionary<string, object> {
                ["status"] = inputResult["status"], ["stimulus_hex"] = "78",
                ["response_hex"] = inputResult["response_hex"], ["synthetic_input_source"] = "ConPTY host harness"
            };
            result["dimensions_after"] = Cells(output);
            uint inputAfter = 0, outputAfter = 0;
            bool restoredIn = SetConsoleMode(input, inputBefore) && GetConsoleMode(input, out inputAfter) && inputAfter == inputBefore;
            bool restoredOut = SetConsoleMode(output, outputBefore) && GetConsoleMode(output, out outputAfter) && outputAfter == outputBefore;
            result["mode_restoration"] = new Dictionary<string, object> {
                ["input_after"] = restoredIn ? (object)inputAfter : null,
                ["output_after"] = restoredOut ? (object)outputAfter : null,
                ["exactly_restored"] = restoredIn && restoredOut
            };
            result["status"] = styleOk && inputResult["status"].ToString() == "observed" && restoredIn && restoredOut ? "observed" : "invalid_control";
            result["cleanup"] = new Dictionary<string, object> { ["status"] = restoredIn && restoredOut ? "completed" : "failed" };
            if (!String.IsNullOrEmpty(readyFile) && File.Exists(readyFile)) File.Delete(readyFile);
        } catch (Exception ex) {
            result["exception_type"] = ex.GetType().Name;
            result["status"] = "failed_setup";
            bool restoreInput = SetConsoleMode(input, inputBefore);
            bool restoreOutput = SetConsoleMode(output, outputBefore);
            uint afterInput = 0, afterOutput = 0;
            bool exact = restoreInput && restoreOutput && GetConsoleMode(input, out afterInput) && afterInput == inputBefore &&
                GetConsoleMode(output, out afterOutput) && afterOutput == outputBefore;
            result["cleanup"] = new Dictionary<string, object> { ["status"] = exact ? "completed" : "failed", ["modes_restored"] = exact };
            if (!String.IsNullOrEmpty(readyFile) && File.Exists(readyFile)) {
                try { File.Delete(readyFile); } catch { }
            }
        }
        return result;
    }

    static string Quote(string value)
    {
        var quoted = new StringBuilder("\"");
        int slashes = 0;
        foreach (char c in value) {
            if (c == '\\') { slashes++; continue; }
            if (c == '"') {
                quoted.Append('\\', slashes * 2 + 1).Append('"');
                slashes = 0;
                continue;
            }
            quoted.Append('\\', slashes).Append(c);
            slashes = 0;
        }
        quoted.Append('\\', slashes * 2).Append('"');
        return quoted.ToString();
    }

    static int IndexOf(byte[] haystack, byte[] needle)
    {
        if (needle.Length == 0 || haystack.Length < needle.Length) return -1;
        for (int i = 0; i <= haystack.Length - needle.Length; i++) {
            int j = 0;
            while (j < needle.Length && haystack[i + j] == needle[j]) j++;
            if (j == needle.Length) return i;
        }
        return -1;
    }

    static void RespondToQueries(byte[] observed, IntPtr inputWrite, HashSet<string> sent, List<Dictionary<string, object>> responses, bool resized)
    {
        // This is an explicit synthetic host control, not a terminal emulator certification.
        string[] names = { "cursor_position", "device_attributes", "terminal_version", "foreground_color", "background_color", "window_size" };
        string[] requestHex = { "1b5b366e", "1b5b63", "1b5b3e71", "1b5d31303b3f1b5c", "1b5d31313b3f1b5c", "1b5b313874" };
        string[] replyHex = { "1b5b313b3152", "1b5b3f313b3263", "1b507c43705054592d6861726e6573732f312e301b5c", "1b5d31303b7267623a666666662f666666662f666666661b5c", "1b5d31313b7267623a303030302f303030302f303030301b5c", null };
        for (int i = 0; i < names.Length; i++) {
            if (sent.Contains(names[i])) continue;
            byte[] request = new byte[requestHex[i].Length / 2];
            string selectedReply = i == 5 ? (resized ? "1b5b383b33323b31303074" : "1b5b383b32343b383074") : replyHex[i];
            byte[] reply = new byte[selectedReply.Length / 2];
            for (int j = 0; j < request.Length; j++) request[j] = Convert.ToByte(requestHex[i].Substring(j * 2, 2), 16);
            for (int j = 0; j < reply.Length; j++) reply[j] = Convert.ToByte(selectedReply.Substring(j * 2, 2), 16);
            if (IndexOf(observed, request) < 0) continue;
            uint written;
            bool ok = WriteFile(inputWrite, reply, (uint)reply.Length, out written, IntPtr.Zero);
            sent.Add(names[i]);
            responses.Add(new Dictionary<string, object> {
                ["request"] = names[i], ["request_hex"] = requestHex[i], ["reply_hex"] = selectedReply,
                ["stage"] = i == 5 ? (resized ? "after_resize" : "before_resize") : "query",
                ["status"] = ok && written == reply.Length ? "observed" : "failed_setup"
            });
        }
    }

    static IntPtr EnvironmentBlock()
    {
        string[] names = { "APPDATA", "CommonProgramFiles", "CommonProgramFiles(x86)", "ComSpec", "HOMEDRIVE", "HOMEPATH", "LOCALAPPDATA", "NUMBER_OF_PROCESSORS", "OS", "PATH", "PATHEXT", "PROCESSOR_ARCHITECTURE", "PROCESSOR_IDENTIFIER", "PROCESSOR_LEVEL", "PROCESSOR_REVISION", "ProgramData", "ProgramFiles", "ProgramFiles(x86)", "PSHOME", "PSModulePath", "PUBLIC", "SystemDrive", "SystemRoot", "TEMP", "TMP", "USERDOMAIN", "USERPROFILE", "WINDIR" };
        var pairs = new List<string>();
        foreach (string name in names) {
            string value = Environment.GetEnvironmentVariable(name);
            if (value != null) pairs.Add(name + "=" + value);
        }
        pairs.Sort(StringComparer.OrdinalIgnoreCase);
        return Marshal.StringToHGlobalUni(String.Join("\0", pairs) + "\0");
    }

    static IntPtr FindWindowByTitle(string title)
    {
        IntPtr found = IntPtr.Zero;
        EnumWindows(delegate(IntPtr hwnd, IntPtr parameter) {
            var text = new StringBuilder(512);
            GetWindowTextW(hwnd, text, text.Capacity);
            if (text.ToString().IndexOf(title, StringComparison.Ordinal) >= 0) { found = hwnd; return false; }
            return true;
        }, IntPtr.Zero);
        return found;
    }

    public static Dictionary<string, object> DescribeWindow(string title)
    {
        IntPtr hwnd = FindWindowByTitle(title);
        var result = hwnd == IntPtr.Zero ? new Dictionary<string, object> { ["available"] = false } : Window(hwnd);
        result["title_match"] = hwnd != IntPtr.Zero;
        return result;
    }

    public static Dictionary<string, object> FocusWindow(string title)
    {
        IntPtr hwnd = FindWindowByTitle(title);
        bool focused = hwnd != IntPtr.Zero && IsWindowVisible(hwnd) && SetForegroundWindow(hwnd) && GetForegroundWindow() == hwnd;
        return new Dictionary<string, object> { ["status"] = hwnd == IntPtr.Zero ? "not_observed" : focused ? "observed" : "failed_setup", ["title_match"] = hwnd != IntPtr.Zero, ["foreground_verified"] = focused };
    }

    public static Dictionary<string, object> SendSyntheticKey(string title)
    {
        IntPtr hwnd = FindWindowByTitle(title);
        var result = new Dictionary<string, object> { ["status"] = "not_observed", ["title_match"] = hwnd != IntPtr.Zero };
        if (hwnd == IntPtr.Zero || !IsWindowVisible(hwnd)) return result;
        bool focused = SetForegroundWindow(hwnd) && GetForegroundWindow() == hwnd;
        result["foreground_verified"] = focused;
        if (!focused) { result["status"] = "failed_setup"; return result; }
        short translated = VkKeyScanW('x');
        ushort vk = (ushort)(translated & 0xff);
        var keyDown = new INPUT { type = INPUT_KEYBOARD, data = new INPUT_UNION { keyboard = new KEYBDINPUT { virtualKey = vk, scanCode = (ushort)MapVirtualKeyW(vk, 0), flags = 0, time = 0, extraInfo = IntPtr.Zero } } };
        var keyUp = new INPUT { type = INPUT_KEYBOARD, data = new INPUT_UNION { keyboard = new KEYBDINPUT { virtualKey = vk, scanCode = (ushort)MapVirtualKeyW(vk, 0), flags = KEYEVENTF_KEYUP, time = 0, extraInfo = IntPtr.Zero } } };
        uint sent = SendInput(2, new INPUT[] { keyDown, keyUp }, Marshal.SizeOf(typeof(INPUT)));
        result["status"] = sent == 2 ? "observed" : "failed_setup";
        result["stimulus_hex"] = "78";
        result["sent_key_events"] = sent;
        return result;
    }

    public static Dictionary<string, object> CloseWindow(string title)
    {
        IntPtr hwnd = FindWindowByTitle(title);
        if (hwnd == IntPtr.Zero) return new Dictionary<string, object> { ["status"] = "not_observed", ["window_found"] = false };
        bool closed = PostMessageW(hwnd, WM_CLOSE, IntPtr.Zero, IntPtr.Zero);
        return new Dictionary<string, object> { ["status"] = closed ? "observed" : "failed_setup", ["window_found"] = true };
    }

    public static Dictionary<string, object> RunNewConsoleChild(string application, string[] arguments, string cwd, int timeoutMs)
    {
        var result = new Dictionary<string, object> { ["status"] = "failed_setup", ["exit_code"] = null, ["cleanup"] = "not_started" };
        var quotedArguments = new List<string>();
        foreach (string argument in arguments) quotedArguments.Add(Quote(argument));
        var command = new StringBuilder(Quote(application) + " " + String.Join(" ", quotedArguments));
        var startup = new STARTUPINFO { cb = Marshal.SizeOf(typeof(STARTUPINFO)) };
        PROCESS_INFORMATION process = new PROCESS_INFORMATION();
        IntPtr env = EnvironmentBlock();
        try {
            bool created = CreateProcessSimpleW(application, command, IntPtr.Zero, IntPtr.Zero, false,
                CREATE_NEW_CONSOLE | CREATE_UNICODE_ENVIRONMENT, env, cwd, ref startup, out process);
            if (!created) { result["error_code"] = Marshal.GetLastWin32Error(); return result; }
            uint waited = WaitForSingleObject(process.hProcess, (uint)timeoutMs);
            if (waited == WAIT_TIMEOUT) {
                bool terminated = TerminateProcess(process.hProcess, 124);
                WaitForSingleObject(process.hProcess, 5000);
                result["status"] = "timeout";
                result["cleanup"] = terminated ? "completed" : "failed";
                return result;
            }
            uint code;
            bool gotCode = GetExitCodeProcess(process.hProcess, out code);
            result["status"] = gotCode && code == 0 ? "observed" : "failed_setup";
            result["exit_code"] = gotCode ? (object)code : null;
            result["cleanup"] = "completed";
            return result;
        } finally {
            if (process.hThread != IntPtr.Zero) CloseHandle(process.hThread);
            if (process.hProcess != IntPtr.Zero) CloseHandle(process.hProcess);
            Marshal.FreeHGlobal(env);
        }
    }

    static IntPtr AttributeList(IntPtr pseudoConsole)
    {
        IntPtr bytes = IntPtr.Zero;
        InitializeProcThreadAttributeList(IntPtr.Zero, 1, 0, ref bytes);
        if (bytes == IntPtr.Zero) return IntPtr.Zero;
        IntPtr list = Marshal.AllocHGlobal(bytes);
        if (!InitializeProcThreadAttributeList(list, 1, 0, ref bytes)) { Marshal.FreeHGlobal(list); return IntPtr.Zero; }
        bool updated = UpdateProcThreadAttribute(list, 0, new IntPtr(PROC_THREAD_ATTRIBUTE_PSEUDOCONSOLE), pseudoConsole, new IntPtr(IntPtr.Size), IntPtr.Zero, IntPtr.Zero);
        if (!updated) { Marshal.FreeHGlobal(list); return IntPtr.Zero; }
        return list;
    }

    public static Dictionary<string, object> RunConPty(string application, string[] arguments, string cwd, int timeoutMs)
    {
        // [LAW:no-ambient-temporal-coupling] The caller supplies one bounded timeout; all timings use a monotonic clock.
        var result = new Dictionary<string, object> {
            ["status"] = "failed_setup", ["initial_cells"] = new Dictionary<string, object> { ["columns"] = 80, ["rows"] = 24 },
            ["requested_cells"] = new Dictionary<string, object> { ["columns"] = 100, ["rows"] = 32 },
            ["resize"] = new Dictionary<string, object> { ["status"] = "not_attempted" },
            ["input"] = new Dictionary<string, object> { ["status"] = "not_attempted", ["stimulus_hex"] = "78" },
            ["output_hex"] = "", ["child_exit_code"] = null,
            ["host_responses"] = new List<Dictionary<string, object>>(),
            ["unknown_private_request"] = new Dictionary<string, object> { ["status"] = "not_attempted", ["reply_sent"] = false },
            ["cleanup"] = new Dictionary<string, object> { ["status"] = "not_started" }
        };
        IntPtr inputRead = IntPtr.Zero, inputWrite = IntPtr.Zero, outputRead = IntPtr.Zero, outputWrite = IntPtr.Zero, pseudo = IntPtr.Zero;
        IntPtr attrList = IntPtr.Zero, env = IntPtr.Zero;
        PROCESS_INFORMATION process = new PROCESS_INFORMATION();
        var sa = new SECURITY_ATTRIBUTES { nLength = Marshal.SizeOf(typeof(SECURITY_ATTRIBUTES)), bInheritHandle = 0, lpSecurityDescriptor = IntPtr.Zero };
        try {
            if (!CreatePipe(out inputRead, out inputWrite, ref sa, 0) || !CreatePipe(out outputRead, out outputWrite, ref sa, 0)) {
                result["error_code"] = Marshal.GetLastWin32Error(); return result;
            }
            int hr = CreatePseudoConsole(new COORD(80, 24), inputRead, outputWrite, 0, out pseudo);
            if (hr != 0) { result["hresult"] = hr; return result; }
            CloseHandle(inputRead); inputRead = IntPtr.Zero;
            CloseHandle(outputWrite); outputWrite = IntPtr.Zero;
            attrList = AttributeList(pseudo);
            if (attrList == IntPtr.Zero) { result["error_code"] = Marshal.GetLastWin32Error(); return result; }
            var startup = new STARTUPINFOEX { StartupInfo = new STARTUPINFO { cb = Marshal.SizeOf(typeof(STARTUPINFOEX)) }, lpAttributeList = attrList };
            var quotedArguments = new List<string>();
            foreach (string argument in arguments) quotedArguments.Add(Quote(argument));
            var command = new StringBuilder(Quote(application) + " " + String.Join(" ", quotedArguments));
            env = EnvironmentBlock();
            bool created = CreateProcessW(application, command, IntPtr.Zero, IntPtr.Zero, false,
                EXTENDED_STARTUPINFO_PRESENT | CREATE_UNICODE_ENVIRONMENT, env, cwd, ref startup, out process);
            if (!created) { result["error_code"] = Marshal.GetLastWin32Error(); return result; }
            var allBytes = new MemoryStream();
            bool ready = false, resized = false, sentInput = false;
            var sentQueries = new HashSet<string>();
            var hostResponses = (List<Dictionary<string, object>>)result["host_responses"];
            long started = Stopwatch.GetTimestamp(), resizeTicks = 0, inputTicks = 0;
            bool exited = false;
            uint exitCode = 0;
            while ((Stopwatch.GetTimestamp() - started) * 1000.0 / Stopwatch.Frequency < timeoutMs) {
                uint available;
                if (PeekNamedPipe(outputRead, IntPtr.Zero, 0, IntPtr.Zero, out available, IntPtr.Zero) && available > 0) {
                    int take = (int)Math.Min(available, 65536u);
                    byte[] buffer = new byte[take]; uint got;
                    if (!ReadFile(outputRead, buffer, (uint)take, out got, IntPtr.Zero)) {
                        result["read_error"] = Marshal.GetLastWin32Error(); break;
                    }
                    if (got > 0) {
                        allBytes.Write(buffer, 0, (int)got);
                        byte[] observed = allBytes.ToArray();
                        RespondToQueries(observed, inputWrite, sentQueries, hostResponses, resized);
                        string tail = Encoding.UTF8.GetString(observed);
                        if (tail.Contains("C8-control"))
                            result["unknown_private_request"] = new Dictionary<string, object> { ["status"] = "observed", ["reply_sent"] = false, ["stimulus_hex"] = "1b5d3939393b43382d636f6e74726f6c1b5c" };
                        if (!ready && tail.Contains("C8_INPUT_READY")) {
                            ready = true;
                            resizeTicks = Stopwatch.GetTimestamp();
                            int resizeHr = ResizePseudoConsole(pseudo, new COORD(100, 32));
                            result["resize"] = new Dictionary<string, object> {
                                ["status"] = resizeHr == 0 ? "observed" : "failed_setup",
                                ["hresult"] = resizeHr, ["elapsed_ticks"] = resizeTicks - started,
                                ["source"] = "ResizePseudoConsole"
                            };
                            resized = resizeHr == 0;
                            sentQueries.Remove("window_size");
                            byte[] x = Encoding.ASCII.GetBytes("x"); uint sent;
                            inputTicks = Stopwatch.GetTimestamp();
                            sentInput = WriteFile(inputWrite, x, 1, out sent, IntPtr.Zero) && sent == 1;
                            result["input"] = new Dictionary<string, object> {
                                ["status"] = sentInput ? "observed" : "failed_setup", ["stimulus_hex"] = "78",
                                ["elapsed_ticks"] = inputTicks - started
                            };
                        }
                    }
                }
                uint wait = WaitForSingleObject(process.hProcess, 10);
                if (wait == WAIT_OBJECT_0) {
                    exited = true;
                    GetExitCodeProcess(process.hProcess, out exitCode);
                    // Drain any bytes written before the child exited.
                    uint availableAfterExit;
                    if (PeekNamedPipe(outputRead, IntPtr.Zero, 0, IntPtr.Zero, out availableAfterExit, IntPtr.Zero) && availableAfterExit > 0) {
                        byte[] buffer = new byte[(int)Math.Min(availableAfterExit, 65536u)]; uint got;
                        if (ReadFile(outputRead, buffer, (uint)buffer.Length, out got, IntPtr.Zero) && got > 0) allBytes.Write(buffer, 0, (int)got);
                    }
                    break;
                }
            }
            result["status"] = exited ? (exitCode == 0 && ready && resized && sentInput ? "observed" : "invalid_control") : "timeout";
            result["child_exit_code"] = exited ? (object)exitCode : null;
            ((Dictionary<string, object>)result["resize"])["observed_after_input_wait"] = ready && resized;
            result["output_hex"] = BitConverter.ToString(allBytes.ToArray()).Replace("-", "").ToLowerInvariant();
            result["output_bytes"] = allBytes.Length;
            ((Dictionary<string, object>)result["input"])["ready_marker_seen"] = ready;
            if (!exited && process.hProcess != IntPtr.Zero) {
                bool terminated = TerminateProcess(process.hProcess, 124);
                WaitForSingleObject(process.hProcess, 5000);
                result["cleanup"] = new Dictionary<string, object> {
                    ["status"] = terminated ? "completed" : "failed", ["owned_child_terminated"] = terminated
                };
            } else if (exited) result["cleanup"] = new Dictionary<string, object> { ["status"] = "completed", ["owned_child_terminated"] = false };
        } catch (Exception ex) {
            result["exception_type"] = ex.GetType().Name;
            result["status"] = "failed_setup";
        } finally {
            if (process.hThread != IntPtr.Zero) CloseHandle(process.hThread);
            if (process.hProcess != IntPtr.Zero) CloseHandle(process.hProcess);
            if (pseudo != IntPtr.Zero) ClosePseudoConsole(pseudo);
            if (attrList != IntPtr.Zero) Marshal.FreeHGlobal(attrList);
            if (inputRead != IntPtr.Zero) CloseHandle(inputRead);
            if (inputWrite != IntPtr.Zero) CloseHandle(inputWrite);
            if (outputRead != IntPtr.Zero) CloseHandle(outputRead);
            if (outputWrite != IntPtr.Zero) CloseHandle(outputWrite);
            if (env != IntPtr.Zero) Marshal.FreeHGlobal(env);
        }
        return result;
    }
}
