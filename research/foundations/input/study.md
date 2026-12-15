# Dispatch, paint and the next input owner

## Q17.1

Can an application safely dispatch a query if a matching frame is already waiting or if a late answer arrives when another owner has restored echo? Does a successful key event say anything about the screen?

## M17.1

Use an installed event-loop renderer in a separate native terminal engine. Feed the same fixture through a private PTY relay and compare with E17–E19. Observe a marked visible patch independently of the frame write. Timestamp caller writes, host answer, any deliberate hold, release, frame receipt, first observed paint, handoff and next input on a common monotonic clock or retain bounds across clocks. Observe stdout, stderr, input hook and restored kernel flags. Compare normal delivery, a matching frame before the write and hold until a new owner with echo. Repeat across an extra bridge. Test a modified key encoded by the host from a targeted synthetic event and distinguish raw byte injection, synthetic keyboard events and actual physical hardware.

A response could be produced late by the device, delayed by the relay or read late by the caller. Distinguish each interval. A clean hook can coexist with line echo or input consumed by a successor. Require a delivered ordinary control, known marker on a private screen, acknowledged handoff and verified cleanup. Reject unexpected input, wrong windows, absent frame controls or a failed handoff. Keep any failed paint or keyboard observation separate from successful transport measurements.

## M17.1b

The [first startup](failed/entry.json) failed the initial flags grammar before application launch. An empty window and unrecognised input shared a failure label. Check a known cursor position with a full second before starting the trials. Give the flags controls 350 ms, distinguish silence from an unexpected response and start the application interval at launch. Reject a wrong or missing control independently of any application claim.

## M17.1c

[The next pilot](failed/no-display.json) received both controls but the first screenshot had no stripe. Its maximum green minus red was 13, well below the independently calibrated minimum. Require the reference stripe on a blank picker row before starting the program. Sample that startup control for at most four seconds. Retain missing-stripe times, reject wrong geometry and fail on an absent positive. This is a display readiness gate before the comparison. During the application run keep the original fixed observation procedure. The earliest sampled positive bounds the time of display from above.

## M17.1d

In E31a, the preloaded case had two matching frames available. It cannot establish which one enabled extended keys. Keep the late schedule exactly as before, including the successor and genuine answer released after handoff. Add **only** the earlier matching response before the caller starts, using the actual entry control as in the early arm. Compare the active keyboard mode and host-encoded Ctrl+A with the late arm on each path. Reject a premature genuine release, a changed preloaded payload or a failed ordinary key. A mode change under these conditions would show that an earlier matching frame can affect a later negotiation. The receiver still cannot reconstruct origin from those bytes alone.

## M17.1e

In [E31a](E31a.json) four nominally empty patches had 665 bright pixels, exactly one full cell, after Ink wrote a cursor-show sequence at exit. [E31b](E31b.json) had fresh windows and zero on entry. Exclude that cross-case paint contrast. Use a new terminal process for **every** case, hide the cursor at entry and require all 18 candidate cells to be dark. Pair each grid position with six individual light counts in the screenshot, requiring ink on each letter and a blank at the space. Keep the preloaded and late schedules and compare them with both and neither. Time from spawn through first writes, native response receipt, release and first confirmed content. Reject a mixed or missing baseline, an uncalibrated control, an early release in a late case or a missing successor. The renderer, engine, keyboard stimulus, dimensions and PTY setup remain fixed.

## F36

