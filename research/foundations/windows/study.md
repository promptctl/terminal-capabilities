# C8.3 · Native Windows console and terminal hosts

## Q13.1

**Which observations change between Windows, WSL, native Linux and an embedded terminal?** A host adapter must separate process, bridge and display. This study covers native Windows processes and the Windows console/ConPTY boundaries on one named Windows Server 2025 runner image. It does not infer a frontend from process environment or operating-system version.

## M13.3 · Console API, pipes, ConPTY and frontend controls

### Subject and scope

The observational unit is one fresh GitHub-hosted `windows-2025` VM and the installed Windows build/image version recorded at runtime. The native child is the Windows probe built from the retained collector source. The tested paths are: a new direct console allocated for the child; known redirected stdin/stdout/stderr pipes; a fresh ConPTY created by the collector; and each named host that can actually be installed and launched in the runner session: Windows Terminal, Console Host, VS Code, WezTerm and ConEmu. A host is a measured subject only when its executable/version and the child-to-host path are observed. An unavailable app or session is recorded as setup failure or not attempted, never as an unsupported capability.

### Competing explanations

1. A process-side handle or environment marker accurately identifies the renderer and its behavior.
2. The same Windows process can have different per-handle API state and different observed output/input behavior when only the process endpoint, bridge or host changes.

### Fixed workload and provenance

Use one controlled child that reports `GetConsoleMode` independently for stdin, stdout and stderr; the call result and flags; console membership; buffer/window cells; available pixel/window measurements; and exact controlled bytes and synthetic input events. Use only synthetic labels, keys and small cursor/mode queries. Capture process, child, host, console and bridge as separate roles. Record Windows build, runner image version, executable and engine versions, architecture, profile/settings, launch path category, handle topology, environment marker presence only, relative timing, result, and cleanup. Never retain PIDs, usernames, machine names, raw paths, session IDs, arbitrary environment values or ordinary keystrokes.

### Procedure and controls

1. Record per-handle `GetConsoleMode` results before any operation in the workflow PowerShell process. Do not infer that workflow stdout is a console.
2. Launch the child in a fresh new-console session. Verify the child is attached to a console, inspect `GetConsoleMode` on all three handles separately, read console buffer/window geometry, and map the console window to its serving host process when those observations are available. Use the console screen buffer as the independent output oracle for the synthetic cell/color sample.
3. Run a redirected-pipe control with independent stdin, stdout and stderr pipes. Verify the known pipe endpoints and capture stdout and stderr independently. `GetConsoleMode` failure on a pipe is a control outcome; it is not a terminal feature result.
4. Create a fresh 80×24 ConPTY using `CreatePseudoConsole`. Attach the child with the pseudoconsole process attribute. Record input/output stream bytes and child handle modes. Send only scripted VT input; record exact output bytes. Resize once to 100×32, observe the size from the child console API, the host-side resize request and the independent writer/pipe endpoint, and record event order and delay. A missing endpoint measurement remains explicit.
5. Exercise the actual interactive console input API with a synthetic `KEY_EVENT_RECORD`; exercise ConPTY input with synthetic bytes. Keep these cases separate. Use one valid input as positive control and a pipe as negative API control.
6. Where a host UI session is available, launch the same controlled child through each named frontend from official distribution channels, record exact app/version and child bridge, and capture only that test window if the session allows it. A successful download or process start without an observed child path is not evidence of host behavior. Do not use user input, clipboard, external destinations or general desktop screenshots.
7. If a VT mode bit must be changed to exercise processing, change it only in the disposable console/ConPTY fixture, retain the exact before/after flags, restore in `finally`, and require exact restoration. No mode mutation is permitted on workflow-owned handles or outside the isolated fixture.

### Decision rule

Compare observations by endpoint and host, not by process name alone. A difference is attributable to one factor only when the other recorded sides of the path match. A valid control must show the known pipe/console distinction and the harness must receive the expected synthetic stimulus. A complete response, an explicit empty response after a valid stimulus, a missing response, unavailable UI, invalid setup and an unattempted host are separate outcomes. Report API mode facts separately from VT bytes, cell appearance, pixel appearance and UI activation. A ConPTY observation describes the tested host harness; it does not certify Windows Terminal, VS Code, WezTerm or ConEmu.

### Invalid runs and cleanup

Reject a run when the VM/image/build or child version is unknown; the expected handle topology is not verified; a synthetic stimulus is incomplete; the observer misses bytes beyond its bound; the resize was not issued or timed; a process remains alive; or any changed mode cannot be restored and compared. Preserve failed setup records separately from valid observations. Kill only descendants started by this collector, close pseudoconsole and pipe handles, and verify the child exited. The GitHub-hosted VM is disposable; no external machine or user terminal is a target.

