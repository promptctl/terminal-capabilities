import {assess, capture, inspectEndpoint} from 'terminal-capabilities'
import {detectColours, detectColoursSync, hasDarkBackground, type TerminalColours} from 'terminal-capabilities'

const startup: TerminalColours = await detectColours()
if (startup.foreground !== null || startup.background !== null) throw Error('Fabricated pipe colours')
const light = {env: {COLORFGBG: '0;15'}, query: 'never'} as const
if (detectColoursSync(light).theme !== 'light' || await hasDarkBackground(light)) throw Error('Lost hint')
if (typeof await hasDarkBackground() !== 'boolean') throw Error('Missing fallback')

const stdout = inspectEndpoint({platform: 'windows', direction: 'output', handle: 'stdout',
  transport: 'conpty', mode: {status: 'read', flags: 7}})
const unavailable = inspectEndpoint({platform: 'windows', direction: 'input', handle: 'stdin',
  mode: {status: 'unavailable'}})
if (!stdout.vt || stdout.output.kind !== 'tty' || unavailable.vt !== undefined ||
    'output' in unavailable) throw Error('Per-handle evidence lost')

const input = capture({output: {kind: 'browser'}, scope: {target: 'widget', generation: 1, recipient: 'view'}})
const claim = assess(input, 'hyperlink')
if (claim.support !== 'unknown' || claim.reasons[0].rule !== 'support.missing') {
  throw new Error('An undeclared widget has no support evidence')
}

import {catalogue} from 'terminal-capabilities'
const parser = catalogue().lookup({product: 'alacritty', version: '0.11.0'}, 'osc8.parser')
if (parser.inferred !== 'supported' || parser.matches[0]?.citation.finding !== 'F07') {
  throw new Error('Expected a sourced parser claim')
}

const correction = catalogue(undefined, [{rule: parser.matches[0].id}])
const correctedParser = correction.lookup({product: 'alacritty', version: '0.11.0'}, 'osc8.parser')
if (correctedParser.support !== 'unknown' || correctedParser.withdrawn[0]?.origin !== 'published' ||
    correctedParser.withdrawn[0].id !== parser.matches[0].id) throw Error('Targeted withdrawal')

import {check, snapshot} from 'terminal-capabilities'
const provided = snapshot({output: {isTTY: true}, terminfo: {origin: 'ssh', term: 'study',
  status: 'found', values: {colors: 8, Sync: {status: 'unavailable'}}, corrections: {colors: 256}}})
if (provided.check('colour').inferred !== 'indexed' ||
    provided.input.terminfo?.lookup('Sync').result.status !== 'unavailable' ||
    !provided.explain('colour').terminfo?.colors.corrected) throw Error('Lost description evidence')
const depthScope = {target: 'stderr', generation: 1, recipient: 'display'}
const depthView = snapshot({output: {isTTY: true}, scope: depthScope, observations: [
  {kind: 'depth', operation: 'colour', when: 'before', source: 'host', basis: 'unforced', value: 8, scope: depthScope}
]})
const depthAction = depthView.check('colour').action
if (depthAction.kind !== 'use' || depthAction.encoding !== 'indexed') throw Error('Scoped depth')

const target = {output: {isTTY: true}, env: {TERM_PROGRAM: 'Alacritty', TERM_PROGRAM_VERSION: '0.11.0'}}
const link = check('hyperlink', target)
if (link.action.kind !== 'use' || link.action.encoding !== 'osc8' ||
    snapshot(target).check('hyperlink').action.text !== 'include-url') throw Error('Installed link advice')

const diagnostic = snapshot({output: {kind: 'pipe'}, env: {FORCE_COLOR: '3'}})
const colour = diagnostic.check('colour')
if (colour.action.kind !== 'use' || colour.action.encoding !== 'rgb' || colour.inferred !== 'unknown') {
  throw Error('Forced output should preserve uncertainty')
}
if (diagnostic.check('motion').action.kind !== 'fallback') throw Error('Independent motion')

const scope = {target: 'stderr', recipient: 'view', generation: 1}
const observation = {scope, source: 'host', operation: 'hyperlink', when: 'before',
  kind: 'support', value: false} as const
