// [LAW:effects-at-boundaries] Results travel outside the two streams the observer measures.
import {writeFileSync} from 'node:fs'
import {detectGeometry, inspectEndpoint} from 'terminal-capabilities'
const frames = JSON.parse(process.argv[3])
const panel = (widget, backend) => detectGeometry(inspectEndpoint({
  platform: 'posix', direction: 'output', handle: '1', transport: 'pipe',
  destination: {kind: 'widget', handle: 'panel', widget, backend}
}).output)
writeFileSync(process.argv[2], JSON.stringify({
  stdout: detectGeometry(process.stdout), stderr: detectGeometry(process.stderr),
  grids: frames.map(({widget, backend}) => panel(widget, backend)),
  withheld: panel(undefined, frames[0].backend)
}))
