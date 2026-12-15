/** M15.2 · Private editor integration. Keep child exit, received marks and actual selections apart. */
import {spawnSync} from 'node:child_process'
import {capture} from '../chrome.mjs'

const commands = [['good', 'ALPHA', 0], ['bad', 'BETA', 7], ['unknown', 'GAMMA', 7]].map(([name, word, code]) => {
  const result = spawnSync('/bin/sh', ['-c', 'printf "%s" "$1"; exit "$2"', 'study', word, String(code)],
    {encoding: 'utf8', env: {}})
  return {name, output: result.stdout, status: result.status, signal: result.signal, error: result.stderr}
})

function frame(protocol, variant) {
  const mark = value => protocol ? ('\x1b]' + protocol + ';' + value + '\x07').repeat(variant === 'duplicate' ? 2 : 1) : ''
  const prompt = mark('A') + 'STUDY> ' + mark('B')
  const cwd = protocol && variant !== 'withheld' ? '\x1b]7;file://study.invalid/CWD_PRIVATE_E71\x07' : ''
  const lines = commands.map(({name, output, status}) => prompt + name + '\r\n' + mark('C') +
    output + '\r\n' + mark(name === 'unknown' ? 'D' : 'D;' + status))
  return cwd + lines.join('') + prompt
}

async function observe(page, data) {
  const start = performance.now()
  const raw = Buffer.from(data)
  const initial = await page.evaluate(async () => {
    document.body.innerHTML = '<button>Previous</button><output></output><main></main>'
    const term = window.term = new Terminal({cols: 48, rows: 10, allowProposedApi: true})
    term.open(document.querySelector('main'))
    const history = [], events = window.events = []
    window.diagnostics = {directory: 'absent'}
    let prompt
    term.parser.registerOscHandler(7, value => {
      diagnostics.directory = value.startsWith('file://') ? 'provided' : 'unknown'
      return true
    })
    for (const id of [133, 633]) {
      term.parser.registerOscHandler(id, value => {
        const {cursorX, cursorY} = term.buffer.active
        events.push([id, value, cursorX, cursorY])
        if (value === 'A') prompt = term.registerMarker(0)
        if (value === 'D' || value.startsWith('D;')) {
          history.push({prompt, status: value.split(';')[1] ?? 'unknown'})
        }
        return true
      })
    }
    document.querySelector('button').onclick = () => {
      const command = history.pop()
      if (!command) return
      const row = command.prompt.line
      const text = term.buffer.active.getLine(row).translateToString(true)
      term.select(0, row, text.length)
      document.querySelector('output').textContent = command.status
    }
    window.observe = () => ({selection: term.getSelection(), position: term.getSelectionPosition() ?? null,
      rows: Array.from({length: term.rows}, (_, i) => term.buffer.active.getLine(i).translateToString(true).trimEnd())})
    await painted()
    return observe()
  })
  const result = {initial, input_hex: raw.toString('hex'), jumps: []}
  try {
    Object.assign(result, await page.evaluate(async bytes => {
      await write(term, new Uint8Array(bytes))
      await painted()
      return {events, diagnostics, screen: observe(), grid: [term.cols, term.rows]}
    }, [...raw]))
    for (let i = 0; i < 3; i++) {
      await page.getByRole('button', {name: 'Previous'}).click()
      const selected = await page.evaluate(async () => {
        await painted()
        return {text: term.getSelection(), start: term.getSelectionPosition()?.start ?? null}
      })
      result.jumps.push({...selected, status: await page.locator('output').innerText(), ms: performance.now()-start})
    }
  } finally {
    result.disposed = await page.evaluate(() => {
      term.dispose()
      const disposed = document.querySelector('.xterm') === null
      document.body.replaceChildren()
      return disposed
    })
    result.elapsed_ms = performance.now() - start
  }
  return result
}

await capture(import.meta.url, 'Q15.1', 'M15.2', null, async page => {
  const trials = [{variant: 'ordinary', protocol: null, host: await observe(page, frame(null, 'ordinary'))}]
  for (const protocol of [133, 633]) {
    for (const variant of ['direct', 'duplicate', 'withheld', 'nested']) {
      const row = {protocol, variant}
      let wire = frame(protocol, variant)
      if (variant === 'nested') {
        row.pane = await observe(page, wire)
        // [LAW:effects-at-boundaries] This controlled relay consumes lifecycle marks alone.
        wire = wire.replace(/\x1b\](?:133|633);[^\x07]*\x07/g, '')
      }
      row.host = await observe(page, wire)
      trials.push(row)
    }
  }
  return {commands, trials}
})
