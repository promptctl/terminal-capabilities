# Colour at the responder and at the display

## Q18.1

Can a foreground, background or palette reply predict the colour of a specific rendered cell?

## M18.1

Use a real display and sample default foreground, background, explicit underline, neighbouring plain text and the next reset cell. Compare direct output and a private pane. Keep the build and workload fixed and change only inverse video or one palette entry. Record requests, timed replies and the responder boundary. Compare returned sample values with the pixels of independently calibrated patches.

Two explanations compete. The reported colour may track the visible patch or describe an earlier default independent of per-cell presentation. Require a visible positive patch, a nearby negative, matched geometry, following text and restoration. Exclude missing windows or failed colour calibration. Treat silence separately from a black sample, and identify any quantisation. Pixel differences alone cannot establish readability.

## M18.1b

In the [pilot](failed/cursor-window.json), OSC 11 had no reply during the first 200 ms and the next read did not pass the cursor-only check. Distinguish a delayed colour report from a missing one. Open with a known cursor position and preserve each window’s full transcript of recognised response types, including a colour report that arrived in a later window. Give the initial visible surface time to initialise. Match by the response selector. Reject extra or ambiguous responses when assigning a specific sample. Compare the same normal, reversed and reset cells directly and under tmux. Retain the pixel histogram counts independently of what the responder says.

## M18.1c

The [second pilot](failed/no-stripe.json) resolved the reply controls but failed to identify a reference stripe. Move capture to the process launching the private window as in M13.1c. Check the stripe against its background by position, size and colour difference. The window must contain exactly 80 columns at baseline. Require a visible following text patch compared with a blank patch and compare the reset with the initial row. The screen observer may report different RGB coordinates from the protocol. Preserve the actual values.

## F41

On macOS 27.3 arm64, kitty 0.51.1 directly and behind tmux 3.8a both returned the defaults `e8e8/d8d8/c8c8` and `1111/2222/3333` in all three steps. The [record](E36.json) retains the answer at the child. On the pane route that observation cannot identify which process resolved the default. Each read waited for the entire window. The recorded end includes that wait.

| Five-cell patch | Ordinary | Reversed | Reset |
| --- | --- | --- | --- |
| Target, both paths | 21,34,50 | 229,217,202 | 21,34,50 |
| Unstyled neighbour and post-underline blank | 21,34,50 | 21,34,50 | 21,34,50 |
| Permanently reversed control | 229,217,202 | 229,217,202 | 229,217,202 |
| Red-dominant underline pixels | 190 | 190 | 190 |

Each uniform patch covered 3,325 pixels. The five following characters broke that uniformity in all six frames. The cursor reached row 2 column 31, and both children restored terminal settings. Quartz sampled the configured green stripe as 110,236,78. The initial green-minus-red cutoff of 165 would have rejected this working surface too. The recorder now checks a difference over 110, the expected cell count and patch geometry. These screen coordinates cannot identify a colour transform, depth loss or human legibility. The experiment establishes that the same defaults accompanied **opposite effective backgrounds** in a single row. For A2, A5 and C4.1–2, keep the responder sample and its time. Apply the writer’s active style to a specific span before using that sample to choose contrast. Check underline colour and cleanup independently.

### Reproduction

```sh
python3 -I research/foundations/colour/read.py research/foundations/colour/E36.json
python3 -B -m unittest discover -s research/foundations/colour
uv run --no-project --with pyobjc-framework-Quartz==13.1 --with pillow==13.0.0 python -I research/foundations/colour/collect.py /path/to/kitty.app > fresh.json
```

The [private host recorder](../surface.py) needs screen access for its own window. Use the [signed macOS build](https://github.com/kovidgoyal/kitty/releases/download/v0.51.1/kitty-0.51.1.dmg) with disk image SHA-256 `7a1c492103d7e5ff825351bdda1833bdf6f95d33da9e1ae22e52f61cc5ec013e`. The record identifies the executable and profile. The private Unix control socket, single window, temporary home and transient capture files are removed after each run. The study uses no external clipboard or global settings.
