# C3.1 · Which grid can the writer use?

## Q16.1 · M16.4

An editor may open its controlling terminal for input and draw on a different descriptor. After a split, laying out the next row for the wrong grid can wrap text. [F31](../foundations/browser/study.md) separates the widget from a delayed backend. [F32](../foundations/transport/study.md) had matching controlling and writer PTYs where both existed. Change that condition here.

**Prediction.** The last reachable cell and CSI 18 t reply will follow the widget even while the writer PTY is stale. Moving the writer to the new size should leave the controlling terminal unchanged. CSI 14 t and CSI 16 t should describe the widget text area and one cell respectively. A different reply, silence, non-integral ratio or mismatch against independently measured dimensions counts against that prediction. A zero pixel field supplies no usable extent.

**Setup.** Use a new Python session and two private PTYs. Acquire a 37 × 11 controlling slave and reopen it through `/dev/tty`. Use the other slave for synthetic terminal traffic in raw mode. Give it zero pixel fields. Connect only its master to a fresh xterm.js 6.0.0 widget at device scale 1 in a private headless Chrome page, with the three window reports enabled. Start the writer and widget at 64 × 16. Resize just the widget to 80 × 21, then propagate the same change to the writer. Record the child and browser versions, digests, effective sizes, ownership, ordered byte exchanges and monotonic times.

**Compare.** At each stage clear the disposable display, put a single marker at an out-of-range cursor position clamped to the bottom right and request CPR and CSI 14, 16 and 18 t. Compare the marker's actual buffer coordinates, the widget dimensions, the CSS text area and the returned bytes delivered to the slave. Keep rows before columns and height before width on the wire. A completed widget write bounds parser observation. Bound PTY reads separately. A working cursor response controls the return path. Keep missing or different window reports as outcomes.

**Controls.** Check foreground ownership, distinct devices, exact stimuli, both directions of the relay, a unique marker with a blank neighbour and a stable controlling grid. Restore slave settings, close descriptors and dispose the widget and browser. An invalid control or failed cleanup excludes the comparison. On copies change a valid report without moving the marker, then break the marker or return path while preserving the reported size. Preserve any failed attempts separately. Register E58 for the first run.

**Other recipients.** Replay E26 and E27a–c for widget propagation, pipe, pane and client differences. Check [F53](B7.3.md) E48b for native and WSL host changes, both editor grids and the independent spacing estimate. Remove or clip a marker while retaining a verified CSI 18 t report. A failed visual control withdraws only the estimate. Keep outer pixels, CSS pixels, PTY declarations and reported dimensions attached to their respective observers.

## M16.4b · Disposal after the last verified read

The [E58 pilot](../evidence/E58.json) at `ef6f053` closed both PTYs and Chrome but failed the exact settings check after `TCSANOW`. Exclude it. On Darwin, entering canonical mode can leave PENDIN set, as in [F21](../findings.md#f21). The pilot lacked the masks needed to identify that cause.

Register E58b with the same stimulus, predictions and controls. After the final return read use the existing [F31 backend](../foundations/browser/backend.py)'s `TCSAFLUSH` disposal on the private slave. Preserve the local flag words and still require exact equality across all settings. No application shares this disposable input. CPR controls reply delivery. Keep its actual column separately, including a possible pending-wrap position beyond the marker, and derive the occupied cell from the buffer.

## E58b · The writer can lag a resize

The [revised run](../evidence/E58b.json) used Darwin 27.3.0 arm64, Node v26.15.0, Python 3.15.3, Chrome 159.0.8154.59 and Playwright Core 1.66.0. Both PTYs closed, all settings matched (local flags 1483 before and after), the child exited zero and the widget and browser were disposed. Each size below is width × height. The controlling device stayed at 37 × 11. Both PTYs reported zero pixels throughout.

| Stage | Writer cells | Marker and CSI 18 t | CPR column, row | CSS area and CSI 14 t | CSI 16 t |
| --- | --- | --- | --- | --- | --- |
| Initial | 64 × 16 | 64 × 16 | 65, 16 | 615 × 288 | 10 × 18 |
| Widget changed | 64 × 16 | 80 × 21 | 81, 21 | 768 × 378 | 10 × 18 |
| Writer updated | 80 × 21 | 80 × 21 | 81, 21 | 768 × 378 | 10 × 18 |

The final occupied cell agreed with the character report in every stage. Two tempting shortcuts failed. Printing the marker in the last column left the reported cursor one column beyond it. Multiplying the reported cell width by the columns predicted 640 or 800 pixels, wider than the observed text area. These measurements cover this widget at device scale one, with window reports explicitly enabled. Neither a different widget's defaults nor physical monitor dimensions follow.

The [offline reader](geometry_read.py) compares each direction of the exchange and reconstructs the marked grid from the buffer. On [copies](test_geometry.py), a report of 79 columns changed the comparison while the marker stayed at 80. Missing and zero pixel replies left the grid usable. An extra marker or a broken return path invalidated the comparison. A clipped E48b marker withdrew the visual estimate and retained the verified 81 × 34 report.

## Other recipients and caller check

* E26 also kept the writer at 64 × 16 while its widget reached 80 × 21. Its cursor probe omitted the last-column print. Keep the two stimuli distinct.
* In E27b tmux's split produced a 40 × 24 pane on an 80 × 24 client. The writer PTY supplied 640 × 768 pixels and the client supplied zeros. In E27c Zellij left 22 of 24 rows and 26 of 28 after resize. E27a's SSH pipe had neither a writer grid nor a controlling terminal.
* In E48b all sixteen verified reports matched the corresponding child and independent writer grids. The Windows Terminal, ConEmu and WezTerm pairs changed together. For the same outer sizes VS Code changed from 114 to 92 columns locally and 81 to 59 remotely. F53's horizontal spacing estimates were 114.30 to 92.26 and 81.17 to 59.13 respectively. The unpaired console window supplies no visual grid.

The [public comparison](../../test/geometry.test.mjs) passes the measured replies through the host dispatcher and supplies dimensions to the session by source and hop. `readGeometry(view, at)` keeps the supplied observations separate from each positive reported extent. `view.read(query, at)` retains the raw dimensions, source, generation and any declared responder and probe times, including zero pixel reports. A renderer can lay out a pane from its writer grid while its host uses the outer widget separately. `session.resize(samples, at)` replaces that hop's samples and retires its pending and saved cursor and window reports. Unrelated modes and other recipients remain current. `invalidate('resize')` clears all sizes on this attachment when the caller has no finer location.

## Reproduce

From the repository root, replay the retained comparisons without launching a terminal.

```sh
python3 -IB research/implementation/geometry_read.py research/evidence/E58b.json
python3 -B -m unittest discover -s research/implementation -p test_geometry.py
python3 -IB research/foundations/browser/read.py research/foundations/browser/E26.json
python3 -IB research/foundations/transport/read.py research/foundations/transport/{container,clicks,E27a,E27b,E27c}.json
python3 -IB research/implementation/windows_read.py research/evidence/E48b.json
```

For a fresh observation on a POSIX host with Chrome, Python 3 and Node, use the [widget](../display/geometry.mjs) and [PTY child](../display/geometry.py) from a clean checkout. Save the result under a new evidence ID.

```sh
npm ci --prefix research/display --ignore-scripts
node research/display/geometry.mjs > fresh-geometry.json
python3 -IB research/implementation/geometry_read.py fresh-geometry.json
```
