import test from 'node:test'
import assert from 'node:assert/strict'
import {tmuxLink, catalogue, createSession, snapshot, planAudience} from 'terminal-capabilities'
import {record} from './records.mjs'

const grid = record('evidence/E86b.json')
const build = id => record('foundations/builds/' + id + '.json').cases
const link = 'hyperlink'
const target = client => ({output: {kind: 'tty'}, path: {hops: [{kind: 'tmux', client}], end: 'display'}})
const measured = grid.rows.map(row => ({
  version: grid.version, binary: grid.binary, term: row.before.client.split('|')[0],
  features: row.before.client.split('|')[3], request: row.request || 'default',
  visible: row.before.visible === '1|1', allowPassthrough: row.before.option
}))
const raw = row => ({version: row.version, binary: row.binary_sha256,
  term: row.client_report.split('|')[0], visible: true})

test('E86b • each client gets an encoding only for a verified route and parser', () => {
  for (const [i, client] of measured.entries()) {
    const expected = ['unavailable', 'wrapped', 'native', 'native'][i]
    const choice = tmuxLink(client)
    assert.equal(choice.route, expected)
    const s = createSession(target(client))
    assert.equal(s.snapshot().check(link).support, 'unknown')
    s.declare({kind: 'version', identity: 'alacritty 0.11.0 (8dbaa0b)'}, {responder: 1})
    const {delivery, advice} = s.snapshot().explain(link)
    assert.deepEqual(delivery.steps[0].tmux, choice)
    assert.equal(advice.support, 'supported')
    if (!i) {
      assert.equal(advice.action.kind, 'fallback')
      assert.equal(advice.action.text, 'plain-url')
    } else {
      assert.equal(advice.action.text, 'include-url')
      assert.equal(advice.action.route[0].kind, expected)
    }
  }
})

test('E28 and E28d • the pre-option build forwards. A missing readback has no such meaning', () => {
  for (const id of ['E28', 'E28d']) for (const row of build(id)) {
    const client = {...raw(row), allowPassthrough: row.setting}
    const choice = tmuxLink(client)
    assert.equal(choice.wrapped.support, row.link_uri_delivered ? 'supported' : 'unsupported')
    assert.equal(choice.route, row.link_uri_delivered ? 'wrapped' : 'unknown')
    assert.equal(tmuxLink(raw(row)).route, 'unknown')
    assert.equal(tmuxLink(client, catalogue(undefined, ['F33'])).route, 'unknown')
  }
})

test('E28c • requested and effective features differ on the excluded arm', () => {
  for (const row of build('E28c')) {
    const choice = tmuxLink({...raw(row), request: row.feature_requested, features: row.observed_client_features})
    assert.equal(choice.native.support, !row.delivery_eligible ? 'unknown' :
      row.osc8_delivered ? 'supported' : 'unsupported')
  }
})

test('missing identity, wrong build, hidden pane, partial request and nested wrapper stay uncertain', () => {
  for (const edit of [{version: undefined}, {binary: 'unmeasured'}, {visible: false}, {visible: undefined},
    {term: 'other'}, {version: 'tmux 3.8a-local'}, {features: undefined}, {features: 'nohyperlinks'}]) {
    assert.equal(tmuxLink({...measured[2], ...edit}).route, 'unknown')
  }
  const nested = target(measured[1])
  nested.path.hops.unshift(target(measured[2]).path.hops[0])
  assert.equal(snapshot(nested).explain(link).delivery.outcome, 'unknown')
  assert.equal(tmuxLink(measured[2], catalogue(undefined, ['F87'])).route, 'unknown')
})

test('client facts stay local and cannot change after capture', () => {
  const features = ['hyperlinks', 'private']
  const client = {...measured[2], features}
  const held = snapshot(target(client))
  features.length = 0
  client.visible = false
  const view = held.explain(link)
  assert.equal(view.delivery.steps[0].tmux.route, 'native')
  assert.ok(!JSON.stringify(view).includes('private'))
  assert.ok(!JSON.stringify(view).includes(grid.binary))
  assert.ok(Object.isFrozen(view.delivery.steps[0].tmux.native.rules))
})

test('one shared wrapper can serve two different clients, subject to size and catalogue', () => {
  const peers = limit => [measured[1], measured[3]].map(client => {
    const entry = target(client)
    entry.path.hops[0].limit = limit
    return {input: snapshot(entry).input, endpoint: 'supported', channel: 'paired'}
  })
  const request = {operation: link, payload: Buffer.from(grid.frame, 'hex'), reply: 'none'}
  assert.equal(planAudience(request, peers(500), true).action, 'wrapped')
  assert.equal(planAudience(request, peers(1), true).action, 'text')
  assert.equal(planAudience(request, peers(500), true, catalogue(undefined, ['F33'])).action, 'text')
})

