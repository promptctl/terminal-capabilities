# What does the user see when a writer reports progress?

## Q12.1

Can the same OSC update change a progress surface, become a notification or have no effect in a working terminal?

## M12.1

Use a live browser terminal with the released progress integration and render its events on an observable progress element. Contrast a notification-only handler and no handler, using the same terminal engine and frames. Confine alerts to a private in-page notification area. Observe the recipient’s visible state, number of notices and dismissal separately from handler events. Drive a normal update, repeated update, cancellation/error and explicit clear. Hold bytes fixed while changing one registration or forwarding condition.

A successful write can mean successful progress, ignored traffic or an unrelated alert. Check a visible text marker, a positive progress change, a notification-only positive and a no-effect control. Exclude failed rendering, missing observers and stale state. Check cleanup after each arm. Where comparing a policy fixture with a shipped handler, name the difference. Do not project a browser surface onto a native taskbar.
