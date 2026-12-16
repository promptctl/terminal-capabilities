import {readFileSync} from 'node:fs'
import {createSession, parseReply} from 'terminal-capabilities'

function inspect({executable, hint, frame, responder, pane}) {
  const session = createSession({output: {kind: 'tty'},
    path: pane ? {hops: [{kind: 'unknown'}], end: 'display'} : 'direct',
    env: hint ? {TERM_PROGRAM: 'alacritty', TERM_PROGRAM_VERSION: '0.11.0'} : {}})
  function report() {
    const view = session.snapshot()
    const {parser, delivery, observedSupport} = view.explain('hyperlink')
    return {advice: view.check('hyperlink'), parser, delivery, observedSupport}
  }
  const passive = report()
  const reply = frame ? parseReply(Buffer.from(frame, 'hex')) : {kind: 'version', identity: executable}
  if (reply?.kind !== 'version') throw Error('Invalid control')
  if (frame) session.inject(reply, responder === undefined ? 0 : {responder})
  else session.declare(reply, {responder: 0})
  const current = report()
  const reading = session.snapshot().read(reply, responder)
  session.close()
  const closed = session.snapshot()
  return {passive, current, reading, status: closed.status, retired: !closed.read(reply, responder)}
}

console.log(JSON.stringify(JSON.parse(readFileSync(0, 'utf8')).map(inspect)))
