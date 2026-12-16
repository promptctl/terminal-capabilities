// [LAW:effects-at-boundaries] A host owns termios. The installed application owns its two callbacks.
import {readSync, readFileSync, writeSync} from 'node:fs'
import {isatty} from 'node:tty'
import {createSession, selectInput, planMouse} from 'terminal-capabilities'

const [control, supplied, failure, gate] = process.argv.slice(2)
const stdin = {handle: 'stdin', transport: 'pipe', foreground: false, reader: 'other'}
const handles = [stdin]
if (control !== '-') handles.push(JSON.parse(supplied))
const fds = [0, Number(control)]
const inputs = handles.map((h, i) => ({...h, platform: 'posix', direction: 'input', isTTY: isatty(fds[i])}))
const choices = selectInput(inputs)
const session = createSession({output: {kind: 'pipe'}, role: 'machine', inputs})
const view = session.snapshot()
const keyboard = planMouse(view, {mode: 1000, encoding: 'sgr', coordinates: 'cell'}).keyboardFallback
const {action} = keyboard.capability
const binding = action.binding
const report = row => writeSync(1, JSON.stringify(row) + '\n')
report({choices, inputs, picker: keyboard.kind, action, prompt: view.check('input.line').action})
let callback = 'none'
const line = value => { callback = 'line:' + value }
const key = value => {
  callback = 'key:' + value
  if (failure === 'fail') throw Error('fixture failure')
}
try {
  const ready = Buffer.alloc(1)
  if (readSync(Number(gate), ready) !== 1 || ready.toString() !== 'G') throw Error('Missing host release')
  if (binding) {
    const data = Buffer.alloc(binding.mode === 'line' ? 32 : 1)
    const count = readSync(fds[binding.index], data)
    const deliver = binding.mode === 'line' ? line : key
    deliver(data.subarray(0, count).toString())
  }
} catch (error) {
  if (error.message !== 'fixture failure') throw error
  callback += ':failed'
} finally {
  session.close()
}
report({callback, data: readFileSync(0, 'utf8')})