const initial = snapshot({output: {isTTY: true}, scope, observations: [observation]})
const corrected = initial.correct(0, {...observation, value: true})
const report = corrected.explain('hyperlink')
if (report.original.action.kind !== 'fallback' || report.advice !== corrected.check('hyperlink') ||
    report.advice.action.kind !== 'use') throw Error('Corrected report')

import {tracePath} from 'terminal-capabilities'
const layered = snapshot({...target, path: {hops: [{kind: 'layer', handles: {
  hyperlink: 'native', 'underline.curly': 'blocked'}}], end: 'display'}})
if (layered.check('hyperlink').action.kind !== 'use' ||
    layered.explain('hyperlink').delivery.steps.length !== 2 ||
    tracePath(layered.input, 'underline.curly').at !== 0) throw Error('Ordered delivery')

import {planAudience} from 'terminal-capabilities'
const broadcast = planAudience({operation: 'cursor.query', payload: new Uint8Array([27, 91, 54, 110]),
  reply: 'required'}, [{input: layered.input, endpoint: 'supported', channel: 'unpaired'}], true)
if (broadcast.reason !== 'return.unpaired') throw Error('An output path cannot establish an input route')

import {createFramer, matchReply} from 'terminal-capabilities'
const unclaimed: number[] = []
let matched = false
const raw = createFramer(bytes => {
  const report = matchReply({kind: 'mode', mode: 2004}, bytes)
  matched = report.kind === 'matched' && report.reply.kind === 'mode' && report.reply.status === 'reset'
  return matched
}, bytes => unclaimed.push(...bytes))
raw.feed(Uint8Array.of(65, 27, 91, 63, 50, 48))
raw.feed(Uint8Array.of(48, 52, 59, 50, 36, 121))
if (!matched || unclaimed.join() !== '65') throw Error('Installed byte owner')

import {createCoordinator, type Offer} from 'terminal-capabilities'
let claimFrame: Offer | undefined
const coordinator = createCoordinator({
  now: () => 0, schedule: () => () => {},
  inspect: () => ({paired: true, owned: true, paste: false, frameOpen: false, echo: false,
    buffered: 'empty', history: 'ordered'}),
  claim(accept) { claimFrame = accept; return () => { claimFrame = undefined } },
  write(query, begin, report) {
    if (begin()) {
      claimFrame?.(query.kind === 'colour'
        ? Uint8Array.from('\x1b]11;rgb:0/0/0\x07', c => c.charCodeAt(0))
        : Uint8Array.of(27, 91, 63, 48, 117))
      report('sent')
    }
    return () => {}
  }
})
const negotiation = await coordinator.probe({kind: 'keyboard'})
if (negotiation.kind !== 'reply' || negotiation.reply.kind !== 'keyboard' ||
    negotiation.reply.flags !== 0 || claimFrame) throw Error('Synchronous responder')

import {createSession, interpretKeyboard, queryBytes} from 'terminal-capabilities'
const session = createSession({...target, path: {hops: [{kind: 'unknown'}], end: 'display'}}, coordinator)
const before = session.snapshot()
const update = await session.probe({kind: 'keyboard'})
if (!update.applied || before.read({kind: 'keyboard'}) ||
    update.snapshot.read({kind: 'keyboard'}, 1) || !update.snapshot.read({kind: 'keyboard'})) {
  throw Error('Installed session confused pane and display')
}
const mask = interpretKeyboard(negotiation)
if (mask.kind !== 'flags' || negotiation.timing.sentAt !== 0) throw Error('Installed keyboard')
const capability = {kind: 'capability', name: 'Smulx'} as const
if (!queryBytes(capability).length) throw Error('Expected a named request')
session.inject({...capability, status: 'refused'})
session.inject({kind: 'colour', selector: 11, rgb: ['1','22','3333']}, 1)
session.inject({kind: 'cursor', row: 5, column: 81})
session.invalidate('output')
const measured = session.snapshot()
if (measured.read({kind: 'cursor'}) || !measured.read({kind: 'colour', selector: 11}, 1) ||
    !measured.read(capability) || measured.check('underline.curly').action.kind !== 'fallback') {
  throw Error('Scope of installed reading')
}
session.close()

