import {readFileSync} from 'node:fs'
import {calibrateWidth, detectGeometry} from 'terminal-capabilities'

const [sample] = JSON.parse(readFileSync(0, 'utf8'))
// Two candidate models for this corpus. Neither gets the answers for the test strings.
const segments = new Intl.Segmenter('en', {granularity: 'grapheme'})
const providers = [
  {name: 'code points', version: '1', measure: text => [...text].length},
  {name: 'clusters', version: process.versions.unicode, measure: text =>
    [...segments.segment(text)].reduce((sum, {segment}) =>
      sum + (/[\p{Extended_Pictographic}\p{Regional_Indicator}\p{Script=Han}]/u.test(segment) ? 2 : 1), 0)}
]
const results = {}
for (const [id, {child}] of Object.entries(sample.runs)) {
  const [columns, rows] = child.size
  const grid = detectGeometry({isTTY: true, columns, rows})
  const context = {id, font: 'initial', providers}
  const samples = ['x', '中', 'e\u0301'].map((text, i) => {
    const answer = Buffer.from(child.calibrate[i].reply, 'hex').toString()
    return {text, cells: Number(/^\x1b\[5;(\d+)R$/.exec(answer)[1]) - 1}
  })
  const fit = calibrateWidth(grid, context, samples)
  results[id] = {samples, providers: fit.compatible, predictions: child.samples.map(({text, column}) =>
    ({text, column, ...fit.measure(text, column)})),
    valid: fit.appliesTo(grid, context), font: fit.appliesTo(grid, {...context, font: 'replacement'}),
    narrower: fit.appliesTo(detectGeometry({isTTY: true, rows, columns: 40}), context),
    revision: fit.appliesTo(grid, {...context, providers: providers.map(p => ({...p, version: 'changed'}))})}
}
console.log(JSON.stringify(results))
