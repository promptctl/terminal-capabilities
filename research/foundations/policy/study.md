# Weak evidence and actual decisions

## Q19.1

What happens to the recipient when a caller tries a feature with missing or contradictory evidence, and what does a mistake cost?

## M19.2

Classify every caller in the existing practice survey and E10 by action, authority, recipient and cost. Keep source observations distinct from live observations. With installed command-line and interactive callers, compare ordinary and forced output under absent, empty, false-like and conflicting settings, a stale terminal description, explicit denial and silence where applicable. Keep writer type and workload fixed within a pair. Record exact settings under test, versions, chosen action and what reached the recipient. Include ordinary content controls, a negative, and restoration for stateful calls. Use private configurations, terminating synthetic inputs and bounded response windows.

A common signal might dictate the same choice everywhere, or callers may disagree over precedence and the cost of a false positive. Compare to F04 and F20. Exclude a failed launch, missing control content or failed cleanup from the product finding. Separate changes in evidence from changes in the proposed preference policy.

## M19.3 · Controlled installed caller amendment (registered before capture)

M19.2 remains the registered classification method. This operational revision adds two available callers and narrows the live comparison to color preference, because both expose isolated explicit controls while keeping the operation and recipient fixed. The color comparison does not claim to test visual rendering; it observes bytes delivered to the actual stream/PTY. Source claims for every caller in `design-docs/01-current-practice.md` and E10 are classified separately from these live cases.

- **CLI:** installed ripgrep on one private synthetic text file with a matching line, an ordinary neighboring line and a nonmatch. Compare automatic output to a pipe under `NO_COLOR` missing, empty, `0`, and `1`; also `TERM=xterm-256color` versus injected stale `TERM=dumb`. Compare explicit `--color=always` and `--color=never` against those settings while holding the file, arguments and stdout pipe fixed. Retain stdout, exit status, match/control text, and whether SGR escapes arrived.
- **Interactive app:** installed fzf with two synthetic rows, a private home/config location, controlling PTY, separate result pipe and fixed 80×24 size. Accept the same first row in each case. Compare default policy with `NO_COLOR` missing/empty/`0`/`1`, `TERM=xterm-256color`/`dumb`, `FZF_DEFAULT_OPTS=--color=fg:green,hl:red,prompt:blue,info:yellow`, and explicit command-line `--no-color` against that forced default. Record exact PTY bytes, result bytes, observed query bytes, termios before/after, app exit and fixture restoration. The primary outcome is color SGR on the PTY; the selection is the content control. No color conclusion is inferred from the selected value.
- Use fresh temporary homes and isolated environment maps; do not read user configuration, process data, or ordinary terminal input. Do not install tools or answer unobserved terminal queries. Capture for at most 500 ms after the output settles; label an unanswered query as silence, never as denial. If a query, failed control row, missing selection, nonzero exit, or restoration failure prevents interpreting a color case, retain it as a failed setup and exclude it from the color comparison.

Before each capture record the tool version and binary digest. The CLI's recipient is its stdout pipe; the interactive recipient is the actual controlling PTY and selected-result pipe. `TERM=dumb` is an injected stale description, not a claim about the host. `NO_COLOR=0` and empty values are separate observations. A direct terminal reply is not used to justify a preference. This amendment is M19.3 because it fixes the callers, settings matrix, recipient and collection window beyond the general M19.2 protocol.

## M19.4 · PTY observation ownership correction (registered before rerun)

M19.3's color stimuli, settings, recipients, 80×24 grid, Enter action and 500 ms post-settle observation window stay unchanged. The first harness attempt found that Darwin revokes the controlling terminal for parent-side ioctl observation when fzf itself is the session leader and exits. Its results were discarded and the failed setup is retained in [attempt1.json](failed/attempt1.json).

For the rerun, launch a small synthetic wrapper as the private session leader, attach the disposable PTY to that wrapper, and run fzf as its child in the same session. The wrapper keeps the PTY ownership while it reads fzf's exit status and before/after termios, then restores and verifies the disposable PTY before exiting. The parent independently captures the bytes emitted through the PTY master and fzf's selected stdout. No additional terminal response is introduced. The color comparison is valid only when the wrapper reports the expected selection, a clean fzf exit, observable PTY restoration and the independent screen control.

## M19.5 · Interactive stimulus correction (registered before rerun)

M19.4 preserves the registered workload and outcome. The first wrapper run exposed two implementation errors recorded in [attempt2.json](failed/attempt2.json): Enter was written toward the PTY from its slave instead of injected through the PTY master, and ripgrep's `--color=always` syntax was incorrectly reused for fzf, whose flag accepts a color specification. For this rerun, the parent injects Enter through the master after the fixed 250 ms render interval. The fzf forced-default case uses the supported explicit specification `--color=fg:green,hl:red,prompt:blue,info:yellow`; the conflicting denial appends command-line `--no-color`. The workload, setting categories, recipients, reply policy and observation window remain fixed.

## M19.6 · Query response control and color-byte interpretation (registered before rerun)

M19.5's fzf cases did not consistently accept synthetic Enter while its bracketed-paste status query was unanswered. The query-response factor is now controlled explicitly: in the color matrix, observe the actual `CSI ? 2004 $ p` emitted on the PTY and return the fixed reset report `CSI ? 2004;2 $ y` only after seeing that query. Add one matched silence case with the same fzf settings and stimulus; leave the observed query unanswered for 500 ms, then send Enter. Record the query and exact response bytes separately. This lets the color matrix keep recipient behavior comparable while preserving an independent silence observation. The terminal response does not answer any color question.

Interpret color from actual SGR color parameters only (30–37, 38, 40–47, 48, 58, 90–97, 100–107); bold and reset parameters alone are not color. This corrects the first instrument's conflation of bold SGR with color. The first M19.5 output is excluded as a setup failure; the issue and discarded cases remain in `failed/attempt2.json`.

## M19.7 · Wait for the interactive content control (registered before rerun)

The first M19.6 matrix retained the required reset response and silence case, but several PTY runs received synthetic Enter before both rows were visibly delivered. Those cases lacked the required screen control and are retained in [attempt3.json](failed/attempt3.json), excluded from the comparison. The next capture waits until both literal synthetic rows `alpha` and `beta` are observed in the PTY output after the query policy is applied, then sends Enter. The wait is bounded at 1 second; absence of either row invalidates that case. The 500 ms silence interval remains after the observed query and before the content-control wait. No settings, frame, flags, preference, result recipient, or query response changes.

## M19.8 · Answer fzf's observed cursor-position requests (registered before rerun)

The M19.7 captures showed that fzf requests cursor position twice before drawing the item list. M19.6 controlled its bracketed-paste status query but not those CPR requests; the row control was not available before the key in most cases, so those cases are excluded and preserved in [attempt4.json](failed/attempt4.json). On the fresh isolated PTY the initial cursor is at row 1, column 1. The harness now answers each observed `CSI 6 n` with `CSI 1;1 R`, including in the silence case, then applies the registered bracketed-paste reset response or withholds only that one reply for the matched silence case. Wait for both rows after all requested CPRs have been answered before injecting Enter. Record every query and response in order. If the query count, row control, selection or restoration is incomplete, that case is invalid for the color comparison.
