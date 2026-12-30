# Evidence and findings

[F26–F41](foundations/README.md) compare the evidence model with installed programs, host policies, terminal sessions and visible outcomes. Their individual records have their own timestamps and controls. The [preceding field study](../design-docs/10-field-study.md) supplies the retained inputs for the first comparison.

A record preserves what the instrument observed. A finding is a reviewable inference from one or more records. Anyone can cite the records and offer another interpretation. Follow the [process](README.md) to reproduce the comparison or add a counterexample.

Run `python3 -I research/report.py` from the checkout for a comparison and the list of questions without retained records. The [registered methods](comparisons.md) follow the [exploratory notes](../design-docs/02-experiments.md). The first studies used macOS 27.2.1 arm64. E15–E19 used Darwin 27.3.0 arm64 on 14 December 2026 UTC. Their scope ends at the recorded builds, configurations and observation boundaries.

## F01

The new [E53 pair](evidence/E53.json) on 15 December 2026 reproduced the detached contrast. See [the host comparison](implementation/theme.md).

**A detached tmux 3.8a pane returned its configured background without an attached display.** This is a point observation for [Q01.1](questions.md#q011) under [M01.1](README.md#m011). Two local repetitions agree. Independent replication on another machine remains open.

| Run | UTC start, 13 December 2026 | Default styles | Both styles set to `bg=#123456` |
| --- | --- | --- | --- |
| [E01](evidence/E01.json) | 10:02:00 | No bytes in 152.731 ms | `rgb:1212/3434/5656` in a 152.792 ms window |
| [E02](evidence/E02.json) | 10:02:01 | No bytes in 155.029 ms | `rgb:1212/3434/5656` in a 154.637 ms window |

Both pairs used macOS 27.2.1 arm64, Python 3.15.3, private PTYs and tmux reporting zero attached clients. The records contain the exact hex request and response, hints, style readback, recorder digest and restoration result. The elapsed times describe the full collection window. They do not measure reply latency.

**Derivation.** The test colour has three bytes, `12`, `34` and `56`. Repeating each byte gives `1212`, `3434` and `5656`. Both configured replies contain exactly those components. The two controls had the same request, version and attachment count. No GUI was connected to supply that colour. The [source trace](../design-docs/02-experiments.md) offers a mechanism consistent with the captures.

**Limits.** These records establish neither the colour of an attached client nor behaviour over SSH. They cannot separate the effects of the two style options or establish a universal timeout. A different tmux build, a replying control or a different configured value warrants a new paired record. Retain the original runs and compare their scope.

**Method development.** An earlier trial restored termios with TCSANOW but found the PENDIN flag changed. It failed the cleanup check and was excluded from F01. The retained trials use TCSAFLUSH on disposable PTYs and check exact restoration. This procedure is unsuitable for an application sharing a user’s live input.

**Possible uses.** A comparison report can show the two outcomes directly. A theme library can attach the sample to the pane and leave the outer display unresolved. Neither use changes the bytes or the conclusion.

**Replication for Q01.2.** A second investigator worked from the written procedure. Review found a race in the first implementation. The pane could write before settings had been verified. The [revised instrument](replicate.py) holds the pane at a tmux barrier until the controller has checked the configuration. It shares the output format with M01.1. The [new run E03](evidence/E03.json) under M01.2 repeated the silent control and the exact `1212/3434/5656` reply. The additional `#abcdef` pair returned `abab/cdcd/efef`. A constant reply cannot explain both. This is a second implementation on the same host, with the setup corrected during review.

## F02

**In the captured tmux sessions, adding `hyperlinks` preserved the target and its exact scope.** Q02.1 and Q03.1 share [M02.1](comparisons.md), [six original client frames E04](evidence/E04.json) and [browser observations E08](evidence/E08.json). Each capture starts before client setup and ends after the unlinked suffix. The silent receiver supplied no discovery replies. Each emitter acknowledged the frame and all six clients exited successfully.

| Path | OSC 8 at the client | Matching label cells | Exact target activations | C underline | C inverse |
| --- | --- | ---: | ---: | --- | --- |
| Direct | BEL, no ID | 5/5 | 5/5 | Curly | Off |
| tmux 3.8a default | Absent | 0/5 | 0/5 | None | Off |
| tmux with `hyperlinks` | ST, generated ID | 5/5 | 5/5 | None | Off |
| tmux with `usstyle` | Absent | 0/5 | 0/5 | Curly | Off |
| tmux with both | ST, generated ID | 5/5 | 5/5 | Curly | Off |
| Screen 4.00.03 | Absent | 0/5 | 0/5 | Single | On |

[Grid replay](display/replay.mjs) in @xterm/headless 6.0.0 found the same 13 letters and punctuation on every row. Where the link survived, only the five cells of `there` resolved to `https://example.org`. A byte-for-byte test would reject both tmux successes because the identifier and terminator changed. A test for extended attributes alone could mistake an underline for a link.

[Browser activation](display/activate.mjs) used @xterm/xterm 6.0.0 in headless Chrome 159.0.8154.59. Each of 42 clicks targeted one of seven cells. The local handler received the requested URL 15 times. Neither bracket ever activated. No navigation or URL recognition addon was involved. The host and headless parser share xterm.js code. Activation adds a distinct observation, with no evidence for an independent engine, native desktop application or external URL opening.

## F03

**On these paths, `usstyle` and `hyperlinks` had separate effects.** Compare the two single-feature rows of E04 with the direct and combined controls above. Screen emitted SGR 4 and 7 for the curly request. The resulting C had a single underline and inverse video. The plain P, single-underline U and subsequent reset all passed on every path. An editor could preserve the letters and still highlight a diagnostic incorrectly.

![Browser rendering of the six captured frames. The last C is inverted. Curly underlines appear on the direct and two usstyle rows.](evidence/E08.png)

The screenshot records the rendered first rows after the pointer moved away. The log binds this image and the source frames by digest. Compare this with [the earlier redraw](../design-docs/02-experiments.md), which stopped at the label, before the close. That run could establish URI presence but could not establish the right boundary or a click. The new frame includes both. The result concerns the first painted frame through `]END`. Resize, subsequent repaints and multiple clients require new observations.

## F04

**A single process gave different recommendations for its two writers.** [E05](evidence/E05.json) covers Q04.1 under M04.1 with Node 26.15.0. The 14 earlier stderr rows agreed with the original table. The baseline used distinct PTYs. Each redirected descriptor went to `/dev/null`. In each direction, the remaining PTY retained level 3, depth 24, links and interaction. The redirected writer had level 0, unavailable Node depth, no links and no interaction. With both redirected, both calls returned `label https://example.org`. The record contains the UTF-8 encoding of each returned string. It does not capture a downstream pager or a real pipeline.

* `NO_COLOR=1` left supports-color 11.0.0 at 3 while Node reported 1 bit. Empty `FORCE_COLOR` gave 3 and 4 bits respectively. With `FORCE_COLOR=0` link detection turned off and interaction remained on.
* `CI=false` disabled interaction. `VTE_VERSION=5000` and `0.50.0` gave opposite link answers. Unicode advice stayed positive in every row.
* The separately measured supports-hyperlinks 5.0.0 and the terminal-link 5.0.0 output agreed here. The latter resolved versions 4.6.0 and 10.2.2 of the link and colour detectors. The [lock](detectors/package-lock.json) and record preserve that distinction.

These are detector responses to injected settings. They cannot identify a physical display, verify a VTE defect, measure font support or settle preference policy.

## F05

**All nine reply windows matched the standalone inner layer in both nesting orders.** [E06](evidence/E06.json) records four disposable PTY paths under M05.1 for Q05.1. All restored their input settings and passed private session cleanup checks. Screen inside tmux retained `TERM_PROGRAM=tmux` while returning the Screen pattern. Replies distinguish some interfaces even when inherited hints disagree.

| Request | tmux 3.8a nearest | Screen 4.00.03 nearest | [E07](evidence/E07.json) headless 6.0.0 |
| --- | --- | --- | --- |
| XTVERSION | tmux 3.8a | Silent | Silent |
| DA1 | `CSI ? 1 ; 2 c` | Same | Same |
| Modes 2004, 2026, 2027 | 2, 2, 0 | Silent for all | 2, 2, 0 |
| Keyboard flags, OSC 11, XTGETTCAP TN | Silent for all | Silent for all | Silent for all |
| Initial cursor | 1,1 | 1,1 | 1,1 |

All paths began at the same position. The earlier headless result of 1,2 followed a printed A, reproduced as a separate control in E07. Mode 2004 changed from 2 to 1 to 2 on enable and reset. Status 2 means reset, 0 means unrecognised and a silent observation carries neither answer. The PTYs used 150 ms windows. E07 observed data through each write callback. Neither procedure resolves delayed traffic, shared input or which remote display might also understand the same request.

## F06

**A new reader can receive the right answer to the wrong request.** For [Q06.1](questions.md), the controller in [E11](evidence/E11.json) changed which request it answered. In both cases reader 2 wrote the same cursor position query and received exactly the same 27 bytes in one read. That reader could not identify the request from the bytes. The controller could, because it logged the release separately. Elapsed times differed between runs.

### Delivery after cancellation

[M06.1](comparisons.md#q061--m061) used a fresh raw PTY per case. Reader 1 received `a` and sent `CSI 6 n`. For a handoff the recorder closed reader 1’s descriptor and opened a new duplicate of the same slave. No flush occurred between readers. On both the direct and [AsyncSSH](https://asyncssh.readthedocs.io/en/latest/api.html) paths the remaining input was `b`, a cursor position report (CPR) for row 1 column 1, `c`, a bracketed paste containing another copy of that CPR, then `d`. The silent case omitted the standalone CPR.

| Case | Independent control | What the reader received on both paths |
| --- | --- | --- |
| Prompt | Answer request 1 without cancellation | Reader 1 received the complete sequence. |
| Silent | No release during the first observation, 52.496 ms direct and 52.707 ms over SSH | Reader 1 received nothing in that window, then the keys and paste only. A search for the CPR substring would still find a match. |
| Queued | All 27 bytes readable before cancellation | Reader 2 received the full sequence without sending a query. |
| Held | Wait until reader 2 has sent request 2, then release the response to request 1 | Reader 2 received the full sequence. |
| Fresh | Same requests and handoff, release the response to request 2 only | Reader 2 received the full sequence. |

The [offline reader](read_delivery.py) checks the release order, transport bytes, actual reads and cleanup. In all five cases on each path the four keys arrived once in order and one paste arrived intact. All 12 PTYs restored and closed. This demonstrates delivery to the controlled readers. A real application's input parser could still consume the wrong bytes. There was no competing human input.

### How long did it take?

Each series used a warm path, a scripted response at each of 20 successive columns and one monotonic clock from query write to complete read. The table uses nearest ranks 10 and 19. The SSH subsystem carried binary data over a socket pair on this machine. It included the Python relay and encryption with fresh keys. Connection setup, forced handoffs and observation windows are outside the samples.

| Path | Complete | Median | p95 | Over 200 ms | Missing or incomplete |
| --- | ---: | ---: | ---: | ---: | ---: |
| Direct PTY | 20 | 0.005667 ms | 0.010209 ms | 0 | 0 |
| PTY with AsyncSSH 2.24.2 | 20 | 0.245750 ms | 0.367625 ms | 0 | 0 |

The held response was released 0.039792 ms after request 1 reached the direct endpoint and 0.410167 ms on the SSH path. The intervals **after cancellation** were 0.035584 and 0.402833 ms respectively. The explicit handoff caused the lateness. These samples measure neither the frequency of delayed answers nor remote network tails. They cannot validate the [proposed 200 ms budget](../design-docs/04-queries.md).

### Can the terminal generate the reply during a synchronised update?

**Yes in this parser.** In [E12](evidence/E12.json), headless xterm.js 6.0.0 reported mode 2026 as reset, set, reset in the treatment and reset throughout the control. In both, the full `CSI 7 ; 13 R` arrived before the write closing the update. The close depended on parser completion alone. The [reader](read_sync.py) checks the **last** byte against that boundary. The [counterexamples](test_sync.py) include a split reply and a reply emitted entirely after close.

The [reported WezTerm delay](https://github.com/wezterm/wezterm/issues/7918) therefore needs its own host comparison. We measured parser emission, independently of PTY delivery. We did not measure WezTerm, GUI painting or a real remote shell. To locate a delay on another host, observe emission and arrival separately with the frame closed independently of the answer.

**Implication for an input owner.** Retiring an old callback prevents it updating a new target. It cannot label bytes waiting for a new callback. When another indistinguishable request could still answer, keep the result unattributed unless the host can establish an independent boundary. Preserve pasted input even when it resembles an answer.

## F07

**Three differences between tagged sources survive a second inspection.** [E09](evidence/E09.json) records both peeled commit IDs, file digests, enclosing anchors and matching lines for each pair under M07.1. All six Git blob IDs matched the files retrieved separately through GitHub. Inspect the surrounding code at the pinned links to check the inference.

| Earlier file | Later file | What changed in the inspected code |
| --- | --- | --- |
| [Alacritty v0.10.1](https://github.com/alacritty/alacritty/blob/2844606db8201d40462a01b29299ac3c5a52c523/alacritty_terminal/src/ansi.rs#L937) | [v0.11.0](https://github.com/alacritty/alacritty/blob/8dbaa0bbd308a72075910ff32d8ffcca09ae3529/alacritty_terminal/src/ansi.rs#L1014-L1033) | The later OSC dispatch sets the hyperlink and clears it for an empty URI. |
| [tmux 3.2a](https://github.com/tmux/tmux/blob/3b929f332aafa7f1080eacc31feb11ffbb1d1841/options-table.c#L191) | [3.3](https://github.com/tmux/tmux/blob/87fe00e8b44901240fc22d7120c1b31e4331f6f5/options-table.c#L804-L810) | The later options table contains `allow-passthrough`, a window and pane flag with default 0. |
| [tmux 3.3a](https://github.com/tmux/tmux/blob/0b355ae8114511e1ff6359272b164f1cdf718e80/tty-features.c#L254) | [3.4](https://github.com/tmux/tmux/blob/9ae69c3795ab5ef6b4d760f6398cd9281151f632/tty-features.c#L361-L367) | The later client feature table registers `hyperlinks`. The [Hls capability](https://github.com/tmux/tmux/blob/9ae69c3795ab5ef6b4d760f6398cd9281151f632/tty-features.c#L96-L109) also has a build condition. |

Q07.1 remains open for installed builds. Neither absence in a particular table nor addition of a name settles behaviour on either release. E04 measured a different version.

## F08

**The displays diverged while the pane received unlabelled input.** [E14](evidence/E14.json) follows one tmux 3.8a pane through four changes in the attached set under [M08.2](comparisons.md#q081--m082). The pane process continued throughout with `TERM=tmux-256color`. Every grid remained 80×24. Each outer PTY used `xterm-256color` and supplied no discovery replies. tmux reported `hyperlinks` and `usstyle` for A and C only. Both declarations changed together here. [F02 and F03](#f02) vary them independently.

### What each client received

The [grid reader](display/clients.mjs) replays each client’s stream from attachment through each marked frame in xterm.js 6.0.0. Each new row followed an acknowledged erase. All six rows read `PUC[there]END`. The plain and single-underline controls passed, with no inverse video. The table describes the underline on the character `C` separately from the link on `there`. A scoped link means exactly the five cells of `there` carried the intended target.

| Frame | B, defaults | A, both features | C, both features |
| --- | --- | --- | --- |
| ONE | No link, plain `C` | Detached | Detached |
| TWO | No link, plain `C` | Scoped link, curly `C` | Detached |
| THREE | Detached | Scoped link, curly `C` | Detached |
| FOUR | Detached | Scoped link, curly `C` | Scoped link, curly `C` |

A kept the same cell effects with B, alone and with its new peer. Its third frame encoded the URL twice, once for `ther` and again for `e`. Counting URLs would misdescribe the result. On attachment A also received a repaint of ONE before the new TWO stimulus. The distinct frame markers keep that repaint out of the comparison. Activation and visible appearance on desktop terminals remain unobserved.

### Which direction worked?

With A and B sharing the pane, a native `CSI 6 n` returned `CSI 2 ; 8 R` to the pane. Neither outer stream contained that query. The cursor matched the pane position after the second marker. The [tmux passthrough gate](../design-docs/03-paths-and-versions.md) changed the outcome for the same wrapped move to row 7 column 13 followed by a query.

| Stimulus | Outward requests in the marked output | Raw pane before synthetic input |
| --- | --- | --- |
| Native, gate off | None | Row 2 column 8 |
| Wrapped, gate off | None | Silent |
| Wrapped, gate on | One each to A and B | Silent |
| Fresh wrapped request after replacement, gate on | One each to A and C | Silent |

Each read lasted at least 150 ms. A separate ordinary input from each client reached the pane before that client’s first scripted reply. Each of the three reply reads contained **`6c 1b 5b 37 3b 31 33 52 72`**, the CPR for row 7 column 13 between `l` and `r`.

1. B sent its reply before leaving. All nine bytes were pending at the pane before detach. The program read them after verifying A alone and repainting THREE.
2. A remained attached. It released its answer to the earlier request only after A and C had both received FOUR.
3. C answered a fresh request observed on A and C. A supplied no second answer.

The [ordered log reader](read_clients.py) checks which PTY sent the bytes. The pane received no client identifier in those bytes. Here the surrounding requests and reads differ. [F06](#f06) supplies the stricter comparison with matching request histories. These are scripted senders, so the results establish the observed routes and queue lifetime, leaving actual client response choices unmeasured.

### What changed after review?

The earlier [E13](evidence/E13.json) under [M08.1](comparisons.md#q081--m081) has the same cell and input observations. It switched passthrough between TWO and THREE and omitted a fresh terminfo digest. It also recorded a nonzero session lookup as proof of removal. That check cannot distinguish an absent session from a command error. Treat E13 as historical and use E14 for the comparison.

E14 kept passthrough on for all four display stimuli, changing it only for the native and blocked probes. Its outer terminfo digest matches E04. The reader now checks the blank first row and the new second-row marker after every erase, then verifies the new marker again with the styled row. A [synthetic stale row](display/clients.test.mjs) passed the earlier suffix check and fails this one. All three clients exited cleanly. Each left a local flag difference of `0x20000000` (PENDIN). The fixture restored the exact starting settings after exit. The pane restored its own settings and the controller observed the private server process disappear.

**Implication for a host.** A resize-only cache would miss the difference between TWO and FOUR. Reconsider each display on membership change and account separately for input already queued and input still possible on a surviving route. The pane’s input stream continued across replacement even though the displays changed. Recheck [query handling](../design-docs/04-queries.md) and [session lifetimes](../design-docs/07-architecture.md) if those conditions change.

## F09

**Cursor advance depends on the sample.** In E07 with Unicode provider 6 the five strings began at column zero on different rows. Subtracting the initial buffer column from the final one gives 1 for e plus U+0301, 2 for 中, 2 for 👩‍💻, 2 for 🇺🇸 and 1 for ❤️. This repeats the exploratory observation under M05.1. Q09.1 still needs an independent renderer, edge wrapping and logical copy order.

## F19

**The caller determines what a detector answer changes.** Under M19.1 the [source record E10](evidence/E10.json) pins 34 implementation, manifest and test files from 21 repositories for the [19 caller cases](../design-docs/01-current-practice.md#the-call-sites), including supporting code in viuer and prompt_toolkit. This revisits the links on 13 December. It cannot recover the exact state of a moving branch at the earlier review.

| Caller behaviour | Evidence in the pinned call sites | What needs a separate check |
| --- | --- | --- |
| Change the presentation | Chalk converts colours by level. terminal-link substitutes a readable destination. Ora checks motion and glyphs separately. ripgrep also adjusts headings. | Capture the actual output, including machine formats and redirected streams. |
| Override or defer | GitHub CLI skips theme discovery under a pager. pip disables CI interactivity. IPython can leave depth unspecified. HTTPie applies a curses lookup to a default. | Distinguish a missing answer from a deliberate override and a failed lookup. |
| Keep or revise a result | Bubble Tea can upgrade a profile. Lip Gloss v1 caches the theme per renderer. Helix records a keyboard probe as a boolean. | Vary the client or deliver a late answer after the first frame. |
| Control an input lifecycle | tview and k9s enable modes. fzf tracks paste state in its light renderer. Textual owns driver setup and restoration. | Check the linked backend and the actual events before and after suspension. |
| Interpret a measurement | Ratatui separates cells from pixels. viu selects image paths. htop selects a theme. Codex CLI combines stream and host observations for a diagnostic. | Verify geometry, rendered output and the explanation on the destination. |

This is source evidence for Q19.1. Installed versions, user settings, real outputs and reports of defects need their own observations. The [question register](questions.md#why-these-questions) connects these cases to those checks.

## F20

**A clean JSON writer and an intact link at the formatter's input both failed to predict what reached the recipient.** [E15](evidence/E15.json) answers [Q20.1](questions.md#q201) under [M20.1](comparisons.md#q201--m201). The eleven CLI cases ran npm 11.21.3 on Node v26.15.0. The two projects differ by one deliberately missing dependency. The fixture supplied an iTerm environment hint. There was no iTerm display.

| Actual command path | Clean project | Missing dependency |
| --- | --- | --- |
| `npm ls --json`, separate pipes | Valid report, exit 0 | Valid 459-byte report with `missing: true` and `ELSPROBLEMS`, separate 158-byte diagnosis, exit 1 |
| Same command, stdout and stderr sharing one pipe | Valid report, exit 0 | JSON parse failed, exit 1. The same report sat between diagnostic lines in 617 bytes. Neither stream needed colour to break this. |
| Separate PTYs, `--color=always` | Unmeasured | JSON had no decoded escapes. Human stdout had eight SGR sequences. Both stderr streams had fourteen. |

With JSON on a pipe and stderr on a PTY, automatic colour, `NO_COLOR=0` and `FORCE_COLOR=0` each yielded fourteen SGR sequences on stderr. Both `--no-color` and `NO_COLOR=1` yielded zero. All five reports parsed. [F04](#f04) measured the detectors separately. Recheck an application's explicit settings and output before using their values as a compatibility target.

The other seven cases exercised a [small integration](npm-display.mjs) with the installed Display and proc-log. The direct stderr control preserved an OSC 8 link. All five `log.error` variants replaced each ESC with printable `^[`. The plain label and URL survived. In the `FORCE_COLOR=0` integration the stderr enable flag was true and the Chalk level was `NaN`. This measures that adapter, without attributing the CLI behaviour to a single dependency. The stock CLI did not generate our link. Activation was unobserved.

## F21

**fzf returned the right record while the next reader lost paste framing.** [E16](evidence/E16.json) answers [Q21.1](questions.md#q211) under [M21.1](comparisons.md#q211--m211). fzf 0.75.0 (Homebrew) ran with `--sync --height=10 --print-query`, piped candidates and results, and a separate foreground terminal. xterm.js 6.0.0 in headless Chrome 159.0.8154.59 encoded the paste and generated the replies.

| Entry and delivery | Enter | Ctrl-C | Next paste after either action |
| --- | --- | --- | --- |
| Reset, report forwarded | `brav\nbravo\n`, 0 | Empty, 130 | Plain `next` |
| Set, report forwarded | Same | Same | `ESC [ 200 ~`, then `next`, then `ESC [ 201 ~` |
| Set, report withheld | Same | Same | Plain `next` |

The controller typed `b`, pasted `ra` and typed `v`. Omitting the paste selected `bvolt` with query `bv`. Withholding only the generated 2004 set report preserved all three cursor replies. fzf requested reset in those two cases. The successor received exactly what the engine encoded without an intervening flush. Silence was induced. We measured neither its frequency nor a particular shell editor.

In six of seven cases the controller observed exit before parsing the last 2004 command. This orders observations, leaving the application's write time unknown. All seven local flag sets differed by `0x20000000` (Darwin PENDIN) before fixture cleanup. That difference also occurred with normal framing. The fixture restored the original settings after the successor read.

## F22

**Moving the same Crossterm call inside a synchronised update delayed the frame write by about two seconds and left replies for the next reader.** [E17](evidence/E17.json) answers [Q22.1](questions.md#q221) under [M22.1](comparisons.md#q221--m221). Each WezTerm GUI ran one private 80×24 foreground PTY with Kitty keyboard support enabled. Each row is a single observation of [Crossterm 0.29.0](keyboard/Cargo.lock) in the [minimal caller](keyboard/src/main.rs).

| WezTerm build | Call relative to open | API result and time blocked | Frame written since start | Next 300 ms on the same PTY |
| --- | --- | --- | --- | --- |
| 20240203-110809-5046fc22 | Before | Supported, 4.420 ms | 4.433 ms | Silent |
| Same | Inside | Read duration error, 2001.198 ms | 2001.243 ms | Flags 0 and primary device attributes |
| 20261121-002403-ee6f3044 | Before | Supported, 3.977 ms | 3.986 ms | Silent |
| Same | Inside | Read duration error, 2001.178 ms | 2001.223 ms | Flags 0 and primary device attributes |

In separate raw exchanges, the controller issued close independently after at least 300 ms and kept reading for at least 250 ms. With mode 2026 reset, both hosts answered the keyboard and cursor queries within 5 ms. With open requested first, both answers were first read after close, including the expected cursor at row 7, column 13. Even the mode inquiry returned **reset after close**. It could not independently confirm the intervening set state. [F06](#f06) observed a cursor response during a confirmed open update in xterm.js. Both observations stand.

The raw exchanges do not trace the library's internal reads. We checked for pending input between cases on a reused PTY. This cannot exclude an arbitrarily late earlier reply. The caller returned an error, distinct from an unsupported result. It closed the frame after the call. The successor read without flushing. Host exits and settings checks succeeded. Both E17 launches reported a path-length warning for an optional GUI socket. The direct PTY commands ran without that socket. These builds and the small caller differ from the [reported incident](https://github.com/wezterm/wezterm/issues/7918). Paint timing, incidence in applications and remote latency remain unmeasured.

## F23

**Ink asked before its first synchronised frame. Prompt and delayed delivery gave the hook the same key and the terminal different modes.** The [E17](evidence/E17.json) outcome prompted [Q23.1](questions.md#q231). [E18](evidence/E18.json) uses [M23.2](comparisons.md#q231--m232) with the same November WezTerm executable and configuration, a relay, and a [small app](ink/app.mjs) on Ink 8.0.0 and React 19.3.1.

| Setting | Observed query to release | Of which relay hold | Push / pop | Host flags at entry, active, after exit |
| --- | --- | --- | --- | --- |
| Disabled | No request | — | 0 / 0 | 0 → 0 → 0 |
| Auto, native response forwarded | 3.666 ms | 0.021 ms | 1 / 1 | 0 → 1 → 0 |
| Auto, same response held | 331.241 ms | 326.645 ms | 0 / 0 | 0 → 0 → 0 |

These intervals start at the relay's observations. Ink's own timer starts within the framework. The long delay was deliberate and exceeded its 200 ms timer. The relay released the reply while the app was running, before sending the test key. Each public hook reported one ordinary `x`. The key was injected, so this cannot establish physical key encoding or handling of arbitrary modified keys.

Each PTY output contained two show-cursor commands and each piped stderr contained one (`1b5b3f323568`). The installed [restore-cursor 4.0.0](https://github.com/sindresorhus/restore-cursor/blob/v4.0.0/index.js) registers an exit write to stderr. The capture identifies the sink without tracing the individual writer. The prompt case also carried printable `^[[?0u` between delivery and the first frame. That unexpected observation led to a new comparison.

## F24

**The printable reply followed the PTY's echo setting even when keyboard negotiation succeeded.** [E19](evidence/E19.json) answers [Q24.1](questions.md#q241) under [M24.1](comparisons.md#q241--m241), using [E18](evidence/E18.json) as the application and host control.

| Local flags at entry and immediately around reply delivery | Observed query to release | Printable copies before frame | Independent outcomes |
| --- | --- | --- | --- |
| `0x5cb`, ECHO on | 4.694 ms | One, hex `5e5b5b3f3075` | Flags 0 → 1 → 0, one plain `x` |
| `0x5c3`, ECHO off | 4.089 ms | Zero | Same |

Only the ECHO bit differed in the three local flag samples. Before fixture cleanup the local flags differed from the fresh PTY by zero in the first case and by the ECHO bit in the second. We recorded deltas against that original PTY, without retaining the pre-setup flags. Fixture restoration succeeded in both. Both piped stderr streams still received the cursor command. This supports a line discipline explanation on the tested path. Samples cannot exclude a transition between reads. The relay forwarded the printable bytes to the native terminal. There was no independent observation of visible text.

## F25

**zsh repaired the paste state before the next edit.** [F21](#f21) establishes a change at a raw successor. [Q25.1](questions.md#q251) asks what a returning editor does with that change. [E20](evidence/E20.json) follows [M25.1](comparisons.md#q251--m251) using the complete recorded fzf output from [E16](evidence/E16.json), the same browser engine and an installed zsh 5.9 running its ZLE editor via `vared` with Emacs bindings.

| Paste state after replay | Forward ZLE's enable | Withhold only ZLE's enable |
| --- | --- | --- |
| Bracketed after normal fzf delivery | Literal A, Ctrl-A, B | Literal A, Ctrl-A, B |
| Plain after the fzf report was withheld | Literal A, Ctrl-A, B | `BA` |

Each cell held after both acceptance and cancellation. Prior encoding matched the raw successor in every case. ZLE requested bracketed paste on all eight starts. With both interventions, the engine sent plain bytes and Ctrl-A moved the cursor before B. The result pipe carried hex `4241` instead of `410142`. The editor requested reset on every exit and the engine encoded the subsequent paste as plain. Fixture restoration succeeded.

This is a real editor with reconstructed display history on a fresh PTY. We did not run a user's shell configuration or a complete widget on a shared kernel session. The second intervention is a control. The normally delivered ZLE startup handled all four histories correctly. Test how the next application establishes its own state before claiming an inherited failure affects its user.

The [field study](../design-docs/10-field-study.md) maps these six findings to changes in the process, caller contract and adoption tests.

## Failed attempts and corrections

The following are method failures. No values from them entered the measured records.

| Attempt | Failed check | Disposition |
| --- | --- | --- |
| Alternate OSC 11 recorder | Early cleanup mismatch, then no ordering guarantee between readback and query | Require exact restoration and a signal after readback. Only E03 uses the corrected procedure. |
| Screen client capture | The frame arrived but the client did not exit while the receiver waited | Move acknowledgement outside the input stream and drain teardown output. Exclude teardown from E04. |
| Detector pilot | Baseline hints leaked into bare rows | Remove baseline hints in those cases. Validate each environment and descriptor in replay. |
| Browser fixture | Label CSS also affected terminal spans, leaving only two characters visible | Scope CSS to the row caption. Inspect all 13 visible cells in E08 before using the click log. |
| Q08.1 pilot P08a, 13 December 2026 | On macOS the controlling slave was revoked at B’s detach. The settings check failed and cleanup stalled. No usable capture survived. | Interrupted the isolated recorder and confirmed its private server was gone. Run each client in a fresh session without claiming a controlling terminal. |
| Q08.1 [pilot P08b](failed/P08b.json), same host and day | Observed a block while restoring B with a draining ioctl after client exit. Interrupted the recorder. Its last event is the pending count. Cleanup is unverified in the record. | Exclude the entire run. Discard only the exited client’s teardown buffers before immediate restoration. The live pane is never flushed during handoff. |
| Q21.1 [pilot P21a](failed/P21a.json) | The foreground session ended before the fixture checked restoration. macOS revoked its slave. | Exclude the run. Keep the owner through the final check and verify the highlighted match before accepting. |
| Q23.1 [pilot P23a](failed/P23a.json) | The first recorder treated any stderr as failure and lost those bytes, even with a successful exit. | Exclude the run. Register M23.2 and observe stderr through exit. E18 established what the new run wrote. |

**Correction exercise, synthetic only.** The [background tests](test_replay.py) change copies in memory. Attaching a client invalidates the control, so withdraw any detached claim based on that copy. An answering control is a valid contrary observation. It defeats the claim that only the configured case answers. A fixed reply for both colours preserves the first contrast while defeating the tracking interpretation. Keep F01 and its inputs available. In a real disagreement publish the narrower successor, link both records and mark the old claim disputed or superseded. Recheck theme defaults, cached samples and any catalogue rule that assumed the original attribution. The [report tests](test_report.py) rehearse that change without changing a library API.

## F42

[E37b](evidence/E37b.json) compares four fresh writer processes using one 0.4.0 archive under Node 26.15.0. In [M04.2](comparisons.md#q041--m042) the same Alacritty 0.11.0 parser hint led to four PTY outputs with the exact framed label and four pipe outputs without escapes. All eight retained the visible URL. The stderr-only PTY retained framing when stdout was piped. The reverse also held. No additional bytes arrived. The fixture supplied the identity. It measures the library and renderer, independently of whether an actual terminal sets those variables or activates the link. The [0.6.0 replication](evidence/E37c.json) retained all eight outcomes. See [the decision and cost comparison](implementation/A4.md).

## F43

[The installed renderer](implementation/pipe.mjs) sent the same document through a real pipe in four fresh processes. [E38](evidence/E38.json) retained complete bytes and decisions under [M04.3](comparisons.md#q041--m043). Automatic human and forced machine output were plain. Explicit human force selected RGB. The declared pager selected indexed colour and less 668 with redirected output preserved all of those bytes. This check says nothing about interactive display or colour accuracy. The [0.6.0 replication](evidence/E38b.json) used the same installed archive as E37c and preserved all four payloads. See [A5](implementation/A5.md) for the caller contrasts.

## F44

The [second parser replay](evidence/E39.json) reproduced [F02](#f02) and [F03](#f03) on all six E04 rows. With kitty 0.51.1 defaults, only the direct and two hyperlink-enabled paths linked exactly the five label cells. Only the direct and two usstyle-enabled paths kept the curly underline. Screen 4.00.03 produced a single underline and inverse. Ordinary text and the reset survived everywhere. This is a second interpretation of the same captured bytes. E08 alone measured activation in its browser. The uninitialized parser had no direct URI and failed the positive control. See [B1](implementation/B1.md) for reproduction.

## F45

In [M06.2](comparisons.md#q061--m062), the input owner retained both unresolved reply shapes after a renderer timed out and closed. [E40](evidence/E40.json) shows that declining both requests still left the keyboard and device replies ahead of NEXT in the new renderer’s line. Disabling echo hid the master output and preserved the contaminated input. The control without replies delivered only NEXT and LF. A host needs evidence of input ordering even when the display looks clean. This measures scripted post-handoff delivery on Darwin PTYs. It cannot predict when a specific terminal will send either reply. See [B5](implementation/B5.md) for the invalid pilot and reproduction.

## F46

[E41](evidence/E41.json) records the [M03.1](comparisons.md#q021-and-q031--m031) application frame, grid, cropped pixels and browser callbacks. The grid distinguished single, double and curly underlines. Single and double each changed just two contiguous scanlines in the sampled interiors at this font and grid. Curly changed three. All five label cells activated the intended target after crossing another row. The [first pilot](failed/E41-pointer.json) retained the previous target across a clear and replacement despite blank pixels and cells. It failed the negative click control, consistent with [M13.5b](foundations/browser/study.md). Neither cell metadata nor a freshly painted label establishes the current activation target.

## F47

On ten [foreground PTYs](evidence/E42.json) under [M14.2](comparisons.md#q141--m142), the kernel flags matched at picker entry and return. The next xterm.js paste kept its initial framing after acceptance, cancellation, SIGINT and a failed application write, at both starting modes. Two failed restoration writes left the next paste bracketed despite an initially reset mode. One still returned the selected record. The other reported a failed application write independently. Compare [the returning editor](foundations/widget/study.md) for what an actual shell accepted. [B6](implementation/B6.md) distinguishes these observations.

## F48

In [M06.3](comparisons.md#q061--m063), an installed CLI and an interactive renderer both selected a visible URL. Explicit link intent added five linked cells even on the pipe to a browser terminal. Only the paired PTY received the cursor request. [E43](evidence/E43.json) shows one input listener during the exchange, keys a then b, and zero listeners after transfer. The reply produced by the browser after row three reached the session promptly or, when held past 250 ms, reached the successor in front of NEXT. The key hook was identical. In the [first pilot](failed/E43-startup.json) settings matched at handoff but changed again on process exit. Launching normally and entering raw mode after runtime startup kept the configured settings through exit. Raw launch reproduced the change for all three terminal descriptor contrasts and spared the all-pipe control. [B7](implementation/B7.md) scopes this observation to Node 26 on Darwin.

## F49

[The installed writer](implementation/audience.mjs) ran on real PTYs with [four audiences](evidence/E44.json) under [M08.3](comparisons.md#q081--m083). An independent parser found all five label cells linked directly and with one hyperlink-enabled tmux client. Screen delivered text. With two tmux clients the common choice was a visible plain destination on both displays. A separate reference link survived for A alone. The per-client explanations retained that difference. This confirms the output choice given the measured membership and declared paths. The pane did not discover the clients. These are grid observations, without click evidence. See [B7](implementation/B7.md).

## F50

The same signed Warp binary as the [failed E22 launch](foundations/macos/failed/not-frontmost.json) produced an identified foreground child on a [dedicated guest](implementation/warp/README.md). [E45](evidence/E45.json) reproduced the cursor responses of the four earlier hosts directly and through tmux, showed a 144 × 29 pixel marker on each path and restored terminal state. Mode 2004 drew no direct answer in either read. The private pane reported reset both times. Both paths reported 2026 reset. The client frame carried the target. This leaves activation unmeasured. The guest OS and launch changed together.

## F51

[The composited comparison](implementation/B7.1.md) paired all 20 initial launches with a real child. Title matching would miss Konsole and the Alacritty pane. Requesting cell units brought back the kitty patches in the client. The [absolute crop](evidence/E46e.json) recovered both first-row colours where an offset desktop sample had missed them. In [E46d](evidence/E46d.json) the same direct kitty and Ptyxis children with silent startup controls returned 3,7 after a key and resize. Use the specific operation and observation interval. None of these results verifies a link handler.

## F52

[VS Code 1.150.0 on macOS](implementation/B7.2.md) paired the same foreground process and a visible marker through a sidebar resize in three private profiles. The OSC 8 label had a pointer indication between two plain neighbours. Its handler was unobserved. On a separate plain label the extension logged its original callback after replacing the provider without moving the pointer in [E47a](evidence/E47a.json). Reversing the order in [E47b](evidence/E47b.json) and restoring it in [E47c](evidence/E47c.json) gave the old provider each time. The first return produced no callback. Both new providers received a later centre click after visiting both brackets. The absent local callback after disposal does not describe browser navigation or the hosted services.

## F53

In [E48b](evidence/E48b.json) the [Windows and WSL pairs](implementation/B7.3.md) followed real host-window changes. At both sizes on Windows Terminal, ConEmu, WezTerm and VS Code the writer, foreground child and returned cell counts agreed. Pixel estimates rounded to those grids. The same editor window size yielded 114 columns locally and 81 remotely. Its device attributes also differed. The separate new console mapped a zero-size OpenConsole window while a direct conhost child existed. No qualifying visible window was found for that case. A process association alone cannot supply display geometry. The [first run](failed/E48a.json) failed final scratch cleanup and remains excluded.

## F54

In [E49c](evidence/E49c.json), changing the private terminfo database under [M07.2](implementation/C1.1.md) changed what the writer could look up for the same TERM. The installed entry reported 256 colours, automatic margins and a cursor template. Both PTY masters received the same framed label. Together with the [container pair](foundations/transport/study.md), this supports separating local lookup from direct delivery. Neither PTY establishes rendering or activation.

## F55

In [E50](evidence/E50.json), direct kitty returned TN and Smulx and refused the invented name. The [same writer through tmux](implementation/C2.md#c21--m052) saw no answer in any 350 ms window. Both paths showed 210 red pixels across the five styled cells and zero in the plain and reset regions. An unanswered name therefore cannot rule out the observed mark. Neither the name nor the red count certifies the precise underline shape. See [the independent reader](implementation/named_read.py).

## F56

In [E51](evidence/E51.json), the [origin-mode comparison](implementation/C2.md#c24--m163) gave two reports for a move two rows into a region starting at row 4. Kitty reported row 2, tmux reported row 5. After printing in the last column of row 5, kitty reported 6,1 and tmux 5,81 on an 80-column grid. At the bottom margin they reported 8,80 and 8,81 respectively. The following printable character yielded 6,2 or 8,2 on both paths. Preserve the report even when it exceeds the width. These observations include an intervening query. They do not establish the outcome without one.

## F57

In [E52](evidence/E52.json) a 200 ms budget admitted all ten responses delayed by 180 ms. All ten responses delayed by 220 ms reached the next reader after timeout. The [installed trial](implementation/latency.md) used an artificial host. The [real PTY, frame and application comparisons](implementation/C2.md) show why this deadline is a configurable wait limit. It cannot establish terminal support, guarantee paint or drain a stream. Keep a useful first write independent of probing.

## F58

[E54](evidence/E54.json) retained both RGB swatches in xterm.js 6.0.0. The [explicit cube conversion](implementation/attributes.md) collapsed them into index 67. Both parsers kept the following letters clean. Resetting the red underline colour left the curly line in place but the getter returned RGB white, unlike the untreated line. Test stored attributes, their resets and appearance separately.

## F59

In [E55](evidence/E55.json) a controlled interruption left a preview in entry 67. Popping the saved colours recovered the custom value directly in kitty 0.51.1 but left the preview through tmux 3.8a. We cannot locate the failed half of the pair. Reset returned the default on both routes. [Writing the known original](implementation/C4.md) recovered it on both. An application needs a demonstrated rollback for its actual route.

## F60

In [E56a](evidence/E56a.json) the flag starting at column 80 yielded column 5 of row 6 directly and 81 of row 5 in the pane. Even the next printable landed in different columns. Away from that edge, the emoji heart advanced two cells on both paths and one in [E56b](evidence/E56b.json). Retain [the provider, grid and starting position](implementation/width.md).

## F61

[E57](evidence/E57.json) preserved the exact wrapped logical string in both xterm.js selections and both isolated copy events. Two characters absent from the primary font produced identical nonempty patches. Inserting a non-joiner changed the Arabic raster. [These comparisons](implementation/C4.md) leave glyph identity, shaping correctness, visual order and the system clipboard unverified.

## F62

In [E58b](evidence/E58b.json) the resized widget reported 80 × 21 before the writer moved from 64 × 16. The controlling PTY remained 37 × 11. The last occupied column was 80, the cursor reported 81, and multiplying 10 reported pixels per cell by 80 overstated the reported width of 768. [Keep the observers separate](implementation/geometry.md).

## F63

[E59](evidence/E59.json) returned to the main marker, original history, visible cursor and original position after normal and interrupted drawing. Omitting the exit left ALT on the active buffer even after showing the cursor. The [cell and native comparisons](implementation/C3.md) support checking both operations and the starting state before changing screens.

## F64

In [E60](evidence/E60.json), both kitty and a tmux pane returned 2026 reset before a frame and set during it. In each open screenshot the five-cell region was still uniform. In each subsequent closed screenshot 985 pixels differed from the dominant background. Compare [F22](#f22), where waiting inside a different host's update delayed progress. [Close independently](implementation/C3.md), and distinguish the observed reply from display timing.

## F67

In [E63](evidence/E63.json) the browser widget emitted focus-out as soon as reporting was enabled. Withholding both initial reports and leaving the original settings in place preserved all successor pastes. Filtering the focus events left the measured paste untouched. A reply-shaped substring in plain paste lacks the framing that protects it in bracketed paste. [Interpret it only with the input owner's context](implementation/C3.md).

## F71

[E67](evidence/E67.json) showed one progress bar with zero alerts. The same ten commands added ten alerts with an intercepting OSC 9 handler, even with the progress add-on installed. [Check the actual handler](implementation/C6.md) before sending clear.

## F72

[E68](evidence/E68.json) kept one identified synthetic notice through an update. Activation could be lost while dismissal worked, or dismissal could fail after one delivered activation. A broadcast duplicated the presentation. [The in-page fixture](implementation/C6.md) cannot test native OS permission.

## F73

[E69](evidence/E69.json) restored a title stack while leaving tab colour, badge and status changed. In [E69b](evidence/E69b.json) the pane title changed independently of the window name. [Recovery](implementation/C6.md) needs evidence for each surface.

## F74

[E70](evidence/E70.json) changed cursor shape and colour independently of pointer style. Reset lost the custom colour. [Measured cell pixels and CSS state](implementation/C6.md) cannot establish native pointer painting.

## F75

[E71](evidence/E71.json) recovered status 7 in both integrated widget protocols. Missing status stayed unknown. A duplicate added a navigation stop and a nested consumer removed the outer marks. Compare [Zsh placement and pane effects](implementation/lifecycle.md).

## F65

[E61d](evidence/E61d.json) delivered direct Ctrl+C press and release. Filtering the release removed its callback. [E61g](evidence/E61g.json) shows a legacy drop in tmux. [E61j](evidence/E61j.json) restored the Ink slave on both replays but sent cursor cleanup to stderr. [Scope and failed controls](implementation/key-events.md) exclude physical keyboard inferences.

## F66

In [E62d](evidence/E62d.json) tmux converted one SGR stream to legacy bytes. Direct 1016 reported pixels while the pane reported cells. [The reader](implementation/mouse.md) checked gestures, keyboard input, resize and cleanup on 13 paths. [E62f](evidence/E62f.json) retained the next click only on the inherited and omitted-cleanup paths.

## F68

[E64](evidence/E64.json) produced one complete JSON document in every trial. The shared writer retained the error inside the document. [All twelve commands](implementation/C8.md) had no stream access through the first answer. [E77](evidence/E77.json) reproduced the outcomes on the release build.

## F69

[E65](evidence/E65.json) coalesced eligible inquiries and kept the paste intact. The late CPR in [E65b](evidence/E65b.json) reached the next reader. [E65c](evidence/E65c.json) changed the next paste after failed restoration. [E78](evidence/E78.json), [the PTY](evidence/E78b.json) and [the picker](evidence/E78c.json) reproduced the outcomes. See [host responsibilities](implementation/C8.md).

## F70

[E66](evidence/E66.json) replaced one client without applying an old answer. [E66b](evidence/E66b.json) measured real shared and individual paths. [E66c](evidence/E66c.json) activated only the linked labels. [Return attribution](implementation/C8.md) remained ambiguous on the [release server](evidence/E79.json) with the [same-size clients](evidence/E79b.json) and [activation checks](evidence/E79c.json).

## F76

[E72](evidence/E72.json) returned the same DA1 feature on displayed and dropped images. [Disabling scrolling](implementation/C5.md) changed placement and which repaint restored the picture.

## F77

[E73d](evidence/E73d.json) scrolled the same tile and removed it with and without acknowledgement. [Two calibrated observers](implementation/kitty-scroll.md) agreed on the bounds, with different pixel counts.

## F78

[E74](evidence/E74.json) measured a 128-byte relay passing the parts while blocking the single request. [Reassembly](implementation/C5.md) was independently necessary for display on this widget. A separate transfer sink counted one file request.

## F79

[E75](evidence/E75.json) recorded a tmux copy where the application could not write. [Wrapping](implementation/C7.md) could reach a host even with ordinary application copying off. Denial kept the private provider unchanged.

## F80

[E76](evidence/E76.json) collided on empty OSC 52 replies and distinguished explicit errors in an isolated 5522 model. [Cancellation and directional policy](implementation/C7.md) were exercised without desktop clipboard access.

## F81

In [E80](evidence/E80.json) the installed 0.15.0 package kept two of four presentation choices when we removed all three positive support declarations from a reconstruction of [C8's first frame](implementation/C8.md). The exact Alacritty 0.11.0 parser rule still proposed a link with a visible URL. The truecolour hint still proposed RGB. Both underline choices became plain. Adding only single-underline support recovered the simpler line. Adding only underline-colour support recovered the colour choice independently.

With neither build nor colour hint the same writer got plain output for all four. The earlier 0.10.1 build and an absent build led to the same plain URL for different reasons, unsupported and unknown. In the control, the curly decision chose single underline while its explanation listed that observation among the discarded indices. The [nine comparisons](comparisons.md#q271--m271) measure public advice on supplied facts. They cannot establish which facts a real host exposes, a successful click, correct paint or a general detection rate.

## F82

In [E81](evidence/E81.json), negative or contradictory text support made the prose and italic decisions reroute. With the same facts the link advised a plain URL, the empty preview list advised text and progress with an unknown handler advised in-band output. Positive or absent text evidence let prose stay on the original writer. A caller following the different fallbacks can get conflicting instructions for one diagnosis.

With raw support declared but no grant, the standalone check chose cooked input. The mouse plan preserved the unknown mode and called the keyboard fallback available. A grant enabled the raw recommendation. Denial blocked the keyboard alternative. The [seven cases](comparisons.md#q281--m281) do not show a permission bypass. They expose an ambiguity about which keyboard path is available. No terminal bytes were sent.

## F83

In [E82](evidence/E82.json), the [installed CLI](implementation/D1.1.md) kept all six JSON reports intact. One diagnosis reached the separate PTY or redirected less process. The shared pipe and both unidentified layouts sent it to the other PTY. The unidentified split pipe was physically usable but indistinguishable from a shared one at decision time. Without a separate writer the caller declined. This tests the supplied launcher identities and final bytes under [M28.2](comparisons.md#q281--m282). It cannot discover an alias hidden by an incorrect launcher declaration.

## F84

In [E83](evidence/E83.json) an [installed caller](implementation/D1.2.md) with piped stdin read a line on its controlling terminal, took one key under a grant or inherited mode, and left the pipe intact in all eight cases. Denial, absence, polling and a two-byte read threshold produced no callback. The next reader received the whole NEXT line even when the first key callback threw. [M28.3](comparisons.md#q281--m283) covers a foreground macOS PTY, one ordinary key and a host that applies and restores its own changes.

## F85

The installed 0.18.0 caller in [E84](evidence/E84.json) retained the single-line declaration that [E80](evidence/E80.json) discarded. Withdrawing it changed curly's fallback from single underline to plain while curly support stayed unknown. Withdrawing the [E81](evidence/E81.json) text claim rerouted the plain URL and stopped in-band progress and preview. With raw permission denied, withdrawing the added line support changed cooked input to unavailable. A separately constructed picker agreed.

All three reports retained the original advice and rejected an unrelated claim, a stale generation and a past effect. Direct curly and raw success excluded the skipped alternatives. [M28.4](comparisons.md#q281--m284) tests attribution and caller decisions on supplied declarations. The [installed comparison](implementation/D1.3.md) makes no claim about displayed pixels or key delivery.

## F86

[The attributed identity comparison](implementation/D2.1.md) matched both signed executable observations to their Alacritty parser points and both direct XTVERSION frames to VTE 0.76.0 and 0.84.0. The enabled VTE widgets retained the URL and the disabled pair retained none. The [installed repeat](evidence/E85f.json) kept the URL visible in every case. The same VTE reply identified a parser beyond an unknown hop without justifying link delivery. A changed URI on an otherwise valid policy comparison challenges the inference. A failed setting readback withdraws that comparison.

## F87

[Two four-way tmux runs](implementation/D2.2.md) kept the URI on exactly the intended label cells with effective hyperlinks for native output or an open passthrough gate for wrapped output. Blocking the envelope removed its label too. Only the native path rewrote the ID. [E87c](evidence/E87c.json) reproduced the four route choices and the narrower claims from the older build pairs. These observations support one visible client's initial presentation. They establish neither later repaint survival nor activation.

## F88

[The rule replay](implementation/D2.3.md) recovered 28 exact claims from the registered comparisons. Four substitutions with matching method labels failed. A changed destination with intact controls challenged delivery. A broken adjacent control invalidated the comparison. Withdrawing only the newer Alacritty parser or the sole tmux wrapper left a plain URL. Withdrawing one native rule preserved wrapping and an adjacent native case. All three trials kept the earlier interpretation inspectable in [E89](evidence/E89.json). [E90](evidence/E90.json) records the bindings and separate interventions.

## F89

[The installed colour comparison](implementation/D3.1.md) moved a matching extended Tc description from indexed to RGB while the count-only peer stayed indexed. The two raw PTYs exchanged their encoding choices when only the supplied host readings swapped. Node's effective depth followed force flags. Only preference-free readings contributed to the inferred depth. [E91b](evidence/E91b.json) retained the changed-recipient and malformed-channel controls omitted in [E91](evidence/E91.json). The [release repeat](evidence/E91e.json) agreed on all 36 decisions. A different intact SGR challenges the result. A missing frame or reset invalidates the comparison.

## F90

[The installed diagnostic](implementation/D3.2.md) distinguished preserving less 668 from its quoted-control configuration. With the launch facts the CLI removed pager, formatter and cube selection branches. Its two RGB foregrounds survived the first path. Stripping and quoting called for plain text. Only the cube path chose indexed, producing 67 twice. The shared machine pipe got JSON alone even under force. [E92](evidence/E92.json) failed at collection. [E92b](evidence/E92b.json) exposed a changed terminal state on return. [E92c](evidence/E92c.json) checks the pending count, terminal restoration, bytes and stored cells independently. The replay distinguishes a changed swatch from a broken control. The [release repeat](evidence/E92d.json) confirmed all 21 decisions and four controls. No physical display or general less configuration is inferred.

## F91

In [the initial replay](evidence/E93.json) and [the release comparison](evidence/E93f.json), the [installed CLI](implementation/D4.1.md) selected plain, RGB and plain as the ConEmu output mask changed from 3 to 7 and back. The prior release chose RGB throughout. A failed lookup left processing unknown on a ConPTY standard handle while explicit pipe evidence indicated redirection. The separate console device had its own answer. The receiver verified emitted bytes under supplied Windows facts.

## F92

In [the installed comparison](implementation/D4.2.md), the same pipe carried plain text without a destination and a working link with an explicit widget. Removing controls at the formatter preserved the readable URL. Registration alone cannot establish click delivery. E25 replay separates the WSL writer from unrelated TTY descriptors.

## F93

In [the installed command](implementation/D4.3.md), raw npm Display quoted OSC 8 but preserved the indexed foreground. Using the formatter facts kept its diagnosis readable. A direct writer retained the URL on the intended cells through less 668 -FRX. The complete JSON stream survived even the shared sink.

## F94

[The foreground comparison](implementation/D4.4.md) paired Windows Terminal on native Windows and WSL2 with kitty on Ubuntu and macOS. Eight observed grids agreed with the marker spacing before and after resize. With the measured writer facts the installed caller sent the fixed VT marker eight times. All 16 changed or withheld trials sent only READY in replay. The marker tests transport. It cannot establish the appropriate colour depth. The [failed Mac restoration](failed/E97.json) and an unmatched console window supply no negative capability evidence.

## F95

[D5.1](implementation/D5.1.md) observed single everywhere. tmux 3.8a with usstyle off dropped double and curly. Screen reduced double to single and left inverse on through the text after the curly reset. Choosing single on both paths gave clean neighbouring cells and matched the direct control crop. This Chrome build stored distinct single and double attributes despite indistinguishable sampled glyph interiors.

## F96

[D5.2](implementation/D5.2.md) separates a hidden line, latent red, a stored white reset and restored foreground inheritance. On the measured xterm.js 6.0.0 path only direct red survived. The styled tmux client rewrote the RGB list. Screen cleared the line and foreground. The installed renderer used a full reset only where it owned the tinted row.

## F97

[D5.3](implementation/D5.3.md) records a linked single and curly sharing dashed style on xterm.js 6.0.0, while Screen remapped index 226 and inverted the curly label. The installed renderer selected the simpler line and a supported foreground. Withdrawing only tint kept the destination and line. The address stayed visible on all paths.

## F98

[D5.4](implementation/D5.4.md) observed one old URI on the last letter after replacing a plain-text provider registration in place. Moving recovered the current target. All native OSC 8 comparisons reached their current handler. The installed consumer distinguished a past receipt, an incomplete click, an actual wrong callback and a complete current sweep without carrying a conclusion to another span.

## F99

[D5.5](implementation/D5.5.md) · On xterm.js 6 in Chrome and VS Code 1.150.0 the OSC destination won all 80 overlapping letter clicks. On an extension-only label all 20 stationary letter clicks in the final comparison reached the registration that the caller had just disposed. Both provider orders exhibited this. VS Code workbench propagation time was unobserved. Moving off the row and returning or opening a fresh widget reached the new one. The installed assessment rejected every stale hit. A successful dispatch requires its own evidence even where a provider offers the correct range.

## F100

[D6.1](implementation/D6.1.md) · Detached tmux 3.8a answered each configured selector independently without an attached display. The installed session preserves precision and attributes only known responders. Silence leaves the missing channel unknown.

## F101

[D6.2](implementation/D6.2.md) · The installed renderer selected dark, light and dark against the E36 references without changing the original snapshot. A scoped invalidation preserved the other surface. A transparent background remained unresolved.

## F102

[D6.3](implementation/D6.3.md) · On kitty 0.51.1 directly and through tmux 3.8a, writing the saved custom entry over a distinct preview recovered it at the child. Only the direct stack did so. E55 reset lost the custom entry on both paths. Installed lookup alone granted no write. The effective recipient and continued applicability of the calibration remain host facts.

## F103

[D6.4](implementation/D6.4.md) · The installed host preserved a newer parent title and reported the retained stack frame. Equal RGB under different ownership required opposite cleanup. A confirmed save survived an interrupted or refused set. Failed or uncertain restoration remained visible. The simulations use host events. See E69 for the earlier destructive pop.

## F104

[D6.5](implementation/D6.5.md) · E117 and E117b failed calibration or startup. E117c measured 104 frames directly and via tmux on kitty 0.51.1. A reported parent choice survived in 16 cases, including an identical preview colour. Both withheld events led to destructive recovery. E118 reproduced the commands and four refused recoveries. The host must identify ownership. These rasters cannot establish desktop compositing.

## F105

[CLI startup](implementation/simple.md) · The installed no-argument call agreed with both independent colour reads in direct kitty 0.51.1. On controlled PTYs, Node 20 and 26 delivered interleaved keys to the next reader and sent no queries on pipes or an occupied input. A deliberately late answer still reached the next reader. E119 lost a private reference and E120–121 did not hold every child open. E122–127 verified the settings before exit, including the reviewed package.

## F106

[D7.1](implementation/D7.1.md) · E128 distinguished two macOS PTYs from a pipe without writing to either. In a replay, only the widget followed all three E58b markers. A backend alone could not determine the display grid. E51 separately measures the next printable after a pending wrap.

## F107

[D7.2](implementation/D7.2.md) · After excluding the mixed replies in E130, the models calibrated on E130b matched ten held-out interior advances in the size-controlled E132 comparison (installed E131 and E133). Interposing a cursor report left the final coordinate unchanged in these comparisons. At the edge the cursor after 🇫🇷 and Y differed between the direct and pane paths.

## F108

[D7.3](implementation/D7.3.md) · Both installed paths accepted the new grid once and refused the older pending measurement. The widget preserved selection and logical copy even when deliberately replaying a row that overflowed. Check clipping separately.

## F109

[D7.4](implementation/D7.4.md) · At a fixed 16 × 9 grid, three one-cell symbols had different nominal coverage. The visual order of a Hebrew sample changed relative to the browser reference, while both configurations preserved wrapped logical copy. The Arabic ink matched a joined reference in one configuration and neither control in the other.

## F110

[D14.1](implementation/D14.1.md) · After a forced interruption the editor restored history, cursor position and both initial visibility states. The omitted exit control left the wrong buffer active.

## F111

[D14.1a](implementation/D14.1a.md) · Indexing within a region preserved the visible frame but appended a row to tmux history. Deleting at the upper boundary avoided that side effect on both measured paths.

## F112

[D14.1b](implementation/D14.1b.md) · On all four paths intensity reset cleared both flags. The installed emitter reapplied the outer mark. Screen converted italic to inverse and both multiplexers lost overline.

## F113

[D14.2](implementation/D14.2.md) · An installed diagnostic preserved adjacent rows, the report and the next shell prompt. It skipped an acquired frame on resize and appended when it lost a reset. The next theme followed a changed background without gating the first frame.

## F114

[D14.3](implementation/D14.3.md) · The installed 0.43.0 caller appended a readable diagnostic with ordinary writer facts. With measured width and screen ownership it redrew in place. Filtering the margin reset behind an unchanged declaration left rows 2–5 active even though the text, copied label, URI and NEXT position all passed. Declaring the filter made the same caller append.

## F115

[D8.1](implementation/D8.1.md) · The same modified key reached Ink as a legacy press through a pane and an explicit press and release directly. modifyOtherKeys bytes in the pane did not produce a callback. Neither filtered variant became usable through injection.

## F116

[D8.2](implementation/D8.2.md) · The survivor received the mode reply after mid-frame cancellation. A successor kept every input byte while the coordinator declined to reuse the old cursor reply.

## F117

[D8.3](implementation/D8.3.md) · The first label was visible before the query. A later synchronised draw changed visible text on close. Interruption preserved the direct close obligation and an unbound pane answer failed to establish the display.

## F118

[D8.4](implementation/D8.4.md) · Both failed inverse writes left the next paste bracketed even with matching termios. ZLE accepted the literal line with normal enablement. Filtered focus events left pasted replies intact.

## F119

[D8.5](implementation/D8.5.md) · The same item survived cell, pixel and pane conversion across resize. Legacy pane release dropped Control. A new click after interruption distinguished owned cleanup, inheritance and the omitted inverse.

## F120

[D8.6](implementation/D8.6.md) · The installed 0.49.0 dashboard kept one foreground reader through a split mode answer and resize. The host received the delayed reply after replacement, machine stdout contained one selected item and the next paste was intact. At fixed size the widget withdrew confined redraw when told of the reset filter. Provider, OS preference and mode updates reached separate subscribers.

## F121

[D9.1](implementation/D9.1.md) · The tmux → Screen path delivered the BEL link and wrapped cursor query. Screen → tmux delivered neither wrapper. Native links survived tmux even with passthrough disabled. The writer received the native cursor answer before the outer parser could answer in all five setups. The two nested setups locate it only inside the path. The installed caller used these distinctions to choose native output, a bounded wrapper, plain text or no display query.

## F122

[D9.2](implementation/D9.2.md) · The installed audience planner joined pre-write observations and the encoded payload. Both eligible tmux paths could receive the same measured envelope. Distinct tmux and Screen recipes worked in the independent receiver controls and were offered as separate writes only to private writers. Without private writers the mixed audience received the common plain destination. E14's unlabelled shared return left the query declined.

## F123

[D9.3](implementation/D9.3.md) · An installed membership watcher switched a measured mixed audience from plain destinations to native links when one receiver changed at the same size. The old response retired and reached unhandled successor input before a key and paste. Its old state did not become current. The unaffected member retained its attachment and subscription. The control held the response to prove ordering.

## F124

[D9.4](implementation/D9.4.md) · The matched direct and host-only OpenSSH guest PTYs returned the same display CPR, with application prompt medians of 0.88 ms and 27.73 ms in three trials each. In four gated handoffs the same bytes reached only the successor before its ordinary key and bracketed paste. The first-frame pixel crop was positive before either path queried. Two deliberately suppressed returns remained censored. Scope the result to the recorded builds, actors and transport.

## F125

[D10.1](implementation/D10.1.md) · The installed viewer distinguished an advertised Sixel operation from a proven delivery path, kept Kitty acknowledgement separate from quiet placement and removal, and required separate multipart assembly evidence. The scoped observations fed the existing transfer permission and route checks.
## F126

The largest command before escaping can differ from the limiting command after relay wrapping. A host assembler can reconstruct a complete decoder command bigger than each of its relayed parts. In a separate guest, a reference remained readable to its sender while Kitty refused it at the receiver. File and POSIX shared memory transfers need independently observed receiver access. E164 verifies one exact tmux envelope, each local Kitty medium, and the separate SSH namespace. E74 verifies widget assembly and refusal. E164b scores the installed selector with this evidence and commits chosen fixture bytes to a capturing sink. [Receiver comparison](implementation/D10.2.md).
## F127

Kept previews require both a current recipient and an attributed grid. A Kitty tile scrolled with its text and was placed again at a revised anchor after resize. A separate receiver at the same dimensions did not receive its queued write or cleanup. On the widget, disabled inline decoding left an eligible text fallback without opening a transfer. An observation of the old tile permits neither a fresh write to the replacement nor a claim about widget cleanup. [Installed viewer comparison](implementation/D10.3.md).
## F128

A display's static graphics, frame uploads, playback, composition and placeholder anchors are independently observable. Kitty 0.51.1 advanced through distinct coloured frames without another sender write and moved both colours during scroll. An invalid composition preserved the old frame. Addressed glyphs anchored the four-colour fixture and ordinary text erasure removed the pixels. A current installed viewer used independent observations and path facts to select advanced operations, an ordinary static image, text or no write. [Animation and placeholder comparison](implementation/D10.4.md).