// [LAW:effects-at-boundaries] An installed renderer can choose BEL, text and even plain output.
function externalRenderer(styled: boolean) {
  return styled && link.action.kind === 'use'
    ? '\x1b]8;;https://example.org\x07label\x1b]8;;\x07!'
    : 'label https://example.org!'
}
if (externalRenderer(true) !== '\x1b]8;;https://example.org\x07label\x1b]8;;\x07!' ||
    externalRenderer(false) !== 'label https://example.org!' ||
    JSON.stringify(snapshot(target).check('hyperlink')) !== JSON.stringify(link)) {
  throw Error('Renderer lost control of the effect')
}

import {planText, widthStrategy, planPalette} from 'terminal-capabilities'
const widget = {target: 'panel', generation: 4, recipient: 'display'}
const cells = widthStrategy({grid: {id: 'panel', columns: 80, rows: 24}, row: 1,
  provider: 'panel', version: '2', source: 'supplied', unicode: null, observations: [{text: '中', column: 1, cells: 2}]})
const panel = capture({output: {kind: 'browser'}, scope: widget, observations: [
  {operation: 'text.copy', sample: '中', source: 'widget', when: 'before', kind: 'support', value: true, scope: widget}
]})
if (cells.lookup({grid: 'panel', text: '中', row: 1, column: 1})?.cells !== 2 ||
    !planText(panel, '中').copy.usable || planPalette(panel, 67).action.kind !== 'skip' ||
    diagnostic.check('bold').support !== 'unknown') throw Error('Presentation evidence')

import {planScreen, planMode, readGeometry, type GeometrySample} from 'terminal-capabilities'
const application = createSession({output: {kind: 'browser'}, scope: widget})
const local: GeometrySample = {source: 'widget', cells: {columns: 80, rows: 24}}
application.resize([local])
application.inject({kind: 'window', measure: 'pixels', width: 768, height: 0})
application.declare({kind: 'mode', mode: 2026, status: 'reset'})
const attached = application.snapshot()
if (readGeometry(attached).supplied.widget?.cells?.columns !== 80 ||
    readGeometry(attached).reported.pixels || planMode(attached, 2026).action.kind !== 'pair' ||
    planScreen(attached.input, 'cursor.hide').action.kind !== 'fallback') throw Error('Mode or screen evidence')
application.close()

import {planAppearance, planAttention, planLifecycle, planProgress} from 'terminal-capabilities'
if (planAppearance(input, 'cursor.shape').action.kind !== 'skip' ||
    planProgress(input).action.kind !== 'in-band' ||
    planAttention(input, {protocol: 99, recipients: 1}).action.kind !== 'skip' ||
    planLifecycle(input, {protocol: 633, owner: 'ordinary', emitter: 'unknown'}).marks.action.kind !== 'skip') {
  throw Error('Unsupported host effects')
}

import {planPreview, planClipboard, tmuxClipboard, clipboardOutcome, keyEventStrategy, planMouse} from 'terminal-capabilities'
const keyPlan = keyEventStrategy({scope: {provider: 'widget', version: '1', route: 'direct',
  screen: 'main', attachmentGeneration: '1'}, preference: ['csi-u'], fallback: 'legacy', observations: []})
if (keyPlan.choose('escape', 'press').outcome !== 'unmeasured' ||
    planMouse(attached, {mode: 1000, encoding: 'sgr', coordinates: 'cell'}).action.kind !== 'preserve' ||
    planPreview(input, [{operation: 'image.sixel', largestFrame: 94, limit: 128}]).action.kind !== 'text' ||
    planClipboard(input, {protocol: 52, selection: 'primary', direction: 'read', channel: 'unknown'}).action.kind !== 'skip' ||
    tmuxClipboard('external', true) !== 'blocked' || clipboardOutcome('empty-frame') !== 'ambiguous') {
  throw Error('Unexpected host action')
}

import {planDiagnostic, selectWriter, type Writer} from 'terminal-capabilities'
const writers: Writer[] = [{role: 'machine', output: {kind: 'pipe'}, sink: 'report'},
  {output: {kind: 'pipe'}, sink: 'report'}, {output: {kind: 'tty'}, sink: 'tty'}]
const profile = planDiagnostic(writers).action
if (profile.kind !== 'write' || profile.index !== 2 || profile.hyperlink.action.text !== 'plain-url' ||
    profile.colour.action.kind !== 'fallback' || (profile.text.action.kind satisfies 'write') !== 'write') throw Error('Diagnostic')
