import {createHash} from 'node:crypto'
import {readFileSync} from 'node:fs'
import {release} from 'node:os'
import headless from '@xterm/headless'

const sgr = value => '\x1b[' + value + 'm'
const pairs = [
  ['B', 1, 22], ['F', 2, 22], ['I', 3, 23], ['V', 7, 27], ['S', 9, 29], ['O', 53, 55],
  ['U', 4, 24], ['C', '4:3', 24], ['D', '4:4', 24], ['H', '4:5', 24]
]
const row = 'P' + sgr('31;44') + 'A' + sgr('38;5;196;48;5;17') + 'X' +
  sgr('38;2;94;135;175') + 'R' + sgr('38;2;96;135;175') + 'T' + sgr(0) + '.' + sgr('33;44') + ':' +
  pairs.map(([mark, on, off]) => sgr(on) + mark + sgr(off) + mark.toLowerCase()).join('') +
  sgr('4:3;58:2::255:0:0') + 'K' + sgr(59) + 'L' + sgr(24) + 'l' + sgr(0) + 'END'

// [LAW:effects-at-boundaries] Only this development path quantises the two foreground requests.
function translate(text) {
  const cube = [0, 95, 135, 175, 215, 255]
  const nearest = n => cube.reduce((best, level, i) =>
    Math.abs(n - level) < Math.abs(n - cube[best]) ? i : best, 0)
  return text.replace(/\x1b\[38;2;(\d+);(\d+);(\d+)m/g, (_, r, g, b) =>
    sgr('38;5;' + (16 + 36 * nearest(r) + 6 * nearest(g) + nearest(b))))
}

function observe(cell) {
  const flags = {bold: cell.isBold(), faint: cell.isDim(), italic: cell.isItalic(),
    inverse: cell.isInverse(), strike: cell.isStrikethrough(), overline: cell.isOverline()}
  return {text: cell.getChars(), fg: [cell.getFgColorMode(), cell.getFgColor()],
    bg: [cell.getBgColorMode(), cell.getBgColor()], underline: cell.getUnderlineStyle(),
    line: [cell.getUnderlineColorMode(), cell.getUnderlineColor()],
    flags: Object.keys(flags).filter(key => flags[key])}
}

async function capture(delivered) {
  const terminal = new headless.Terminal({cols: 80, rows: 24, allowProposedApi: true})
  const bytes = Buffer.from(delivered)
  const result = {grid: [terminal.cols, terminal.rows], input_hex: Buffer.from(row).toString('hex'),
    delivered_hex: bytes.toString('hex'), disposed: false}
  try {
    const start = process.hrtime.bigint()
    await new Promise(done => terminal.write(bytes, done))
    result.write_ns = Number(process.hrtime.bigint() - start)
    const {cursorX, cursorY} = terminal.buffer.active
    const line = terminal.buffer.active.getLine(0)
    result.cursor = [cursorX, cursorY]
    result.text = line.translateToString(true)
    result.cells = Array.from(result.text, (_, i) => observe(line.getCell(i)))
  } catch (error) {
    result.failure = error.message
  } finally {
    terminal.dispose()
    result.disposed = true
  }
  return result
}

const digest = file => createHash('sha256').update(readFileSync(new URL(file, import.meta.url))).digest('hex')
const engine = JSON.parse(readFileSync(new URL('node_modules/@xterm/headless/package.json', import.meta.url)))
const record = {
  method: 'M03.2', questions: ['Q03.1', 'Q18.1'], utc: new Date().toISOString(),
  node: process.version, system: process.platform, release: release(), arch: process.arch,
  engine: engine.name, version: engine.version, engine_sha256: digest(import.meta.resolve(engine.name)),
  recorder_sha256: digest(import.meta.url), lock_sha256: digest('package-lock.json'),
  runs: {direct: await capture(row), translated: await capture(translate(row))}
}
console.log(JSON.stringify(record))
