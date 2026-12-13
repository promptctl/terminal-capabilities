# Registered comparisons for the earlier experiments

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
