# terminal-capabilities

Can a CLI print a clickable link on stderr while stdout goes to a file? Can an editor draw a curly underline through tmux? If a program asks for the background colour over SSH, who answers?

`terminal-capabilities` investigates what a terminal and its intermediaries actually do. Someone should be able to reproduce a result, question an inference or build a different library using the work we publish.

## What the project delivers

1. **Questions.** Maintain a [register](research/questions.md) of what we need to learn, why it matters, who benefits and what observation would distinguish possible answers. Include unanswered questions and the reasons for prioritising them.
2. **Process.** Publish [repeatable methods](research/README.md) with controls, scope, interpretation criteria, safety limits and a way to handle disagreement. A reader should be able to implement a method independently.
3. **Implementation of the process.** Supply runnable instruments, fixtures and checks. Make it possible to [collect](research/capture.py) a new observation and [replay](research/replay.py) retained evidence without importing the detection library.
4. **Evidence and findings.** Preserve [individual runs and scoped conclusions](research/findings.md) with provenance, failures, uncertainty and corrections. A new interpretation must leave the original observation inspectable.

Each is worth publishing independently. Library releases follow their own schedule. A public API can be replaced without renaming the questions, rewriting evidence or repeating the experiments. A library rule must lead back to the supporting findings. A change in user preference can change a recommendation without changing any finding.

## Who uses this work

- **Terminal maintainers and researchers** need to reproduce failures, compare builds and challenge conclusions with new evidence.
- **A CLI author** wants one call to check a feature on a particular stream and a reason to show when the result surprises a user.
- **A rendering library author** wants to delegate all terminal detection, choose an encoding or fallback for each feature, and keep control of the bytes written.
- **An interactive application or framework author** already owns the input loop. They need to ask questions without losing keystrokes, use the replies as they arrive, and recognise when the terminal changes.

## Minimum requirements for the detection library

1. **Every answer carries its reason.** Even a single-feature check reports the evidence and the rule that led to the answer. A caller can override a finding and see which declaration affected the result. Keep what the terminal can do distinct from what the user wants enabled.
2. **Use both the environment and live queries.** Accept any relevant information available in a terminal session, including stream properties, terminal descriptions, host APIs and caller observations. A program with no way to read replies must still be able to use the evidence it has.
3. **Account for the whole path.** Identify the terminal and the intervening layers in order, as far as the evidence allows. Explain which part of the path handles, changes or blocks a particular operation, including the return path for a reply.
4. **Account for versions.** Base the data model on observed differences between releases, builds and configurations of terminals and layers. Preserve gaps in what is known. Every per-terminal fact needs a source someone can check, such as a protocol document, a changelog or a reproducible observation on a named version.
5. **Keep detection independent of rendering.** During development we must be able to generate escape sequences, exercise features on real terminals and verify the effects. Isolate those encoders so they can move into a separate package. A renderer that writes its own sequences must still have access to every detection feature.
6. **Keep imports browser-safe.** A package with a browser-safe main entry point must stay that way when it adopts this library. Run no code at import time, read no ambient globals such as `process` or `navigator` at module scope, and import no Node built-ins anywhere in the package. Accept the environment as an argument, even if a convenience call supplies a default. Support browser terminals with no `process` at all.
7. **Support Node.js `>=20` with no runtime dependencies.**

## Capabilities to cover

Start with these families and extend them as we find needs in real applications. For each feature, identify the operations and encodings that can succeed or fail independently. A terminal might accept a new palette without being able to restore the old one.

| Area | What a caller needs to know |
| --- | --- |
| Output and layout | Which streams are interactive, cell and pixel dimensions, resize reporting, cursor movement, clearing, scrolling, alternate screen and synchronised updates |
| Colour and style | Colour depth through 24-bit RGB, foreground and background queries, palette changes and restoration, text attributes, underline styles and independent underline colour |
| Text and images | Unicode support, grapheme and emoji cell widths, ambiguous-width characters, bidirectional text and display order, inline images via Sixel, kitty graphics or iTerm2 |
| Input | Keyboard protocols and modifiers, mouse tracking and coordinates, focus reporting, bracketed paste and the modes already enabled |
| Window and session | Titles and title stacks, tab colours, badges, session status, cursor shape and colour, pointer shape, progress indicators |
| Integration | Hyperlinks (OSC 8), clipboard reads and writes (OSC 52), bell and attention requests, notifications with actions and dismissal, shell marks for prompts, commands, output and exit status (OSC 133) |

