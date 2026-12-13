// M08.1. Reconstruct each display from its own history, including startup and repaint.
import assert from 'node:assert/strict'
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
      if (event.label.startsWith('SHOW')) {
        const path = event.label + ' ' + name
        assert.ok(chunk.includes(']END'), path + ' missing new row')
        const row = await inspect({path, bytes: Buffer.concat(chunks)})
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
  const record = JSON.parse(readFileSync(process.argv[2]))
  const direct = frames(JSON.parse(readFileSync(new URL('../evidence/E04.json', import.meta.url))))[0]
  for (const result of await compare(record.events, direct)) console.log(JSON.stringify(result))
}
