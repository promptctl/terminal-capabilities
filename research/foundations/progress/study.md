# What does the user see when a writer reports progress?

## Q12.1

Can the same OSC update change a progress surface, become a notification or have no effect in a working terminal?

## M12.1

Use a live browser terminal with the released progress integration and render its events on an observable progress element. Contrast a notification-only handler and no handler, using the same terminal engine and frames. Confine alerts to a private in-page notification area. Observe the recipient’s visible state, number of notices and dismissal separately from handler events. Drive a normal update, repeated update, cancellation/error and explicit clear. Hold bytes fixed while changing one registration or forwarding condition.

A successful write can mean successful progress, ignored traffic or an unrelated alert. Check a visible text marker, a positive progress change, a notification-only positive and a no-effect control. Exclude failed rendering, missing observers and stale state. Check cleanup after each arm. Where comparing a policy fixture with a shipped handler, name the difference. Do not project a browser surface onto a native taskbar.

## F38

[E33](E33.json) varies registration on the same xterm.js 6.0.0 widget. The released progress add-on 0.2.0 drove an HTML progress element. A separate host translated every OSC 9 body to an in-page alert. The other hosts either omitted the handler or dropped those messages before parsing. The text after each update reached all four widgets. None returned input.

| Frame | Visible progress host | Visible alerts on the notification host |
| --- | --- | --- |
| 30 percent | Running at 30 | 1 |
| Repeat | Running at 30 | 2 |
| Error | Error at 30 | 3 |
| Clear | Bar hidden | 4 |

Dismissal emptied the alerts. The unhandled and filtered paths showed neither effect. Playwright checked visible elements after two animation callbacks, independently of the handler event log. These were browser controls in headless Chrome. The notification policy is a controlled example of the collision mechanism. This does not measure native notification delivery, a physical display or the prevalence of either policy. The error frame and clear exercise cancellation by the writer, without simulating a user cancelling a running task.

For A2 and C6.3–4, an embedding host can declare the OSC 9 subcommand it handles and whether another handler can receive it. A caller with no such evidence cannot distinguish a flood of alerts from harmless silence by sending a trial update. Prefer an ordinary text status in that situation.

From the root run `python3 -I research/foundations/progress/read.py research/foundations/progress/E33.json`. For a fresh run with Chrome, use `npm ci --prefix research/foundations --ignore-scripts`, then `node research/foundations/progress/collect.mjs > new.json`.
