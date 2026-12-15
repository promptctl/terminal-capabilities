// A private foreground picker. The library identifies the reply. Only the application changes modes.
import {fstatSync, openSync, readFileSync, writeSync, closeSync} from 'node:fs'
import {ReadStream} from 'node:tty'
import {parseReply, queryBytes} from 'terminal-capabilities'

const tty = Number(process.env.TTY_FD)
const fault = process.argv[2]
const input = new ReadStream(tty)
const rows = readFileSync(0, 'utf8').trimEnd().split('\n')
const sample = {pipes: [0, 1].map(fd => fstatSync(fd).isFIFO()), terminal: input.isTTY}
const mode = set => Buffer.from(set ? '\x1b[?2004h' : '\x1b[?2004l')

// [LAW:effects-at-boundaries] Fail a real write against a read-only descriptor at a chosen step.
function emit(data, fail = false) {
  const fd = fail ? openSync('/dev/null', 'r') : tty
  try {
    if (writeSync(fd, data) !== data.length) throw Error('short write')
  } finally {
    if (fail) closeSync(fd)
  }
}

function receive(complete) {
  return new Promise((resolve, reject) => {
    const chunks = []
    function finish() {
      input.off('data', append)
      process.off('SIGINT', interrupt)
    }
    function interrupt() {
      finish()
      reject(Object.assign(Error('interrupted'), {code: 'SIGINT'}))
    }
    function append(part) {
      chunks.push(part)
      const bytes = Buffer.concat(chunks)
      if (bytes.length > 256) {
        finish()
        reject(Error('unexpected input'))
      } else if (complete(bytes)) {
        finish()
        resolve(bytes)
      }
    }
    input.on('data', append)
    process.on('SIGINT', interrupt)
  })
}

try {
  const answer = receive(bytes => bytes.at(-1) === 121)
  emit(queryBytes({kind: 'mode', mode: 2004}))
  const raw = await answer
  const prior = parseReply(raw)
  if (prior?.kind !== 'mode' || prior.mode !== 2004 || !['set', 'reset'].includes(prior.status)) {
    throw Error('unknown prior mode')
  }
  sample.received = raw.toString('hex')
  sample.prior = prior.status
  const change = prior.status === 'reset'
  try {
    if (change) emit(mode(true))
    if (fault.includes('write')) emit(Buffer.from('PICK'), true)
    const selection = receive(bytes => bytes.subarray(-2).toString() === '~\r' || bytes.subarray(-2).toString() === '~\x1b')
    emit(Buffer.from('PICK'))
    const action = await selection
    sample.action = action.toString('hex')
    const paste = /^\x1b\[200~([a-z]+)\x1b\[201~(\r|\x1b)$/.exec(action.toString())
    if (!paste) throw Error('invalid selection')
    sample.result = paste[2] === '\r' ? 'accept' : 'cancel'
    if (sample.result === 'accept') writeSync(1, rows.find(row => row.startsWith(paste[1])) + '\n')
  } catch (error) {
    if (!['SIGINT', 'EBADF'].includes(error.code)) throw error
    sample.result = error.code
  } finally {
    // [LAW:no-silent-failure] Retain the application outcome even when the inverse write fails.
    if (change) {
      try { emit(mode(false), fault.includes('restore')) }
      catch (error) { sample.restoreError = error.code ?? error.message }
    }
  }
  writeSync(2, JSON.stringify(sample))
} finally {
  input.destroy()
}
