import assert from 'node:assert/strict'
import test from 'node:test'
import {check, snapshot} from 'terminal-capabilities'
import {record} from './records.mjs'

const tty = {output: {isTTY: true}}
const pipe = {output: {kind: 'pipe'}}
const level = result => result.action.kind === 'use' ? result.action.encoding : 'plain'
const choose = (env, target = tty) => check('colour', {...target, env})

test('E05 • both writers of all original detector cases', () => {
  const outcomes = {
    baseline: 'indexed', 'stdout-redirected': 'plain/indexed', 'no-color': 'plain',
    'no-color-force-2': 'plain', 'force-color-0': 'plain', 'force-color-empty': 'indexed',
    'clicolor-0': 'plain', 'ci-false': 'indexed', 'term-dumb': 'plain',
    'term-xterm-only': 'indexed', 'vte-5000': 'indexed', 'vte-0.50.0': 'indexed',
    wezterm: 'indexed', 'tmux-colorterm': 'rgb', 'stderr-redirected': 'indexed/plain',
    'both-redirected': 'plain'
  }
  const rows = record('evidence/E05.json').rows
  assert.deepEqual(rows.map(r => r.id), Object.keys(outcomes))
  const differences = new Set()
  for (const {id, env, measured} of rows) {
    const [stdout, stderr = stdout] = outcomes[id].split('/')
    for (const [name, expected] of Object.entries({stdout, stderr})) {
      const writer = measured.writers[name]
      const actual = level(choose(env, {output: writer}))
      assert.equal(actual, expected, id + '/' + name)
      if (['plain', 'basic', 'indexed', 'rgb'][writer.colorLevel] !== actual) differences.add(id)
    }
  }
  assert.deepEqual([...differences], ['baseline', 'stdout-redirected', 'no-color', 'no-color-force-2',
    'force-color-empty', 'clicolor-0', 'ci-false', 'stderr-redirected'])
})

test('exact tokens, conflicting conventions, suppression and resolver precedence', () => {
  const defaults = {TERM: 'xterm-256color', CLICOLOR_FORCE: 'on', CLICOLOR: '0'}
  for (const token of ['0', 'false', '1', ' ', 'no']) {
    const result = choose({...defaults, FORCE_COLOR: '3', NO_COLOR: token})
    assert.equal(level(result), 'plain')
    assert.equal(result.source, 'NO_COLOR')
    assert.ok(result.reasons.some(r => r.rule === 'suppressed.FORCE_COLOR'))
  }
  for (const [token, expected] of [['0', 'plain'], ['false', 'plain'], ['1', 'basic'], ['2', 'indexed'],
    ['3', 'rgb'], ['', 'indexed'], ['true', 'indexed']]) {
    assert.equal(level(choose({...defaults, NO_COLOR: '', FORCE_COLOR: token})), expected)
  }
  for (const token of ['4', '2x', '01', 'FALSE', ' ']) {
    const result = choose({...defaults, FORCE_COLOR: token}, pipe)
    assert.equal(level(result), 'basic')
    assert.ok(result.reasons.some(r => r.rule === 'intent.malformed-force'))
  }
  for (const token of ['', 'false', '0']) {
    assert.equal(level(choose({...defaults, CLICOLOR_FORCE: token})), 'plain')
  }
  assert.equal(level(choose({CLICOLOR: '1'}, pipe)), 'plain')
  assert.ok(choose({CLICOLOR: 'maybe'}).reasons.some(r => r.rule === 'intent.malformed-clicolor'))
  assert.equal(level(choose({CLICOLOR_FORCE: 'maybe'}, pipe)), 'basic')
  const env = {...defaults, NO_COLOR: '1'}
  for (const source of ['flag', 'config', 'call', 'host']) {
    const result = choose(env, {...tty, colour: {source, value: 'auto'}, resolveColour: assert.fail})
    assert.equal(level(result), 'indexed')
    assert.equal(result.source, source)
  }
  let calls = 0
  const held = snapshot({...tty, env, resolveColour(e) { calls++; return e.NO_COLOR ? 'rgb' : 'auto' }})
  assert.equal(level(held.check('colour')), 'rgb')
  assert.equal(held.check('colour').inferred, 'indexed')
  assert.equal(calls, 1)
  assert.throws(() => choose(env, {...tty, resolveColour: () => 'bad'}), /preference/)
})

test('F20 • npm 11.21.3 split diagnostics and parseable complete JSON', () => {
  const {pairs} = record('implementation/npm-pairs.json')
  assert.equal(pairs.length, 5)
  for (const {request, stdout, stderr, key, exit} of pairs) {
    assert.equal(exit, 1)
    assert.equal(JSON.parse(stdout).error.code, 'ELSPROBLEMS')
    assert.ok(!stdout.includes('\x1b') && stderr.includes('tc-absent'))
    const actual = stderr.includes('\x1b[31m')
    assert.equal(actual, ['split/auto', 'split/NO_COLOR=0', 'split/FORCE_COLOR=0'].includes(key))
    const env = {TERM: 'xterm-256color', ...request.env}
    if (key.endsWith('=0')) {
      assert.equal(level(choose(env)), 'plain')
      assert.equal(level(choose(env, {...tty, colour: {source: 'host', value: 'auto'}})), 'indexed')
    }
    assert.equal(level(choose({...env, FORCE_COLOR: '3'}, {...pipe, role: 'machine'})), 'plain')
  }
})

