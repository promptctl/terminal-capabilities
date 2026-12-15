import assert from 'node:assert/strict'
import test from 'node:test'
import {check, snapshot} from 'terminal-capabilities'
import {record} from './records.mjs'

const env = {TERM_PROGRAM: 'Alacritty', TERM_PROGRAM_VERSION: '0.11.0'}
const direct = {output: {isTTY: true}, env}
const scope = {target: 'widget', generation: 1, recipient: 'view'}
const supported = {scope, operation: 'hyperlink', source: 'widget', kind: 'support', when: 'before', value: true}
const widget = {scope, output: {kind: 'browser'}, observations: [supported]}
const url = 'https://example.org/study'

function advise(target) {
  const result = check('hyperlink', target)
  assert.deepEqual(snapshot(target).check('hyperlink'), result)
  if (result.action.kind === 'fallback') assert.ok(!('route' in result.action))
  return result
}

test('retained installed CLI matrix • full bytes and reasons for both writers', () => {
  const rows = record('evidence/E37b.json').trials
  assert.equal(new Set(rows.map(t => t.writers.map(w => w.channel).join())).size, 4)
  for (const row of rows) for (const {tty, hex, link} of row.writers) {
    const expected = tty ? '[\x1b]8;;' + url + '\x1b\\there\x1b]8;;\x1b\\] ' + url : '[there] ' + url
    assert.equal(hex, Buffer.from(expected).toString('hex'))
    assert.equal(link.reasons[0].rule, tty ? 'links.available' : 'sink.redirected')
    assert.equal(advise({env, output: {isTTY: tty}}).action.kind, link.action.kind)
  }
})

test('a renderer can keep the URL while proposing an encoding', () => {
  for (const target of [direct, widget]) {
    const result = advise(target)
    assert.deepEqual(result.action, {kind: 'use', encoding: 'osc8', text: 'include-url', route: [{kind: 'native', at: 0}]})
    assert.equal(advise({...target, activation: 'exact'}).action.text, 'linked-label')
    assert.equal(advise({...target, path: 'unknown'}).action.cause, 'path.unknown')
    assert.equal(advise({...target, links: 'never'}).action.cause, 'links.disabled')
  }
  const old = advise({...direct, env: {...env, TERM_PROGRAM_VERSION: '0.10.1'}, links: 'always'})
  assert.equal(old.support, 'unsupported')
  assert.equal(old.action.kind, 'fallback')
  assert.equal(advise({...direct, env: {...env, TERM_PROGRAM_VERSION: '0.12.0'}}).support, 'unknown')
  assert.equal(advise({...direct, env: {...env, TMUX: 'synthetic'}}).action.cause, 'path.unknown')
  assert.equal(advise({...widget, path: {blockedAt: 0}, links: 'always'}).action.cause, 'path.blocked')
  assert.equal(advise({...widget, observations: [supported, {...supported, value: false}]}).support, 'conflict')
  assert.equal(advise({...widget, links: 'always', observations: [supported,
    {...supported, kind: 'permission', value: 'deny'}]}).action.cause, 'permission.denied')
})

test('F20 • framing is escaped by the logger and a shared sink needs a different route', () => {
  const rows = record('foundations/model/E21.json').slices.E15
  assert.ok(rows.direct.sinks.stderr.utf8.includes('\x1b]8;;https://example.org\x1b\\dependency help\x1b]8;;\x1b\\'))
  assert.ok(rows['display/auto'].sinks.stderr.utf8.includes('^[]8;;https://example.org^[\\dependency help^[]8;;^[\\'))
  assert.equal(advise({...direct, formatter: {hyperlink: 'escape'}}).action.text, 'plain-url')
  const shared = advise({...direct, links: 'never', overlap: 'machine'})
  assert.equal(shared.action.text, 'reroute')
  assert.equal(shared.reasons[0].rule, 'sink.shared-machine')
})

test('F27 and F31 • an over-wide hit or a replacement handler cannot justify hiding the URL', () => {
  const {direct: surface} = record('foundations/macos/E22.json').hosts.wezterm.surface
  assert.deepEqual(surface.clicks.map(([key, events]) => [key, ...events.slice(1)]),
    [['neighbour', url], ['label', url], ['right'], ['escaped'], ['fallback'], ['again', url]])
  assert.equal(advise({...widget, activation: 'unsafe'}).action.text, 'plain-url')
  const rows = record('foundations/browser/E26.json').cases
  for (const row of rows) {
    const [[, left], [, centre], [, right]] = row.clicks
    assert.deepEqual([left, right], [[], []])
    if (row.route === 'direct') {
      assert.equal(row.widget.text, '[there]')
      assert.deepEqual(centre, [{uri: url, accepted: row.history === 'reuse' || row.active}])
    } else {
      assert.deepEqual(centre, row.route === 'plain' && row.history === 'reuse' ? [{uri: url, accepted: true}] : [])
      if (row.route === 'plain') assert.deepEqual(row.clicks[3][1], [])
    }
  }
  assert.equal(advise(widget).action.text, 'include-url')
})

test('F32 • a pipe carrying the full grid and a Screen path losing the target on redraw', () => {
  const cases = record('foundations/transport/E27a.json').cases
  for (const path of ['direct', 'ssh-pipe', 'screen']) {
    for (const frame of cases[path].frames) {
      const links = frame.grid.labels[0].links
      assert.deepEqual(links, [null, ...Array(5).fill(path === 'screen' ? null : url), null])
    }
  }
  assert.equal(advise({...direct, output: {kind: 'pipe'}}).action.text, 'plain-url')
  assert.equal(advise({...direct, path: {blockedAt: 1}}).action.text, 'plain-url')
})

test('no write, query, timer or subscription even when evidence is missing', t => {
  const fail = () => assert.fail('unexpected side effect')
  const output = {isTTY: true, on: fail, once: fail, write: fail, read: fail}
  for (const method of ['setTimeout', 'setInterval']) t.mock.method(globalThis, method, fail)
  assert.equal(advise({output}).action.text, 'plain-url')
  assert.equal(advise({output, env}).action.kind, 'use')
})

test('explicit force is visible even on a supported endpoint behind an uncertain path', () => {
  const result = advise({...widget, path: 'unknown', activation: 'exact', links: 'always'})
  assert.equal(result.action.forced, true)
  assert.equal(result.action.text, 'include-url')
  assert.ok(result.reasons.some(r => r.rule === 'path.unknown'))
})

test('a declared fork defeats the upstream environment inference', () => {
  assert.ok(advise(direct).reasons.some(r => r.rule === 'identity.environment-hint'))
  const fork = advise({...direct, build: {product: 'alacritty', version: '0.11.0', variant: 'fork'}})
  assert.equal(fork.support, 'unknown')
  assert.equal(fork.action.kind, 'fallback')
})
