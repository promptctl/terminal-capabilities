import assert from 'node:assert/strict'
import test from 'node:test'
import {capture, inspectEndpoint, snapshot} from 'terminal-capabilities'
import {record} from './records.mjs'

const stdout = {platform: 'windows', direction: 'output', handle: 'stdout'}

function windows(handle, direction, result, transport) {
  const mode = result.get_console_mode ? {status: 'read', flags: result.mode_flags}
    : {status: 'failed', error: result.error_code}
  return inspectEndpoint({platform: 'windows', handle, direction, mode, transport})
}

test('E24 • identical mode errors occur on pipes and ConPTY, alongside usable console devices', () => {
  const {direct_console, redirected_pipes, conpty, cleanup} = record('foundations/windows/E24.json')
  assert.ok(cleanup.collector_owned_children_closed && conpty.child.mode_restoration.exactly_restored)
  for (const [handle, flags] of [['stdin', 503], ['stdout', 7], ['stderr', 7]]) {
    const direction = handle === 'stdin' ? 'input' : 'output'
    const direct = windows(handle, direction, direct_console.child.handles[handle])
    assert.equal(direct.mode.flags, flags)
    assert.equal(direct.vt, direction === 'output')
    const pipe = windows(handle, direction, redirected_pipes.child.console_api_handles[handle], 'pipe')
    const bridge = windows(handle, direction, conpty.child.handles[handle], 'conpty')
    assert.deepEqual(pipe.mode, {status: 'failed', error: 6})
    assert.deepEqual(bridge.mode, pipe.mode)
    assert.equal(bridge.vt, undefined)
    assert.equal(bridge.transport, 'conpty')
    if (direction === 'output') {
      assert.equal(capture(direct).output.kind, 'tty')
      assert.equal(capture(pipe).output.kind, 'pipe')
      assert.equal(capture(bridge).output.kind, undefined)
    }
  }
  const devices = conpty.child.console_device_handles
  const input = windows('CONIN$', 'input', devices.CONIN$.mode, 'conpty')
  const output = windows('CONOUT$', 'output', devices.CONOUT$.mode, 'conpty')
  assert.deepEqual([input.vt, output.vt, output.processedOutput], [false, true, true])
  assert.equal(capture(output).output.kind, 'tty')
  const {cursor_position, terminal_version} = conpty.child.queries
  assert.equal(cursor_position.response_hex, '1b5b313b3152')
  assert.ok(!conpty.host.output_hex.includes(cursor_position.stimulus_hex))
  assert.equal(conpty.host.host_responses[0].reply_hex, terminal_version.response_hex)
})

test('Only a measured mask on this handle describes its VT state', () => {
  const env = {WT_SESSION: 'present', WSL_DISTRO_NAME: 'Ubuntu', TERM: 'xterm-256color'}
  for (const mode of [undefined, {status: 'invalid'}, {status: 'unavailable'}, {status: 'failed', error: 6}]) {
    const host = inspectEndpoint({...stdout, mode, env, process: 'WindowsTerminal.exe'})
    assert.deepEqual(host.mode, mode)
    assert.equal(host.vt, undefined)
    assert.equal(host.output.kind, undefined)
    assert.equal(host.display, undefined)
    const {advice} = snapshot({output: host.output, env}).explain('colour')
    assert.equal(advice.action.text, 'plain')
    assert.equal(advice.action.cause, 'sink.redirected')
  }
  const mode = {status: 'read', flags: 512}
  const input = inspectEndpoint({...stdout, direction: 'input', handle: 'stdin', mode})
  assert.equal(input.vt, true)
  assert.equal(input.output, undefined)
  assert.equal(inspectEndpoint({...stdout, mode}).vt, false)
  mode.flags = 4
  assert.equal(input.mode.flags, 512)
  const output = inspectEndpoint({...stdout, mode})
  assert.equal(output.vt, true)
  assert.equal(output.processedOutput, false)
  assert.equal(snapshot(output).check('input.raw').action.cause, 'input.grant-required')
  for (const flags of [undefined, -1, 4.1, 2 ** 32, '7']) {
    assert.throws(() => inspectEndpoint({...stdout, mode: {status: 'read', flags}}), TypeError)
  }
})

test('E25 • a controlling terminal and matching desktop replies do not grant any fd a Windows mode', () => {
  const guest = record('foundations/wsl/E25.json')
  const native = record('foundations/windows/E24.json')
  assert.ok(guest.cleanup.isolated_distro_unregistered && native.cleanup.collector_owned_children_closed)
  const fd = (probe, handle) => inspectEndpoint({platform: 'posix', transport: 'wsl', handle,
    direction: handle === '0' ? 'input' : 'output', isTTY: probe.fds[handle].isatty})
  const redirected = guest.process_stream_control.probe
  const bridge = guest.host_harness.probe
  assert.equal(redirected.controlling_tty, 'controlling-tty')
  assert.deepEqual(redirected.controlling_tty_cells_before, {columns: 120, rows: 30})
  assert.deepEqual(['0', '1', '2'].map(n => fd(redirected, n).isTTY), [false, false, false])
  assert.deepEqual(['0', '1', '2'].map(n => fd(bridge, n).isTTY), [true, false, false])
  assert.equal(bridge.queries.cursor_position.status, 'silent')
  for (const name of ['windows_terminal', 'conemu']) {
    const local = native.frontends[name].probe
    const remote = guest.frontend_attempts[name].probe
    assert.ok(remote.termios_restored && local.mode_restoration.exactly_restored)
    assert.equal(remote.queries.cursor_position.response_hex, '1b5b313b3152')
    for (const [key, query] of Object.entries(remote.queries)) {
      assert.equal(local.queries[key].response_hex, query.response_hex)
    }
    const writer = fd(remote, '1')
    assert.equal(capture(writer).output.isTTY, true)
    assert.equal(writer.vt, undefined)
    assert.equal(writer.display, undefined)
    assert.equal(windows('stdout', 'output', local.handles.stdout).vt, name === 'windows_terminal')
  }
})

