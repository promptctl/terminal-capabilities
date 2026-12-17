import assert from 'node:assert/strict'
import test from 'node:test'
import {capture, createSession, inspectEndpoint, snapshot, tracePath} from 'terminal-capabilities'
import {record} from './records.mjs'

const env = {TERM: 'xterm-256color'}
const fd = {platform: 'posix', direction: 'output', handle: '1'}
const widget = {kind: 'widget', handle: 'private-panel', widget: {columns: 80, rows: 21},
  backend: {columns: 64, rows: 16}, handlers: {hyperlink: 'private-first'}}
const view = endpoint => snapshot({...inspectEndpoint(endpoint), env})

test('E25 • WSL is a bridge. The selected descriptor can still be redirected', () => {
  const data = record('foundations/wsl/E25.json')
  for (const probe of [data.frontend_attempts.windows_terminal.probe, data.host_harness.probe]) {
    const isTTY = probe.fds['1'].isatty
    const answer = view({...fd, transport: 'wsl', isTTY})
    assert.equal(answer.vtOutput.rule, isTTY ? 'vt.terminal' : 'vt.redirected')
    assert.equal(answer.check('colour').action.kind, isTTY ? 'use' : 'fallback')
  }
  assert.equal(view({...fd, transport: 'wsl'}).vtOutput.status, 'unknown')
  assert.equal(view({...fd, transport: 'pty'}).check('colour').action.encoding, 'indexed')
  for (const transport of ['file', 'pipe']) {
    const output = inspectEndpoint({...fd, transport})
    assert.equal(snapshot({...output, env: {FORCE_COLOR: '3'}}).check('colour').action.text, 'plain')
    assert.equal(tracePath(capture(output), 'cursor.query').outcome, 'blocked')
    assert.throws(() => view({...fd, transport, isTTY: true}), TypeError)
  }
  assert.throws(() => view({...fd, transport: 'pty', isTTY: false}), TypeError)
  assert.throws(() => view({...fd, transport: 'file', destination: widget}), TypeError)
})

test('E26 • replacement is per widget and registration leaves parser and click unmeasured', () => {
  const current = structuredClone(widget)
  const remote = {...fd, transport: 'pipe', isTTY: false, destination: current}
  const target = () => ({...inspectEndpoint(remote), env, links: 'always'})
  const sibling = view({...widget, platform: 'browser', direction: 'output', handle: 'second'})
  const session = createSession(target())
  const before = session.snapshot()
  current.handlers.hyperlink = 'private-next'
  current.backend.columns = 80
  session.attach(target())
  const after = session.snapshot()
  for (const old of [before, sibling]) {
    assert.equal(old.input.receiver.handlers.hyperlink, 'private-first')
    assert.equal(old.input.receiver.backend.columns, 64)
    assert.equal(old.input.receiver.widget.columns, 80)
    assert.equal(old.vtOutput.rule, 'vt.widget')
  }
  assert.equal(after.input.receiver.handlers.hyperlink, 'private-next')
  assert.equal(after.input.output.kind, 'pipe')
  assert.equal(after.check('colour').action.encoding, 'indexed')
  assert.equal(after.check('hyperlink').support, 'unknown')
  assert.equal(after.check('hyperlink').action.text, 'include-url')
  const report = after.explain('hyperlink')
  assert.equal(report.registration, 'registered')
  assert.doesNotMatch(JSON.stringify(report), /private-/)
  assert.equal(after.explain('colour').registration, 'unreported')
  assert.equal(snapshot({...target(), formatter: {hyperlink: 'escape'}}).check('hyperlink').action.text, 'plain-url')
  delete current.handlers.hyperlink
  session.attach(target())
  assert.equal(session.snapshot().explain('hyperlink').registration, 'unreported')
  assert.equal(after.input.receiver.handlers.hyperlink, 'private-next')
  session.close()
})

test('a widget binding survives a pager and displaces the backend product hint', () => {
  const output = inspectEndpoint({...fd, transport: 'pipe', destination: widget})
  const path = {hops: [{kind: 'less', version: '668', options: ['-FRX'], output: 'tty'}], end: 'display'}
  const hint = {TERM_PROGRAM: 'Alacritty', TERM_PROGRAM_VERSION: '0.11.0'}
  assert.equal(snapshot({...output, env: hint}).check('hyperlink').support, 'unknown')
  const paged = snapshot({...output, env, path})
  assert.equal(paged.vtOutput.status, 'replay')
  assert.equal(paged.explain('hyperlink').registration, 'registered')
  const pty = snapshot({...inspectEndpoint({...fd, transport: 'pty', isTTY: true}), path, env})
  assert.equal(pty.check('colour').action.encoding, 'indexed')
  for (const direction of ['input', 'output']) {
    const destination = inspectEndpoint({platform: 'browser', handle: 'panel', direction, destination: 'replay'})
    assert.throws(() => view({...fd, destination}), TypeError)
  }
  const file = inspectEndpoint({platform: 'browser', handle: 'panel', direction: 'output', transport: 'file'})
  assert.equal(snapshot({output: {...file.output, isTTY: true}}).vtOutput.rule, 'vt.redirected')
})
