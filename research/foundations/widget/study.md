# R11.4 · Shell-widget handoff and state ownership

## Registered question

**Q14.1** (existing revision): Which state survives interruption and which owner can safely restore it?

## Registered method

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
