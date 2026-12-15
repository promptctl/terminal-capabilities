# Dimensions and delivery through real intervening programs

## Q16.1

Which of the writer, its controlling PTY, a pane and the outer widget predicts the available space and surviving link? Can a late answer follow a different route from the question?

## M16.1

Run a synthetic child locally and over a fresh SSH channel with PTY allocation enabled or disabled. Keep program and emulator fixed. Use a disposable container with a missing description and a matched installed control. Compare direct, Screen, tmux, Zellij and both nested orders where supported. Record builds, selected forwarded variables, request and reply bytes, local monotonic timing and the status of private children and servers. Distinguish replies generated at the adjacent pane from bytes returned through the transport. Deliberately delay a response past a handoff and label that delay.

Use a labelled link, neighbouring negative and known cursor position. Capture the grid and link metadata before and after redraw, compare split and resize to the writer, controlling PTY, pane and outer dimensions including unknown pixels. Observe activation with a controlled handler where possible. An endpoint size may describe a whole window or just the pane. A lost target may reflect a stripped control, an unobserved redraw or no link-aware handler. Reject incomplete frames, missing plain text, unexpected replies and failed cleanup as controls. Vary one hop at a time to locate any loss. Keep the remote claim scoped to the actual local transport.

## M16.1b

For the layered arm use a real PTY and a locked xterm.js 6.0.0 headless endpoint. Give it the complete client history, including startup, and return the bytes that this parser actually produces. Start a fresh session per path, use one pane and no private configuration beyond the visible fixtures. Compare tmux, Screen, Zellij and both orders of tmux and Screen with the same child, resize, label and query. Observe the existing grid after the resize without rewriting the label. In the single tmux case split the pane and restore it before the resize. Compare the shell’s descriptor and controlling PTY with the pane, client and grid. Preserve zero pixel fields. Screen and Zellij may have their own startup protocols. Reject unrelated input delivered to the writer even when its expected reply is also present.