const destination = selectWriter(writers)
if (destination.action.kind !== 'write' || destination.action.index !== 2 ||
    destination.checks[1]?.action.kind !== 'reroute') throw Error('Aliased diagnostic')

import {selectInput, type InputHandle} from 'terminal-capabilities'
const handles: InputHandle[] = [
  {platform: 'posix', direction: 'input', handle: 'stdin', transport: 'pipe', foreground: false, reader: 'other'},
  {platform: 'posix', direction: 'input', handle: 'tty', foreground: true, reader: 'caller',
    termios: {canonical: true, echo: false, signals: true}, change: 'allow'}
]
const modes = selectInput(handles)
if (modes.raw.kind !== 'use' || modes.raw.index !== 1 || modes.raw.mode !== 'acquire' ||
    modes.line.kind !== 'use' || modes.line.index !== 1) throw Error('Keyboard binding')
const owner = createSession({output: {}, inputs: handles})
const observed = owner.snapshot()
const prompt = observed.check('input.line').action
if (prompt.kind !== 'use' || prompt.binding.kind === 'declared') throw Error('No prompt')
const cooked: 'line' = prompt.binding.mode
const fallback = planMouse(observed, {mode: 1000, encoding: 'sgr', coordinates: 'cell'}).keyboardFallback
if (fallback.kind !== 'available' || fallback.binding.kind === 'declared') throw Error('No key')
const keyMode: 'inherited' | 'acquire' = fallback.binding.mode
if (keyMode !== 'acquire' || cooked !== 'line') throw Error('Unexpected mode')
owner.close()

const simple = {scope, operation: 'underline.single', source: 'host', kind: 'support', when: 'before', value: true} as const
const span = snapshot({scope, output: {kind: 'tty'}, observations: [simple]})
const retry = span.correctFor('underline.curly', 0, {...simple, value: false}).explain('underline.curly')
if (retry.original.action.kind !== 'fallback' || retry.original.action.text !== 'underline.single' ||
    retry.advice.action.kind !== 'fallback' || retry.advice.action.text !== 'plain' ||
    !retry.related.some(item => item.operation === simple.operation && !item.usable && item.before[0] === 0)) {
  throw Error('Missing fallback correction')
}

const terminal = createSession({output: {kind: 'tty'}})
for (const [identity, expected] of [
  ['alacritty 0.10.1 (2844606)', 'unsupported'], ['alacritty 0.11.0 (8dbaa0b)', 'supported'],
  ['alacritty 0.11.1 (8dbaa0b)', 'unknown'], ['alacritty 0.11.0 (8dbaa0b) fork', 'unknown'],
  ['malformed', 'unknown']
] as const) {
  terminal.declare({kind: 'version', identity}, {responder: 0})
  const {support, action} = terminal.snapshot().check('hyperlink')
  if (support !== expected || action.text !== (expected === 'supported' ? 'include-url' : 'plain-url'))
    throw Error('Executable identity')
}
terminal.inject({kind: 'version', identity: 'VTE(7600)'}, {responder: 0})
if (terminal.snapshot().explain('hyperlink').parser?.version !== '0.76.0') throw Error('VTE identity')
terminal.close()

import {tmuxLink, type TmuxClient} from 'terminal-capabilities'
const clientFacts: TmuxClient = {
  version: 'tmux 3.8a', binary: '39a70e227bf2bfc47211f356d86149b6e50ec4b7a506c031e23f39d3972548b0',
  term: 'xterm-256color', features: 'bpaste,ccolour,clipboard,cstyle,focus,title',
  visible: true, allowPassthrough: 'on', request: 'default'
}
if (tmuxLink(clientFacts).route !== 'wrapped' ||
    tmuxLink({...clientFacts, allowPassthrough: 'off'}).route !== 'unavailable' ||
    tmuxLink({...clientFacts, features: 'hyperlinks', request: 'hyperlinks'}).route !== 'native' ||
    tmuxLink({version: '3.8a'}).route !== 'unknown') throw Error('Per-client link routes')
const tmuxSession = createSession({output: {kind: 'tty'},
  path: {hops: [{kind: 'tmux', client: clientFacts}], end: 'display'}})
