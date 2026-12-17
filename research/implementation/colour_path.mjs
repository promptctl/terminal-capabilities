import {readFileSync, writeFileSync, fstatSync} from 'node:fs'
import {check} from 'terminal-capabilities'

const {mode, overlap, formatter, hops} = JSON.parse(readFileSync(0, 'utf8'))
const writer = {output: process.stderr, env: process.env, overlap}

// [LAW:effects-at-boundaries] The fixture owns its previous branches, encoder and writes.
function incumbent() {
  const pager = hops.at(-1)
  if (overlap === 'machine') return {kind: 'fallback', text: 'reroute'}
  if (formatter.colour === 'strip' || pager.options === 'unknown' || !pager.options.includes('-FRX')) {
    return {kind: 'fallback', text: 'plain'}
  }
  return {kind: 'use', encoding: hops.some(hop => hop.kind === 'quantize') ? 'indexed' : 'rgb'}
}

function encode(action) {
  if (action.kind === 'fallback') return action.text === 'plain' ? 'PRT.END\n' : ''
  const code = (r, g, b) => {
    if (action.encoding === 'rgb') return '38;2;' + [r, g, b].join(';')
    if (action.encoding === 'basic') return '34'
    const channel = n => n < 48 ? 0 : n < 115 ? 1 : Math.floor((n - 35) / 40)
    return '38;5;' + (16 + 36 * channel(r) + 6 * channel(g) + channel(b))
  }
  return 'P\x1b[' + code(94, 135, 175) + 'mR\x1b[' + code(96, 135, 175) + 'mT\x1b[0m.END\n'
}

const target = mode === 'bare' ? writer : {...writer, formatter, path: {hops, end: 'display'}}
const start = process.hrtime.bigint()
const result = mode === 'incumbent' ? {action: incumbent()} : check('colour', target)
const ns = Number(process.hrtime.bigint() - start)
const {action, inferred, requested, reasons} = result
writeFileSync('result.json', JSON.stringify({action, inferred, requested, reason: reasons?.[0].rule, ns,
  pipes: [1, 2].map(fd => fstatSync(fd).isFIFO())}))
process.stdout.write('{"ok":true}\n')
const message = encode(action)
if (message) process.stderr.write(message)
