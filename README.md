# terminal-capabilities

We investigate which terminal operations work, along which paths and under which conditions. We publish the questions, methods, tools and evidence so anyone can check the findings or build on them.

Start with the [project brief](PROJECT.md), [replay a real investigation](research/README.md) or explore the [research and design](design-docs/README.md).

## Read one capability or follow changes

A CLI can ask about one writer using the facts it already has.

```js
import {readCapability, capability} from 'terminal-capabilities'

const link = readCapability({output: process.stderr, env: process.env}, capability('hyperlink'))
if (link.status === 'available') useLink(link.result.action)
else showAddress(link.reasons)
```

A framework can share its [dispatcher](#recognise-replies-in-the-host-input-loop) and layout. The application keeps its reader, scheduler and write queue. Subscribe for an immediate answer and changes to that answer, including its reasons.

```js
import {connectTerminal, geometryCapability, modeCapability, planFrame} from 'terminal-capabilities'

const terminal = connectTerminal(target, {dispatcher, systemAppearance: 'dark'})
const stop = terminal.subscribe(geometryCapability(), answer => resizePanel(answer.result.cells))
try {
  draw(planFrame([{view: terminal.current().session, layout: dispatcher.layout}], {label: 'READY'}))
  const stopMode = terminal.subscribe(modeCapability(2004), showPasteState)
  try {
    await terminal.probe({kind: 'mode', mode: 2004}, {signal})
    await runEditor(terminal)
  } finally { stopMode() }
} finally {
  stop()
  terminal.close()
}
```

Supply the interactive writer as `target.output` and [measured handles](#choose-a-reader) as `target.inputs`. Set the same `endpoint.display` on the output and `display` on the reader when known. A mismatch, machine sink or required raw acquisition prevents a probe. The host still needs to confirm pairing and readiness at commit. An embedded browser dispatcher may own input directly. A passive read or subscription sends nothing. Use `declare(reply)` for observations the host already has.

`status` summarises availability, with `denied`, `unsupported`, `conflict`, `unknown` and `unavailable-now` for different obstacles. Consult `result` for the actual state or fallback. An available mode report can say `reset`. Use [the picker](#return-a-picker-to-its-parent) to decide about acquisition. `linkProviderCapability()` tracks a registration name independently of OSC 8 support or a successful activation. `systemAppearanceCapability()` follows host preference separately from `defaultsCapability()` for the terminal's reported colours.

Pass fresh, complete facts to `update(target, preference)` when a formatter, provider or preference changes. Use `invalidate({mode: 2004})` after changing that mode. Refresh a shared layout on resize. For window probes, supply the known `responder` to refine that grid. A disagreement between the measured size and the attributed report returns `conflict`. For a replacement use a newer scope generation, including on `resume(target)` after `suspend()`. Keep dispatching late input. Closing a connection releases its own interests and leaves the borrowed layout and dispatcher usable.

A custom selector implements `select(view)` and can supply `subscribeFacts(changed)` returning a disposer. Use immutable plain data for answers or supply `equal(previous, next)` for opaque values. The [installed dashboard and widget](research/implementation/D8.6.md) exercise input, redraw and handoff together.

## Plan a renderer frame

```js
import {planFrame, snapshot, watchLayout} from 'terminal-capabilities'

const layout = watchLayout(terminal, () => ({context, samples, renderer}))
function next() {
  return planFrame([
    {view: snapshot({output: report, role: 'machine'}), sink: reportSink},
    {view: session.snapshot(), sink: terminalSink, layout, state, surface: {responder: 0}}
  ], {
    mode: {top: 2, bottom: 5, direction: 'up'},
    label: '中Ω', symbol: {text: '✓', ascii: '!'}, url: 'https://a',
    attributes: ['bold'], active: []
  })
}
```

Use `node examples/run.mjs` in a built checkout for a pipeline example. Or copy [run.mjs](https://github.com/promptctl/terminal-capabilities/blob/v0.43.0/examples/run.mjs) and [renderer.mjs](https://github.com/promptctl/terminal-capabilities/blob/v0.43.0/examples/renderer.mjs) beside a fresh install. The [mounted trial](research/implementation/D14.2.md) drives the same encoder through all three modes.

For an ordinary line, supply just a snapshot and a label. Include every competing machine output. Use the same sink ID for aliased destinations. A `decline` means write nothing here. For `write`, use the returned index, symbol prefix, label and visible address. The span supplies link and line advice. A new frame always budgets for a visible address. Use `planSpan` with activation observations on the displayed label. Marks supply nested opening and cleanup. The default mode is append. Supply an attached session view and an attributed surface to use its theme readings. A passive snapshot starts neutral.

For an editor, pass your existing live layout and the screen state described below. Use the same receiver ID for grid, provider and attachment. Redraw requires motion permission (such as an editor explicitly requesting `motion: 'always'`), a calibrated fit with room to spare and usable controls. Request a scroll for `partial` or `'full'` for an alternate screen. On fallback, return to your normal append position. Use the action reason to diagnose missing evidence. A full switch already consumes the saved cursor. A partial update uses the scroll boundary followed by the returned paint row.

Replan on host events with current session and layout data. Check `frame.current()` before delayed writes for layout replacement or closure. The example assumes an entry write either succeeds as a batch or fails before acceptance. Handle partially accepted writes in the transport. The host must also cancel on attachment, mode, theme or policy changes. Serialize writes, release acquired controls on the original attachment in cleanup, and restore full margins against the current grid after resizing. Close the shared layout when the last user leaves. The example uses trusted labels and an encoder for the demonstrated direct VT path. The host owns wrapping, URL handling, dispatcher, style ownership and byte delivery.

## Nest text styles

```js
import {snapshot, planAttributes} from 'terminal-capabilities'

const view = snapshot({output, env, build, path, terminfo})
const inner = planAttributes(view, ['faint', 'italic'], ['bold'])
if (inner.kind === 'write') {
  writeControls(inner.open)
  try { writeLabel() } finally { writeControls(inner.close) }
}
```

Pass the requested marks and the enclosing marks (`[]` for none). Omit the last argument if the surrounding attributes are unknown. The plan then omits changes. If the result says `reroute`, select a different writer. Inspect `omitted` for unavailable changes. Your encoder can map bold, faint, italic, inverse, strike and overline to SGR 1, 2, 3, 7, 9 and 53. The corresponding resets are `intensity.reset` (22 for both intensities), `italic.reset` (23), `inverse.reset` (27), `strike.reset` (29) and `overline.reset` (55). Apply the returned order. Ending faint over bold may require reapplying bold after 22.

Each operation checks its own route. Supply the measured build (for example `{product: 'xterm.js', version: '6.0.0'}`) or matching TERM and exact terminal description. The [nested span study](research/implementation/D14.1b.md) shows how the same mark changes through a pane. Rebuild the snapshot on handoff. Use `planSpan(view)` for link extent and independent line decisions. Reserve full style resets for a row you own.

## Choose reversible screen controls

```js
import {capture, detectScreen} from 'terminal-capabilities'

const input = capture({output: process.stderr, env: process.env, terminfo})
const screen = detectScreen(input, {buffer: 'main', cursor: 'visible', saved: 'free'})
if (screen.alternate.usable) {
  enterAlternate()
  try { draw() } finally { returnToMain() }
} else append()
```

Supply a [terminal description](#supply-an-installed-description) for the selected writer and only initial facts your host knows. Omit unknown state. `absolute`, `relative.up/down/left/right`, `line` and `display` distinguish movement and erase to the end of a line or display. Check the selected name before encoding a single step or a count. `save`, `hide` and `alternate` expose the request, restore operation, initial state and pair decision. Release only changes you acquired. A screen switch may itself occupy the cursor save slot. Avoid combining it with a parent's save.

Inspection sends no bytes. A usable template is a candidate on the current route. Inspect `evidence` for independent support or objections. `position.query` and `position.reply` describe the request and response entries. Only a [paired dispatcher](#share-a-probe) can decide when to ask. [Installed recovery comparison](research/implementation/D14.1.md).

## Scroll the body of an editor

```js
import {detectRegion} from 'terminal-capabilities'

const region = detectRegion(input, grid, currentState, {top: 2, bottom: 20, direction: 'up'})
if (region.action.kind === 'confine') scrollBody(region.action)
else redrawWithoutScrolling(region.action.reason)
```

Use the same writer for the capture and geometry. Supply `buffer`, `saved`, one-based current `margins: {top, bottom}`, `origin` (screen or region), `autoWrap` and `pendingWrap` from the host. A cursor report alone cannot establish these modes. The results include both scroll directions and separate controls for changing margins and wrap. A confined update leaves wrap mode alone. Save position, set the region, move to the returned boundary row and column one, then delete a line for upward scrolling or reverse index for downward scrolling. Use one line for counted templates. Inspect `region.index` (`scroll.index`) separately from deletion (`scroll.up`). An ordinary index can add the removed line to shell history. Subtract `offset` from other physical rows inside the region. In cleanup restore acquired margins to `reset` before restoring the saved position. Discard the plan when the writer, modes or size change. [Protected-row comparison](research/implementation/D14.1a.md).

## Choose the drawing grid

Pass the actual output stream. The call reads its current size without touching stdin, subscribing to events or sending terminal commands.

```js
import {detectGeometry} from 'terminal-capabilities'

const grid = detectGeometry(process.stderr)
if (grid.cells.value) drawTable(grid.cells.value.columns, grid.cells.value.rows)
else logPlain(grid.cells.reason)
```

For an embedded terminal, pass `{kind: 'browser', columns, rows}` or the output from `inspectEndpoint`. A forwarded widget supplies its own grid even while its backend is resizing. For a direct browser output, current top-level dimensions replace the initial pair together. An ordinary pipe has no drawing grid. Missing pixel measurements leave cells usable. Read `grid.pixels.value` and `grid.cellPixels.value` separately, with their original units.

With an existing session, call `selectGeometry(session.snapshot(), 'pane')` after supplying the current measurements to `session.resize`. Use a numeric third argument to inspect a hop. Pass `{responder: 0}` only when the host knows that this responder describes the requested grid. A conflicting grid leaves `columns` and `rows` unavailable. Use `readGeometry` to inspect both observations. See the [coverage table](research/coverage.md).

## Measure new labels

Give `calibrateWidth` a grid, the width providers your application uses and a few measured advances away from the margin. Each provider supplies a name, a version and a stable function that returns the advance of a whole string or `undefined`. Use a new revision when its behaviour changes.

```js
import {calibrateWidth, detectGeometry} from 'terminal-capabilities'

const grid = detectGeometry(process.stderr)
const context = {id: 'table', font: 'initial', providers: [rendererWidth, legacyWidth]}
const widths = calibrateWidth(grid, context, measuredSamples)
const prediction = widths.measure('A中ä')
if (prediction.action === 'fit') align(prediction.cells)
else drawPlain()
```

Each sample looks like `{text: '中', cells: 2}`. Supply the actual observations on this path. Inspect `widths.compatible` to see which models matched. A prediction is conditional on those models. `plain` gives a reason when no reliable prediction is available. With a one-based starting column, `measure(text, column)` distinguishes room left for another cell (`fit`), the last cell (`edge`) and overflow (`reflow`). An advance cannot predict the next cursor after wrapping. The call never prints a marker. Recalibrate when `widths.appliesTo(grid, context)` becomes false, including after changing the font or attachment identity.

## Follow a changing layout

Use one watch per output. Read the first view immediately and share later views with cells, status bars or other components. The caller owns the drawing code.

```js
import {watchLayout} from 'terminal-capabilities'

const layout = watchLayout(process.stdout, grid => ({
  context: currentWidthContext(),
  samples: cachedSamplesFor(grid)
}))
draw(layout.current)
const stopTable = layout.subscribe(draw)
const stopBar = layout.subscribe(drawStatus)

const startingView = layout.current
const measured = await measureInMyEditor(startingView.geometry)
layout.calibrate(startingView, measured) // false if a newer view won

stopTable()
stopBar()
layout.close()
```

For a framework, pass a reader such as `() => detectGeometry({kind: 'browser', columns: term.cols, rows: term.rows})` and call `layout.refresh()` from your own resize handler. Also refresh after a client, font or provider change, updating the context identity or revision first. The profile callback runs synchronously at start and on refresh. Supply samples only for the current grid and context. Omit samples to keep a still applicable calibration. When `view.width` is absent use a plain layout until new measurements arrive. Supply a current `text` capture for `view.planText` when using [exact text observations](#capture-evidence).

No query or input reader is installed. A Node stream lends one resize listener until close. Subscriptions receive future views only. Subscriber exceptions are collected and thrown after delivery. Closing retires outstanding work and leaves your stream open. [See the table and copy comparison](research/implementation/D7.3.md).

## Check a symbol or a line of prose

An editor can share what its font reader and renderer observed. Return the current profile on each refresh. Here the editor supplies the selected font's nominal mapping and the text its terminal stored.

```js
import {detectGeometry, watchLayout} from 'terminal-capabilities'

const editor = watchLayout(
  () => detectGeometry({kind: 'browser', columns: term.cols, rows: term.rows}),
  () => ({renderer: {
    grid: {id: 'panel', columns: term.cols, rows: term.rows},
    font: currentFace.revision,
    glyphs: {'✓': currentFace.glyphId('✓')},
    samples: [{text: '✓', decoded: storedCheckMark}]
  }})
)
const result = editor.current.planText('✓', {ascii: 'OK'})
// Inspect result.action and result.glyph.support before drawing.
editor.refresh() // after the face changes, even if the cell grid is identical
editor.close()
```

Use one font mapping per Unicode scalar. A positive glyph ID establishes nominal coverage. Zero or `null` means the face lacks a mapping. An omitted mapping leaves `fontGlyph` undefined. A fallback font may still draw a missing symbol. When the renderer knows the complete resolved glyph run, supply its `resolvedGlyphs` array on the exact sample. A zero identifies a missing glyph. An explicitly empty run supplies no glyph for the sample. The resolved run takes precedence over the nominal mapping.

Supply `decoded`, `selection` and `copied` independently as the strings actually observed. A matching selection cannot establish a successful copy. For `shaping`, give comparable fingerprints of the observed ink, a shaped reference and an unshaped contrast as `{observed, reference, contrast}`. For `bidi`, give `{positions, reference}` with one horizontal coordinate per code point in logical order on a single line. Only the reference order or the distinct logical control can settle the comparison. Ties and other orders leave it unknown. These comparisons describe that exact sample. [The mounted editor study](research/implementation/D7.4.md) shows why the same width can hide different visual behaviour.

Match the grid ID to the widget handle and capture’s recipient and use the same ID and font revision as the width context when supplying those inputs. Leave the font out when only logical observations are available. The planner preserves ordinary prose and offers your ASCII substitute for a critical symbol when decoding or coverage is uncertain. Supply the existing `text` capture alongside `renderer` to apply your output policy and path. Use the returned `observations` to follow the evidence indices in each answer.

## Read the terminal's default colours

For a Node CLI, call once at startup before installing a prompt or another stdin reader.

```js
import {detectColours} from 'terminal-capabilities'

const {foreground, background, theme, source} = await detectColours()
// For example, '#e8d8c8', '#112233', 'dark', 'OSC 11'
```

If you only need a style choice, use `await hasDarkBackground()` instead. It asks only for the background and defaults to `true` when the answer is unknown. For an application with its own fallback, use `theme` from the full result. It can be `'dark'`, `'light'` or `'neutral'`.

```js
import {detectColours, detectColoursSync, hasDarkBackground} from 'terminal-capabilities'

const hint = detectColoursSync({env: {COLORFGBG: '0;15'}})
// hint.theme is 'light', hint.indices.background is 15, hint.background is null
const dark = await hasDarkBackground({query: 'never'}) // no terminal I/O
const colours = await detectColours({
  input: process.stdin, output: process.stderr, timeoutMs: 75, query: 'when-safe'
})
```

The defaults are stdin and stdout, with 100 ms total for both replies. Only use live detection with a paired foreground terminal and exclusive startup access. The library checks for idle TTY streams, briefly uses raw input, then returns unrelated bytes to the same Node stream. It skips redirected streams, busy readers and `TERM=dumb`. TTY flags cannot prove the streams lead to the same terminal or exclude an outstanding question from another process. When in doubt, use `detectColoursSync()` or `query: 'never'`. Both read only the environment. Pass `env: {}` to ignore inherited hints.

Each reported default is a lowercase `#rrggbb` or `null` if missing. Check `reasons.foreground` and `reasons.background` for a reply, timeout or refusal. The theme uses the background at its original precision. Its `source` is `'OSC 11'`, then `'COLORFGBG'` for a basic palette hint, otherwise `'unknown'`. Indices 0–6 and 8 suggest dark, 7 and 9–15 suggest light. Custom palettes can disagree. A pane can answer for itself. This measures reported defaults, not the colour of a particular cell.

If `possibleLateReply` is true, a delayed answer can reach the next reader. Further calls on that input skip live queries. Failure to restore terminal input rejects the call. If you open separate TTY streams, you own their lifetime and must close them when finished. For an application that already handles keys, needs continuous updates or must identify which layer answered, use a [session with your own dispatcher](#share-a-probe). See the [installed comparison](research/implementation/simple.md).

## Capture evidence

`capture({output, env})` copies selected facts from a stream or an explicit `{kind: 'browser'}` endpoint. Use `assess(capture, 'hyperlink')` to inspect support. Supply a scope with a target, generation and recipient when attaching observations. Advance the generation when the client changes. The result indexes the original observations by applicability and time. Permission, preference, state and effects remain separate. See [A2](research/implementation/A2.md) and the [examples](test/evidence.test.mjs).

## Supply an installed description

The host reads its own database. Pass a normalised subset, or report a missing, failed or unavailable lookup. Strings are inert. The [comparison](research/implementation/C1.1.md) shows why an entry cannot grant display support.

```ts
const view = snapshot({output: {kind: 'tty'}, env: {TERM: 'remote'}, terminfo: {
  term: 'remote', origin: 'SSH host', status: 'found',
  values: {colors: 8, Sync: {status: 'unavailable'}, Smulx: {status: 'cancelled'}},
  corrections: {colors: 256}
}})
view.input.terminfo?.lookup('Sync', 'string').result // unavailable
view.explain('colour').terminfo?.colors // original 8, corrected to 256
```

Use `describeTerminfo(entry).lookup(name, type)` independently of a writer. An omitted name is unqueried. Supply the distinction your provider actually makes. A matching entry can refine the automatic colour profile after explicit depth and truecolour hints. A scoped rejection still blocks use. The local lookup preserves arbitrary names, origins and values. Shared explanations include the colour inputs without exporting database paths or control strings.

## Send a diagnostic through a pager

Pass the launcher's effective options and the stages in writer-to-reader order. The caller keeps its existing converter and owns the write.

```ts
import {check} from 'terminal-capabilities'

const {action, encodings} = check('colour', {
  output: {kind: 'pipe'}, env: {COLORTERM: 'truecolor'}, overlap: 'separate',
  formatter: {colour: 'preserve'},
  path: {end: 'display', hops: [
    {kind: 'quantize', palette: 'xterm-256'},
    {kind: 'less', version: '668', output: 'tty', options: ['-FRX']}
  ]}
})
// Pass action.encoding to the converter when action.kind is 'use'.
// On fallback, write plain text only for action.text === 'plain'.
```

This [installed example](research/implementation/D3.2.md) chooses indexed foreground. Remove the cube and the same pager can receive RGB. Set `formatter.colour` to `'strip'` or remove R and the caller sends plain text. A diagnostic sharing a machine sink needs `overlap: 'machine'` and gets `reroute` even under force. Inspect `encodings` for each delivery trace.

Supply the **effective** less short options (including any inherited settings) for single-line SGR. Use `'unknown'` if unavailable. The model recognises F, R and X on less 668 with terminal output. Other flags, builds or destinations leave preservation unknown. The cube describes a stage that maps 24-bit foreground to the xterm 256-colour cube and preserves indexed and basic SGR. It does not identify arbitrary terminals by palette size. Refresh the facts when the recipient or configuration changes.

## Inspect one host endpoint

Supply what the host measured on the handle that will receive the write. The library makes no platform calls.

```ts
import {inspectEndpoint, snapshot} from 'terminal-capabilities'

const writer = inspectEndpoint({platform: 'windows', handle: 'stdout', direction: 'output',
  transport: 'conpty', mode: {status: 'read', flags: 7}})
const view = snapshot({output: writer.output, env: {TERM: 'xterm-256color'}})
const processing = view.vtOutput
const colour = view.check('colour').action
// processing?.action is 'controls' here. Let the colour action choose an encoding.
```

Pass the inspected output with its endpoint facts intact. On Windows `vtOutput` distinguishes a console with processed output and VT processing from a disabled writer, a verified plain pipe or file, and an unknown handle. Its `action` concerns the writer. Each feature still needs its own permission, policy and delivery checks. Set `destination: 'replay'` for an ANSI recording. This permits control bytes under explicit policy without enabling queries. A disabled or unmeasured console falls back to literal output even under force. Use the text decision to check whether any diagnostic may be written. Re-inspect a changed handle. See [the installed comparison](research/implementation/D4.1.md).

For a POSIX process, supply the descriptor you will write to. A measured PTY or positive TTY observation allows controls. A pipe or file normally takes literal text. A launcher that forwards a stream to an actual widget can supply its destination.

```js
const panel = {kind: 'widget', handle: 'preview', handlers: {hyperlink: 'viewer-2'},
  widget: {columns: 80, rows: 21}, backend: {columns: 64, rows: 16}}
const remote = inspectEndpoint({platform: 'posix', direction: 'output', handle: '1',
  transport: 'pipe', isTTY: false, destination: panel})
const answer = snapshot(remote)
answer.vtOutput.rule // 'vt.widget'
answer.input.receiver.handlers.hyperlink // 'viewer-2'
answer.explain('hyperlink').registration // 'registered'
```

For a standalone widget pass `inspectEndpoint({...panel, platform: 'browser', direction: 'output'})`. Capture again when a provider changes. Registration describes a local binding. Parser support and a verified click need separate evidence. [The installed comparison](research/implementation/D4.2.md) checks the bytes, cells and callback separately.

Inspect input separately. A failed mode lookup alone leaves VT unknown. A host can still declare a pipe and identify its destination as `'replay'`. For WSL supply the POSIX descriptor with `transport: 'wsl'`. For a browser supply the widget and backend grids separately, plus the registered handlers. [The comparisons](research/implementation/C1.2.md) show how the visible grid can get ahead of the writer.

## Verify the package

Use Node 20 or newer and npm. Run `npm ci` and `npm test`. With Google Chrome installed, run `npm run test:packed` under both Node 20 and a current Node. This builds a fresh archive, installs it offline in a disposable project, type-checks a consumer and loads the shipped ESM graph in Node and Chrome. See the [A1 protocol](research/implementation/A1.md). Only the root entry is public. It has no runtime dependencies and reads nothing at import.

## Releases

The 0.x API may change without compatibility guarantees. For each squash commit, review `releaseChange` in package.json and update the lockfile with the version. Use `behaviour` for a minor bump (including fixes that change an answer) or `maintenance` for a patch. A release commit must carry the next version relative to its parent.

After the change merges, push the matching `v0.x.y` tag to `origin`. [Publish to npm](.github/workflows/publish.yml) checks the tag against the package version, release category, parent commit and history of `master`. It runs `npm run release:check`, the tests and the installed TypeScript and Chrome checks. Only the tested archive can pass the digest checks in both jobs.

The publish job uses [npm trusted publishing](https://docs.npmjs.com/trusted-publishers/) through the GitHub `npm` environment. npm trusts `promptctl/terminal-capabilities`, workflow `publish.yml` and environment `npm`. Keep these names in sync when moving the workflow. No npm token is needed. A tag push uses automatic provenance. The job waits for registry processing, then checks the exact version and an unversioned install in separate anonymous, empty caches.

For a failed run, check the Actions log and npm first. Re-running the job verifies an identical existing upload. A conflicting archive or newer `latest` stops the release. For a tag that predates the workflow, run **Publish to npm** on `master` with the existing tag and reviewed archive SHA-256. That dispatch disables provenance because its workflow commit differs from the release commit.

## Choose a diagnostic writer

Supply the writers in preference order, including any machine outputs. Describe each scoped writer once. Use the same `sink` for handles that end at the same destination after forwarding. Use distinct identities only when the launcher knows the destinations differ. File descriptor numbers and TTY status alone do not establish this.

```js
import {selectWriter} from 'terminal-capabilities'

const {action, checks} = selectWriter([
  {role: 'machine', output: {kind: 'pipe'}, sink: 'report'},
  {output: {kind: 'pipe'}, sink: 'report'}, // stderr redirected to stdout
  {output: {kind: 'tty'}, sink: 'terminal'}
])
// action is {kind: 'write', index: 2}. The caller writes once to that handle.
// checks[1].action.cause is 'sink.shared-machine'.
```

Use `planDiagnostic` for the same selection plus VT processing, colour and hyperlink decisions. Only the selected writer resolves presentation preferences. The logger still owns formatting and writes. A decline leaves the diagnosis in the caller's report.

```js
import {planDiagnostic} from 'terminal-capabilities'

const {action} = planDiagnostic([
  {role: 'machine', output: {kind: 'pipe'}, sink: 'json'},
  {output: writer.output, env, sink: 'console', formatter: {hyperlink: 'escape'}}
])
if (action.kind === 'write') {
  const {index, vtOutput, colour, hyperlink} = action
  // Format for writers[index] using colour.action and hyperlink.action.
  // Here the formatter quotes OSC 8, so include the URL as text.
}
```

See [the installed command](research/implementation/logger.mjs) for a complete example with npm Display and a direct writer. The [recipient checks](research/implementation/D4.3.md) include a real pager, merged stderr and CI.

With a protected report, omit an unknown identity and the selector looks for another writer. A launcher that knows a writer is independent of every report can also declare `overlap: 'separate'`. A known alias wins over that assertion. If none qualifies, `action.kind` is `'decline'`. With no machine sink, ordinary text needs no terminal feature claim. Pipes and pagers can carry text. Use `snapshot(target).explain('text')` to inspect an individual writer. [Installed comparison](research/implementation/D1.1.md).

## Inspect version evidence

`catalogue().lookup({product: 'tmux', version: '3.2a'}, 'passthrough.option')` inspects the option table. Ask about delivery separately. The default variant is the named upstream release. Declare a fork, backport or unknown variant explicitly. Only exact points match. Installed results require the binary digest and the named experimental profile, including its settings. See [A3](research/implementation/A3.md) for the profiles and trace.

Register caller findings separately from rules with `catalogue({findings, rules})`. Each rule references a registered finding. The caller vouches for the cited evidence. Inspect `rulesFor('F33')` before excluding a finding with `catalogue(undefined, ['F33'])`. A direct assessment supplied as the third lookup argument includes the same subject, scope, feature, source and observed support. A definite or conflicting direct answer takes precedence. An unknown observation leaves the inference available. Both remain visible.

To set aside a single result, use the rule ID from a published reference. For example, to check how a proposed correction would affect one display:

```js
import {catalogue, createSession} from 'terminal-capabilities'

const rules = catalogue(undefined, [{rule: 'alacritty/0.11.0/osc8.parser'}])
const session = createSession({output: {kind: 'tty'}}, undefined, rules)
session.declare({kind: 'version', identity: 'alacritty 0.11.0 (8dbaa0b)'}, {responder: 0})
const report = session.snapshot().explain('hyperlink')
console.log(report.advice.action.text, report.parser.withdrawn) // plain-url and the excluded reference
session.close()
```

An unknown rule or finding ID throws. Pass a finding ID as a string and a rule ID in a `{rule}` object. The original catalogue, earlier snapshots and `rulesFor('F07')` retain the published interpretation. Only matching exclusions appear in `lookup().withdrawn`, the parser report and the native or wrapped candidate from `tmuxLink(client, rules)`. Supply the same catalogue to `planAudience(request, clients, complete, rules)` and use endpoint support from the corrected sessions. [Replay a rule offline](research/implementation/D2.3.md) from a source checkout.

## Identify the display before sending a link

```js
import {createSession} from 'terminal-capabilities'

const display = createSession({output: {kind: 'tty'}})
const first = display.snapshot().check('hyperlink') // unknown
// A launcher knows which executable is attached and has its trimmed --version output.
display.declare({kind: 'version', identity: 'alacritty 0.11.0 (8dbaa0b)'}, {responder: 0})
const next = display.snapshot().explain('hyperlink') // supported, include-url
display.close()
```

For a live query use `await session.probe({kind: 'version'}, {responder: 0})` with your coordinator. For saved XTVERSION bytes use `const reply = parseReply(bytes)` and, if `reply?.kind === 'version'`, `session.inject(reply, {responder: 0})`. Supply a responder only when the host can identify it. The display is at zero on a direct path or at `hops.length` on a path ending in a display. A numeric observation slot alone leaves attribution unknown. A declared build takes precedence over a reply, which displaces inherited hints. An unknown identity can therefore remove stale support. Read the raw identity locally with `read({kind: 'version'}, at)`.

[The identity comparison](research/implementation/D2.1.md) covers two exact executable outputs and two VTE replies. A matching engine can parse links even when its widget policy disables them. Supply a scoped `kind: 'state', value: 'disabled'` observation when the widget disables hyperlinks. An attributed version takes precedence over an unbound reading at the same slot. Inspect the latter with `readUnbound({kind: 'version'}, at)`. Keep the visible URL unless activation has been verified.

## Choose a tmux hyperlink route

```js
import {tmuxLink, createSession} from 'terminal-capabilities'

// One captured outer client. Use server build and client facts from the same attachment.
const client = {
  version: 'tmux 3.8a',
  binary: '39a70e227bf2bfc47211f356d86149b6e50ec4b7a506c031e23f39d3972548b0',
  term: 'xterm-256color',
  features: 'bpaste,ccolour,clipboard,cstyle,focus,title',
  request: 'default', visible: true, allowPassthrough: 'on'
}
const transport = tmuxLink(client) // route 'wrapped'
const session = createSession({output: {kind: 'tty'},
  path: {hops: [{kind: 'tmux', client}], end: 'display'}})
session.declare({kind: 'version', identity: 'alacritty 0.11.0 (8dbaa0b)'}, {responder: 1})
const report = session.snapshot().explain('hyperlink')
session.close()
```

Supply the release or `tmux -V` string, server executable SHA-256, outer `client_termname`, effective `client_termfeatures` (CSV or tokens), actual feature request and pane visibility. Read the effective `allow-passthrough` value. Use `'unsupported'` for a confirmed absent option. Omit unknown fields. Refresh the facts on client change. [The tmux comparison](research/implementation/D2.2.md) documents the measured configurations and limits.

`native` permits ordinary OSC 8. For `wrapped` the writer supplies a tmux DCS envelope with doubled escapes around the link. The route describes transport of a short frame to one visible client. If you supply a byte `limit` on a hop, the session leaves wrapping uncertain until `planAudience` checks your actual payload. Use this check for a shared write. A later redraw can replace opaque content. Use the fallback for `unavailable` (both routes excluded) or `unknown` (insufficient evidence). Inspect `transport.native` and `transport.wrapped` for the individual rule citations. Follow the session action for parser support, permission and visible URL policy. Pass the same optional catalogue to `tmuxLink`, `tracePath`, `createSession` and `planAudience` when testing a withdrawal.

## Write a diagnostic

```js
import {check, snapshot} from 'terminal-capabilities'

const target = {output: process.stderr, env: process.env}
const link = check('hyperlink', target)
const held = snapshot(target)
const sameLink = held.check('hyperlink')
```

The caller renders the text. A `use` action proposes OSC 8. Keep the visible URL for `include-url`. Use a label alone only after declaring `activation: 'exact'` for the current target and generation. On fallback print the plain URL or move the diagnostic elsewhere for `reroute`. Declare `role: 'machine'`, `overlap: 'machine'`, `formatter: {hyperlink: 'escape'}`, `path: 'unknown'` or `path: {blockedAt: 0}` when applicable. The direct default assumes an ordinary untransformed writer with no known intervening layer. Multiplexer hints make the path uncertain.

For a browser, supply a scoped support observation from the widget. Automatic links currently use explicit support and exact Alacritty and VTE parser evidence. Unknown versions stay unknown. A caller can pass its catalogue to `snapshot(target, rules)` or `check('hyperlink', target, rules)`. Explicit `links: 'always'` can request encoding despite uncertainty. It cannot remove a known denial or unsafe hit area. See [the installed writer comparison](research/implementation/A4.md).

## Detect colour per writer

```ts
import {snapshot} from 'terminal-capabilities'

const scope = {target: 'stderr', generation: 1, recipient: 'console'}
const view = snapshot({
  output: process.stderr, env: process.env, scope,
  terminfo: {term: 'xterm-256color', origin: 'local', status: 'found', values: {colors: 256, Tc: true}},
  observations: [{scope, operation: 'colour', source: 'host', when: 'before',
    kind: 'depth', basis: 'unforced', value: 8}]
})
const {inferred, depth, action} = view.check('colour')
```

Supply actual host data for each writer. Here the current eight-bit report narrows a matching RGB hint to indexed colour. The library reads no database or stream. The host can supply a count of 16,777,216 colours, a boolean `Tc` or `RGB` flag, full-width `RGB` channels (8 or `8/8/8`) or a nonempty `setrgbf` and `setrgbb` pair. Strings stay inert. Use the terminfo correction table for a stale value under the same name. A mismatched TERM is ignored.

Use `basis: 'unforced'` only for a reading independent of preferences. A reading like Node's `getColorDepth()` can reflect CI or force flags. Mark it `'effective'` to retain it for explanation only. The accepted bit depths are 1 (plain), 4 (basic), 8 (indexed) and 24 (RGB). Supply no reading when unavailable. An explicit `depth` takes precedence, followed by the lowest current unforced reading, then local hints. Inspect `depth.disagreement` and `view.explain('colour')`. An observation of a particular encoding can still establish its actual fidelity. Update the generation when the recipient changes.

## Resolve presentation preferences

```ts
const view = snapshot({
  output: process.stderr,
  env: process.env,
  colour: {source: 'flag', value: 'auto'},
  glyph: 'ascii'
})
const {inferred, requested, source, action} = view.check('colour')
const progress = view.check('motion')
const symbols = view.check('glyph')
const input = view.check('input.raw')
```

Supply your winning `call`, `flag`, `config` or `host` colour choice, or pass a pure `resolveColour(env)` returning a choice or `undefined` to defer. Explicit `auto` skips environment preferences. The [default order](design-docs/06-policy.md#a-deterministic-starting-policy) treats nonempty NO_COLOR as an opt-out, checks FORCE_COLOR, CLICOLOR_FORCE and CLICOLOR, then detects. Choices are `auto`, `never`, `minimum`, `basic`, `indexed` and `rgb`. A declared `depth` describes capability. A `pager` role declares an ANSI consumer. Ordinary pipes and CI default to plain output. A forced human pipe may carry colour. Machine output remains plain.

Use `motion: 'never'` for static output. Automatic motion needs positive evidence. The input decision uses the supplied reader and its grant. The library changes no modes. Glyph selection uses its own preference, observations and UTF-8 locale hint. Colour depth says nothing about font coverage or legibility. See [the caller comparison](research/implementation/A5.md).

## Choose a pointer gesture

```js
import {detectGestures} from 'terminal-capabilities'

const pointer = detectGestures(session.snapshot(), layout, trials)
const drag = pointer.choose('drag', ['control'])
if (drag.action.kind === 'track') editor.track(drag.action.tracking.action)
else if (drag.keyboard.kind === 'available') editor.bindKeys(drag.keyboard.binding)
```

Read the current tracking and encoding modes into the session. Each scoped
trial carries a shared attempt ID for the ordered frames of one gesture,
the exact layout snapshot, stimulus, modifiers, one wire frame,
the callback's one-based cell, and lists of mode replies while active and
after restoration. Pass the host's pixel unit and origin for pixel reports.
Use the bytes reaching the application after any pane conversion. A click
requires release with the same modifiers. A drag also needs press. Mark
reserved gestures with `reservedBy`. A live layout withdraws old choices on
refresh. Query again before acquiring. Preserve existing modes and undo
only accepted changes in reverse order.
[Installed editor, resize and next click](research/implementation/D8.5.md).

## Return a picker to its parent

Give `createPicker` a snapshot of the controlling writer with `inputs` for
the data pipe and the foreground terminal. Check `current().input.raw`.
If acquisition is needed the host enters raw mode and supplies updated facts.
Probe modes 2004 and 1004 separately before entry and again on resume.

```js
import {createPicker} from 'terminal-capabilities'

const picker = createPicker(session.snapshot())
const events = []
input.handoff((bytes, event) => {
  if (event) events.push(event)
  editor.feed(bytes)
})
for (const mode of [2004, 1004]) {
  if (picker.current().actions[mode] === 'enable') {
    picker.report(mode, 'enable', terminal.enable(mode))
  }
}
try {
  await editor.choose()
} finally {
  for (const mode of picker.exit().restore) {
    picker.report(mode, 'disable', terminal.disable(mode))
  }
  parent.returnInput(picker.current())
}
```

The host returns `accepted`, `failed` or `uncertain` for each write. Check
`restore` for outstanding work and `recheck` for uncertain changes. Use
`picker.recheck(freshView)` after new reports on that attachment. Run the
same cleanup on `suspend()` before `resume(freshView)`. Keep the callback
from `picker.observe` for one reader interval. Supply a known stimulus and
the actual callbacks from that trial. Silence without a stimulus leaves
delivery unknown. The dispatcher annotates the span ending each boundary
and forwards it intact, so events can be split across reads.
See the [two-pipe picker and editor trial](research/implementation/D8.4.md).

## Time a synchronised update

Draw immediately using `planFrame`. Ask about mode 2026 between frames through
the existing dispatcher. The host scheduler controls all writes.

```js
import {detectFrameWindow, planFrame} from 'terminal-capabilities'

const view = session.snapshot()
const frame = planFrame([{view, sink: 'panel', layout}], {label:'READY'})
const advice = detectFrameWindow(view, frame, input.inspect(), 'none')
if (frame.kind === 'write' && frame.current()) {
  const receipt = advice.update === 'pair' && panel.tryOpen() ? advice.acquisition : undefined
  try {
    panel.draw(frame.text)
  } finally {
    if (receipt) {
      const end = detectFrameWindow(session.snapshot(), frame, input.inspect(), receipt)
      if (end.update !== 'close-owned' || !panel.tryClose()) panel.keepPending(receipt)
    }
  }
}
```

Give each writer a stable sink name. Keep the original frame for cleanup.
A receipt belongs to the successful open on that attachment. A changed
layout can prevent a redraw while the same writer still needs its close.
If the writer disappears, pass `writable: false` in readiness and retain the
obligation on the original sink. Report `frameOpen` through host inspection
until close succeeds. Use `inherited` for someone else's open update. The
probe window describes general readiness. Each specific request is checked
again at commit. [Paint and probe measurements](research/implementation/D8.3.md).

## Choose a keyboard binding

Use `detectKeyboard` on isolated, paired gesture captures. Pass the complete
delivered bytes and actual callback identities. Set `held: true` on a deliberate
hold so a missing repeat counts against delivery. A tap cannot rule out repeat. Change `protocolGeneration`
when the mode changes on an existing attachment.

```js
import {detectKeyboard} from 'terminal-capabilities'

const scope = {provider: 'kitty', version: '0.51.1', route: 'direct',
  screen: 'alternate', attachmentGeneration: '1', protocolGeneration: '2'}
const key = {key: 'c', modifiers: ['ctrl']}
const release = {...key, phase: 'release'}
const keyboard = detectKeyboard(scope, [{scope, source: 'synthetic', stimulus: key,
  bytes: new TextEncoder().encode('\x1b[99;5u\x1b[99;5:3u'),
  callbacks: [{...key, phase: 'press'}, release]}])
keyboard.choose(release).action // 'bind'
```

The detector recognises ASCII legacy keys, modifyOtherKeys, numeric CSI-u and explicit
kitty event phases. Use the unshifted character or Tab, Enter, Backspace or Escape.
Modifiers are shift, alt, ctrl, super, hyper, meta, capsLock and numLock. Treat only
`bind` as verified. Conflicts, ambiguous aliases, injection and missing callbacks cannot
enable a binding. Optional `{scope, result, fence}` supplies the separate negotiation
report. See the [direct and pane comparison](research/implementation/D8.1.md).

## Choose a reader

A command with piped stdin can prompt through a foreground controlling terminal. Describe each input by its own name and observed mode, in preference order. The host opens the handles and owns the reader. A name is a local identifier and stays out of the returned choices.

```js
import {selectInput, createSession, planMouse} from 'terminal-capabilities'

const inputs = [
  {platform: 'posix', direction: 'input', handle: 'stdin', transport: 'pipe',
    foreground: false, reader: 'other'},
  {platform: 'posix', direction: 'input', handle: 'tty', isTTY: true,
    foreground: true, reader: 'caller', change: 'deny',
    termios: {canonical: true, echo: true, signals: true}}
]
const {line, raw} = selectInput(inputs)
// line selects index 1. raw declines.
const session = createSession({output: {kind: 'pipe'}, role: 'machine', inputs})
const view = session.snapshot()
const prompt = view.check('input.line')
const picker = planMouse(view, {mode: 1000, encoding: 'sgr', coordinates: 'cell'})
// picker.keyboardFallback.kind is 'line'. Dispatch a complete line to the prompt.
session.close()
```

`reader: 'caller'` means the host has granted this dispatcher the read. Require foreground access. On Windows supply the actual input console mode lookup using `mode: {status: 'read', flags}`. Read the input mode on the controlling device separately. For a raw-key binding, `inherited` leaves the existing mode untouched. For `acquire`, the host has explicitly granted a change. Save the actual settings, dispatch only after successful acquisition and restore in a finally block. For inherited POSIX input supply the observed `termios.vmin` and `termios.vtime`. A blocking one-key read requires 1 and 0 respectively. Read only the bytes the callback owns so queued input stays available to the next reader. Raw here describes ordinary key delivery with line buffering, local echo and signal processing disabled. It says nothing about a particular escape protocol.

Pass `inputs: []` when there is no reader. Omitting the list also supports an existing host dispatcher that explicitly supplies scoped permission and support. The snapshot checks additionally respect scoped refusals. A picker can report `available` for raw keys, `line` for a cooked binding, `unknown` for missing evidence or `blocked` for a refusal. Suspension expires access. Use `attach` with fresh facts and a new generation after a reader change. See the [installed comparison](research/implementation/D1.2.md).

## Diagnose and correct an answer

```js
import {snapshot} from 'terminal-capabilities'

const scope = {target: 'stderr', generation: 2, recipient: 'display'}
const declaration = {
  scope, operation: 'hyperlink', when: 'before',
  source: 'host', kind: 'support', value: false
}
const original = snapshot({output: process.stderr, scope, observations: [declaration]})
const revised = original.correctFor('hyperlink', 0, {...declaration, value: true})
const trace = revised.explain('hyperlink')
```

`trace.advice` is the same object as `revised.check('hyperlink')`. Compare `trace.original`, `trace.corrections`, `trace.parser` and `trace.evidence` to see what changed. Observations use their original zero-based positions. A correction can replace a current observation for the same operation, claim and recipient. It cannot change a past effect or grant a denied permission. Start a new generation for a changed client.

When a decision tries an alternative, `trace.related` shows the other operation's support, reasons, usability and observation indices. If curly underline falls back to single, find the `underline.single` support claim in `trace.evidence` and pass its index and a revised local claim to `view.correctFor('underline.curly', index, replacement)`. A rejected alternative stays visible. A skipped one cannot be edited through that decision. Use `view.correct(index, replacement)` for a snapshot-wide correction. Both return a new snapshot. See the [installed correction study](research/implementation/D1.3.md).

**Share the explanation only.** The local `input` and `capture()` contain private values. Reports use local aliases for arbitrary names, normalized versions and positions in the caller's rule list for custom identifiers. Published rules retain their finding references. A reason such as `links.forced` describes intent. Only `after` indexes observed outcomes. See [A6](research/implementation/A6.md) for the privacy and correction checks.

## Detect delivery from host observations

A renderer may know which clients are attached and still have no idea which one will answer a cursor request. Supply observations in order from the application to the display. This example uses the [measured tmux client](research/implementation/D9.1.md). Replace the sample values with current readbacks on your attachment.

```js
import {detectDelivery} from 'terminal-capabilities'

const destination = {
  writer: {output: {kind: 'tty'}},
  localPlatform: 'darwin',
  layers: [{kind: 'tmux', limit: 4096, client: {
    version: 'tmux 3.8a', term: 'xterm-256color', visible: true,
    binary: '39a70e227bf2bfc47211f356d86149b6e50ec4b7a506c031e23f39d3972548b0',
    features: 'bpaste,ccolour,clipboard,hyperlinks,cstyle,focus,title',
    request: 'hyperlinks', allowPassthrough: 'on'
  }}],
  display: {build: {product: 'xterm.js', version: '6.0.0'}}
}
const link = detectDelivery(destination, 'hyperlink')
const frame = new TextEncoder().encode('\\x1b]8;;https://example.org\\x07site\\x1b]8;;\\x07')
link.plan(frame).action                         // native
const cursor = detectDelivery(destination, 'cursor.query')
cursor.responder                                // 0, the pane answers a native request
cursor.plan(Uint8Array.of(27, 91, 54, 110), 'paired').action  // wrapped, for the display
```

`trace` follows the operation through the writer and layers. `endpoint` describes the display's support. `plan` checks the actual unwrapped payload and returns `native`, `wrapped`, `text` or `decline`. The renderer encodes the selected representation. Apply wrappers farthest first. Read `audience[0].opaque.steps` for each resulting byte count and limit. For text fallback include the destination. A display query needs an explicitly paired return channel. This check performs no I/O.

Use `plan` and the derived client for text, hyperlinks and cursor queries. For other operations inspect the trace and use the corresponding planner for permission, intent and cleanup. A call outside those three operations declines with `operation.policy-required`. A derived client retains its operation and catalogue, including withdrawals.

A host that independently observed the return of a wrapped cursor request can record it in a session on this path using `session.inject(reply, {responder: cursor.path.hops.length, via: 'wrapped'})`. An ordinary probe still addresses the native pane. Matching bytes alone cannot identify an outer responder.

Keep `input`, `path` and `evidence` local. The latter separates the process hint, each hop's build and settings, and the display's identity. Supply replies from `parseReply` only at the independently established origin. A current display version report displaces an environment hint. Supply a known executable as `display.build`. Mark a gap with `{kind: 'unknown'}`. Set `end: 'unknown'` when the tail is unaccounted for. Rebuild the observations after a client change.

Use `link.view.explain('hyperlink')` for the size-independent decision. Pass `link.client('paired')` to `planAudience` for the same operation. `measureFrame(bytes)` and `measureEnvelope(counts, forwarders)` let protocol encoders check their own framing and limits without retaining the payload. See [tests](test/layers.test.mjs) for both Screen orders and the [installed caller](research/implementation/layers.mjs) for Zellij and the two SSH channel types.

## Follow an operation through a pane

```js
import {snapshot, tracePath} from 'terminal-capabilities'

const view = snapshot({
  output: {kind: 'tty'},
  path: {hops: [{kind: 'layer', handles: {
    hyperlink: 'native', 'underline.curly': 'blocked', 'underline.single': 'native',
    text: 'native', 'cursor.query': 'answered'
  }}], end: 'display'}
})
const style = tracePath(view.input, 'underline.curly')
const {delivery, advice} = view.explain('hyperlink')
```

The style stops at hop 0 and single underline can reach the display. The link reaches the display boundary, where parser support still needs evidence. Declare hops from application to display. Use `{kind: 'unknown'}` for a gap or `end: 'unknown'` for an unidentified tail. Omitted operations on a layer stay unknown. `answered` identifies a known responder, `consumed` stops a mark locally and `wrapped` records a declared image route. Neither delivery nor a rewritten ID proves activation. The [E04 profiles](research/implementation/B1.md) apply only to their recorded builds and settings.

## Choose shared or private delivery

Call `chooseDelivery(request, {complete, members})` with observed destinations and return channels. An optional `privateWriter` is the host's index for an independently addressed output. For a common choice, write the selected representation once. For private delivery, apply each write to its listed writer. A wrapped choice includes its wrappers in application-to-display order. Apply them farthest first.

The planner prefers a common native or wrapped representation. It can upgrade common plain text when private writers cover the whole audience. When no common choice works, a private result can omit recipients. Inspect `members[i].included` and `reasons` before reporting delivery. Only use `complete: true` for known membership. The private action is available as `result.action` and is excluded from serialized explanations. See the [installed example](research/implementation/delivery.mjs).

## Follow changing terminal membership

Use `watchAudience({members, complete})` when a server holds long-lived connections to its recipients. Each member supplies a scope, a recipient as used by `chooseDelivery`, and an existing `Connection`. The watch uses that connection and leaves dispatch to its owner. Create a connection with its ordinary transport facts and use a fresh generation when binding the observed destination. Reuse the destination observation object while its facts hold.

Call `update` with the current membership after attachment or settings events. A changed relay, responder or recipient needs a fresh generation. Incomplete enumerations withhold a delivery choice. A confirmed detach suspends that member's connection, which can be resumed with a more recent generation. `subscribe` lets a server recompute its selection after an update or live report. `choose` checks the current request and membership again before returning a plan. Close the watch to suspend its members and release its subscriptions. Use the host's dispatcher for input across the handoff. See the [installed renderer](research/implementation/membership.mjs).

## Plan a broadcast

`planAudience({operation, payload, reply}, clients, complete)` evaluates delivery of a renderer’s bytes. Supply the captured input, endpoint support for this operation and return channel for each client. Set `complete` only for a known membership list. Inspect `audience` in input order for native delivery, wrapper sizes, channel pairing and reasons. A layer's operation-specific `overrides` take precedence over `handles`. Its optional `forward` describes an independent opaque path. The limit applies to the entire envelope in bytes. See [tested examples](test/audience.test.mjs).

Evaluate user intent and permissions before sending. A route does not grant permission. For a display query use `reply: 'required'`. Multiple responders on a shared pane cannot identify themselves by returning the same bytes. A local answer is separate from delivery to the display. After reattachment supply a new membership and generation even if the dimensions are unchanged.

## Recognise replies in the host input loop

Use `matchReply({kind: 'mode', mode: 2004}, completeFrame)` outside paste. A match carries the typed reply. A mode status of `unrecognised` is a real answer. Silence supplies no frame. For several interests, `parseReply(frame)` and `replyKey(reply)` let the host route a complete candidate once. See [B3](research/implementation/B3.md) for the supported seven-bit forms and [typed consumer](test/consumer.mts) for the byte adapter.

If the host owns raw bytes, call `createFramer(offer, release)` once for that stream. Feed chunks in order. Return true from `offer` only for a complete frame the current owner can claim. `release` receives all remaining bytes, including bracketed paste. Call `flush()` at the ambiguity deadline and before transferring ownership. It releases an incomplete control and leaves an ongoing paste opaque. The host decides how to treat ambiguous keyboard sequences. No reader, timer or stream mode is installed.

## Share a probe

For a byte stream use one `createDispatcher` for the lifetime of the host
reader. Supply the writer, clock, scheduler and readiness from that loop.

```js
import {createDispatcher, createSession} from 'terminal-capabilities'

const input = createDispatcher({...host, layout, release: editor.accept})
reader.on('data', input.feed)
const session = createSession(target, input.owner)
const result = await session.probe({kind: 'mode', mode: 2004})
session.close()
input.handoff(picker.accept)
```

A handoff retires requests for **all** subscribers on this reader. Closing a
single session affects just that session. Keep feeding chunks between probes.
Use `input.pending`, `input.pasting` and `input.flush()` for the host's prefix
timeout. The optional live layout retires cursor and window probes on grid changes. A late
reply still goes to the successor as input. Only certify a new ordering
boundary when the host can account for outstanding bytes. At final disposal,
`input.close()` flushes pending bytes and leaves the host reader and layout
alive. See [the installed stream example](research/implementation/input_loop.mjs).

For a host already supplying complete frames, create one `createCoordinator(host)` per physical input loop. Two callers can await `coordinator.probe({kind: 'mode', mode: 2004}, {timeoutMs: 150, signal})`. The default budget is 200 ms. Identical requests share the host’s write, with separate deadlines. See the [small installed example](test/consumer.mts) and the [two host adapters](test/probe-host.mjs).

* Supply monotonic milliseconds through `now` and a cancellable `schedule` at an absolute deadline. `claim` registers a complete-frame offer with the existing owner. Release unclaimed input in order. Unregister and flush undecided prefixes at transfer.
* `inspect` reports paired streams, ownership, echo, paste, open synchronized frames, buffered input and ordering. Only report ordered history with independent evidence. An empty local buffer alone cannot establish that a remote answer is no longer in flight.
* The host queues `write(query, begin, report)` if needed. Call `begin()` once immediately before sending the query. A false result cancels the send. Keep that check and the write synchronous with respect to ownership changes. Report sent, partial or failed. A host veto before begin may report skipped. Return an idempotent cancellation function. Use `queryBytes(query)` for one unwrapped request. The host owns any outer framing, input modes and restoration.
* A timeout or failed write after begin may leave a late reply. Inspect `possibleLateReply` and `coordinator.unresolved()`. A match with uncertain origin also leaves the shape unresolved. Use `retire()` for a change of owner and `suspend()` and `resume()` for suspension. Only certify `boundary()` after establishing ordering with no active requests. `close()` is final.

## Refine an interactive snapshot

```js
import {createSession} from 'terminal-capabilities'

const session = createSession(target, coordinator)
const first = session.snapshot()
render(first.check('hyperlink'), first.read({kind: 'mode', mode: 2004}))
const {snapshot: next, outcome} = await session.probe({kind: 'mode', mode: 2004})
render(next.check('hyperlink'), next.read({kind: 'mode', mode: 2004}))
```

The initial view is synchronous. `read(query, at)` returns a scoped reading or undefined. Observations default to the writer's slot at hop 0. A reading's `responder` is unknown unless the host supplies a verified hop with `session.probe(query, {responder: 1})` or a declared layer answers the cursor query. A local reply has no authority over the outer display. The host's monotonic `timing.sentAt` and `timing.receivedAt` measure from write commitment to the complete offered frame. This interval excludes time spent waiting to write.

Use `declare(reply, at)` for host declarations or `inject(reply, at)` for already parsed observations. Both work without a coordinator. Only inject a result after attributing it to the current attachment. Uncertain replies stay in the outcome without updating the view.

### Ask one question at a time

```js
const name = {kind: 'capability', name: 'Smulx'}
const {snapshot: sampled, outcome: reply} = await session.probe(name)
const advertisement = sampled.read(name)?.reply
const style = sampled.check('underline.curly')
```

* XTGETTCAP returns `present`, `refused` or a `value` with inert `valueHex` bytes. Ask for each name separately. A missing member can time out while another succeeds. Check `reply` for the exchange outcome. Local terminfo stays separate. The [measured underline](research/implementation/C2.md) survived a silent advertisement.
* For foreground or background use `{kind: 'colour', selector: 10}` or selector 11. The three hexadecimal components retain their precision. A pane default does not measure the [visible contrast](research/implementation/theme.md).
* For keyboard flags call `interpretKeyboard(outcome)` after probing `{kind: 'keyboard'}`. Zero is an observed mask. A DA1 response is a separate exchange. Supply a fence only with independent evidence of a complete write, ordered replies and the same responder. A timeout alone cannot prove absence. See [the keyboard study](research/implementation/keyboard.md).
* For `{kind: 'cursor'}` report `cursor: 'ambiguous'` in host readiness while a key could look like the response. The owner keeps unclaimed input. Call `session.invalidate('output')` on competing writes. Keep the raw coordinates. An [80-column pane reported column 81](research/findings.md#f56) at pending wrap.

Use `invalidate('resize')`, `invalidate('theme')` or `invalidate({mode: 2004})` as state changes. A session can suspend and resume. After `detach()`, `attach(nextTarget)` requires a new generation for a scoped target even if its dimensions are unchanged. `close()` releases this renderer’s interests. Keep the same coordinator across owners of a continuing input stream. Use a shared explicit scope for renderers observing the same client. For a physical ownership change retire all old interests through the coordinator. A new client cannot join an exchange still serving another scope. See the [handoff study](research/implementation/B5.md).

## Choose an encoding, mark and text fallback

`check('colour', target)` reports the inferred profile, requested colour and recommended encoding separately. Supply scoped `colour.rgb`, `colour.indexed` or `colour.basic` support for fidelity on this path. Inspect `encodings` for each delivery trace and reason. A confirmed lower level can replace an unavailable encoding. Check individual attributes like `bold`, `underline.dashed`, `underline.colour` and `underline.colour.reset` separately. A fancy underline can fall back to a supported single underline.

```js
import {capture, planPalette, planText, widthStrategy} from 'terminal-capabilities'

const scope = {target: 'widget', recipient: 'panel', generation: 1}
const input = capture({output: {kind: 'browser'}, scope, observations: [
  {scope, operation: 'text.copy', sample: 'مرحبا', source: 'widget',
    when: 'before', kind: 'support', value: true}
]})
planText(input, 'مرحبا').action       // preserve the message
planText(input, '✓', {ascii: 'OK'}).action // use OK until decoding and glyph are known
planPalette(input, 67).action       // skip without a grant and recovery
const widths = widthStrategy({grid: {id: 'panel', columns: 80, rows: 24},
  row: 5, provider: 'panel', version: '2', source: 'supplied', unicode: null,
  observations: [{text: '中', column: 1, cells: 2}]})
widths.lookup({grid: 'panel', row: 5, column: 1, text: '中'})?.cells // 2
```

Give each grid its own strategy. Measured cursor pairs are one-based [column, row]. An unknown sample returns null. `planText` keeps decoding, glyph coverage, shaping, bidirectional order, selection and copy independent for the exact sample. Its result contains your original text. Keep it local.

A live preview can obtain its original from the session. Use the same input owner as the rest of the renderer.

```js
import {readPalette} from 'terminal-capabilities'

const result = await session.probe({kind: 'palette', index: 67}, {responder: 0, timeoutMs: 150})
if (result.applied) {
  const profile = readPalette(result.snapshot, 67)
  // profile.original?.rgb preserves the exact reported digits
  // profile.action.kind stays 'skip' without independent write and rollback evidence
}
```

Name the responder only when you know the answering endpoint. The scope describes that recipient. For a pane that answers locally, declare `handles: {'palette.query': 'answered'}` on the layer. Its exact entry is in `profile.current.reply` with the answering hop in `profile.current.responder`. Only an attributed endpoint reply supplies `profile.original` for the display. Call `session.invalidate({palette: 67})` when the entry changes, or invalidate `'theme'` for a whole palette. Save a needed original before invalidation.

An optional third argument to `readPalette` accepts a controlled comparison for this scope, responder and index. Give `baseline`, `requested`, `changed` after push and set, `popped`, a second `preview` of the request and `recovered` after explicitly writing the baseline. Use RGB hex triples at the same reported precision. Only use measurements that still apply to this recipient. Inspect `measured` for mutation, paired stack and explicit recovery and `observations` for the facts behind the plan. A stack action still requires exclusive ownership of the palette stack. A read supplies no write grant.

For a preview with `planPalette`, supply `palette.set` support and permission, plus an exact original `{scope, index, rgb}` as the third argument or known `palette.push` and `palette.pop` support. Keep the original RGB hex strings. For a stack action, save before changing. Apply the indicated restore or pop in your own `finally` on the same recipient. Reset can lose a custom value. These helpers perform no I/O.

## Release only the appearance changes you own

`session.appearance` coordinates one instruction at a time. The renderer owns the bytes, the intended value and the host's ownership events. Use the scope of the current attachment. For a palette stack, exclusive ownership covers **all entries**.

```js
const change = session.appearance.acquire({
  operation: 'palette.set', index: 67, scope, ownership: 'exclusive', trial
})

if (change.kind === 'change') {
  function apply() {
    let step
    while ((step = change.next())) {
      // The host serializes each command with changes of owner.
      // For 'restore' encode step.original.rgb, preserving the reported digits.
      let outcome = 'unknown'
      try {
        outcome = host.writeAppearance(step)
      } finally {
        step.report(outcome)
      }
    }
  }

  try {
    apply()
    if (change.status() === 'held') await host.showPreview(change)
  } finally {
    change.release()
    apply()
  }
}
const unresolved = session.appearance.handoff()
```

This example uses synchronous writes. For asynchronous I/O, await the result before requesting another instruction. Dispatch immediately under the host's writer lock. Report `written`, `not-written` (definite no effect) or `unknown` (including partial writes) once per instruction. A second or retired report returns false. An interrupted push may still need a pop. Finish reporting any in-flight instruction even if release has begun. An outstanding report prevents another dispatch.

Use `ownership: 'inherited'` to leave existing state alone. Unknown ownership skips acquisition. Notify the handle with `change.changed('superseded')` on a newer parent choice, even when the new value looks identical. Use `change.changed('uncertain')` if you lost track. Notify before cleanup and cancel any queued writes. These changes retire the handle. A later pop could overwrite the parent. Pass unresolved work to the next owner, including the subject, scope and outstanding operation. The session withholds overlapping claims on that scope. After the host reconciles an item, call `session.appearance.resolved(item)` with the original handoff object. A copy or repeated acknowledgement returns false. Acknowledging a repair emits no command.

For `title.set`, `cursor.shape` and `cursor.colour`, supply `saved: {scope, operation, value}` for the original. The string `value` can be the original or a reference to it in your store. It travels as `savedValue` on restore and unresolved handoff. An empty title is valid. An absent value cannot authorize explicit restoration. A title with a verified stack can omit it. Encode `push`, `set`, `pop` or `restore` for the named subject. Support, permission and delivery still apply to each step. A new attachment or suspension retires old claims.

## Resize a grid and plan a reversible change

```js
import {createSession, readGeometry, planScreen, planMode} from 'terminal-capabilities'

const session = createSession({output: {kind: 'browser'}})
session.resize([{source: 'widget', cells: {columns: 80, rows: 21}},
                {source: 'writer', cells: {columns: 64, rows: 16}}])
session.inject({kind: 'mode', mode: 2026, status: 'reset'})
const view = session.snapshot()
readGeometry(view).supplied.writer.cells.columns // 64
planScreen(view.input, 'screen.alternate').action // fallback without a known exit
planMode(view, 2026).action // pair frame.open with frame.close
session.close()
```

Pass a hop index as the second argument to both `resize` and `readGeometry` for another grid. Resize replaces that hop's size observations and retires its position and window requests. Use `session.probe({kind: 'window', measure: 'cells'})` with your input owner. The other measures are `pixels` and `cellPixels`. Zero pixel extents stay unavailable. Read reports independently of supplied sizes, clipped estimates and cursor positions.

`planScreen` checks each operation on its route. For a paired change, supply support for both operations and initial `state` on the requested operation. For example, `screen.alternate` disabled means the main screen is active. It also needs `screen.main` support. Only describe a save slot as free or margins as default if you can verify that. Use ordinary output when the pair is missing.

`planMode` handles reporting focus (1004), bracketing paste (2004) and synchronized frames (2026). Read `status` for the reported setting and `observed` for separate evidence about the actual event or paint. A current reset reply confirms a mutable mode on that route. It cannot confirm the effect. Require `observed.usable` separately when the caller depends on delivery. An open or permanent mode stays untouched. When the plan says `pair`, the caller applies the operation and releases a change it made on the same recipient in `finally`. Invalidate the mode after a change, recheck on resume and keep cleanup independent of pending inquiries. Enabling focus reporting can itself generate input. Keep unframed paste away from a reply matcher when the source is ambiguous.

## Choose a host effect

```js
import {capture, planProgress, planAppearance, planAttention, planLifecycle} from 'terminal-capabilities'

const scope = {target: 'build', recipient: 'tab', generation: 2}
const input = capture({scope, output: {kind: 'browser'},
  observations: ['progress.update', 'progress.clear'].map(operation =>
    ({operation, scope, source: 'host', when: 'before', kind: 'support', value: true}))})

planProgress(input, 'progress-only').action // {kind: 'progress', protocol: '9;4'}
planProgress(input).action.kind // 'in-band' while the handler is unknown
planAppearance(input, 'title.set').action.kind // 'skip'
planAttention(input, {protocol: 99, recipients: 1, activate: true}).action.kind // 'skip'
planLifecycle(input, {protocol: 633, owner: 'ordinary', emitter: 'sole'}).marks.action.kind // 'skip'
```

Supply `progress-only` only when the host confirms the current recipient handles progress without alerts. A collision calls for ordinary text where safe. For temporary appearance changes supply `{scope, operation}` as the third argument only when holding the original value for that recipient. The caller restores it in cleanup, or pairs push and pop for a supported stack. Keep title, decorations, text cursor and pointer separate. Reset can discard a custom setting.

BEL, OSC 9, 99 and 777 need their own support and permission, including any required OS approval. Bind the plan to one recipient. For action reports and programmatic dismissal use 99 with an application-owned identifier. Declare `notice.action` and a paired return path for activation, `notice.close` for dismissal. Only a shell or its integration can own command marks. Supply an exit status only when observed. Directory disclosure requires a separate `shell.cwd` grant. The planners generate no events. See [the host comparisons](research/implementation/C6.md).

## Keep a keyboard fallback

Use `keyEventStrategy({scope, observations, preference, fallback: 'legacy'})` with a provider, version, route, screen and attachment generation. Ask `choose('ctrl+c', 'release')` separately from press and repeat. Only a matching event observed on the wire and at the application callback qualifies. Synthetic host input keeps its label. Injected bytes can test the application parser.

`planMouse(session.snapshot(), {mode: 1002, encoding: 'sgr', coordinates: 'cell'})` reports tracking, event coverage, coordinate units and keyboard access independently. Check the actual recipient after a pane conversion, resize or client change. Keep the keyboard action for a reserved or uncertain gesture. Never disable a mode inherited from the parent.


## Detect graphics on the current display

Pass the active session snapshot and its scope to `detectGraphics`. The selected Kitty query ID and DA1 evidence describe replies attributed to the same display. They are available in `evidence`. Placement, scrolling, deletion and multipart assembly have separate answers. Supply calibrated `trials` for these effects, or the measured add-on identity and effective settings for the xterm.js decoder. When the display or route changes, take a new snapshot and supply observations for it.

Call `graphics.check(operation)` to inspect route, scoped support and restrictions. Call `graphics.plan(candidates)` with the sizes and limits for the viewer's encoded candidates. Transport still needs its own permission. The host owns the encoder and any actual write or file resolution. See the [installed graphics caller](research/implementation/graphics.mjs).

## Select a transfer that fits the path

Give `selectTransfer(graphics.input, graphics, candidates)` the complete encoded command sizes from `measureFrame`, plus the known receiver input limit. A multipart candidate includes every command, including its terminator. A host assembler also supplies its reconstructed byte count and the decoder limit. A file or shared-memory candidate needs access to its exact reference at the receiver and a candidate grant. The graphics operation grant applies independently.

The selected index identifies the original candidate. Apply the candidate's wrapper recipe in order, then write with your own encoder and writer. Supply measured forwarding and relay limits for the actual display route. A text or skip action leaves candidate bytes and references with the caller. Refresh the graphics detection and selection when the capture changes. [Installed and live comparison](research/implementation/D10.2.md).

## Keep a preview on the current display

Use `createViewer(connection)` for one image tile that follows a live connection. Plan from current graphics observations, encoded candidates and a one-based tile position and extent. On scroll, invalidate the connection's output and pass the updated position. As the grid changes, the viewer can move a whole tile in from the right or bottom edge. Inspect `action.bounds` before sending the placement.

Commit the exact plan immediately before sending bytes and confirm the completed write with `placed(plan)`. Call `cancel(plan)` if the write is abandoned. When `remove()` authorizes Kitty deletion, commit that removal before sending it and confirm completion with `removed(removal)`. Call `cleared(plan)` after a caller-owned widget erasure. Only the host sends bytes to or clears a surface. [Installed viewer comparison](research/implementation/D10.3.md).

## Refine a Kitty preview with advanced graphics

Pass the issued viewer plan to `detectAnimation(plan, requiredFeatures)`. Request `image.kitty.frames` for new frame data and `image.kitty.animation` for playback. The composition and placeholder operations can be requested independently. The result explains each effect on this display and can keep an ordinary static tile or the viewer's text fallback.

Check `current()` before sending advanced commands. It authorizes the advanced action only after the viewer accepts the matching base placement. Use an ordinary visible encoding for static fallback. The caller owns the frame data, pixel composition rectangle, image IDs and placeholder cells. [Measured playback and fallbacks](research/implementation/D10.4.md).

## Choose a preview and keep private data local

```js
import {capture, planPreview, planClipboard, tmuxClipboard, clipboardOutcome} from 'terminal-capabilities'

const scope = {target: 'build', recipient: 'preview', generation: 1}
const operation = 'image.iterm.multipart'
const fact = {scope, operation, when: 'before', source: 'host'}
const input = capture({scope, output: {kind: 'tty'}, observations: [
  {...fact, kind: 'permission', value: 'allow'},
  {...fact, kind: 'support', value: true},
  {...fact, operation: 'image.iterm.cells', kind: 'support', value: true}
]})
const preview = planPreview(input, [
  {operation: 'image.iterm.single', sizing: 'cells', largestFrame: 266, limit: 128},
  {operation, sizing: 'cells', largestFrame: 81, limit: 128}
])
preview.action // {kind: 'preview', operation: 'image.iterm.multipart', index: 1}

tmuxClipboard('external', true) // 'blocked' for an application's OSC 52 write
planClipboard(input, {protocol: 52, direction: 'write', selection: 'clipboard',
  bytes: 16, limit: 32}).action.kind // 'skip' without a clipboard grant
clipboardOutcome('empty-frame') // 'ambiguous'
```

List preview candidates in caller preference order. Count the largest complete encoded string at the limiting hop. Declare support for the actual effect on that path. A Sixel advertisement alone is insufficient. Request `scrolling: true` when needed. Kitty requires placement, and a file or shared-memory candidate requires both an explicit grant and a resolvable reference at the receiver. Add required operations such as `requires: ['image.kitty.delete']`. Inline previews cannot request a download. The caller handles rendering, fallback and cleanup. See [display observations](research/implementation/C5.md).

For clipboard requests scope support and permission to the exact operation, for example `clipboard.52.primary.write` or `clipboard.5522.clipboard.read`. Supply an effective payload limit in bytes after accounting for framing and relay constraints. Use `tmuxClipboard` as a layer's handling declaration for application OSC 52 writes. Its optional third argument takes the measured outer envelope size and forwarding policy for an explicitly wrapped route. A paired return channel is required for reads. Pass only a matched result class to `clipboardOutcome`. Only an independent observation can verify the provider changed. No planner reads a selection or takes its content. See [private controls](research/implementation/C7.md).

## Choose an underline for a diagnostic

```ts
import {snapshot} from 'terminal-capabilities'
const diagnostic = snapshot({output: {isTTY: true}, build: {product: 'xterm.js', version: '6.0.0'}})
const {action} = diagnostic.check('underline.curly')
const choice = action.kind === 'use' ? action.encoding : action.text
```

Use SGR 4 for single, 4:2 for double and 4:3 for curly. Respect a plain or reroute result. A matching TERM and terminfo smul or Smulx template can suggest an encoding. A session can use a named reply bound to the display responder. Missing names and silence leave support unknown. With an intervening tmux, supply the visible client's version, binary digest, outer term and effective features in the path. A requested feature can differ from the applied one. Inspect `diagnostic.explain('underline.curly')` for the actual route and evidence. [The comparison](research/implementation/D5.1.md) separates stored style from visible paint.

### Keep underline colour separate

Check `underline.colour` for SGR 58 with the RGB form `58:2::r:g:b`, independently of foreground depth and shape. Check `underline.reset` to remove the shape with 24 and `underline.colour.reset` to restore foreground inheritance with 59. Inspect `inference?.reset` for the measured display effect and `action` for what to use on this path.

On xterm.js 6.0.0, 24 hides the line and retains its colour. A later line can bring the old colour back. 59 stores white, even when the foreground changes. A renderer that owns the entire row can reset all attributes and rebuild its style. If you cannot restore the surrounding attributes, omit the independent colour. The [installed comparison](research/implementation/D5.2.md) shows why the same RGB request can yield black through tmux.

## Plan a linked diagnostic

```js
import {snapshot, planSpan} from 'terminal-capabilities'

const view = snapshot({output: {kind: 'tty'}, env: {TERM: 'xterm-256color'},
  build: {product: 'xterm.js', version: '6.0.0'}})
const span = planSpan(view, {ownsStyle: true})
```

Respect `reroute` before writing anything. For `write`, apply `begin` first if present. Your encoder can then set `foreground`, `underline` and an independent RGB line colour when `tint` is true. For `link.kind === 'use'`, apply its route to both OSC 8 markers around the label. Close the link and perform the indicated reset before the next character. Print the URL separately unless `link.text` is `linked-label`. Only pass `ownsStyle: true` when you own the SGR state. A full reset at entry prevents a previous hidden tint from reappearing. If only 24 is available, an owner starting from a known untreated line can also pass `startsAtDefault: true` to allow an uncoloured underline. Without that observation the planner omits SGR on that path. The default leaves SGR untouched.

`style.reset` means SGR 0. `underline.reset` means SGR 24. On the measured widget the simplest linked line uses single underline and the widget reports `link.linkedUnderline` as dashed. Click activation requires separate observations. Inspect individual decisions with `view.explain`. A [working renderer](research/implementation/spans.mjs) and [receiver observations](research/implementation/D5.3.md) cover direct, tmux and Screen paths.

## Verify the action behind a displayed link

A host that intercepts link gestures can pass the observations to `planSpan` for each label. Give the snapshot a scope whose recipient identifies the widget handle. Advance the scope generation on reattachment or a route change. Use a new registration number each time a provider is installed and a new frame number on redraw.

```js
const current = {scope, provider: 'docs', registration: 2, frame: 8,
  row: 1, start: 2, end: 6, encoding: 'osc8', label: 'there', uri}
const observed = {subject: displayedAtMeasurement, gestures}
const result = planSpan(view, {activation: {current, observed}})
```

Positions are one-based inclusive cells on one row. Save the subject as it was when observing the clicks. Each gesture records `{row, column, callbacks}`. Each intercepted callback supplies `{provider, registration, uri, accepted}` and, when available, its actual `region` with row, start and end. Record an empty callback array for each quiet neighbour. Keep the raw records private. The library performs no clicks.

Use `assessActivation(view, {current, observed})` to check dispatch alone. Passing `current: null` reports a retired registration. A missing, incomplete or old sample keeps the address visible even with an earlier blanket assertion. A wrong callback on the current label suppresses OSC 8. A complete plain-text provider comparison cannot establish activation of a newly linked label. See [the installed widget](research/implementation/D5.4.md).

## Read the defaults of one surface

```js
import {createSession, readDefaults} from 'terminal-capabilities'

const session = createSession({
  output: {kind: 'tty'},
  path: {hops: [{kind: 'unknown'}], end: 'display'}
}, coordinator)

// Here the host knows the configured pane answers this request.
await session.probe({kind: 'colour', selector: 11}, {responder: 0})
const pane = readDefaults(session.snapshot())
const display = readDefaults(session.snapshot(), 1)
```

The host supplies the [coordinator](#share-a-probe) and owns input. Supply a responder only when you know which surface answers. Zero refers to the nearest surface. A reply without that attribution stays available via `readUnbound` and cannot establish a default. For a known host value use `session.declare({kind: 'colour', selector: 10, rgb: ['ff','ee','dd']}, {responder: 0})`.

Foreground and background each report `status` of `reported` or `unknown`. A report retains the source, hexadecimal channels, bits per channel in the report and any probe timing. Silence can leave one channel unknown. A pane answer leaves an unseen outer display unknown. Call `session.invalidate('theme')` on a theme change. The [detached comparison](research/implementation/D6.1.md) checks both selectors independently.

## Refine a renderer theme

```js
import {readTheme} from 'terminal-capabilities'

const surface = {responder: 0, reverse: false, transparent: false}
const first = readTheme(session.snapshot(), surface)
draw(first.variant)  // close any synchronized frame here
const update = await session.refineTheme(surface, {timeoutMs: 100})
if (update.kind === 'probe' && update.applied) {
  const next = readTheme(session.snapshot(), surface)
  if (next.defaults.generation === first.defaults.generation &&
      next.variant !== first.variant) draw(next.variant)
}
```

Choose the responder and effective cell state for each frame. Normal opaque cells use the reported background. Reversed cells use the foreground. Omitted flags describe ordinary opaque cells. Pass `'unknown'` for unresolved effects. Transparency, unknown effects or a missing sample give `neutral`. A light or dark hint describes the background. It carries no legibility guarantee.

Refinement asks only for a missing relevant channel. A concurrent caller gets `pending` and leaves completion to the initiating renderer. Known samples give `current` and an unresolvable background gives `unavailable`. Call `session.invalidate({theme: 0})` when only surface zero changes. Re-read the latest view and cell state before painting. See the [calibrated comparison](research/implementation/D6.2.md).
