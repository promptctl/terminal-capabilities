#!/usr/bin/env node
/** M06.4 elapsed cohort against an installed public package export. */
import {createHash} from 'node:crypto'
import {existsSync} from 'node:fs'
import {readFile, writeFile} from 'node:fs/promises'
import {arch, platform, release} from 'node:os'
import {dirname, resolve} from 'node:path'
import {fileURLToPath, pathToFileURL} from 'node:url'
import {performance} from 'node:perf_hooks'

const N = 10
const BUDGET_MS = 200
const PASTE = Buffer.from('\x1b[200~\x1b[?0u\x1b[201~')
const QUERIES = [
  {kind: 'capability', name: 'TN'},
  {kind: 'capability', name: 'RGB'},
]
const REPLIES = [
  Buffer.from('\x1bP1+r544e=7063746c\x1b\\'),
  Buffer.from('\x1bP1+r524742=333233323332\x1b\\'),
]
const CASES = [
  {condition: 'prompt', delay: 0},
  {condition: 'near-deadline', delay: 180},
  {condition: 'after-deadline', delay: 220},
  {condition: 'silence', delay: null},
  {condition: 'declined', delay: null},
  {condition: 'pending-write', delay: null},
  {condition: 'held-frame', delay: 180},
  {condition: 'shared-subscribers', delay: 0},
  {condition: 'independent-requests', delay: 0},
]
const now = () => performance.now()
const hex = value => Buffer.from(value).toString('hex')
const sha256 = value => createHash('sha256').update(value).digest('hex')

async function packageSubject(rootInput) {
  const root = resolve(rootInput)
  const manifestPath = resolve(root, 'package.json')
  const manifest = JSON.parse(await readFile(manifestPath, 'utf8'))
  if (manifest.name !== 'terminal-capabilities' || typeof manifest.exports?.['.'] !== 'string') {
    throw new Error('Expected installed terminal-capabilities package root with a string public export')
  }
  const entryPath = resolve(root, manifest.exports['.'])
  const coordinatorPath = resolve(root, 'dist/coordinator.js')
  if (!existsSync(entryPath) || !existsSync(coordinatorPath)) throw new Error('Installed public entry is incomplete')
  const module = await import(pathToFileURL(entryPath).href)
  if (typeof module.createCoordinator !== 'function' || typeof module.createFramer !== 'function' ||
      typeof module.queryBytes !== 'function') throw new Error('Required public exports are missing')
  return {root, manifest, entryPath, coordinatorPath, module,
    entrySha256: sha256(await readFile(entryPath)),
    coordinatorSha256: sha256(await readFile(coordinatorPath)),
    manifestSha256: sha256(await readFile(manifestPath))}
}


async function runOne({module}, {condition, delay: delayMs}, shape) {
  const events = [], output = [], successor = [], deliveries = []
  const deadlines = new Set()
  let offer, frameOpen = false
  const stamp = (event, fields = {}) => events.push({at: now(), event, ...fields})
  const write = text => {
    output.push(Buffer.from(text))
    stamp('caller-write', {text, hex: hex(output.at(-1))})
  }
  // [LAW:verifiable-goals] Follow every unclaimed span through the same input owner, including after timeout.
  const input = module.createFramer(frame => offer?.(frame) ?? false, bytes => {
    successor.push(Buffer.from(bytes))
    stamp('successor-read', {hex: hex(bytes)})
  })
  const host = {
    now,
    schedule(deadline, expire) {
      const handle = setTimeout(expire, Math.ceil(deadline - now()))
      deadlines.add(handle)
      return () => { clearTimeout(handle); deadlines.delete(handle) }
    },
    inspect: () => ({paired: true, owned: true, echo: false, paste: input.pasting,
      frameOpen, buffered: input.pending ? 'pending' : 'empty', history: 'ordered'}),
    claim(callback) {
      offer = callback
      stamp('claim')
      return () => { offer = undefined; stamp('unclaim') }
    },
    write(query, begin, report) {
      const requestHex = hex(module.queryBytes(query))
      stamp('queued', {requestHex})
      if (condition === 'declined') {
        report('skipped')
        return () => {}
      }
      if (condition === 'pending-write') return () => stamp('pending-write-cancelled')
      if (!begin()) throw Error('Unexpected refusal')
      stamp('request-sent', {requestHex})
      report('sent')
      if (delayMs === null) return () => {}
      const reply = REPLIES[query.name === 'TN' ? 0 : 1]
      if (condition === 'held-frame') {
        frameOpen = true
        stamp('frame-open')
      }
      stamp('response-generated', {replyHex: hex(reply)})
      // [LAW:domain-language] A committed request can outlive the last subscriber.
      deliveries.push(new Promise(resolveDelivery => {
        const timer = setTimeout(() => {
          timers.delete(timer)
          if (frameOpen) {
            frameOpen = false
            stamp('frame-close')
          }
          stamp('response-released', {replyHex: hex(reply)})
          input.feed(reply)
          resolveDelivery()
        }, delayMs)
        timers.add(timer)
      }))
      return () => {}
    }
  }
  const timers = new Set()
  const coordinator = module.createCoordinator(host)
  const startAt = now()
  write('READY\n')
  const indices = shape === 'shared' ? [0, 0] : shape === 'independent' ? [0, 1] : [0]
  const waiting = indices.map(index => {
    stamp('subscribe', {name: QUERIES[index].name})
    return coordinator.probe(QUERIES[index])
  })
  input.feed(Buffer.concat([Buffer.from('a'), PASTE, Buffer.from('b')]))
  const outcomes = await Promise.all(waiting)
  const completedAt = now()
  write('DONE ' + outcomes.map(outcome => outcome.kind).join(',') + '\n')
  coordinator.close()
  stamp('coordinator-closed')
  await Promise.all(deliveries)
  if (condition === 'silence') await new Promise(done => setTimeout(done, 25))
  input.feed(Buffer.from('NEXT'))
  input.flush()
  const cleanup = {claimReleased: offer === undefined, deadlineTimers: deadlines.size,
    responderTimers: timers.size, inputPending: input.pending, pasting: input.pasting, frameOpen}
  return {condition, shape, delayMs, startAt, completedAt, elapsedMs: completedAt - startAt,
    outcomes, requestHex: events.filter(item => item.event === 'request-sent').map(item => item.requestHex),
    events, callerOutputHex: hex(Buffer.concat(output)), successorHex: hex(Buffer.concat(successor)), cleanup}
}

