# Who owns a browser terminal’s effects?

## Q13.1

What could a browser writer, a remote process and an embedding application each know about the same screen, link and resize?

## M13.5

Use a fresh browser context, the locked xterm.js widget and a private backend with a real PTY. Check that no Node process is exposed. A fixed link on a non-URL label could activate because of the bytes, a host handler, or URL detection. Hold renderer, target and label fixed. Vary just the handler, click an adjacent plain control, compare escaped output and a literal URL, and check the exact intercepted target. Observe callbacks separately from navigation. Require a positive click on the same geometry. Record relevant permission state without asking for access.

Read dimensions at the widget, wire, PTY and writer before and after a deliberate resize. Send a cursor query from the backend and return real widget data to the child. Contrast propagation with a withheld resize. Record wire order and restoration, excluding malformed or unrelated input, failed geometry controls and incomplete processes. Trace the terminal boundary in VS Code, Codespaces, JupyterLab and Google Cloud Shell separately. Record engine, hosting and transport only where observed or documented. Explicitly flag any product where a session cannot be measured. A shared engine alone predicts neither the handler nor the remote session.

## M13.5b

The [first comparison](same-row.json) still invoked the original callback over an unlinked label. It also reported the previous handler's choice after replacement. Test for cross-row invalidation. Repeat the exact six requests under three histories. In each use the same browser and settings, starting with a fresh widget. First replace the row as before. Then add one pointer move to another row between frames. Finally dispose and recreate the widget between frames. Record handler identity and which callback receives the click independently of the request. Require a working linked control and a fresh unlinked negative. A stale target in the reused arm is evidence. Do not conflate handler invocation with browser navigation.

## M13.5c

Check the process boundary in actual VS Code and JupyterLab sessions with a dedicated terminal profile and the same synthetic foreground child. Start each app on a clean home, serve JupyterLab on loopback only, avoid user extensions and retain no credentials. Open a real integrated terminal. Check that a fixed label and cursor query pass from the child, that a widget appears and whether its cursor reply reaches that child. Change the window or viewport dimensions, then compare the child grid and widget pixels. Close the synthetic session and verify termios. Missing setup, no terminal or failed cleanup invalidate those comparisons. Unknown product-side handler policy stays unknown. Do not navigate to an external site.

## M13.5d

The first installed product run observed a JupyterLab PTY response but no DOM text marker, which is inconclusive with a canvas renderer. VS Code’s first reported window lacked a workbench. Find the actual editor among the isolated process’s windows and wait for a rendered workbench. In each product put a known eight-cell green stripe after the label. Count green-dominant pixels in a screenshot of the private terminal widget, retaining no screenshot or unrelated text. Require a visible stripe before and after the resize. A matching cursor reply and a positive stripe together establish bidirectional activity on that terminal. Neither validates link activation.

## M13.5e

The shortcut-driven observer did not keep the editor and guest paired. For VS Code, make a fresh local development extension create exactly one terminal with the existing fixed-purpose guest. Use its open and close lifecycle and toggle the sidebar to change the space available. Keep the same stripe and cursor query. Independently count the stripe in the new editor window via Quartz. Require the guest's terminal cleanup, the extension's close event and process shutdown, with bounded waits. Measure only the private window. The guest's kernel sizes are independent of the screen sample.