tmuxSession.declare({kind: 'version', identity: 'alacritty 0.11.0 (8dbaa0b)'}, {responder: 1})
const routed = tmuxSession.snapshot().check('hyperlink').action
if (routed.kind !== 'use' || routed.route[0].kind !== 'wrapped' || routed.text !== 'include-url') {
  throw Error('Wrapped link and visible destination')
}
tmuxSession.close()

const converted = snapshot({output: {kind: 'pipe'}, env: {COLORTERM: 'truecolor'}, formatter: {colour: 'preserve'},
  path: {end: 'display', hops: [{kind: 'quantize', palette: 'xterm-256'},
    {kind: 'less', version: '668', output: 'tty', options: ['-FRX']}]}}).check('colour')
if (converted.action.kind !== 'use' || converted.action.encoding !== 'indexed') throw Error('Expected indexed foreground')

if (snapshot(stdout).vtOutput?.action !== 'controls') throw Error('Console processing')
const disabledConsole = inspectEndpoint({...stdout, mode: {status: 'read', flags: 3}})
const disabledColour = snapshot({output: disabledConsole.output, env: {FORCE_COLOR: '3'}}).explain('colour')
if (disabledColour.vtOutput?.rule !== 'vt.disabled' || disabledColour.advice.action.kind !== 'fallback') {
  throw Error('Inactive console')
}

const pane = {kind: 'widget', handle: 'display', handlers: {hyperlink: 'current'}} as const
for (const destination of [undefined, pane]) {
  const writer = inspectEndpoint({platform: 'posix', direction: 'output', handle: 'fd1',
    transport: 'pipe', isTTY: false, destination})
  const result = snapshot(writer)
  if (result.vtOutput?.action !== (destination ? 'controls' : 'literal') ||
      result.input.receiver?.handlers?.hyperlink !== destination?.handlers.hyperlink) throw Error('Widget relay')
}

const shape = snapshot({output: {kind: 'browser'}, build: {product: 'xterm.js', version: '6.0.0'}})
if (shape.check('underline.double').action.kind !== 'use') throw Error('Exact double underline encoding')

if (shape.check('underline.colour').action.kind !== 'use' ||
    shape.check('underline.reset').inference?.reset !== 'hidden-retains-colour' ||
    shape.check('underline.colour.reset').inference?.reset !== 'stored-white') throw Error('Line reset')

import {planAttributes, planSpan, type AttributePlan} from 'terminal-capabilities'
const nested: AttributePlan = planAttributes(shape, ['faint', 'italic'], ['bold'])
if (nested.kind !== 'write' || nested.close.join() !== 'italic.reset,intensity.reset,bold') throw Error('Nested attributes')
const labelled = planSpan(shape, {ownsStyle: true})
if (labelled.kind !== 'write' || labelled.link.kind !== 'use' || labelled.link.text !== 'include-url' ||
    labelled.link.linkedUnderline !== 'dashed' || !labelled.tint || labelled.reset !== 'style.reset') {
  throw Error('Diagnostic span')
}

import {assessActivation, type DisplayedLink} from 'terminal-capabilities'
const displayed: DisplayedLink = {scope: {target: 'terminal', recipient: 'widget', generation: 1},
  provider: 'links', registration: 2, frame: 4, row: 2, start: 4, end: 8,
  encoding: 'osc8', label: 'there', uri: 'https://example.org'}
if (assessActivation(shape, {current: displayed}).status !== 'unknown') throw Error('Unbound display')
if (planSpan(shape, {activation: {current: null}}).kind !== 'write') throw Error('Missing provider')

import {readDefaults} from 'terminal-capabilities'
const colours = createSession({output: {kind: 'browser'}, scope: widget})
colours.declare({kind: 'colour', selector: 11, rgb: ['0','aB','ccD']}, {responder: 0})
const defaults = readDefaults(colours.snapshot())
if (defaults.background.status !== 'reported' || defaults.background.bits[2] !== 12 ||
    defaults.foreground.status !== 'unknown') throw Error('Missing channel or precision lost')

