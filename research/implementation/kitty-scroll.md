# Does a Kitty preview follow a scrolling line?

## Q10.1 · M10.3 · E73 registration

A viewer deciding whether to replace a text preview needs to know if the picture moves with its label. [F40](../foundations/images/study.md) compared repaint or scrollback clearing, resize and deletion. Here test an actual one-line scroll. A response to an in-band query can precede any visible placement. Predict that asking the terminal to suppress replies with `q=2` will remove both image responses while the painted tile still tracks the text and disappears on deletion. A return under suppression or a displaced, absent or surviving tile with intact controls would contradict that prediction.

Use Kitty 0.51.1 (binary SHA-256 `5624c8414b0972f89cf280c51b5dceedd4e026f7d5032b58683368f90e49dc1b`) on macOS with the [F40 profile](../foundations/surface.py), an isolated home, a new process, private socket, direct foreground raw PTY and 80 × 24 grid. Capture only that process's single visible window. The [collector](kitty_scroll.py) runs the same sequence first normally and then with native quiet mode for the query and placement. No relays, file references or deliberate loss on the PTY.

1. Clear the display, draw the ten-cell green calibration stripe and write `[tile]` at row 7. Send a one-pixel in-band query with ID 72 at row 3 column 5. Expect no magenta.
2. Transmit and display the F40 8 × 8 RGB magenta tile as ID 73 at that position, spanning four columns and two rows.
3. Send CSI S to scroll up one line. Repaint only the stripe lost off the top. Require the label at row 6. Check the tile independently at row 2 column 5.
4. Delete ID 73 and write `AFTER` on row 8. Measure any residual colour before clearing or closing the host.

After a one-second warmup, collect 450 ms of raw PTY input after each write including a cursor request. Retain outgoing bytes, replies, window end and observation duration in monotonic nanoseconds. These are elapsed durations, never reply arrival times. Require the expected cursor response in either order with at most one correctly addressed image frame. Report missing image responses as silence in this window. Compare the host's text grid with calibrated Quartz pixels. As in F40, count pixels with min(red, blue) minus green above 100 and require the exact box at 95–100% coverage for a full tile. Keep misplaced or partial colour distinct from absence.

Reject unmatched input, a failed ordinary placement control, residual colour before transfer, broken stripe, wrong label or following output, failed foreground ownership, restoration, host exit or temporary-directory cleanup. Check the reader on a copy with the tile stuck at its old location after a real text scroll, then on a copy with broken text movement despite the apparent image success. Keep protocol responses independent of pixel results. A host can supply the selected operation and quiet setting before writing. The actual paint, movement and deletion require separate evidence.

## E73 excluded · M10.3b for E73b

[The pilot](../evidence/E73.json) at [2120e05](https://github.com/promptctl/terminal-capabilities/commit/2120e0594cbb5db73717d18ca9aaa5ebd16b6869) returned the warmup cursor reply. The first screenshot had no green stripe. Green minus red reached only 13, like the [F36 display pilot](../foundations/input/study.md). The failed screenshot prevented retention of that step's query bytes. The child restored the PTY and the host exited with status 0. The failed run lacks the directory removal check. Exclude the whole arm.

Use F36's four-second readiness check before the first query. Send the stripe once, retain missing times and wait 40 ms between startup samples until it appears on an otherwise blank surface. Fail on wrong dimensions, contamination or expiry. Retain each request and reply before measuring the display. The comparison itself keeps the same bytes, 450 ms windows, single screenshots and colour thresholds.

## E73b excluded · M10.3c for E73c

[The second trial](../evidence/E73b.json) used [b910a70](https://github.com/promptctl/terminal-capabilities/commit/b910a70aaeae7e7dc4d3bbb00ca408e3324414a2) and overlapped a separate private Kitty trial. The last quiet screenshot retained 5,280 magenta pixels after deletion, even though the grid contained `AFTER`. That could reflect actual persistence or a screenshot of the preceding frame. An unchanged reference stripe cannot distinguish them. Preserve this contrary observation and exclude the run from the isolated comparison. Both PTY restoration and temporary-directory removal passed.

Run one private Kitty at a time. After each operation paint a witness cell in column 1 of row 15, saving and restoring the cursor. Alternate red at query and scroll with blue at placement and deletion. Check that the expected channel at the cell centre exceeds both others by more than 100 before interpreting any image result. A stale frame is a failed control. Retain any surviving tile with the current marker as evidence of persistence at the sampled time. Keep all other M10.3b controls and timing.

## E73c excluded · M10.3d for E73d

[The isolated trial](../evidence/E73c.json) used [0766ae7](https://github.com/promptctl/terminal-capabilities/commit/0766ae7801f437307b8dc3b661f9ca25d5e4e76d). All eight text grids matched and no Quartz capture showed the requested row 15 marker. The marker stayed near the background (21, 34, 50). The [reader](kitty_scroll_read.py) rejected the first sample. This invalidates a claim of image absence based on those screenshots. Both PTY restoration and temporary-directory removal passed.

Keep M10.3c's stimuli, controls and timing. Add a second raster observer to distinguish the rendered frame from the desktop capture. Use the signed build's `kitten @ screenshot` on the same private socket to save the active Kitty OS window as PNG in the private directory. Sample this first, remove it, then sample that process's single Quartz window. Calibrate each raster independently with the same thresholds. Require blank startup, each alternating witness and normal placement for a raster series. A failed witness or missing stripe withdraws that series only. Reject the comparison if neither observer passes. Keep both sets of measurements and report any disagreement. A valid private PNG without a valid Quartz series establishes the Kitty renderer's output only. The additional screenshot request may itself trigger a repaint.
