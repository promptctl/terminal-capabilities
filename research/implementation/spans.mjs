import {execFileSync} from 'node:child_process'
import {createHash} from 'node:crypto'
import {readFileSync} from 'node:fs'
import {snapshot, catalogue, planSpan} from 'terminal-capabilities'

// [LAW:effects-at-boundaries] The renderer chooses both the palette values and the terminal encoder.
const uri = 'https://example.org'
const shapes = {'underline.single': '4', 'underline.double': '4:2', 'underline.curly': '4:3'}
const foregrounds = {basic: '33', indexed: '38;5;226', rgb: '38;2;255;255;0'}
const resets = {'style.reset': '0', 'underline.reset': '24'}
const sgr = code => code ? '\x1b[' + code + 'm' : ''
function render({kind, link, foreground, underline, tint, begin, reset}) {
  if (kind !== 'write') throw Error('No label')
  const linked = link.kind === 'use'
  if (linked && link.route.some(step => step.kind !== 'native')) throw Error('Needs a different encoder')
  const label = linked ? '\x1b]8;;' + uri + '\x1b\\there\x1b]8;;\x1b\\' : 'there'
  const style = sgr(resets[begin]) + sgr(foregrounds[foreground]) + sgr(shapes[underline]) + sgr(tint && '58:2::255:0:0')
  const address = linked && link.text === 'linked-label' ? '' : '(' + uri + ')'
  return 'P[' + style + label + sgr(resets[reset]) + ']' + address + '[\x1b[36m\x1b[4mWW\x1b[0m]END'
}

const {cases} = JSON.parse(readFileSync(0, 'utf8'))
function draw({host, target}, rules) {
  const start = process.hrtime.bigint()
  const plan = planSpan(snapshot(target, rules), {ownsStyle: true})
  const ns = Number(process.hrtime.bigint() - start)
  return {host, ns, plan, emitted: Buffer.from(render(plan)).toString('hex')}
}
const rows = cases.map(input => draw(input))
const id = snapshot(cases[0].target).check('underline.colour').inference.rules[0].id
rows.push({...draw(cases[0], catalogue(undefined, [{rule: id}])), withdrawn: id})
const remove = ['underline.single', 'underline.curly'].map(op =>
  ({rule: snapshot(cases[0].target).check(op).inference.rules[0].id}))
rows.push({...draw(cases[0], catalogue(undefined, remove)), withdrawn: remove})
const input = {...cases[0].target, env: {...cases[0].target.env, NO_COLOR: '1'}}
const clean = draw({host: 'direct', target: input})
for (const prepare of [false, true]) {
  const request = prepare ? clean.plan : {...clean.plan, begin: undefined}
  const armed = render(request).replace('P[', 'P[\x1b[58:2::255:0:0m\x1b[24m')
  rows.push({...clean, input, prepare, emitted: Buffer.from(armed).toString('hex')})
}
const replay = JSON.parse(execFileSync(process.execPath, ['adopters.mjs'], {input: '{}'}))
rows[0].c8 = {caller: createHash('sha256').update(readFileSync('adopters.mjs')).digest('hex'),
  trials: replay.map(({trial, initial}) => ({trial, initial}))}
console.log(JSON.stringify(rows))
