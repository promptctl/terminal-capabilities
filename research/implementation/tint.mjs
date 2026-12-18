import {readFileSync} from 'node:fs'
import {snapshot} from 'terminal-capabilities'

const {cases} = JSON.parse(readFileSync(0, 'utf8'))
const codes = {'underline.single': '\x1b[4m', 'underline.curly': '\x1b[4:3m'}
console.log(JSON.stringify(cases.flatMap(({host, target}) => ['single', 'curly'].map(shape => {
  const start = process.hrtime.bigint()
  const view = snapshot(target)
  const answers = ['underline.colour', 'underline.colour.reset', 'underline.reset', 'underline.' + shape]
    .map(op => view.check(op))
  const ns = Number(process.hrtime.bigint() - start)
  const [tint, restore, hide, line] = answers.map(answer => answer.action)
  const begin = codes[line.kind === 'use' ? line.encoding : line.text]
  if (!begin || hide.kind !== 'use') throw Error('No reversible shape')
  const colour = tint.kind === 'use' ? '\x1b[58:2::255:0:0m' : ''
  // [LAW:effects-at-boundaries] This fixture owns every attribute. A nested span cannot assume that.
  const end = !colour ? '\x1b[24m' : restore.kind === 'use' ? '\x1b[59;24m' : '\x1b[0m\x1b[33m'
  const frame = 'P[\x1b[33mA' + begin + colour + 'WW' + end + 'XX\x1b[36m' + begin + 'WW\x1b[24mZ\x1b[0m]END'
  return {host, shape, ns, answers, emitted: Buffer.from(frame).toString('hex')}
}))))