### Portable settings and observation timing

The [first window capture](https://github.com/promptctl/terminal-capabilities/actions/runs/49440757328) showed a settings error dialog over the Windows Terminal fixture. Although the sample had painted, a synthetic key sent to the window did not reach the child. Use [portable mode](https://learn.microsoft.com/en-us/windows/terminal/distributions) with an explicit private settings directory, a fixed grid and a known starting directory. Use an empty profile for the editor and check the foreground window title immediately before sending input. Limit the raster sample to the inside of that window. Allow a 12-second native input window for named frontends. The measurement still requires actual delivery of the exact key. These corrections affect the named windows, independently of the console and ConPTY controls.

## F29 · Handles, console devices and frontends

The retained [E24](E24.json) was captured on run [49442387216](https://github.com/promptctl/terminal-capabilities/actions/runs/49442387216) from collector source commit [3e99646](https://github.com/promptctl/terminal-capabilities/commit/3e99646d8772bdf5c5b06fbdd76b46891026970a). The six source digests in E24 and E25 match that revision; the PowerShell and C# sources use CRLF, while the POSIX probe uses LF. The recorder took 500 × 180 pixel crops at the upper left of the windows. The reader verifies the retained images against their SHA-256 digests.

The direct child had console-capable standard handles and restored its mode flags. Its console-window lookup was visible but reported `windows-native-child.exe` with 0×0 geometry, so Console Host identity was not established for this launch. The earlier OpenConsole mapping is retained separately in [the earlier console sample](earlier-console.json) and applies only to that earlier pilot. The redirected-pipe control had three redirected streams, error 6 from `GetConsoleMode` on each, independent stdout/stderr markers and the exact synthetic `x` input.

The controlled ConPTY arm alone used the 80×24 initial grid and one 100×32 resize. Its child standard handles returned error 6, while independently opened `CONIN$` and `CONOUT$` supported console API mode reads. The child observed the resized grid and byte `78`, then restored both modes exactly. The parent harness saw the terminal-version request and sent its scripted reply. It did not see the cursor or device-attribute requests, even though the native child received both replies. The bridge can answer before the request reaches the outer endpoint. Its retained OSC 8 numeric identifiers are zeroed without changing their decimal width; the record contains the redaction count and length check.

Windows Terminal, VS Code and ConEmu each launched a child that received the synthetic key. These frontend observations validate key delivery and the named child path only; they make no GUI resize claim. The VS Code crop still contains a loading overlay. WezTerm started but did not produce a child readiness marker within the bound. The top-level cleanup boolean in this capture was not generated from the per-arm checks; use the independent reader's direct process, child and mode-restoration checks to determine cleanup for each arm.

### How to use and verify this finding

When a caller supplies an output handle, preserve the result of testing that handle. In the new console, the child read flags 503, 7 and 7 on stdin, stdout and stderr. In the controlled ConPTY case, testing only those three handles would group it with the pipe. Opening a different device established access to console state and a grid. It could not turn the writer's supplied stream into that device. A2 and C1.2 need both identities. The [paired comparison](../wsl/paired.md) also checks the outer resize sequence, host identity and the exact query bytes under two actual desktop frontends.

The controlled sample in the new console's screen buffer contains the foreground label, the start of the link label and different cell attributes. The Windows Terminal [crop](windows-terminal-native.png) includes the marked text, a blue block and gold foreground. The [ConEmu crop](conemu-native.png) shows different colours. The [VS Code crop](vscode-native.png) cannot verify that paint. No click was attempted. Neither the sample nor an OSC 8 frame establishes activation. No claim here requires converting the host's stopwatch ticks into elapsed wall time.

### Reproduction

Run `python3 -IB research/foundations/catalogue.py windows wsl --details --tests`. The [pilot log](pilots.json) records ten earlier jobs, including the cancelled and failed jobs and the available checksums and setup outcomes. Their job statuses alone cannot establish a valid trial. E24 and E25 use LF for publication. The tests reconstruct the original JSON line endings and check both artifact digests. A separate check compares the six instrument digests.

For a fresh capture, select `windows` in the [manual workflow](../../../.github/workflows/observe.yml) on a disposable runner. Use the recorded tool versions if comparing builds. The [collector](capture.ps1) compiles the [child](native_child.cs), uses a [private host](native_host.cs), downloads [verified frontend packages](frontend.ps1) and installs an isolated WSL distribution. It can focus the test windows and send input. Keep the desktop private. Download the Windows artifact to a fresh directory and review it before publication. Run `python3 -IB research/foundations/windows/read.py /path/to/new/E24.json` with the PNGs alongside it. Compare the actual child and host records. A later job can use a different VM image, downloaded distribution or preinstalled application.
