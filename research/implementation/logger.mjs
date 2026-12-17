import {readFileSync, writeFileSync, writeSync} from 'node:fs'
import {createRequire} from 'node:module'
import {isatty} from 'node:tty'
import {inspectEndpoint, planDiagnostic} from 'terminal-capabilities'

const [cli, manifest, result, launch] = process.argv.slice(2)
const {logger, raw, pager, alias, spare} = JSON.parse(launch)
const require = createRequire(cli)
const {log} = require('proc-log')
const Display = require('../lib/utils/display.js')
const display = new Display(process)
try {
  await display.load({command: 'ls', heading: 'npm', loglevel: 'error', json: true, progress: false,
    stdoutColor: false, stderrColor: false, timing: false, unicode: true})
  const resolve = createRequire(manifest)
  const missing = Object.keys(JSON.parse(readFileSync(manifest)).dependencies).filter(name => {
    try { resolve.resolve(name); return false } catch (error) {
      if (error.code !== 'MODULE_NOT_FOUND') throw error
      return true
    }
  })
  const url = 'https://example.org/help'
  const diagnosis = missing.length ? 'missing ' + missing.join(', ') : 'ok'
  const handles = [1, 2, ...(spare ? [spare] : [])]
  const tty = handles.map(isatty)
  const outputs = handles.map((fd, i) => inspectEndpoint({platform: 'posix', direction: 'output',
    handle: String(fd), transport: tty[i] ? 'pty' : 'pipe', isTTY: tty[i]}).output)
  const writers = outputs.map((output, i) => ({
    output, env: process.env, links: 'always', role: i ? 'human' : 'machine',
    sink: i === 0 || i === 1 && alias ? 'report' : 'human-' + i,
    path: i === 1 && pager ? {hops: [pager], end: 'display'} : 'direct',
    formatter: i === 1 && logger ? {hyperlink: 'escape', 'colour.rgb': 'escape'} : {}
  }))
  const start = process.hrtime.bigint()
  const action = raw ? {kind: 'write', index: 1, colour: {action: {kind: 'use', encoding: 'indexed'}},
    hyperlink: {action: {kind: 'use'}}} : planDiagnostic(writers).action
  const ns = Number(process.hrtime.bigint() - start)
  writeSync(1, JSON.stringify({diagnosis, missing, url}) + '\n')
  const send = [undefined, logger ? text => log.error('', text) : text => writeSync(2, text + '\n'),
    text => writeSync(spare, text + '\n')]
  if (action.kind === 'write') {
    const colour = action.colour.action
    const code = {basic: '34', indexed: '38;5;67', rgb: '38;2;94;135;175'}
    const label = colour.kind === 'use' ? '\x1b[' + code[colour.encoding] + 'mthere\x1b[0m' : 'there'
    const span = action.hyperlink.action.kind === 'use'
      ? '\x1b]8;;' + url + '\x1b\\' + label + '\x1b]8;;\x1b\\' : label
    send[action.index](diagnosis + ' [' + span + ']END ' + url)
  }
  writeFileSync(result, JSON.stringify({ns, tty, ci: process.env.CI === '1',
    decision: {kind: action.kind, index: action.index, vt: action.vtOutput, colour: action.colour?.action,
      link: action.hyperlink?.action}}))
  process.exitCode = missing.length ? 1 : 0
} finally {
  display.off()
}