Send the same workload over M10.1’s SSH transport, with and without PTY allocation. The server PTY and the synthetic writer’s controlling PTY are distinct. For the no-PTY case connect the writer by pipes and start it without a controlling terminal. The late-release comparison uses [M17.1e](../input/study.md#m171e) and its actual successor on this transport. For a separate activation observer replay each measured history from a fresh browser widget. Resize it at the recorded points, move the pointer off the row before each redraw and compare label, neighbouring controls and activated destination. Exclude clicks if the controlling text changes. No URL should be opened. A retained target without successful activation remains a distinct result.

## M16.1c

The first Zellij command selected an existing session that did not exist. The new-session form reached the desktop integration wizard instead of the child. Disable the setup screen with the built-in configuration setting in the disposable profile, keep the layout and grid criteria and run that one arm separately. Name the fixture `tc-probe` within the private socket directory. Retain no setup UI traffic. Verify that the client and private session close.

## M16.1d

The [setup-free run](failed/default-shell.json) displayed the default shell instead of the requested layout command. Point the disposable profile's default shell at the same probe and require its readiness signal. Allow the built-in status rows. Record the actual pane height, label coordinates and any transformations. Keep the two grid sizes and stimuli fixed. Validate closure from a private socket observation before and after the probe.

## F32

The writer received `ESC[3;7R` in **all 18 frames**. The outer xterm.js 6.0.0 parser emitted that answer only on the direct and two SSH routes. Those returned bytes were relayed. On the other routes the response was produced before the outer grid. A nested trace cannot locate the exact inner process from that absence alone. In the Zellij run the outer cursor actually lay one row lower.

| Application to endpoint | Writer cells at entry → resize | Existing grid, before and after resize | Browser callback on label |
| --- | --- | --- | --- |
| Direct | 80 × 24 → 92 × 28 | Five linked cells | Exact URI |
| Local SSH with PTY | 80 × 24 → 92 × 28 | Five linked cells | Exact URI |
| Local SSH with pipes | No terminal dimensions or TERM | Five linked cells | Exact URI |
| tmux 3.8a, hyperlinks enabled | 80 × 24 → 92 × 28 | Five linked cells even through split and join | Exact URI |
| Screen 4.00.03 | 80 × 24 → 92 × 28 | Text only, moved down four rows | None |
| Screen inside tmux | 80 × 24 → 92 × 28 | Text only, moved down four rows | None |
| tmux inside Screen | 80 × 24 → 92 × 28 | Text only, returned to row 1 | None |
| Zellij 0.46.1 with status rows | 80 × 22 → 92 × 26 | Five linked cells, moved down one row | Exact URI |

Case names in the records list the outer program first. On both sides of the split the outer client and grid stayed at 80 × 24. Only the writer, controlling PTY and tmux pane changed to 40 × 24. The client pixel fields were zero. The pane PTY reported 640 × 768 then 1,280 × 768 on rejoin. Those numbers do not establish physical pixels at a headless grid. The writer and controlling PTY agreed where present. The SSH server PTY was resized separately and also reached 92 × 28.

Screen by itself lost the target before the first client grid. Adding it to the successful tmux route in either order retained the text without URI bytes. No URL was opened. Each of the 54 [browser clicks](clicks.json) targeted the replayed cells in a fresh widget per path, with pointer movement across rows between stages as in F31. All neighbouring brackets were inactive. This measures the configured browser handler on the captured display bytes. It cannot establish the gestures a person needs in an interactive multiplexer.

[The container comparison](container.json) ran on a [hosted Ubuntu machine](https://github.com/promptctl/terminal-capabilities/actions/runs/49434739493). Two read-only Ubuntu containers shared the same image and private terminal name. With the entry absent, `infocmp` failed and both `tput` invocations exited 3. With it mounted, the requests produced 256 and the exact cursor movement. Both still wrote the same framed link. This check ends at the PTY bytes.

The SSH link was a private socket pair with ephemeral keys. No account, network latency or remote mount was involved. The writer and allocated server PTY were separately controlled. [F36](../input/study.md#f36) measured the deliberately delayed release across this channel on a native host. Only the successor saw the held bytes. A4 and B1 should identify the earliest **observed** loss and distinguish the resolver, grid, return channel and handler. C3.1 should record who supplied each size and when. TTY status, TERM and local terminfo describe only the process-side evidence.

### Reproduction

[E27a](E27a.json) contains the direct and SSH cases. Exclude its four pane timeouts and failed session selection. [E27b](E27b.json) drained the PTY before waiting for client exit. It supplies the four working tmux and Screen cases. Only a setup summary remains for its failed Zellij launch. [E27c](E27c.json) supplies the Zellij case with checked socket creation and cleanup. Each successful case ran independently. The reader matches the replay's input digests and requires exactly one successful observation for each path.

```sh
cd research/foundations/transport
python3 -I read.py container.json clicks.json E27a.json E27b.json E27c.json
python3 -B -m unittest discover
npm ci --prefix ../../display --ignore-scripts
npm ci --prefix .. --ignore-scripts
uv run --no-project --with asyncssh==2.24.2 --with cryptography==51.0.1 python -I collect.py /path/to/zellij > fresh.json
node activate.mjs fresh.json > receiver.json
python3 -I read.py container.json receiver.json fresh.json
```

Use macOS with tmux, Screen, Chrome, Node 26.15.0 and the [Zellij arm64 no-web archive](https://github.com/zellij-org/zellij/releases/download/v0.46.1/zellij-no-web-aarch64-apple-darwin.tar.gz) with SHA-256 `c7180855182bfed0b25757bc4e63d9957f2988ae41685dc3ba0ffa6289d7128d`. The [first](https://github.com/promptctl/terminal-capabilities/blob/8bbcb2eb7a7485b538ed53a827b5bdb52ae61dfe/research/foundations/transport/collect.py) and [second](https://github.com/promptctl/terminal-capabilities/blob/959224a5334028eeb3e01843add9a5f8100b0290/research/foundations/transport/collect.py) instruments retain the previous launcher and cleanup behaviour. Screen printed its version and exited 1. To recapture the container arm use the [host workflow](../../../.github/workflows/observe.yml) with the container choice, or pull the image by digest from the record and pass that reference to [container.py](container.py) on a disposable Ubuntu runner with Docker and ncurses.
