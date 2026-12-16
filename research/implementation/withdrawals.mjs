import {readFileSync} from 'node:fs'
import {catalogue, createSession, capture, planAudience} from 'terminal-capabilities'

const {cases, payload} = JSON.parse(readFileSync(0, 'utf8'))
const original = catalogue()
const register = rules => ['F07', 'F33', 'F86', 'F87'].flatMap(rules.rulesFor)

function trial({id, identity, client}) {
  const target = {output: {kind: 'tty'}, path: {end: 'display', hops: client ? [{kind: 'tmux', client}] : []}}
  const responder = target.path.hops.length
  function open(rules) {
    const session = createSession(target, undefined, rules)
    session.declare({kind: 'version', identity}, {responder})
    const view = session.snapshot()
    function inspect() {
      const {advice, delivery, parser} = view.explain('hyperlink')
      const input = capture({...target, path: {...target.path, hops: target.path.hops.map(h => ({...h, limit: 500}))}})
      const request = {operation: 'hyperlink', payload: Buffer.from(payload, 'hex'), reply: 'none'}
      const {action, reason} = planAudience(request, [{input, endpoint: advice.support, channel: 'paired'}], true, rules)
      return {parser, transport: delivery.steps[0]?.tmux, support: advice.support, action: advice.action,
        audience: {action, reason}}
    }
    session.close()
    return {inspect, status: session.snapshot().status}
  }

  const first = open(original)
  const before = first.inspect()
  const corrected = catalogue(undefined, [{rule: id}])
  const second = open(corrected)
  const after = second.inspect()
  return {before, after, retained: JSON.stringify(first.inspect()) === JSON.stringify(before),
    register: JSON.stringify(register(corrected)) === JSON.stringify(register(original)),
    status: [first.status, second.status]}
}

console.log(JSON.stringify({rules: register(original), trials: cases.map(trial)}))
