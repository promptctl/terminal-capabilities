# Identify a path, then an operation

A program in a remote tmux pane may talk to tmux, through SSH, to a VS Code terminal on Windows. The answer to “which terminal?” can legitimately contain several names. Model the stream the application writes to, each known hop, and each destination. Write the path in **application-to-display order**. Replies travel in the other direction and may originate halfway.

## Evidence available before I/O

| Observation | What it establishes | Common trap |
| --- | --- | --- |
| Caller-supplied output handle, TTY status, size, input binding | Where this descriptor currently writes, possibly a grid size. Ask separately about stdout, stderr and input. | A PTY can feed a recorder or CI. A pipe can feed a pager. A controlling TTY can belong to a different target. |
| `TERM` | A profile selected by a terminal, login/PTY allocator, multiplexer, launcher or user for the immediate interface. | Many products share the `xterm-256color` profile. Apple exposes a profile setting. [Terminado](https://github.com/jupyter/terminado/blob/main/terminado/management.py) defaults to it too. |
| `COLORTERM`, `TERM_PROGRAM`, `TERM_PROGRAM_VERSION`, `VTE_VERSION`, `WT_SESSION`, `KITTY_WINDOW_ID` | Hints from an emulator, engine or launcher. A version belongs to the component that set it. | Values can be inherited across a new PTY, copied into a container, overridden by tmux or absent. An ID can outlive the active display. Store presence when the value itself is sensitive. |
| `TMUX`, `STY`, `ZELLIJ`, `SSH_TTY`, `SSH_CONNECTION`, WSL markers | A reason to suspect a session, transport or execution environment. | Two markers alone establish neither nesting order nor the number of clients. Socket paths and connection endpoints need no place in a public explanation. |
| [terminfo](https://invisible-island.net/ncurses/man/terminfo.5.html) via a supplied lookup | The description installed where the application runs. Standard keys include `colors`, `cup`, `smcup` and `rmcup`. Check extensions such as `RGB`, `Tc`, `Smulx`, `Setulc`, `Ms` and `Sync` in their originating dialect. | An entry can be missing, stale, locally overridden or compiled without extensions. Database support for an operation does not establish policy, current mode or final presentation. |
| Caller declaration, host API or a negotiated session descriptor | A scoped assertion, potentially the only reliable information about the client in a browser, remote server or custom transport. | Distinguish a caller correcting the path from a caller insisting on colour. Neither grants host permissions. |

[The curses API](https://invisible-island.net/ncurses/man/curs_terminfo.3x.html) gives different signals for unknown capability names, absent or cancelled values and typed values. For example `tigetnum` can return −2 for the wrong type and −1 for unavailable. Preserve whatever distinction the provider actually exposes. A boolean zero can collapse absence and cancellation. Accept a **normalised, typed subset** with entry name, origin and lookup status. The caller owns database access. Do not execute terminfo strings, invoke `tput`, read files or import Node modules from the library. Remote XTGETTCAP replies deserve their own provenance.

## What intervenes

* **SSH.** With a PTY, [OpenSSH sends TERM specially](https://man.openbsd.org/ssh_config#SendEnv). Other variables depend on the client's selection and server [AcceptEnv](https://man.openbsd.org/sshd_config#AcceptEnv). Without a PTY a remote command commonly has pipes. A transparent SSH connection can carry queries and replies, but the remote terminfo database and local display can disagree. Echo, canonical mode, newline processing and latency belong to the actual PTY and transport. `ssh -t` establishes no particular emulator feature.
* **Containers and pagers.** [Docker exec](https://docs.docker.com/reference/cli/docker/container/exec/) separates keeping stdin open from allocating a pseudo-terminal. An image has its own environment and database. A pager may strip control sequences, selectively interpret them or own input. For a pager the caller starts, accept a declaration of its output contract. A pipe with unknown destination stays a pipe.
* **Integrated terminals.** An editor can be the endpoint when its engine draws cells, or a client in front of a remote PTY. A remote backend, local widget and browser API can be three different versions. Preserve the role of each.
* **Multiplexers.** A pane has its own screen state. An operation may end there, be translated into a different operation or require opaque forwarding. Do not infer the outer terminal's state from a pane reply. A second client can have another renderer entirely.

### What each multiplexer changes

| Operation | tmux | GNU Screen | Zellij |
| --- | --- | --- | --- |
| Identity and modes | A pane can get tmux's own XTVERSION and mode replies. Our detached test answered even with no display. | In our 4.00.03 test DA1 and cursor position answered, XTVERSION and queried modes were silent. | [Compatibility notes](https://zellij.dev/documentation/compatibility.html) describe pane-level DECRQM for 2027 and startup discovery of host features. |
| Styles and links | Repaints from its grid using capabilities associated with each client. [Our captures](02-experiments.md) changed when `hyperlinks,usstyle` was declared. | Our old build discarded OSC 8 and misinterpreted `4:3`. Do not extrapolate to 5.x. | Track support per operation. The cited notes do not establish link behaviour on every version. |
| Clipboard | [set-clipboard](https://github.com/tmux/tmux/wiki/Clipboard) governs application writes and tmux's own copying. `external` permits the latter, `on` also allows pane applications. Outward copying needs a working `Ms` and an accepting host. | [Screen's DCS mechanism](https://man7.org/linux/man-pages/man1/screen.1.html) describes sending a string to the host. It gives no read permission or generic reply guarantee. | [Local clipboard policy](https://zellij.dev/documentation/options.html#dangerously_enable_paste_buffer_read) can deny reads with an empty response. [Remote attachment](https://zellij.dev/documentation/terminal-options.html) has a distinct read setting. |
| Images and events | Wrapped output can reach the display without entering the pane's redraw state. Movement or redraw can erase it. | Direct DCS output has its own terminator. Arbitrary embedded ST-terminated payloads are unsafe to assume nestable. | [Documented behaviour](https://zellij.dev/documentation/compatibility.html) includes tracked kitty placements, Sixel advertisement conditional on the host, and translation of OSC 9/99/777 for attached clients. Earlier Sixel over-advertisement is a documented counterexample. |

**tmux configuration.** [The manual](https://man.openbsd.org/tmux) separates terminal features from overrides of individual capability strings. `allow-passthrough` is a separate pane-output gate. Off rejects the wrapper, on restricts it to visible panes, all also permits invisible ones. The [wrapper](https://github.com/tmux/tmux/wiki/FAQ#what-is-the-passthrough-escape-sequence-and-how-do-i-use-it) is DCS `tmux;`, a payload with each ESC doubled, then ST. The application's host can supply client name, features, visibility and settings through tmux's own commands when authorised. Presence of `TMUX` says nothing about the gate.

**Nesting.** For app → inner tmux → outer tmux → display, construct the outer envelope first and wrap that for the inner hop. Each forwarding hop must accept its immediate payload, length and terminator. For Screen → tmux or the reverse, verify both encodings and where each ST is consumed. If the inner layer interprets the request, evaluate what it re-emits. A stack of wrappers cannot repair a missing native implementation. [tmux issue 5530](https://github.com/tmux/tmux/issues/5530) reports competing identity queries leaving response text in a pane. A permissive outward route is insufficient evidence to send a query.

**One pane, two displays.** In the [shared tmux comparison](../research/findings.md#f08), A received a scoped link and curly underline while B received plain text in those cells. Both saw the same ordinary underline. After B left, the pane still had its reply queued. A could also answer the earlier query after C joined. An outer request observed on two clients established two possible senders. The nine bytes read from the pane contained no sender identifier.

**Multiple clients.** Evaluate each known client path. For a shared pane, a native operation that tmux degrades per client can remain useful. A direct palette mutation that requires restoration on every receiving client needs stronger guarantees. Return the per-client differences and flag an unknown audience. After attach, detach or resume, invalidate old client-specific observations even when the dimensions match.

## Platform findings

The following are source-based comparisons. The [retained local observations](../research/findings.md) identify the configurations we ran. Treat the host lists as coverage targets, with exact runtime and settings to record on each run.

I kept the five hosts per platform in the project brief. The [terminal survey](https://jvns.ca/terminal-survey/results-mastodon) allows multiple emulators per respondent. [Homebrew cask installs](https://formulae.brew.sh/analytics/cask-install/365d/) put iTerm2 and Warp among the first 40 casks during this review but omit built-in terminals. Use those signals to include common alternatives alongside OS defaults. Neither supplies comparable shares for Windows, WSL and Linux.

### macOS

| Host | Evidence and practical distinction |
| --- | --- |
| [Terminal.app](https://support.apple.com/guide/terminal/change-profiles-advanced-settings-trmladvn/mac) | Emulation and character encoding are profile settings. Test the declared TERM separately from rendering. |
| [iTerm2](https://iterm2.com/documentation-escape-codes.html) | Its proprietary sequences include notifications and session decoration. [Release notes](https://iterm2.com/downloads.html) describe an OSC 8 target extension. Distinguish the extension from base link recognition. |
| [Ghostty](https://ghostty.org/docs/install/release-notes/1-4-0) | 1.4.0 explicitly describes kitty animation and relative placements. A generic graphics flag would lose that boundary. |
| [WezTerm](https://github.com/wezterm/wezterm/blob/main/docs/changelog.md) | Build `20220101-133340-7edc5b5a` documents kitty images by default without animation. `20220624-141144-bd1b7c5d` describes a keyboard opt-in. Compare dated builds with their own settings. |
| [Warp](https://docs.warp.dev/terminal/more-features/files-and-links/) | Explicit OSC 8 links and recognition of plain file paths coexist. A clickable plain path is a bad positive control for OSC 8. Test an unrelated label. |

### Native Linux, including Ubuntu

| Host | Evidence and practical distinction |
| --- | --- |
| GNOME Terminal and Ptyxis | [Ubuntu 25.10 changed the default](https://documentation.ubuntu.com/release-notes/25.10/). Record both app and engine. [VTE](https://gnome.pages.gitlab.gnome.org/vte/gtk4/class.Terminal.html) exposes separate hyperlink, ambiguous width, bidi and shaping settings. Its [Sixel API](https://gnome.pages.gitlab.gnome.org/vte/gtk3/method.Terminal.set_enable_sixel.html) dates to 0.62. Verify enablement in each host. |
| Konsole | The [parser](https://github.com/KDE/konsole/blob/master/src/Vt102Emulation.cpp) handles OSC 8, while [profile settings](https://github.com/KDE/konsole/blob/master/src/profile/Profile.cpp) include an escaped-link switch and allowed schemes. |
| [kitty](https://sw.kovidgoyal.net/kitty/graphics-protocol/) | Graphics animation, frame composition and feature queries have distinct milestones (0.20, 0.22 and 0.50). Inspect the specific operation and transfer medium. |
| [Alacritty](https://alacritty.org/changelog_0_14_0.html) | 0.14.0 fixed shifted key reporting. Negotiation success alone would not catch this. Test actual key events. |

Use [foot's control sequence reference](https://man.archlinux.org/man/foot-ctlseqs.7.en) as an additional control. It documents an XTVERSION reply of the form `foot(version)`. A Linux kernel virtual console is another distinct target. Do not apply desktop emulator assumptions merely because the process is native Linux.

### Native Windows and WSL on Windows

On Windows inspect each handle independently. A successful [GetConsoleMode](https://learn.microsoft.com/en-us/windows/console/getconsolemode) supplies console information. Failure can reflect redirection, a pipe-based terminal or an invalid handle. [SetConsoleMode](https://learn.microsoft.com/en-us/windows/console/setconsolemode) describes distinct output VT processing, processed output and VT input flags. Detection should report observed modes, leaving changes and restoration to the application.

[ConPTY](https://learn.microsoft.com/en-us/windows/console/createpseudoconsole) connects a console session to a host over UTF-8 and VT streams. Console API calls can therefore coexist with a modern renderer. The [host implementation](https://learn.microsoft.com/en-us/windows/console/creating-a-pseudoconsole-session) must service both directions. A Linux process in WSL sees Linux descriptors. It cannot infer Windows console modes or the bridge merely from its distribution.

| Host | Native Windows | WSL path and distinct evidence |
| --- | --- | --- |
| Windows Terminal | [1.22.10352.0](https://github.com/microsoft/terminal/discussions/18516) documents Sixel and grapheme handling. Test 2027 separately. | [Launcher source](https://github.com/microsoft/terminal/blob/main/src/cascadia/TerminalConnection/ConptyConnection.cpp) puts `WT_SESSION` and `WT_PROFILE_ID` in WSLENV. [A default-terminal report](https://github.com/microsoft/terminal/issues/13006) shows that markers can be missing. |
| VS Code | [Bundled vs system ConPTY](https://code.visualstudio.com/docs/terminal/advanced) can change behaviour even at the same OS build. | [A WSL-connected window](https://code.visualstudio.com/docs/remote/wsl) starts its terminal in WSL. Distinguish that backend from a local terminal launching `wsl.exe`. |
| WezTerm | [Windows builds](https://wezterm.org/install/windows.html) share the renderer's protocol history. Record the native console path. | [WslDomain](https://wezterm.org/config/lua/WslDomain.html) identifies a distribution and launch configuration. Record the domain and the actual Linux-side hints. |
| ConEmu | [Terminal mode configuration](https://conemu.github.io/en/wsl.html) matters for VT handling. | Its documentation distinguishes connector and `wsl.exe` paths. Check the configured task and WSL generation. |
| Windows Console Host / mintty | Use [Console Host](https://learn.microsoft.com/en-us/windows/console/definitions) directly as the fifth native target. It can also service another terminal's APIs. | Use [mintty](https://mintty.github.io/mintty.1.html) as the fifth WSL host. Its native gateway and older bridge routes differ. Look for `HOSTTERM` and `HOSTLANG`. |

Run the same Linux command in native Ubuntu and the matching distribution under WSL. Then hold the Windows terminal constant and compare a native Windows program with the WSL process. Record OS build, distribution, WSL version, launcher, host and bridge versions. Avoid attributing every difference to WSL when both the renderer and the process changed.

### Browser and embedded terminals

In a browser the embedding application can supply [xterm.js options](https://xtermjs.org/docs/api/terminal/interfaces/iterminaloptions/), add-ons and [supported sequences](https://xtermjs.org/docs/api/vtfeatures/). A remote process sees a different boundary. [JupyterLab](https://github.com/jupyterlab/jupyterlab/blob/main/packages/terminal/src/widget.ts) has an xterm.js widget and a separate PTY backend. [Codespaces](https://docs.github.com/en/codespaces/customizing-your-codespace/changing-the-shell-in-a-codespace) runs the shell in a development environment. [Google Cloud Shell](https://docs.cloud.google.com/shell/docs/use-cloud-shell-terminal) exposes a VM through a browser. Test those three, VS Code and a standalone widget. Record local handler registration and browser permissions separately from remote feature replies. An automatic URL detector can make links clickable without consuming OSC 8.

## Version evidence with two sides checked

| Operation | Earlier source | Later source | Safe conclusion |
| --- | --- | --- | --- |
| OSC 8 parsing in Alacritty | [0.10.1](https://github.com/alacritty/alacritty/blob/v0.10.1/alacritty_terminal/src/ansi.rs) | [0.11.0](https://github.com/alacritty/alacritty/blob/v0.11.0/alacritty_terminal/src/ansi.rs) | The latter ANSI parser includes the hyperlink handler. Check UI activation separately. |
| Configurable tmux passthrough | [3.2a](https://github.com/tmux/tmux/blob/3.2a/options-table.c) | [3.3](https://github.com/tmux/tmux/blob/3.3/options-table.c) | The later option table contains `allow-passthrough`. An absent option in the old version is not evidence of blocked output. |
| tmux native links | [3.3a](https://github.com/tmux/tmux/blob/3.3a/tty-features.c) | [3.4](https://github.com/tmux/tmux/blob/3.4/tty-features.c) | The later feature table adds `hyperlinks`. The client still needs to be recognised or configured. |

The [pinned repeat comparison](../research/findings.md#f07) records the commits and source digests for all three pairs, including a build condition on tmux’s hyperlink capability. [Installed observations](../research/foundations/builds/study.md) add a per-cell comparison of the two released Alacritty builds. They also show the older tmux forwarding the exact frame even though it rejected the option. Store the installed build, the option, the setting and the delivered result separately.

Keep the raw token and parse only within its product family. Numeric components, letter suffixes, packed VTE integers, dated builds with hashes and distribution aliases require different comparisons. Prefer a direct scoped observation over a conflicting version inference for that operation. Never sort raw strings or treat an unknown version as the latest. A source diff establishes a code boundary. A vendor backport, disabled build option, fork or runtime setting can still change the result. Keep tested points, documented ranges and extrapolations separately identifiable.
