// M06.5 and M08.4. An application owns the dispatcher, frame encoder, stream and schedule.
import {readFileSync} from 'node:fs'
import {createFramer, createSession, createCoordinator, queryBytes, planMode, planAudience} from 'terminal-capabilities'

function host() {
  let now = 0, offer, count = 0
  const timeline = [], keys = [], timers = new Map()
  const state = {owned: true, paired: true, echo: false, paste: false, frameOpen: false,
    buffered: 'empty', history: 'ordered'}
  const framer = createFramer(candidate => offer?.(candidate) ?? false, bytes => keys.push(...bytes))
  // [LAW:effects-at-boundaries] The input owner retains this dispatcher across library and client changes.
  function dispatch(raw) {
    timeline.push(['receive', now, Buffer.from(raw).toString('hex')])
    for (const b of Buffer.from(raw)) framer.feed(Uint8Array.of(b))
  }
  const owner = createCoordinator({
    now: () => now,
    inspect: () => ({...state, paste: framer.pasting, buffered: framer.pending ? 'pending' : 'empty'}),
    schedule(at, expire) {
      timers.set(expire, at)
      return () => timers.delete(expire)
    },
    claim(handler) {
      if (offer) throw Error('multiple owners')
      count++
      offer = handler
      return () => { offer = undefined }
    },
    write(query, begin, report) {
      if (begin()) {
        timeline.push(['send', now, Buffer.from(queryBytes(query)).toString('hex')])
        report('sent')
      }
      return () => {}
    }
  })
  return {owner, timeline, dispatch, state,
    advance(ms) {
      now += ms
      for (const [expire, at] of timers) if (at <= now) expire()
    },
    finish() {
      owner.close()
      framer.flush()
      return {count, timers: timers.size, active: !!offer, pending: framer.pending,
        bytes: Buffer.from(keys).toString('hex'), timeline}
    }}
}

function target(recipient, generation, path = 'direct') {
  const scope = {target: 'private-writer', generation, recipient}
  return {output: {kind: 'tty'}, scope, path, env: {COLORTERM: 'truecolor'},
    build: {product: 'alacritty', version: '0.11.0'},
    observations: ['hyperlink', 'underline.single', 'underline.colour'].map(operation =>
      ({scope, operation, when: 'before', kind: 'support', source: 'host', value: true}))}
}

async function renderer(trial) {
  const h = host()
  const destination = target('private-display', 1)
  const app = createSession(destination, h.owner)
  const picker = createSession(destination, h.owner)
  const question = {kind: 'mode', mode: 2004}
  const first = app.snapshot()
  const output = []
  const draw = (stage, data) => output.push({stage, hex: Buffer.from(data).toString('hex')})
  draw('first', '\x1b[HREADY')
  h.timeline.push(['frame', 0, 'READY'])
  const summary = view => ({mode: planMode(view, 2004).action, depth: view.check('colour').action,
    style: view.check('underline.curly').action, lineColour: view.check('underline.colour').action,
    identity: view.explain('hyperlink').parser.version})
  const initial = summary(first)
  h.state.frameOpen = true
  const unsafe = app.probe(question)
  draw('close', '\x1b[2;1HINPUT')
  h.timeline.push(['close', 0])
  h.state.frameOpen = false
  h.state.paired = trial !== 'disabled'
  const user = new AbortController()
  const other = picker.probe(question, {signal: user.signal})
  const current = app.probe(question)
  const second = picker.probe(question)
  user.abort()
  h.dispatch('x\x1b[200~a\x1b[?2004;1$yb\x1b[201~')
  h.advance(trial === 'late' ? 205 : 8)
  if (trial !== 'disabled') h.dispatch('\x1b[?2004;2$y')
  h.dispatch('y')
  const results = (await Promise.all([unsafe, other, current, second])).map(r => r.outcome)
  const revised = summary(app.snapshot())
  let failed = false
  if (revised.mode.kind === 'pair') {
    draw('enter', '\x1b[?2004h')
    h.timeline.push(['enter', revised.mode.operation])
    try {
      if (trial === 'error') throw Error('render interrupted')
      draw('redraw', '\x1b[2;1HPASTE')
      h.timeline.push(['redraw', 'PASTE'])
    } catch (e) {
      if (e.message !== 'render interrupted') throw e
      failed = true
    } finally {
      draw('release', '\x1b[?2004l')
      h.timeline.push(['release', revised.mode.finally])
      app.invalidate({mode: 2004})
    }
  }
  app.suspend()
  picker.suspend()
  app.resume()
  const resumed = summary(app.snapshot())
  picker.close()
  app.close()
  const result = h.finish()
  // The renderer parses released application input, including a possible unclaimed escape sequence.
  const events = Buffer.from(result.bytes, 'hex').toString()
    .split(/(\x1b\[200~[\s\S]*?\x1b\[201~|\x1b\[\?\d+;\d+\$y)/).filter(Boolean)
    .map(text => text.startsWith('\x1b[200~') ? {paste: text.slice(6, -6)}
      : text.startsWith('\x1b') ? {unhandled: text} : {text})
  return {trial, initial, revised, resumed, failed, output, events, results, ...result}
}

async function server(clients) {
  const h = host()
  const [a, b] = clients
  const original = createSession(target('private-one', 1, a.path), h.owner)
  const variable = createSession(target('private-two', 1, b.path), h.owner)
  const question = {kind: 'mode', mode: 2004}
  const frame = {operation: 'hyperlink', payload: Buffer.from('label'), reply: 'none'}
  const sizes = [{source: 'writer', cells: {columns: 80, rows: 24}}]
  original.resize(sizes)
  variable.resize(sizes)
  original.declare({...question, status: 'set'})
  function assess() {
    const views = [original.snapshot(), variable.snapshot()]
    const audience = views.map(v => ({input: v.input, endpoint: 'supported', channel: 'paired'}))
    return {links: views.map(v => v.explain('hyperlink')), generations: views.map(v => v.generation),
      widths: views.map(v => v.sizes().writer.cells.columns),
      paste: views.map(v => planMode(v, 2004).status),
      common: planAudience(frame, audience, true).action,
      returns: planAudience({...frame, reply: 'required'}, audience, true).reason}
  }
  const before = assess()
  // [LAW:domain-language] This question uses the named client's dedicated channel, not a broadcast.
  const old = variable.probe(question)
  variable.attach(target('private-three', 2, a.path))
  variable.resize(sizes)
  const retry = variable.probe(question)
  h.advance(40)
  h.dispatch('\x1b[?2004;1$yNEXT')
  const previous = (await old).outcome
  const replacement = (await retry).outcome
  const after = assess()
  original.close()
  variable.close()
  return {before, after, previous, replacement, ...h.finish()}
}

const payload = JSON.parse(readFileSync(0, 'utf8'))
if (payload.clients) console.log(JSON.stringify(await server(payload.clients)))
else {
  const rows = []
  for (const name of ['disabled', 'prompt', 'late', 'error']) rows.push(await renderer(name))
  console.log(JSON.stringify(rows))
}