async function main() {
  if (process.argv.length !== 4) throw new Error('usage: node latency.mjs INSTALLED_PACKAGE_ROOT NEW_E52.json')
  const subject = await packageSubject(process.argv[2])
  const destination = resolve(process.argv[3])
  if (existsSync(destination)) throw new Error('Evidence destination already exists')
  const startedUtc = new Date().toISOString()
  const trials = []
  for (const condition of CASES) {
    for (let n = 0; n < N; n++) {
      const shape = condition.condition === 'shared-subscribers' ? 'shared'
        : condition.condition === 'independent-requests' ? 'independent' : 'single'
      trials.push(await runOne(subject, condition, shape))
    }
  }
  const repositoryRoot = resolve(dirname(fileURLToPath(import.meta.url)), '../..')
  const priorRecords = []
  for (const source of [
    ['research/evidence/E11.json', 'M06.1 direct and same-host SSH PTYs'],
    ['research/evidence/E12.json', 'M06.1 xterm.js parser emission and frame close'],
    ['research/evidence/E17.json', 'M22.1 WezTerm/Crossterm open-frame calls'],
    ['research/evidence/E18.json', 'M23.2 Ink prompt and delayed response'],
    ['research/evidence/E19.json', 'M24.1 echo on/off'],
    ['research/foundations/input/E31c.json', 'M17.1e Ink/Kitty direct and same-host SSH'],
  ]) priorRecords.push({path: source[0], scope: source[1], sha256: sha256(await readFile(resolve(repositoryRoot, source[0])))})
  const record = {evidence: 'E52', method: 'M06.4', questions: ['Q06.1'],
    startedUtc, finishedUtc: new Date().toISOString(),
    subject: {package: subject.manifest.name, version: subject.manifest.version,
      publicEntry: subject.manifest.exports['.'], entrySha256: subject.entrySha256,
      coordinatorSha256: subject.coordinatorSha256, manifestSha256: subject.manifestSha256,
      installRoot: '<redacted absolute installed root>'},
    tool: {node: process.version, platform: platform(), release: release(), arch: arch()},
    settings: {clock: 'performance.now() milliseconds', budgetMs: BUDGET_MS,
      cohortPerCondition: N, execution: 'serial', responder: 'controlled artificial ProbeHost',
      pasteHex: hex(PASTE), requestsHex: QUERIES.map(query => hex(subject.module.queryBytes(query)))},
    collectorSha256: sha256(await readFile(fileURLToPath(import.meta.url))),
    priorRecords,
    trials,
  }
  await writeFile(destination, JSON.stringify(record) + '\n', {flag: 'wx'})
  process.stdout.write(JSON.stringify({evidence: 'E52', destination, trials: trials.length}) + '\n')
}

main().catch(error => { process.stderr.write(String(error?.stack ?? error) + '\n'); process.exitCode = 1 })
