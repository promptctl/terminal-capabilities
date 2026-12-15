# How to establish that a capability works

[Sixteen foundational studies](../research/foundations/README.md) exercise these boundaries. Check a handler again after replacing the row in place, compare a clean first-frame baseline at the same cells, and follow late input beyond the first owner. A failed control excludes its own contrast. A changed result under intact controls is a finding.

The [research process](../research/README.md) applies even when there is no proposed library behaviour to test. Review the question, method, instrument and inference independently. The [retained studies](../research/findings.md) include both failed controls and scoped results. This chapter explains how to choose an independent observation and how to use findings to evaluate a library.

The test oracle for a detection rule must come from outside that rule. A screenshot can show an underline and cannot prove that the previous keyboard mode was restored. A transcript can prove a reply arrived and cannot prove an OS showed a notification. Choose the observation that would disprove the claim.

[Contour's terminal comparison](https://github.com/contour-terminal/terminal-comparison/blob/master/REPORT.md) gives a useful example. Its automated underline checks ask XTGETTCAP. The report lists VTE, Konsole and Alacritty as terminals that render styled underlines even though they did not answer the capability query in those tests. Preserve both findings.

## Independent evidence, from cheapest to most specific

| Method | Suitable assertion | What it cannot prove |
| --- | --- | --- |
| Pure fixtures from source examples and reported failures | Precedence, version parsing, scope, conflicting evidence, route construction and reproducible explanations | That a terminal implements a documented operation |
| Replay of captured, redacted bytes through a fake clock and an input dispatcher | Framing, splitting, matching, deadlines, cleanup and the exact unrelated bytes returned | A new terminal or proxy accepts the request |
| PTY plus actual program or multiplexer | What the child sees, mode changes, descriptor behaviour, transformed bytes at each boundary | What a graphical frontend drew or a service delivered |
| Independent emulator with inspectable grid | Cells, wraps, cursor, style, hyperlink metadata and mode transitions for that implementation | Another emulator's behaviour, font shaping, permissions or UI handlers |
| Named host and version with a purpose-built test | Click destination, rendered appearance, native events, user-facing controls, end-to-end recovery | All versions, user settings or other clients of the same session |

Compare [vttest](https://invisible-island.net/vttest/vttest.html) screens for cursor, erase and scrolling behaviour against the same operations in the development harness. Include a known-good operation and a deliberately absent or disabled one. For newer protocols use the vendor's test program or protocol examples independently of the package encoder. Reduce any disagreement to a small reproducer on that build.

## A record someone else can reproduce

For each run keep a stable case ID and date, provenance of the external expectation, exact application and dependency versions, executable architecture, OS/build, terminal product and engine, profile settings, transport and per-client hop order. Record the descriptor topology, relevant environment keys, database source and entries, initial state, ordered bytes with relative times, result, independent observation, cleanup status and any conflicting fact. Include unobserved fields explicitly when they could change the conclusion.

The [redraw study](../research/findings.md#f02) illustrates the distinction between evidence and inference.

| Observation | What can be checked independently |
| --- | --- |
| [E04](../research/evidence/E04.json) | Compare exact client bytes through the suffix, command settings, outer terminal description digest, acknowledgement and client exit. The receiver did not answer discovery. |
| [Grid replay](../research/display/replay.mjs) | Check all 13 cells from a fresh 80×24 buffer. The target, its scope, underline and inverse are separate assertions. |
| [E08](../research/evidence/E08.json) | Match the frame and screenshot digests. Verify each label cell and both brackets against the local activation handler. Inspect [appearance](../research/evidence/E08.png) independently. |
| Remaining uncertainty | Both xterm.js builds share code. An independent renderer or native desktop host could give a different result. |

Use isolated processes, empty test directories and dedicated PTYs. Capture only synthetic labels and deliberately supplied input. Never record full environment dumps, user keystrokes, live clipboard data, session identifiers or remote addresses. Test a sensitive operation with an isolated dummy provider and an explicit operator action. If a prior state cannot be read and safely restored, use a disposable session or skip the effect and record why.

## Follow a task through exit

For an application claim, run the [field comparison procedure](../research/README.md#checking-a-prediction-against-an-application). Preserve negative outcomes even when the primary command succeeds. The independent observations below extend the record checklist.

| Claim under review | Check that could defeat it | Published comparison |
| --- | --- | --- |
| A diagnostic is safe | Parse the complete recipient stream on failure, compare separate and shared destinations and inspect exact post-formatter bytes | [F20](../research/findings.md#f20) |
| The application restored the interaction | Verify the selected item, cancellation, final parsed commands, kernel settings and the next owner's input before resetting the fixture | [F21](../research/findings.md#f21) and [F25](../research/findings.md#f25) |
| A reply is timely | Log the frame schedule, time in the library, independent close, raw reply and subsequent input on a named host | [F22](../research/findings.md#f22) |
| The framework consumed its reply safely | Compare requested and applied modes, key events, echo samples, printable PTY output and cleanup on every writer | [F23](../research/findings.md#f23) and [F24](../research/findings.md#f24) |

The records cover these paths once per condition. Use independent visual observation for paint and native key generation for encoding. The [subsequent shared widget comparison](../research/foundations/widget/study.md) tests whether the isolated ZLE result survives a return to a running editor. The studies do not supply latency percentiles.

## Coverage plan

Run a short control suite on every target in [the platform study](03-paths-and-versions.md). Start with a direct connection, then vary one factor. Cover high-risk combinations deliberately instead of claiming that a Cartesian product has been tested.

| Priority | Comparison | Decisive observations |
| --- | --- | --- |
| 1 | Fresh process with stdout/stderr independently redirected, interactive vs redirected stdin, pager, plain file, CI and forced colour | Byte-clean machine stream, independent link and colour output, no unsolicited reads or terminal queries |
| 1 | Direct, tmux default vs declared features, Screen, Zellij, then both orders of a nested pair | Exact responder and outward bytes, generated link IDs, fallback on a blocked path, ordinary input preserved |
| 1 | Two windows or clients of different capabilities, attach and detach with unchanged grid size | Per-client differences, generation change, no old replies or restoration sent to a new client |
| 1 | Keyboard mode, focus, paste and synchronised update while a query is pending, including abort | No startup deadlock, accidental keystrokes, stuck mode or lingering subscriber |
| 2 | Native Windows console and Windows Terminal vs the same host with WSL, native Ubuntu vs Ubuntu in WSL | Handle modes, bridge versions, forwarded hints, XTVERSION and mode replies, grid and event differences |
| 2 | macOS system terminal, iTerm2 and the other listed macOS hosts, plus VTE hosts with settings varied | Visible unknown-query debris, different hyperlink handlers, palette restoration, direction and width |
| 2 | SSH with and without PTY, minimal container with missing terminfo, extra round-trip delay and jitter | Time to first useful answer, complete and partial outcomes, late input and evidence still available |
| 2 | Direct xterm.js with a registered handler vs a remote PTY in the listed editor and browser hosts | Engine version, handler invocation, resize propagation, permissions and absence of Node globals |
| 3 | Images, notifications, badges, shell marks and clipboard in disposable environments | User-visible result, geometry, denial, action delivery, no duplicated events or persistent changes |

**Earlier evidence.** [Local results](02-experiments.md) cover split output, variable conflicts, headless state and cursor behaviour, two private multiplexers in both orders and four output captures. [Controlled handoffs](../research/findings.md#f06) cover direct and same-host SSH delivery with a scripted responder, plus parser emission during an update. [Shared tmux clients](../research/findings.md#f08) cover per-client cell effects, gate changes and queued or delayed input on real PTYs. [Source comparisons](03-paths-and-versions.md) establish three release boundaries. The two [API examples](07-architecture.md) type-check against the proposed declarations using TypeScript 7.0.2, Node 20 types, strict checking, exact optional properties and unchecked index checks. The type check also rejected a route for unsupported use and a paste encoding for a hyperlink. These were declaration tests.

**Foundational comparisons.** [The study index](../research/foundations/README.md) adds native applications, Linux kernel and GUI controls, Windows and WSL observations, browser and PTY products, Zellij, and visible effects. For example, [the native link test](../research/foundations/macos/study.md#f27) detected an adjacent activation after calibrating the exact click coordinates. [The installed version comparison](../research/foundations/builds/study.md) checked which cells stored the target separately. A new implementation can use both controls. The SSH paths were local. Remote latency distributions and applicability to other builds remain unmeasured.

## What the installed application changed in the procedure

* Inspect a successor’s raw line and echo separately. [Two late replies](../research/findings.md#f45) survived a renderer change even when both new requests were refused.
* Verify a cleared patch and the callback at the old position. Repeat after pointer travel across a different row. [The first cleared grid](../research/findings.md#f46) still activated the old link.
* Observe the next paste before handing control to an editor that can enable the mode. Compare that with the accepted line after the editor resumes. [The kernel settings](../research/findings.md#f47) matched even on a failed restore.
* Sample state at process launch, application entry, owner change, runtime exit and fixture cleanup. [The PTY pilot](../research/findings.md#f48) observed settings changing again at exit. Check actual receiver effects on a pipe and capture each attached client’s bytes [separately](../research/findings.md#f49).

## Maintenance and performance

* Begin each new fact with a first-party document, pinned source comparison or independently observed fixture. Record whether it establishes recognition, behaviour or visual outcome. Link counterexamples and keep older supported points when adding a regression.
* Recheck the nearest available earlier and later releases and the setting that changes the result. If the boundary is unknown, retain point observations rather than invent an open-ended range. When sources disagree, reproduce with a clean profile and isolate engine, distribution build and middleware versions.
* For passive calls measure cold import, first evaluation, repeated queries against a snapshot and allocations. Assert no access to ambient globals on import, zero writes and zero timers. Compare an isolated one-feature consumer with a full report.
* For active calls measure time to first usable render separately from time to last reply. Report p50, p95, sample count, timeout rate and late-reply rate by host and local/remote path. Include a silent endpoint and a blocked writer. Test a fake deadline exactly in deterministic tests. Report real scheduler overruns separately. Derive latency defaults from those data before claiming an acceptable wait.
* Keep compact redacted fixtures in regression tests and link larger visual evidence by immutable reference. An update affecting a recommendation is a behaviour change under [the project release policy](../PROJECT.md#releases).
