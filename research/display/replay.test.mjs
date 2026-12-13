import {readFileSync} from 'node:fs'
import {test} from 'node:test'
import assert from 'node:assert/strict'
import {frames, inspect} from './replay.mjs'

const record = JSON.parse(readFileSync(new URL('../evidence/E04.json', import.meta.url)))
const inputs = frames(record)

test('rewritten targets, missing links and inverse video survive independent replay', async () => {
  const results = []
  for (const row of inputs) {
    const {link, underline, inverse, controls} = await inspect(row)
    assert.ok(controls)
    results.push([link, underline, inverse])
  }
  assert.deepEqual(results, [
    ['scoped', 3, false], ['absent', 0, false], ['scoped', 0, false],
    ['absent', 3, false], ['scoped', 3, false], ['absent', 1, true],
  ])
})

test('synthetic changes separate a retained string from a correctly scoped target', async () => {
  const direct = inputs[0].bytes.toString()
  const close = '\x1b]8;;\x07'
  for (const [text, expected] of [
    [direct.replace(close, ''), 'leaked'],
    [direct.replace('there' + close, 'the' + close + 're'), 'partial'],
    [direct.replace('example.org', 'example.net'), 'changed'],
  ]) {
    const result = await inspect({path: 'synthetic', bytes: Buffer.from(text)})
    assert.equal(result.link, expected)
  }
  await assert.rejects(inspect({path: 'synthetic', bytes: inputs[0].bytes.subarray(0, -3)}), /incomplete/)
})

test('invalid geometry, missing acknowledgement, malformed bytes and a bad control stop comparison', () => {
  assert.throws(() => frames({...record, grid: [40, 24]}))
  for (const patch of [{acknowledged: false}, {client_exit: 1}, {frame_hex: 'ff5d454e44'},
    {frame_hex: 'x05d454e44'}]) {
    const changed = structuredClone(record)
    Object.assign(changed.frames[0], patch)
    assert.throws(() => frames(changed))
  }
})
