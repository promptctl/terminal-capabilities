# Caller supplied grid width strategy

`widthStrategy` stores exact text observations for one named grid and starting row. Each observation can include a caller's `cells` value, a measured post-text CPR cursor, and a cursor after the next printable cell. It copies and freezes input metadata and observations. `lookup({grid,row,column,text})` returns the exact recorded observation or `null`. An unrecorded grid, row, text or column stays unknown. A caller changes strategies by constructing a new snapshot with its own provider and revision. Unicode version may be `null` when unknown.

The result preserves advance and cursor state as separate facts. In E56a, the direct kitty route reported the flag at row 6, column 5 after starting at row 5, column 80, while kitty through tmux reported row 5, column 81. The next printable moved to row 6, column 6 and row 6, column 2 respectively. Other samples also differed at the right edge. E51 independently records kitty at column 1 on the next row and tmux at column 81 while wrap is pending, with the same subsequent row and column 2 after printing. Callers can retain these cursor observations without treating a pending-wrap cursor as a cell count.

E56b measured xterm-headless 6.0.0 on an 80 × 24 grid with Unicode version 6. DECRQM 2027 returned status 0. At column 1, x, combining e plus acute, middle dot and both heart variants ended at column 2. 中, the flag and the technologist sequence ended at column 3. At column 80, one-cell subjects reported column 81 on row 5 before the sentinel moved to column 2 of row 6. 中 ended at row 6 column 3, while the flag and ZWJ sequence ended at row 6 column 2. E07's headless sample measured one cell for combining e plus acute and the emoji heart, and two for 中, flag and technologist sequence. These are cursor advances on named grids. They do not establish segmentation, glyph coverage, fallback font behavior or visible appearance.

## Replay and collection

From the repository root, replay the saved E56b cursor record and its broken-control and changed-outcome examples with:

```sh
python3 -B research/implementation/width_read.py research/evidence/E56b.json
python3 -B research/implementation/test_width.py
```

Run the public API tests with the local build.

```sh
node --test test/width.test.mjs
```

Fresh direct and pane observations use the private fixture:

```sh
python3 -IB research/implementation/advance.py /Applications/kitty.app > fresh-advance.json
```

The named xterm.js provider capture is:

```sh
node research/display/width.mjs fresh-width.json
```

The collectors require their registered local endpoints. The saved fixtures and public tests replay offline. Cursor reports are kept as raw coordinates, including columns beyond the grid width.
