# Evidence and findings

A record preserves what the instrument observed. A finding is a reviewable inference from one or more records. Anyone can cite the records and offer another interpretation. Follow the [process](README.md) to reproduce the comparison or add a counterexample.

Run `python3 -I research/report.py` from the checkout for a comparison and the list of questions without retained records. The [registered methods](comparisons.md) follow the [exploratory notes](../design-docs/02-experiments.md). The local runs below used the same macOS 27.2.1 arm64 machine on 13 December 2026. Their scope ends at the recorded builds, configurations and observation boundaries.

## F01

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

## F07

**Three differences between tagged sources survive a second inspection.** [E09](evidence/E09.json) records both peeled commit IDs, file digests, enclosing anchors and matching lines for each pair under M07.1. All six Git blob IDs matched the files retrieved separately through GitHub. Inspect the surrounding code at the pinned links to check the inference.

| Earlier file | Later file | What changed in the inspected code |
| --- | --- | --- |
| [Alacritty v0.10.1](https://github.com/alacritty/alacritty/blob/2844606db8201d40462a01b29299ac3c5a52c523/alacritty_terminal/src/ansi.rs#L937) | [v0.11.0](https://github.com/alacritty/alacritty/blob/8dbaa0bbd308a72075910ff32d8ffcca09ae3529/alacritty_terminal/src/ansi.rs#L1014-L1033) | The later OSC dispatch sets the hyperlink and clears it for an empty URI. |
| [tmux 3.2a](https://github.com/tmux/tmux/blob/3b929f332aafa7f1080eacc31feb11ffbb1d1841/options-table.c#L191) | [3.3](https://github.com/tmux/tmux/blob/87fe00e8b44901240fc22d7120c1b31e4331f6f5/options-table.c#L804-L810) | The later options table contains `allow-passthrough`, a window and pane flag with default 0. |
| [tmux 3.3a](https://github.com/tmux/tmux/blob/0b355ae8114511e1ff6359272b164f1cdf718e80/tty-features.c#L254) | [3.4](https://github.com/tmux/tmux/blob/9ae69c3795ab5ef6b4d760f6398cd9281151f632/tty-features.c#L361-L367) | The later client feature table registers `hyperlinks`. The [Hls capability](https://github.com/tmux/tmux/blob/9ae69c3795ab5ef6b4d760f6398cd9281151f632/tty-features.c#L96-L109) also has a build condition. |

Q07.1 remains open for installed builds. Neither absence in a particular table nor addition of a name settles behaviour on either release. E04 measured a different version.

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

## Failed attempts and corrections

The following are method failures. No values from them entered the measured records.

| Attempt | Failed check | Disposition |
| --- | --- | --- |
| Alternate OSC 11 recorder | Early cleanup mismatch, then no ordering guarantee between readback and query | Require exact restoration and a signal after readback. Only E03 uses the corrected procedure. |
| Screen client capture | The frame arrived but the client did not exit while the receiver waited | Move acknowledgement outside the input stream and drain teardown output. Exclude teardown from E04. |
| Detector pilot | Baseline hints leaked into bare rows | Remove baseline hints in those cases. Validate each environment and descriptor in replay. |
| Browser fixture | Label CSS also affected terminal spans, leaving only two characters visible | Scope CSS to the row caption. Inspect all 13 visible cells in E08 before using the click log. |

**Correction exercise, synthetic only.** The [background tests](test_replay.py) change copies in memory. Attaching a client invalidates the control, so withdraw any detached claim based on that copy. An answering control is a valid contrary observation. It defeats the claim that only the configured case answers. A fixed reply for both colours preserves the first contrast while defeating the tracking interpretation. Keep F01 and its inputs available. In a real disagreement publish the narrower successor, link both records and mark the old claim disputed or superseded. Recheck theme defaults, cached samples and any catalogue rule that assumed the original attribution. The [report tests](test_report.py) rehearse that change without changing a library API.
