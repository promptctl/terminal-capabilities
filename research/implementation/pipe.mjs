import {fstatSync} from 'node:fs'
import {check} from 'terminal-capabilities'

const result = check('colour', {output: process.stdout, role: process.argv[2], env: process.env})
const text = JSON.stringify({status: 'ready'})
const sgr = {basic: '31', indexed: '38;5;196', rgb: '38;2;255;0;0'}
const {action} = result
process.stdout.write(action.kind === 'use' ? '\x1b[' + sgr[action.encoding] + 'm' + text + '\x1b[0m' : text)
process.stderr.write(JSON.stringify({fifo: fstatSync(1).isFIFO(), result}))