test('F34 • real fzf and ripgrep outcomes on the same recipients under different preferences', () => {
  const {cli, interactive} = record('foundations/policy/E29.json')
  for (const [name, value] of [['absent', undefined], ['empty', ''], ['zero', '0'], ['one', '1']]) {
    const picker = interactive.find(r => r.name === 'default-' + name)
    const grep = cli.find(r => r.name === 'auto-' + name)
    const env = {NO_COLOR: value, TERM: 'xterm-256color'}
    assert.equal(picker.settings.NO_COLOR ?? undefined, value)
    assert.equal(grep.settings.NO_COLOR ?? undefined, value)
    assert.equal(picker.color_sgr, level(choose(env)) !== 'plain')
    assert.equal(grep.color_sgr, level(choose(env, pipe)) !== 'plain')
  }
  assert.equal(cli.find(r => r.name === 'always-over-no-color').color_sgr, true)
  assert.equal(choose({NO_COLOR: '1'}, {...pipe, colour: {source: 'flag', value: 'minimum'}}).action.forced, true)
  assert.equal(interactive.find(r => r.name === 'forced-default-denied').color_sgr, false)
  assert.equal(interactive.find(r => r.name === 'default-stale-dumb').color_sgr, true)
  assert.equal(level(choose({TERM: 'dumb'})), 'plain')
})

test('E38 • capture receiver bytes on a real pipe, with a separate pager pass', () => {
  const {trials} = record('evidence/E38.json')
  const expected = ['sink.redirected', 'colour.forced', 'colour.pager', 'sink.machine']
  assert.equal(trials.length, expected.length)
  for (const [i, {fifo, output, received, result, env, role}] of trials.entries()) {
    assert.ok(fifo)
    assert.equal(output, received)
    const bytes = Buffer.from(received, 'hex').toString()
    const clean = bytes.replace(/\x1b\[[0-9;]+m/g, '')
    assert.deepEqual(JSON.parse(clean), {status: 'ready'})
    assert.equal(bytes !== clean, i === 1 || i === 2)
    assert.equal(result.reasons[0].rule, expected[i])
    assert.equal(choose(env, {...pipe, role}).reasons[0].rule, expected[i])
  }
})

test('F41 • identical defaults cannot predict the reversed span or determine legibility', () => {
  const {runs} = record('foundations/colour/E36.json')
  for (const {child} of Object.values(runs)) {
    assert.deepEqual(child.steps.map(s => s.inverse), [false, true, false])
    for (const step of child.steps) {
      for (const code of [10, 11]) assert.equal(step[code].reply, child.steps[0][code].reply)
      const [span, plain, inverse, , reset] = step.screen.patches
      assert.deepEqual(reset, plain)
      assert.notDeepEqual(inverse.dominant, plain.dominant)
      assert.deepEqual(span.dominant, step.inverse ? inverse.dominant : plain.dominant)
    }
  }
  const result = choose({NO_COLOR: '0'}, {...tty, depth: 'rgb'})
  assert.equal(result.inferred, 'rgb')
  assert.equal(result.requested, 'never')
  assert.ok(!('legible' in result))
})

test('colour cannot enable motion, input, glyphs or links and cannot bypass denial', () => {
  const scope = {target: 'stderr', generation: 1, recipient: 'user'}
  const target = {...tty, scope, depth: 'rgb', glyph: 'ascii', env: {FORCE_COLOR: '3', LANG: 'en_US.UTF-8'}}
  const forced = snapshot(target)
  for (const op of ['motion', 'input.raw', 'hyperlink', 'glyph']) {
    assert.equal(forced.check(op).action.kind, 'fallback')
    assert.deepEqual(forced.check(op), check(op, {...target, env: {LANG: target.env.LANG}}))
  }
  const grant = {scope, source: 'host', operation: 'input.raw', when: 'before', kind: 'permission', value: 'allow'}
  const support = {...grant, kind: 'support', value: true}
  assert.equal(check('input.raw', {...target, observations: [grant, support]}).action.kind, 'use')
  assert.equal(check('input.raw', {...target, observations: [support]}).action.kind, 'fallback')
  const denied = {...grant, operation: 'colour', value: 'deny'}
  assert.equal(check('colour', {...target, observations: [denied]}).action.cause, 'permission.denied')
  assert.equal(check('motion', {...target, observations: [{...support, operation: 'motion'}]}).action.kind, 'use')
  const unicode = check('glyph', {...target, glyph: 'auto'})
  assert.deepEqual(unicode.action, {kind: 'use', encoding: 'unicode', fallback: 'ascii'})
  assert.equal(unicode.support, 'unknown')
  assert.equal(unicode.reasons[0].rule, 'glyph.utf8-locale')
  assert.equal(check('glyph', {...target, glyph: 'auto', observations: [
    {...support, operation: 'glyph', value: false}]}).action.text, 'ascii')
  assert.equal(choose({TERM: 'xterm', CI: '1'}).action.cause, 'sink.ci')
})
