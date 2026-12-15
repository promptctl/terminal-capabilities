import {assess, capture} from 'terminal-capabilities'

const input = capture({output: {kind: 'browser'}, scope: {target: 'widget', generation: 1, recipient: 'view'}})
const claim = assess(input, 'hyperlink')
if (claim.support !== 'unknown' || claim.reasons[0].rule !== 'support.missing') {
  throw new Error('An undeclared widget has no support evidence')
}
