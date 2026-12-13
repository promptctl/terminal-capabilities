// M02.1 reads only recorded frames. No part of the detector is used here.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import headless from '@xterm/headless'

const uri = 'https://example.org'
const stimulus = 'P\x1b[4mU\x1b[0m\x1b[4:3mC\x1b[0m[\x1b]8;;https://example.org\x07there\x1b]8;;\x07]END'
const paths = ['direct', 'tmux', 'tmux hyperlinks', 'tmux usstyle', 'tmux hyperlinks,usstyle', 'screen']

export function frames(record) {
  assert.equal(record.method, 'M02.1')
  assert.deepEqual(record.questions, ['Q02.1', 'Q03.1'])
  assert.deepEqual(record.grid, [80, 24])
  assert.equal(record.term, 'xterm-256color')
  assert.equal(record.discovery_replies, false)
  assert.equal(record.stimulus_hex, Buffer.from(stimulus).toString('hex'))
  const result = record.frames.map(({host, features, pane_term, client_exit, acknowledged, frame_hex}) => {
    assert.equal(client_exit, 0)
    assert.equal(acknowledged, true)
    assert.match(pane_term, /^[\w.-]+$/)
    assert.match(frame_hex, /^(?:[a-f0-9]{2})+5d454e44$/)
    return {path: [host, features].filter(Boolean).join(' '), bytes: Buffer.from(frame_hex, 'hex')}
  })
  assert.deepEqual(result.map(row => row.path), paths)
  assert.equal(result[0].bytes.toString(), stimulus, 'direct output changed')
  return result
}

function scope(targets) {
  if (targets.some((target, i) => target && (i < 4 || i > 8))) return 'leaked'
  if (!targets.some(Boolean)) return 'absent'
  if (targets.some(target => target && target !== uri)) return 'changed'
  return targets.slice(4, 9).every(target => target === uri) ? 'scoped' : 'partial'
}

export async function inspect({path, bytes, marker}) {
  const terminal = new headless.Terminal({cols: 80, rows: 24, allowProposedApi: true})
  try {
    await new Promise(done => terminal.write(bytes, done))
    const line = terminal.buffer.active.getLine(0)
    const text = line.translateToString(true)
    if (marker) {
      assert.equal(terminal.buffer.active.getLine(1).translateToString(true), marker, path + ' wrong marker')
      if (marker.startsWith('WIPE')) {
        assert.equal(text, '', path + ' stale first row')
        return
      }
    }
    assert.equal(text, 'PUC[there]END', path + ' incomplete row')
    const cells = Array.from(text, (_, index) => line.getCell(index))
    // xterm 6 stores a URL index in private extended attributes. Other attributes can set that flag too.
    const targets = cells.map(cell => {
      const id = cell.extended.urlId
      return id ? terminal._core._oscLinkService.getLinkData(id).uri : null
    })
    const style = cells.map(cell => [cell.getUnderlineStyle(), Boolean(cell.isInverse())])
    const controls = style.every(([u, inverse], i) => i === 2 || (!inverse && u === Number(i === 1)))
    const result = {path, text, controls, underline: style[2][0], inverse: style[2][1],
      link: scope(targets), activation: 'unobserved'}
    if (path === 'direct') {
      assert.ok(controls && result.underline === 3 && !result.inverse && result.link === 'scoped',
        'direct control failed')
    }
    return result
  } finally {
    terminal.dispose()
  }
}

if (import.meta.main) {
  const record = JSON.parse(readFileSync(process.argv[2]))
  for (const row of frames(record)) console.log(JSON.stringify(await inspect(row)))
}
