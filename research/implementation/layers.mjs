import {readFileSync} from 'node:fs'
import {detectDelivery, parseReply} from 'terminal-capabilities'

const [trial, grid, versions, , direct, relays, zellij] = JSON.parse(readFileSync(0, 'utf8'))
const writer = {output: {kind: 'tty'}}
const display = {build: {product: 'xterm.js', version: trial.engine}}
const bytes = end => Buffer.from('\x1b[1;1H[\x1b]8;;https://example.org/study' + end + 'there\x1b]8;;' + end + ']END')
const bel = bytes('\x07')
const request = Buffer.from('\x1b[7;13H\x1b[6n')

function observed({path, before}) {
  return path.map(kind => {
    const limit = 4096
    if (kind === 'screen') return {kind, limit, binary: trial.binaries.screen,
      version: trial.screen.split(' ')[2], passthrough: true}
    const [term, features] = before.client.split('|')
    return {kind, limit, client: {term, features, visible: before.active === '1|1', request: 'hyperlinks',
      binary: trial.binaries.tmux, version: trial.tmux, allowPassthrough: before.gate}}
  })
}

function route(destination, operation, payload) {
  const delivery = detectDelivery(destination, operation)
  const {action, reason, audience: [{opaque}]} = delivery.plan(payload, 'paired')
  const {outcome, steps} = delivery.trace
  return {action, reason, opaque: opaque.reason, sizes: opaque.steps.map(s => s.size),
    outcome, steps: steps.map(s => s.kind), responder: delivery.responder, endpoint: delivery.endpoint}
}

const wire = trial.cases.map(row => {
  const destination = {writer, display, layers: observed(row)}
  const name = row.sample.name
  if (name === 'forward') return route(destination, 'cursor.query', request)
  const payload = name === 'bel' ? bel : bytes('\x1b\\')
  return route(destination, 'hyperlink', payload)
})

const features = grid.rows.map(({before, request}) => {
  const [term, , , names] = before.client.split('|')
  const client = {term, features: names, visible: before.visible === '1|1', binary: grid.binary, version: grid.version,
    request: request || 'default', allowPassthrough: before.option}
  return route({writer, display, layers: [{kind: 'tmux', client, limit: 4096}]}, 'hyperlink', bel)
})

const transport = {}
for (const [name, {channel}] of Object.entries(direct.cases)) {
  let layers = [], output = writer.output
  if (channel) {
    layers = [{kind: 'ssh', implementation: 'AsyncSSH', version: channel.asyncssh, remotePty: channel.pty,
      remotePlatform: direct.system}]
    if (!channel.pty) output = {endpoint: {direction: 'output', handle: 'stream', platform: 'posix',
      transport: 'pipe', isTTY: false, destination: {kind: 'widget', handle: 'grid'}}}
  } else if (name === 'zellij') {
    layers = [{kind: name, binary: zellij.zellij_sha256, version: zellij.zellij.split(' ')[1], settings: {pane_frames: 'false'}}]
  } else if (name !== 'direct') {
    // E27 names the outermost relay first. Match its topology to the E158c readbacks.
    const order = name.split('-').reverse().join()
    layers = observed(trial.cases.find(row => row.path.join() === order))
  }
  const destination = {writer: {output}, display, layers, localPlatform: relays.system}
  transport[name] = {link: route(destination, 'hyperlink', bel), query: route(destination, 'cursor.query', request)}
}

const [mux] = observed(trial.cases.find(row => row.path.join() === 'tmux' && row.before.gate === 'on'))
const hint = {...writer, env: {TERM_PROGRAM: 'alacritty', TERM_PROGRAM_VERSION: '0.10.1'}}
const current = {replies: [{kind: 'version', identity: 'VTE(7600)'}]}
const identity = versions.cases.find(row => row.case === 'tmux').child.probes.find(p => p.name === 'xtversion')
const version = parseReply(Buffer.from(identity.reply_hex.replaceAll(' ', ''), 'hex'))
const contrast = [
  {writer: hint, layers: []}, {writer: hint, display: current, layers: []},
  {writer: hint, display: {build: {product: 'alacritty'}}, layers: []},
  {writer: hint, display: {build: {...display.build, version: '6.0.1'}}, layers: []},
  ...[{version: undefined}, {binary: 'other'}, {visible: false}, {features: undefined, allowPassthrough: undefined}]
    .map(change => ({writer, display, layers: [{...mux, client: {...mux.client, ...change}}]})),
  {writer, display, layers: [{...mux, client: {...mux.client, version: undefined}, replies: [version]}]},
  {writer: {...writer, role: 'machine'}, display, layers: [mux]}
].map(d => route(d, 'hyperlink', bel))

const gap = {kind: 'unknown'}
const pane = {...mux, replies: [{kind: 'cursor', row: 3, column: 7}]}
const origin = [[pane, gap], [gap, pane]].map(layers => route({writer, display, layers}, 'cursor.query', request))
const boundaries = [22, 21].map(limit => route({writer, display, layers: [{...mux, limit}]}, 'cursor.query', request))
console.log(JSON.stringify({wire, features, transport, contrast, origin, boundaries}))
