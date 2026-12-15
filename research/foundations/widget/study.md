# R11.4 · Shell-widget handoff and state ownership

## Q14.1

**Q14.1** (existing revision): Which state survives interruption and which owner can safely restore it?

## M14.1

**M14.1** asks whether a real zsh ZLE widget that invokes fzf leaves bracketed-paste framing usable when ZLE resumes, and what the resumed editor actually accepts after normal selection, cancellation, or interruption. The observation is one disposable foreground PTY per case. The shell, widget, fzf build, xterm.js engine, geometry, initial line discipline and synthetic input stay fixed; only the picker outcome and the explicitly named report intervention vary.

### Competing explanations

1. The picker and shell leave the terminal's bracketed-paste state consistent with the resumed editor's expectations, or ZLE re-establishes the required state on return. A subsequent engine-generated paste is accepted as one paste payload in every valid exit case.
2. The picker or a missing state report leaves the terminal and ZLE with different beliefs. The same paste is then interpreted as key input, changing the accepted line or its control characters. The owner that last changed the mode, and whether a report was naturally absent or deliberately withheld, determines which path occurred.

An observed mode command or a kernel flag alone does not choose between these explanations. The final editor value and the terminal engine's independently tracked mode are required outcomes.

### Fixture and controls

- Use an installed zsh with `zsh -f`, a real foreground PTY, and a ZLE widget bound to a synthetic key. The widget invokes the installed interactive fzf against fixed synthetic rows, returns the selected row to `BUFFER`, and resumes the same ZLE editor. A private accept-line widget writes the final buffer to a dedicated result pipe and aborts instead of executing it. No user startup files, plugins, history, ordinary keys, clipboard data, or machine values enter the fixture.
- Drive and observe the PTY through a fresh xterm.js 6.0.0 headless terminal per case. Retain the full ordered application output, engine-generated replies, injected input, result-pipe bytes, process status, monotonic event times, termios snapshots and cleanup. Generate the post-widget paste from the engine's observed bracketed-paste mode using the protocol's exact delimiters; the headless package does not expose the browser terminal's `paste` input API.
- Before the widget, independently establish that ZLE is active and the engine has processed its bracketed-paste enable. Use the same selection stimulus on all cases. The positive control selects a non-default row only when the required pasted substring is present; an otherwise identical control omitting it must not select that row.
- Exercise accepted selection, Escape cancellation and an interruption delivered to the foreground fzf process. Preserve the shell and PTY across picker exit so the same ZLE owner receives the next paste. Do not flush between owners or cases within a case.
- Record the actual zsh prompt interval before the widget as the natural no-query/no-report baseline. It is evidence that no report was requested on that path, not evidence that a terminal ignored a request. For a withheld-report intervention, first observe the complete matching response from the engine to an actual query, then suppress only that response at the PTY boundary. Keep the two routes separately identified; never call silence a withheld report. If the real path makes no such query, record that and do not claim a withheld-response result.
- Independently verify the actual sequence of mode commands received by the engine, the engine's final mode, and termios before fixture reset. Also compare cursor visibility or alternate-screen state before and after the picker. A clean state after fixture reset does not establish the state left by the widget.

### Invalid and limited runs

Keep setup failures separately. A missing executable, wrong PTY ownership, unverified fzf selection, invalid paste control, unexpected external input, incomplete event order, absent query for a proposed withholding contrast, failed restoration, or nonzero child exit outside the intended interruption invalidates that contrast. An interruption may be interpreted only if the parent zsh remains alive and ZLE actually resumes. Never infer an accepted line from display bytes, a successful selection alone, a mode bit alone, or a final fixture reset. Report silence, withheld responses, explicit reset/set, failed setup and unobserved outcomes as different states. Scope conclusions to the installed zsh/fzf and xterm.js builds, this widget, and the observed PTY path.

## Collection and replay contract

The first valid retained run will be `E30.json`. It will identify `Q14.1`, `M14.1`, UTC capture time, recorder digest, OS and tool versions, PTY settings and geometry, ordered synthetic events, exact accepted value, observed engine mode, termios snapshots, exit status and restoration. `read.py` will use only Python's standard library, validate record shape and control relationships, and derive findings from recorded events without launching a terminal or importing a collector. Failed attempts will be retained separately from valid comparisons. `F35` will state the measured cases, contradictory outcomes, limits and implications for A2, B6 and C3.6.

