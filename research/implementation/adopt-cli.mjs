// M20.2. The logger owns message generation. The launcher knows which sinks overlap.
import {writeFileSync, readFileSync} from 'node:fs'
import {createRequire} from 'node:module'

const [manifest, log, route] = process.argv.slice(2)
const pkg = JSON.parse(readFileSync(manifest))
const resolve = createRequire(manifest)
const missing = Object.keys(pkg.dependencies ?? {}).filter(name => {
  try { resolve.resolve(name); return false } catch (e) {
    if (e.code !== 'MODULE_NOT_FOUND') throw e
    return true
  }
})
const scope = {target: 'stderr', recipient: 'logger', generation: 1}
const streams = [process.stdin, process.stdout, process.stderr]
const target = {output: streams[2], scope, role: route === 'pager' ? 'pager' : 'human',
  overlap: route === 'merged' ? 'machine' : 'separate', env: process.env,
  observations: [{scope, when: 'before', kind: 'support', operation: 'hyperlink', value: true, source: 'launcher'}]}
const io = []
const restore = []
for (const [fd, stream] of streams.entries()) {
  for (const name of fd === 0 ? ['read', 'resume', 'on', 'addListener'] : ['write']) {
    const original = stream[name]
    stream[name] = function (...args) {
      io.push([fd, name])
      return original.apply(this, args)
    }
    restore.push(() => { stream[name] = original })
  }
}
const now = process.hrtime.bigint
const start = now()
const {check} = await import('terminal-capabilities')
const loaded = now()
const answer = check('hyperlink', target)
const first = now()
const passive = io.splice(0)
streams[0].read(0)
streams[1].write('')
streams[2].write('')
restore.forEach(fn => fn())

const url = 'https://example.org/dependencies'
const diagnosis = missing.length ? 'missing ' + missing.join(', ') : 'ok'
const action = answer.action
const label = action.kind === 'use' ? '[\x1b]8;;' + url + '\x07there\x1b]8;;\x07]END' : '[there]END'
const message = diagnosis + ' ' + label + ' ' + url
process.stdout.write(JSON.stringify({name: pkg.name, missing, diagnosis, url}) + '\n')
if (action.text !== 'reroute') process.stderr.write(message + '\n')
writeFileSync(log, JSON.stringify({passive, control: io, importNs: Number(loaded - start),
  firstNs: Number(first - loaded), answer, tty: streams.map(s => s.isTTY === true), ci: process.env.CI === '1'}))
process.exitCode = missing.length ? 1 : 0
