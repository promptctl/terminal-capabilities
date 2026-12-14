import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {test} from 'node:test'
import {compare} from './clients.mjs'
import {frames} from './replay.mjs'

const load = name => JSON.parse(readFileSync(new URL('../evidence/' + name + '.json', import.meta.url)))
const direct = frames(load('E04'))[0]

test('the shared pane preserves cell effects per client through replacement', async () => {
  const {events} = load('E14')
  const results = await compare(events, direct)
  assert.deepEqual(results.slice(1).map(r => [r.path, r.link, r.underline, r.inverse]), [
    ['SHOWONE B', 'absent', 0, false], ['SHOWTWO B', 'absent', 0, false],
    ['SHOWTWO A', 'scoped', 3, false], ['SHOWTHREE A', 'scoped', 3, false],
    ['SHOWFOUR A', 'scoped', 3, false], ['SHOWFOUR C', 'scoped', 3, false],
  ])
})

test('an old row and a freshly painted suffix cannot pass as a new row', async () => {
  const {events} = load('E13')
  const change = (label, text) => {
    events.find(e => e.label === label).clients.B.hex = Buffer.from(text).toString('hex')
  }
  change('WIPETWO', '\x1b[2;1HWIPETWO')
  change('SHOWTWO', '\x1b[1;10H]END\r\nSHOWTWO')
  await assert.rejects(compare(events, direct), /stale first row/)
})

test('a raw marker erased from the display is not an acknowledgement', async () => {
  const {events} = load('E13')
  events.find(e => e.label === 'SHOWONE').clients.B.hex += Buffer.from('\r\x1b[K').toString('hex')
  await assert.rejects(compare(events, direct), /wrong marker/)
})
