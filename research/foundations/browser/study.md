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

## F31

A host changed its mind about a URL, but the old handler still got the click. [E26](E26.json) used xterm.js 6.0.0 on Chrome 159.0.8154.59 without Node globals. No request left the test page. Each click logged the URI and the accepting or declining policy of the callback actually invoked. The non-secure test document reported both clipboard permissions denied. We made no clipboard request.

| History before writing on row 1 | Host switched to the declining callback, same link | Replaced link with plain text at the same cells |
| --- | --- | --- |
| Reuse the row, moving the pointer outside the terminal between frames | Old callback accepted | Old callback accepted |
| Also visit row 3 between frames | New callback declined | No callback |
| Fresh widget each time | New callback declined | No callback |

The label was `there` in each case. The bracket controls and a separate click on a visible URL produced no callback. The formatter made the escapes printable and moved the label. Clicking its new position activated nothing. A clean link test at a fresh position would miss the strongest failure in this run. The [linkifier](https://github.com/xtermjs/xterm.js/blob/6.0.0/src/browser/Linkifier.ts) reuses provider replies when the pointer stays on the active line. The [OSC provider](https://github.com/xtermjs/xterm.js/blob/6.0.0/src/browser/OscLinkProvider.ts) captures the handler when resolving links. The controlled difference is consistent with that implementation. Do not generalise to all redraws, releases or browser navigation. The [initial trace](same-row.json) used the [first collector](https://github.com/promptctl/terminal-capabilities/tree/1bfccfe5e429c8cd571fdcfecafef291f8d3db24/research/foundations/browser).

**Size has several observers.** A Python backend and the widget communicated over local process pipes and a PTY. The writer moved to the bottom right and asked for the cursor position. When we withheld a resize the widget and its reply agreed at 80 × 21, while the writer and PTY still had 64 × 16. Forwarding that resize brought the writer to 80 × 21. Neither PTY pixel field was populated. The widget measured 768 × 378 CSS pixels. This is local transport timing.

**Product observations** from [the installed comparison](products.json) have a separate control per product.

* JupyterLab 4.6.5 on loopback used a real [server terminal](https://jupyterlab.readthedocs.io/en/stable/user/terminal.html). Its guest started at 80 × 24. The populated widget changed from 714 × 585 to 497 × 450 CSS pixels and the guest from 102 × 39 to 71 × 30 cells. Its pixel fields stayed zero. We observed the exact cursor reply and 837 green pixels at both sizes. The child restored its settings and the server exited cleanly. These measurements establish activity and resize, without a product-specific click claim.
* VS Code 1.150.0 started a foreground guest. It recorded a cursor reply and nonzero pixel dimensions. The widget observer timed out and forced process teardown was required. Exclude this case from the size comparison. The [separate extension attempts](failed/) never paired a guest and a measured surface. The [terminal documentation](https://code.visualstudio.com/docs/terminal/advanced) describes the host's keyboard routing. The current handler, exact embedded build and its activation behaviour remain unmeasured.
* [Codespaces](https://docs.github.com/en/codespaces/customizing-your-codespace/changing-the-shell-in-a-codespace) supplies a remote shell. The GitHub session lacked the codespace scope. [Google Cloud Shell](https://docs.cloud.google.com/shell/docs/use-cloud-shell-terminal) offers a browser terminal, with [tmux persistence](https://docs.cloud.google.com/shell/docs/configuring-cloud-shell). We had no authorised live Cloud Shell session. Product documentation supplies the path only. Neither service inherits the local callback, permissions, engine version or resize result.

For A2 and A4 record the surface, handler owner and change history separately from the backend process. Invalidate earlier decisions on replacement. Even a current host declaration cannot prove which cached callback the widget will use. Test the next click after both a handler and content change.

### Reproduction

```sh
python3 -I research/foundations/browser/read.py research/foundations/browser/E26.json research/foundations/browser/products.json
python3 -B -m unittest discover -s research/foundations/browser
npm ci --prefix research/foundations --ignore-scripts
node research/foundations/browser/collect.mjs > widget.json
uv run --no-project --with jupyterlab==4.6.5 sh -c 'LAB=$(command -v jupyter-lab) LAB_VERSION=4.6.5 PYTHON=$(command -v python3) node research/foundations/browser/embedded.mjs' > lab.json
```

Fresh captures require Chrome and a POSIX PTY. The paired product run used the [original recorder](https://github.com/promptctl/terminal-capabilities/tree/1294baf9680af7cf8dc0751616e865c55549f943/research/foundations/browser). Use the current launcher to repeat just the measured JupyterLab arm. Keep the uv environment alive for the whole command. A path obtained from a completed temporary invocation failed before startup. [First-window selection](failed/first-window.json) timed out, the [unpaired child](failed/guest-timeout.json) exited on its deadline, and the [hidden screen](failed/hidden.json) and [interrupted shortcut](failed/keyboard.json) runs could not pair geometry with a visual sample. The [excluded extension launcher](https://github.com/promptctl/terminal-capabilities/tree/6aa179edd173c7178a730462e8adf6d434b8b5bf/research/foundations/browser) used a temporary home and installed editor. Its setup failures are recorded separately from the widget observations.
