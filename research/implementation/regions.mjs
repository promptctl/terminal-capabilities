import {execFileSync} from 'node:child_process'
import {capture, detectGeometry, detectRegion} from 'terminal-capabilities'
import {observe, facts} from './widget.mjs'

const values = facts.descriptions['xterm-256color']
const cup = (row, col = 1) => '\x1b[' + row + ';' + col + 'H'
const region = ({top,bottom}) => '\x1b[' + top + ';' + bottom + 'r'
const initial = 'HISTORY\r\nHEADER\r\nA\r\nB\r\nC\r\nD\r\nFOOTER'
function framesFor(target, variant) {
  const output = {kind: target === 'direct' ? 'browser' : 'tty', columns: 16, rows: 6}
  const input = capture({output, path: 'direct', terminfo: {term: 'xterm-256color', origin: 'curses', status: 'found', values},
    formatter: variant === 'blocked' ? {'margins.reset': 'strip'} : {}})
  const margins = variant === 'inherited' ? {top: 2, bottom: 4} : {top: 1, bottom: 6}
  const origin = variant === 'origin' ? 'region' : 'screen'
  const direction = variant === 'down' ? 'down' : 'up'
  const plan = detectRegion(input, detectGeometry(output), {buffer: 'main', saved: 'free', origin, margins,
    autoWrap: true, pendingWrap: false}, {top: 2, bottom: 5, direction})
  const start = initial + region(margins) + (origin === 'region' ? '\x1b[?6h' : '') + cup(3)
  const frames = {initial: start}
  const action = plan.action
  if (action.kind === 'confine') {
    try {
      frames.moved = values.sc + region(action) + cup(action.row) + values[plan[direction].selected]
      if (variant === 'interrupted') throw Error('interrupt')
      frames.edge = cup(3 - action.offset, 16) + '|'
      frames.printable = 'Z'
    } catch (error) {
      if (error.message !== 'interrupt') throw error
    } finally {
      frames.final = region(action.reset) + values.rc
    }
  } else frames.final = ''
  return {frames, action}
}

await observe(async ({open, send, dispose}) => {
  const result = {version: execFileSync('tmux', ['-V'], {encoding: 'utf8'}).trim()}
  for (const variant of ['up','down','origin','interrupted','inherited','blocked']) {
    const direct = framesFor('direct', variant)
    const pane = framesFor('pane', variant)
    await open()
    const observed = {}
    for (const [key, bytes] of Object.entries(direct.frames)) observed[key] = await send(bytes)
    observed.next = await send('NEXT')
    observed.disposed = await dispose()
    const server = JSON.parse(execFileSync('python3', ['-IB', 'region_pane.py'], {input: JSON.stringify(pane.frames), timeout: 15000}))
    result[variant] = {direct, pane, observed, server}
  }
  return result
})