## Releases

Ship 0.x releases immediately, with no guarantee of API stability or backwards compatibility. Bump the minor version for every behaviour change, including a fix that changes a detection result. Bump the patch version for all other changes. Publish to npm only from a commit tagged on `origin`. **Do not publish 1.0 until the project owner explicitly authorises it.**

## Continuing investigations

Start at a real call site. Follow one feature from the evidence available to the program through the library's answer to the effect the user sees. Record where the application has to add a check, correct an answer or work around a missing capability.

### What evidence is available?

- What can a short-lived command learn synchronously from each stream, the environment and the host? What changes with redirected stdin, separate stdout and stderr, a pipe, CI, a pager, a file, a pseudo-terminal or a browser?
- Which component sets `TERM`, `COLORTERM`, `TERM_PROGRAM`, `TERM_PROGRAM_VERSION` and terminal-specific variables? Which values survive SSH, containers and nested sessions? When does a terminfo entry describe a different terminal, version or layer? What do programs do with missing, stale or extended entries?
- What do XTVERSION, primary device attributes (DA1), mode queries (DECRQM), XTGETTCAP, OSC 11 and the kitty keyboard query actually establish? Which replies identify the responder, report current state or demonstrate support for an operation?
- How do projects recognise version strings, dates, forks and backports? For each change in support, which releases have been checked on either side? What remains knowable when the version is absent, unparseable or contradicted by a probe?

### What happens between the program and the terminal?

- For each operation, what do tmux, GNU screen, Zellij and embedded terminals implement themselves, translate, wrap, forward or discard? What reaches the program on the way back? Repeat with nested layers in different orders.
- Which settings affect the outcome, such as tmux's `allow-passthrough`, `terminal-features` and `terminal-overrides`? Which settings can the program observe? How does behaviour vary by client when several terminals attach to one session?
- Where do SSH, a pseudo-terminal, Windows console modes, ConPTY and WSL change the bytes, environment or available APIs? When is an editor's terminal the final renderer? Which observations expire on resize, suspend, resume, detach or reattach?

### How do applications handle uncertainty and user intent?

