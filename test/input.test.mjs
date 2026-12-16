import assert from 'node:assert/strict'
import test from 'node:test'
import {selectInput, snapshot, createSession, planMouse} from 'terminal-capabilities'
import {record} from './records.mjs'

const scope = {target: 'private-tty', recipient: 'private-person', generation: 1}
const request = {mode: 1000, coordinates: 'cell', encoding: 'sgr'}
const pipe = {platform: 'posix', direction: 'input', handle: 'stdin', isTTY: false,
  reader: 'caller', foreground: true, transport: 'pipe'}
const line = {...pipe, handle: 'private-terminal', transport: 'pty', isTTY: true,
  termios: {canonical: true, echo: true, signals: true}}
const raw = {...line, termios: {canonical: false, echo: false, signals: false, vmin: 1, vtime: 0}}
const target = {scope, output: {kind: 'pipe'}, role: 'machine', path: {blockedAt: 1}}

test('read a separate terminal without relying on the writer or taking another reader’s mode', () => {
  const result = selectInput([pipe, line])
  assert.deepEqual(result.line, {kind: 'use', index: 1, mode: 'line'})
  assert.equal(result.raw.kind, 'decline')
  assert.equal(selectInput([{...line, change: 'allow'}]).raw.mode, 'acquire')
  assert.equal(selectInput([{...raw, change: 'deny'}]).raw.mode, 'inherited')
  for (const input of [[], [pipe], [{...line, reader: 'denied'}], [{...raw, reader: 'other'}],
    [{...line, foreground: false}], [{...raw, foreground: 'unknown'}],
    [{...raw, termios: {...raw.termios, signals: true}}]]) {
    assert.equal(selectInput(input).line.kind, 'decline')
    assert.equal(selectInput(input).raw.kind, 'decline')
  }
  assert.throws(() => selectInput([line, raw]), /Duplicate/)
  assert.throws(() => selectInput([{...line, direction: 'output'}]), /input/)
  assert.throws(() => selectInput([{...line, termios: {canonical: true}}]), /termios/)
})

test('E24 • a failed ConPTY stdin lookup and an independently opened input device', () => {
  const child = record('foundations/windows/E24.json').conpty.child
  const win = {platform: 'windows', direction: 'input', handle: 'stdin', reader: 'caller', foreground: true}
  const stdin = {...win, mode: {status: 'failed', error: child.handles.stdin.error_code}}
  const device = {...win, handle: 'CONIN$', mode: {status: 'read', flags: child.console_device_handles.CONIN$.mode.mode_flags}}
  assert.equal(selectInput([stdin, device]).line.index, 1)
  assert.equal(selectInput([{...stdin, change: 'allow'}]).raw.kind, 'decline')
  for (const flags of [1, 4, 513]) {
    assert.equal(selectInput([{...win, mode: {status: 'read', flags}}]).raw.kind, 'decline')
  }
  assert.equal(selectInput([{...win, mode: {status: 'read', flags: 512}}]).raw.mode, 'inherited')
})

test('E81 • one binding for mouse fallback and CLI, also on denied and unowned handles', () => {
  for (const {job, name, target} of record('evidence/E81.json').rows) {
    if (job !== 'keyboard') continue
    const session = createSession(target)
    const view = session.snapshot()
    const picker = planMouse(view, request).keyboardFallback
    assert.equal(picker.capability, view.check('input.raw'))
    assert.equal(picker.kind, {allow: 'available', deny: 'blocked', absent: 'unknown'}[name])
    session.close()
  }
  for (const [candidate, expected] of [[raw, 'available'], [line, 'line'], [{...raw, reader: 'denied'}, 'blocked']]) {
    const view = createSession({...target, inputs: [pipe, candidate]}).snapshot()
    assert.equal(planMouse(view, request).keyboardFallback.kind, expected)
    assert.doesNotMatch(JSON.stringify(view.explain('input.raw')), /private-/)
  }
  const observations = ['input.raw', 'input.line'].map(operation =>
    ({scope, source: 'host', when: 'before', kind: 'permission', operation, value: 'deny'}))
  const denied = snapshot({...target, inputs: [{...line, change: 'allow'}], observations})
  assert.equal(denied.check('input.raw').action.text, 'unavailable')
  assert.equal(denied.check('input.line').action.kind, 'decline')
})

test('suspension expires access and resume cannot resurrect an earlier grant', () => {
  const inputs = [pipe, {...line, change: 'allow'}]
  const session = createSession({...target, inputs})
  const held = session.snapshot()
  inputs.pop()
  session.suspend()
  const noReader = () => assert.equal(planMouse(session.snapshot(), request).keyboardFallback.kind, 'blocked')
  noReader()
  session.resume()
  noReader()
  assert.equal(held.check('input.raw').action.binding.mode, 'acquire')
  session.attach({...target, scope: {...scope, generation: 2}, inputs: [raw]})
  assert.equal(session.snapshot().check('input.raw').action.binding.mode, 'inherited')
  session.detach()
  noReader()
  session.close()
  noReader()
})

test('inherited key delivery needs a blocking one-key read and a current owner', () => {
  for (const settings of [{vmin: 0}, {vmin: 2}, {vtime: 3}, {vmin: undefined}, {signals: true}]) {
    const input = {...raw, termios: {...raw.termios, ...settings}}
    assert.equal(selectInput([input]).raw.kind, 'decline')
    assert.equal(selectInput([{...input, change: 'allow'}]).raw.mode, 'acquire')
  }
  for (const candidate of [{...raw, reader: 'unknown'}, {...line, termios: undefined}, {...raw, foreground: 'unknown'}]) {
    const view = createSession({...target, inputs: [candidate]}).snapshot()
    assert.equal(planMouse(view, request).keyboardFallback.kind, 'unknown')
  }
  const kind = candidate => planMouse(createSession({...target, inputs: [candidate]}).snapshot(), request).keyboardFallback.kind
  assert.equal(kind({...raw, termios: {...raw.termios, vmin: 2}}), 'unknown')
  assert.equal(kind({...pipe, reader: 'unknown'}), 'blocked')
  let calls = 0
  const unstable = {...raw, get handle() { return ++calls === 1 ? line.handle : 'alias' }}
  assert.throws(() => selectInput([line, unstable]), /Duplicate/)
  assert.equal(calls, 1)
})

test('capture cannot revive a session closed while supplying the input list', () => {
  const session = createSession(target)
  assert.throws(() => session.attach({output: {}, get inputs() { session.close(); return [raw] }}), /changed/)
  assert.equal(session.snapshot().status, 'closed')
  assert.equal(session.snapshot().check('input.raw').action.text, 'unavailable')
})
