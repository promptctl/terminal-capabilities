using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;

// A .NET Framework console child keeps Windows console measurements independent of PowerShell startup.
public static class NativeChild
{
    const int STD_INPUT_HANDLE = -10, STD_OUTPUT_HANDLE = -11, STD_ERROR_HANDLE = -12;
    const uint ENABLE_VIRTUAL_TERMINAL_INPUT = 0x0200, ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004;
    const uint ENABLE_LINE_INPUT = 0x0002, ENABLE_ECHO_INPUT = 0x0004;
    const uint GENERIC_READ = 0x80000000, GENERIC_WRITE = 0x40000000, FILE_SHARE_READ = 1, FILE_SHARE_WRITE = 2, OPEN_EXISTING = 3;
    static readonly IntPtr INVALID_HANDLE_VALUE = new IntPtr(-1);
    const uint WAIT_OBJECT_0 = 0, WAIT_TIMEOUT = 0x102;
    [StructLayout(LayoutKind.Sequential)] struct COORD { public short X, Y; }
    [StructLayout(LayoutKind.Sequential)] struct SMALL_RECT { public short Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] struct CSBI { public COORD Size, Cursor; public ushort Attributes; public SMALL_RECT Window; public COORD Maximum; }
    [StructLayout(LayoutKind.Sequential)] struct KEY_EVENT_RECORD { [MarshalAs(UnmanagedType.Bool)] public bool Down; public ushort Repeat, Vk, Scan; public char Unicode; public uint Control; }
    [StructLayout(LayoutKind.Explicit)] struct INPUT_UNION { [FieldOffset(0)] public KEY_EVENT_RECORD Key; }
    [StructLayout(LayoutKind.Sequential)] struct INPUT_RECORD { public ushort Type; public INPUT_UNION Event; }
    [StructLayout(LayoutKind.Sequential)] struct RECT { public int Left, Top, Right, Bottom; }
    [DllImport("kernel32.dll", SetLastError = true)] static extern IntPtr GetStdHandle(int kind);
    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)] static extern IntPtr CreateFileW(string name, uint access, uint share, IntPtr security, uint creation, uint flags, IntPtr template);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool GetConsoleMode(IntPtr h, out uint mode);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool SetConsoleMode(IntPtr h, uint mode);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool GetConsoleScreenBufferInfo(IntPtr h, out CSBI info);
    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)] static extern bool ReadConsoleOutputCharacterW(IntPtr h, StringBuilder chars, uint length, COORD at, out uint read);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool ReadConsoleOutputAttribute(IntPtr h, [Out] ushort[] attrs, uint length, COORD at, out uint read);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool WriteFile(IntPtr h, byte[] bytes, uint count, out uint written, IntPtr overlapped);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool ReadFile(IntPtr h, [Out] byte[] bytes, uint count, out uint read, IntPtr overlapped);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool PeekNamedPipe(IntPtr h, IntPtr buffer, uint size, IntPtr read, out uint available, IntPtr left);
    [DllImport("kernel32.dll", SetLastError = true)] static extern uint WaitForSingleObject(IntPtr h, uint ms);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool WriteConsoleInputW(IntPtr h, INPUT_RECORD[] events, uint count, out uint written);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool ReadConsoleInputW(IntPtr h, [Out] INPUT_RECORD[] events, uint count, out uint read);
    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)] static extern bool SetConsoleTitleW(string title);
    [DllImport("kernel32.dll")] static extern IntPtr GetConsoleWindow();
    [DllImport("user32.dll", SetLastError = true)] static extern bool GetWindowRect(IntPtr hwnd, out RECT rect);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr hwnd);
    [DllImport("user32.dll", SetLastError = true)] static extern uint GetWindowThreadProcessId(IntPtr hwnd, out uint pid);
    [DllImport("kernel32.dll", SetLastError = true)] static extern IntPtr OpenProcess(uint access, bool inherit, uint pid);
    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)] static extern bool QueryFullProcessImageNameW(IntPtr process, uint flags, StringBuilder path, ref uint size);

    static Dictionary<string, object> Handle(IntPtr h)
    {
        uint mode = 0;
        bool ok = h != IntPtr.Zero && GetConsoleMode(h, out mode);
        return new Dictionary<string, object> { { "get_console_mode", ok }, { "mode_flags", ok ? (object)mode : null }, { "error_code", ok ? (object)null : Marshal.GetLastWin32Error() } };
    }
    static object Cells(IntPtr h)
    {
        CSBI info;
        if (!GetConsoleScreenBufferInfo(h, out info)) return null;
        return new Dictionary<string, object> { { "buffer_columns", info.Size.X }, { "buffer_rows", info.Size.Y }, { "window_columns", info.Window.Right-info.Window.Left+1 }, { "window_rows", info.Window.Bottom-info.Window.Top+1 } };
    }
    static object Window()
    {
        IntPtr hwnd=GetConsoleWindow();
        var result=new Dictionary<string,object>{{"available",hwnd!=IntPtr.Zero}};
        if(hwnd==IntPtr.Zero) return result;
        result["visible"]=IsWindowVisible(hwnd);
        RECT rect;
        if(GetWindowRect(hwnd,out rect)) {
            result["geometry_status"]="observed";
            result["screen_left"]=rect.Left; result["screen_top"]=rect.Top;
            result["pixel_width"]=rect.Right-rect.Left; result["pixel_height"]=rect.Bottom-rect.Top;
        } else result["geometry_status"]="failed_setup";
        uint pid=0; GetWindowThreadProcessId(hwnd,out pid);
        IntPtr process=OpenProcess(0x1000,false,pid);
        if(process!=IntPtr.Zero) {
            try {
                var path=new StringBuilder(1024); uint size=(uint)path.Capacity;
                if(QueryFullProcessImageNameW(process,0,path,ref size)) {
                    string fullPath=path.ToString(); result["serving_process"]=Path.GetFileName(fullPath);
                    try { result["serving_process_version"]=FileVersionInfo.GetVersionInfo(fullPath).FileVersion; }
                    catch { result["serving_process_version"]=null; }
                }
            } finally { CloseHandle(process); }
        }
        return result;
    }
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool CloseHandle(IntPtr h);
    static Dictionary<string, object> ReadInput(IntPtr input, int wait, bool pipe)
    {
        if(pipe) {
            long deadline=Stopwatch.GetTimestamp()+(long)wait*Stopwatch.Frequency/1000;
            uint available=0;
            while(Stopwatch.GetTimestamp()<deadline) {
                if(!PeekNamedPipe(input,IntPtr.Zero,0,IntPtr.Zero,out available,IntPtr.Zero))
                    return new Dictionary<string,object>{{"status","failed_setup"},{"response_hex",""},{"error_code",Marshal.GetLastWin32Error()}};
                if(available>0) break;
                Thread.Sleep(10);
            }
            if(available==0) return new Dictionary<string,object>{{"status","silent"},{"response_hex",""}};
        } else {
            uint waited = WaitForSingleObject(input, (uint)wait);
            if (waited == WAIT_TIMEOUT)
                return new Dictionary<string, object> { { "status", "silent" }, { "response_hex", "" } };
            if (waited != WAIT_OBJECT_0)
                return new Dictionary<string, object> { { "status", "failed_setup" }, { "response_hex", "" }, { "error_code", Marshal.GetLastWin32Error() } };
        }
        byte[] bytes = new byte[4096]; uint got;
        bool ok = ReadFile(input, bytes, (uint)bytes.Length, out got, IntPtr.Zero);
        return new Dictionary<string, object> { { "status", ok && got > 0 ? "observed" : "failed_setup" }, { "response_hex", ok ? BitConverter.ToString(bytes,0,(int)got).Replace("-","").ToLowerInvariant() : "" } };
    }
    static Dictionary<string, object> Query(IntPtr input, IntPtr output, string name, string hex, bool pipe)
    {
        byte[] bytes = new byte[hex.Length/2];
        for (int i=0;i<bytes.Length;i++) bytes[i]=Convert.ToByte(hex.Substring(i*2,2),16);
        uint sent; long started=Stopwatch.GetTimestamp();
        bool ok=WriteFile(output,bytes,(uint)bytes.Length,out sent,IntPtr.Zero);
        Dictionary<string,object> r=ok&&sent==bytes.Length ? ReadInput(input,250,pipe) : new Dictionary<string,object>{{"status","failed_setup"},{"response_hex",""}};
        r["stimulus_hex"]=hex; r["elapsed_ticks"]=Stopwatch.GetTimestamp()-started;
        return r;
    }
    public static int Main(string[] args)
    {
        string outputPath=null, caseName="windows-native-child", readyFile=null;
        int inputWaitMs=5000;
        for(int i=0;i<args.Length;i++) {
            if(args[i]=="--output" && i+1<args.Length) outputPath=args[++i];
            else if(args[i]=="--case" && i+1<args.Length) caseName=args[++i];
            else if(args[i]=="--ready-file" && i+1<args.Length) readyFile=args[++i];
            else if(args[i]=="--input-wait-ms" && i+1<args.Length) { int parsed; if(int.TryParse(args[++i],out parsed)&&parsed>=0&&parsed<=60000) inputWaitMs=parsed; }
        }
        var result=new Dictionary<string,object>{{"case",caseName},{"status","failed_setup"},{"queries",new Dictionary<string,object>()},{"cleanup",new Dictionary<string,object>{{"status","not_started"}}}};
        if(String.IsNullOrEmpty(outputPath)) return 2;
        string title="C8_READY_"+caseName;
        SetConsoleTitleW(title);
        bool conpty=caseName.IndexOf("conpty",StringComparison.OrdinalIgnoreCase)>=0;
        IntPtr input=GetStdHandle(STD_INPUT_HANDLE), output=GetStdHandle(STD_OUTPUT_HANDLE), error=GetStdHandle(STD_ERROR_HANDLE);
        IntPtr consoleInput=CreateFileW("CONIN$",GENERIC_READ|GENERIC_WRITE,FILE_SHARE_READ|FILE_SHARE_WRITE,IntPtr.Zero,OPEN_EXISTING,0,IntPtr.Zero);
        IntPtr consoleOutput=CreateFileW("CONOUT$",GENERIC_READ|GENERIC_WRITE,FILE_SHARE_READ|FILE_SHARE_WRITE,IntPtr.Zero,OPEN_EXISTING,0,IntPtr.Zero);
        bool consoleInputOpened=consoleInput!=IntPtr.Zero&&consoleInput!=INVALID_HANDLE_VALUE;
        bool consoleOutputOpened=consoleOutput!=IntPtr.Zero&&consoleOutput!=INVALID_HANDLE_VALUE;
        result["handles"]=new Dictionary<string,object>{{"stdin",Handle(input)},{"stdout",Handle(output)},{"stderr",Handle(error)}};
        result["console_device_handles"]=new Dictionary<string,object>{{"CONIN$",new Dictionary<string,object>{{"opened",consoleInputOpened},{"get_console_mode",consoleInputOpened&&(bool)Handle(consoleInput)["get_console_mode"]},{"mode",consoleInputOpened?Handle(consoleInput):null}}},{"CONOUT$",new Dictionary<string,object>{{"opened",consoleOutputOpened},{"get_console_mode",consoleOutputOpened&&(bool)Handle(consoleOutput)["get_console_mode"]},{"mode",consoleOutputOpened?Handle(consoleOutput):null}}}};
        bool consoleInputApi=consoleInputOpened&&(bool)Handle(consoleInput)["get_console_mode"];
        bool consoleOutputApi=consoleOutputOpened&&(bool)Handle(consoleOutput)["get_console_mode"];
        IntPtr modeInput=consoleInputApi?consoleInput:input, modeOutput=consoleOutputApi?consoleOutput:output;
        IntPtr queryInput=consoleInputApi?consoleInput:input;
        result["window"]=Window();
        uint inputBefore=0, outputBefore=0, errorBefore=0;
        bool inputOk=GetConsoleMode(modeInput,out inputBefore), outputOk=GetConsoleMode(modeOutput,out outputBefore), errorOk=GetConsoleMode(error,out errorBefore);
        result["dimensions_before"]=Cells(modeOutput);
        result["dimensions_source"]=outputOk?(consoleOutputOpened?"CONOUT$":"standard_output"):(object)"unavailable";
        bool apiModesAvailable=inputOk&&outputOk;
        if(!apiModesAvailable&&!conpty) { result["failure_type"]="console_mode_unavailable"; WriteJson(outputPath,result); return 1; }
        bool setInput=true,setOutput=true;
        bool exact=false;
        try {
        if(apiModesAvailable) {
            uint inputChanged=(inputBefore|ENABLE_VIRTUAL_TERMINAL_INPUT)&~(ENABLE_LINE_INPUT|ENABLE_ECHO_INPUT);
            setInput=SetConsoleMode(modeInput,inputChanged);
            setOutput=SetConsoleMode(modeOutput,outputBefore|ENABLE_VIRTUAL_TERMINAL_PROCESSING);
        }
        result["mode_experiment"]=new Dictionary<string,object>{{"status",apiModesAvailable?"observed":"not_applicable"},{"input_before",apiModesAvailable?(object)inputBefore:null},{"output_before",apiModesAvailable?(object)outputBefore:null},{"stderr_get_console_mode",errorOk},{"stderr_mode_flags",errorOk?(object)errorBefore:null},{"input_set_succeeded",apiModesAvailable?(object)setInput:null},{"output_set_succeeded",apiModesAvailable?(object)setOutput:null}};
        result["handle_topology"]=conpty?"conpty_child_standard_streams":"console_child";
        if(setInput&&setOutput) {
            var queries=(Dictionary<string,object>)result["queries"];
            bool inputApiAvailable=(bool)Handle(queryInput)["get_console_mode"];
            bool inputPipe=!inputApiAvailable;
            queries["cursor_position"]=Query(queryInput,modeOutput,"cursor_position","1b5b366e",inputPipe);
            queries["device_attributes"]=Query(queryInput,modeOutput,"device_attributes","1b5b63",inputPipe);
            queries["terminal_version"]=Query(queryInput,modeOutput,"terminal_version","1b5b3e71",inputPipe);
            queries["foreground_color"]=Query(queryInput,modeOutput,"foreground_color","1b5d31303b3f1b5c",inputPipe);
            queries["background_color"]=Query(queryInput,modeOutput,"background_color","1b5d31313b3f1b5c",inputPipe);
            queries["unknown_private"]=Query(queryInput,modeOutput,"unknown_private","1b5d3939393b43382d636f6e74726f6c1b5c",inputPipe);
            queries["window_size_before"]=Query(queryInput,modeOutput,"window_size_before","1b5b313874",inputPipe);
            byte[] visual=Encoding.UTF8.GetBytes("\u001b]0;"+title+"\u0007\u001b[H\u001b[2J\u001b[48;2;27;77;115m    \u001b[0m \u001b[38;2;250;190;70mC8_FG\u001b[0m \u001b]8;;https://example.org/c8\u001b\\C8_LINK\u001b]8;;\u001b\\\r\nC8_INPUT_READY\r\n");
            uint written; bool visualOk=WriteFile(modeOutput,visual,(uint)visual.Length,out written,IntPtr.Zero);
            result["visual_stimulus_hex"]=BitConverter.ToString(visual).Replace("-","").ToLowerInvariant();
            result["visual_stimulus_status"]=visualOk&&written==visual.Length?"observed":"failed_setup";
            var sample=new Dictionary<string,object>();
            if(outputOk) {
                var text=new StringBuilder(16); uint textRead=0;
                bool textOk=ReadConsoleOutputCharacterW(modeOutput,text,16,new COORD{X=0,Y=0},out textRead);
                ushort[] attributes=new ushort[16]; uint attrRead=0;
                bool attributesOk=ReadConsoleOutputAttribute(modeOutput,attributes,16,new COORD{X=0,Y=0},out attrRead);
                sample["surface_status"]=textOk&&attributesOk?"observed":"failed_setup";
                sample["screen_text"]=textOk?text.ToString(0,(int)textRead).TrimEnd('\0'):null;
                sample["screen_attributes"]=attributesOk?(object)attributes:null;
            } else sample["surface_status"]="not_applicable";
            result["control_sample"]=sample;
            if(visualOk&&written==visual.Length&&!String.IsNullOrEmpty(readyFile)) File.WriteAllText(readyFile,"ready\n",new UTF8Encoding(false));
            result["input"]=ReadInput(queryInput,inputWaitMs,inputPipe);
            ((Dictionary<string,object>)result["input"])["stimulus_hex"]="78";
            if(!String.IsNullOrEmpty(readyFile)&&File.Exists(readyFile)) File.Delete(readyFile);
            if(conpty) queries["window_size_after"]=Query(queryInput,modeOutput,"window_size_after","1b5b313874",inputPipe);
        }
        if(conpty) result["input_events"]=new Dictionary<string,object>{{"status","not_applicable"},{"reason","ConPTY input is a byte stream"}};
        else {
        INPUT_RECORD[] key=new INPUT_RECORD[1]; key[0].Type=1; key[0].Event.Key=new KEY_EVENT_RECORD{Down=true,Repeat=1,Vk=88,Scan=0x2d,Unicode='x'};
        uint injected=0; bool injectOk=WriteConsoleInputW(input,key,1,out injected); bool eventSeen=false;
        long deadline=Stopwatch.GetTimestamp()+Stopwatch.Frequency;
        while(injectOk&&!eventSeen&&Stopwatch.GetTimestamp()<deadline) {
            INPUT_RECORD[] evt=new INPUT_RECORD[1]; uint count;
            if(WaitForSingleObject(input,50)!=WAIT_OBJECT_0) continue;
            if(!ReadConsoleInputW(input,evt,1,out count)||count!=1) break;
            eventSeen=evt[0].Type==1&&evt[0].Event.Key.Down&&evt[0].Event.Key.Unicode=='x';
        }
        result["input_events"]=new Dictionary<string,object>{{"status",injectOk&&eventSeen?"observed":"failed_setup"},{"stimulus_hex","78"},{"response_hex",eventSeen?"78":""},{"synthetic_console_api_event",true}};
        }
        } catch(Exception ex) {
            result["failure_type"]=ex.GetType().Name;
            result["status"]="failed_setup";
        } finally {
            uint inputAfter=0,outputAfter=0;
            bool restoreInput=apiModesAvailable?SetConsoleMode(modeInput,inputBefore):true;
            bool restoreOutput=apiModesAvailable?SetConsoleMode(modeOutput,outputBefore):true;
            exact=apiModesAvailable?restoreInput&&restoreOutput&&GetConsoleMode(modeInput,out inputAfter)&&inputAfter==inputBefore&&GetConsoleMode(modeOutput,out outputAfter)&&outputAfter==outputBefore:true;
            result["mode_restoration"]=new Dictionary<string,object>{{"status",apiModesAvailable?(exact?"completed":"failed"):"not_applicable"},{"input_before",apiModesAvailable?(object)inputBefore:null},{"output_before",apiModesAvailable?(object)outputBefore:null},{"input_after",exact&&apiModesAvailable?(object)inputAfter:null},{"output_after",exact&&apiModesAvailable?(object)outputAfter:null},{"exactly_restored",apiModesAvailable? (object)exact:null}};
            result["dimensions_after"]=Cells(modeOutput);
            result["cleanup"]=new Dictionary<string,object>{{"status",exact?"completed":"failed"},{"process_exit_closes_child_handles",true}};
        }
        bool inputControl=false;
        if(!result.ContainsKey("failure_type")) inputControl=conpty?((Dictionary<string,object>)result["input"]).ContainsKey("status")&&((Dictionary<string,object>)result["input"])["status"].ToString()=="observed"&&((Dictionary<string,object>)result["input"])["response_hex"].ToString()=="78":((Dictionary<string,object>)result["input_events"])["status"].ToString()=="observed"&&((Dictionary<string,object>)result["input_events"])["response_hex"].ToString()=="78";
        if(!result.ContainsKey("failure_type")) result["status"]=(exact&&setInput&&setOutput&&inputControl)?"observed":"invalid_control";
        WriteJson(outputPath,result);
        return exact?0:1;
    }
    static void WriteJson(string path, object value)
    {
        JavaScriptSerializer serializer=new JavaScriptSerializer();
        File.WriteAllText(path,serializer.Serialize(value),new UTF8Encoding(false));
    }
}
