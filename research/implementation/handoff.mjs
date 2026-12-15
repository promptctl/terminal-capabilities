// [LAW:effects-at-boundaries] Use a separate control socket. Only the successor consumes the line.
import {readSync, writeSync, fstatSync} from 'node:fs'
import {isatty} from 'node:tty'
import {createCoordinator, createSession, queryBytes} from 'terminal-capabilities'

const fd = Number(process.env.CONTROL_FD)
const paired = fstatSync(0).rdev === fstatSync(1).rdev && isatty(0) && isatty(1)
let claimed = false, echo = false
const now = () => performance.now()
const owner = createCoordinator({
  now,
  schedule(at, expire) {
    const timer = setTimeout(expire, Math.ceil(at - now()))
    return () => clearTimeout(timer)
  },
  inspect: () => ({paired, owned: true, echo, frameOpen: false, paste: false, buffered: 'empty', history: 'ordered'}),
  claim() {
    claimed = true
    return () => { claimed = false }
  },
  write(query, begin, report) {
    const bytes = queryBytes(query)
    if (begin()) report(writeSync(1, bytes) === bytes.length ? 'sent' : 'partial')
    return () => {}
  }
})
const target = {output: {kind: 'tty'}}
const first = createSession(target, owner)
const queries = [{kind: 'keyboard'}, {kind: 'attributes'}]
const start = now()
const results = await Promise.all(queries.map(q => first.probe(q, {timeoutMs: 40})))
const elapsedMs = now() - start
first.close()
const timedOut = results.filter(r => r.outcome.kind === 'timeout' && r.outcome.possibleLateReply).map(r => r.outcome.key)
writeSync(fd, 'R')
const gate = Buffer.alloc(1)
if (readSync(fd, gate) !== 1 || gate.toString() !== 'G') throw Error('missing handoff')
echo = process.argv.includes('--echo')
const successor = createSession(target, owner)
const attempts = await Promise.all(queries.map(q => successor.probe(q)))
const skipped = attempts.filter(r => r.outcome.reason === 'unresolved-reply').map(r => r.outcome.key)
const buffer = Buffer.alloc(128)
const line = buffer.subarray(0, readSync(0, buffer)).toString('hex')
successor.close()
writeSync(2, JSON.stringify({timedOut, skipped, claimed, paired, elapsedMs, line}))
