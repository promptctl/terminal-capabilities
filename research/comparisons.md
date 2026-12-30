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

## Q20.1 · M20.1

Use the installed [npm ls](https://docs.npmjs.com/cli/v11/commands/npm-ls/) offline in a disposable project with no inherited configuration, scripts, update check or user cache. Contrast a valid manifest with one unmet required dependency. The failed command should return nonzero, supply a parseable JSON document identifying the missing dependency and give a useful error on stderr. Treat those as separate outcomes. Save actual sink bytes and status. Use controlled paths or explicitly substitute a stable token for private prefixes. Inspect decoded fields as well as raw bytes.

* Change stderr between a PTY and a pipe with stdout piped. Compare two separate plain pipes with redirection into one plain pipe. Identical TTY bits predict the same colour advice in the latter pair. Does that suffice for the machine reader? Keep one transcript for a merged sink.
* Compare automatic styling, explicit denial, `NO_COLOR=0` and `FORCE_COLOR=0` on the same topology. Compare human and JSON output with the same forced colour and descriptors. Keep parse success, the actual diagnosis and SGR distinct.
* Separately exercise an integration using npm's installed display layer. Give the same linked diagnostic to a direct writer and to the actual formatter. Verify whether a complete OSC 8 link to the intended destination survives on the receiving side. Check a readable fallback. Keep client support, encoded bytes, and activation separate. Record any information the adapter needed outside the [proposed call](../design-docs/07-architecture.md).

A missing fixture, changed routing, truncated capture, unrelated application failure or failed positive control invalidates the affected comparison. A lost link or unparseable merged report is an outcome. Keep control cases distinguishable from the unmodified CLI.

## Q21.1 · M21.1

Use installed fzf with piped candidates and a separate result pipe on a fresh foreground controlling terminal. Supply only synthetic data. Verify the descriptor layout. Keep the actual interactive program, including any terminal queries. Use a real terminal engine to receive output, generate replies and encode paste according to its current mode. [A reported shell-widget regression](https://github.com/junegunn/fzf/issues/4887) makes the next reader an independent observer.

* Start bracketed paste set and reset. Verify the starting behaviour. Await the prompt and candidate state, type part of a non-default match, paste a necessary substring, then type the final part. Wait for evidence of the selected match before accepting. Check the actual query, selected record and exit. Include a cancellation control. A different result with part of the input omitted must be possible.
* Contrast normal delivery with a set-mode run withholding the mode report alone. Log the request and actual generated reply before withholding it. Preserve other traffic. Only claim an intervention when the target reply was observed. Distinguish a failure to restore from a wrong initial assumption.
* After application exit and terminal processing, inspect terminal settings and pass ownership without flushing to an acknowledged successor. Generate another paste through the same engine. Inspect actual input at that reader. A clean result pipe predicts neither correct paste boundaries nor clean input on return.

Record tool and engine versions, PTY geometry, output, reply and input order, status and teardown. Missing activation of the intended route, failed setup, timeouts and unverified ordering limit conclusions. A real selector with scripted input is evidence about the program and that engine. It cannot establish how a particular shell editor consumes the result.

## Q22.1 · M22.1

Follow [the WezTerm startup report](https://github.com/wezterm/wezterm/issues/7918) on a named native build with keyboard support enabled. Use isolated processes with a private configuration and fresh paired PTYs. No user keystrokes, clipboard, shell or remote account. Record the executable and configuration, actual grid, invocation, relative monotonic times, bytes, application outcome and cleanup. Keep the original report's version and the measured build distinct.

* Compare the keyboard flags query followed by primary device attributes, and a cursor position report at a known location. Use a quiet control and an update requested with DEC private mode 2026. Check mode queries separately from the keyboard exchange. When testing the raw operation, issue the close independently of replies after a bounded interval beyond the proposed 200 ms budget. Keep a continuous read across close. A response buffered past that boundary is different from silence throughout. Confirm the passive and active states if the host reports them. A missing mode answer limits state claims.
* Run the installed or built [Crossterm keyboard capability call](https://docs.rs/crossterm/0.29.0/crossterm/terminal/fn.supports_keyboard_enhancement.html) with sole input ownership, both before the update and inside it. Hold all other choices fixed. Capture the library result including errors, elapsed time to return and the point the application can finish the frame. Observe later input on the same PTY after release, without a competing reader or a flush between owners. Compare with the raw exchange. A quick answer in both, a late answer, a different result and no response are distinct outcomes. The user's concern is first-frame delay and lost capability. Command completion alone cannot establish paint timing.
* The [parser result](findings.md#f06) predicts that a cursor answer need not wait for close. Explicitly check whether the host, query family and call order change that result. If delivery differs, isolate the effect by changing when the same application asks before proposing a general timeout.

Use fresh boundaries between cases, enforce a watchdog, restore terminal state, and verify exit of the dedicated host. A missing launch, invalid control, unexpected input, disturbed clock order, failed restoration or unverified termination cannot establish a negative. Retain incident details without arbitrary input or identifying metadata.

## Q23.1 · M23.1

E17 found a slow call, an error and keyboard replies for the next reader. Check which parts survive a change of caller. Run a minimal [Ink](https://github.com/vadimdemedes/ink) application using the public render and input hooks under native WezTerm with the E17 configuration. Keep the native host, child PTY, application text and key fixed. Record versions, child output through shutdown, application key events, native flags, reply release order and cleanup. Do not install a second reader on Ink's input.

* Use keyboard detection disabled as a negative control, auto with the native answer delivered promptly, then auto with only that answer held past Ink's 200 ms detection timer. This last delay is induced. Observe the real request, reply and first completed output independently. Measure where the request sits relative to the application's actual synchronised writes. Look for an enable and a matching release, even if the control or baseline disagrees with expectations.
* On the native side of the relay, query active flags before starting the child, after receiving a complete frame and giving the child time to process its answer, and after it exits. Keep these three independent observations out of the child PTY. A mode change in the host and an application's decision to request one are distinct. When the controller withholds a reply, release it to the still-running input owner before sending the test key.
* Supply one ordinary synthetic key through the child PTY. Check exactly what the application's public hook receives and whether the child exits. A first frame, a valid mode or a clean teardown cannot prove key delivery. Do not infer physical keyboard encoding from this injection.
* A missing entry control, unverified timing, extra host input, incomplete frame, competing reader or failed teardown limits the comparison. Record failures explicitly. An absent enable after the delayed release, leaked control bytes or altered terminal state is a result.

## Q23.1 · M23.2

The [pilot](failed/P23a.json) exited successfully but the recorder treated any stderr output as a failure. It discarded that stream. Repeat M23.1 with the same piped stderr, keeping it as a separate observed sink through process exit. Preserve cursor-show commands if present even though stderr is a pipe. Report other content as a separate failure after checking it for local identifiers. Confirm the zero status and public hook record independently. Bind the native host and configuration to the E17 build being compared. Compare actual flags with the requested operations and account for both stdout and stderr restoration.

## Q24.1 · M24.1

Repeat the prompt Ink route from M23.2 with a fresh inner PTY per case. Change only the starting ECHO bit of that PTY. Keep the native executable, application, flags query, child options and injection of x fixed. Record the starting local flags and sample them immediately before and after forwarding the complete answer. Read output continuously. Look for the caret representation of the actual answer after release and before the first frame, including across read boundaries. Check flags and the public hook as separate outcomes.

If local echo explains the printable bytes, they should appear with echo on and disappear with echo off. A copy in both cases would weaken that explanation. If Ink changes either state before or during delivery, or a response arrives after the first frame, report the schedule and withhold that contrast. Require the same frame, timing, ownership and cleanup checks as M23.2. Sampled flags cannot rule out a change between samples. Bytes forwarded for display do not establish what was painted.

## Q25.1 · M25.1

Replay the complete fzf output from the four initially set E16 comparisons, report delivered or withheld and accept or cancel. Use the same xterm.js engine and check paste encoding against the recorded successor before running a new owner. This reconstructs terminal state. It does not continue the old kernel session.

Start an installed zsh with its native line editor on a private foreground PTY, controlled settings and no user startup files. Read a variable without executing the text. Compare normal editor output with a relay withholding only its bracketed-paste enable before the prompt. Keep the editor's own key bindings intact in both. Log the actual command before suppressing it. A reset on entry could persist, or the editor could repair it before the next paste. An effect in the withheld case alone would show that the holder of the terminal matters.

Use an engine-generated paste of A, Ctrl-A and B. In Emacs editing mode Ctrl-A outside a paste moves to the start, so an unbracketed sequence could yield BA. Check the exact accepted value in a separate result pipe. Inspect the engine encoding, editor output through exit, final paste encoding and restoration separately. Missing prior state, absent intervention, extra replies, invalid editor readiness, incomplete delivery or cleanup failure invalidates the contrast. This measures a real line editor with replayed history and scripted keys. It does not reproduce a user's plugins or an entire interactive shell widget.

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

## Q07.1 · M07.2

Use the [C1.1 writer comparison](implementation/C1.1.md) to test whether a description lookup and direct delivery can be distinguished. This corrects the pilot numbering under M16, which concerns dimensions. On the same local build, alternate an empty database and one compiled synthetic entry. Capture the exact tool versions. Expect only the installed lookup to describe colours and cursor addressing while the literal frame survives both. Reject loss of a writer control, compilation, bounded read or cleanup. Limit the conclusion to the PTY master.

## Q05.2 · M05.2

Pair each [named advertisement and styled patch](implementation/C2.md#c21--m052) on the same foreground path.

## Q16.2 · M16.3

Compare [reported coordinates and subsequent movement](implementation/C2.md#c24--m163) under origin, wrap and scrolling.

## Q06.1 · M06.4

Separate the [host budget and independent paint observations](implementation/C2.md#c25--m064) from forced deadline interleavings.

## Q03.1 and Q18.1 · M03.2

Record the [swatches, styles and selective resets](implementation/attributes.md) in two independent parser instances.

## Q18.2 · M18.2

Use a [disposable palette](implementation/C4.md#c41--m182) and read the same entry after each change, interruption and restoration.

## Q09.1 · M09.1

Compare [the two edges](implementation/C4.md#c43--m091) on the named recipient grids, retaining the next character and mode report.

## Q09.2 · M09.2

Use [matched browser selections](implementation/C4.md#c44--m092) and the text copied by the widget independently of raster evidence.

## Q10.1 · M10.2

Compare [Sixel delivery and independent raster controls](implementation/C5.md) through scroll and resize.

## Q10.1 · M10.3

Compare [Kitty placement and acknowledgement](implementation/C5.md) during scrolling and deletion with F40.

## Q10.1 · M10.4

Measure [inline display, multipart and a private transfer sink](implementation/C5.md).

## Q11.1 · M11.2

Check [tmux copy policy](implementation/C7.md) on a private client.

## Q11.1 · M11.3

Compare [clipboard outcomes](implementation/C7.md) in a memory-only receiver with independent directional grants.

## Q16.1 · M16.4

[Separate controlling and output devices](implementation/geometry.md) while resizing only the widget and writer. Preserve the initial cleanup failure.

## Q16.1 · M16.4b

[Change disposal after the final read](implementation/geometry.md) and compare received replies with occupied cells and the unchanged controlling device.

## Q14.1 · M14.3

[Screen transitions](implementation/C3.md) check independent main, alternate, history and cursor observations with cancellation and omitted exit.

## Q22.1 · M22.2

[Bounded synchronized updates](implementation/C3.md) compare response timing and calibrated open and closed surfaces across direct and pane paths.

## Q17.1 · M17.2

[Key-event comparisons](implementation/key-events.md) separate targeted host encoding, received bytes and public application events.

## Q17.1 · M17.4

[Focus and paste](implementation/C3.md) vary initial state and availability of a mode report. Observe the next paste on suspension and exit.

## Q17.1 · M17.3

[Mouse events](implementation/mouse.md) compare tracking, encoding and units separately on direct and pane paths before and after resize.

## Q20.1 · M20.2

[Installed dependency command](implementation/C8.md) checks whole machine output, shared sinks and the human logger in fresh processes.

## Q06.1 · M06.5

[Renderer adoption](implementation/C8.md) compares two components sharing an input owner with real PTY handoff and failure controls.

## Q08.1 · M08.4

[Server adoption](implementation/C8.md) changes one client at equal dimensions and challenges the replacement with the old reply.

## Q08.1 · M08.5

[Observed labels and browser callbacks](implementation/activation.md) test activation independently at the cells emitted by each client.

## Q12.1 · M12.2

[Progress surface and competing handlers](implementation/C6.md) test the complete lifecycle and count alerts even on clear.

## Q12.2 · M12.3

[In-page attention controls](implementation/C6.md) compare presentation, identifiers, actions, lost responses and dismissal.

## Q14.1 · M14.4

[Title recovery](implementation/C6.md) pairs the shell and pane with the tab and window observations.

## Q14.1 · M14.5

[Cursor and pointer](implementation/C6.md) compare independent visible changes through focus, nesting and an interrupted update.

## Q15.1 · M15.2

[Shell navigation](implementation/C6.md) contrasts direct, duplicate and consumed boundaries with explicit and omitted statuses.

## Q17.1 · M17.2b

Observe [Ink's actual slave PTY](implementation/key-events.md) through suspension, cancellation and the next input.

## Q17.1 · M17.2c

[Hold the parent session](implementation/key-events.md) through the Ink child exit to avoid descriptor revocation.

## Q10.1 · M10.3b

[Require startup calibration](implementation/kitty-scroll.md) before sampling a tile.

## Q10.1 · M10.3c

[Alternate a witness cell](implementation/kitty-scroll.md) to detect stale frames.

## Q10.1 · M10.3d

[Compare the private renderer and desktop captures](implementation/kitty-scroll.md) on the same controlled window.

## Q17.1 · M17.3b

[Interrupt tracking acquisition](implementation/mouse.md) and inspect the next click and keyboard byte.

## Q27.1 · M27.1

Reconstruct the direct writer in [the C8 application](implementation/adopters.mjs) before its first probe. Use the exact 0.15.0 npm archive identified in [E78](evidence/E78.json), Node 26.15.0 and a fresh offline install. Keep a single synthetic TTY, direct path, recipient and generation. Compare hyperlink, colour, curly underline and underline colour. Record the public choices and decisive reasons, the supporting parser citation and the observation positions the explanation sets aside.

1. Control with Alacritty 0.11.0, COLORTERM=truecolor and positive host support for links, single underline and underline colour. Check the three overlapping presentation choices against E78. E78 reported parser identity in place of a link action.
2. Remove the three support declarations. Independently restore each one. Compare the resulting choices with the control and with no declarations.
3. Starting without declarations, remove the build, remove the colour hint, then remove both. Holding everything else fixed, substitute 0.10.1 for 0.11.0 to challenge the parser explanation.

Predict that the exact parser and colour hint can sustain the link and RGB choices, while the fallback underline and its independent colour depend on supplied verdicts. An unchanged style without those inputs would challenge that interpretation. Compare action and support separately. A plain URL on unknown support and one on rejection can look identical. This isolates public advice. No timing, actual display, rendering or activation claim follows.

## Q28.1 · M28.1

Use the [same installation](#q271--m271), scope, writer and no build or colour hints. Supply no preview candidate and no known progress handler. Compare plain prose with the preview, progress, hyperlink and italic fallbacks for absent, positive, negative and conflicting text support. Then request cell-based SGR drag tracking in a fresh session with no known mouse state. Hold raw support positive and compare absent, granted and denied raw permission against the direct raw input decision. Close each session.

Predict disagreement on negative text support and absent raw permission. If all the alternatives decline the same unavailable action, the predicted mismatch is absent. Compare the actual words of the actions before interpreting them. Keyboard availability might describe a cooked binding. This experiment cannot establish an attempted mode change.

For both methods, run the [public caller](implementation/delegation.mjs) synchronously in a disposable directory via the [recorder](implementation/delegation.py). Retain the exact inputs and decisions. No terminal I/O or state mutation is needed. Discard a comparison on a changed fixture, mismatched archive or caller, failed process, stderr, incomplete rows or failed directory cleanup. Challenge a changed answer and a broken input separately in the offline reader. Use a new evidence file for each collection.

## Q28.1 · M28.2

Can one diagnostic reach a person without changing a JSON report? Extend [M28.1](#q281--m281) and [F20](findings.md#f20) to a fresh packed Node 26 caller. Record the build, platform, package and tool digests. Keep stdout on a report pipe. Compare stderr on a PTY, a distinct pipe replayed through less -R with redirected output, and the same kernel pipe as stdout. Repeat on physically separate and aliased pipes with the identity of stderr withheld. Provide a known separate PTY as last choice, then remove it for a final withheld case. Give the caller the ordered roles and available sink identities before writing. No terminal support declaration, probe, or input reader is necessary.

Predict the first independent destination, the alternate PTY under aliasing or ambiguity, and decline with no safe candidate. Count the complete JSON and human line at the kernel readers independently of the returned decision. An extra byte, wrong recipient, missing or duplicate line refutes the prediction. For a pager inspect both the incoming and final bytes. Withhold a comparison on wrong topology, failed exit, missing EOF, incomplete byte counts, timeout or incomplete cleanup. Drain concurrently with the bounded npm field reader and close all descriptors before removing each private directory. Alter output and break an EOF control separately in replay. These checks concern routing and redirected pagination, not screen paint.

Separately replay E81's four text treatments across the selector, prose, links, progress, preview and attributes. Challenge a denied permission, blocked hop, transformed text, a later alias and multiple protected sinks. Expect ordinary unmeasured text to remain usable and explicit rejection or conflict to remove every plain alternative.

## Q28.1 · M28.3

Can a command read a line or one picker key while stdin carries an unrelated dataset? Extend [the support-only comparison](#q281--m281) to an installed Node 26 caller in a disposable foreground process group. Provide piped stdin, a separate report pipe and, where present, a private controlling PTY. Supply observed TTY, canonical, echo and signal handling, foreground status, reader ownership and the change grant. Record host and package versions, tool digests and the archive. Compare line only, authorized acquisition, inherited raw with no grant to change it, denied reader, absent controlling handle, and a callback failure during acquired raw input.

Predict a line callback for cooked-only access. Expect a single key under an authorized change or inherited raw mode. Neither denied nor absent access permits a callback. Require the standalone and picker choices to agree before dispatch. An independent host observes actual mode before the callback, after caller cleanup and before fixture reset. Use a readiness barrier and bounded waits. Feed a synthetic line or key through the master, then challenge the successor with a fresh NEXT line. Reject missing foreground control, mismatched pipe data, missing observations, timeout or unfinished fixture cleanup. A wrong callback, unexpected mode change or lost next line refutes the prediction, including on the induced failure. Mutate an outcome and a control separately on replay.

Replay Windows input-mode masks and failed console lookups from F29 independently. This is a comparison of supplied facts, not another Windows host run. A noncanonical POSIX descriptor with local echo or signals enabled does not by itself establish the requested raw key mode. No arbitrary control-key or escape-protocol decoding claim follows from reception of one ordinary key.

### M28.3 review challenge

The pilot sent NEXT after the reader exited. That cannot expose a callback which takes the successor's queued bytes. Keep the fresh successor test for the cooked and refused cases. For every key callback queue the ordinary key and NEXT together before releasing the caller through a separate pipe. Check the two choices and observe the active mode before that release. Expect only the key at the callback and the entire NEXT line after handoff, including on failure.

Record VMIN and VTIME. Add two otherwise raw PTYs with no grant to change them, one polling (0,0) and one waiting for two bytes (2,0). Expect no callback on either, no mode change, and successful successor input. Inherited one-key advice requires (1,0). The pilot did not establish that condition.

## Q28.1 · M28.4

When the result selects an alternative, can the caller identify and correct its enabling claim without editing an unrelated one? Replay [E80](evidence/E80.json) and [E81](evidence/E81.json) as inputs to a separately installed 0.18.0 archive on Node 26. Keep the original controls and recordings intact. Record the archive, environment and instrument digests, complete reports, corrections, direct answers and caller outcomes. This compares decisions on supplied facts. No display or terminal is needed.

* Start with the E80 control. Expect observation 1 to support a single line while curly itself remains unknown. Withdraw single support. Expect plain text and a visible rejected single, with the new and original values traceable. Supply curly support separately to test that a skipped single is unrelated.
* On E81's positive text row, expect a plain URL. Withdraw text support. Expect rerouting, including for the direct writer, progress and preview. On the raw denial row add support and a grant for line access. Expect cooked input, then unavailable when line support is withdrawn. Compare the corresponding picker on a separately captured target. Supply a raw grant in a separate control and expect the line to be unrelated.
* Include a foreign generation, an unrelated claim, a witnessed effect and private markers. Reject edits to each ineligible observation. Serialize reports on both sides. Expect unchanged old reports and original advice, no marker disclosure and no change to primary support. Compare reasons, indices and outcome with the direct action.

A wrong choice, missing or misattributed explanation, accepted ineligible edit, leaked identifier or mutated report overturns the prediction. Withhold comparisons on changed inputs or instrument identity, incomplete rows, failed process or diagnostics. Independently replay the record without the package, corrupt a result, and perturb a control separately.

## Q07.1 · M07.5

Can a CLI replace the product and version fields supplied in E80 with a raw identity that its host can attribute before writing? Test an installed 0.19.0 on Node 26 against retained observations. No live query, click or policy change. Use a fresh session per row, capture the passive decision, apply one observation, inspect support, route, fallback and explanation, then close and check retirement. Record the requests, results, UTC, archive, instrument and input digests, process exit and diagnostics. A failed installation, stale input, invalid fixture or failed cleanup invalidates that comparison.

* Replay the E09 dispatch comparison and M07.3 grid controls for both E28b and E28e. Supply the signed builds' literal Alacritty **executable** output as host declarations. Expect no parser for 0.10.1 (2844606), parser for 0.11.0 (8dbaa0b). Compare the exact target and adjacent controls. Change the revision, release, fork suffix or syntax separately. Expect unknown, even with a positive inherited hint.
* Use the direct GNOME Terminal response bytes from both Ubuntu E23 paths. Match the complete response to the independently recorded VTE engine version (0.76.0 and 0.84.0). Check the same-build widget's visible label, both effective allow_hyperlink settings, successful query, URI and cleanup. Expect a parser on both, destination only with the property enabled. These are saved responses to CSI > q. Simulate ordered delivery separately to exercise attribution. No inference about a live response to CSI > 0 q.
* Keep the passive result for an unbound reply or an inner responder including E06's tmux answer. Compare the same VTE frame at the pane and display. No parser verdict alone permits dropping the visible URL. A different outcome with working controls challenges the claim. On copies change a valid URI outcome and then separately break a readback while retaining the positive outcome. Reject the broken comparison independently of the detector.

## Q07.1 · M07.5b

Repeat M07.5 after review. The pilot E85 never proved a saved pane or unattributed reading existed before closure. Capture the reading as well as final retirement. Check the precise emitter, position, applied citation, route, encoding, reason and release. Compare both E23 sampled target sets with the first-target summaries, require the complete 8 by 3 sample and challenge a consistent URI change separately from a broken readback. Force a replacement during responder capture, an unbound answer over a known negative, two ordered replies with cleanup reversing continuation order, and a known disabled policy in public API tests. No new terminal stimulus.

## Q02.1 · M02.3

Can a CLI with a launcher identity and raw per-client tmux facts select delivery before writing? E04 and E14 separated feature requests and recipients. E28 and E28d prove envelope delivery, but a later cursor home can overwrite the payload. E28c excludes the 3.3a failed request. Recheck the controls from those builds. A version alone must not lend a different binary the result.

On macOS use the E28 tmux 3.8a executable (SHA-256 39a70e227bf2bfc47211f356d86149b6e50ec4b7a506c031e23f39d3972548b0), a fresh private server and a visible 80 by 24 xterm-256color client with no returned discovery bytes per row. Cross default versus requested hyperlinks with allow-passthrough off versus on. Record the binary and description, option readback, effective client features and pane visibility before and after. Write a native frame and a DCS-wrapped frame to different rows. Each prints [there]END with only there inside OSC 8, ID sample and target https://synthetic.invalid/id. Put the plain completion marker on a separate row. Use a separate socket for acknowledgements, three seconds to each marker, the full outer stream and an independent xterm.js 6.0.0 grid. Require both adjacent plain controls at a delivered label. Inspect the URI and its close, ignoring a changed ID. Expect the native target only for effective hyperlinks and the wrapped target only with passthrough on. The entire DCS label can disappear when blocked. Observe before detach. Report client exit, PTY restoration, pane cleanup and private server exit. A missing plain control, unstable setting or incomplete cleanup invalidates the comparison. With intact controls a different URI, link on a bracket or missing intended label challenges the predicted effect.

Replay these records plus M07.2 and M07.4 against an installed 0.20.0 on Node 26. Use the E28b executable identity, never a supplied verdict. Expect native when established, wrapped for a verified open path without native, unavailable when both excluded and unknown otherwise. Test wrong or absent builds, a request without effect, hidden or uncertain visibility, unknown tails, withdrawals, routing and retention of the URL. Record the archive, host, instrumentation, input digests, treatments, advice, exit and cleanup. Change a valid recipient outcome independently of a broken control. No inference about activation, later redraws or other builds.

## Q29.1 · M29.1

Can a maintainer reconstruct and withdraw one exact point without reinterpreting its neighbours? Freeze the published 0.20.0 F07 and F33 population plus the display and route evidence from F86 and F87. Compare the separately installed 0.21.0 catalogue on Node 26 with independent derivations from the records. Preserve the original evidence. Pin the registration text, method revision, record path, SHA-256 and offline reader identity. Resolve a specific rule by product, version, feature, build conditions and evidence. Reject a mismatched record before interpretation, even with a matching question and method. Challenge both directions of the M07.2 collision (E28 versus E49c) and the separate Ubuntu 24.04 and 26.04 E23 paths. A swap that still verifies or a neighbour lost to an unrelated swap refutes isolation.

E09's search begins at the registered feature table. For the Hls condition obtain the complete tmux 3.4 tty-features.c at E09's peeled commit, require its SHA-256 and Git blob identity, and retain the exact guard and capability definition with the recorder digest and UTC. Inspect the condition for OpenBSD, ncurses above 5.8 and the remaining branch. A different guard challenges those rules. Missing source or a hash failure invalidates that comparison.

On separate copies change the wrapped 3.8a on target while retaining the label, terminator and adjacent control. Then break only the adjacent control while retaining apparent success. Report the original, contrary and invalid interpretations independently. Verify both signed Alacritty grids, both passthrough comparisons, native label scope including rewritten IDs, terminfo observations, the two VTE policy records and the M02.3 client grid. No terminal is queried. Preserve the historical controls and windows of the selected arm.

Record exact inputs and before/after answers from an isolated installed caller. Withhold only the 0.11.0 parser, the 3.8a on wrapper, or the 3.8a on native positive. Expect a plain URL instead of OSC 8 for the first two eligible cases and a switch to wrapping for the last. Check membership, attachment, audience, old snapshots and a neighbouring point in each case. Preserve the reason and prior interpretation. A changed neighbour, lost attribution or a usable route from a withdrawn point challenges the correction. Record package and tool digests, environment, UTC, clean exit and cleanup.

## Q04.1 · M04.4

Can the installed CLI choose different encodings for two writers before it writes, without interpreting a force flag as evidence? Repeat the E05 PTY split with two private raw PTYs, the same controlled environment for stdout and stderr, Node 26, Python 3 and the macOS ncurses tools. Use the 0.21.0 public archive as the comparison and 0.22.0 from the package harness. Capture tool identities, hashes, UTC, commands, effective descriptions and raw streams. No query or reply. Close both PTYs and remove the database and temporary install. Reject failed compilation, changed writer identity, a missing plain frame boundary, failed exit, lost setup or cleanup, or a partial report.

Compile a private 256-colour entry with Tc, then read it back with extended names. Compare with the same count alone, missing and mismatched descriptions, explicit full counts, typed RGB indicators, a direct foreground/background pair and an incomplete pair. Use supplied values for fields the local database cannot represent. A valid direct marker should upgrade the writer without upgrading its peer. A narrower declaration or malformed channel tuple alone should not. Check the current and superseded values independently. These are hints about a local encoder.

Supply controlled preference-free host bit counts (1, 4, 8, 24) per writer, reverse them and change just generation or recipient. Compare conflicting positive readings with their lower common depth. Vary CI, empty or zero-valued conventions and an explicit force independently. Also retain the effective Node report under force. It may describe policy and must not establish capability. Expect preferences to change intent while the underlying profile remains inspectable. Record monotonic durations of a first synchronous decision on identical data for each installed version, excluding import, host collection and writes. Record timings as observations, without a speed threshold. Compare the two E54 swatches, reset and adjacent plain markers in each actual stream with an independent offline reader. A changed SGR with intact controls is contrary. Breaking a plain control invalidates the trial. Limit conclusions to emitted bytes here. Check recipient cells separately in Q30.1.

## Q30.1 · M30.1

Can a diagnostic CLI remove its pager and formatter colour decisions and still deliver the intended foreground to a reader beside JSON? Follow F20, F43, F58 and F89 to the final cells. Compare a local branching fixture, an installed 0.23.0 caller with just descriptor, environment and overlap, and that caller with pre-write stage facts. Hold the caller's converter fixed. Supply a human pipe, TERM=xterm-256color and COLORTERM=truecolor. The host knows its effective launch arguments, output type, formatter, foreground conversion and descriptor aliases. The caller has no access to the receiving parser or comparison results.

Run macOS 27.3, Node 26.15.0 and Python 3 with an isolated home, no LESS overrides, system less 668 on a private controlling PTY (80 by 24, TERM=xterm-256color). Pipe one complete short line to less with -FRX, remove only R with -FX, strip SGR before less with Node's stripVTControlCharacters, or convert 24-bit foreground to the xterm 256-colour cube. Observe output after one-screen auto-exit with -X, including any reset bytes. Exercise each route independently with a known RGB frame. Change only knowledge of the pager configuration on the preserving path. Cross FORCE_COLOR=3 with separate and shared JSON destinations using actual file descriptors. No return query or input consumer.

Use E54's RGB pair (94,135,175 and 96,135,175), R and T between P and .END, with a reset before the suffix for styled output. Record pre-format, post-format, post-conversion and PTY bytes. Feed actual PTY bytes into fresh @xterm/headless 6.0.0 grids. Compare cell text and foreground modes and values including plain neighbours. The RGB control should survive -FRX, escape visibly without R, become default after stripping and collapse to index 67 twice through the cube. The complete caller should send RGB, plain, plain and indexed respectively. A bare automatic pipe should lose the distinction. Missing options should select plain. A forced separate diagnostic should survive. An alias must leave only the machine record with no diagnostic even as plain text. The same content on a separate pipe controls for suppression. Observe storage, without inferring paint or physical contrast.

Retain UTC, builds, tool and archive hashes, monotonic decision and observation timings, stage inputs and exits. Exclude startup and I/O from decision samples. Treat them as observations only. Bound each process, check terminal settings on return, close the PTY, dispose grids and remove private files. Reject lost setup, incomplete records, control failure, missing neighbours, lost reset or failed cleanup. An intact trial with changed colour, unexpected advice or contamination challenges the prediction. Mutate a result and break a control separately during replay. Record the caller branches removed and facts it must still supply.

## Q30.1 · M30.2

Retain M30.1's predictions, treatments, builds and rejection rules. The [first collector](https://github.com/promptctl/terminal-capabilities/blob/f2357853176ecb8fc4c58e63e72d67721929ea94/research/implementation/colour_path.py) waited for pager exit before reading its controlling terminal. On the first control less remained in exit and the parent was terminated after over 56 seconds. No frame or successful cleanup observation survived. E92 records this failed setup. In this revision a session owner observes settings immediately before and after less. The parent drains the master concurrently, bounds observation at ten seconds per frame, and releases it on failure. Preserve the same auto-exit and keep the reader separate. Pin the parser binary as well as the lockfile.

## Q30.1 · M30.3

Retain M30.2. The paired [setup controls](evidence/E92b.json) using [the second collector](https://github.com/promptctl/terminal-capabilities/blob/7f59857/research/implementation/colour_path.py) each left a local flag delta of 0x20000000. Darwin's [termios header](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/sys/termios.h) identifies this as PENDIN, the state for reprocessing pending input. Check the immediate difference, then query the readable input count on the controlling terminal with FIONREAD. Retain the count and the settings after this observation. Reject any queued bytes, any immediate change except PENDIN, or any remaining setting change. No flushing, mode changes or synthetic input between the samples. Capture while the session owner is still alive.

## Q30.1 · M30.4

Repeat M30.3 for the release after correcting how a measured source, a lower host estimate and an explicit request compose. Check the final readable bytes after the session owner exits. Checking exit only after an empty read window could miss a last write. Keep the same time bound. Decode literal ESC notation from the received payload independently of the prediction. An intact quoted RGB payload where plain was expected is contrary. Use this interpretation to recheck M30.3 as well.

## Q13.1 · M13.9

Can an installed caller choose literal or styled bytes from the selected Windows writer alone? Replay F29 (E24) and F53 (E48b) on macOS with Python 3 and Node 26.15.0. Run the published 0.23.0 and packed 0.24.0 entries under identical TERM=xterm-256color and COLORTERM=truecolor. Withhold the selected mode separately. Send short marked lines down separate stdout and stderr pipes. No query or reply. Bound the child at ten seconds. Capture the two streams outside the child, mode inputs, decision, monotonic durations, versions and archive and instrument digests. Require both pipes, exit, complete record and cleanup.

Use the native ConEmu before, active and restored masks. Independently swap writer masks, pair input 0x200 with output 0x201 and input echo with output 4 and 5, cross error 6 on a plain pipe and a ConPTY standard handle, and contrast the separately opened console device. Include unavailable, invalid and contradictory transport cases. Identify synthetic contrasts explicitly. Predict that the old package colours every successful console lookup. Only VT processing with processed output should permit console styling. A verified plain sink rejects controls. A failed lookup alone leaves processing unknown. Neither licenses guessing the parser. Withholding the mode cannot enable console styling.

Replay the emitted SGR, label, reset and neighbouring plain bytes independently of package code. A different intact encoding, a wrong reason or advice applied to the wrong writer challenges the prediction. A missing frame, swapped labels, failed setup or missing provenance withdraws the comparison. Mutate a result and a control separately. This measures installed output under supplied facts. M13.8b supplies foreground controls for a separate live comparison.

## Q13.1 · M13.10

D4.2 asks when one installed writer can safely route controls to a PTY or widget and keep a redirect literal. On macOS with Node 26.15.0 and terminal-capabilities 0.25.0, compare a private POSIX PTY and pipe under TERM=xterm-256color. Repeat the pipe as a declared recording with explicit styling and with a connected xterm.js 6.0.0 widget. Withhold that destination and strip formatting independently. Replay the E25 Windows Terminal and redirected fd 1 isatty observations and withhold that bit. Read the parent's bytes separately from the caller report. Expect plain on ordinary redirection, missing measurements or stripping and SGR on the PTY, known widget path, measured WSL TTY and explicitly styled recording. This is a replay of WSL facts.

Pass the actual widget frame to a fresh Chrome 159 terminal. Require a plain bracket on either side of a labelled run. Compare colour and OSC 8 handler targets on the configured relay with the literal control. Exercise a fresh handler replacement and a separate widget under the guarded installed browser check. A registration predicts the named host binding only. It cannot predict activation on a reused cell (E26). Observe callbacks separately from navigation. No external page, user descriptors or keyboard input. Record actual settings, versions, hashes, elapsed monotonic times, process exits, disposal and closure. Drain before closing the slave. Allow ten seconds per writer and a minute for the browser, wait for write completion and two frames before clicks. Loss of a bracket, reset, positive geometry control, endpoint pairing or cleanup invalidates the comparison. An unexpected intact colour, target or decision challenges it. Run against the locked foundations harness, retain each record and replay without a detector.

## Q13.1 · M13.10b

E94 used automatic link policy for the pipe and explicit policy for the widget. Hold the explicit link request fixed across pipe, relay and strip. Use the selected colour encoding for each frame. All other controls from M13.10 apply. If forced links escape onto the bare pipe or the formatter path, the claim fails.

## Q20.1 · M20.3

D4.3 follows [F20](findings.md#f20) through one installed caller using terminal-capabilities 0.26.0, Node 26.15.0, npm 11.21.3 Display and proc-log. On macOS send the same indexed SGR, bracketed OSC 8 help link and readable URL directly and through log.error on a private PTY. Expect Display to quote OSC 8 and preserve the label. Record that calibration independently. Use the known formatter facts in the planned arms. Retain the caller's error, format and exit policy. Predict no printable escape notation after planning. A plain pipe should stay plain. Explicit link preference may cross unknown parser support on a real terminal. A tty pager path can carry SGR. Test OSC 8 separately.

Cross both writers with CI absent or 1, a PTY or pipe and no pager or less 668 -FRX. Feed the captured producer stream unchanged to the pager with its own 80×24 PTY. Hold TERM=xterm-256color. Vary merged output with and without another writer. Check a healthy manifest in addition to the missing dependency. Read each kernel sink to EOF, parse the entire JSON stream, record exit status and inspect the final 80×24 xterm headless 6.0.0 rows, colour and linked cells. Observe adjacent unlinked cells. A changed valid message, exit, destination, visible URL or quoted escape challenges the policy. A failed launch, lost raw control, incorrect alias or descriptor, unfinished drain, incomplete grid, pending input or broken restoration invalidates that arm. No network, user input or ambient terminal. Allow ten seconds for producer drain and for the pager, dispose grids and remove private configuration and fixture directories. Record builds, hashes, effective environment, decisions, timings and exits.

## Q20.1 · M20.3b

E95 sampled absolute buffer rows. A diagnostic that scrolls away could still satisfy that reader. Start each observation at the actual viewport origin. Challenge the instrument with a labelled frame followed by 24 line feeds. Require a positive scroll offset and no remaining visible label. Keep all M20.3 arms and controls.

## Q13.1 · M13.11

D4.4 tests the actual foreground writer around a resize. Predict that a Windows output with both processed and VT flags set, or a foreground POSIX TTY, can carry the C1.2 marker. A complete controlled frame without those patches challenges the prediction. Verify the actual process, output and receiver before interpreting a failure.

* Repeat M13.8b unchanged via windows-ui on windows-2025. Compare Windows Terminal 1.25.3131.0 with native and WSL2 Ubuntu 24.04 processes using the pinned downloads. Keep independent before, active and restored handle modes, console or tty receipt, new foreground window and serving build, input and output records. Scope this comparison to the matched pair and retain the other launches.
* On macOS 27.3 build 26C60 with kitty 0.51.1 and separately the Ubuntu 24.04 runner with distribution kitty, record exact packages, system, effective profile, tool digests and private window identity. Use a private socket, 80×24 request and 92×28 resize request. Check the effective sizes. Read only that session. Require a blank baseline, window focus, complete independent fd 1 writes at each size, and separate green rectangles at the indexed corners. Measure patch geometry independently of the writer grid. Keep the 250 ms cursor, attributes, size and unknown controls from M13.8b. Send x to the fixture, require 78, clean termios or mode restoration and normal exit. Allow ten seconds for each setup or resize barrier. No unrelated window data. Retain counts and positions only.
* On macOS with Node 26.15.0 feed each newly measured writer and phase to the packed release, holding TERM=xterm-256color. Compare measured, VT bit cleared or negative isatty, and separately withheld observation. The adapter should select controls only for measured writers. Have the caller emit the corresponding observed frame or a literal label. Inspect the complete stream and independent xterm headless 6.0.0 grid. Those two control arms are replays. They make no additional live paint claims. Record archive, hashes, clocks, exits and cleanup. Lost source pairing, incomplete writes, broken control, stale size or failed cleanup withdraw the comparison. Distinguish failed launch, explicit refusal, unattempted arm and silence.

## Q13.1 · M13.11b

The [macOS pilot](failed/E97.json) reported a failed child restore even with kitty exit zero. It does not identify the changed termios field. Use the same marker, queries and foreground controls under the existing surface.owner on the dedicated PTY, which checks that fd 0 and fd 1 name the same device. Record pending bytes after the single key and before its TCSAFLUSH restoration. Require zero pending, exact attribute equality and child success independently of terminal exit. Only the private fixture owns this queue. Keep the other controls of M13.11.

## Q13.1 · M13.11c

The [first replay](evidence/E99.json) checked both a positive colour decision and VT controls before emitting the fixed RGB marker. A positive indexed colour action cannot establish truecolour. Isolate transport by checking only the VT action for this fixed experimental stimulus. Keep the three writer arms, complete streams, independent parser and live records of M13.11. This checks transport only.

## Q03.1 · M03.3

D5.1. Compare raw SGR 4, 4:2 and 4:3 on three bracketed WW pairs, each followed by 24. Hold text and columns fixed in plain, all-single and requested frames. Predict single everywhere, both richer shapes on direct and usstyle paths, degradation on the other paths. Look for inverse video including after reset. Reuse M02.1's private 80×24 PTYs, END acknowledgement and six-second frame limit. Use xterm-256color with no discovery replies, local tmux 3.8a with hyperlinks then hyperlinks,usstyle, Screen 4.00.03 and direct. Read the active tmux client and visibility before and after each frame. Record exact tools, description, times, sent and received bytes and normal teardown.

Feed each PTY stream to a fresh xterm.js 6.0.0 in headless Chrome (22 px monospace). After completion and two animation frames collect cell attributes, actual link target and lossless screenshot crop without hover, then clear and check the row. Compare each pair to its same-position plain and single controls. Check cell style separately from paint. A changed pixel count alone cannot identify a particular shape. Missing markers, changed client, stale wipe, broken direct controls or incomplete cleanup invalidate the comparison. A complete wrong shape or inverse is contrary evidence.

Separately drive the installed 0.27.0 caller with these observed facts. Reuse the same PTY and widget controls. Expect double and curly only where observed intact, otherwise independently verified single, with clean neighbours. Compare matched and incompatible terminfo, attribution and silence against E50. Withhold the build or effective feature list separately. No user terminal input or external URL visits.

## Q03.1 · M03.3b

E100 held hyperlinks enabled. E04 varied it independently but did not request double. Repeat the raw M03.3 controls with the same instruments and profile except omit -T for the baseline tmux launch and request only usstyle for the other. Verify both lack hyperlinks before and after. Predict the same styled cells, inverse and pixels as their E100 peers. A disagreement narrows the rule to the measured pair. Keep the E100 client inputs and original hyperlink setting for the release repeat of the installed caller.

## Q03.1 · M03.4

D5.2. Keep M03.3 builds, paths, paired readbacks, timing, receiver, cleanup and invalidation controls. Compare a fixed P[AWWXXWWZ]END row. Leave the neighbours plain. Set yellow at A, then start a single or curly line on WW. Compare no tint with SGR 58:2::255:0:0 before A and after starting the line. For XX separately keep styling, reset tint with 59, hide with 24, or reset all with 0 and reapply yellow. Change foreground to cyan, reapply the shape without 58 on the second WW, then hide it on Z. Include a line-free control.

Predict stored red and red pixels where 58 survives. A valid selective colour restoration must keep the shape, match the untreated hue on XX and follow cyan on the next WW. Distinguish explicit white from inheritance. A successful 24 clears the shape on XX. Test latent tint by re-enabling. A lost shape cannot establish colour, and changed reset neighbours challenge the corresponding claim. Inspect foreground, inverse, line mode, hue and same-position crops separately. Compare the installed caller's actual choices against these observations for both an existing single line and a requested curly one. The fixture owns its row and may use a full reset. No inference about restoring an arbitrary inherited style.

## Q03.1 · M03.5

Use the four M03.4 PTYs, instruments, build locks, 6 s frame bound, terminal settings, browser, separate screenshot and cleanup conditions. Reject a changed build, route, grid or client, dropped sentinels, uncontrolled baseline, unpaired frame, leaked process or missing observation. Keep the first URI printed outside the span in every arm. Observe a new cyan line without tint after resetting the diagnostic. No activation inference.

On the five cells of "there" compare plain, OSC 8 alone, yellow basic and indexed foreground, then combinations of link, single or curly and indexed yellow with and without red SGR 58. Include unlinked single for Screen. Predict stored URI only on the label directly and through both hyperlink-enabled clients. Predict Screen drops the URI. Test the actual foreground rather than assuming 256 colours. Check the next bracket and URL, inverse, shape, hue and URI independently, then the next line and END. Compare pixels against matching controls. A changed attribute, URI extent or leak challenges the corresponding inference. Compare the installed caller and direct withdrawal of only tint against these controls. Hold the writer and all unrelated decisions fixed. The fixture owns its SGR state and closes OSC separately. Preserve the original C8 capture and compare today's discovery without seeded support.

## Q03.1 · M03.5b

E104 showed style 5 on linked underlines, even after a curly request. Screen changed index 226 to 11. With M03.5 paths, bounds, observation and invalidation unchanged, compare linked indexed single with red against E104 linked curly with red, and unlinked basic yellow single against its plain/basic controls. Predict style 5 for the linked surviving line and faithful palette 3 with single on Screen. Reject the corresponding predictions on a different stored style, wrong hue or neighbour change. Test the simpler encoding on the installed path, including withdrawing only red.

## Q03.1 · M03.5c

Keep all M03.5 controls, paths, observer and deadlines. Check the installed plan with owned SGR 0 at entry and exit against the same raw controls. On the direct path withdraw both single and curly endpoint rules to leave only double. Predict the same linked dashed style, URI and red as linked single. Separately arm red before hiding the line with 24 immediately before the label. With NO_COLOR compare a pair differing only in applying the planned initial 0. Predict the untreated arm recovers red on the linked line while the prepared one uses the default hue. Inspect all cells, cropped paint, both neighbours and following cyan. A missing positive, bad fixture or unpaired frame invalidates attribution. Changed cells or crop with valid controls challenge the prediction.

## Q31.1 · M31.1

Use the foundation Chrome harness (Chrome 159, xterm.js 6.0.0 DOM renderer, 80×21, font 16, about:blank, network aborted). Record requests and callback deliveries in separate ledgers. On [there] prime an OSC 8 target on provider A. In separate widgets change only the live handler, the destination or the equal-width label, or repaint unchanged. Give each of the seven stationary columns its own primed widget. Hold the pointer through the intervention and issue down/up without moving it. Then cross another row and visit every column, including both brackets. Repeat each final state on a fresh widget. Include an unlinked negative. Observe two animation frames after writes and movement, collect synchronous handlers before disposal. Check geometry, buffer URI extent, visible DOM text, pointer, provider lifetime, destination and callback region separately. No navigation.

Predict exact activation on fresh linked labels. A stationary handler swap may retain A. Redraw may refresh a cached URL. Compare moved and stationary outcomes independently. Reject comparison on broken prime, negative, geometry, build, text, URI, handler instrumentation, unexpected page or cleanup. For installed decisions compare a single widget's current dispatch sweep against its first click and against the previous frame. Never pool seven different widgets to grant a single span. Only a complete current sweep with one accepted intended dispatch on each letter and none next door permits hiding the URL. A cached receipt cannot. A current unintended dispatch suppresses linking. Preserve the conflicting case and independently replay from raw host evidence.

## Q31.1 · M31.1b

All E106 native swaps dispatched the current handler. Test a separately registered link provider over a plain [there] label on the same build, isolated harness, grid, seven independent columns and controls. Retire the old registration and install another without redrawing. Keep label and target fixed in the provider comparison. Also replace a registration with the same name and change only the intended URI. Prime an accepted callback and log the registration captured by each closure. Predict that an old callback may survive the stationary gesture. Compare after crossing rows, complete sweeps in the same widget and fresh-widget positives. Require the old positive on label positions, a new positive on a fresh surface and both neighbours clear. Preserve old, unintended and absent dispatch as outcomes. No external handler.

## Q31.1 · M31.2

Use xterm.js 6.0.0 under the M31.1 Chrome harness and VS Code desktop 1.150.0 in isolated development profiles on macOS. Write four [there] rows in a dedicated widget. Offer a local extension over the same five letters as OSC 8, over plain text, and include OSC-only and plain-negative controls. Keep the OSC destination fixed and reverse the extension lifetimes A→B and B→A. This changes the registered handler, not the built-in provider priority. Log offers separately from acceptance. Before changing providers, prime each of the seven columns on the two offered rows separately. Swap without repaint, resize or a mouse move. Send mouse-down/up at that point, then measure separate off-row returns and fresh-widget sweeps with a single current provider on all four rows. Each complete sweep has both brackets and all five letters. Do not assemble a positive receipt from different lifetimes.

Capture rendered text, screen geometry and pointer indication independently. In Chrome intercept the OSC handler and extension callbacks synchronously. In VS Code use a real scratch file URI, with an anchor editor rearmed before each click, explicit extension callbacks and an independent editor-change ledger. Use Command-click and an observation window of at least 350 ms, check for unassigned callbacks and clicks after teardown. A file change establishes a destination only. Do not infer an unobserved built-in registration number. Reject attribution on a missing control, changed label, moving grid, other active widget, failed disposal or ambiguous event window. Keep failed attempts.

Predict that OSC wins the overlap when available and that fresh provider-only letters activate the selected lifetime. Classify old, current, absent, duplicate or unintended callbacks against each row's intended destination. A valid disagreement challenges precedence or freshness. Preserve all outcomes, including absent returns and quiet neighbours. Exercise the shipped assessment on captured registration observations, independently of the offline reader. Close the profile, remove scratch files, dispose all registrations and widgets, and never navigate externally.

## Q31.1 · M31.2b

E109b reached the workbench but produced no extension state in the 20 s readiness window. Keep that run as a failed setup, with no gestures. For E109c allow 90 s for the isolated development extension to initialize. Repeat BA once with M31.2's identical widget, movement, destination, timing after initialization and rejection criteria. Compare E108, E109 and this completed reverse arm in the installed M31.2 replay.

## Q31.1 · M31.2c

In E109 and E109c the desktop callback identifies registration, action and columns. E110 used the input row to complete that region, so the desktop replay cannot exclude a cached link from the other offered row. Preserve the first comparison as destination evidence only. Repeat both desktop orders with M31.2b's startup allowance and the original gestures, controls, attribution boundaries and cleanup. Associate each offered TerminalLink object with the row observed by the extension when it offered that link. Report that object's row on dispatch independently of the gesture. An unknown identity invalidates region attribution. A known other row challenges activation even when columns, action and provider match.

Predict the same stale registrations and overlap destinations. Preserve disagreements. Replay the new pair and E108 through the installed caller with no inferred rows. Include a wrong-row regression and require a current complete sweep in one registration for exact activation.

## Q31.1 · M31.2d

E109e stopped at the first BA replacement after one bracket prime. The last stage was install, with an acknowledgement present by teardown. It has no stationary outcome. Preserve it separately. For E109f allow 30 s for a command acknowledgement and distinguish a command timeout from a failing driver action. Do not retry or repeat any gesture. Keep M31.2c's startup allowance, extension, sweep, 130 ms post-acknowledgement interval, recipient tests and rejection conditions. If completed, pair BA with E109d for the M31.2c installed comparison. Acknowledgement reports the extension-side call only. The workbench propagation time remains unobserved.

## Q01.3 · M01.3

Extend M01.2 to OSC 10 and 11. Use a fresh tmux 3.8a server per case on macOS with no configuration or clients. Check both window styles, version and attachment before releasing the paired child. Compare default, foreground #e8d8c8 alone, background #123456 alone, both and a changed background #abcdef. Bound each BEL query to a 150 ms observation window between cursor controls on the private PTY. Expect only configured selectors to answer, with repeated bytes in each four-digit channel. Different valid replies or silence challenge this. Reject broken pairing, setting, cursor, exit or restoration. Restore termios and remove the private server and directory.

Replay these raw bytes and F41/E36's first direct and layered kitty 0.51.1 samples through a clean npm installation. The host attributes the direct and detached cases by construction. With the same layered bytes change only declared responder (unbound, zero, one), a simulated attribution test. Test one mixed-precision host observation. Use the existing dispatcher with a controlled clock, ordered replies and a forced timeout for silence. Retain request, result, generation, scope, origins and cleanup. Predict only identified channels on that surface, no extrapolation from a writer slot to the outer display. Check against the raw replies independently and keep earlier views after invalidation. No paint inference.

## Q18.1 · M18.3

Use the independent stripe, plain and reverse patches and reset from F41/E36 (kitty 0.51.1 directly and through tmux 3.8a) and the open and closed marker controls of F64/E60. Check the direct target against the two reference patches. Reject a broken grid, controls or cleanup. Compare the installed renderer against the observed dark, light, dark sequence. Use 0.299 red, 0.587 green and 0.114 blue on normalized encoded channels, with a midpoint cutoff as a variant heuristic. A valid opposite choice challenges this policy. The procedure does not establish readability.

Hold E111's bright pane and E36's direct dark response together in a simulated two-surface session. Do not imply the measured pane has a client. Draw before any query, refuse an open frame, then close it before requests. Ask twice before applying the first response. Expect one OSC 11 and only an outer redraw. Vary reverse video alone, then an unresolved transparent background. Return unclaimed bytes exactly once on late arrival after theme invalidation, suspension or same-size replacement. Also force each change between acceptance and application. Require a stable first snapshot, current scope and clean dispatcher. Record the raw transitions and render choices separately from the captured pixel evidence.

## Q18.2 · M18.4

Can an interrupted preview restore the exact custom entry by writing its saved components? Reuse E55's OSC 104 reset contrast. Its last write followed a reset to the same initial value. We predict a distinct second preview followed by a sampled write will recover the custom value on both paths, while pop alone will do so only directly. A different valid reply challenges that transition. Silence supplies no value.

Repeat the private 80×24 kitty 0.51.1 build, profile, tmux 3.8a socket, config and foreground child in foundations/surface.py from E55. Send unwrapped OSC 4 index 67, read the initial entry, install #123456, sample it, push with OSC 30001 and set #abcdef. Pop with OSC 30101, set #abcdef again, interrupt and write the saved custom RGB directly. Query each transition for 300 ms at the child. Restore the initial value in finally and verify it. Require matching start and end cursor reports (1 s and 300 ms), complete index-matched samples, distinct controls, matching requests, build, profile, owner, restored attributes, clean exit and removal. Invalid controls withdraw the comparison. The child observes effective readback only. A failed pair cannot isolate either operation or identify the outer responder.

Replay both records through the installed 0.33.0 package. Model the directly addressed recipient at the child boundary, independently withhold responder, support measurements and write grant. Feed split raw replies using an ordered host clock. Contrast a wrong index before a valid reply and a reply after a 30 ms timeout. Check requests, returned bytes, exact scoped entry, inferred set, paired stack and recovery independently. Change a pop outcome and break a baseline on copies. No painted-colour or transport-wide inference.

## Q18.2 · M18.5

E115's effective child recipient leaves the physical answer point unresolved. Keep M18.4 and repeat it on the corrected package. Add a simulated two-surface path with independent declarations for palette query and set. Hold E114's tmux custom bytes, index, delivery to the display for set, 30 ms budget and write permission fixed. Vary only the query route and binding. Predict a declared pane response remains readable at zero and cannot restore the display at one, a bound native reply can supply its own display original and an unbound one supplies neither. Check exact request and observation points after a split answer at 4 ms. Missing arms or uncontrolled inputs withdraw the comparison. An unexpected attributed value or transferred original challenges the installed decision. No physical responder inference from E114.

## Q32.1 · M32.1

Can W5 use calibrated advice while preserving a parent choice? In E69 a title pop after the shell write erased that title. Reuse E55, E114, E69 and E70 on their recorded builds and the installed Node 26 caller at 0.34.0. Use a synchronous host ledger with its own OSC and CSI encoder, simulated terminal states and ordered host acknowledgements. No terminal I/O by the detector. Compare application writes, retained stack, original, preview and final recipient, and handoff with independent raw inputs. Distinguish a supported effect from the host owning it.

On index 67 interrupt after set. Compare sole ownership with a distinct newer parent value, identical-value takeover, missing ownership, a definite write failure on restore and an inherited value. On the title stack interrupt after push, decline set, release after set and inject a later shell title. Vary cursor colour while its shape is inherited. Expect release only for a confirmed obligation still owned. A saved frame must be reported if a pop would overwrite the parent. Predict identical values can need opposite actions. Reject missing treatments, broken baselines, or changed input, timing or archive controls. Different valid final state, bytes or handoff challenge the prediction. Change a final value and break a control on copies. Independent live paint follows separately.

## Q32.1 · M32.2

Repeat M32.1 with the amended adapter, then test a successor on the same attachment. Use the E70 custom and changed cursor colour with a caller-supplied saved string. Hold scope, operation and set evidence fixed. Report a definite restore failure, then attempt reacquisition before repair, after acknowledgement with a copied receipt, after application of the exact original by a simulated successor and acknowledgement of that specific outstanding receipt, then with the old receipt again. Expect the first two to stay blocked, the confirmed repair to release only that claim, and the stale receipt to have no effect. Invalid cursor contrast or changed input withdraws the trial. Missing original, wrong final value or different admission challenges it. Ownership and the physical success of repair remain host facts.

## Q32.1 · M32.3

Where does an installed W5 preview leave the screen? Use the E114 private kitty 0.51.1 binary, 80×24 profile, macOS arm64 and direct or private tmux 3.8a path. Use the foreground child's unwrapped OSC 4 index 67 with a 300 ms complete window, OSC 10 and 11 at start and end for 350 ms each, cursor warmup at 3,7 for 1 s and a following position check per frame for 300 ms. Allow 150 s per route. Keep complete matched requests and responses. Read the factory entry first. In finally restore and verify it, terminal attributes and disposal.

Cross normal return or controlled exception after set with parent write (none, #c85060 or identical #abcdef) and independent restore gate (deliver or refuse before any bytes). Add one interrupted deliver arm with a distinct parent write but its event withheld. One isolated writer acts for the child and parent in order. The gate only fires on attempted recovery. On each route observe a custom #123456, preview #abcdef, state after any parent write and final state before fixture repair. Predict restore to custom when owned, preview plus a failed obligation on refusal, retained parent colour on notification, and destructive restoration if notification is withheld. Interruption alone should not change recovery.

At each stage force redraw. In the launcher's private window use a ten-cell green stripe, six-bit frame number and AFTER text with cursor at 2,62. Measure five-space normal default background and reversed default foreground, indexed 67 background and reversed indexed foreground, reset neighbour and five independent truecolour references (#112233, #e8d8c8, custom, preview and parent). Retain dominant RGB and counts. Require stable calibrated geometry, correct frame, uniform references within 16 levels per channel of intended RGB, pairwise separation above 20 in at least one channel and unchanged reset neighbour. Match painted targets to same-frame references within 8 per channel. A valid different colour or nonuniform indexed patch challenges paint independently of returned channels. Invalid cue, broken calibration, missing or mismatched response, uncontrolled intervention, failed original or preview readback control, or failed fixture repair withdraws the comparison. Vary paint and readback independently and break calibration on copies.

Replay recorded defaults, initial entries and ordered events through an installed 0.34.1 caller using the prior E114 route calibration. Confirm the emitted requests, delivered changes, refusal, final status and outstanding work against the independent physical transcript. No later measurements inform acquisition. Record that same-value ownership and gate events come from the host. The child boundary cannot identify the outer answering parser. Do not infer legibility, ownership or untested configurations from colour.

## Q32.1 · M32.4

E117 stopped at the first Quartz observation. Its maximum green minus red was 13, below the stripe threshold of 110. The cursor and readback do not establish paint. Preserve the pilot from commit 956107e. As in the E73d comparison, request the active private kitty window's PNG via kitten @ screenshot on the isolated control socket. Sample it with Pillow 13.0.0, remove the image immediately, and retain the patch measurements. This observer sees kitty's rendered raster and cannot certify desktop compositing. Keep the entire M32.3 matrix, timing, prediction, calibration and rejection criteria. Reject a failed screenshot or multiple frames with the same ordinal. Keep the observer independent from the installed caller.

## Q32.1 · M32.5

E117b ended before the first accepted cursor control. Its strict matcher cannot distinguish silence from unrelated input. It never reached a palette change or a screenshot. Gate startup on a private renderer screenshot with the green stripe before the cursor control. Record the dimensions and stripe. Preserve the original one-second window, retaining only complete recognized cursor reports or silence and requiring exactly one 3,7 reply before proceeding. The M32.4 screenshot observer, M32.3 stimuli, matrix, timing and criteria otherwise remain unchanged. Exclude a missing readiness stripe or wrong response.

## Q01.4 · M01.4

On macOS 27.3 arm64 use Python 3.15.3, a fresh packed 0.x CLI on Node 20.20.2 and 26.15.0, and disposable canonical PTYs. Pass TERM=xterm-256color. The parent records each request from the master and injects fixed answers only after the requests. Use OSC 10 and 11 with BEL, both within one default 100 ms budget, and a three-second outer handoff guard. Use a separate control descriptor for the child's result. Check raw and echo during the exchange and compare terminal attributes before child exit, ignoring Darwin's transient PENDIN as in E40. Never read a user's terminal.

Expect #112233 on #ffffff and a light choice despite 7;0. Send the background first. Put ordinary keys around the replies, then send NEXT and a newline after the result. Expect a plain data listener to receive just those keys and the next line in order. Supply only foreground against 0;15 and expect a light hint with no background RGB. Withhold both, then repeat on the same input before delivering the overdue background to the successor. Expect no second write and no new colour. Check the boolean against a white background, a busy reader, a pipe in either direction and natural exit without a successor. Expect no query on busy or redirected endpoints. Keep the pipe's contents intact.

On Node 26 also run in the private direct kitty 0.51.1 profile from E36. Compare the same no-argument call with independent raw OSC reads under a separate owner, 200 ms per read, and the configured #e8d8c8 on #112233. Expect dark and restored input. Allow 20 seconds for host disposal. This measures reported defaults, not pixels or responder identity.

Retain the package and instrument digests, inputs, ordered wire observations, monotonic intervals, child state and exit. A missing reference, wrong fixture, broken barrier or lost isolation invalidates the affected comparison. An unexpected write, colour, handoff, mode or failure to exit challenges the prediction. Change a result and break a control independently on copies.

## Q01.4 · M01.5

E119's PTY arms completed. The private window's second control did not match the allowed reply grammar, before launching Node. The collector excludes unrecognised input and cannot distinguish silence from other excluded bytes here. Retain that failed control. Repeat M01.4 with the E36 cursor warmup at 3,7 for one second and the M32.5 independent defaults function (ST and 350 ms per selector). Require the exact cursor position and both configured reference colours before interpreting the installed result. Keep the CLI's BEL requests and deadline unchanged. Record the two Node builds separately.

## Q01.4 · M01.6

In E120–121 only the successor cases waited for the parent. Exit could repair a leaked mode before the parent observed it in the other arms. Repeat M01.5 with every child blocked on a control socket after the answer, including kitty. Require a living child when the parent compares terminal settings, then release it and require natural exit. Keep the earlier records for their wire and result checks. Test the corrected common deadline and independent cleanup obligations with a controlled clock and thrown mode reset separately.

## Q16.1 · M16.5

D7.1, also Q16.2. Before measuring the 0.36.0 archive, predict that a command can get distinct grids from its writers with no requests and that an embedded caller can follow the widget while its backend lags. Run the installed caller on Node 26.15.0 on macOS 27.3. Connect stderr to a private PTY sized 53 × 14. Compare stdout on a second 71 × 19 PTY and a pipe. Read the kernel sizes at the masters, record output bytes separately from the result, close both ends and check the flags after exit. Exclude missing controls, a failed child or failed disposal. A wrong grid, a copied size on the pipe or any probe bytes refute the prediction.

Replay M16.4b through an installed forwarded endpoint using only the observed host and backend sizes. Compare against the last occupied cell, withhold the widget grid as a negative control, and keep the next printable after pending wrap separate using M16.3. No claim of a fresh native window observation follows from replay.

## Q09.1 · M09.3

D7.2. A table author wants a prediction for a label that has never been printed. Before collecting, predict that a grapheme model distinguishing narrow and wide clusters will beat code point counting on unseen labels. The same interior advance need not predict where the next printable goes at the right margin. Compare a complete transmission and a split transmission with an intervening cursor position report. This changes both the inquiry and timing.

On macOS 27.3, use the private 80 × 24 kitty 0.51.1 and tmux 3.8a configuration in research/foundations/surface.py. Hold the child in the foreground. Check an absolute position before and after. Calibrate at row five, column one on x, 中 and e plus combining acute. Withhold a different combining letter, an ambiguous character, a flag, a joined emoji and a mixed label. At columns one and 80, send each subject followed by Y and a cursor query, with and without the intervening query. Allow 150 ms per read. Preserve raw replies and durations. Exclude wrong origins, missing responses, ambiguous frames, a failed ASCII control, a changed grid or incomplete restoration. Derive interior cells from the final column minus the starting column and Y. Compare the edge observations separately. Keep both routes and contrary results.

Use an installed Node 26.15.0 caller with ordinary geometry and only the three calibration advances. Compare two versioned providers, one counting code points and one counting narrow and wide graphemes. A mismatch with a withheld interior measurement challenges a prediction. A recommendation to rely on an exact wrap without edge evidence is a failure even if the predicted width agrees. Vary font revision, grid and provider version independently. Mutate an outcome and a control on copies. Measure cursor advance only, with no claim about glyph ink or selection.

## Q09.1 · M09.3b

Exclude E130 as a pair. The direct child received no calibration responses in their windows and multiple reports arrived during the first held-out case. This cannot identify their original requests. Before acquiring either terminal, wait 1.5 seconds after the private child starts and record the actual interval. Keep the M09.3 inputs, timing per read, rejection criteria and cleanup unchanged. A successful run after this change cannot establish a universal startup delay.

## Q09.1 · M09.3c

M09.3b sampled geometry only at entry. An unchanged final origin could survive a resize. Retain E130b as calibration input, but require a separately controlled display comparison for the edge claim. Repeat M09.3b with an observer installed before settling. Record both endpoint sizes and every SIGWINCH during the child lifetime. Reject any resize signal or either endpoint differing from 80 × 24. Compare the installed predictions trained on E130b with the independent pair, requiring the calibration advances to agree. Report the actual final coordinates as well as their difference between paths.

## Q09.2 · M09.4

D7.3, also Q16.1. A table and a status line share a grid. Predict that both the initial row and the narrower redraw can preserve a new mixed-direction label and put a sentinel in the last cell. A retired measurement, a second delivery, extra bytes or a changed copy refutes the corresponding claim. Keep the layout engine and subscriptions in the installed caller. Use no colour observations or terminal name.

Use Node 26.15.0 on macOS 27.3 with a private 20 × 6 output PTY. Hold a measurement from the initial view, detach one component after the first draw, change to 14 × 6 at the master and signal SIGWINCH to the child. Compare actual master bytes and kernel sizes separately with the caller's events. Check the next line on the caller's own input channel, listener counts, flags and closure. Bound each handoff by ten seconds. Reject failed setup, missing handoffs, wrong kernel sizes and failing cleanup.

In Chrome 159 with xterm.js 6.0.0 mounted at the same sizes, supply host resize events and compare the framework's rows to the two wire captures. Calibrate on an ASCII cell and a wide ideograph away from the edge. Withhold the mixed labels. Compare the last cell, full row and following line in the buffer, the selection and the text delivered to a private copy event separately. Challenge the clipping check by replaying the wider row after shrinking. Verify the widget sizes and controls, dispose the widget and close the browser. Bound the browser process by 30 seconds. Neither buffer nor copy establishes visual order. Vary same-size client, provider and font independently in the public tests.

## Q09.2 · M09.4b

The M09.4 pilot reached the first draw but exited before the resize checkpoint with an unsettled top-level await. A resize subscription alone does not keep the Node process running. Exclude this setup failure. Start the caller's existing next-line read before signalling readiness. The controller still supplies the line only after the watch has closed. Retain the same controls, time bounds, display and handoff checks.

## Q09.2 · M09.4c

Repeat M09.4b on the release build after moving invalidation before the host callback and attaching the listener before the initial read. Index both Q09.2 and Q16.1 explicitly for this run. Challenge a completion inside a refresh and a resize during setup independently with gated public tests. Require the smaller grid to win. Recheck the existing overflow selection and copy even when the first line is clipped.

## Q09.2 · M09.5

D7.4. Can an installed editor choose a critical symbol from a host font or renderer observation while keeping ordinary prose? Predict equal cell advances for x and the unassigned U+0378 despite different font coverage. Expect the selected face's mapping of س to change after replacing Menlo with Arial Unicode MS at the same grid size. Check the actual mappings with fontTools 4.69.1. Withhold them to challenge any inference based on width alone. A missing primary mapping cannot identify the fallback face.

Use macOS 27.3, Node 26.15.0, xterm.js 6.0.0 in Chrome 159 at 20 px on one 16 × 9 widget. Resolve the two local faces independently, check the configured family and the mounted row style, and record font digests and nominal glyph IDs. Observe adjacent x and missing controls, Arabic سس, the pair separated by a non-joiner and a reference using explicit initial and final forms. Preserve raster patches after font readiness, write completion and two animation frames. Contrast the visual positions of AאבZ in the renderer with the browser's left-to-right paragraph reference and logical positions. Compare a separate mixed Arabic and Latin selection across the right margin with its stored cells and private copy event. Require an ASCII selection and copy, visible ink, closing marker, equal grids and successful disposal. Exclude failed controls and retain contrary outcomes.

Replay the observations in an installed caller with no colour information. Check each answer against the raw inputs independently, including exact selection and copied text. Require matching a distinct reference or contrast to classify shaping or visual order for that sample. Neither outcome establishes general script support. Also replay both M09.2 routes without matched visual references. A visual claim from logical copy, cross-font reuse, a change to prose or an unsupported critical symbol retained despite an explicit substitute challenges the decision. Change a valid outcome and break a control separately.

## Q09.2 · M09.5b

Retain M09.5 and the original widget inputs. Challenge a third ordering in the public tests. If the observed order matches neither the reference nor the logical control, require unknown as for the third Arabic raster. Also try pairing the renderer with another capture recipient. A different recipient must not inherit these observations. After enforcing both boundaries repeat the installed editor comparison under the original M09.5 registration. M09.5b adds only the two deterministic public cases.

## Q09.2 · M09.5c

Extend the M09.5b checks to an inspected widget and a pipe bound to that widget, without an explicit observation scope. Both expose the recipient handle. Change the recipient while retaining all dimensions. Reusing a foreign mapping challenges the rule. Also withhold one position, supply an empty resolved glyph run and disable an otherwise supported exact operation. Require an unknown order on incomplete positions and a substitute with no usable glyph. Keep the underlying positive observations when policy disables use. Repeat the M09.5 installed comparison on the release build and bind each run to its own package receipt.

## Q14.1 · M14.6

D14.1. Can an editor choose reversible screen controls before writing? Predict that two matched entries for a change and its recovery, a usable writer path and a known unowned initial state suffice for the tested direct widget. A missing or blocked restore, redirection, inherited alternate screen or occupied save slot must decline acquisition. A hidden cursor must remain hidden after cleanup. Separate the query declaration from input ownership. Reuse E59's deliberately missing exit as a counterexample.

Read the local xterm-256color entry with curses on macOS 27.3. Pass its actual subset to an installed Node 26.15.0 consumer and hold the application encoder outside the library. On a fresh 16 × 6 xterm.js 6.0.0 widget in Chrome 159.0.8154.113, seed history and a visible main marker. Inspect without writing. Measure absolute and relative motion, cursor response, saved position, erase to line and display ends, alternate marker, cursor visibility and original screen after normal return or a forced throw during drawing. Include initially hidden and inherited states and withhold restoration. Wait for each completed write and two paint frames, record the buffer, cursor, DOM and elapsed times at the recipient and check the next prompt. Reject failed initialization, a broken history control, browser errors, missing acknowledgement or disposal. Different final coordinates or altered history with intact controls challenge recovery. Bound the child by 60 seconds and close the private browser. This comparison establishes widget behaviour only for the exercised templates and encoder.

## Q14.1 · M14.6b

The M14.6 occupied case supplied the initial state and independently declined via the save operation. It never observed a parent's actual saved location. Review found that a caller consulting only the switch could overwrite that location. On the same mounted widget and system description, put a parent save at row 1 column 2, then move to row 3 column 4. Compare a forced 1049 pair, no switch, and the installed decision with known occupied and unobserved slot state. Also check a free slot without standalone save templates. After exit ask the parent to restore. A different reported cursor with a passing no-switch control challenges preservation. Retain raw steps, terminal version, paired history, disposal and timing controls from M14.6. Repeat the original M14.6 under its existing registration on the corrected archive.

## Q14.1 · M14.7

D14.1a. An editor updates rows 2–5 of a 16 × 6 main screen. Predict that scrolling at the selected boundary, with an acquired region and free save slot, moves only those rows. Hold the encoder and xterm-256color declarations fixed between a mounted xterm.js 6.0.0 in Chrome 159.0.8154.113 and the application-facing screen in a private tmux 3.8a server. The pane itself is the recipient. Use macOS 27.3, Node 26.15.0 and the M14.6 observation harness. Seed history, header, four body labels and footer. Observe both directions, origin on, interruption after a scroll, an inherited narrower region and a blocked restore. Check the last-column marker and adjacent printable with no intervening terminal inquiry. Compare with E51. A changed header, footer or history, wrong moved rows or a displaced next line challenges the recommendation.

Observe the mounted buffer after writes and paint. Use the private socket writer from research/clients.py and read pane contents and mode metadata from the server. Bound socket and subprocess waits by five seconds, use private directories, restore termios and remove each server. Check the next marker from a shell after the writer hands off. Reject missing setup markers, wrong size, incomplete acknowledgement or disposal. Compare the restored cursor, margins and auto-wrap independently of the next printable. Withhold pending wrap or remove a reverse route in the public tests. No claim about a remote display follows from a pane capture.

## Q14.1 · M14.7b

E143 preserved the visible header and footer but indexing at the lower margin added A to the pane's prior history. A full history could therefore lose an older line. Before changing the detector, compare deleting the first body line at the upper boundary using the system dl1 entry. Predict the same moved rows without appending A. Hold the input, direction, private tmux pane, timing, shell handoff and observation points from M14.7 fixed. Check the server history size and contents independently of the visible region. A changed history or leaked row refutes this alternative. Compare the selected update on both paths after the change. Do not label an index a history-preserving operation solely on the strength of its declaration.

## Q03.1 · M03.6

D14.1b. Can an editor leave a surrounding style in place when a nested label ends? E54 measured one flag at a time. Expect SGR 22 to clear bold and faint together, and expect a reissued outer intensity to restore the following letter. Other selective resets should clear only their own flag. A layered recipient may lose a flag even if the direct parser stores it.

On macOS 27.3 and Node 26.15 use the M03.5 private 80 × 24 direct, tmux 3.8a with hyperlinks and with or without usstyle, and Screen 4.00.03 paths. Use the xterm-256color outer description and pair the E100 observations with current client features and binary digests. Send identical plain text with no styling, with separate B F I V S O controls followed by lower-case neighbours, and with nested intensity in both orders. Observe the letter after 22 before reapplying the outer style. Retain received frames up to ]END independently of the sender. Compare xterm headless 6.0.0 stored flags, mounted xterm.js 6.0.0 URI cells and Chrome 159.0.8154.113 lossless crops against matched controls. A difference in ink establishes a visual change on this surface only. A missing onset cannot demonstrate a selective reset.

Use the installed package on these paths without caller support flags. Keep colour disabled and include a linked inner label. Remove only a selective reset, then change the destination. Check text, surviving link extent and both neighbours independently. Challenge a following cell with intact controls, then break the plain control. Reject different path features, grid or text, missing acknowledgements or final marker, failed disposal or browser errors. Keep the six-second write and sixty-second observer limits, private PTYs and disposal checks of M03.5.

## Q14.1 · M14.8

D14.2. Can a renderer start with no colour evidence, confine a multilingual diagnostic to its own rows, refine a later frame, and leave the shell usable? Predict that a missing reverse control selects append, a machine alias prevents even plain output and a different layout invalidates an acquired update before it paints. The earlier E135, E142, E143, E146 and E148 distinguish text fidelity, slot ownership, history and selective recovery.

Run an independent installed renderer on macOS 27.3 with Node 26.15.0 and 20.20.2, with the same example imported by Chrome 159.0.8154.113 without process and under guarded globals. Compare actual output streams and frames on a fresh mounted xterm.js 6.0.0 using the M14.6 observer and local description. Seed history, header, four rows and footer. Check a completed body scroll, resize between acquisition and painting, replan on the new grid, withdraw a reverse control and restore it. Interrupt an alternate screen. Keep the encoder, colour dispatcher, resizing and input ownership with the host. Include a neutral first draw, attributed OSC 11 refinement and no colour controls. Read the next prompt after cleanup. Check the stored cells, URI extent, actual selection, logical copy, sentinels, cursor, margins, history, shell text, disposal and independent JSON output. Use existing W4 and W5 raster controls for the limits of cell and background observations. Compare a withheld glyph or width measurement. Reject missing setup or acknowledgements, an invalid plain control, unpaired recipient, browser errors or failed cleanup. Challenge a changed protected row and invalid initial state separately. Cap the mounted run at 60 seconds. No conclusion about a downstream implementation or a different width provider follows.

## Q14.1 · M14.8b

The M14.8 setup pilot recovered both screens and returned a black default. That agrees with a hardcoded dark guess. Change the widget's background from black to white before requesting a new OSC 11 reading on the resized grid. Expect a light choice and a white blank cell. Sample a 3 × 3 interior patch on the right of the header, retaining RGBA independently of the reply. A disagreement challenges the use of that reply here. Check the exact column count, the decision delivered to the writer and elapsed time from invoking draw to the first send and acknowledged painted label. Keep M14.8's isolation, paired shell and no-colour arms.

## Q30.1 · M30.5

D14.3. What does a renderer still decide when it adopts 0.43.0? Repeat the diagnostic from E150 on independent mounted 16 × 6 xterm.js 6.0.0 surfaces in Chrome 159.0.8154.113 on macOS 27.3 with Node 26.15.0. Install the public archive checked against the release digest. Use M14.8b's observer and the system xterm-256color templates. Do not examine downstream code. The incumbent is a project-local reconstruction of the M14.7 index recipe with explicit state, width, link, mark, reset and sink checks. Reuse the measured E143/E146 pane history difference. Preserve C8's E77–79 command, dispatcher and replacement controls separately. A link needs the URI on the right cells. The text must retain the address even when activation is unknown.

Compare local rules, installed ordinary facts (sink roles and identity, output, grid, build, TERM, description and redraw intent), and installed host facts (also screen ownership, local provider and measured advance). Run all three with an intact path and a declared filter removing only the full-margin reset. An append is drawn on a separate host-supplied append surface. Require saved history and both protected rows unchanged before that handoff. Expect a readable first frame without any live inquiry, append without calibration, a confined body update with the extra observations, and append on a known lost restore. Repeat with only the width sample withheld. A readable append when confined redraw demonstrably works is an opportunity cost. Count it as avoidable by the detector only if the needed facts were present.

Keep the filter but replay a stale preserving declaration. Predict the same decision as the live preserving case and a leaked margin at the recipient. Correct just that declaration. Check sender bytes, actual delivered bytes, moved and following cells, URI, bold, selection and copy, cursor and margins before a control write. Measure from planning through first submission and acknowledgement after paint, keeping prior host observation cost separate. Treat planned but unpainted as no usable frame. Reject changing builds, broken calibration, missing seed/history, failed acknowledgements or disposal. Bound by sixty seconds and close private surfaces. Alter the lost margin and the calibration independently in the reader tests. Compare measured outcomes with the question before attributing any error to the library.

## Q17.1 · M17.5

D8.1 · Can an editor infer bindings from a gesture trace without supplying an encoding verdict? Feed the direct and tmux [E61d](implementation/key-events.md) trials and E61g's pane filter through the installed 0.44.0 caller on macOS 27.3 with Node 26.15.0. Use recorded kitty 0.51.1 synthetic stimuli, tmux 3.8a and Ink callbacks. Vary protocol interval within the same attachment. Compare bytes forwarded and the exact callback key, modifiers and phase. Expect direct CSI-u Ctrl+C press, direct event release until filtered, modified pane wire without dispatch and repeat only when explicit. An injected twin cannot recover the missing release. Distinguish unchanged bytes for colliding legacy names. Separately control an ordered zero reply, a declined write and a 200 ms timeout in the host fixture. Fail setup for a missing plain control, incorrect route, unreleased input or changed observation files. Alter an event phase and break a control independently. Retain archive, sources, clock, exit and cleanup. This replay exercises caller choices on saved PTYs and makes no physical-key claim.

M17.5 correction before E152b. The [initial instrument](https://github.com/promptctl/terminal-capabilities/blob/7d7ddf1/research/implementation/bindings.mjs) reported skipped after committing. Retain E152 as a failed-write control. Exercise refusal by reporting skipped before commit. Expect host-declined and no possible late reply. Recheck all paths on the reviewed build with callback collisions and tap versus hold separated.

## Q06.1 · M06.6

D8.2 · Feed C8's E65 prompt input through a Node PassThrough on macOS 27.3, Node 26.15.0 with installed 0.45.0. Route the responder's mode 2004 bytes to two subscribers, cancel the first after the first three bytes, refresh the layout and finish at the recorded 8 ms on the host clock. Predict one request, a single applied survivor and the exact saved paste plus keys. Force an inline response and separately split E65b's late cursor report across handoff. Refuse reattribution even after the prefix drains. Compare the successor's bytes with the entire saved line. Counterexamples include missing or duplicate bytes, a surviving claim, timer, write or listener after close and a changed result on resize. Control the 200 ms deadline and CPR ambiguity separately in tests. Require working original screen, input and cleanup controls. Mutate the next reader and subscriber outcome independently. Keep the host stream alive through disposal, then destroy the private fixture within 20 seconds.

M06.6 reviewed build. Repeat unchanged stream inputs on the revised adapter as E153b. Require matching trial results. Independently inject bytes during cleanup and from a resize listener registered first, then resize after reply acceptance and before session commit. Expect ordered bytes, no stale cursor, and continued cursor eligibility on width calibration alone.

E153c repeats M06.6 for the listener-order fix. Challenge with a fresh window request from a listener preceding the dispatcher and a stale report arriving while the host reads new dimensions. Only the former can be applied.

## Q22.1 · M22.3

D8.3 · In installed 0.46.0 compare an immediate ordinary READY frame against a blank 16×6 widget before feeding the mode 2026 answer. Count changed pixels on the first line against an empty neighbour. Record host monotonic times at dispatch commit, writer response, paint observation and feed. Use the real returned status. Separately exercise E60 direct and tmux reports with their independent image controls, normal completion and deliberate interruption. Predict a close obligation only after a local open, deferred probes inside, zero control writes to stderr, input preserved with unavailable synchronisation and no close after replacement. Reject lost keys, duplicate transitions, wrong recipient or leaked timer. Challenge the observed paint and ownership independently. Use macOS 27.3, Node 26.15.0, Chrome 159.0.8154.113 and xterm.js 6.0.0. Invalidate for a broken control, changed inputs, page errors or missing disposal. Close the private page and browser within 60 s. Archive the package digest, instruments and separate observations.

E154b repeats the M22.3 controls under the reviewed archive. Require the same on-screen sequence, dispositions and independent event ordering. Also exercise an inherited pane around a reset display, writer loss before commit, resumed output and a mismatch between layout and writer in test/frame-window.test.mjs.

E154c repeats M22.3 after accepting readiness facts from class accessors. The delayed commit test withdraws writer availability through a getter.

## Q17.1 · M17.6

D8.4 · Use installed 0.47.0 on macOS 27.3 with Node 26.15.0, xterm.js 6.0.0, Chrome 159.0.8154.113 and zsh 5.9 without startup files. Reuse M14.2's private foreground supervisor and all ten two-pipe trials. Query 2004 on the controlling TTY before changing anything. Compare reset and inherited set, selected output, cancellation, SIGINT, EBADF during draw or inverse, termios before host repair and the untouched successor paste. Replay actual initial mode and writes under M25.1. Compare the ZLE prompt with just its enable removed on cancellation, interruption and failed restoration. Predict literal A Ctrl-A B with repair or existing framing, BA otherwise. Reject changed streams, controls, failed cleanup or missed five-second child deadline. Reuse E63 events with and without the focus bytes, feeding one byte at a time while a mode request waits. Expect unchanged bytes, both paste boundaries, independent gained and lost callbacks and only the outside answer consumed. Challenge a wrong selection, lost focus callback and changed editor value. Close all private PTYs and browsers.

E155b repeats M17.6 after limiting the [initial caller's](https://github.com/promptctl/terminal-capabilities/blob/b7f3748/research/implementation/picker.mjs) Escape flush to the cancel slot after paste. Earlier chunks can end at a split introducer. Verify the exact startup difference and the bytes following a deliberately failed restore. Challenge an earlier reading and a new unbound layer report independently.

E155c uses the M17.6 matrix with the last observed session sequence as the uncertainty baseline. Replaying a known set from before an inverse must leave it unresolved. A later, attributable set permits a known owner to retry.

## Q17.1 · M17.7

D8.5 · Replay E62d's active and restored reports, PTY mouse segments and keyboard control through an installed 0.48.0 editor. Compare direct and tmux paths for legacy, SGR, 1016, drag and motion. Map the same item from cell 4,4 at 80×24 to 8,7 at 64×20 using actual sample geometry. Compare the editor's independent decoded callback, selected item and x key. Vary pixel scale availability, missing release, stale layout, forced reservation and raw key denial independently. Expect no click binding for a lost release, no raw fallback after denial, and cell rather than pixel delivery in the pane. Replay E62f's exit controls and drive a fresh 32×8 widget with the recommended controls and then interrupt. Observe active and next clicks and key callbacks, with inherited and deliberately missing cleanup as contrasts. Challenge wrong target and next click independently. Use macOS 27.3, Node 26.15.0, Chrome 159.0.8154.113 and xterm.js 6.0.0. Invalidate for a broken control, changed inputs, page errors or missing disposal. Close the private page and browser within 60 s. Archive the package digest, instruments and separate observations.

M17.7 correction before E156b. The [initial caller](https://github.com/promptctl/terminal-capabilities/blob/c3b4d39/research/implementation/gestures.mjs) checked the movement segment alongside a separate click. Replay each drag's own down, move and release in order under a shared attempt identifier. Require matching target for stationary clicks, check the entire five-mode vector at cleanup, and challenge a changed unrelated tracker and an inherited tracker beyond a native layer.

E156c repeats M17.7 with contradictory attempts kept in the decision. Challenge two otherwise identical trials by removing only the second release callback. A successful first attempt must not override the miss.

## Q30.1 · M30.6

D8.6 · Does a subscriber learn which recipient facts changed before the next write? Compare the existing E151 direct, filtered and stale margins with a mounted 16×6 widget. At fixed size change the actual reset filter and refresh declared delivery. Check the selected redraw and observed recovery before another control, provider replacement and OS light/dark updates with no default-colour reports. Require the corresponding notification only. Track subscriptions before and after independent disposal.

Run an installed Node dashboard in the foreground on a separate raw PTY with machine stdout piped. Record on the master what was sent before the first probe, during requested queries and at handoff. Use E65 and E65b as shared-request and late-reader controls. Force a paste containing a mode reply, resize during a shared 2004 exchange, cancel one interest, split the actual answer, select a row by key and pointer, release acquired modes and suspend before the second answer. Resume with a new generation. Distinguish induced response timing and input from observed widget output. Inspect the actual grid, accepted row, full data stream, next paste, mode recovery, disposition of the late bytes, host listeners and scheduled callbacks. Reject an unpaired control that writes, a stale application, a lost key, extra output, altered flags or pending work. Bound the child at 10 seconds and close both PTY ends after sampling. Use macOS 27.3, Node 26.15.0, Chrome 159.0.8154.113 and xterm.js 6.0.0. Invalidate for a broken control, changed inputs, page errors or missing disposal. Close the private page and browser within 60 s. Archive the package digest, instruments and separate observations.

M30.6 setup note. A pilot made the child the terminal session leader. The parent could not read the foreground group or restore the device after the leader exited (ENOTTY). A second launcher used the wrong working directory for the child. These attempts produced no application comparison. Keep the observer as session leader through final sampling, run beside the installed entry, and use its foreground group for the child. Pass actual widget mode reports, key, click and next paste through the PTY in prescribed fragments. Supply an induced keyboard flags response. Replay the exact master output on the widget for a separate check of visible rows, restoration and the next paste. This checks order on the wire and effect at replay, without claiming a bound on live paint latency.

M30.6 repeats the installed comparison as E157b after correcting single capture, attributed geometry after invalidation, queued writer denial and cancellation during delivery. Retain E157 as the first archive. The same independent checks and controlled paths apply to both. Exercise the additional interleavings in the public connection tests.

## Q05.3 · M05.3

D9.1. Determine whether the order of tmux 3.8a and Screen 4.00.03 changes which OSC 8 links reach the grid and who sees a cursor query. Use macOS 27.3 arm64, Python 3, Node 26.15.1, a private 80×24 xterm-256color client, xterm.js headless 6.0.0 and a separate control socket. Record executable and tool hashes. Use fresh sessions with status and startup banners off. Request hyperlinks and record effective features and allow-passthrough. Try tmux alone on and off, Screen alone, then both orders with the gate on. Input order runs from the writer to the outer terminal.

Send a native link and CPR, then the same label in complete DCS envelopes using BEL or ST for OSC termination. Apply the far wrapper first. For an independent forwarding control send a wrapped cursor request at a distinct position. Compare a native plain marker before each sample. Keep the tested candidate independent of library advice. Check the complete outer stream and independent grid for [there]END, both neighbours and the exact URI. Record the cursor query at the outer PTY and the parser reply before returning it. Drain the writer on both sides of that return. A CPR present before releasing the parser answer came from inside the path. Do not infer the exact nested process from whole-path absence. Independently use E06 for nearest responder signatures. Allow at most three seconds for a marker and use 150 ms quiet windows. Require the control marker, unchanged setup, terminated private sessions, successful parser exit and restored input. Retain failed setup separately.

Predict native link loss with Screen, local native CPR, and wrapped delivery through enabled tmux. A nested ST can terminate Screen's wrapper. A changed URI, missing neighbour, absent request or mismatched return with controls intact contradicts the corresponding inference. Test declared visibility, exact and one-short byte limits and C1 ST separately as controlled inputs. These limits are host budgets, not measurements of maximum buffers.

## Q05.3 · M05.4

Feed only pre-write facts to an installed 0.50.0 caller. Compare its answers to M05.3 and E27a–c, including SSH with a local AsyncSSH 2.24.2 channel with and without a PTY, and Zellij 0.46.1 with pane frames off. Reverse the outer-first E27 names. Withhold a setting, change a build, supply a stale hint, move an attributed answer behind an unknown layer, and contrast a machine sink with an interactive writer. Reuse E86b feature and gate readbacks and E14 as an independent wrapping control. Compare chosen routes with independent encoding and receiver observations. No claim about a distant peer's latency. Use a fresh offline installation on Node 26, bound the caller to 20 seconds and retain the archive, instrument and input digests and clean exit. Break an origin, URI or boundary and require a changed conclusion. Withdraw a comparison with a broken control.

## Q05.3 · M05.3b

E158 stopped before the ST arm in Screen → tmux. No CONTROL2 appeared after the BEL sample. A wrapped frame can affect the next parser state. Run each of the twenty M05.3 arms on its own new outer parser, PTY and private server pair, with one plain marker. Keep the same observations, predictions and acceptance checks. E158b inadvertently launched the previous collector before the change was applied. Score only the isolated E158c attempts in M05.4.

## Q05.3 · M05.4b

Keep the installed caller and M05.4 controls fixed for E159b. Compare its revised 0.50.0 archive after review against the same receiver outcomes. Also require the exact native actions on direct and SSH and a native link but no outer query for Zellij. Keep E27b solely as a native topology contrast. Use controlled public tests for file or unpaired output, withdrawn evidence in a client list, saved wrapped versus native responses, inconsistent versions and reversible screen acquisition. A denied or unmeasured operation must not acquire an actionable plan just by adding a layer.

Run M05.4b again for E159c after aligning the pager rule with the screen and motion checks. Keep every stimulus, recipient control and scoring rule fixed. Give the same TTY a pager role and require a declined query and no display attribution in the public tests.

## Q08.1 · M08.6

D9.2 compares an isolated install with the retained independent PTY controls. Use E86b's four tmux 3.8a client feature and gate readbacks, E158c's Screen 4.00.03 and both nesting orders, E79b/c's simultaneous clients at 80 × 24 and E14's two replies reaching one pane without an identity. The display parser is xterm.js 6.0.0. Present client configuration and writer assignment before choosing. Hold the receiver's URI, grid and reply evidence out of the deciding function. Validate the original controls and record the caller, input and archive hashes.

Expect native broadcast for the two native clients, a shared wrapper when both eligible tmux clients accept it, and common text for divergent routes with no private writers. Give unique private writers to prefer each recipient's working link representation. Measure the exact frame and one-byte-short budget through the tmux → Screen stack. A strict formatter must prevent styled output and all output if text is stripped too. Reuse the same two paired facts for a cursor query and require decline because the pane has two possible responders. Change a receiver URI or one recommendation and require the reader to fail. Withdraw a comparison with a missing control. The mixed compositions reuse measured recipients as separate replay inputs and impose declared budgets and private access in the caller. They do not measure a new tmux server configuration or establish cross-client return identity.

Repeat M08.6 for E160b after review. Keep the deciding caller, receiver inputs and schedule fixed. Compare every outgoing frame, including the plain destination, unwrapped private write and a suppressed writer. Use a getter regression to verify that a host callback cannot make the operation used to assess the endpoints differ from the operation planned for delivery.

## Q08.1 · M08.6b

Refine E160c's nested input using E158c's actual client feature list and effective gate rather than the feature list of the standalone control. Check emitted bytes independently for all selected writers and keep the E160/E160b captures. Do not score E14 as simultaneous natural replies. Its identical return came from a different injected client in each of two later arms. A duplicate private writer must be reported without exposing its slot.

## Q30.1 · M30.7

D9.3. Use two separate xterm.js 6.0.0 Chromium receivers at 80 × 24 and an installed 0.52.0 server with a dispatcher per independent input. Hold one mode response from B after its parser replies. Change B to C at the same cells while A keeps its connection. Move the host's renderer/input destination explicitly. Feed the old reply followed by a key and one bracketed paste into the same dispatcher. Capture both output grids, the outgoing query, incoming parser bytes, exact input release, retained or retired claims and timer cleanup. Sample the label, both brackets and handler targets. The widget observes bytes and has no detection dependency.

Use E79b/c to check the real mixed-client link contrast, E14 for unchanged grid across attachment and E157b for an independent late-input and same-size replacement control. The old build and relay supplied to the caller are a controlled host event. Chromium runs the same measured parser in both receivers. Withhold membership once, reverse its order, update settings at the same size and exercise detach/reconnect. Predict withdrawal of B's keyboard, screen and link evidence, no applied old answer for C, intact successor input, and no refresh or subscription churn on A. A mismatched destination, duplicated input, changed unaffected reading, stale applied reply, changed grid or failed receiver teardown challenges the result.

## Q30.1 · M30.7b

Repeat M30.7 with labelled host release destinations. Move the active destination from B to C before the watcher retires the old interest. Retain the write owner captured at commitment and the destination active at cleanup. Check that exactly one old write lease retires and the replacement receives the original late reply and ordinary input. Exercise the same mixed audience once with independent writes, and require A's five handlers and B's visible plain URL. E161 is the previous observer with an unlabelled input release log. E161b adds the destination and private-write observations.

## Q06.1 · M06.7

D9.4. Compare macOS 27.3 arm64 direct PTY with a dedicated Tart Sonoma 14.8.7 arm64 guest over host-only OpenSSH client 10.6p1 and guest server 9.9p2. Run the same Python peer in both PTYs, with TERM=xterm-256color, an explicit 80×24 grid, a foreground controlling terminal, original mode readback and raw input. Use Chrome 159 and xterm.js 6.0.0 on the host for both. Alternate direct and guest runs for three prompt replies, two gated handoffs and one intentional suppression per path. Each attempt gets a fresh PTY and widget. Record setup failures separately. The transport, guest system and virtualization jointly vary.

Before issuing the probe, the application writes a first-frame label with a trial ID and a colour patch. The display records an initial blank screenshot crop, the exact label and the first positive crop. Use the first positive screenshot as an upper bound. Send a one-byte start control after the first frame check, so screenshot work cannot delay the prompt query. Pair the host and application by trial ID, arm and generation. Record query bytes at commitment and arrival. Force cursor row 3 column 7 and verify the actual parser data. The prompt arm forwards those bytes immediately. The held arm sends a cancellation control, waits for the successor acknowledgement, then releases the captured CPR with ordinary input. Suppression keeps the parser emission but never forwards it, leaving the 400 ms reply observation right-censored. Use a 50 ms quiet tail after the successor's exact key and bracketed paste.

Separate guest commitment-to-return, display arrival-to-release and host frame arrival-to-first-sample, each on one monotonic clock. Bound readiness and controller operations to five seconds. Record real reply measurements separately from induced holds, suppressed input and launch. Require both peers to agree on the committed and returned bytes and their owner, and require the sender to restore the original flags and grid. A wrong pair, missing paint control, transport error or failed cleanup withdraws the comparison. An apparent prompt reply that predates host release, or a held return applied by the first reader, would challenge the prediction. Use E11, E27a and E52 as separate controls. Draw no conclusion about an Internet peer's latency or a universal timeout from the small sample.

## Q06.1 · M06.7b

E162 reached the first direct PTY teardown. Darwin rejected the controller's extra flag read after the foreground session leader exited. The peer already restores and rereads flags and dimensions before emitting DONE. Retain that readback, the exact DONE marker and clean controller-observed exit. Remove the post-exit descriptor check. Keep all stimuli and scoring windows. Use E162b for the complete comparison.

## Q06.1 · M06.7c

E162b completed twelve exchanges with zero exits but failed the strict restoration readback. Keep the records and exclude them from timing summaries. Record the exact changed termios fields, local-flag difference and original and restored grid. Use TCSAFLUSH only after both readers and the quiet tail finish, then reread the fixture. No input is discarded between the old and successor readers. Preserve the rest of the protocol, arms and observer. Use E162c for the revised control.

Replay clarification for M06.7c. Check the matching causal edges directly only where the two processes use the same host monotonic clock. For guest prompt returns, the host read-to-release duration must fit within the application turnaround. Allow the greater of 0.1 ms or one percent of the host duration for a coarse consistency check across clock rates and sampling. This check rejects impossible records and does not set a caller timeout. An arbitrary shift in the guest clock must leave every estimate unchanged.

## Q10.1 · M10.5

D10.1. Compare a clean installed 0.53.0 caller with retained xterm.js 6.0.0 image add-on 0.9.0 outcomes in E72/E74 and Kitty 0.51.1 in E73d. Use original raw DA1, the exact Kitty query ID and effective add-on configuration. Calibrated prior observation of placement from the Kitty raster can inform a scoped action. Judge the choice separately using the Quartz observer and the later scroll, repaint and deletion samples. For E72 the caller has the effective image options and a declared filtering hop. Hold the pixel data out of that decision. For iTerm2, keep an absent assembler observation distinct from confirmed assembly. Accepted parts or an image reply cannot authorize placement. A stale scope, missing transfer grant or unknown route cannot authorize a transfer. Hold cleanup, text, colours and raster calibration fixed. Require the receiver's exact size and position, identity of the addressed reply, and independently recorded cleanup. Mutate the address, raster or selected operation and fail the comparison. Record resulting archive and instrument digests.

## Q10.1 · M10.5b

Repeat the installed comparison for E163b. Derive the caller's Kitty input with the existing independent Kitty raster reader, including placement bounds and timed witness. Withdraw failed or inconclusive source observations. Score against the distinct Quartz series. Check the exact named protocol and recipe index, and compare calibrated stage positions as well as tile size and colour. Preserve E163 as the first installed result.

Repeat M10.5b for E163c after separating assembled bytes from successful decoding. Verify that contradictory single-string decoder evidence withholds a host-assembled preview, while independently observed native multipart paint can still support that operation. Keep the same receiver controls, input binding and image bytes.

E163d repeats the reviewed M10.5b comparison on the 0.53.1 archive. The 0.53.0 release check rejected the inherited release category before publication. The forward packaging correction changes the package version while leaving the deciding caller, graphics implementation and observer inputs fixed.
## Q10.1 · M10.6

D10.2. With a private Kitty receiver, compare the same RGB tile via inline bytes, a receiver-local file and a receiver-local POSIX shared memory object. Include an absent shared memory object. On a strict-host-key OpenSSH host-only connection to a dedicated Sonoma guest, run one foreground PTY sender using an exact file reference provisioned on both systems and one using a guest-only file. The guest retains the synthetic file through the sample. Prove its contents and presence independently of the Kitty response. Record matched acknowledgements, calibrated Kitty and Quartz raster positions, which reference the receiver could resolve, emissions and cleanup. A guest-only paint, a missing visible tile, a mismatched reply or an uncontrolled observer would challenge the comparison.

Replay E74's separately measured single and multipart outcomes with its induced 128-byte relay ceiling. Keep the 266-byte reconstructed decoder command separate from the six relayed commands. Compare independently serialized tmux DCS bytes at a caller-imposed exact limit and one byte below it. Send the fitting command through a private tmux and measure paint. A shorter command with more ESC bytes can fail before the longest raw command. Challenge each failure with a usable fallback and count attempted image writes at commitment, separately from decoder or transfer replies. Forced negative probes exercise the receiver. Installed refusals issue zero candidate writes. Record package and instrument digests and repeat from the public archive.
The pilot needed the explicit leading slash on the receiver's POSIX object and a separate cursor-placement command before tmux passthrough. The unprefixed name failed while Python could still open its object. With cursor and image in one write, tmux passed the image before painting the cursor, obscuring the calibration stripe. E164 preflights the cursor and keeps the same raster and reply criteria.

## Q10.1 · M10.6b

Compare the installed selector at E164's exact DCS length, one byte below it, and against both receiver namespace outcomes. Independently serialize the nested short-frame counterexample. Read E74's actual widget raster and compare the single and assembled placement; the native multipart arm must stay blank. Commit the chosen frames to a capturing byte sink with same-length stand-ins for redacted receiver references. Score the sink's attempted writes and lengths separately from live terminal emissions.
E164c repeats M10.6b against the release-candidate archive on Node 20. The native and widget controls and selecting caller are the same as E164b.

## Q10.1 · M10.7

D10.3. Use an installed caller on a D8.6 connection to a private Kitty window. Paint an edge-relative tile at 80×24. Scroll one row and check that its raster and label move by one row. Notify the caller and repaint from the revised anchor. Resize to 64×20, wait for actual PTY dimensions and evaluate the next plan. Record calibrated Kitty and Quartz rasters with the same stripe and changing witness for each placed raster and before/after removal. Make an independent 64×20 Kitty receiver current. The old recipient's pending placement and removal must fail their commitment checks. Record exactly which terminal gets the write. Require a new tile and successful removal on the new recipient and retained ordinary text.

Use a separately measured xterm.js widget and E74 add-on controls to exercise text fallback with zero downloads. Check text refusal independently on a machine stream. Distinguish native pixels, widget pixels, commitments and replies. Challenge forged placement receipts, corrupted pixel evidence and removal attributed to the wrong recipient.
The E165 pilot exposed the Kitty cursor side effect at the bottom row and an unchanged-size scroll invalidation gap. Keep that result separate from the accepted comparison. Set the placement cursor flag C=1, invalidate on the host's output event, and require current at commitment. E165b retests the geometry. E165c repeats the comparison with separate write commitment and completion, then verifies an explicit caller-owned widget erasure. The shapes and recipient checks are unchanged.
E165d holds a fresh uncommitted placement across replacement and gates the installed caller's input on the prior reader's exact placement, scroll and removal outcomes. Completion on the same live display remains attributable after a resize; other pending plans are expired if completion changed image ownership.
## Q10.1 · M10.8

D10.4. On a private Kitty 0.51.1 receiver, upload magenta and cyan in-band RGB frames with a controlled dwell. Pin both frames separately; start terminal-driven playback and sample Quartz without further frame writes. Require magenta → cyan → magenta at the calibrated tile bounds. Send one scroll and require both colours one cell higher, with the text label moving. A withheld second frame keeps the static raster under the same attempted selection. Stop playback, pin cyan and try an invalid composition followed by a left-half replacement from the magenta frame. Require cyan to survive the invalid rectangle, the affected half to change after valid composition, and the source to stay magenta.

For a separate image ID create a virtual placement and require no visible image yet. Use U+10EEEE plus explicit row and column marks and a four-quadrant fixture. Compare mismatched ID cells with addressed cells. Require their coloured quadrants and text cells to move together on scroll; erase those cells and separately release virtual image data. Record matched replies apart from effects, known writer, route changes, calibrated RGB crops, timings and cleanup. Kitty and Quartz should agree on stopped frames. Running phases use Quartz so independent delayed captures cannot alias different frames.

## Q10.1 · M10.8b

Supply control-derived current observations to an installed viewer and refiner. Check an eligible Kitty tile with upload, loop, composition and placeholders selected, then compare a missing frame, a refused composition, static-only and unknown receiver. Separate optional advanced operations from base transfers. The caller must commit its own bytes only on an authorized current placement. Require zero frame, composition, placeholder or download writes from static and text fallbacks. Mutate measured progression, composition, anchoring or calibration and refuse the affected evidence.

The native pilot exposed an added-frame acknowledgement with a frame number and a cyan tile that matched the green reference's original colour mask. Preserve the complete bounded reply for separate parsing. Locate the reference stripe within the first row established before any tile is drawn, then compare the independent cropped RGB data.
The installed pilot exposed two fixture issues. The composition-filtered arm needed a display-attributed grid to keep its base placement eligible. The refused placeholder arm needed the ordinary static encoder before committing bytes. The reviewed comparison supplies the display grid, chooses virtual bytes only when anchoring is eligible and challenges the native command and recipient identity independently of its recorded pixels.
