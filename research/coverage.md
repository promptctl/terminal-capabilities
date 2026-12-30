# Terminal capability coverage

The [project brief](../PROJECT.md#capabilities-to-cover) and the [public exports](../src/index.ts) define this audit through 0.49.0. Start with the operation and follow its evidence to the recipient. A dash means no verified result at that stage. The [delivery tickets](#delivery-tickets) identify the next checks for each family.

- **Recognised** names the operation the package can describe. **Researched** links to the method, observations and limits, including measurements made outside the library.
- **Modelled** lists inputs the host still has to supply, including grants, current state and any verdict on support. **Detected** lists what the package can derive from measurements or facts. A usable plan alone cannot prove a recipient effect.
- **Integrated** identifies a project-owned installed caller, a replay or the [TypeScript smoke test](../test/consumer.mts). External software named in a study was observed independently. We have no external adoption results.
- **Maintained** describes a change on an existing connection and whether the answer held. A controlled schedule is labelled. Comparing two fresh processes alone does not establish this.

## Identification, writers and paths

W1 and W3. `capture`, `assess`, `check` and `snapshot` expose reasons. `inspectEndpoint`, `describeTerminfo`, `parseVersion`, `catalogue` and `tracePath` interpret the supplied host and route. `selectWriter` and `planDiagnostic` choose where and how to write.

| Operation and recipient | Recognised | Researched | Modelled | Detected | Integrated | Maintained |
| --- | --- | --- | --- | --- | --- | --- |
| JSON and a human diagnostic on pipes, PTYs and less | separate or shared writer | [D1.1](implementation/D1.1.md), [C8](implementation/C8.md) | sink identity, machine role | rank or decline human writers | CLI, twelve C8 commands | — |
| Changed declaration for a CLI or picker | explanation and correction | [D1.3](implementation/D1.3.md) | scoped claim | winning evidence and fallback dependencies | correction replay, stale generation refused | — |
| Local and remote TERM descriptions | templates and flags | [C1.1](implementation/C1.1.md) | lookup, origin, entry | usable description, missing or mismatched entry | adapter replay | — |
| Alacritty 0.10.1 and 0.11.0, VTE widgets | identity, version and link parser | [D2.1](implementation/D2.1.md), [D2.3](implementation/D2.3.md) | attributed build or responder, widget policy | scoped parser rules and gaps | caller and catalogue replay | — |
| Windows console output | VT processing | [C1.2](implementation/C1.2.md), [D4.1](implementation/D4.1.md) | handle direction, transport, mode result | active output bit and eligibility | CLI replay, mode 3 → 7 → 3 | — |
| Windows Terminal, native Windows | controls and size | [D4.4](implementation/D4.4.md) | output mode 7 | VT writer | replay of observed facts | — |
| Windows Terminal, WSL2 Ubuntu | controls and size | [D4.4](implementation/D4.4.md) | Linux tty facts | terminal writer | replay of observed facts | — |
| kitty on native Ubuntu and macOS | controls and size | [D4.4](implementation/D4.4.md) | PTY facts | terminal writer | replay of observed facts | — |
| Pipe to xterm.js or unknown recipient | widget delivery | [D4.2](implementation/D4.2.md) | backend, widget and formatter | eligible control path or readable fallback | CLI with widget | — |
| npm Display, raw and paged loggers | OSC 8 and indexed colour | [D4.3](implementation/D4.3.md) | actual formatter and launcher | link quoted independently of colour | report CLI | — |

D4.4 observed foreground paint at two sizes on each host. The installed replay ran separately. A WSL tty cannot supply a native Windows output mode.

## Links, attributes and appearance

W4 and W5. `tmuxLink`, `planSpan`, `planAttributes` and `assessActivation` separate the encoding, resulting mark and current action. For colour use `detectColoursSync`, `detectColours`, `hasDarkBackground`, `readDefaults`, `readTheme`, `planPalette`, `readPalette` and `planAppearance`.

| Operation and recipient | Recognised | Researched | Modelled | Detected | Integrated | Maintained |
| --- | --- | --- | --- | --- | --- | --- |
| tmux 3.8a to a linked label | native and wrapped OSC 8 | [D2.2](implementation/D2.2.md) | client facts, gate and route | native, wrapped or URL only | link writer | — |
| Terminal, quantiser and less 668 | basic, indexed and RGB colour | [D3.1](implementation/D3.1.md), [D3.2](implementation/D3.2.md) | writer observations and launch options | per-writer depth and surviving encoding | CLI and pager | — |
| xterm.js, tmux and Screen | single, double, curly, tint and reset | [D5.1](implementation/D5.1.md), [D5.2](implementation/D5.2.md) | build, settings and path | shape and colour eligibility separately | span renderer | — |
| Linked diagnostic on those paths | underline, foreground and link together | [D5.3](implementation/D5.3.md) | recipient and route | fallback for competing marks | D5.3 span renderer, E105 | — |
| Chrome and VS Code | destination under pointer | [D5.4](implementation/D5.4.md), [D5.5](implementation/D5.5.md) | registration and intercepted callback | activation evidence for this position | action replay | stale extension click after swap, recovered on pointer return |
| xterm.js direct and behind tmux or Screen | intensity, italic, inverse, strike and overline | [E54, E147–148](implementation/D14.1b.md) | exact templates, build and path | scoped marks and selective reset effects | 0.42.0 nested renderer | enclosing intensity reapplied after inner reset |
| Direct kitty and private PTYs | foreground and background | [CLI startup](implementation/simple.md) | eligible reader and writer | available defaults or unknown | Node 20 and 26 CLI | intervening keys reached successor |
| Detached tmux and direct responder | OSC 10 and 11, reverse, dark or light | [D6.1](implementation/D6.1.md), [D6.2](implementation/D6.2.md) | answering surface and cell state | separate defaults and theme | session and renderer | simulated attachment change withdrew old replies |
| kitty 0.51.1 direct and via tmux | palette read, write, stack and restore | [D6.3](implementation/D6.3.md) | binding, ownership and saved entry | entry value and restoration route | dispatcher replay | custom entry recovered by explicit write in live control |
| Competing appearance owners | title and palette recovery | [D6.4](implementation/D6.4.md), [D6.5](implementation/D6.5.md) | ownership changes and confirmed saves | restore or preserve newer parent | host replay | unreported handoff lost parent choice |

## Layout and redraw

W6 and the renderer handoff across W1, W4–6. `detectGeometry`, `selectGeometry`, `readGeometry` and `watchLayout` track the writer's grid. `widthStrategy`, `calibrateWidth` and `planText` assess fit and presentation. `detectScreen`, `detectRegion` and `planFrame` use these facts to plan a draw. The [example](../examples/renderer.mjs) owns the encoder.

| Operation and recipient | Recognised | Researched | Modelled | Detected | Integrated | Maintained |
| --- | --- | --- | --- | --- | --- | --- |
| macOS 27.3, Node 26.15, two private PTYs and pipe | cells | [M16.5, E128](implementation/D7.1.md) | writer | stream grid or redirected | 0.36.0 | — |
| Chrome 159, xterm.js 6 widget behind a pipe | cells | [M16.4b, E58b](implementation/geometry.md) | widget and backend | forwarded widget grid | 0.36.0 replay | — |
| Same widget, text area and cell pixels | pixels, cellPixels | [M16.4b](implementation/geometry.md) | CSS and attributed reports | — | — | — |
| macOS tmux pane and client | cells, pixels | [F32, E27b](foundations/transport/study.md) | separate observations | — | — | — |
| Native Windows, VS Code | cells | [E48b](implementation/B7.3.md) | writer and scoped reply | — | — | — |
| WSL, VS Code | cells | [E48b](implementation/B7.3.md) | writer and scoped reply | — | — | — |
| Native Linux, foreground terminals | cells | [observations](implementation/B7.1.md) | — | — | — | — |
| Grapheme clusters, emoji and ambiguous width | text advance and wrap | [C4](implementation/C4.md), [width](implementation/width.md) | width provider and version | fit for calibrated samples | single-sample smoke test | — |
| Interior advance and edge, kitty 0.51.1 direct and tmux 3.8a | width | [M09.3c, E132](implementation/D7.2.md) | versioned providers | calibration by measured advance | 0.37.0 replay of both paths | — |
| macOS 27.3, Node 26.15 writer on a private PTY | resize and handoff | [M09.4c, E135](implementation/D7.3.md) | shared live view | writer size and listener lifetime | 0.38.0 | 20 → 14 columns |
| Chrome 159, xterm.js 6 widget | redraw, selection, copy | [M09.4c, E135](implementation/D7.3.md) | host resize | calibrated row and stale completion | 0.38.0 | 20 → 14 columns |
| Chrome 159, xterm.js 6, Menlo and Arial Unicode MS | decoding and font coverage | [M09.5, E136](implementation/D7.4.md) | face and fallback | exact decoding and nominal mapping | 0.39.0 | face change at 16 × 9 |
| Same widget, Arabic pair | shaping | [M09.5](implementation/D7.4.md) | comparable raster controls | matched then inconclusive | 0.39.0 | face change |
| Same widget, single-line Hebrew sample | bidi order | [M09.5](implementation/D7.4.md) | horizontal positions | matched then differed | 0.39.0 | face change |
| Same widget, Arabic and wrapped mixed text | selection and logical copy | [M09.5](implementation/D7.4.md) | separate strings | exact selection and copy event | 0.39.0 | face change |
| Chrome 159, xterm.js 6, local xterm-256color | motion, position request, line and display erase | [M14.6, E140](implementation/D14.1.md) | writer and route | declared encoder and route eligibility | 0.40.0 editor | — |
| Same widget | save, visibility and alternate screen | [E59 and E140](implementation/D14.1.md) | initial state and reverse operation | reversible pairs | 0.40.0 editor | interruption and initial visibility |
| macOS tmux 3.8a pane and mounted xterm.js 6 | margins, relative origin, scroll, automatic and pending wrap | [E143–146](implementation/D14.1a.md) | caller state and route | eligible region and direction | 0.41.0 editor | inherited region, interruption and shell handoff |
| Node 20/26 and guarded Chrome 159 | planFrame and writer isolation | [E149–150](implementation/D14.2.md) | sinks, state and encoder | append, partial, full or decline | 0.43.0 diagnostic | stale frame retired |
| Mounted xterm.js 6 and private tmux 3.8a | redraw, style, theme and shell recovery | [E149–150](implementation/D14.2.md) | host-controlled input and layout | fallback, exact link cells and background | 0.43.0 editor | resize, missing restore, interruption |
| Mounted xterm.js 6, direct and filtered | actual scroll recovery | [E151](implementation/D14.3.md) | formatter, width sample and ownership | append or confined redraw | public 0.43.0 diagnostic, stale filter left margins active | [D8.6](implementation/D8.6.md) refreshed formatter at fixed size |

[Replay the installed comparison](implementation/D7.1.md). A requested grid is independent of cursor position, font coverage and the outer window.

## Input and multiple clients

W2, W7 and W8. `selectInput`, `interpretKeyboard`, `keyEventStrategy`, `planMode`, `planScreen` and `planMouse` take host observations. `queryBytes`, `frameLimit`, `createFramer`, `parseReply`, `replyKey`, `matchReply`, `createCoordinator` and `createSession` support a host dispatcher. W3 adds `planAudience` for shared and private paths.

| Operation and recipient | Recognised | Researched | Modelled | Detected | Integrated | Maintained |
| --- | --- | --- | --- | --- | --- | --- |
| Direct and OpenSSH guest PTYs | cursor return, first visible frame and successor input | [D9.4](implementation/D9.4.md) | paired peer, probe and paint events on separate clocks | scoped transport timing and late reply attribution | [dispatcher replay](../test/session.test.mjs) | [independent reader](implementation/remote_pty_read.py) |
| Live audience change | attachment, settings and input owner | [D9.3](implementation/D9.3.md) | scoped connection and reported membership | same-size replacement, private route, incomplete and detached | installed 0.52.0 server with independent clicked receivers | [replay](implementation/membership_read.py) |
| Shared and private renderer output | native links, envelopes and text | [D9.2](implementation/D9.2.md), [F49](findings.md#f49) | observed membership and explicit writer slots | common, private or declined | installed 0.51.0 server against independent receiver records | [replay](implementation/delivery_read.py) |
| Renderer through ordered relays | links, cursor replies, style changes | [D9.1](implementation/D9.1.md), [F32](foundations/transport/study.md) | per-hop readbacks, version, return path and budget | native, consumed, transformed, wrapped and unknown | installed 0.50.0 caller on tmux, Screen, Zellij and local SSH controls | [replay and challenges](implementation/test_layers.py) |
| Piped stdin and controlling terminal | cooked line or raw key | [D1.2](implementation/D1.2.md) | reader, grant and starting mode | line, key or unavailable | picker | private input remained separate |
| kitty and tmux | keyboard flags, modifiers and event phases | [F65](findings.md#f65), [D8.1](implementation/D8.1.md) | gesture, scope, bytes and callbacks | encoding, phase, modifier and collisions | 0.44.0 editor replay | protocol change and filtered release in replay |
| Shared input and a successor | attributed queries and cancellation | [C8](implementation/C8.md), [D8.2](implementation/D8.2.md) | route, reader, framing and layout | attribution and shared exchange | 0.45.0 stream adapter | split cancellation and late cursor report to successor |
| kitty and tmux | synchronised updates | [F64](findings.md#f64), [D8.3](implementation/D8.3.md) | responder, ownership and paint | reversible update and probe window | 0.46.0 scheduler | interruption, loss of writer and inherited frame |
| Widget and nested picker | focus, paste and prior mode | [F67](findings.md#f67), [D8.4](implementation/D8.4.md) | acquired, inherited and uncertain modes | focus delivery and paste boundaries | 0.47.0 controlling picker | failure, ZLE repair and accepted line |
| Direct and tmux | tracking, gestures and coordinates | [F66](implementation/mouse.md), [D8.5](implementation/D8.5.md) | scoped frames, callbacks and scale | tracking, modifiers, units and targets | 0.48.0 editor | resize, raw denial and next click |
| Node dashboard on a foreground PTY | input and selection | [D8.6](implementation/D8.6.md) | key, click, paste and reader pairing | raw input and mode state | 0.49.0, machine stdout | resize during shared reply |
| Widget and dashboard | connection lifecycle | [D8.6](implementation/D8.6.md) | generation, registration, host preference | changed answers only | 0.49.0, no default colours | late input, original modes, listener count and next paste |
| Clients sharing a pane | common choice or private delivery | [C8](implementation/C8.md), [F70](findings.md#f70) | membership and per-client paths | common eligibility from given routes | server replay, separate live clicks | controlled same-size replacement rejected old answer |
| Remote session | reply timing and attribution | [C2](implementation/C2.md), [transport](foundations/transport/study.md) | return channel and timing budget | — | controlled delay only | — |

The [fzf and shell controls](findings.md#f25) separate the raw paste from what the returning editor accepted. The 2026 mode report and the screen's paint were observed separately. Likewise tmux delivered cell coordinates where the direct path delivered pixels. The [D8 and D9 tickets](#delivery-tickets) cover automatic detection, ownership transfer and live updates.

## Graphics, attention, navigation and clipboard

W9–12. `planPreview`, `planProgress`, `planAttention`, `planLifecycle`, `planAppearance`, `planClipboard`, `tmuxClipboard` and `clipboardOutcome` expose choices from host facts. A smoke test exercises an installed API. The independent controls below observe effects on particular receivers. The [D10–13 tickets](#delivery-tickets) connect the two.

| Operation and recipient | Recognised | Researched | Modelled | Detected | Integrated | Maintained |
| --- | --- | --- | --- | --- | --- | --- |
| Sixel receiver | display and scroll | [E72](implementation/C5.md) | decoder setting, route and placement | [D10.1](implementation/D10.1.md) checks a pinned widget | 0.53.1 installed graphics caller | independent reader |
| kitty graphics | placement, scroll, deletion | [E73d](implementation/kitty-scroll.md) | acknowledgement separate from paint | observed placement, scroll and deletion | 0.53.1 scoped capabilities | quiet positives retained |
| Kitty through local PTY, tmux and separate SSH guest | inline, file and POSIX shared memory | [E164](implementation/D10.2.md) | receiver access, complete frames and wrapper order | candidate reachability and exact envelope fit | 0.54.0 installed transfer selector | [replay](implementation/image_transfer_read.py) |
| Private Kitty and Chrome xterm.js | viewer placement, resize, scroll and replacement | [E165d](implementation/D10.3.md) | scoped tile bounds and teardown | live paint eligibility and cleanup ownership | 0.55.0 installed viewer | [replay](implementation/viewer_read.py) |
| Direct Kitty 0.51.1 | frame data, playback, composition and virtual anchors | [E166](implementation/D10.4.md) | separate receiver effects, scopes and grants | current playback, composition and anchor eligibility | 0.56.0 installed refinement | [replay](implementation/image_animation_read.py) |
| iTerm2 protocol through a relay | multipart images | [E74](implementation/C5.md) | largest frame, limit and reassembly | supplied assembly and measured cell or pixel sizing | 0.53.1 installed graphics caller | [E163 replay](implementation/graphics_read.py) |
| xterm.js add-on and competing OSC 9 handler | progress, clear and alert collision | [E67](implementation/C6.md) | actual handler and foreground | — | in-band fallback smoke test | — |
| Isolated in-page handlers | bell, notification, action, dismissal | [E68](implementation/C6.md) | callback route, permission and close support | — | attention smoke test | — |
| Widget and tmux | title, title stack, tab colour, badge and status | [E69 and E69b](implementation/C6.md) | independent surface ownership and saved values | — | [D6.4](implementation/D6.4.md) title replay only | newer title preserved in simulated handoff |
| Widget cursor | text cursor shape and colour | [E70](implementation/C6.md), [D6.4](implementation/D6.4.md) | prior value, ownership and restore support | — | shape fallback smoke test and installed host replay | colour restored in simulated handoff |
| CSS pointer | pointer shape | [E70](implementation/C6.md) | host support | — | [browser fallback check](../scripts/browser.mjs) | — |
| Integrated shell handlers | OSC 133 and 633, command boundaries and exit | [E71](implementation/C6.md), [lifecycle](implementation/lifecycle.md) | emitter, consumer and working directory grant | — | skip smoke test | — |
| tmux and private provider | OSC 52 copy and read | [E75](implementation/C7.md) | selection, direction, grant and gate | application gate from set-clipboard | blocked path smoke test | — |
| Isolated clipboard models | OSC 52 and 5522 replies | [E76](implementation/C7.md) | protocol and responding provider | empty OSC 52 reply ambiguous | outcome smoke test | — |

## Delivery tickets

The [delivery map](../design-docs/12-next-stage.md#delivery-map) groups the delivery work by consumer. The [implementation map](../design-docs/13-implementation-map.md) links each ticket to its proposed contract, existing tests and studies. Use the Lit parent and child suffix together, for example `lit show promptctl-input-owner-fjg.e8w`. Extend the corresponding rows when a recipient and installed application have been checked.

| Lit parent | Tickets in order |
| --- | --- |
| `promptctl-input-owner-fjg` | [Shipped 0.44–0.49](implementation/D8.6.md) · D8.1 `.45e` keyboard protocol and phases · D8.2 `.ht4` dispatcher handoff · D8.3 `.7f2` synchronised paint and query windows · D8.4 `.w3m` paste and focus · D8.5 `.pu2` mouse gestures and units · D8.6 `.e8w` current connection and changed facts |
| `promptctl-multi-client-b9b` | D9.1 `.b3u` ordered layers · D9.2 `.a4b` common delivery · D9.3 `.20z` live membership · D9.4 `.03s` remote reply timing |
| `promptctl-preview-5x1` | D10.1 `.cl4` graphics and placement · D10.2 `.fzd` encoded size · D10.3 `.1t5` resize and scroll · D10.4 `.jjj` animation, composition and placeholders |
| `promptctl-attention-xkx` | D11.1 `.8c3` handler collisions · D11.2 `.zyw` build progress and spinners · D11.3 `.nd2` notification actions and dismissal · D11.4 `.50q` Windows and WSL |
| `promptctl-navigation-57c` | D12.1 `.ifk` shell consumer · D12.2 `.w1x` nested lifecycle · D12.3 `.bdk` directory, titles and tabs · D12.4 `.3ix` cursor and pointer |
| `promptctl-selections-s2j` | D13.1 `.2c7` protocol and directional access · D13.2 `.9c0` payload capacity · D13.3 `.7cm` dispatcher exchange |
