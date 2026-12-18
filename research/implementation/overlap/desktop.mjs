import {spawn, execFileSync} from 'node:child_process'
import {once} from 'node:events'
import {existsSync, mkdirSync, mkdtempSync, readFileSync, realpathSync, renameSync, rmSync, writeFileSync} from 'node:fs'
import {fileURLToPath} from 'node:url'
import {setTimeout as delay} from 'node:timers/promises'
import {chromium} from 'playwright-core'
import {digest} from '../../foundations/chrome.mjs'

import {sweep, sweepHash} from './sweep.mjs'

const app = '/Applications/Visual Studio Code.app/Contents'
const local = name => fileURLToPath(new URL(name, import.meta.url))
const order = process.argv[2]
if (!['AB', 'BA'].includes(order)) throw Error('Specify AB or BA')
const root = realpathSync(mkdtempSync('/tmp/tc-overlap-'))
const profile = root + '/data'
const extension = root + '/fixture'
const write = (name, data = '') => writeFileSync(root + '/' + name, data)
const host = () => JSON.parse(readFileSync(root+'/state'))
const product = JSON.parse(readFileSync(app + '/Resources/app/product.json'))
const result = {
  question: 'Q31.1', method: 'M31.2d', order, utc: new Date().toISOString(), node: process.version,
  os: execFileSync('sw_vers', ['-buildVersion'], {encoding:'utf8'}).trim(), arch: process.arch,
  build: product.commit, sweepHash, playwright: JSON.parse(readFileSync(local('../../../node_modules/playwright-core/package.json'))).version,
  collector: digest(local('desktop.mjs')), extension: digest(local('extension.cjs')), widgets: [], actions: []
}
const start = performance.now()
const step = name => { result.stage = name }
async function until(name, check, timeout = 12000) {
  step(name)
  const end = performance.now() + timeout
  while (performance.now() < end) {
    const value = await check()
    if (value) return value
    await delay(60)
  }
  result.timeout = name
  throw new Error(name)
}

async function observe(page) {
  await until('extension ready', () => existsSync(root+'/state'), 90000)
  let id = 0, epoch = 0
  async function command(kind, fields = {}) {
    write('command.tmp', JSON.stringify({kind, ...fields, id: ++id}))
    renameSync(root+'/command.tmp', root+'/command')
    await until(kind, () => host().ack === id, 30000)
    if (host().failure) throw Error('command')
  }
  await sweep(page, {
    editor: true, events: () => host().events, grid: () => host().grid,
    async open() {
      ++epoch
      await command('open')
      await until('widget open', () => host().opened === epoch && host().grid)
    },
    async install(name, registration) {
      await command('install', {name, registration})
      // [LAW:no-ambient-temporal-coupling] This is the sampled delay, with no workbench-ready claim.
      await delay(130)
    },
    async arm() {
      await command('arm')
      await delay(100)
      if (!host().armed || !host().active) throw Error('inactive')
    },
    async close() {
      await command('close')
      await until('disposed', () => host().closed === epoch)
      await delay(500)
    }
  }, order, result)
  result.stage = 'complete'
}

async function collect() {
  mkdirSync(profile + '/User', {recursive:true})
  mkdirSync(extension)
  mkdirSync(root + '/extensions')
  write('data/User/settings.json', JSON.stringify({
    'workbench.startupEditor':'none', 'terminal.integrated.shellIntegration.enabled':false,
    'terminal.integrated.gpuAcceleration':'off', 'terminal.integrated.enablePersistentSessions':false,
    'terminal.integrated.defaultLocation':'panel', 'workbench.colorTheme':'Default Dark Modern',
    'update.mode':'none', 'telemetry.telemetryLevel':'off', 'extensions.autoUpdate':false,
    'terminal.integrated.showOnStartup':'never', 'terminal.integrated.initialHint':false
  }))
  write('fixture/package.json', JSON.stringify({name:'terminal-pair', publisher:'local', version:'0.0.1',
    engines:{vscode:'^1.100.0'}, activationEvents:['onStartupFinished'], main:'./extension.cjs'}))
  write('fixture/extension.cjs', readFileSync(local('extension.cjs')))
  write('fixture/settings.json', JSON.stringify({root}))
  write('anchor.txt', 'Reference')
  write('probe.txt', 'Destination')
  const proc = spawn(app + '/MacOS/Code', [
    '--new-window', '--skip-welcome', '--skip-release-notes', '--disable-workspace-trust',
    '--user-data-dir=' + profile, '--extensions-dir=' + root + '/extensions',
    '--extensionDevelopmentPath=' + extension, '--remote-debugging-port=0'
  ], {cwd:root, env:{...process.env, HOME:root, CFFIXED_USER_HOME:root}, stdio:['ignore','ignore','pipe']})
  const exit = once(proc, 'exit')
  let endpoint, browser
  proc.stderr.on('data', bytes => {
    endpoint ??= bytes.toString().match(/DevTools listening on (ws:\/\/127\.0\.0\.1:\d+\/devtools\/browser\/[\w-]+)/)?.[1]
  })
  try {
    await until('dedicated endpoint', () => endpoint, 15000)
    browser = await chromium.connectOverCDP(endpoint, {timeout: 8000})
    result.chromium = browser.version()
    const page = await until('workbench', async () => {
      for (const candidate of browser.contexts().flatMap(context => context.pages())) {
        if (await candidate.locator('.monaco-workbench').isVisible()) return candidate
      }
    }, 20000)
    await observe(page)
  } finally {
    if (existsSync(root+'/state')) result.editor = host()
    if (browser?.isConnected()) {
      const control = await browser.newBrowserCDPSession()
      await control.send('Browser.close').catch(error => { result.browserClose = error.name })
      await browser.close()
    }
    if (!await Promise.race([exit, delay(3000, null, {ref:false})])) proc.kill('SIGTERM')
    if (!await Promise.race([exit, delay(4000, null, {ref:false})])) proc.kill('SIGKILL')
    result.exit = await exit
  }
}
try {
  await collect()
} catch (err) {
  result.failure = err.name
  if (!result.timeout) result.operation = err.message.split(':')[0].slice(0, 64)
  if (['inactive','geometry','bounds','command'].includes(err.message)) result.reason = err.message
  process.exitCode = 1
} finally {
  rmSync(root, {recursive:true, force:true})
  result.removed = !existsSync(root)
  result.elapsed_ms = Math.round(performance.now() - start)
  console.log(JSON.stringify(result, null, 2))
}
