import {readFileSync} from 'node:fs'
import {snapshot, planAttributes, planSpan} from 'terminal-capabilities'

const codes = {bold: 1, faint: 2, italic: 3, inverse: 7, strike: 9, overline: 53,
  'intensity.reset': 22, 'italic.reset': 23, 'inverse.reset': 27, 'strike.reset': 29, 'overline.reset': 55}
const sgr = ops => ops.map(name => '\x1b[' + codes[name] + 'm').join('')
const names = ['bold','faint','italic','inverse','strike','overline']
const uri = 'https://example.org'
function render({host, target}, missing) {
  const start = process.hrtime.bigint()
  const view = snapshot({...target, env: {...target.env, NO_COLOR: '1'},
    formatter: missing ? {'strike.reset':'strip'} : {}})
  const span = planSpan(view)
  const linked = span.link.kind === 'use'
  const link = text => linked ? '\x1b]8;;' + uri + '\x1b\\' + text + '\x1b]8;;\x1b\\' : text
  const plans = names.map(op => planAttributes(view, [op], []))
  function apply(plan, text) {
    return sgr(plan.open) + text + sgr(plan.close)
  }
  function pair(label, outer, inner) {
    const around = planAttributes(view, [outer], [])
    const inside = planAttributes(view, [inner], around.open)
    plans.push(around, inside)
    return apply(around, label[0] + apply(inside, link(label[1])) + label.slice(2))
  }
  const isolated = Array.from('BFIVSO', (ch, i) => apply(plans[i], ch) + ch.toLowerCase()).join('')
  const text = 'P[' + isolated + '|' + pair('ABCD', 'bold', 'faint') + '|' +
    pair('abcd', 'faint', 'bold') + ' ' + uri + ']END'
  return {host, name: missing ? 'missing' : 'installed', plans, linked, colour: view.input.colour.requested,
    emitted: Buffer.from(text).toString('hex'), ns: Number(process.hrtime.bigint() - start)}
}
const {cases} = JSON.parse(readFileSync(0,'utf8'))
console.log(JSON.stringify([...cases.map(item => render(item, false)), render(cases[0], true)]))
