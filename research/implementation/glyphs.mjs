import {createHash} from 'node:crypto'
import {readFileSync} from 'node:fs'
import {inflateSync} from 'node:zlib'
import {detectGeometry, watchLayout} from 'terminal-capabilities'

const [earlier, live] = JSON.parse(readFileSync(0, 'utf8'))
function answer(view, text, critical) {
  const result = view.planText(text, critical)
  const fields = ['decode', 'glyph', 'shaping', 'bidi', 'selection', 'copy']
  return {...Object.fromEntries(fields.map(name => [name, result[name].support])),
    action: result.action, fontGlyph: result.fontGlyph}
}
function logical(text, decoded, {selection, copied, handled}) {
  return {text, decoded, selection, ...(handled && {copied})}
}
const replay = {}
for (const [route, row] of Object.entries(earlier.runs)) {
  const grid = {id: route, columns: 80, rows: 24}
  const renderer = {grid, font: earlier.font_sha256, samples: [
    logical(earlier.mixed, row.rows[4][0].slice(76) + row.rows[5][0], row.mixed),
    {text: 'سس', decoded: row.rows[1][0]}
  ]}
  const layout = watchLayout({kind: 'browser', ...grid}, () => ({renderer}))
  replay[route] = {wrap: answer(layout.current, earlier.mixed), joining: answer(layout.current, 'سس')}
  layout.close()
}

function observations(face, grid) {
  const {buffer, screen, visual, selections} = face
  const pixels = inflateSync(Buffer.from(screen.red, 'base64'))
  const span = pixels.length / grid.rows
  const ink = y => createHash('sha256').update(pixels.subarray(y*span, (y+1)*span)).digest('hex')
  return {grid, font: face.digest, glyphs: face.glyphs, samples: [
    ...[5, 6, 9].map(i => ({text: face.rows[0][i], decoded: buffer[0][0][i]})),
    {...logical(face.rows[1], buffer[1][0], selections.joined),
      shaping: {observed: ink(1), reference: ink(3), contrast: ink(2)}},
    logical(face.rows[2], buffer[2][0], selections.separate),
    {text: face.rows[4], decoded: buffer[4][0], bidi: {
      positions: visual.widget.map(pair => pair[1]), reference: visual.reference.map(pair => pair[1])}},
    logical(face.mixed, buffer[5][0].slice(12) + buffer[6][0], selections.mixed)
  ]}
}
const grid = {id: 'editor', columns: 16, rows: 9}
const models = [{name: 'single', version: '1', measure: s => [...s].length === 1 ? 1 : undefined}]
let face = live.faces[0]
let renderer = observations(face, grid)
const editor = watchLayout({kind: 'browser', ...grid}, () => ({
  context: {id: grid.id, font: face.digest, providers: models}, renderer,
  samples: [{text: 'x', cells: face.advances.x}]
}))
const symbol = {ascii: '?'}
const initial = editor.current
function inspect(view) {
  return {present: answer(view, 'x', symbol), absent: answer(view, '\u0378', symbol),
    arabic: answer(view, 'س', symbol), prose: answer(view, 'س'), joined: answer(view, 'سس'),
    separate: answer(view, 'س\u200cس'), visual: answer(view, 'AאבZ'), mixed: answer(view, face.mixed),
    advances: Object.keys(face.advances).map(s => [s, view.width.measure(s)])}
}
const first = inspect(initial)
face = live.faces[1]
editor.refresh()
const stale = answer(editor.current, 'x', symbol)
renderer = observations(face, grid)
editor.refresh()
const second = inspect(editor.current)
const original = answer(initial, 'س', symbol)
renderer = {grid, samples: renderer.samples}
editor.refresh()
const unseen = inspect(editor.current)
editor.close()
console.log(JSON.stringify({first, second, stale, original, unseen, replay}))
