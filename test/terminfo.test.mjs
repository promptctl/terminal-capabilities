import assert from 'node:assert/strict'
import test from 'node:test'
import {describeTerminfo, snapshot} from 'terminal-capabilities'
import {record} from './records.mjs'

const output = {kind: 'tty'}
const term = 'study-xterm'
const origin = 'private-db'
const entry = {origin, term, status: 'found'}
const target = {output, env: {TERM: term}}

test('E27 • a usable description and a directly framed label answer different questions', () => {
  const {measurements, removed, source} = record('foundations/transport/container.json')
  assert.equal(removed, true)
  assert.deepEqual(measurements.map(row => row.installed), [false, true])
  for (const row of measurements) {
    assert.ok(row.removed && !row.exit && !row.stderr_bytes)
    const lines = Buffer.from(row.output, 'hex').toString().split('\r\n')
    assert.equal(lines[0], 'term=study-xterm tty=yes')
    assert.equal(lines.at(-2), '[\x1b]8;;https://example.org/study\x1b\\there\x1b]8;;\x1b\\]END')
    const found = lines[1] === 'description=0'
    assert.equal(found, row.installed)
    const terminfo = found ? {...entry, values: {
      colors: Number(lines[2].match(/^colours=(\d+)/)[1]), cup: source.match(/\tcup=(.+),/)[1]}}
      : {term, origin, status: 'missing'}
    const view = snapshot({...target, terminfo})
    assert.equal(view.input.terminfo.lookup('cup', 'string').result.status, found ? 'value' : 'missing')
    assert.equal(lines.at(-3), found ? 'cursor=\x1b[3;7Hexit=0' : 'cursor=exit=3')
    assert.equal(view.check('colour').inferred, found ? 'indexed' : 'unknown')
    assert.equal(view.check('hyperlink').support, 'unknown')
  }
})

test('the provider can report one exact distinction or an ambiguous sentinel', () => {
  const values = {colors: 0, cup: '\x1b[%p1%dH', RGB: false, Smulx: {status: 'cancelled'},
    Ms: {status: 'absent'}, Sync: {status: 'unavailable'}, Tc: {status: 'unknown-name'}}
  const db = describeTerminfo({...entry, values})
  values.Smulx.status = 'absent'
  const get = (key, type) => db.lookup(key, type).result
  assert.equal(db.origin, origin)
  assert.equal(get('colors', 'number').value, 0)
  assert.equal(get('cup', 'string').value, values.cup)
  assert.equal(get('RGB', 'boolean').value, false)
  assert.equal(get('colors', 'boolean').status, 'wrong-type')
  assert.deepEqual(['Smulx','Ms','Sync','Tc','Hls','constructor'].map(key => get(key).status),
    ['cancelled','absent','unavailable','unknown-name','unqueried','unqueried'])
  for (const status of ['missing','failed','unavailable']) {
    assert.equal(describeTerminfo({term, origin, status}).lookup('cup').result.status, status)
  }
  for (const value of [-1, NaN, {}, () => assert.fail('inert')]) {
    assert.throws(() => describeTerminfo({...entry, values: {cup: value}}), TypeError)
  }
  assert.equal(snapshot(target).input.terminfo, undefined)
})

test('F32 • stale SSH profile, correction and independent rejection all remain inspectable', () => {
  const {writer, channel} = record('foundations/transport/E27a.json').cases['ssh-pty']
  assert.ok(channel.pty && channel.closed && writer.restored)
  const scope = {target:'stderr', recipient:'remote', generation:2}
  const remote = {output, scope, env:{TERM:writer.term}}
  const stale = {...entry, term:writer.term, values:{colors:8, Ms:'secret-sequence'}}
  const corrected = {...stale, corrections:{colors:256}}
  assert.equal(snapshot({...remote, terminfo:stale}).check('colour').inferred, 'basic')
  const view = snapshot({...remote, terminfo:corrected, observations:[
    {source:'measurement', operation:'colour', kind:'support', when:'before', value:false, scope}]})
  const report = view.explain('colour')
  assert.equal(report.terminfo.colors.original.value, 8)
  assert.equal(report.terminfo.colors.result.value, 256)
  assert.equal(report.terminfo.colors.corrected, true)
  assert.equal(view.input.terminfo.summary('other').matches, false)
  assert.equal(view.input.terminfo.summary(writer.term).matches, true)
  assert.equal(report.advice.support, 'unsupported')
  assert.equal(report.advice.action.kind, 'fallback')
  assert.doesNotMatch(JSON.stringify(report), /private-db|secret-sequence/)
  assert.equal(snapshot({...target, terminfo:corrected}).check('colour').inferred, 'unknown')
  assert.equal(snapshot({...remote, terminfo:corrected, depth:'rgb'}).check('colour').inferred, 'rgb')
})

test('F33 • on-disk Hls, requested feature, effective feature and delivered label are independent', () => {
  const wrapped = record('foundations/builds/E28.json')
  const native = record('foundations/builds/E28c.json')
  const label = /\x1b\]8;([^;]*);https:\/\/synthetic\.invalid\/id\x1b\\LINK\x1b\]8;;\x1b\\/
  for (const row of wrapped.cases) {
    assert.equal(row.terminfo_sha256, native.controls.terminfo_sha256)
    const values = Object.fromEntries(Object.entries(row.terminfo_extensions)
      .map(([key, present]) => [key, {status: present ? 'present' : 'absent'}]))
    const db = describeTerminfo({...entry, term:row.description, values})
    assert.equal(db.lookup('Hls').result.status, 'absent')
    assert.equal(db.lookup('Ms').result.status, 'present')
    assert.equal(label.test(Buffer.from(row.output_hex, 'hex').toString()), row.option_value !== 'off')
  }
  for (const row of native.cases) {
    const output = Buffer.from(row.output_hex, 'hex').toString()
    assert.ok(output.includes('SAFE_CONTROL') && row.fixture_restored && row.server_cleaned)
    const effective = row.client_report.split('|')[3].split(',').includes('hyperlinks')
    assert.equal(row.delivery_eligible, (row.feature_requested === 'hyperlinks') === effective)
    const received = output.match(label)
    if (row.delivery_eligible) assert.equal(Boolean(received), effective)
    if (received) {
      assert.equal(received[1], 'id=tmux1')
      assert.equal(label.test(output.replace('/id', '/other')), false)
    }
  }
})