import {readTheme, type ThemeSurface, type SessionSnapshot} from 'terminal-capabilities'
const renderer = createSession({output: {kind: 'tty'}, path: {hops: [{kind: 'unknown'}], end: 'display'}}, coordinator)
renderer.declare({kind: 'colour', selector: 11, rgb: ['f','f','f']}, {responder: 0})
const firstFrame = renderer.snapshot()
const display = {responder: 1}
const frames: string[] = []
function draw(view: SessionSnapshot, surface: ThemeSurface) {
  frames.push(surface.responder + '/' + readTheme(view, surface).variant)
}
draw(firstFrame, {responder: 0})
draw(firstFrame, display)
const refinement = await renderer.refineTheme(display)
const nextFrame = renderer.snapshot()
if (refinement.kind === 'probe' && refinement.applied &&
    readTheme(nextFrame, display).variant !== readTheme(firstFrame, display).variant) draw(nextFrame, display)
if (frames.join() !== '0/light,1/neutral,1/dark' || readTheme(firstFrame, display).variant !== 'neutral') {
  throw Error('Unexpected theme redraw')
}
renderer.close()

import {readPalette} from 'terminal-capabilities'
const previewSession = createSession({scope: widget, output: {kind: 'browser'}})
previewSession.declare({kind: 'palette', index: 67, rgb: ['f','Ab','1234']}, {responder: 0})
const entry = readPalette(previewSession.snapshot(), 67)
if (entry.original?.rgb[1] !== 'Ab' || entry.action.kind !== 'skip') throw Error('Read alone cannot grant set')
previewSession.invalidate({palette: 67})
if (readPalette(previewSession.snapshot(), 67).original) throw Error('Stale preview')

import type {AppearanceWrite, AppearanceHandoff} from 'terminal-capabilities'
const appearanceSession = createSession({scope:widget,output:{kind:'browser'},observations:[
  {scope:widget,operation:'title.set',source:'widget',when:'before',kind:'support',value:true}
]})
const titlePreview = appearanceSession.appearance.acquire({scope:widget,operation:'title.set',
  ownership:'exclusive',saved:{scope:widget,operation:'title.set',value:'custom'}})
if (titlePreview.kind !== 'change') throw Error('Expected a saved title')
const titleWrite: AppearanceWrite | undefined = titlePreview.next()
if (titleWrite?.kind !== 'set' || !titleWrite.report('written')) throw Error('Expected a set')
titlePreview.release()
const titleRestore = titlePreview.next()
if (titleRestore?.kind !== 'restore') throw Error('Expected restoration')
titleRestore.report('not-written')
const obligations: readonly AppearanceHandoff[] = appearanceSession.appearance.handoff()
if (obligations[0]?.reason !== 'failed' || obligations[0].savedValue !== 'custom') throw Error('Lost handoff')
if (!appearanceSession.appearance.resolved(obligations[0])) throw Error('Could not acknowledge repair')

import {detectGeometry, type Geometry} from 'terminal-capabilities'
const layout: Geometry = detectGeometry({isTTY: true, columns: 64, rows: 16})
if (layout.columns !== 64 || layout.rows !== 16 || layout.pixels.value) throw Error('Wrong layout')

import {calibrateWidth} from 'terminal-capabilities'
const calibrated = calibrateWidth(layout, {id: 'table', font: 'initial',
  providers: [{name: 'ascii', version: '1', measure: text => /^[ -~]*$/.test(text) ? text.length : undefined}]},
  [{text: 'x', cells: 1}])
const prediction = calibrated.measure('first row')
if (prediction.action !== 'fit' || prediction.cells !== 9) throw Error('Expected a measured label')

import {watchLayout, type Layout} from 'terminal-capabilities'
const live = watchLayout(() => layout)
const initialView: Layout = live.current
if (initialView.geometry.columns !== 64) throw Error('Missing initial layout')
const unsubscribe = live.subscribe(view => { if (view.width) throw Error('Unexpected calibration') })
live.refresh()
unsubscribe()
live.close()

import type {TextRenderer} from 'terminal-capabilities'
const face: TextRenderer = {grid: {id: 'editor', columns: 64, rows: 16}, font: 'example', glyphs: {'✓': 32},
  samples: [{text: '✓', decoded: '✓'}]}
const editorLayout = watchLayout(() => layout, () => ({renderer: face}))
const symbolPlan = editorLayout.current.planText?.('✓', {ascii: 'OK'})
if (symbolPlan?.action.kind !== 'preserve' || !symbolPlan.glyph.usable) throw Error('Missing symbol')
editorLayout.close()
const foreignWidget = inspectEndpoint({platform: 'browser', direction: 'output', handle: 'other',
  widget: {columns: 64, rows: 16}})
