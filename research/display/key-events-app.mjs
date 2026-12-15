import {createElement} from 'react'
import {render, Text, useApp, useInput} from 'ink'
import {appendFileSync, writeFileSync} from 'node:fs'
import {existsSync} from 'node:fs'
import {join} from 'node:path'

const [root, report] = process.argv.slice(2)
const events = []
const reportPath = join(root, report)
const logPath = join(root, 'public-events.jsonl')
const esc = '\x1b'

function App() {
  const {exit, suspendTerminal} = useApp()
  useInput((input, key) => {
    const event = {input, key: {...key}}
    events.push(event)
    appendFileSync(logPath, JSON.stringify(event) + '\n')
    if (input === 'z' && key.ctrl && key.eventType !== 'release') {
      void (async () => {
        process.stdout.write(`${esc}[<u`)
        await suspendTerminal(async () => {
          writeFileSync(join(root, 'suspended'), 'ready', {flag: 'wx'})
          while (!existsSync(join(root, 'resume'))) await new Promise(resolve => setTimeout(resolve, 5))
        })
        process.stdout.write(`${esc}[>3u`)
        writeFileSync(join(root, 'resumed'), 'ready', {flag: 'wx'})
      })()
    }
    if (key.escape && key.eventType !== 'release' && existsSync(join(root, 'cancel'))) {
      process.stdout.write(`${esc}[<u`)
      exit()
    }
  })
  return createElement(Text, null, 'KEY EVENTS E61')
}

const app = render(createElement(App), {kittyKeyboard: {mode: 'disabled'}, alternateScreen: true,
  exitOnCtrlC: false, interactive: true, patchConsole: false})
await app.waitUntilExit()
writeFileSync(reportPath, JSON.stringify({events}), {flag: 'wx'})
