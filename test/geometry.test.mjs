import assert from 'node:assert/strict'
import test from 'node:test'
import {createSession, parseReply, queryBytes, readGeometry} from 'terminal-capabilities'
import {fixture} from './probe-host.mjs'
import {record} from './records.mjs'

const scope = {target: 'stdout', recipient: 'widget', generation: 1}
const target = {output: {kind: 'tty'}, scope}
const cursor = {kind: 'cursor'}
const [pixels, cellPixels, cells] = ['pixels', 'cellPixels', 'cells'].map(measure => ({kind: 'window', measure}))
const area = ([columns, rows]) => ({columns, rows})
const extent = ([width, height], unit) => ({width, height, unit})
const pty = (source, size) => ({source, cells: area(size), pixels: extent(size.slice(2), 'pty')})

test('E58b • the last occupied cell follows the widget while the writer and controlling PTYs disagree', async () => {
  const {steps, cleanup} = record('evidence/E58b.json')
  assert.ok(cleanup.restored && cleanup.closed)
  const h = fixture(true)
  const session = createSession(target, h.coordinator)
  const views = []
  for (const {sent, widget, received} of steps) {
    session.resize([pty('writer', sent.writer), pty('controlling', sent.controlling),
      {source: 'widget', cells: area(widget.grid), pixels: extent(widget.css, 'css')}])
    assert.equal(readGeometry(session.snapshot()).reported.cells, undefined)
    const requests = [cursor, pixels, cellPixels, cells]
    const wire = Buffer.concat(requests.map(q => Buffer.from(queryBytes(q))))
    assert.ok(sent.delivered.endsWith(wire.toString('hex')))
    const pending = requests.map(q => session.probe(q))
    h.advance(4)
    h.send(Buffer.from(received.received, 'hex'))
    assert.ok((await Promise.all(pending)).every(result => result.applied))
    const view = session.snapshot()
    views.push(view)
    const {supplied, reported} = readGeometry(view)
    const last = widget.rows.findIndex(row => row.includes('X'))
    assert.deepEqual(reported.cells, {columns: widget.rows[last].indexOf('X') + 1, rows: last + 1})
    assert.equal(view.read(cursor).reply.column, reported.cells.columns + 1)
    assert.equal(view.read(cells).timing.receivedAt, h.host.now())
    assert.equal(view.read(cells).responder, undefined)
    assert.deepEqual(reported.pixels, extent(widget.css, 'reported'))
    assert.deepEqual(reported.cellPixels, extent([10, 18], 'reported'))
    assert.notEqual(reported.cells.columns * reported.cellPixels.width, reported.pixels.width)
    assert.equal(supplied.writer.pixels, undefined)
    assert.deepEqual(supplied.controlling.cells, area([37, 11]))
  }
  assert.deepEqual(views.map(v => readGeometry(v).supplied.writer.cells.columns), [64, 64, 80])
  assert.deepEqual(views.map(v => readGeometry(v).reported.cells.columns), [64, 80, 80])
  session.close()
  h.clean()
})

test('E26 and E27 • backend, pane and client sizes retain their units during splits and resizes', () => {
  const session = createSession(target)
  const {relay} = record('foundations/browser/E26.json')
  for (const {sent, widget, reply} of relay.steps) {
    session.resize([pty('writer', sent.writer), {source: 'widget', cells: area(widget), pixels: extent(widget.slice(2), 'css')}])
    session.inject(parseReply(Buffer.from(reply, 'hex')))
    const view = session.snapshot()
    const {supplied, reported} = readGeometry(view)
    assert.equal(reported.cells, undefined)
    assert.equal(supplied.widget.cells.columns, view.read(cursor).reply.column)
    assert.equal(supplied.widget.pixels.unit, 'css')
    assert.equal(supplied.writer.pixels, undefined)
  }
  const transport = id => record('foundations/transport/E27' + id + '.json').cases
  const tmux = transport('b').tmux
  const split = tmux.frames[1]
  session.resize([pty('writer', tmux.writer.stages[1].writer), pty('client', split.client),
    {source: 'pane', cells: area(split.pane)}])
  const {supplied} = readGeometry(session.snapshot())
  assert.deepEqual(supplied.writer.cells, supplied.pane.cells)
  assert.equal(supplied.pane.cells.columns, 40)
  assert.equal(supplied.client.cells.columns, 80)
  assert.deepEqual(supplied.writer.pixels, extent([640, 768], 'pty'))
  assert.equal(supplied.client.pixels, undefined)
  const zellij = transport('c').zellij
  for (const [i, frame] of zellij.frames.entries()) {
    session.resize([pty('writer', zellij.writer.stages[i].writer), pty('client', frame.client)])
    const {client, writer} = readGeometry(session.snapshot()).supplied
    assert.equal(client.cells.rows - writer.cells.rows, 2)
  }
  const pipe = transport('a')['ssh-pipe']
  assert.ok(pipe.writer.stages.every(step => !step.writer && !step.ctty))
  session.resize([])
  assert.deepEqual(readGeometry(session.snapshot()).supplied, {})
})

