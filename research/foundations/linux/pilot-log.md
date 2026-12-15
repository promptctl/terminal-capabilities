# Linux pilot and method revision log

## Scope and registration

The Linux method was registered in `study.md` by commit `bb64a9d` before the first collector run. The final collected records are the two files under `evidence/`; the exploratory attempts below are retained in the session's `.lit/linux/run1` through `.lit/linux/run6` scratch area and are not part of the published comparison. Exploratory runs were used to repair collector and control failures. The final interpretation uses only cases whose positive controls pass in the published records.

The GTK3 hyperlink event route, the screen-raster mode route, the event-loop settling step, and the real pointer-warp route were not all specified before exploratory trials. They were revisions in response to failed controls, not preregistered branches. This was method development, so the final contrast must be read as a targeted measurement of the named engine builds and fixtures, rather than as a preregistered broad terminal survey. No failed or unsupported application row was recast as a terminal negative.

## Pilot chronology and counterexamples

| Run | What the retained evidence showed | Correction and source revision |
| --- | --- | --- |
| `49431212804` | Both Ubuntu jobs produced zero child JSON records. Their raster artifacts showed the synthetic terminal surface, but no query result could be analyzed. | The child reached JSON serialization with canonical-mode `VMIN`/`VTIME` as `bytes`. A private `os.openpty()` counterexample reproduced `json.dumps(termios_summary(slave))` failing. Commit `342c9a8` normalized canonical and raw controls to integers; `test_probe.py` now preserves the private-PTY regression. |
| `49432671645` | Child records were present (8 cases on 24.04, 10 on 26.04), but the evidence reader crashed on a not-installed application row. The VTE control used `check_hyperlink_at`, unavailable in the installed GTK3 GI binding. The run also exposed a deprecated `get_text()` wrapper assertion. | Commit `df6516e` switched the GTK3 hyperlink query to documented `hyperlink_check_event(Gdk.Event)` and added the PTY regression test. Commit `5b44c55` made not-attempted reader rows safe to report and switched VTE text extraction to `get_text_format`. |
| `49433475955` | The reader completed and the VTE setting readback was false/true, but the text-buffer route did not reliably establish screen mode changes. | Commit `357ef00` changed mode checks to separate blue-main/gold-alternate/restored screenshots and pixel counts. |
| `49434371765` | The mode screenshot files were byte-identical because they were sampled before the GTK event loop processed each feed. | Commit `a1df430` pumps GTK after each transition before raster capture. |
| `49434970358` | The main/alternate/restored raster controls passed, but synthetic `Gdk.Event` objects returned no hyperlink target under either setting. | Commit `2fda4e6` replaced synthetic event construction with Xvfb pointer warps and captured real GTK motion events. The change was documented in `study.md` before the final hosted comparison. |
| `49435747162` | Both VTE builds showed the declared outcome: `allow_hyperlink=false` returned no target and `true` returned the controlled URL; the three screen-state raster controls passed. The reader also verified app paths independently and marked invalid cases. | These are the published E23 records. Artifacts and records were copied into the committed `evidence/` tree; two version-output redactions are described below. |

## Final controlled results and invalid attempts

The release-specific usable app cases are encoded in `read.py`'s retained replay contract:

- Ubuntu 24.04.5: `alacritty-direct`, `gnome-terminal-direct`, and `vte-policy`.
- Ubuntu 26.04.1: `alacritty-direct`, `gnome-terminal-direct`, `gnome-terminal-tmux`, `ptyxis-tmux`, and `vte-policy`.

The final records retain all other attempted rows. On both releases, Kitty's X window capture returned a monochrome 80-by-24 surface with no fixture pixels; its raster positive control fails. Konsole's target window was not found by the host observer, so input, resize and screenshot were not attempted. Alacritty under tmux had a child record but no matched host window/input observation. On 24.04, GNOME Terminal under tmux and Kitty under tmux had no sampled fixture pixels. On 26.04, Ptyxis direct delivered input and resize but lacked the cursor-position positive control and fixture pixels, so its query negatives are unusable. Ptyxis was unavailable in the installed 24.04 archive. These failures stay visible in E23 and are not counted as application behavior.

The desktop images were not full Ubuntu Desktop installations. Ubuntu's documented desktop-default sources are separately cited in `study.md`; the hosted runner's `update-alternatives` selection was Konsole on both releases and is recorded only as runner state. `/dev/tty0`, `/dev/tty1` and `/proc/consoles` were present, but no kernel virtual console was opened or written. No virtual-console behavior result was obtained.

## Final builds and tool digests

The E23 `packages` and `application_versions` fields retain the observed package builds. The key builds were GNOME Terminal 3.52.0 / VTE 0.76.0, Alacritty 0.13.2, Kitty 0.32.2 and Konsole 23.08.5 on Ubuntu 24.04.5; GNOME Terminal 3.58.0 / VTE 0.84.0, Alacritty 0.16.1, Kitty 0.45.0, Konsole 25.12.3 and Ptyxis 50.1 on Ubuntu 26.04.1. Ptyxis was not installed on 24.04.5. The full package inventory is in each E23 record.

The exact collector digests below are recorded in both final E23 files and verified against the checked-in source during offline replay:

| Collector | SHA-256 |
| --- | --- |
| `assemble.py` | `ec0bcab25a526a57625d12838b2c022116d6c5ca28374840628c443442c67af3` |
| `host_actions.py` | `dfd6d996a0f1b55f59809c11957f7df9def162923ae2d8307185c2b9089259de` |
| `probe.py` | `960ed5cd8864ed9fa988fe233e4044399a3542004c7a0efc8b0e41a191260464` |
| `profile_state.py` | `db23e69c7e7675bad7606faeeffc250b0cded9d64c847b21dc3d325cea44702a` |
| `run.sh` | `6aabef935efb929f670be7cbc7cdab7818038eb1272d2eb7e394451d4dd4af35` |
| `vte_policy.py` | `f318b7cac6f0d52b6e3ac7a0b4c7785945de6d65ab2da23488e9bae8d89499ae` |

The reader and tests are support tools rather than collector inputs. Their exact checked-in digests are `read.py` `14dd866900a189c432112000089a1fdc98aafac9cbbd3efcba09e7288685d2dd`, `test_probe.py` `8bef79c70cbadd8679c5e257cf17b109ceaca0aea42b9b8c4adffb2e5da1517c`, and `test_read.py` `02143b59bae27b8930df9527069bba4e2dca46258d211230c550df131019d4a8`.

## Publication redactions and replay

The published E23 JSON removes the public author-name suffix from Kitty's version string while retaining its version and distro package. Ubuntu 26.04's first Konsole version-output line contained a transient thread-pointer address; the address was removed and the exact package build retained. Each E23 has a `publication_redactions` array recording applicable edits. A scan found no home-directory paths, usernames, hostnames, private session/socket names or remaining pointer addresses. PNGs contain only pixel/color chunks and no EXIF, timestamp, text or location chunks. Failed-case screenshots remain included where E23 references them, so the reader can verify the failure evidence as well as the positive controls.

From the repository root, challenge the committed records with:

```sh
python3 -I research/foundations/linux/read.py --retained research/foundations/linux/evidence/ubuntu-24.04/E23.json
python3 -I research/foundations/linux/read.py --retained research/foundations/linux/evidence/ubuntu-26.04/E23.json
python3 -B -m unittest discover -s research/foundations/linux -p 'test_*.py'
```

Retained replay exits zero only when the declared release-specific positive cases, source digests and referenced screenshots pass; other attempts are still printed as invalid/control-failed. The default reader mode remains strict and exits nonzero for any failed case in a new study.
