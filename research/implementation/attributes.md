# C4.1 and C4.2 · What survives colour translation and selective resets?

## Q03.1 and Q18.1 · M03.2

An editor needs to know whether two diagnostic swatches stay distinct and whether an underline can change the following word. This comparison measures stored attributes. [F41](../foundations/colour/study.md#f41) measures a different boundary, where visible colour can change while the reported defaults stay fixed.

**Prediction.** Both direct RGB swatches should retain their exact components. After explicit translation they should occupy one palette index. Each style should change only its requested attribute and a selective reset should leave the original foreground and background intact. A distinct translated pair, a transformed style, an extra inverse flag or an affected following letter contradicts the corresponding prediction. Preserve failures of an operation as outcomes when the controls hold.

**Intervention.** Send one fixed synthetic row to each of two fresh 80 × 24 `@xterm/headless` 6.0.0 terminals with the proposed buffer API enabled. The direct arm passes the bytes unchanged. The development translator replaces only foreground SGR 38;2 triples by the nearest entry in the six-level xterm colour cube (0, 95, 135, 175, 215, 255 per component). Use RGB (94,135,175) and (96,135,175) on a constant background. Both should reach index 67. Include basic and indexed foreground/background pairs and default neighbours. Preserve input and delivered hex for both arms. This intervention models a known conversion, without attributing it to any installed multiplexer.

**Attributes.** On a fixed yellow foreground and blue background, alternate each marked letter with a following letter after its selective reset. Compare bold and faint separately with reset 22, italic with 23, inverse with 27, strike with 29, overline with 55 and single, curly, dotted and dashed underline with 24. In a separate curly span set a red underline with 58, reset its colour alone with 59, then remove the line with 24. Expect the colour to return to the foreground while the line remains curly. Finish with SGR 0 and ordinary text.

**Observer and controls.** After each write callback read the complete row, cursor and each marked cell's text, foreground, background, effective underline colour, underline style and six attribute flags. Record colour mode alongside value. Require both routes, matching geometry, exact stimuli and transformation, complete markers, plain negatives, a working basic and indexed control, the coloured baseline and clean final text. Reject a missing control, invalid record or failed disposal. Dispose both private parsers even on failure. Retain UTC, Node and parser versions, recorder and lock digests, elapsed monotonic intervals and disposal. These observations establish neither a displayed hue nor legibility.

Register E54 for this comparison. Challenge the offline interpretation by changing a target cell with controls intact, then corrupt a control while preserving the apparent success. Keep capture and interpretation independent of the detection library.

## E54 · Stored colours and resets

The [capture](../evidence/E54.json) used Node v26.15.0 on Darwin 27.3.0 arm64. Both parsers completed the 33-cell row and were disposed. The basic pair A (1 on 4), indexed pair X (196 on 17), plain neighbours and coloured baseline passed on both paths.

| Markers | Direct | Development translator |
| --- | --- | --- |
| R, T on background 17 | RGB `#5e87af`, `#6087af` | Index 67 twice |
| B, F, I, V, S, O | Each requested flag alone | Same |
| U, C, D, H | Styles 1, 3, 4, 5 respectively | Same |
| K, L after colour change and reset | Curly with RGB `#ff0000`, then curly with RGB `#ffffff` | Same |
| Lowercase following letters | No flags or underline, foreground 3 on 4 | Same |
| END | Default colours and attributes | Same |

The identical requests for R and T reached the parser as different bytes across routes. Only the development translator collapsed the pair. A caller would need to know about that conversion before choosing two swatches that rely on distinct RGB values.

**SGR 59 contradicted the prediction on both paths.** The untreated curly C reported default underline colour mode with value 3. At L the getter reported RGB white while foreground 3 and background 4 remained intact. SGR 24 then cleared the line at l. The bundled 6.0.0 source map (`lib-headless/xterm-headless.js.map`) offers a mechanism. In `InputHandler.ts` the reset assigns −1, which the underline colour setter in `AttributeData.ts` masks to the RGB mode and all colour bits set. These are observations of parser state only. Appearance, contrast and behaviour in an installed multiplexer remain unmeasured here.

## Replay and challenge

From the repository root, the [reader](attributes_read.py) and [counterexamples](test_attributes.py) use only Python's standard library and the checked-in files.

```sh
python3 -IB research/implementation/attributes_read.py research/evidence/E54.json
python3 -B -m unittest discover -s research/implementation -p test_attributes.py
```

Changing T to index 68 removes the collision. Restoring C's line colour at L reverses the reset result. Removing red at K leaves that reset unmeasured. An extra inverse flag or a leaking reset changes the reported outcome. Corrupting the plain neighbour, delivered bytes or cleanup invalidates the comparison.

For a fresh capture in a clean checkout, install the locked observer and run the [collector](../display/attributes.mjs). Retain the new run under its own evidence ID.

```sh
npm ci --prefix research/display --ignore-scripts
node research/display/attributes.mjs > fresh-attributes.json
python3 -IB research/implementation/attributes_read.py fresh-attributes.json
```
