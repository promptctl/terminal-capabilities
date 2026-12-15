# Who owns a browser terminal’s effects?

## Q13.1

What could a browser writer, a remote process and an embedding application each know about the same screen, link and resize?

## M13.5

Use a fresh browser context, the locked xterm.js widget and a private backend with a real PTY. Check that no Node process is exposed. A fixed link on a non-URL label could activate because of the bytes, a host handler, or URL detection. Hold renderer, target and label fixed. Vary just the handler, click an adjacent plain control, compare escaped output and a literal URL, and check the exact intercepted target. Observe callbacks separately from navigation. Require a positive click on the same geometry. Record relevant permission state without asking for access.

Read dimensions at the widget, wire, PTY and writer before and after a deliberate resize. Send a cursor query from the backend and return real widget data to the child. Contrast propagation with a withheld resize. Record wire order and restoration, excluding malformed or unrelated input, failed geometry controls and incomplete processes. Trace the terminal boundary in VS Code, Codespaces, JupyterLab and Google Cloud Shell separately. Record engine, hosting and transport only where observed or documented. Explicitly flag any product where a session cannot be measured. A shared engine alone predicts neither the handler nor the remote session.

## M13.5b

The [first comparison](same-row.json) still invoked the original callback over an unlinked label. It also reported the previous handler's choice after replacement. Test for cross-row invalidation. Repeat the exact six requests under three histories. In each use the same browser and settings, starting with a fresh widget. First replace the row as before. Then add one pointer move to another row between frames. Finally dispose and recreate the widget between frames. Record handler identity and which callback receives the click independently of the request. Require a working linked control and a fresh unlinked negative. A stale target in the reused arm is evidence. Do not conflate handler invocation with browser navigation.