test('E26 • the backend can lag the widget and a previous callback can still answer', () => {
  const {cases, relay} = record('foundations/browser/E26.json')
  assert.ok(relay.cleanup.restored)
  const step = relay.steps.find(row => !row.forward)
  const cells = ([columns, rows]) => ({columns, rows})
  const declaration = {platform: 'browser', direction: 'output', handle: 'panel',
    widget: cells(step.widget), backend: cells(step.sent.writer), handlers: {hyperlink: 'accept'}}
  const previous = inspectEndpoint(declaration)
  declaration.handlers.hyperlink = 'decline'
  declaration.backend.columns = 80
  const current = inspectEndpoint(declaration)
  assert.equal(previous.handlers.hyperlink, 'accept')
  assert.equal(current.handlers.hyperlink, 'decline')
  assert.deepEqual(previous.widget, {columns: 80, rows: 21})
  assert.deepEqual(previous.backend, {columns: 64, rows: 16})
  assert.equal(step.receiver.received, '1b5b32313b383052')
  const accepted = history => cases.find(c => c.history === history && !c.active && c.route === 'direct')
    .clicks[1][1][0].accepted
  assert.equal(accepted('reuse'), true)
  assert.equal(accepted('fresh'), false)
  assert.equal(capture(current).output.kind, 'browser')
  assert.equal(snapshot(current).check('hyperlink').support, 'unknown')
})

test('An explicit replay destination preserves the actual pipe and automatic fallback', () => {
  const pipe = {platform: 'posix', direction: 'output', handle: '1', isTTY: false, transport: 'pipe'}
  assert.equal(inspectEndpoint(pipe).destination, undefined)
  const replay = inspectEndpoint({...pipe, destination: 'replay'})
  assert.equal(replay.destination, 'replay')
  assert.equal(capture(replay).output.kind, 'pipe')
  assert.equal(capture(replay).output.isTTY, false)
  assert.equal(snapshot(replay).check('colour').action.text, 'plain')
})

test('F53 • ConEmu changed and restored each mode, even a failed paint barrier could restore modes', () => {
  const {cases, cleanup} = record('evidence/E48b.json')
  assert.ok(cleanup.removed && cleanup.unregistered)
  const {child} = cases.find(c => c.case === 'conemu-native')
  const handles = mask => ['input', 'output', 'error'].map((key, i) => inspectEndpoint({...stdout,
    handle: ['stdin', 'stdout', 'stderr'][i], direction: i === 0 ? 'input' : 'output',
    mode: {status: 'read', flags: mask[key]}}))
  const before = handles(child.before), active = handles(child.active)
  assert.deepEqual(before.map(h => h.mode.flags), [439, 3, 3])
  assert.deepEqual(active.map(h => h.mode.flags), [945, 7, 7])
  assert.deepEqual(before.map(h => h.vt), [false, false, false])
  assert.deepEqual(active.map(h => h.vt), [true, true, true])
  assert.deepEqual(handles(child.after), before)
  assert.equal(child.key, '78')
  const console = cases.find(c => c.case === 'console-native')
  assert.deepEqual(console.child.initial_mapping, {owner: 'OpenConsole.exe', size: [0, 0], visible: true})
  assert.equal(console.host.console_children[0].name, 'conhost.exe')
  assert.equal(console.host.window.candidates, 0)
  assert.equal(handles(console.child.active)[1].display, undefined)
  assert.deepEqual(handles(console.child.after), handles(console.child.before))
  assert.equal(console.child.key, undefined)
})

test('F53 • display owner and remote process require independent checks across editor configurations', () => {
  const {cases, cleanup} = record('evidence/E48b.json')
  assert.ok(cleanup.removed && cleanup.unregistered)
  const find = name => cases.find(c => c.case === name)
  const {window} = find('wezterm-native').host
  assert.ok(window.match && window.launcher_owner && !window.marker)
  assert.equal(inspectEndpoint({...stdout, display: window.owner}).display, 'wezterm-gui.exe')
  const remote = find('vscode-wsl')
  assert.ok(remote.editor.authority && remote.editor.processMatched && remote.child.remote_server_ancestor)
  const writer = inspectEndpoint({platform: 'posix', transport: 'wsl', handle: '1', direction: 'output',
    isTTY: remote.child.tty[1], process: remote.child.case})
  assert.equal(writer.process, 'vscode-wsl')
  assert.equal(writer.vt, undefined)
  assert.equal(writer.display, undefined)
  const attributes = row => row.child.samples.map(s => Buffer.from(s.probes.attributes.response, 'hex').toString())
  assert.deepEqual(attributes(find('vscode-native')), ['\x1b[?61;4c', '\x1b[?61;4c'])
  assert.deepEqual(attributes(remote), ['\x1b[?1;2c', '\x1b[?1;2c'])
})
