import {readFileSync} from 'node:fs'
import {tmuxLink, createSession} from 'terminal-capabilities'

function inspect({client, identity}) {
  const transport = tmuxLink(client)
  const session = createSession({output: {kind: 'tty'}, path: {end: 'display', hops: [{kind: 'tmux', client}]}})
  const passive = session.snapshot().check('hyperlink')
  session.declare({kind: 'version', identity}, {responder: 1})
  const {advice, parser, delivery} = session.snapshot().explain('hyperlink')
  session.close()
  return {transport, passive, advice, parser, delivery, status: session.snapshot().status}
}

console.log(JSON.stringify(JSON.parse(readFileSync(0, 'utf8')).map(inspect)))