test('E48b • native and WSL reports survive a withheld visual estimate at the same outer size', () => {
  const {cases} = record('evidence/E48b.json')
  const widths = {}
  for (const row of cases.filter(r => r.app !== 'console')) {
    const session = createSession({...target, scope: {...scope, recipient: row.case}})
    widths[row.case] = row.child.samples.map((sample, i) => {
      const {size, patches} = i ? row.host.second : row.host.first
      // [LAW:verifiable-goals] F53's independent six-column, two-row markers supply the spacing estimate.
      const [a, b, c] = patches
      const estimate = {columns: 8 + 6 * (b[0] - a[0]) / (a[2] - a[0]), rows: 4 + 2 * (c[1] - a[1]) / (a[3] - a[1])}
      const reply = parseReply(Buffer.from(sample.probes.size.response, 'hex'))
      for (const status of ['complete', 'clipped', 'missing']) {
        session.resize([{source: 'writer', cells: area(sample.writer.grid)}, {source: 'child', cells: area(sample.grid)},
          {source: 'window', pixels: extent(size, 'device')}, {source: 'estimate', cells: estimate, status}])
        session.inject(reply)
        const {supplied, reported, scope} = readGeometry(session.snapshot())
        assert.equal(scope.recipient, row.case)
        assert.deepEqual(reported.cells, supplied.child.cells)
        assert.deepEqual(reported.cells, supplied.writer.cells)
        assert.equal(reported.pixels, undefined)
        assert.deepEqual(supplied.estimate.cells, status === 'complete' ? estimate : undefined)
        if (status === 'complete') assert.equal(Math.round(supplied.estimate.cells.columns), reported.cells.columns)
      }
      return readGeometry(session.snapshot()).reported.cells.columns
    })
  }
  for (const app of ['windows-terminal', 'conemu', 'wezterm']) assert.deepEqual(widths[app + '-native'], widths[app + '-wsl'])
  assert.deepEqual(widths['vscode-native'], [114, 92])
  assert.deepEqual(widths['vscode-wsl'], [81, 59])
})

test('a pane resize retires only its reports and pending interests, including an accepted reply', async () => {
  const h = fixture(true)
  const session = createSession({...target, path: {hops: [{kind: 'unknown'}], end: 'display'}}, h.coordinator)
  const mode = {kind: 'mode', mode: 2004}
  session.inject({...mode, status: 'set'})
  session.declare({...cursor, row: 2, column: 3})
  session.resize([{source: 'client', cells: area([80, 24])}], 1)
  session.declare({...cells, width: 80, height: 24}, 1)
  const late = session.probe(pixels)
  const completed = session.probe(cells)
  const other = session.probe(cellPixels, {responder: 1})
  h.send(Buffer.from('\x1b[8;24;80t'))
  session.resize([{source: 'pane', cells: area([40, 24])}])
  h.send(Buffer.from('\x1b[4;768;1280t\x1b[6;32;16t'))
  assert.equal((await late).outcome.kind, 'retired')
  assert.equal((await completed).applied, false)
  assert.equal((await other).applied, true)
  const view = session.snapshot()
  assert.equal(view.read(cursor), undefined)
  assert.equal(view.read(mode).reply.status, 'set')
  assert.equal(readGeometry(view).reported.cells, undefined)
  assert.equal(readGeometry(view, 1).reported.cells.columns, 80)
  assert.equal(readGeometry(view, 1).supplied.client.cells.columns, 80)
  assert.equal(readGeometry(view, 1).reported.cellPixels.width, 16)
  assert.equal(h.received().toString(), '\x1b[4;768;1280t')
  session.invalidate('resize')
  assert.deepEqual(readGeometry(session.snapshot(), 1).supplied, {})
  assert.equal(session.snapshot().read(cells, 1), undefined)
  h.clean()
})

