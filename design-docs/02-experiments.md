# Three experiments that change the design

These are the original exploratory notes. The [registered comparisons](../research/comparisons.md) and [retained evidence](../research/findings.md) revisit all three studies on 13 December. Use the [reproduction commands](../research/README.md) for a new run.

| Original comparison | What the new evidence adds |
| --- | --- |
| Detector answers | [F04](../research/findings.md#f04) checks both writers, reverses redirection and preserves the returned strings. |
| Query replies | [F01](../research/findings.md#f01) tests another colour. [F05](../research/findings.md#f05) aligns the initial cursor positions and fixes the launch hints across both nesting orders. [F09](../research/findings.md#f09) records each text sample’s origin. |
| Redraw | [F02 and F03](../research/findings.md#f02) separate the two tmux flags and test cell scope, activation and appearance through the closing bracket. The earlier capture stopped before that boundary. |

These observations come from isolated processes on macOS 27.2.1 (26B131), arm64, 12 December 2026. Only the environment and PTY tests used a real OS terminal interface. The parser ran headlessly. No desktop click, font, clipboard permission or Windows result is inferred from it.

## 1. The same stderr, four different answers

**Question.** Can we reuse a colour detector to decide links, animation and Unicode? A CLI often pipes its result to a file and keeps the status line on stderr.

**Method.** I used Node 26.15.0 and npm 11.21.3 in a temporary directory, installing with lifecycle scripts disabled. I started a fresh process on a PTY for every row to avoid module-level caches. I cleared the environment except for a minimal `PATH` and the values below. The baseline was `TERM=xterm-256color TERM_PROGRAM=iTerm.app TERM_PROGRAM_VERSION=3.5.0`. This simulates hints. It does not establish that iTerm2 was present.

The values are the stderr answers of [supports-color](https://github.com/chalk/supports-color/blob/main/index.js) 11.0.0 (0 for false, 1 basic, 2 indexed, 3 RGB), Node's [getColorDepth](https://nodejs.org/api/tty.html#writestreamgetcolordepthenv) in bits, [supports-hyperlinks](https://github.com/chalk/supports-hyperlinks/blob/main/index.js) 5.0.0 and [is-interactive](https://github.com/sindresorhus/is-interactive) 2.0.0. [is-unicode-supported](https://github.com/sindresorhus/is-unicode-supported) 2.1.0 returned true throughout. The rows from `TERM=dumb` onwards replace all baseline hints.

| Input | Colour level | Node bits | Links | Interactive |
| --- | ---: | ---: | --- | --- |
| Baseline | 3 | 24 | yes | yes |
| Redirect stdout only | 3 | 24 | yes | yes |
| `NO_COLOR=1` | 3 | 1 | yes | yes |
| `NO_COLOR=1 FORCE_COLOR=2` | 2 | 8 | yes | yes |
| `FORCE_COLOR=0` | 0 | 1 | no | yes |
| `FORCE_COLOR=` (present, empty) | 3 | 4 | yes | yes |
| `CLICOLOR=0` | 3 | 24 | yes | yes |
| `CI=false` | 0 | 1 | no | no |
| `TERM=dumb` | 0 | 1 | no | no |
| `TERM=xterm-256color` alone | 2 | 8 | no | yes |
| Same TERM plus `VTE_VERSION=5000` | 2 | 8 | yes | yes |
| Same TERM plus `VTE_VERSION=0.50.0` | 2 | 8 | no | yes |
| Same TERM plus `TERM_PROGRAM=WezTerm TERM_PROGRAM_VERSION=0-unstable-2025-02-09` | 2 | 8 | yes | yes |
| `TERM=screen-256color TMUX=/test,123,0 COLORTERM=truecolor` | 3 | 24 | no | yes |

In the split case stdout returned level 0 and no links. With both streams redirected, default link detection was false on both and `terminal-link` returned the label followed by a space and the URL. With both colour variables set Node warned that it ignored `NO_COLOR`. The two VTE spellings reach different branches in the detector's exception for a reported 0.50.0 defect. That is a fact about the detector. No VTE crash was tested.

The installed `terminal-link` 5.0.0 resolved its own `supports-hyperlinks` 4.6.0 and `supports-color` 10.2.2. Its stderr choice agreed in these rows. A bug report should name the resolved versions, even when the top-level dependency looks current.

**To reproduce**, use the versions above and run this as `streams.mjs` in each fresh environment. Redirect stdout to `/dev/null` for the split case. For a non-TTY stderr omit the Node depth call or record it as unavailable.

```js
import color from 'supports-color'
import links from 'supports-hyperlinks'
import interactive from 'is-interactive'
import unicode from 'is-unicode-supported'
import link from 'terminal-link'

// [LAW:effects-at-boundaries] Observe each descriptor before formatting the report.
const {stdout, stderr} = process
console.error(JSON.stringify({
  tty: [Boolean(stdout.isTTY), Boolean(stderr.isTTY)],
  level: [color.stdout.level ?? 0, color.stderr.level ?? 0],
  depth: stderr.isTTY ? stderr.getColorDepth() : null,
  links: [links.stdout, links.stderr],
  interactive: interactive({stream: stderr}),
  unicode: unicode(),
  consumer: link.stderr.isSupported
}))
```

**Consequence.** A single flag cannot represent these results. Capture the stream, distinguish an unset variable from an empty one, and evaluate colour, links and motion independently. [Policy](06-policy.md) gives explicit defaults.

## 2. Who answered the query?

**Method.** I ran a child program on a private PTY inside tmux 3.8a and GNU Screen 4.00.03, then attached each inner multiplexer to a pane of the other. The outer session was detached. I used fresh sockets or session names, `-f /dev/null` for tmux and `-c /dev/null` for Screen. No normal user session was targeted. Initial `TERM=xterm-256color` and `COLORTERM=truecolor`. The nested runs also inherited the simulated iTerm hints. I saved the pane's termios, set raw mode, wrote one query at a time, collected bytes with `select` for 150 ms per query and restored termios in a finally block. Child exit ended the sessions.

The comparison endpoint was `@xterm/headless` 6.0.0, 80×24, default Unicode provider 6. I subscribed to `onData` before writing and inspected the buffer in each `write` completion callback. There was no GUI colour provider. In the table, CSI is ESC followed by `[`, DCS is ESC followed by `P` and ST is ESC followed by `\`. A dash means no reply observed under these conditions.

| Request in sending order | xterm.js headless | Inside tmux | Inside Screen |
| --- | --- | --- | --- |
| XTVERSION `CSI > 0 q` | — | `DCS >\|tmux 3.8a ST` | — |
| DA1 `CSI c` | `CSI ? 1 ; 2 c` | same | same |
| DECRQM `CSI ? 2004 $ p` | `CSI ? 2004 ; 2 $ y` | same | — |
| DECRQM 2026 | status 2 | status 2 | — |
| DECRQM 2027 | status 0 | status 0 | — |
| Keyboard flags `CSI ? u` | — | — | — |
| Background `OSC 11 ; ? BEL` | — | — | — |
| XTGETTCAP `DCS + q 544e ST` (TN) | — | — | — |
| Cursor position `CSI 6 n` | `CSI 1 ; 2 R` after writing A in a separate control run | `CSI 1 ; 1 R` | `CSI 1 ; 1 R` |

The inner multiplexer produced the same results in both nested runs as it did alone. With Screen inside tmux, the child saw `TERM=screen` and `TERM_PROGRAM=tmux`. With tmux inside Screen it saw `TERM=tmux-256color` and `TERM_PROGRAM=tmux`. Both retained `COLORTERM=truecolor`. The same DA1 came from three different responders. A reply can establish what the pane implements while leaving the display behind it entirely unknown.

**A reply with no display attached.** I repeated the detached tmux run with only `PATH`, `TERM=xterm-256color` and `COLORTERM=truecolor` supplied to the server. The control again gave no background reply. In a second fresh session, before running the same child, I set both `window-style` and `window-active-style` to `bg=#123456` with `tmux set-option -w`. The only changed reply was OSC 11. It now returned `OSC 11 ; rgb:1212/3434/5656 BEL`. That value exactly encodes the configured background. The [OSC 11 handler](https://github.com/tmux/tmux/blob/master/input.c) asks for the [pane background](https://github.com/tmux/tmux/blob/master/window.c). When no more specific value applies, the latter can also select a client with a known background. A colour sample belongs to the responding interface. It cannot stand for every client.

On the headless instance, querying 2004 before enabling it, after `CSI ? 2004 h` and after `CSI ? 2004 l` returned **2 → 1 → 2**. Status 2 meant recognised and currently reset. Status 0 for 2027 was an explicit unrecognised-mode response. Silence from Screen was a third result. See [probe semantics](04-queries.md).

A separate cursor check after carriage return gave one cell for `e` plus U+0301, two for 中, two for 👩‍💻, two for 🇺🇸 and one for ❤️. These are cursor advances on this parser, even where the glyph might look different in a GUI. They do not identify a font or prove cluster segmentation.

## 3. What survived an actual redraw?

**Input.** The same 48 bytes request a curly underline for “Hi” and a link for “there”. No network request is involved. I captured the client side of a PTY with macOS `script`, first directly and then through each multiplexer. I replayed the capture through the end of “there” into a fresh headless instance, before teardown cleared the alternate screen.

| Path with outer `TERM=xterm-256color` | Captured output around the text | Parsed underline, inverse | URL survived |
| --- | --- | --- | --- |
| Direct | `CSI 4:3 m`, original OSC 8 | 3, off | yes |
| tmux 3.8a, default feature set | text and resets, no link | 0, off | no |
| Same tmux with `-T hyperlinks,usstyle` | `CSI 4:3 m`, OSC 8 with generated `id=tmux1` and ST terminator | 3, off | yes |
| Screen 4.00.03 | `CSI 4 m CSI 7 m` before Hi | 1, on | no |

All four buffers contained `Hithere`. The URL was present in two captures and the corresponding cells had extended attributes. Clickability still requires a host UI test. The tmux case is **native re-emission**. The link acquired an ID, and the terminator changed from BEL to ST. Comparing entire byte strings for equality would reject a successful result. The Screen result is a damaging misinterpretation even though the letters survive.

### Reproduce the output comparison

In a fresh temporary directory on macOS with those versions installed, save the following as `emit.sh`. The brief pause gives the attached multiplexer a chance to paint. Reject any capture missing the labels. The test condition is the observed frame, never elapsed time.

```sh
printf '\033[4:3mHi\033[0m\033]8;;https://example.org\007there\033]8;;\007'
sleep 0.3
```

Run each capture separately from a PTY with `TERM=xterm-256color`. Use unique, private names for each run. Each session exits with its only child. These examples use the BSD `script` syntax.

```sh
script -q direct /bin/sh emit.sh >direct.out
script -q plain tmux -L "plain-$$" -f /dev/null new-session /bin/sh "$PWD/emit.sh" >plain.out
script -q declared tmux -L "declared-$$" -f /dev/null -T hyperlinks,usstyle new-session /bin/sh "$PWD/emit.sh" >declared.out
script -q screen-log screen -m -S "screen-$$" -c /dev/null /bin/sh "$PWD/emit.sh" >screen.out
```

Inspect with `od -tx1`. For replay, use the bytes up to and including the first `there`, check the current line's `translateToString(true)`, then inspect `getUnderlineStyle()` and `isInverse()` at the H cell. Check the actual URI in the capture independently of `hasExtendedAttrs()` at the t cell. Dispose of each instance. Record the local terminfo source as well. Here `infocmp -x xterm-256color` used the system ncurses 6.0.20150808 entry with 256 colours and `Ms`, while `tmux-256color` resolved to a user entry.

**Limits.** These are local observations, with no upstream terminal answering tmux's own discovery probes in the captured runs. A different client, database or attached terminal can change the results. The experiments establish counterexamples to universal rules. They do not establish default behaviour on every installation.
