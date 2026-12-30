import assert from 'node:assert/strict'
import {chromium} from 'playwright-core'

async function load(guarded) {
  if ('process' in globalThis) throw new Error('Expected a browser without process')
  const hits = []
  const original = new Map()
  const keys = ['process', 'navigator', 'console', 'Deno', 'Bun', 'setTimeout', 'setInterval',
    'requestAnimationFrame', 'addEventListener', 'queueMicrotask', 'fetch', 'localStorage', 'performance']
  try {
    if (guarded) {
      for (const key of keys) {
        const descriptor = Object.getOwnPropertyDescriptor(globalThis, key)
        // [LAW:no-silent-failure] A changed host descriptor must fail the control.
        if (descriptor && !descriptor.configurable) throw new Error('Cannot instrument ' + key)
        original.set(key, descriptor)
        Object.defineProperty(globalThis, key, {configurable: true,
          get() { hits.push('read ' + key) }, set() { hits.push('write ' + key) }})
      }
      for (const key of keys) {
        void globalThis[key]
        globalThis[key] = null
        if (hits.shift() !== 'read ' + key || hits.shift() !== 'write ' + key) {
          throw new Error('Missing observation for ' + key)
        }
      }
    }
    const {chooseDelivery, detectDelivery, connectTerminal, readCapability, capability, geometryCapability, capture, catalogue, tmuxLink, check, snapshot, createFramer, matchReply, createCoordinator, inspectEndpoint,
      createSession, interpretKeyboard, planText, widthStrategy, planPalette, readGeometry, planScreen, planMode,
      planProgress, planAttention, planAppearance, planLifecycle, planPreview, planClipboard,
      keyEventStrategy, createDispatcher, createPicker, detectGestures, planFrame, detectFrameWindow, detectKeyboard, planMouse, planDiagnostic, selectWriter, selectInput,
      planAttributes, detectRegion, detectScreen, watchLayout, calibrateWidth, detectGeometry, detectColours, detectColoursSync, hasDarkBackground} = await import('/index.js')
    await import('/frame-consumer.mjs')
    const surface = inspectEndpoint({platform: 'browser', handle: 'panel', direction: 'output',
      widget: {columns: 80, rows: 21}, backend: {columns: 64, rows: 16}})
    const recipient = detectDelivery({writer: {output: surface.output}, layers: [],
      display: {build: {product: 'xterm.js', version: '6.0.0'}}}, 'cursor.query')
    if (recipient.responder !== 'display' || recipient.plan(new Uint8Array([27, 91, 54, 110]), 'paired').action !== 'native') {
      throw Error('Missing direct widget route')
    }
    const shared = chooseDelivery({operation: 'text', payload: new Uint8Array([65]), reply: 'none'},
      {complete: true, members: [{destination: {writer: {output: surface.output}, layers: []}, channel: 'unknown'}]})
    if (shared.action.kind !== 'common' || shared.action.encoding !== 'native') throw Error('Missing audience route')
    if (detectGeometry(surface.output).columns !== 80) throw Error('Expected the current widget grid')
    if (detectScreen(capture({output: surface.output})).alternate.usable) throw Error('Unknown state')
    const nested = planAttributes(snapshot({output: surface.output, build: {product: 'xterm.js', version: '6.0.0'}}), ['faint'], ['bold'])
    if (nested.close.join() !== 'intensity.reset,bold') throw Error('Intensity restoration')
    const panelLayout = watchLayout(() => detectGeometry(surface.output))
    if (panelLayout.current.geometry.columns !== 80) throw Error('Wrong live grid')
    const livePanel = connectTerminal({output: surface.output}, {layout: panelLayout})
    const seenColumns = []
    livePanel.subscribe(geometryCapability(), answer => seenColumns.push(answer.result.columns))
    if (readCapability({output: surface.output}, capability('text')).status !== 'available' ||
        seenColumns.join() !== '80') throw Error('Connection needs a first answer')
    livePanel.close()
    const mouseView = createSession({output:surface.output}).snapshot()
    if (detectGestures(mouseView,panelLayout,[]).choose('drag').action.kind === 'track') throw Error('No mouse trial')
    const hostGrid = panelLayout.current.geometry
    if (detectRegion(capture({output: surface.output}), hostGrid, {}, {top: 2, bottom: 4, direction: 'up'}).action.kind !== 'decline') throw Error('Unknown region')
    const editorLayout = watchLayout(() => hostGrid, () => ({renderer: {
      grid: hostGrid.cells.value && {...hostGrid.cells.value, id: 'panel'}, font: 'browser',
      glyphs: {x: 91}, samples: [{text: 'x', decoded: 'x'}]}}))
    if (!editorLayout.current.planText('x').glyph.usable) throw Error('Missing glyph observation')
    editorLayout.close()
    panelLayout.close()
    const labelWidth = calibrateWidth(detectGeometry(surface.output), {id: 'panel', font: 'initial',
      providers: [{name: 'ascii', version: '1', measure: text => text.length}]}, [{text: 'x', cells: 1}])
    if (labelWidth.measure('ab', 79).action !== 'edge') throw Error('Expected a right-edge warning')
    const passive = {env: {COLORFGBG: '0;15'}, query: 'never'}
    if (detectColoursSync(passive).theme !== 'light' || await hasDarkBackground(passive)) {
      throw Error('Passive colour hint')
    }
    if (!guarded && ((await detectColours()).theme !== 'neutral' || !await hasDarkBackground())) {
      throw Error('Browser without a terminal')
    }
    const colourWriter = {output: {kind: 'browser'}, env: {TERM: 'widget'},
      terminfo: {term: 'widget', origin: 'fixture', status: 'found', values: {RGB: '8/8/8'}}}
    if (check('colour', colourWriter).action.encoding !== 'rgb') throw Error('Direct colour')
    if (check('colour', {...colourWriter, path: {hops: [{kind: 'quantize', palette: 'xterm-256'}],
      end: 'display'}}).action.encoding !== 'indexed') throw Error('Indexed foreground')
    const display = createSession({output: {kind: 'browser'}})
    display.inject({kind: 'version', identity: 'VTE(7600)'}, {responder: 0})
    if (display.snapshot().check('hyperlink').action.text !== 'include-url') throw Error('Display identity')
    display.close()
    const corrected = catalogue(undefined, [{rule: 'vte/0.76.0/osc8.parser'}])
    const audit = createSession({output: {kind: 'browser'}}, undefined, corrected)
    audit.inject({kind: 'version', identity: 'VTE(7600)'}, {responder: 0})
    if (audit.snapshot().explain('hyperlink').parser.disposition !== 'withdrawn' ||
        audit.snapshot().check('hyperlink').action.text !== 'plain-url') throw Error('Withdrawn parser')
    audit.close()
    if (tmuxLink({version: 'tmux 3.8a'}).route !== 'unknown') throw Error('Missing tmux facts')
    if (selectInput([]).line.kind !== 'decline') throw Error('Unowned input')
    const destination = selectWriter([{output: {kind: 'browser'}}])
    if (destination.action.index !== 0) throw Error('Browser writer')
    const diagnostic = planDiagnostic([{output: {kind: 'browser'}, links: 'always', formatter: {hyperlink: 'escape'}}])
    if (diagnostic.action.hyperlink.action.text !== 'plain-url') throw Error('Quoted widget link')
    const consoleWriter = inspectEndpoint({platform: 'windows', direction: 'output', handle: 'stderr',
      mode: {status: 'read', flags: 4}})
    if (snapshot(consoleWriter).vtOutput?.rule !== 'vt.unprocessed') throw Error('Unprocessed console')
    const panel = inspectEndpoint({platform: 'browser', handle: 'panel', direction: 'output',
      widget: {columns: 80, rows: 21}, backend: {columns: 64, rows: 16}, handlers: {hyperlink: 'v2'}})
    if (panel.widget.columns !== 80 || panel.backend.columns !== 64 ||
        panel.handlers.hyperlink !== 'v2' || panel.vt !== undefined) throw Error('Widget evidence')
    const standalone = snapshot(panel)
    const via = provider => snapshot(inspectEndpoint({platform: 'posix', direction: 'output', handle: 'fd1',
      transport: 'pipe', destination: {kind: 'widget', handle: 'remote', handlers: {hyperlink: provider}}}))
    const originalPanel = via('first')
    const secondPanel = via('second')
    if (originalPanel.input.receiver.handlers.hyperlink !== 'first' ||
        secondPanel.input.receiver.handlers.hyperlink !== 'second' ||
        standalone.input.receiver.handlers.hyperlink !== 'v2' || standalone.vtOutput.rule !== 'vt.widget' ||
        secondPanel.explain('hyperlink').registration !== 'registered' ||
        secondPanel.check('hyperlink').support !== 'unknown') throw Error('Widget registration')
    const described = snapshot({output: panel.output, terminfo: {
      term: 'widget', origin: 'adapter', status: 'found', values: {colors: 256}}})
    if (described.check('colour').inferred !== 'indexed') throw Error('Browser description')
    if (planProgress(described.input).action.kind !== 'in-band' ||
        planAppearance(described.input, 'pointer.set').action.kind !== 'skip' ||
        planAttention(described.input, {protocol: 9, recipients: 1}).action.kind !== 'skip' ||
        planLifecycle(described.input, {protocol: 133, owner: 'ordinary', emitter: 'sole'}).cwd.action.kind !== 'skip') {
      throw Error('Unsupported widget effects')
    }
    const isolated = {provider: 'browser', version: '1', route: 'direct', screen: 'main',
      attachmentGeneration: '1', protocolGeneration: '1'}
    if (detectKeyboard(isolated, []).choose({key: 'x', modifiers: [], phase: 'press'}).action !== 'skip') {
      throw Error('An unmeasured browser binding was advertised')
    }
    const unknownKeys = keyEventStrategy({scope: {provider: 'browser', version: '1', route: 'direct',
      screen: 'main', attachmentGeneration: '1'}, observations: [], preference: ['csi-u'], fallback: 'legacy'})
    if (unknownKeys.choose('ctrl+c', 'press').kind !== 'fallback' ||
        planPreview(described.input, [{operation:'image.sixel', largestFrame:94, limit:128}]).action.kind !== 'text' ||
        planClipboard(described.input, {selection:'primary', protocol:52, direction:'read', channel:'paired'}).action.kind !== 'skip') {
      throw Error('Unsupported transfer or input')
    }
    const widths = widthStrategy({grid: {id: 'widget', columns: 80, rows: 21}, row: 1,
      provider: 'cell', version: '1', unicode: null, source: 'supplied', observations: []})
    if (widths.lookup({grid: 'widget', row: 1, column: 1, text: '中'}) !== null ||
        described.check('underline.dotted').action.text !== 'plain' ||
        planText(described.input, '✓', {ascii: 'OK'}).action.text !== 'OK' ||
        planPalette(described.input, 67).action.kind !== 'skip') throw Error('Unknown widget properties')
    let accepted = 0
    const unclaimed = []
    const input = createFramer(frame => {
      if (matchReply({kind: 'keyboard'}, frame).kind !== 'matched') return false
      ++accepted
      return true
    }, bytes => unclaimed.push(...bytes))
    input.feed(Uint8Array.of(65, 27, 91, 63))
    input.feed(Uint8Array.of(48, 117, 66))
    if (accepted !== 1 || unclaimed.join() !== '65,66') throw Error('Browser reply routing')
    const routed = []
    const loop = createDispatcher({release: b => routed.push(...b)})
    loop.feed(Uint8Array.of(27))
    loop.handoff(b => routed.push(66, ...b))
    loop.close()
    if (routed.join() !== '66,27') throw Error('Lost browser input prefix')
    let offerFrame, timers = 0
    const coordinator = createCoordinator({
      now: () => 1,
      schedule() { timers++; return () => timers-- },
      inspect: () => ({paired: true, owned: true, paste: false, frameOpen: false, echo: false,
        buffered: 'empty', history: 'ordered'}),
      claim(accept) { offerFrame = accept; return () => { offerFrame = undefined } },
      write(_query, begin, report) {
        if (begin()) {
          offerFrame(Uint8Array.of(27, 91, 63, 48, 117))
          report('sent')
        }
        return () => {}
      }
    })
    const reply = await coordinator.probe({kind: 'keyboard'})
    if (reply.kind !== 'reply' || reply.reply.flags !== 0 || timers || offerFrame) throw Error('Inline reply')
    if (reply.timing.sentAt !== 1 || reply.timing.receivedAt !== 1 || interpretKeyboard(reply).kind !== 'flags') {
      throw Error('Browser flags')
    }
    const live = createSession({output: panel.output})
    const panelView = live.snapshot()
    const menu = createPicker(panelView)
    if (menu.exit().restore.length) throw Error('Browser acquired an unseen picker mode')
    const panelPlan = planFrame([{view:panelView,sink:'panel'}],{label:'first'})
    if (detectFrameWindow(panelView,panelPlan,{frameOpen:true},'inherited').update !== 'preserve') {
      throw Error('Inherited browser update')
    }
    const ad = matchReply({kind: 'capability', name: 'TN'}, new TextEncoder().encode('\x1bP0+r544e\x1b\\'))
    if (ad.kind !== 'matched' || ad.reply.status !== 'refused') throw Error('Browser named refusal')
    live.inject(ad.reply)
    live.inject({kind: 'cursor', row: 5, column: 81})
    live.invalidate('output')
    if (live.snapshot().read({kind: 'cursor'}) || !live.snapshot().read(ad.reply)) throw Error('Grid expiry')
    live.resize([{source: 'writer', cells: {columns: 40, rows: 12}}])
    live.inject({kind: 'mode', mode: 2004, status: 'set'})
    const installed = live.snapshot()
    if (readGeometry(installed).supplied.writer.cells.columns !== 40 ||
        planScreen(installed.input, 'screen.alternate').action.kind !== 'fallback' ||
        planMouse(installed, {mode:1000,encoding:'sgr',coordinates:'cell'}).action.kind !== 'preserve' ||
        planMode(installed, 2004).action.cause !== 'mode.set') throw Error('Grid or inherited state')
    live.close()
    const scope = {target: 'widget', recipient: 'display', generation: 0}
    const label = {scope, operation: 'text', kind: 'support', value: true, when: 'before', source: 'widget'}
    const url = snapshot({scope, output: panel.output, observations: [label]})
    const updated = url.correctFor('hyperlink', 0, {...label, value: false})
    if (url.check('hyperlink').action.text !== 'plain-url' || updated.check('hyperlink').action.text !== 'reroute') {
      throw Error('Lost text correction')
    }
    const result = check('hyperlink', {output: {kind: 'browser'}, scope, observations: [
      {scope, operation: 'hyperlink', when: 'before', source: 'widget', kind: 'support', value: true}
    ]})
    if (result.action.kind !== 'use' || result.action.text !== 'include-url') throw Error('Browser advice')
    const claim = {scope, operation: 'hyperlink', when: 'before', source: 'widget', kind: 'support', value: false}
    const view = snapshot({output: {kind: 'browser'}, scope, observations: [claim], env: {TMUX: 'private-marker'}})
    const report = view.correct(0, {...claim, value: true}).explain('hyperlink')
    if (report.original.support !== 'unsupported' || report.advice.support !== 'supported' ||
        JSON.stringify(report).includes('private-marker')) throw Error('Browser trace')
    return hits
  } finally {
    for (const [key, descriptor] of original) {
      if (descriptor) Object.defineProperty(globalThis, key, descriptor)
      else delete globalThis[key]
    }
  }
}

export async function browserCheck(modules) {
  const browser = await chromium.launch({channel: 'chrome', headless: true})
  try {
    for (const guarded of [false, true]) {
      const page = await browser.newPage()
      await page.route('**/*', route => {
        const url = new URL(route.request().url())
        if (url.origin !== 'https://fixture.invalid') return route.abort()
        if (url.pathname === '/') return route.fulfill({contentType: 'text/html', body: '<!doctype html><script type="importmap">{"imports":{"terminal-capabilities":"/index.js"}}</script>'})
        const body = modules.get(url.pathname.slice(1))
        return body ? route.fulfill({contentType: 'text/javascript', body}) : route.abort()
      })
      await page.goto('https://fixture.invalid/')
      assert.deepEqual(await page.evaluate(load, guarded), [])
      await page.close()
    }
    return browser.version()
  } finally {
    await browser.close()
  }
}
