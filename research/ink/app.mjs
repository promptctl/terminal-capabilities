// M23.1. A public Ink hook is the application's only input consumer.
import {createElement} from 'react'
import {render, Text, useApp, useInput} from 'ink'
import {writeFileSync} from 'node:fs'

const [mode, path] = process.argv.slice(2)
const keys = []
function Picker() {
  const {exit} = useApp()
  useInput((input, key) => {
    keys.push({input, ctrl: key.ctrl, meta: key.meta})
    if (input === 'x') exit()
  })
  return createElement(Text, null, 'Pick x')
}

const app = render(createElement(Picker), {kittyKeyboard: {mode}, patchConsole: false})
await app.waitUntilExit()
writeFileSync(path, JSON.stringify({mode, keys}), {flag: 'wx'})
