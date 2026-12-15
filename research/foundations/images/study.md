# An image acknowledgement and a visible placement

## Q10.1

What does protocol recognition tell a writer about a file on another machine and about the picture after redraw?

## M10.1

Run a real graphics-capable host on an isolated display. Compare a fixed synthetic marker inline, by an accessible temporary file, and by an unavailable reference. Use identical dimensions, data, image identifiers and build. Contrast a remote PTY with specified filesystem sharing and a real pane before and after redraw. Where the transport and host share a machine, explicitly change visibility and do not infer isolation from SSH.

Inspect acknowledgements and independent screen pixels against the known patch bounds. Check a plain fallback, resize, redraw, explicit deletion, following text and temporary-file cleanup. An accepted request might not yield a visible image, the reference might be resolved by a different process, or the proxy could lose data. Require a visible inline control, calibrated geometry and a cleared surface before interpreting absence. Reject failed launch, ambiguous surfaces and cleanup failure separately.

## F40

On kitty 0.51.1, an inline tile and a file both produced `OK` and a visible rectangle. Removing the file while keeping its name and request fixed changed the answer to `EBADF:Failed to read image file`. No tile appeared. Each row below used the same private macOS profile and the same 8 × 8 RGB source scaled to four by two cells. The [graphics specification](https://sw.kovidgoyal.net/kitty/graphics-protocol/) distinguishes the transport medium from placement.

| Path | Inline and shared file | Missing file | Response to the later cursor query |
| --- | --- | --- | --- |
| Direct | Both visible | No tile | Second |
| Local SSH with server PTY | Both visible | No tile | Second |
| tmux 3.8a, explicit passthrough | Both visible | No tile | **First** |

[Direct and SSH observations](E35a.json) finished in separate private hosts. The third host's refresh addressed a session where tmux required a client. Exclude that entire arm. The [replacement](E35b.json) selected the sole client. The reader checks the failed arm's identity and pairs only matching host configurations. Direct and SSH cleared scrollback while keeping the current screen. Only the pane received a client refresh. On all paths a real resize changed 80 × 24 to 90 × 26. The magenta bounding box followed the stripe origin and measured exactly 76 × 70 pixels with 5,280 magenta-dominant pixels at placement, after the refresh or scrollback action and after resize. No magenta remained after deletion. The grid kept `[tile] AFTER` at each observation. The reader distinguishes partial or misplaced colour from absence and a full placement.

[The SSH recorder](../channel.py) uses a private socket pair, fresh keys and a raw server PTY on the same machine. It carries the bytes and window changes, including acknowledgements back to the slave. It shares the filesystem. The negative deliberately removes the same file before sending its reference. We have no evidence about a separate machine's mount or network delays. The observation window includes a fixed wait. On the pane route only the graphics command was wrapped in tmux passthrough. A cursor reply cannot close that graphics request. A2, B1 and C5.2 need to distinguish reachability **at the resolver**, transfer, return path, visible placement and lifetime. A successful file run cannot support a recommendation for an unrelated remote pathname.

### Reproduction

```sh
python3 -I research/foundations/images/read.py research/foundations/images/E35a.json research/foundations/images/E35b.json
python3 -B -m unittest discover -s research/foundations/images
uv run --no-project --with pyobjc-framework-Quartz==13.1 --with asyncssh==2.24.2 --with cryptography==51.0.1 --with pillow==13.0.0 python -I research/foundations/images/collect.py /path/to/kitty.app > fresh.json
python3 -I research/foundations/images/read.py fresh.json
```

Use the [same signed build and permissions](../colour/study.md#reproduction). The [original recorder](https://github.com/promptctl/terminal-capabilities/blob/dd1bafc6f2c782e042fec43054db9711c695c792/research/foundations/images/collect.py) predates the client selector fix. The replacement used `--pane-only`. The record retains request parameters, file availability, source digest, response bytes and pixel measurements. Generate a file in the fresh temporary directory instead of reusing the original pathname. No files are written on another machine.