test('a Screen hop stays Screen with extra client metadata. Mixed tmux declarations are rejected', () => {
  const entry = target(measured[1])
  const hop = entry.path.hops[0]
  Object.assign(hop, {profile: 'E04', version: '4.00.03'})
  assert.throws(() => snapshot(entry), /client or a profile/)
  hop.kind = 'screen'
  assert.equal(snapshot(entry).explain(link).delivery.outcome, 'blocked')
})

test('a size-constrained wrapper needs a measured payload and a hidden pane cannot promise text', () => {
  const limited = target(measured[1])
  limited.path.hops[0].limit = 0
  assert.equal(snapshot(limited).explain(link).delivery.outcome, 'unknown')
  assert.equal(snapshot({...limited, links: 'always'}).check(link).action.cause, 'path.payload-size')
  const hidden = target({...measured[2], visible: false})
  assert.equal(snapshot(hidden).explain('text').delivery.outcome, 'unknown')
})

test('RGB is independent of hyperlinks. Invalid request and option tokens are not evidence', () => {
  assert.equal(tmuxLink({...measured[2], features: 'RGB,hyperlinks'}).route, 'native')
  assert.throws(() => tmuxLink({...measured[0], request: 'hyperlink'}), TypeError)
  assert.throws(() => tmuxLink({...measured[0], allowPassthrough: 'none'}), TypeError)
})

test('shared wrappers cannot bypass a scoped link refusal', () => {
  const scope = {recipient: 'outer', target: 'tty', generation: 1}
  const input = target(measured[1])
  input.path.hops[0].limit = 500
  const request = {operation: link, payload: Buffer.from('label'), reply: 'none'}
  for (const [kind, value] of [['permission', 'deny'], ['state', 'disabled'], ['preference', 'never']]) {
    const view = snapshot({...input, scope, observations: [
      {kind, value, operation: link, source: 'host', scope, when: 'before'}
    ]})
    assert.equal(planAudience(request, [{input: view.input, endpoint: 'supported', channel: 'paired'}], true).action, 'text')
  }
})

test('the catalogue and client resolver agree when a requested feature failed readback', () => {
  const client = {...measured[0], request: 'hyperlinks'}
  assert.equal(tmuxLink(client).native.support, 'unknown')
  const raw = {product: 'tmux', version: '3.8a', profile: 'M02.3', binary: client.binary,
    setting: 'off', featureActive: false, request: 'hyperlinks'}
  assert.equal(catalogue().lookup(raw, 'native.delivery').support, 'unknown')
})

test('a generic caller rule cannot open a gate the client has disabled', () => {
  const rules = catalogue({findings: [{question: 'q', finding: 'f', method: 'm', evidence: 'e'}],
    rules: [{id: 'unconditional', finding: 'f', feature: 'passthrough.delivery',
      version: '3.4', product: 'tmux', supported: true},
      {id: 'other', finding: 'f', feature: 'passthrough.delivery', version: '3.4', product: 'tmux', supported: true}]
  }, [{rule: 'other'}])
  const client = {...raw(build('E28c')[2]), allowPassthrough: 'off'}
  const result = tmuxLink(client, rules)
  assert.equal(result.route, 'unknown')
  assert.deepEqual(result.wrapped.withdrawn, [{origin: 'caller', index: 1}])
  assert.deepEqual(result.wrapped.rules, [{origin: 'caller', index: 0}])
})

test('a broadcast uses the attributed endpoint even when passive hints disagree', () => {
  const entry = target(measured[1])
  entry.path.hops[0].limit = 500
  const session = createSession({...entry, env: {TERM_PROGRAM: 'alacritty', TERM_PROGRAM_VERSION: '0.10.1'}})
  session.declare({kind: 'version', identity: 'alacritty 0.11.0 (8dbaa0b)'}, {responder: 1})
  const view = session.snapshot()
  const request = {operation: link, payload: Buffer.from('label'), reply: 'none'}
  const client = {input: view.input, endpoint: view.check(link).support, channel: 'paired'}
  assert.equal(planAudience(request, [client], true).action, 'wrapped')
})

test('M29.1 • losing a native route preserves the wrapper and the earlier route', () => {
  const client = measured[3]
  const prior = tmuxLink(client)
  const rules = catalogue(undefined, [{rule: prior.native.rules[0].id}])
  const current = tmuxLink(client, rules)
  assert.equal(current.route, 'wrapped')
  assert.equal(current.native.reason, 'rule.withdrawn')
  assert.deepEqual(current.native.withdrawn, prior.native.rules)
  assert.deepEqual(current.wrapped, prior.wrapped)
  assert.deepEqual(tmuxLink(measured[2], rules), tmuxLink(measured[2]))
  assert.deepEqual(tmuxLink(client), prior)
})