**A stale answer was sufficient to change a real negotiation.** In [E31c](E31c.json), kitty 0.51.1 generated the same flags answer in all eight private sessions. Ink 8.0.0 on React 19.3.1 received the same controlled keys on the same [field fixture](https://github.com/promptctl/terminal-capabilities/tree/0620b05dee5efc16f881b160009d8c42885ffd58/research/ink). The public hook returned Ctrl+A and x in all eight. The following differences held both directly and over [local SSH](../channel.py).

| Preload before process launch | Release of new answer | Host Ctrl+A bytes, hex | First picker column, zero-based | Next reader and echoed grid |
| --- | --- | --- | --- | --- |
| No | Prompt | `1b5b39373b3575` | 6 | NEXT |
| Yes | Prompt | `1b5b39373b3575` | 12 | NEXT |
| No | After handoff | `01` | 0 | Flags followed by NEXT |
| Yes | After handoff | `1b5b39373b3575` | 6 | Flags followed by NEXT |

Compare the last two rows. The controller withheld the genuine reply until Ink exited. Only the earlier copy differed. The active flags control changed from 0 to 1. The host encoded Ctrl+A differently and the subscriber still reported the same event. The earlier frame had entered the PTY before the application even existed. The experiment establishes an effect on negotiation without identifying which internal read consumed it. Both later readers confirmed canonical mode and echo before release. Each read the genuine `ESC[?0u` before `NEXT` and the grid showed `^[[?0uNEXT`. No kernel flush separated the readers. The stderr pipe received a cursor-show sequence even though the application wrote the picker to stdout. All cases restored entry flags.

| Observed interval, milliseconds | Direct | Local SSH |
| --- | --- | --- |
| Launch to observed query | 178.7–199.0 | 183.2–193.3 |
| Relay to display write | 0.013–0.019 | 0.556–0.811 |
| Display write to observed flags | 0.206–0.249 | 0.157–0.218 |
| Launch to observed frame text | 186.2–205.9 | 189.9–200.3 |
| Launch to first positive screen sample, upper bound | 220.7–243.0 | 223.2–234.2 |

These are individual observations under instrumentation. Times include scheduling. First pixels could have appeared earlier. A real 1,648–1,674 ms **controller hold** followed prompt host responses in the late arms, including deliberate observation and key delivery time. The socket pair has no wide-area delay. The [send-key control](https://sw.kovidgoyal.net/kitty/remote-control/) asked the host to encode synthetic events. The raw bytes were independently read before forwarding. Physical keyboard layout, focus routing and hardware remain unmeasured. Both window and PTY are private. We retained the fixture output, synthesised key bytes and sampled counts without screenshots or paths.

The [WezTerm comparison](https://github.com/promptctl/terminal-capabilities/tree/0620b05dee5efc16f881b160009d8c42885ffd58/research) already distinguished an open synchronized frame, PTY echo and a clean hook. In this second engine each echoed answer also moved visible content by six columns. No synchronized frame was deliberately held here. B4–5 and C2.3, C2.5 and C3.3–4 need evidence **before** dispatch about buffered input, echo and who will own eventual replies. Current mode can help explain observed encoding, but a successful return cannot attribute the answer or certify later safety. Record caller time, relay delay, mode readback, first screen observation and successor input separately.

### Reproduction

```sh
python3 -I research/foundations/input/read.py research/foundations/input/E31c.json
python3 -B -m unittest discover -s research/foundations/input
mkdir ink-fixture
git archive 0620b05dee5efc16f881b160009d8c42885ffd58:research/ink | tar xf - -C ink-fixture
npm ci --ignore-scripts --prefix ink-fixture
uv run --no-project --with pyobjc-framework-Quartz==13.1 --with asyncssh==2.24.2 --with cryptography==51.0.1 --with pillow==13.0.0 python -I research/foundations/input/collect.py /path/to/kitty.app "$PWD/ink-fixture" > fresh.json
```

Fetch the field commit before extraction. Use Node 26.15.0, the [same private macOS setup](../colour/study.md#reproduction) and an idle keyboard. The [timed-out host](failed/host-timeout.json) returned no child record. The revised instrument isolated the successor from the SSH import and added a child deadline. See [M17.1c recorder](https://github.com/promptctl/terminal-capabilities/blob/5183d02fb45ed9301174c64cd277f80c9657fc6f/research/foundations/input/collect.py) and [M17.1d recorder](https://github.com/promptctl/terminal-capabilities/blob/8566d026cdda4110fc69c9b02293d13e52be3a80/research/foundations/input/collect.py) for the superseded paint controls.
