# Registered terminal comparisons

The [foundations study index](foundations/README.md) links the registered methods for E21–E36. Each study keeps the initial comparison, amendments, implementation, failed controls and current interpretation together. Registration establishes what a run was meant to measure. A subsequent correction needs its own evidence.

The [original notes](../design-docs/02-experiments.md) suggested these contrasts. They are exploratory observations. These procedures are for new runs. Keep the old tables available even where fresh controls change their interpretation.

## Q01.2 · M01.2

Does a detached pane’s reply track the value of its two background settings? An implementation returning a fixed value could pass [Q01.1](questions.md#q011). Give a second investigator the [written procedure](README.md#m011) without the original program or data. Use three fresh servers on the same build. The default and `#123456` cases repeat M01.1. Set both backgrounds to `#abcdef` on the third. Apply the same isolation, request, timing, readback and restoration checks to each.

A silent control followed by `1212/3434/5656` and `abab/cdcd/efef` supports tracking both test values. A fixed reply is contrary evidence. Classify unknown replies and missing configured responses as inconclusive. Distinguish independent implementation on the same machine from independent host coverage. Neither contrast identifies which style option matters.

## Q02.1 and Q03.1 · M02.1

**Question.** On which paths does an OSC 8 target survive repaint, and what happens to a requested curly underline? A raw URI can survive in the wrong place. An underline request can also change inverse video. Test link scope independently of style.

**Controls.** Use a clean 80×24 PTY with outer `TERM=xterm-256color` and no upstream discovery replies. Keep the emitter and replay engine fixed. Compare a direct writer, tmux with default client features, tmux with only `hyperlinks` added, only `usstyle` added, both added, and GNU Screen. Use fresh private sessions with user configuration disabled. Record tool and terminal description identities. Never infer an ordinary attached client’s defaults from this silent receiver.

**Stimulus.** On one line write `P` plain, `U` with SGR 4, reset, `C` with SGR 4:3, reset, `[` plain, `there` within OSC 8 for `https://example.org`, close OSC 8, then `]END` plain. Use BEL on both OSC strings. No adjacent label contains a URL. Verify the entire `PUC[there]END` row before teardown. Capture all client output until that frame, preserving the exact input and frame boundary. Delimit it by the painted suffix. A timer only bounds a failed attempt. A missing row, incomplete write, unverified route or failed cleanup invalidates the run. Preserve the failure separately.

**Checks.** Replay the captured client output from a blank grid with the engine and options recorded. Inspect all 13 cells. Check the plain and single-underline controls first. Record the underline and inverse attributes of C and whether they leak to either neighbour. Check the URI on every label cell and the absence of a URI on both brackets. Accept a rewritten identifier or terminator if the target and scope survive. Distinguish absent, changed, partial and leaking targets. If the direct control fails, investigate the fixture before attributing any difference to a layer. A failed plain or single-underline control on one path limits what that path can establish about style. Retain its other observations.

**Host observation.** To establish activation, mount the frame in a named host with automatic linkification disabled. Activate a label cell and each bracket separately. Capture the destination supplied to a local handler without navigating. A control activation on either bracket invalidates the attribution. Record visible appearance separately. If either check is unavailable, report it as unobserved. Parser attributes alone cannot establish host behaviour.

## Q04.1 · M04.1

Do the detectors give the same advice for the same descriptor and settings? Recreate the fourteen rows of experiment 1 in fresh Node processes with the exact package versions in those notes. Include the baseline with stderr alone redirected, then both outputs redirected. Change only the declared environment and output destinations. Keep stdin constant. Supply no CLI colour flags. Verify actual descriptor types inside the process.

Retain package resolution including vendored dependencies, both writers’ answers, raw colour depth when available, interactivity and Unicode hints, plus the actual terminal-link output for a fixed label and URL. Compare each answer with its baseline, especially NO_COLOR, CI=false, empty FORCE_COLOR and the two VTE spellings. A mismatch between a label and a descriptor or a failed child invalidates the comparison. Detector results describe these package builds. No physical terminal or font is established by injected hints.

## Q05.1 · M05.1

Which responder does a program actually hear? Send the nine requests in experiment 2 in the listed order. Compare fresh detached tmux and Screen sessions with both nesting orders. Keep caller hints fixed across paths. Use clean configuration and private sessions. Record the pane environment, builds, exact requests and replies, timed observation windows and restoration. Preserve status 0, status 2 and silence as three different outcomes. Bound reads to 150 ms per query on a private child PTY with no keyboard input. A short write, unpaired streams, truncated collection, failed nesting or failed restoration invalidates that path.

For the parser control use a fresh 80×24 xterm.js headless 6.0.0 grid and collect replies in write order. Check initial cursor position without a printed prefix on every path. Separately query mode 2004 before enabling it, while set and after restoring it. For Q09.1 measure cursor advance for the five strings in experiment 2 on fresh lines. No font or visual order is observable there.

If replies track the inner layer across both orders, attribute them to the interface facing the child. Identical replies alone cannot identify a product. Record contradictory observations and their scope. These controlled probes do not establish behaviour in an interactive application sharing input with a user.

## Q07.1 · M07.1

Can we reproduce the three [published source comparisons](../design-docs/03-paths-and-versions.md) from immutable inputs? Resolve both tags in each pair to commits. Compare the same file on each side. Check that the containing dispatch or table exists on both sides. Inspect the surrounding code to distinguish a live handler or entry from a comment, unused string or declaration.

* In Alacritty v0.10.1 and v0.11.0 inspect the OSC dispatch in `alacritty_terminal/src/ansi.rs` for OSC 8 and a call setting a hyperlink.
* In tmux 3.2a and 3.3 look for the named `allow-passthrough` option in `options-table.c`.
* In tmux 3.3a and 3.4 look for a registered `hyperlinks` client feature in `tty-features.c`.

Record tag, commit, path, file digest and located entries. If either source is unavailable or the containing code moved, stop that comparison. Presence in both or absence in both contradicts the proposed difference. Absence in this file leaves alternative implementations unresolved. These comparisons cannot establish the first working release, installed patch level, active settings or visible effect.

## Q19.1 · M19.1

Where does a detector’s result enter an application decision? Take the [19 callers](../design-docs/01-current-practice.md#the-call-sites) as a fixed sample. Preserve a reviewable source snapshot for each case, including the extra backend or manifest when the claim depends on it. Resolve the cited refs once per repository and ref, then read the files at those commits. Record the repository, path, ref, commit and digest. An unresolved ref, missing file or mismatched digest cannot support a claim.

For each case inspect the actual use of the result. Check the writer, preference, fallback, cache or event owner against the earlier account. A dependency list without a call site is insufficient. If the source differs, retain the earlier account and identify the changed path. A pinned source observation supplies a testable lead. Verifying actual execution still requires a named installed build and appropriate runtime control.

## Q06.1 · M06.1

**What can a new reader tell about a reply?** The old [nine-query study](findings.md#f05) ends each observation at a time boundary. An old reply could arrive in the next window. Test generation and delivery separately. A cursor position report (CPR) carries row and column. The controller knows which request caused the reply. Inspect what the receiving reader can infer without that log.

**Delivery.** On a fresh, paired raw PTY, relay CSI 6 n to a scripted endpoint and return a controlled CPR. Compare the direct path and the same PTY arrangement with a private same-host AsyncSSH binary channel between the PTY master and the endpoint. Use fresh test keys, no login shell, user agent or external host. Verify bytes at transport boundaries. Keep one monotonic time base. Separate SSH setup from the trial. This measures a laboratory exchange, including the relay.

* On each warm path request 20 distinct successive positions (row 1, columns 1–20) serially, one sample per position. Record the request, returned bytes and time from write start to complete read. Report n, nearest-rank median and p95, and misses of the 200 ms candidate budget. Allow a full second from the PTY master’s response write before classifying a missing or incomplete sample. Keep those observations separate. No retries or inference about network tails.
* For the handoff cases use row 1, column 1. Exercise prompt delivery to reader 1, a silent endpoint, a reply queued before cancellation, a reply released only after reader 2 takes over, and a fresh identical response to reader 2. For the last two issue the same second query after cancellation and deliver just one response, from different requests. Observe the first request at the responder before cancellation. In the queued case independently verify readability before handoff. Retire the first reader and acknowledge the second on the same PTY without flushing. No elapsed delay can stand for an acknowledgement.
* Include distinguishable ordinary input on each side and bracketed paste containing the same CPR bytes. Account for the order and multiplicity of all unrelated bytes. Record actual reader buffers and the release order separately. Observe silence for at least 50 ms on the receiving side. Restore the original terminal settings only after collection. Report the forced delays separately.

Identical reader-visible requests and nonempty input in the held and fresh cases defeat attribution by those bytes alone. A different payload, a source marker, loss or transformation changes the conclusion. An unreadable positive control, missing gate, short observation, mismatched transport, short write or failed cleanup invalidates the affected comparison. Preserve the failure. Distinguish bytes already queued from bytes sent after the handoff.

**Generation.** In fresh 80×24 @xterm/headless 6.0.0 instances compare a CPR at a fixed position with and without a synchronised update. Query private mode 2026 before, within and after. The active control must show reset, set, reset. Keep a continuous ordered log of writes, parser completions and data events. Submit the close after the probe write completes, independent of any response. A CPR before the close write disproves necessary deferral for this parser. An answer only after the close or an unanswered probe needs separate reporting. This cannot establish GUI paint timing or the behaviour of another engine.

## Q08.1 · M08.1

**Does a shared pane have one display and one identifiable return path?** Reuse M02.1’s plain, single, curly and linked cells on one continuing tmux pane. Use a private configuration with status and titles off, 80×24 client PTYs, outer `xterm-256color` and silent discovery. A declares `hyperlinks,usstyle`, B uses defaults. Replace B with a new C declaring both. Record effective features, attached set, dimensions, continuity of the pane and redacted client identities. Test B alone, B+A, A alone and A+C. Use a fresh suffix per phase. Inspect each actual client output independently through that suffix, preserving startup and repaint bytes. Check the entire marked row and attributes as in M02.1. If A’s redraw varies with its peer or both clients get the same handling despite different features, report it. A previous frame replayed on attach is not a fresh stimulus.

**Return path.** In the shared phase, send native CPR with both clients silent. Separately send a DCS tmux passthrough wrapper containing a cursor move and CPR with `allow-passthrough` off and then on. Check the gate setting, outward request on each PTY and pane input separately. Use a distinctive position away from the origin. Keep discovery traffic and test traffic separate. Use ordinary synthetic input on each client to check the route. Record what reaches the raw pane even if a CPR is transformed or consumed.

After verified outward delivery, supply a synthetic CPR from B and hold the pane read until B has left. Check for pending input before departure. Hold A’s response to the earlier request until C is attached and a new marked frame has been observed on both clients. Then compare it with the same response to a fresh request from C. Bracket each injected reply with ordinary input and observe a bounded read of at least 150 ms. Record release and actual reads in order. A departed client cannot transmit through its old PTY after detach.

Preserved bytes without an origin marker would demonstrate ambiguity at the pane. Silence on both paths cannot establish that. Missing or transformed replies are results if the controls pass. A failed input control, unverified membership or route, incomplete frame, changed dimensions, a second pane or failed restoration or private-session cleanup invalidates the relevant contrast. Report the failed stage separately. These scripted clients test tmux handling and transport. Appearance, activation and the decisions of real desktop clients require independent host observations.

## Q08.1 · M08.2

Repeat [M08.1](#q081--m081) with stronger controls. The earlier recorder treated any failure of a session lookup as proof of removal. The grid reader could accept an old row followed by a new suffix. The gate also changed between the second and third displayed rows. Retain the earlier streams for reanalysis.

* Use passthrough on for **all four** marked rows. Switch it off after TWO, verify the gate and membership, perform the native and blocked probes, then enable it and verify again before FORWARD. Keep the remaining requests, keys, queue and handoff order unchanged. Record the pane TERM and digest of the outer terminfo entry without local paths.
* At every WIPE inspect the entire first row for emptiness and the second row for the new marker. At SHOW verify the new marker and the complete styled row. Challenge with an old row, new suffix and missing erase. Report effective feature mismatches separately. A changed or missing post-detach read after a verified queue is a transport observation.
* Check that the private server process exists during setup and is gone after the pane finishes. Verify client exits, exact fixture restoration after teardown, pane restoration and session removal. An arbitrary command failure cannot establish cleanup. Preserve failures separately from valid comparisons.

## Q04.1 · M04.2

Follow the [installed writer protocol](implementation/A4.md#registered-comparison). Collect the four combinations with a new process each, private descriptors, no stdin and a dedicated report file. Record the archive, collector and child digests. Use the same condition for the one-shot call and held snapshot. Inspect the entire stream at EOF, including framing around the non-URL label and a separate visible destination. A different answer under valid controls is a result. An absent stream, incomplete trial matrix, mismatched descriptor or failed child invalidates the comparison.

## Q04.1 · M04.3

Compare an installed colour renderer with the same child stdout pipe in automatic, explicit force, pager and machine cases. Set TERM to xterm-256color, supply no input terminal, and use the same JSON document for every case. Change only the declared role and FORCE_COLOR. Check a real FIFO descriptor in the child, the complete output bytes at the next process, and exact payload recovery after stripping the chosen style. Pass the pager sample through `less -R` with output redirected to the observer, which measures transport only. An invalid descriptor or incomplete read invalidates the comparison. A styled machine document or invalid JSON fails the caller. Record the reasons independently on stderr.

## Q02.1 and Q03.1 · M02.2

Replay the six complete E04 frames without modification in fresh 80 × 24 kitty parsers as a second engine beside xterm.js. Record the engine and system version, source and tool digests, text, cell URI, underline and inverse flags. Keep the label, brackets and following reset in view. Check the direct positive and the plain and single-underline neighbours. Reject a mismatched source, incomplete row, failed direct effect or missing control. Report a changed test effect as an observation. A differing ID with the same target and scope preserves the link. Compare separately to E08 browser callbacks. This replay measures grid interpretation only. It cannot establish painting or a click in kitty.

## Q06.1 · M06.2

Use a newly installed Node consumer on fresh private POSIX PTYs with both standard terminal descriptors on the same slave. Send the keyboard flags and primary device attributes queries once each under raw input with echo disabled. Hold replies beyond the caller’s 40 ms individual budgets. Verify both deadlines, close the first owner and signal the controller out of band. Retain the same input path and unchanged grid for the successor. Compare the original requests against expected bytes. Require the successor to skip reissuing either shape.

Restore canonical input and the original echo state before delivering the scripted E31c flags and E06 DA1 replies together with NEXT and LF. Repeat with only echo off and with only NEXT at ordinary echo. Record the exact next line, bytes at the master, order, elapsed time, local flag transitions, cleanup, collector and package identity. Bound all reads. Reject a wrong request, misplaced release, missing NEXT, lost pairing, extra query, failed termios restoration, leaked input claim or failed child. Report changed valid lines and echo patterns separately. Echo bytes do not establish a rendered effect. This tests a real kernel line discipline with controlled arrivals, without attributing timing or simultaneous generation to a terminal.

## Q02.1 and Q03.1 · M03.1

Generate a private OSC 8 link on a non-URL label and single, double and curly underlines. Compare plain and decorated versions in the same locked browser terminal, with a clear in between. Observe the written frame, plain neighbouring cells, each style, pixels, the complete activation target on the label and adjacent clicks independently. Include a known direct activation control and a plain row. A missing marker, wrong grid, stale cleared surface, missing direct positive or activated plain control invalidates the comparison. A changed valid style or target in the measured frame is a result. Capture only synthetic content. Block navigation. Record the engine, browser, stimuli, observer versions and cleanup.

## Q14.1 · M14.2

On fresh private foreground PTYs with separate input and output pipes, establish bracketed paste independently as set or reset in xterm.js. Obtain the adjacent DECRQM 2004 answer through the terminal. Enable paste for the app if needed, accept a fixed selection or cancel, interrupt the foreground child or fail a write after enabling. Observe a separate restoration fault as a positive control for a leak. Bound waits and check the actual child, descriptors, data, raw terminal traffic, return bytes, status and local flags. Compare the next browser-generated paste immediately after application exit with the prior mode, before fixture teardown. Preserve restoration errors even if another operation failed. A failed setup, wrong foreground process, missing input control or failed observer cleanup invalidates the run. A complete changed paste is evidence. Use E30 separately for the resumed editor's accepted bytes.

### M03.1 amendment after the first pointer control

The first pilot moved outside the widget between frames. Its cleared pixels and empty grid still gave the earlier click target. The plain control failed. Keep that trial separate. Vary pointer travel by visiting another row inside the widget before re-entering row one, so the browser can refresh the hit test. Keep the other stimuli unchanged. Interpret a successful contrast only for the observed pointer path.

## Q06.1 · M06.3

Run an installed CLI and interactive renderer against the same descriptors. Compare paired PTYs, stdout and stderr split in each direction, input from a pipe and a pipe feeding an actual terminal parser. Inspect the complete streams independently at the readers. Supply host declarations separately from intrinsic stream facts. Compare automatic output and explicit link intent on the pipe. No terminal request may reach a pipe or use an unpaired return path. Reject an incorrect descriptor or missing marker.

With one host input loop on a fresh PTY, use a real emulator-generated cursor reply. Release the same reply promptly or only after the host closes its frame and transfers ownership. Send known keys around the exchange and a final NEXT line. Check query bytes and count, ordinary keys in order, duplicate consumers, actual successor bytes, elapsed time, snapshot and reason, possible late reply and cleanup. Capture terminal flags before and after the host. A missed ownership barrier, unverified control, truncated frame or failed fixture invalidates the contrast. Report any changed valid delivery. This observes synthetic schedules and actual reader behaviour, without inferring network latency.

## Q08.1 · M08.3

Compare the installed CLI and interactive snapshot on a direct PTY, Screen and a private tmux pane with one hyperlink-enabled client, then with two simultaneous clients of different features. Use an independent terminal parser on the actual received bytes, verify each client's membership, label, adjacent controls and link scope. Ask the APIs for per-client explanations and common delivery. Measure the fallback separately from a deliberately emitted reference link on the same path. Observe the output from each client independently of the detector. Hold the product-specific setup in the fixture. Record versions, timing, settings, redactions, teardown and any pilot failures. Reject missing clients, incomplete framing, an absent direct positive or failed cleanup. Preserve different valid effects and distinguish grid interpretation from activation.

### M06.3 amendment after a failed exit control

The first six runs started the child under raw settings. Configured flags matched immediately after returning to canonical input and differed after child exit on every path with a terminal descriptor. Hold the application and browser fixed. Vary only whether the host sets raw before spawning the runtime or at a barrier after it has initialized its descriptors. Compare flags at launch, during application input, after canonical restoration, after child exit and after a final fixture reset. Keep the raw-launch contrast separate from the adoption check. Include the all-pipe negative control. The post-exit observation can constrain host sequencing without identifying a specific runtime subsystem.

## Q13.1 · M13.6

Compare [the original Warp launch](foundations/macos/study.md) with a dedicated disposable Mac desktop. Keep the M13.1 synthetic child and direct and private tmux paths. Record guest and signed app identities. Associate a launch marker, foreground process group and actual PTY before attributing any response. Observe the fixed cursor control, synthetic patch, timing, terminal replies and restoration. Use the four E22 pairs as historical controls. Record the child and host versions independently. A failed launch, missing foreground child, missed surface control or blocked desktop leaves the corresponding effect unmeasured. Close the private processes and remove the guest.

Compare [the Xvfb pilot](foundations/linux/pilot-log.md) with isolated Ubuntu desktops running a window manager and a verified compositor. Keep the named M13.2 direct and pane paths, the two RGB patches and the input key. Verify the child’s readiness, unique host window, marker, cursor control, resize, actual input and exit. Compare a composited crop at the known window with the client capture where available. Keep only marked private surfaces. Check whether title decoration, initial pixel geometry, focus or rendering explains missed controls. Retain versions and changed settings. A changed reply, colour or ordinary key is a result when its own positive control holds. A missing child, ambiguous window, unverified surface, missing foreground control or failed cleanup cannot establish missing capability.

### M13.6 amendment after E46a/b

The first direct cursor query missed its positive on kitty on Ubuntu 24.04 and Ptyxis on 26.04. Keep those outcomes. For direct GNOME Terminal, kitty and available Ptyxis repeat the startup protocol in new disposable desktops. In each child ask the same CPR again after the host opens the window, sends x and resizes it. Move to row 3, column 7 and demand an exact response in a separate 250 ms window. Compare early and later receipt within the same process. Require a foreground PTY, actual x, changed grid and restoration. This distinguishes a working late path from a persistent missing control. It cannot isolate elapsed time from the change in size, focus and prior traffic.

### M13.6 Mac screen contrast

If the default Warp block does not establish the fixed cursor control, use a fresh child of the same build with the same workload on the alternate screen. Request 1049 set on entry and reset in cleanup. Record both requests, actual cursor replies and restoration separately. Compare the two surfaces only after establishing foreground ownership. A successful alternate-screen reply cannot establish support in an ordinary block.

### M13.6 amendment after E46c/d

The two GNOME markers have the same counts yet differ by one column and twenty rows of pixels between the window and desktop samples. This shift could exclude the entire first row of text from the desktop crop in kitty and Alacritty. Keep the launch and child procedure. Measure the absolute client origin with xwininfo on the same window. Record its displacement from xdotool, compare both crops and the client raster, and check position as well as pixel counts. A control with no displacement should retain the same counts. Limit any conclusion to the marked area at that geometry.

## Q13.1 · M13.7

Extend [M13.5](foundations/browser/study.md). In an isolated VS Code profile create a single terminal with a dedicated test extension and a foreground Python PTY. Check the process ID against the extension's process handle without retaining it. Pair the extension's active terminal with the only visible widget, a new synthetic stripe on a previously clear row and the exact position reply at 3,7. Record build and host separately from engine and browser policy. Change the space available in the workbench. Compare widget geometry with the guest's own grid, marker and reply again. Require the same child through restoration, terminal close and clean app exit. Time out and retain a failed setup if attribution breaks.

Keep an OSC 8 label and adjacent brackets on row one. Use hover only, with no external navigation. On a different row put plain `[there]` and install a local link provider over the five letters. Intercept those callbacks in the test extension. Compare label and both neighbours, replace the provider while the pointer stays on the label, then move away and return. Record which provider received each gesture independently of which was registered. A missing control leaves the affected comparison unmeasured. A stale or changed callback with working controls is a result. Record handler access limits separately from a negative. Use no existing workspace, user extensions, clipboard reads, unrelated input or saved screenshots.

For a dedicated authorised Codespace and Google Cloud Shell, identify the frontend and backend independently. Use the same foreground marker, paired resize and neighbour observations where available. Record service access separately. Missing workspace access leaves the operation unattempted. Do not draw conclusions about a hosted session from a local editor or a provider's documentation.

## Q13.1 · Provider positive after replacement · M13.7b

E47a saw A at the stationary point after registering B, but the return click produced no callback. Keep the label, target and gesture. Check B first in a fresh editor and compare replacement in both orders. Before and after replacement pass through both brackets before a further centre click. Require the active terminal, unchanged screen and child pair. Retain the order of offers and callbacks per click and distinguish a missing positive from a callback to the prior provider. Record an unlinked comparison with the local provider disposed after leaving the row. Do not click the OSC 8 row. A callback log following replacement cannot prove the provider fired on an unrelated path.

## Q13.1 · M13.8

Revisit [M13.3](foundations/windows/study.md) and [M13.4](foundations/wsl/study.md) on one fresh Windows Actions desktop. Use the same pinned Windows Terminal, ConEmu, WezTerm and VS Code frontends. Vary native Python versus a foreground Python process in a private Ubuntu 24.04 WSL2 distribution. Check the editor's remote authority and Linux-side process independently. Include a fresh allocated console. Compare the visible serving window, its owning executable, the console mapping and the foreground child. A title or a zero-sized console handle alone is insufficient.

In each terminal compare two sizes. Change only the top-level window rectangle through the desktop API. Do not resize the PTY, pseudo-console or text buffer directly. Observe the window and process throughout. At each size compare the child grid with an independent writer's grid and a visible pattern at known cell locations. Capture only private marked content or derived measurements. Use an initially blank control. Check for the pattern before attributing paint, including in the editor. Test the foreground return path with a synthetic key. Record modes, exact cursor and attribute requests, timed returns and the unknown control separately from redraw. No link clicks. A missing child, ambiguous surface, failed write, unconfirmed foreground input, timeout or failed restoration withdraws the corresponding comparison. Keep changed valid answers, stable grids after actual window changes, and obscured or missing controls distinct.

The writer can inspect only its own handles, grid and replies. Only the outer observer sees the window bounds and pixels. An editor can also report its terminal backend. Preserve build, path, versions, observer and child digests, timings, cleanup and failed setups. Stop only the disposable processes and distribution used here.

## Q13.1 · M13.8b

In the [first run](failed/E48a.json), the last cursor position intersected the top-left block. A portion exactly one cell wide was absent on two WSL paths. Move home after the four queries, leaving the same layout and sampling rules. VS Code's native terminal had visible output but missed the key. Ask the editor to focus its own terminal again immediately before the test key. Record that request. The host must still verify foreground ownership and the child must still receive x.

Collect the new-console mapping and direct console-server children even when no visible surface can be established. Explicitly request a normal visible launch. For WezTerm compare the earlier Software launch with the same build requesting a WebGPU fallback adapter. Observe the actual foreground process, readiness, frame and key. Categorise startup errors without retaining logs. Wait for the owned editor processes to release their files before confirming removal. The first run did unregister its private distribution but failed that last filesystem check. Keep it as a failed pilot.
