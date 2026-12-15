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
