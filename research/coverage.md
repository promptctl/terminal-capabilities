# Terminal capability coverage

Each row names what a caller can rely on for that operation and path. A dash means unverified. Recognised names come from the public API. The research column links the question, method and observations. Modelled results need caller evidence. Detected results follow from ordinary measurements. Integrated results ran through an installed consumer. Maintained results were checked after a change on an existing connection.

| Operation and recipient | Recognised | Researched | Modelled | Detected | Integrated | Maintained |
| --- | --- | --- | --- | --- | --- | --- |
| macOS 27.3, Node 26.15, two private PTYs and pipe | cells | [M16.5, E128](implementation/D7.1.md) | writer | stream grid or redirected | 0.36.0 | — |
| Chrome 159, xterm.js 6 widget behind a pipe | cells | [M16.4b, E58b](implementation/geometry.md) | widget and backend | forwarded widget grid | 0.36.0 replay | — |
| Same widget, text area and cell pixels | pixels, cellPixels | [M16.4b](implementation/geometry.md) | CSS and attributed reports | — | — | — |
| macOS tmux pane and client | cells, pixels | [F32, E27b](foundations/transport/study.md) | separate observations | — | — | — |
| Native Windows, VS Code | cells | [E48b](implementation/B7.3.md) | writer and scoped reply | — | — | — |
| WSL, VS Code | cells | [E48b](implementation/B7.3.md) | writer and scoped reply | — | — | — |
| Native Linux, foreground terminals | cells | [observations](implementation/B7.1.md) | — | — | — | — |
| Interior advance and edge, kitty 0.51.1 direct and tmux 3.8a | width | [M09.3c, E132](implementation/D7.2.md) | versioned providers | calibration by measured advance | 0.37.0 replay of both paths | — |
| macOS 27.3, Node 26.15 writer on a private PTY | resize and handoff | [M09.4c, E135](implementation/D7.3.md) | shared live view | writer size and listener lifetime | 0.38.0 | 20 → 14 columns |
| Chrome 159, xterm.js 6 widget | redraw, selection, copy | [M09.4c, E135](implementation/D7.3.md) | host resize | calibrated row and stale completion | 0.38.0 | 20 → 14 columns |
| Chrome 159, xterm.js 6, Menlo and Arial Unicode MS | decoding and font coverage | [M09.5, E136](implementation/D7.4.md) | face and fallback | exact decoding and nominal mapping | 0.39.0 | face change at 16 × 9 |
| Same widget, Arabic pair | shaping | [M09.5](implementation/D7.4.md) | comparable raster controls | matched then inconclusive | 0.39.0 | face change |
| Same widget, single-line Hebrew sample | bidi order | [M09.5](implementation/D7.4.md) | horizontal positions | matched then differed | 0.39.0 | face change |
| Same widget, Arabic and wrapped mixed text | selection and logical copy | [M09.5](implementation/D7.4.md) | separate strings | exact selection and copy event | 0.39.0 | face change |
| Chrome 159, xterm.js 6, local xterm-256color | motion, position request, line and display erase | [M14.6, E140](implementation/D14.1.md) | writer and route | declared encoder and route eligibility | 0.40.0 editor | — |
| Same widget | save, visibility and alternate screen | [E59 and E140](implementation/D14.1.md) | initial state and reverse operation | reversible pairs | 0.40.0 editor | interruption and initial visibility |
| macOS tmux 3.8a pane and mounted xterm.js 6 | margins, relative origin, scroll, automatic and pending wrap | [E143–145](implementation/D14.1a.md) | caller state and route | eligible region and direction | 0.41.0 editor | inherited region, interruption and shell handoff |
| xterm.js 6 direct, tmux 3.8a, Screen 4.00.03 | six attributes and selective resets | [E54, E147–148](implementation/D14.1b.md) | exact templates, build and path | scoped marks and reset effects | 0.42.0 nested renderer | destination and missing reset |
| Node 20/26 and guarded Chrome 159 | planFrame and writer isolation | [E149–150](implementation/D14.2.md) | sinks, state and encoder | append, partial, full or decline | 0.43.0 diagnostic | stale frame retired |
| Mounted xterm.js 6 and private tmux 3.8a | redraw, style, theme and shell recovery | [E149–150](implementation/D14.2.md) | host-controlled input and layout | fallback, exact link cells and background | 0.43.0 editor | resize, missing restore, interruption |

[Replay the installed comparison](implementation/D7.1.md). A requested grid is independent of cursor position, font coverage and the outer window.
