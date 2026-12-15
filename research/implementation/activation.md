# C8.9 · Can a reader activate the mixed-client labels?

## Q08.1 · M08.5 · E66c

The [installed audience trial](C8.md) observes what reaches each terminal. A saved link on a cell cannot establish whether a person can see a label or whether clicking it reaches the intended handler. [E44](../evidence/E44.json) supplies the development input format. Use the newly packed E66b direct A and simultaneous tmux A and B streams for the retained comparison. Bind the record to the whole input digest, package archive and each client's exact bytes.

**Prediction.** Both installed recommendations (CLI and APP) retain a visible address on all three displays. Direct labels activate `https://example.org/study`. The shared plain form behind tmux reaches neither handler. For the independently linked REF row, only direct A and the link-enabled tmux A should activate. A wrong or absent target, additional callback or absent label ink contradicts the corresponding prediction when controls hold.

**Method.** Follow [F02](../findings.md#f02)'s cell clicks and [B6](B6.md)'s pre-hover sampling. Give each complete recipient history a fresh 80 × 24 xterm.js 6.0.0 widget in private headless Chrome. Disable network requests and use a local callback with no navigation or URL detection addon. Capture a blank crop and the same three-row crop from a browser screenshot after the write completes and before any hover. Preserve the red channel at scale one. Compare the occupied and blank cells of the bracketed labels and printed URLs. Record buffer text and the earlier parser's metadata separately from pixels and callbacks.

Move through a different row, then click the centre of each of the seven cells in `[there]` on CLI, APP and REF in order. Retain each point and all callback destinations. Use the direct reference as a working positive, both brackets as negatives, and the space after END as a blank neighbour. Check the grid, crop, row framing through FINISH, feature contrast, source cleanup, browser errors, navigation, disposal, versions, digests and monotonic intervals. A missing control invalidates the affected comparison. Change a legitimate client callback on a copy, then break a control while leaving apparent successes intact.

This measures the replayed client bytes at configured Chrome widgets. The PTYs supplied the histories. The observation cannot establish native desktop gestures, legibility or any visit to a destination.

## Reading the observations

The [offline reader](activation_read.py) uses [M08.3](audience_read.py) to check the source histories, identities, frame boundaries and teardown. It verifies each input digest before matching the three independent observations.

* `metadata.exact` counts the earlier parser's cells carrying the intended URI.
* `ink.label` and `ink.address` count cells with nonzero red in the screenshot, omitting the two boundary columns of pixels within each cell. The label spans five letters and the printed URL spans 25 characters. A dirty blank crop, missing END strokes or ink in the intervening space withdraws this measurement.
* `exact` counts letters whose individual clicks yielded the intended destination exactly once. `silent` counts letters with no callback. `other` includes wrong and duplicate destinations. An active bracket or a failed direct REF control invalidates the click comparison.

The [counterexamples](test_activation.py) change a client destination without changing paint or metadata, contaminate the baseline, remove a positive callback, activate a bracket and substitute another stream digest.

## Replay and fresh observation

Replay the saved files at the repository root using Python's standard library.

```sh
python3 -IB research/implementation/activation_read.py research/evidence/E66b.json research/evidence/E66c.json
python3 -B -m unittest discover -s research/implementation -p test_activation.py
```

For a fresh observer run use Chrome, Node and the [collector](../display/adopt-links.mjs) against the same source or a freshly collected M08.3 file. Save the new run under its own ID.

```sh
npm ci --prefix research/display --ignore-scripts
node research/display/adopt-links.mjs research/evidence/E66b.json > fresh-activation.json
python3 -IB research/implementation/activation_read.py research/evidence/E66b.json fresh-activation.json
python3 -IB research/implementation/test_activation.py research/evidence/E66b.json fresh-activation.json
```
