// M08.3. The launcher supplies measured membership and paths. The writer knows no terminal names.
import {execFileSync} from 'node:child_process'
import {createConnection} from 'node:net'
import {createInterface} from 'node:readline'
import {writeSync} from 'node:fs'
import {check, createSession, planAudience, snapshot} from 'terminal-capabilities'

const url = 'https://example.org/study'
const linked = '[\x1b]8;;' + url + '\x07there\x1b]8;;\x07]END'
const plain = '[there]END'
const payload = Buffer.from(linked)

function assess({recipient, path}) {
  const scope = {target: 'stdout', recipient, generation: 1}
  const target = {output: process.stdout, path, scope, observations: [
    {scope, operation: 'hyperlink', source: 'host', when: 'before', kind: 'support', value: true}
  ]}
  const cli = check('hyperlink', target)
  const session = createSession(target)
  const view = session.snapshot()
  session.close()
  const one = snapshot(target).explain('hyperlink')
  const interactive = view.explain('hyperlink')
  // [LAW:verifiable-goals] Retain the decision and route separately for both public entry points.
  const explain = report => ({action: report.advice.action, support: report.advice.support,
    reasons: report.advice.reasons.map(r => r.rule), delivery: report.delivery.outcome})
  return {input: view.input, report: {recipient, path, cli: explain(one), session: explain(interactive),
    check: cli.action}}
}

function render(clients) {
  const rows = clients.map(assess)
  const common = planAudience({operation: 'hyperlink', payload, reply: 'none'},
    rows.map(({input}) => ({input, endpoint: 'supported', channel: 'unpaired'})), true)
  const representation = choices => {
    if (common.action === 'decline' || common.action === 'wrapped') throw Error('no native or text route')
    return (common.action === 'native' && choices.every(a => a.kind === 'use') ? linked : plain) + ' ' + url
  }
  const cli = representation(rows.map(r => r.report.check))
  const view = representation(rows.map(r => r.report.session.action))
  const frame = Buffer.from('\x1b[H\x1b[2JCLI' + cli + '\x1b[2;1HAPP' + view +
    '\x1b[3;1HREF' + linked + '\x1b[4;1HFINISH')
  if (writeSync(1, frame) !== frame.length) throw Error('short frame')
  return {clients: rows.map(r => r.report), common: {action: common.action, reason: common.reason},
    frame: frame.toString('hex')}
}

// [LAW:effects-at-boundaries] Control traffic stays off the PTY, even during attachment.
const flags = () => execFileSync('stty', ['-g'], {stdio: [0, 'pipe', 2], encoding: 'utf8'})
const before = flags()
const control = createConnection(process.argv[2])
const send = value => control.write(JSON.stringify(value) + '\n')
control.setTimeout(8000, () => control.destroy(Error('missing controller')))
send({pid: process.pid, grid: [process.stdout.columns, process.stdout.rows], term: process.env.TERM})
for await (const message of createInterface({input: control})) {
  if (message === 'stop') {
    send({unchanged: flags() === before})
    break
  }
  const result = render(JSON.parse(message))
  send({...result, readers: process.stdin.listenerCount('data'), elapsed_ms: performance.now()})
}
control.end()