test('unexpected selectors and malformed reports remain input, zero pixels remain unavailable', async () => {
  const h = fixture(true)
  const session = createSession(target, h.coordinator)
  const pending = session.probe(pixels)
  const unrelated = Buffer.from('\x1b[8;24;80t\x1b[4;2t\x1b[4;3;4;5t\x1b[200~\x1b[4;7;8t\x1b[201~')
  h.send(unrelated)
  h.send(Buffer.from('\x1b[4;0;768t'))
  const {snapshot} = await pending
  assert.deepEqual(h.received(), unrelated)
  assert.equal(snapshot.read(pixels).reply.width, 768)
  assert.equal(readGeometry(snapshot).reported.pixels, undefined)
  assert.throws(() => session.inject({...cells, width: 80, height: 0}), TypeError)
  assert.throws(() => queryBytes({kind: 'window', measure: ['cells']}), TypeError)
  assert.throws(() => session.resize([{source: 'writer', cells: area([8.5, 9])}]), TypeError)
  h.clean()
})

test('a resize leaves the other recipient intact and replacement clears the old dimensions', () => {
  const first = createSession(target)
  const second = createSession({...target, scope: {...scope, recipient: 'other'}})
  const writer = {source: 'writer', cells: area([80, 24]), cellPixels: extent([9, 16], 'device')}
  first.resize([writer])
  second.resize([writer])
  writer.cells.columns = 40
  first.resize([writer])
  assert.equal(readGeometry(first.snapshot()).supplied.writer.cells.columns, 40)
  assert.equal(readGeometry(second.snapshot()).supplied.writer.cells.columns, 80)
  first.invalidate('output')
  assert.equal(readGeometry(first.snapshot()).supplied.writer.cellPixels.width, 9)
  first.attach({...target, scope: {...scope, generation: 2}})
  assert.deepEqual(readGeometry(first.snapshot()).supplied, {})
})

import {detectGeometry, selectGeometry, inspectEndpoint} from 'terminal-capabilities'

test('A one-time request selects only its writer and keeps each measured unit', () => {
  const first = {isTTY: true, columns: 53, rows: 14, pixels: extent([400, 300], 'device'),
    write() { throw Error('Unexpected probe') }, on() { throw Error('Unexpected listener') }}
  const result = detectGeometry(first)
  assert.deepEqual(result.cells, {value: area([53, 14]), source: 'writer'})
  assert.deepEqual(result.pixels.value, first.pixels)
  assert.equal(result.cellPixels.reason, 'missing')
  assert.equal(detectGeometry({...first, isTTY: false}).cells.reason, 'redirected')
  assert.equal(detectGeometry({...first, columns: 0}).cells.reason, 'missing')
  assert.equal(detectGeometry({kind: 'browser', columns: 71, rows: 13}).columns, 71)
  first.columns = 21
  assert.equal(result.columns, 53)
  assert.equal(detectGeometry(first).columns, 21)
})

test('E58b • a bound widget wins over the pipe, including a resize before PTY propagation', () => {
  for (const {sent, widget} of record('evidence/E58b.json').steps) {
    const endpoint = grid => inspectEndpoint({platform: 'posix', handle: '1', direction: 'output',
      transport: 'pipe', destination: {kind: 'widget', handle: 'panel', widget: grid, backend: area(sent.writer)}}).output
    const result = detectGeometry({...endpoint(area(widget.grid)), pixels: extent([12, 34], 'pty')})
    assert.equal(result.columns, widget.rows.at(-1).indexOf('X') + 1)
    assert.equal(result.rows, widget.rows.length)
    assert.equal(result.pixels.reason, 'missing')
    assert.equal(detectGeometry(endpoint()).cells.reason, 'missing')
  }
})

