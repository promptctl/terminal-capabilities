# Warp in a disposable Mac desktop

[Q13.1 and M13.6](../../comparisons.md#q131--m136) extend [the four E22 pairs](../../foundations/macos/study.md) to a fifth host. The [earlier launch](../../foundations/macos/failed/not-frontmost.json) timed out. [E45](../../evidence/E45.json) used the same signed Warp executable, a different OS build and a shell already at a prompt. Multiple conditions changed. We cannot identify why the original child never reported ready.

## What arrived

The child knew its terminal description, foreground process group, grid and intended bytes. A separate controller checked the Warp ancestor, frontmost application, unique window and actual paint. The private tmux client also let the child capture the bytes leaving the pane. The renderer could not have known those effects from the application version.

| E45 path | Grid | Mode 2004 before and after | Mode 2026 | First restore, then fixture reset |
| --- | --- | --- | --- | --- |
| Warp block, `xterm-256color` | 106 × 44 | No bytes either time | Reset | No local flag change, full termios restored |
| Private tmux 3.8a, `tmux-256color` | 106 × 44 | Reset both times | Reset | PENDIN differed, full termios restored |

Each read targeted 160 ms. Actual elapsed times for the two silent reads were 169 and 230 ms. The child saw all positive replies within 0.5 ms in this trial. No inference about paste delivery or synchronized painting follows from those reports. Of the historical direct controls, Terminal.app was silent on both modes and iTerm2, Ghostty and WezTerm reported both reset. Every pane reported both reset. The pane answers describe the pane.

All ten routes returned row 3 column 7 on demand, then row 1 columns 2, 3 and 3 after A, 界 and 🙂 at home, and row 8 column 1 after the patch. All restored termios after cleanup. Every tmux client frame associated `there` with the synthetic target. E45 retained the escaped copy and visible URL too. Neither route showed a green bar before the operation. Both gained a solid 144 × 29 pixel bar. This confirms marked output reached the Warp window. Only the earlier WezTerm setup intercepted activation. No Warp click, URL launch or underline comparison was attempted.

## Setup observations

- The private startup script did not run during first-launch onboarding. Choosing **Skip** and **Skip for now** without signing in reached it. The script was a placeholder and received shell initialization text. Its exit left a shell startup error. For the actual measurement we used the completed guest profile with `/bin/zsh`.
- A keyboard shortcut remained active during an initial command entry. The unique window check failed before the launch marker. We terminated that private process, cleared modifiers on emitted keys and closed the extra window after relaunch.
- The [first paired capture](clipped.json) excluded the top 80 pixels to hide the green window button. This clipped the pane bar at the mask edge to 144 × 14. The reader withdraws that surface while retaining the replies. For E45 we changed only the mask to the 160 × 64 button area and used a fresh tab. Substituting `(0, 0, image.width, 80)` for `(0, 0, 160, 64)` in [the recorder](guest.py) reconstructs the earlier digest. Both trials passed the ordinary block cursor control, so the conditional alternate screen arm did not run.

## Replay and fresh measurement

```sh
python3 -IB research/implementation/warp/warp_read.py research/evidence/E45.json
python3 -B research/implementation/warp/test_warp.py
```

The [offline reader](warp_read.py) applies the E22 reader to all five pairs. Empty reply strings mean timed silence. A null surface means an unverified marker. The [challenges](test_warp.py) change a target and a mode reply, truncate a read and break ownership, cleanup and pixel controls.

We used Tart 2.41.1 on macOS 27.3 (26C60) arm64. Clone `ghcr.io/cirruslabs/macos-sequoia-base@sha256:eee659985b01e4df2a6c0754bd8d25e54969933c43fdcd4edef8bea337b3d354` to a new disposable name with `TART_NO_AUTO_PRUNE=1`. Start `tart run --no-graphics --no-clipboard --no-audio "$guest"`. Use `tart exec -i` to provision that guest alone. Measurements need a logged-in guest desktop, screen capture and accessibility access. Use a US input source with Warp as the sole active window. The guest was macOS 15.7.7 (24G720) arm64 with Python 3.14.8 and zsh 5.9.

1. In the guest create `/tmp/tc-warp` and work there. Copy [child.py](../../foundations/macos/child.py) unchanged and [guest.py](guest.py) into it. Use `python3 -m venv .venv` and `.venv/bin/python -m pip install pillow==13.0.0 pyobjc-framework-Quartz==13.1`. Copy Warp.app from the read-only [disk image](https://releases.warp.dev/stable/v0.2026.12.09.08.19.stable_01/Warp.dmg) with SHA-256 `727a732973121f3d23c1c766b73418e5290ac00672eb95201cfbf087799d0c94`. Verify `codesign --verify --deep --strict Warp.app`. E45 records the Developer ID team, bundle, code hash, version and executable digest.
2. Provide `/tmp/tc-warp/tmux`. We fetched Homebrew bottles with `brew fetch tmux --deps --force-bottle` and unpacked tmux, libevent, ncurses, utf8proc and jemalloc under `tools`. The wrapper set `DYLD_LIBRARY_PATH` to the extracted library directories and `TERMINFO` to `tools/ncurses/6.6/share/terminfo` by absolute path before invoking tmux 3.8a, SHA-256 `281bce46fb0378588d90dafa57aeefcc0c9bd3ef45a326d3e0371709d7d5c75f`. The child disables the status line and adds `hyperlinks:usstyle` for this private server.
3. In a guest shell use the following launch. Choose the dark theme, skip account creation and wait for a normal empty prompt. The collector emits `/tmp/tc-warp/run` as keystrokes. Run `.venv/bin/python -IB guest.py block > block.json` in a **separate guest control shell**. Each trial requires a fresh output directory name. Use `alternate` only if the registered cursor control fails.

```sh
mkdir -p pilot/.config/warp-terminal
printf '[session]\nstartup_shell_override = "/bin/zsh"\n[privacy]\ntelemetry_enabled = false\n' > pilot/.config/warp-terminal/settings.toml
export HOME="$PWD/pilot" CFFIXED_USER_HOME="$PWD/pilot" XDG_CONFIG_HOME="$PWD/pilot/.config"
export ZDOTDIR="$PWD/pilot" SHELL=/bin/zsh
Warp.app/Contents/MacOS/stable >pilot/active.log 2>&1 </dev/null &
echo "$!" > pilot/pid
wait "$!"
```

Retain only the JSON after inspecting its synthetic client frame. Keep identifiers, paths, app logs and screenshots private. Close the guest application, verify the test processes exited and stop and delete the named clone. In E45 the tmux client exited zero, its server was gone, Warp exited zero and no probe, interactive shell or Warp process remained. The VM run exited zero and the clone was absent from `tart list` at 10:48 UTC on 2026-12-15.
