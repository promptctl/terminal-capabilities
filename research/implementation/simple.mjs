// M01.4. Only the observer uses the side channel. The application has no input adapter.
import {writeSync, readSync} from 'node:fs'
import {detectColours, hasDarkBackground} from 'terminal-capabilities'

const mode = process.argv[2]
const fd = Number(process.env.CONTROL_FD)
const tell = row => writeSync(fd, JSON.stringify(row) + '\n')
const listener = () => {}
if (mode === 'busy') process.stdin.on('data', listener)
const start = performance.now()
const result = mode === 'boolean' ? await hasDarkBackground() : await detectColours()
const elapsed = performance.now() - start
const retry = mode === 'silent' ? await detectColours() : undefined
const input = process.stdin
tell({result, retry, elapsed, raw: input.isRaw, flowing: input.readableFlowing,
  listeners: input.listenerCount('data'), tty: [!!input.isTTY, !!process.stdout.isTTY]})
// [LAW:verifiable-goals] Keep even a CLI with no successor alive for the parent's mode check.
const gate = Buffer.alloc(1)
if (readSync(fd, gate) !== 1 || gate[0] !== 82) throw Error('Missing handoff')
if (mode === 'busy') {
  input.off('data', listener)
  input.pause()
}
if (['keys','silent','pipe-in'].includes(mode)) {
  // [LAW:verifiable-goals] A normal data listener must start without an extra resume.
  const bytes = []
  input.on('data', chunk => {
    bytes.push(chunk)
    if (chunk.includes(10)) {
      input.pause()
      tell({line: Buffer.concat(bytes).toString('hex')})
    }
  })
}