test('A reply must belong to the requested grid, and a conflict only affects its own measure', () => {
  const s = createSession(target)
  const report = {kind: 'window', measure: 'cells', width: 80, height: 24}
  const at = {responder: 0}
  s.resize([{source: 'writer', cells: area([64, 16])}, {source: 'controlling', cells: area([37, 11])}])
  s.inject(report)
  assert.equal(selectGeometry(s.snapshot(), 'widget', at).cells.reason, 'unattributed')
  s.inject(report, at)
  assert.equal(selectGeometry(s.snapshot(), 'writer').columns, 64)
  assert.equal(selectGeometry(s.snapshot(), 'controlling').columns, 37)
  assert.equal(selectGeometry(s.snapshot(), 'widget', at).columns, 80)
  s.resize([{source: 'widget', cells: area([70, 18]), pixels: extent([768, 378], 'css')}])
  assert.equal(selectGeometry(s.snapshot(), 'widget', at).columns, 70)
  s.inject(report, at)
  s.inject({...report, measure: 'cellPixels', width: 10, height: 18}, at)
  const result = selectGeometry(s.snapshot(), 'widget', at)
  assert.equal(result.cells.reason, 'conflict')
  assert.equal(result.pixels.value.unit, 'css')
  assert.equal(result.cellPixels.value.unit, 'reported')
  s.suspend()
  assert.equal(selectGeometry(s.snapshot(), 'widget', at).cells.reason, 'inactive')
  s.close()
})

test('Unattributed window reports cannot erase a current conflict', () => {
  const s = createSession(target)
  s.resize([{source: 'widget', cells: area([64, 16])}])
  s.inject({...cells, width: 80, height: 21}, {responder: 0})
  s.inject({...cells, width: 64, height: 16})
  const view = s.snapshot()
  assert.equal(view.readUnbound(cells).reply.width, 64)
  assert.equal(selectGeometry(view, 'widget', {responder: 0}).cells.reason, 'conflict')
  s.resize([])
  assert.equal(selectGeometry(s.snapshot(), 'widget', {responder: 0}).cells.reason, 'missing')
  s.close()
})

test('An unmeasured Windows handle differs from a pipe and a current browser grid supersedes its initial size', () => {
  const endpoint = {direction: 'output', handle: 'panel'}
  const windows = inspectEndpoint({...endpoint, platform: 'windows', transport: 'conpty', mode: {status: 'failed', error: 6}})
  assert.equal(detectGeometry(windows.output).cells.reason, 'missing')
  for (const widget of [undefined, area([64, 16])]) {
    const {output} = inspectEndpoint({...endpoint, platform: 'browser', widget})
    assert.equal(detectGeometry({...output, columns: 80, rows: 21}).columns, 80)
    assert.equal(detectGeometry({...output, columns: 80}).cells.reason, 'missing')
  }
})

test('A pipe cannot lend its claimed size to the writer, but a controlling terminal can be measured', () => {
  const session = createSession({output: {kind: 'pipe'}})
  session.resize([{source: 'writer', cells: area([80, 21])}, {source: 'controlling', cells: area([37, 11])}])
  assert.equal(selectGeometry(session.snapshot(), 'writer').cells.reason, 'redirected')
  assert.equal(selectGeometry(session.snapshot(), 'controlling').columns, 37)
  session.close()
})

test('An attributed window request survives an unrelated report at its hop', async () => {
  const h = fixture(true)
  const s = createSession(target, h.coordinator)
  const pending = s.probe(cells, {responder: 0})
  s.inject({...cells, width: 37, height: 11})
  h.advance(3)
  h.send(Buffer.from('\x1b[8;21;80t'))
  assert.ok((await pending).applied)
  assert.equal(selectGeometry(s.snapshot(), 'widget', {responder: 0}).columns, 80)
  s.close()
  h.clean()
})
