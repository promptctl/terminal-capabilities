# C2.2 · Whose default colour is this?

The [registered comparison](C2.md#c22--defaults-and-the-current-frame) separates the reported defaults from the appearance of a particular cell. A renderer can use a pane sample while leaving the outer display unknown.

## What the records establish

**Detached pane.** In the fresh [E53](../evidence/E53.json) pair, tmux 3.8a on macOS 27.3 arm64 had zero attached clients. OSC 11 received no bytes with default styles. After both window styles read back as `bg=#123456`, the same request received `rgb:1212/3434/5656`. Both PTYs restored their input modes. The windows lasted 154.880 and 158.909 ms. Those durations include the wait after a reply. The detached fixture establishes that tmux could supply the answer. It leaves the separate contribution of each style unresolved.

The offline reproduction of [E01–03](../findings.md#f01) covers the original pair and E03's alternate `#abcdef` setting. That setting returned `abab/cdcd/efef`, ruling out a fixed answer across those configurations.

**Reversed cells.** In [E36](../foundations/colour/study.md#f41), kitty 0.51.1 directly and through tmux 3.8a reported the same OSC 10 foreground `e8e8/d8d8/c8c8` and OSC 11 background `1111/2222/3333`. In each path the five-cell patch changed from (21, 34, 50) to (229, 217, 202) under inverse video and back on reset. The adjacent plain patch stayed fixed. A child-side report cannot identify which process answered on the layered route. Neither those reports nor the Quartz samples determine transparency, physical display colour or perceived contrast.

**Missing samples.** On [E23b's kernel console](../foundations/linux/study.md#f28--kernel-console-follow-up) the cursor report at 3,7 agreed with the console memory header. Both OSC reads were silent in separate 250 ms windows. X and Y retained different attribute bytes, 4 and 7. This style observation survives both timeouts. Direct GNOME Terminal on [Ubuntu 24.04](../foundations/linux/evidence/ubuntu-24.04/E23.json) and [26.04](../foundations/linux/evidence/ubuntu-26.04/E23.json), and the latter through tmux, returned a cursor report at 1,1, all-zero foreground components and all-`ffff` background components. Several conditions changed between the graphical and console runs. The comparison isolates no single cause.

## Check the package

The [session tests](../../test/theme.test.mjs) replay the raw replies. They check each selector, generation, route position and host-supplied responder. The detached fixture supplies hop zero explicitly. In E36 the default read slot is zero and responder identity stays unknown. A separate controlled exchange assigns hop one to a foreground response. Reordered replies retain their own precision and timing. The input owner gets the duplicate and late frames. Theme and attachment changes invalidate current samples while earlier views retain their readings.

The test clock advances 9 ms per E36 response. This is a simulated interval between the host committing the query and accepting the reply. The retained `end_ns` and Linux `elapsed_ns` values measure complete observation windows. Using either as the instant of arrival would invent a latency measurement.

Replay from the repository root with the independent readers, then compare the built package.

```sh
for id in E01 E02 E03 E53; do python3 -IB research/replay.py "research/evidence/$id.json"; done
python3 -B research/test_replay.py
python3 -IB research/foundations/catalogue.py colour linux --details --tests
npm run build && node --test test/theme.test.mjs
```

For a fresh detached pair use `python3 -IB research/capture.py > fresh.json` in a checkout with tmux and a new output path. Check it with `python3 -IB research/replay.py fresh.json`. The [surface](../foundations/colour/study.md#reproduction) and [Linux](../foundations/linux/study.md) procedures require their own hosts.
