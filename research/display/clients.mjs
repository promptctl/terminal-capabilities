// Reconstruct each display from its own history, including startup and repaint.
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {fileURLToPath} from 'node:url'
import {readFileSync} from 'node:fs'
import {frames, inspect} from './replay.mjs'

export async function compare(events, control) {
  const results = [await inspect(control)]
  const history = new Map()
  for (const event of events) {
    if (event.kind === 'attach') history.set(event.client, [])
    if (event.kind === 'detach') history.delete(event.client)
    if (event.kind !== 'output') continue
    for (const [name, chunks] of history) {
      const chunk = Buffer.from(event.clients[name].hex, 'hex')
      assert.ok(chunk.includes(event.label), name + ' missing barrier')
      chunks.push(chunk)
      const marker = event.label
      if (marker.startsWith('SHOW') || marker.startsWith('WIPE')) {
        const path = marker + ' ' + name
        const row = await inspect({path, bytes: Buffer.concat(chunks), marker})
        if (marker.startsWith('WIPE')) continue
        assert.ok(row.controls, path + ' failed control cells')
        results.push(row)
      }
    }
  }
  assert.deepEqual(results.slice(1).map(row => row.path),
    ['SHOWONE B', 'SHOWTWO B', 'SHOWTWO A', 'SHOWTHREE A', 'SHOWFOUR A', 'SHOWFOUR C'])
  return results
}

if (import.meta.main) {
  const bytes = readFileSync(process.argv[2])
  const reader = fileURLToPath(new URL('../read_clients.py', import.meta.url))
  // Check the same bytes against the full schedule before interpreting cells.
  execFileSync('python3', ['-I', reader, '-'], {input: bytes, stdio: ['pipe', 'ignore', 'inherit']})
  const record = JSON.parse(bytes)
  const direct = frames(JSON.parse(readFileSync(new URL('../evidence/E04.json', import.meta.url))))[0]
  for (const result of await compare(record.events, direct)) console.log(JSON.stringify(result))
}
