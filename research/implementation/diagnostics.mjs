// [LAW:effects-at-boundaries] Only the launcher knows where each inherited descriptor ends.
import {writeFileSync, writeSync} from 'node:fs'
import {isatty} from 'node:tty'
import {selectWriter} from 'terminal-capabilities'

const [log, layout] = process.argv.slice(2)
const handles = JSON.parse(layout)
const writers = handles.map(({fd, role, sink}) => ({role, sink, output: {isTTY: isatty(fd)}}))
const {action} = selectWriter(writers)
writeSync(1, '{"missing":["example"]}\n')
if (action.kind === 'write') writeSync(handles[action.index].fd, 'missing dependency\n')
writeFileSync(log, JSON.stringify({writers, action}))
