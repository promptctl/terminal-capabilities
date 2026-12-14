// M20.1 adapter. Keep the unmodified npm CLI cases separate from these writer controls.
import {createRequire} from 'node:module'
import {dirname} from 'node:path'

const [cli, writer, message] = process.argv.splice(2, 3)
const require = createRequire(cli)
const Display = require('../lib/utils/display.js')
const Config = require('@npmcli/config')
const {log} = require('proc-log')
const config = new Config({
  ...require('@npmcli/config/lib/definitions'),
  npmPath: dirname(dirname(cli)),
})
const display = new Display(process)
try {
  await config.load()
  const enabled = config.flat.logColor
  await display.load({
    command: 'ls', stdoutColor: config.flat.color, stderrColor: enabled,
    json: config.get('json'), heading: config.get('heading'), progress: config.flat.progress,
    loglevel: config.get('loglevel'), unicode: config.get('unicode'), timing: config.get('timing'),
  })
  const write = {
    direct: text => process.stderr.write(text + '\n'),
    'log.error': text => log.error('', text),
  }
  write[writer](message)
  // [LAW:no-silent-failure] JSON.stringify would collapse a non-finite Chalk level into null.
  const level = display.chalk.stderr.level
  process.stdout.write(JSON.stringify({
    writer, message, enabled, level: Number.isNaN(level) ? 'NaN' : level,
    tty: [process.stdout, process.stderr].map(stream => Boolean(stream.isTTY)),
  }))
} finally {
  display.off()
}