const foreignLayout = watchLayout(foreignWidget.output, () => ({renderer: face}))
if (foreignLayout.current.planText?.('✓', {ascii: 'OK'}).action.kind !== 'ascii') throw Error('Foreign evidence')
foreignLayout.close()
import {detectScreen, type ScreenCapabilities} from 'terminal-capabilities'
const drawing: ScreenCapabilities = detectScreen(capture({output: {isTTY: true},
  terminfo: {status: 'found', term: 'example', origin: 'host', values: {cup: 'move', smcup: 'enter'}}}), {buffer: 'main'})
if (!drawing.absolute.usable || drawing.alternate.usable) throw Error('Unpaired transition')
import {detectRegion, type ScrollRequest} from 'terminal-capabilities'
const bodyRows: ScrollRequest = {top: 2, bottom: 5, direction: 'down'}
if (detectRegion(input, layout, {}, bodyRows).action.kind !== 'decline') throw Error('Unobserved margins')

import {planFrame, type FramePlan} from 'terminal-capabilities'
const rendered: FramePlan = planFrame([{view: shape}], {label:'中Ω', attributes:['bold'], active:[]})
if (rendered.kind !== 'write' || rendered.action.kind !== 'append' || rendered.marks.open[0] !== 'bold') {
  throw Error('Append a styled diagnostic')
}

import {detectKeyboard, type KeyboardScope} from 'terminal-capabilities'
const keysScope: KeyboardScope = {provider:'host', version:'1', route:'direct',
  screen:'main', attachmentGeneration:'1', protocolGeneration:'2'}
const pressed = {key:'c', modifiers:['ctrl'], phase:'press'} as const
if (detectKeyboard(keysScope, [{scope:keysScope, source:'physical', stimulus:pressed,
  bytes: Uint8Array.of(3), callbacks:[pressed]}]).choose(pressed).action !== 'bind') throw Error('Ctrl+C')

import {createDispatcher, type Dispatcher} from 'terminal-capabilities'
const inputLoop: Dispatcher = createDispatcher({
  release: bytes => unclaimed.push(...bytes), now: () => 0, schedule: () => () => {},
  inspect: () => ({paired:true, owned:true, paste:false, frameOpen:false, echo:false,
    buffered:'empty', history:'ordered'}),
  write(_q, begin, report) {
    if (begin()) { inputLoop.feed(Uint8Array.of(27,91,63,48,117)); report('sent') }
    return () => {}
  }
})
if ((await inputLoop.owner.probe({kind:'keyboard'})).kind !== 'reply') throw Error('Immediate keyboard report')
inputLoop.close()

import {detectFrameWindow, type FrameWindow} from 'terminal-capabilities'
const painting = createSession({output:{kind:'browser'},path:'direct'})
painting.declare({kind:'mode',mode:2026,status:'reset'})
const paintView = painting.snapshot()
const firstDraw = planFrame([{view:paintView,sink:'ui'}],{label:'first'})
const windowAdvice: FrameWindow = detectFrameWindow(paintView,firstDraw,{
  owned:true,paired:true,echo:false,frameOpen:false,paste:false,buffered:'empty',history:'ordered'
},'none')
if (windowAdvice.update !== 'pair') throw Error('Installed frame window')

import {createPicker, type PickerState} from 'terminal-capabilities'
const nestedPicker = createPicker(createSession({output:{kind:'tty'},inputs:handles}).snapshot())
nestedPicker.observe({stimulus:'focus-lost', callbacks:[]})
const finished: PickerState = nestedPicker.exit()
if (finished.events['focus-lost'] !== 'filtered' || finished.restore.length) throw Error('Focus filtering')

import {detectGestures, type GestureDecision} from 'terminal-capabilities'
const pointerGrid = watchLayout({isTTY:true,columns:80,rows:24})
const gestured: GestureDecision = detectGestures(paintView,pointerGrid,[])
if (gestured.choose('wheel').action.kind === 'track') throw Error('Wheel needs delivery')
pointerGrid.close()

import {connectTerminal, readCapability, capability as selectCapability, geometryCapability, modeCapability, type Connection,
  type CapabilityAnswer, type Advice} from 'terminal-capabilities'
