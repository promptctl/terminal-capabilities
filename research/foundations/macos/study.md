# Native macOS labels, styles and replies

## Q13.1

Does the same link reach the same destination when we change what writes it or interpose a pane? Compare the cursor, formatting and reply behaviour on one OS build. In particular, can a caller predict all of these effects from the program version?

## M13.1

Use Terminal.app, iTerm2, Ghostty, WezTerm and Warp on the same Mac. Record the signed app identity and configuration, OS build, private process or new session and chosen terminal description. Verify that only the synthetic child has foreground input. Keep launch barriers separate. Do not read existing sessions. Reject unexpected input and restore termios and changed modes before leaving the child.

Write directly and through a private tmux server. Compare a fixed non-URL label with a neighbour, a visible fallback, and a formatter which escapes the same control bytes. Keep the content and target constant. Observe what the child wrote, what left the pane, and cursor position after ASCII, CJK and emoji. Check a known cursor position, mode reports, a following ordinary cell and restoration. Record timed silence separately from a failed read. The competing explanations are a different response at the host, changed pane output, writer transformation, and failed setup.

On a dedicated native window with an interceptable link handler, sample a synthetic colour marker to locate the cells. Click only in that window. Intercept activation inside the app, verify the exact URL and count unexpected activations on the negative and formatter controls. Never open external links. Use a completely rendered marker and working direct positive to interpret a missing event. Compare an independently coloured underline and style to a plain neighbour and following text. Check for visible debris after queries. Record only synthetic crops or derived pixel counts. Reject uncalibrated samples, missing positive controls and failed cleanup. Do not extrapolate from this one handler to other hosts.

## M13.1b

The first confirmed direct click in the [pilot](failed/ambiguous-cell.json) also opened the target on the bracket. The pane path gave no positive click callback. Distinguish mistaken coordinates from actual activation. On a private intercepted window only, precede the link clicks with matching synthetic clicks reported in SGR mouse mode. Check the terminal’s own column and row numbers. Disable reporting before activation, inspect the client's mouse mode traffic and isolate each click in time. Check both neighbours and retain a text-only negative. If the pane owns the mouse, also test the same event with the host's mouse-reporting bypass. Keep the kernel transition and subsequent fixture reset separate. The other hosts use the original query comparison.

## M13.1c

[M13.1b](first-click.json) used different modifiers on the two routes. Its terminal reported the intended coordinates, yet the opening bracket triggered the target on just the direct route. Hold the modifier fixed at Shift on both activation paths. Repeat the opening bracket after the other clicks to test an order effect. Keep the calibration unmodified. Capture any contrasting outcomes, including different targets on controls. Check the blank row after a fixed-position cursor query for visible debris, hiding the cursor only in that sample. A dirty row identifies unexpected paint without assigning its cause. Other sessions still use the same child and a private pane. Warp's launch watchdog in [the separate run](failed/not-frontmost.json) recorded no child. Preserve that limitation separately.

## F27

**The directly written link activated outside its intended span.** In [E22](E22.json) the WezTerm callback received the exact target from `there` in both routes. The first and last clicks on the opening bracket also activated it directly. Neither activated it through tmux. The right bracket, escaped prefix and literal fallback produced real clicks without an intercepted URI. Automatic URL matching was disabled. The formatter changes the escape characters before the first terminal. The pane reissued the link with a new ID. Its outgoing bytes still associated the chosen URL with the label.

The call to OpenLinkAtMouseCursor ran on release. The independent SGR calibration located the presses and releases at columns 1, 4 and 7 on row 2, then column 4 on row 3, column 9 on row 4 and column 1 on row 2. Activation used Shift on both routes. The callback never opened a browser. This tests the observer's configured mouse binding. It does not isolate the internal cause of the neighbouring activation or imply every user profile behaves alike. A4 needs separate checks for target, both edges, plain fallback, and who receives the gesture.

| Host and profile on macOS 27.3 (26C60) | Matched direct and pane grid | Direct mode reports in 160 ms | tmux 3.8a |
| --- | --- | --- | --- |
| Terminal.app 2.15, new default window | 120 × 30 | Neither arrived | Both reset |
| iTerm2 3.7.10, new default profile | 80 × 25 | Both reset | Both reset |
| WezTerm 20240203-110809-5046fc22, retained Lua | 80 × 24 | Both reset | Both reset |
| Ghostty 1.4.0, no default configuration files | Changed from 49 × 17 to 80 × 24 | Both reset | Both reset |
| Warp 0.2026.12.09.08.19.01, temporary home | No child confirmed | Unobserved | Unobserved |

The reports concerned bracketed paste and synchronized output. A fixed cursor position worked in all eight observed sessions. ASCII advanced by one and the tested CJK and emoji characters each advanced by two. All eight restored termios after fixture cleanup. The log distinguishes the pending-input flag at the initial transition. Each client frame carried the target. Only WezTerm has a click and pixel observation. The Ghostty grid difference prevents a matched-size inference for that pair. Warp’s [startup setting](https://docs.warp.dev/terminal/settings/all-settings/) and a temporary shell startup script did not produce our readiness marker in ten seconds. The [watchdog](failed/not-frontmost.json) terminated that private process. This gives no evidence of Warp’s support.

The native surface measured red across two pixel rows for straight underline and five for curly on both paths. The two controls had zero red pixels above threshold. A 20-cell blank sample at the final cursor query was uniform. These results extend [F03](../../findings.md#f03) to one physical renderer configuration, without generalising to other profiles, displays or locations.

### Reproduction

Replay with `python3 -I research/foundations/macos/read.py research/foundations/macos/E22.json`. For a new measurement use an idle Mac desktop with screen capture and accessibility access, tmux and the signed applications. This opens new test windows and sends mouse events to checked positions on the new foreground WezTerm window. Keep the display and pointer free until the test exits. Verify the app digests against E22. We used [WezTerm stable](https://github.com/wezterm/wezterm/releases/download/20240203-110809-5046fc22/WezTerm-macos-20240203-110809-5046fc22.zip), [Ghostty 1.4.0](https://release.files.ghostty.org/1.4.0/Ghostty.dmg) and [Warp](https://releases.warp.dev/stable/v0.2026.12.09.08.19.stable_01/Warp.dmg).

```sh
uv run --no-project --with pyobjc-framework-Quartz==13.1 --with pyobjc-framework-ApplicationServices==13.1 --with pillow==13.0.0 python -I research/foundations/macos/collect.py \
  "wezterm=$WEZTERM_APP" "ghostty=$GHOSTTY_APP" terminal=/System/Applications/Utilities/Terminal.app iterm=/Applications/iTerm.app > new.json
```

The [earlier instrument](https://github.com/promptctl/terminal-capabilities/tree/2ba574fa4f52bdb9edffc34a45fd131904f59c3a/research/foundations/macos) and [first calibrated comparison](first-click.json) preserve the different modifiers. For the [excluded attempts](failed), the JSON has the date, digest, host, completed stages and cleanup observed. The filename identifies the failed control. The first lacked a completed client exit and clean restore. Subsequent pilots isolated missing event callbacks, changed geometry, an unconfirmed foreground window, ambiguous coordinates and a calibration that triggered the handler. Only the last matched-modifier run combines checked coordinates, callback receipt, geometry and cleanup. Read these records as instrument diagnostics.
