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
