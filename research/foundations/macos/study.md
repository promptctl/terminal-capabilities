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
