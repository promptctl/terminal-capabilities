import {readFileSync} from 'node:fs'
import {chooseDelivery, queryBytes} from 'terminal-capabilities'

const [grid, wire, paired] = JSON.parse(readFileSync(0, 'utf8'))
const display = {build: {product: 'xterm.js', version: wire.engine}}
const url = 'https://example.org/study'
const link = {operation: 'hyperlink', payload: Buffer.from('\x1b[1;1H[\x1b]8;;' + url + '\x07there\x1b]8;;\x07]END'), reply: 'none'}
const query = {operation: 'cursor.query', payload: queryBytes({kind: 'cursor'}), reply: 'required'}

function recipient(layers) {
  return {destination: {writer: {output: {kind: 'tty'}, scope: {target: 'private-output', recipient: 'private-seat', generation: 1}},
    display, layers}, channel: 'paired'}
}
function tmux(before, request) {
  const [term, , , features] = before.client.split('|')
  return {kind: 'tmux', limit: 4096, client: {term, features, request: request || 'default',
    visible: before.visible === '1|1', version: grid.version, binary: grid.binary, allowPassthrough: before.option}}
}
const [off, wrapper, native, both] = grid.rows.map(row => recipient([tmux(row.before, row.request)]))
const screen = {kind: 'screen', limit: 4096, version: wire.screen.split(' ')[2],
  term: 'xterm-256color', binary: wire.binaries.screen, passthrough: true}
const screenOnly = recipient([screen])
const nestedReadback = wire.cases.find(row => row.path.join() === 'tmux,screen').before
const [nestedTerm, nestedFeatures] = nestedReadback.client.split('|')
const inner = tmux({client: [nestedTerm, 80, 24, nestedFeatures].join('|'), visible: nestedReadback.active,
  option: nestedReadback.gate}, 'hyperlinks')
const privateMembers = members => members.map((member, i) => ({...member, privateWriter: 100 + i}))
const mixed = Object.values(paired.trials.at(-1).members).map(({features}) => {
  const known = features.includes('hyperlinks')
  const measured = known ? native : off
  const layer = measured.destination.layers[0]
  return recipient([{...layer, client: {...layer.client, features}}])
})
function frame(encoding, request) {
  if (encoding.encoding === 'text') return Buffer.from('[there]END ' + url)
  let bytes = Buffer.from(request.payload)
  for (const kind of (encoding.wrappers ?? []).toReversed()) {
    const body = bytes.toString('latin1')
    bytes = Buffer.from('\x1bP' + (kind === 'tmux' ? 'tmux;' + body.replaceAll('\x1b', '\x1b\x1b') : body) + '\x1b\\', 'latin1')
  }
  return bytes
}
function run(members, request = link, complete = true) {
  const result = chooseDelivery(request, {complete, members})
  const {action} = result
  const writes = action.kind === 'private' ? action.writes : action.kind === 'common' ? [action] : []
  return {action, reasons: result.reasons.map(r => r.rule), members: result.members, publicReport: JSON.stringify(result),
    bytes: writes.map(write => frame(write, request).toString('hex'))}
}
function blocked(member) {
  return {...member, destination: {...member.destination,
    writer: {...member.destination.writer, formatter: {text: 'strip', hyperlink: 'strip'}}}}
}
const sized = limit => recipient([{...inner, limit}, screen])
const exact = frame({encoding: 'wrapped', wrappers: ['tmux','screen']}, link).length
console.log(JSON.stringify({
  native: run([native,both]), homogeneous: run([wrapper,both]), mixed: run(mixed),
  private: run(privateMembers([wrapper,native])), separate: run(privateMembers([wrapper,screenOnly])),
  missing: run(privateMembers([wrapper,native]), link, false),
  duplicate: run([wrapper,native].map(member => ({...member, privateWriter: 100}))),
  blocked: run(privateMembers([wrapper,blocked(native)])),
  exact: run([sized(exact)]), short: run([sized(exact-1)]),
  query: run(privateMembers([wrapper,both]), query)
}))