## F35 · Observed result

`E30.json` contains seven valid synthetic-only cases on the registered host. In all seven, fzf queried bracketed-paste status once and the engine generated the matching `CSI ? 2004;1 $ y` response. The six comparison cases forwarded that response or withheld that exact response after observing it. The natural baseline was the preceding zsh prompt interval, which emitted no query and therefore had no report to withhold.

With the report forwarded, the engine remained in bracketed-paste mode after accept, Escape cancel, and SIGINT interruption. The resumed ZLE accepted the same post-widget paste as `prefix<selected>A Ctrl-A B` for accept and `prefixA Ctrl-A B` for cancel and interruption; the control character remained in the accepted value. With the observed report withheld, the engine was in plain mode and the same next paste was delivered as ordinary keys. ZLE accepted `Bprefix<selected>A` for accept and `BprefixA` for cancel and interruption. Thus both explanations occurred under the named response intervention; this does not establish that ordinary fzf naturally omits or loses a reply. The omitted-required-substring positive control selected `bvolt`, while the paste-containing cases selected `bravo`, validating that the selection stimulus depended on the paste payload.

The engine independently reported cursor visible and the normal screen buffer restored in every case. The PTY termios snapshots taken immediately before fixture reset matched the pre-picker snapshots in every case. On this Darwin PTY, reading termios after the controlling shell has exited fails with `ENOTTY`; therefore this study makes no post-exit cleanup claim. fzf returned normally on accept and with status 130 on cancel and interruption; the shell resumed and exited cleanly in every retained case. These observations are limited to the recorded macOS 27.3.0 arm64, zsh 5.9, fzf 0.75.0, xterm.js headless 6.0.0, 80×24 PTY path and this widget.

### Reproduction

From the repository root, run:

```sh
python3 -I research/foundations/widget/read.py research/foundations/widget/E30.json
python3 -B -m unittest discover -s research/foundations/widget
```

To collect a new run, install the locked headless terminal with `npm ci --prefix research/display --ignore-scripts` and use `python3 -I research/foundations/widget/collect.py > fresh.json`; collection uses only isolated synthetic rows and a temporary home. The [original instrument](https://github.com/promptctl/terminal-capabilities/blob/b7c64ac6d096acfe61313dc854e2ede668842c45/research/foundations/widget/collect.py) wrote directly to E30. The revised one prints to standard output and retains failed captures in the current directory. The reader checks the embedded recorder and engine digests, event ordering, query/report relationship, accepted byte encoding, paste framing, selection control, termios snapshots, screen/cursor state and process exits. It compares the raw termios snapshots and reports any well-formed accepted value. The pre-exit and pre-reset labels point to one sample. No second post-reset observation is available.

### Failed controls and setup attempts

The `failed/` records are excluded from E30 and all findings. Early attempts exposed harness issues: prompt initialization could leave zsh waiting for its controlled exit; the interruption/cleanup path initially tried to inspect termios after the controlling PTY had ceased to be a tty; and an initial child wait reaped a process twice. These were corrected before E30. The retained failed-attempt summaries identify the error and recorder digest; accompanying raw traces are synthetic-only and are not evidence of a valid comparison. The explicit omitted-paste case in E30 is the successful negative control, distinct from those failed harness attempts.

### Scoped implications

For A2, the fixture demonstrates why a terminal-mode fact needs an observed owner and response path; a command log or an assumed mode bit cannot predict what a resumed editor accepts. For B6, this is one real shell/widget and one bracketed-paste interaction, with a verified accepted-value consequence and screen/cursor observation. It does not test links, underlines, focus reporting, explicit mode restoration, another shell, or an alternate host. For C3.6, it contributes the controlling-terminal, occupied-stream and next-paste evidence on this host, including a deliberate withheld-report contrast. It does not complete the broader C3.6 requirements for focus mode 1004, a shell with its own bracketed-paste enable, or other entry states; no cross-host acceptance is claimed.
