import {readFileSync} from 'node:fs'
import {snapshot} from 'terminal-capabilities'

// [LAW:effects-at-boundaries] Choose the library's fallback before passing the bytes to the writer.
const sgr = {'underline.single': '4', 'underline.double': '4:2', 'underline.curly': '4:3'}
const {cases} = JSON.parse(readFileSync(0, 'utf8'))
console.log(JSON.stringify(cases.map(({host, target}) => {
  const start = process.hrtime.bigint()
  const view = snapshot(target)
  const answers = Object.keys(sgr).map(op => view.check(op))
  const ns = Number(process.hrtime.bigint() - start)
  const spans = answers.map(({action}) => {
    const code = sgr[action.kind === 'use' ? action.encoding : action.text]
    return code ? '[\x1b[' + code + 'mWW\x1b[24m]' : '[WW]'
  })
  return {host, answers, ns, emitted: Buffer.from('P' + spans.join('') + 'END').toString('hex')}
})))