- What takes precedence when caller overrides, config files, `--color` and environment variables disagree? Compare [`NO_COLOR`](https://no-color.org/), [`FORCE_COLOR`](https://force-color.org/) and the [`CLICOLOR` and `CLICOLOR_FORCE` conventions](https://bixense.com/clicolors/). Check absent, empty, zero, numeric and conflicting values. Which settings affect colour alone, other styles, links or all interactive output?
- Where do users or host policies disable otherwise supported operations such as clipboard access, notifications and hyperlinks? What evidence distinguishes permission to write from permission to read? Can a program discover either without changing state or exposing data?
- When evidence is missing or disagrees, which programs guess, fall back, ask again or report uncertainty? How do they distinguish a negative reply from silence, a disabled mode or a blocked request? What costs have users reported for false positives and false negatives?
- What happens when an application guesses wrong? Look for ignored sequences, visible garbage, a progress update interpreted as a notification, replies mistaken for input and state left changed after exit. **Derive default behaviour for weak evidence only after comparing these outcomes across applications and features.**

### What do callers need from detection?

- Which callers need an immediate answer, which can wait for probes, and which need to revise a result mid-session? What startup delay, extra round trips and repeated work do they tolerate locally and over SSH?
- How do existing input loops handle simultaneous probes, partial or malformed replies, pasted text, timeouts, late replies and cancellation? Who owns raw mode, restores it on failure and prevents a reply from leaking to the next reader? Which queries have visible side effects or require permission?
- Which applications need a choice of encodings for one feature, such as OSC 9, 99 or 777 for notifications? When do they need to know whether they can enable a mode and restore its previous state? Where do callers need custom transports, terminal facts, overrides or diagnostics?
- How do libraries combine an immediate result with later replies? What can they cache per stream, session or client? How do two libraries in the same process avoid competing for input or repeating the same probe?
- Before settling the API, write two code examples based on observed use cases. Show the smallest CLI call for a link on stderr. Then show a renderer supplying its own environment and I/O, refining its results from replies and choosing a fallback through nested layers. Can both explain the same result without the caller recognising terminal names?

### How can we check a claim independently?

Compare a direct session with the same operation through each layer. Record the program and library versions, platform, terminal and layer versions, settings, relevant environment, stream connections, bytes sent and received, observed effect and cleanup. Include failures and regressions.

Which results can be replayed from a transcript? Which need a real terminal, a screenshot or a human checking the result? When documentation and observation disagree, can we reproduce the difference and identify the releases affected? A test derived solely from the capability table cannot verify the table.

## Prior art to read before designing

### Detection libraries and terminal APIs

| Ecosystem | Sources | What to compare |
| --- | --- | --- |
| JavaScript | [supports-color](https://github.com/chalk/supports-color), [supports-hyperlinks](https://github.com/chalk/supports-hyperlinks), [is-unicode-supported](https://github.com/sindresorhus/is-unicode-supported), [is-interactive](https://github.com/sindresorhus/is-interactive) | Single-feature calls, per-stream checks, environment and flag precedence |
| C | [ncurses and terminfo](https://invisible-island.net/ncurses/man/terminfo.5.html), [notcurses](https://notcurses.com/notcurses_capabilities.3.html), [Chafa](https://github.com/hpjansson/chafa/blob/master/chafa/chafa-term-db.c) | Database entries, runtime observations, graphics protocols and passthrough |
| Go | [termenv](https://github.com/muesli/termenv), [colorprofile](https://github.com/charmbracelet/colorprofile), [go-gh/term](https://pkg.go.dev/github.com/cli/go-gh/v2/pkg/term), [tcell](https://github.com/gdamore/tcell/blob/main/tscreen.go) | Background queries, colour profiles, stream handling and screen capabilities |
| Rust | [supports-color](https://docs.rs/supports-color/latest/supports_color/), [termcolor](https://docs.rs/termcolor/latest/termcolor/), [crossterm](https://docs.rs/crossterm/latest/crossterm/terminal/fn.supports_keyboard_enhancement.html), [termwiz](https://github.com/wezterm/wezterm/blob/main/termwiz/src/caps/mod.rs), [viuer](https://github.com/atanunq/viuer/blob/master/src/lib.rs) | Automatic colour, Windows support, keyboard queries, probe hints and image selection |
| Python | [Blessed](https://github.com/jquast/blessed/blob/master/blessed/terminal.py), [Rich](https://github.com/Textualize/rich/blob/main/rich/console.py), [prompt_toolkit](https://github.com/prompt-toolkit/python-prompt-toolkit/blob/main/src/prompt_toolkit/output/vt100.py) | Live queries, timeouts, terminfo, colour depth and interactive input |
| Java and .NET | [JLine](https://github.com/jline/jline3/blob/master/terminal/src/main/java/org/jline/terminal/Terminal.java), [Spectre.Console](https://github.com/spectreconsole/spectre.console/blob/main/src/Spectre.Console/Capabilities.cs) | Named boolean, numeric and string capabilities, console profiles and explicit settings |

For a renderer's perspective, read [the terminal feature guide in rich-js](https://github.com/brandon-fryslie/rich-js/blob/master/docs/terminal-features.md). Trace `terminal-identity.ts`, `terminal-capabilities.ts`, `terminal-requests.ts`, `style-effects.ts`, `text-order.ts` and `color.ts` in `src/core/`, plus XTVERSION parsing in `src/host/terminal-version.ts`.

### Leading consumers of those libraries

Start with these widely used tools and frameworks. Use [install data](https://formulae.brew.sh/analytics/install-on-request/365d/) and package registries' reverse dependencies to find other prominent consumers. For each row, check the linked call site, tests and issue reports. What does the library answer correctly, what does the consumer supply itself, and where does the combination still fail?

| Consumer | Library used | Question to trace |
| --- | --- | --- |
| [Chalk](https://github.com/chalk/chalk/blob/main/source/index.js) | Vendored supports-color | Can stdout and stderr use different colour levels? |
| [terminal-link](https://github.com/sindresorhus/terminal-link/blob/main/index.js) | supports-hyperlinks | When does a link become plain text on each stream? |
| [Ora](https://github.com/sindresorhus/ora/blob/main/index.js) | is-interactive, is-unicode-supported | When does it change spinner glyphs or stop animating altogether? |
| [GitHub CLI](https://github.com/cli/cli/blob/trunk/pkg/iostreams/iostreams.go) | go-gh/term | How do colour, theme and width change with a pager or forced TTY? |
| [Bubble Tea](https://github.com/charmbracelet/bubbletea/blob/main/tea.go) | colorprofile | What happens when a reply changes the initial colour profile? |
| [Lip Gloss](https://github.com/charmbracelet/lipgloss/blob/main/writer.go) | colorprofile, [termenv in v1](https://github.com/charmbracelet/lipgloss/blob/v1.1.0/renderer.go) | Where do colour conversion and dark-background detection happen in each version? |
| [tview](https://github.com/rivo/tview/blob/master/application.go) | tcell | How does it handle unavailable mouse or paste reporting? |
| [ripgrep](https://github.com/BurntSushi/ripgrep/blob/master/crates/core/flags/hiargs.rs) | termcolor | Which automatic colour checks happen before the writer sees the stream? |
| [Helix](https://github.com/helix-editor/helix/blob/master/helix-tui/src/backend/crossterm.rs) | crossterm | What happens if keyboard negotiation fails or underlines are only partly supported? |
| [Ratatui](https://github.com/ratatui/ratatui/blob/main/ratatui-crossterm/src/lib.rs) | crossterm | Which backends can report both cell and pixel dimensions? |
| [viu](https://github.com/atanunq/viu/blob/master/src/app.rs) | viuer | When can it display an image directly and when must it resize or fall back to text? |
| [Codex CLI](https://github.com/openai/codex/blob/main/codex-rs/cli/src/doctor.rs) | supports-color | What evidence beyond colour support does a user need to diagnose a broken display? |
| [Textual](https://github.com/Textualize/textual/blob/main/src/textual/app.py) | Rich | Which capabilities does the application driver have to discover separately? |
| [pip](https://github.com/pypa/pip/blob/main/src/pip/_internal/utils/logging.py) | Vendored Rich | How do log capture, separate streams and disabled colour interact? |
| [IPython](https://github.com/ipython/ipython/blob/main/IPython/terminal/interactiveshell.py) | prompt_toolkit | When does the shell supply its own colour depth? |
| [HTTPie](https://github.com/httpie/cli/blob/master/httpie/context.py) | Python curses | What happens when the colour count is unavailable or wrong? |
| [htop](https://github.com/htop-dev/htop/blob/main/CRT.c) | curses | What determines whether the display falls back to monochrome? |

### Software that does its own detection

Follow the feature checks these projects implement themselves. Some also read a system database or use a low-level terminal API. Trace where that evidence stops and the project's own rules begin.

- [Git](https://github.com/git/git/blob/master/color.c) and [Node.js](https://github.com/nodejs/node/blob/main/lib/internal/tty.js) — how do they infer colour from the file descriptor, pager, platform and environment?
- [Ink](https://github.com/vadimdemedes/ink/blob/master/src/ink.tsx) — how does its own keyboard negotiation share a stream with application input?
- [btop](https://github.com/aristocratos/btop/blob/main/src/btop.cpp) — how does it recognise a virtual console and change its display?
- [tmux](https://github.com/tmux/tmux/blob/master/tty-features.c) — how do version-specific feature rules and client settings amend [terminfo data](https://github.com/tmux/tmux/blob/master/tty-term.c)?
- [Vim](https://github.com/vim/vim/blob/master/src/term.c) and [Neovim](https://github.com/neovim/neovim/blob/master/src/nvim/tui/tui.c) — which built-in rules, probes and user overrides correct or extend terminal descriptions?

### Terminals by platform

Start with five priority hosts per platform. Use system defaults, [terminal survey responses](https://jvns.ca/terminal-survey/results-mastodon), [developer usage surveys](https://www.warp.dev/state-of-the-cli-2023) and [Homebrew installs](https://formulae.brew.sh/analytics/cask-install/365d/) to revisit the lists. These sources cover different populations and do not establish a market-share ranking.

| Where the program runs | Terminals to exercise | Comparison to make |
| --- | --- | --- |
| macOS | Terminal.app, iTerm2, Ghostty, WezTerm, Warp | Compare the system terminal with alternatives on the same macOS release. |
| Native Linux, including Ubuntu | GNOME Terminal, Ptyxis, Konsole, kitty, Alacritty | Compare [Ubuntu defaults across releases](https://documentation.ubuntu.com/release-notes/25.10/) and record the underlying engine version. |
| Native Windows | Windows Terminal, Windows Console Host (conhost), VS Code integrated terminal, WezTerm, ConEmu | Compare console APIs, virtual terminal modes and [ConPTY](https://learn.microsoft.com/en-us/windows/console/pseudoconsoles). |
| WSL on Windows | [Windows Terminal](https://learn.microsoft.com/en-us/windows/terminal/install), [VS Code with WSL](https://code.visualstudio.com/docs/remote/wsl), [WezTerm](https://wezterm.org/config/lua/WslDomain.html), [mintty](https://mintty.github.io/mintty.1.html), [ConEmu](https://conemu.github.io/en/wsl.html) | Run the same Ubuntu program natively and in WSL. Then hold the Windows host constant and compare Windows and WSL processes. |

Also exercise browser and embedded terminals, including standalone xterm.js, VS Code, GitHub Codespaces, JupyterLab and Google Cloud Shell. Distinguish code running in the browser from a remote process writing to that browser. Record the host application, rendering engine, shell and transport separately. Repeat representative sessions over SSH and through multiplexers.

### Protocols and independent checks

- Compare [xterm control sequences](https://invisible-island.net/xterm/ctlseqs/ctlseqs.html) with the manuals and release histories for [Ghostty](https://ghostty.org/docs/vt), [WezTerm](https://wezterm.org/escape-sequences.html), [iTerm2](https://iterm2.com/documentation-escape-codes.html), [foot](https://man.archlinux.org/man/foot-ctlseqs.7.en), [VTE](https://gnome.pages.gitlab.gnome.org/vte/gtk4/) and [xterm.js](https://xtermjs.org/docs/api/vtfeatures/).
- Check kitty's [keyboard](https://sw.kovidgoyal.net/kitty/keyboard-protocol/), [graphics](https://sw.kovidgoyal.net/kitty/graphics-protocol/) and [notification](https://sw.kovidgoyal.net/kitty/desktop-notifications/) protocols alongside Microsoft's [console sequences](https://learn.microsoft.com/en-us/windows/console/console-virtual-terminal-sequences) and [Windows Terminal progress reporting](https://learn.microsoft.com/en-us/windows/terminal/tutorials/progress-bar-sequences).
- Compare the [OSC 8 hyperlink proposal](https://gist.github.com/egmontkob/eb114294efbcd5adb1944c9f3cb5feda), [kitty clipboard protocol](https://sw.kovidgoyal.net/kitty/clipboard/) and shell integration in [iTerm2](https://iterm2.com/documentation-shell-integration.html) and [VS Code](https://code.visualstudio.com/docs/terminal/shell-integration) with the behaviour users report.
- Read the [tmux](https://man.openbsd.org/tmux), [GNU screen](https://man7.org/linux/man-pages/man1/screen.1.html), [Zellij](https://zellij.dev/documentation/options.html) and [OpenSSH](https://man.openbsd.org/ssh_config) manuals beside the relevant implementation and configuration.
- Compare actual cell placement with Unicode's [grapheme boundaries](https://www.unicode.org/reports/tr29/), [East Asian width](https://www.unicode.org/reports/tr11/) and [bidirectional algorithm](https://www.unicode.org/reports/tr9/). Use [vttest](https://invisible-island.net/vttest/) and [Contour's terminal comparison](https://github.com/contour-terminal/terminal-comparison/blob/master/REPORT.md) to find cases worth reproducing on the versions under study.