const ttyFacts = {output: {isTTY: true, columns: 90, rows: 24}, path: 'direct'} as const
const initialText: CapabilityAnswer<Advice['text']> = readCapability(ttyFacts, selectCapability('text'))
if (initialText.result.action.kind !== 'write') throw Error('Expected text')
const liveConnection: Connection = connectTerminal(ttyFacts)
const reports: (string | undefined)[] = []
const unsubscribeMode = liveConnection.subscribe(modeCapability(2004), answer => reports.push(answer.result))
liveConnection.declare({kind: 'mode', mode: 2004, status: 'reset'})
unsubscribeMode()
liveConnection.invalidate({mode: 2004})
if (reports.join() !== ',reset' || liveConnection.read(geometryCapability()).result.columns !== 90) {
  throw Error('Connection facts')
}
liveConnection.close()

import {detectDelivery, measureEnvelope, measureFrame, type Destination, type Delivery} from 'terminal-capabilities'
const peer: Destination = {writer: {output: {kind: 'tty'}}, localPlatform: 'darwin',
  layers: [{kind: 'ssh', implementation: 'AsyncSSH', version: '2.24.2', remotePlatform: 'linux', remotePty: true}],
  display: {build: {product: 'xterm.js', version: '6.0.0'}}}
const recipient: Delivery = detectDelivery(peer, 'cursor.query')
const cpr = new Uint8Array([27, 91, 54, 110])
if (recipient.plan(cpr, 'paired').action !== 'native' || recipient.responder !== 'display') throw Error('SSH route')
measureEnvelope(measureFrame(cpr), [{kind: 'screen', enabled: true, limit: 8}])

import {chooseDelivery, type Audience} from 'terminal-capabilities'
const audience: Audience = {complete: true, members: [{destination: peer, channel: 'paired'}]}
const choice = chooseDelivery({operation: 'cursor.query', payload: cpr, reply: 'required'}, audience)
if (choice.action.kind !== 'common' || choice.action.encoding !== 'native') throw Error('Common SSH route')

import {watchAudience, type Membership} from 'terminal-capabilities'
const changing: Membership = {complete: true, members: []}
const watched = watchAudience(changing)
if (watched.choose({operation: 'text', payload: new Uint8Array([65]), reply: 'none'}).action.kind !== 'decline') {
  throw Error('Empty live audience')
}
watched.close()

import {detectGraphics, type GraphicsObservation} from 'terminal-capabilities'
const graphicsScope = {target:'tile',recipient:'panel',generation:1}
const graphicsFacts: GraphicsObservation = {scope:graphicsScope, trials:[]}
const graphicsSession = createSession({scope:graphicsScope, output:{kind:'browser'}})
if (detectGraphics(graphicsSession.snapshot(),graphicsFacts).check('image.kitty.place').usable) throw Error('Unexpected image support')
graphicsSession.close()
import {selectTransfer, type ImageCandidate} from 'terminal-capabilities'
const transferSession = createSession({scope:graphicsScope, output:{kind:'browser'}})
const previewGraphics = detectGraphics(transferSession.snapshot(), graphicsFacts)
const previewCandidate: ImageCandidate = {operation:'image.kitty.inline', frames:[measureFrame(cpr)], receiverLimit:128}
if (selectTransfer(previewGraphics.input, previewGraphics, [previewCandidate]).plan.action.kind !== 'text') {
  throw Error('Unmeasured image should fall back to text')
}
transferSession.close()
import {createViewer, type PreviewPlan, type PreviewRemoval} from 'terminal-capabilities'
const typedViewerConnection = connectTerminal({scope:graphicsScope,output:{kind:'browser',columns:12,rows:8}})
const typedViewer = createViewer(typedViewerConnection)
const typedPreview: PreviewPlan = typedViewer.plan(graphicsFacts,[previewCandidate],{row:1,column:1,rows:2,columns:4})
const typedRemoval: PreviewRemoval = typedViewer.remove()
if (typedPreview.action.kind !== 'text' || typedViewer.commit(typedRemoval)) throw Error('Expected preview text')
typedViewer.close()
typedViewerConnection.close()
import {detectAnimation, type Animation} from 'terminal-capabilities'
const typedAnimation: Animation = detectAnimation(typedPreview,['image.kitty.animation'])
if (typedAnimation.action !== 'skip' || typedAnimation.current()) throw Error('Closed preview must not animate')
