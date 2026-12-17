import {fstatSync, readFileSync, writeFileSync} from 'node:fs'
import {isatty} from 'node:tty'
import {inspectEndpoint, snapshot} from 'terminal-capabilities'

const {name, replay} = JSON.parse(readFileSync(0, 'utf8'))
const actual = {isTTY: isatty(1), transport: fstatSync(1).isFIFO() ? 'pipe' : 'pty'}
const receiver = {kind: 'widget', handle: 'panel', handlers: {hyperlink: 'viewer'},
  widget: {columns: 80, rows: 21}, backend: {columns: 64, rows: 16}}
const destination = name === 'record' ? 'replay' : ['relay', 'strip'].includes(name) ? receiver : undefined
const descriptor = replay ?? actual
const start = process.hrtime.bigint()
const host = inspectEndpoint({platform: 'posix', handle: '1', direction: 'output', ...descriptor, destination})
const links = ['pipe', 'relay', 'strip'].includes(name) ? 'always' : 'auto'
const view = snapshot({...host, env: process.env, links,
  formatter: name === 'strip' ? {hyperlink: 'strip', colour: 'strip'} : {}})
const colour = view.check('colour').action
const link = view.check('hyperlink').action
const ns = Number(process.hrtime.bigint() - start)
const url = 'https://example.org/study'
let text = 'there'
const ink = {indexed: '38;5;67', basic: '34', rgb: '38;2;94;135;175'}
if (colour.kind === 'use') text = '\x1b[' + ink[colour.encoding] + 'm' + text + '\x1b[0m'
if (link.kind === 'use') text = '\x1b]8;;' + url + '\x1b\\' + text + '\x1b]8;;\x1b\\'
process.stdout.write('[' + text + '] ' + url)
writeFileSync('result.json', JSON.stringify({name, actual, descriptor, destination, links, ns, colour, link,
  registration: view.explain('hyperlink').registration, vt: view.vtOutput}))
