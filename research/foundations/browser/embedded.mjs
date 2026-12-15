import {chromium, _electron as electron} from 'playwright-core'
import {spawn} from 'node:child_process'
import {once} from 'node:events'
import {randomUUID} from 'node:crypto'
import {existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync} from 'node:fs'
import {createServer} from 'node:net'
import {fileURLToPath} from 'node:url'
import {setTimeout as delay} from 'node:timers/promises'
import {digest} from '../chrome.mjs'

const guest = fileURLToPath(new URL('guest.py', import.meta.url))
const hosts = process.argv.slice(2)
const child = [process.env.PYTHON, '-I', guest]
const output = {question: 'Q13.1', method: 'M13.5c', utc: new Date().toISOString(),
  recorder_sha256: digest(new URL(import.meta.url)), guest_sha256: digest(guest),
  system: process.platform, arch: process.arch, node: process.version, hosts: {}}

async function until(check, description, budget = 12000) {
  const end = Date.now() + budget
  while (Date.now() < end) {
    if (await check()) return
    await delay(60)
  }
  throw new Error(description)
}

async function observe(page, root, result, resize) {
  const screen = page.locator('.xterm-screen:visible').first()
  const path = root + '/guest.json'
  const read = () => JSON.parse(readFileSync(path))
  try {
    await until(async () => existsSync(path) && await screen.isVisible(), 'missing guest or widget')
    writeFileSync(root + '/query', '')
    await until(() => 'reply' in read(), 'guest did not observe input')
    async function sample() {
      const box = await screen.boundingBox()
      const marker = await page.locator('.xterm-rows').evaluateAll(nodes =>
        nodes.some(node => node.textContent.includes('HOST-CONTROL')))
      return {widget: [box.width, box.height], child: read().sizes.at(-1)[1], marker}
    }
    result.before = await sample()
    await resize()
    // Allow the product to deliver its own resize rather than resizing the child ourselves.
    await delay(1300)
    result.after = await sample()
  } finally {
    writeFileSync(root + '/end', '')
    if (existsSync(path)) {
      await until(() => read().restored, 'missing child cleanup', 3000)
      result.guest = read()
    }
  }
}

async function jupyter(root, env, result) {
  const socket = createServer()
  socket.listen(0, '127.0.0.1')
  await once(socket, 'listening')
  const origin = 'http://127.0.0.1:' + socket.address().port
  const port = socket.address().port
  socket.close()
  const token = randomUUID()
  const config = root + '/lab.py'
  writeFileSync(config, 'c.ServerApp.terminado_settings = {"shell_command": ' +
    JSON.stringify([...child, root]) + '}\n')
  const lab = spawn(process.env.LAB, ['--config=' + config, '--no-browser', '--ServerApp.ip=127.0.0.1',
    '--ServerApp.port=' + port, '--ServerApp.port_retries=0', '--ServerApp.root_dir=' + root],
    {cwd: root, env: {...env, JUPYTER_TOKEN: token}, stdio: 'ignore'})
  const stopped = once(lab, 'exit')
  const browser = await chromium.launch({channel: 'chrome'})
  result.chrome = browser.version()
  try {
    await until(() => fetch(origin + '/api/status', {headers: {Authorization: 'token ' + token}})
      .then(res => res.ok, () => false), 'server launch', 18000)
    const page = await browser.newPage({viewport: {width: 1080, height: 700}})
    await page.route('**/*', route => route.request().url().startsWith(origin + '/') ?
      route.continue() : route.abort())
    await page.goto(origin + '/lab?token=' + token, {waitUntil: 'domcontentloaded'})
    await page.getByText('Terminal', {exact: true}).first().click({timeout: 12000})
    await observe(page, root, result, () => page.setViewportSize({width: 860, height: 570}))
  } finally {
    await browser.close()
    lab.kill('SIGTERM')
    result.shutdown = await stopped
  }
}

async function code(root, env, result) {
  const app = '/Applications/Visual Studio Code.app/Contents/'
  result.version = JSON.parse(readFileSync(app + 'Resources/app/package.json')).version
  const user = root + '/profile/User'
  mkdirSync(user, {recursive: true})
  writeFileSync(user + '/settings.json', JSON.stringify({
    'workbench.startupEditor': 'none', 'workbench.welcomePage.walkthroughs.openOnInstall': false,
    'terminal.integrated.shellIntegration.enabled': false, 'terminal.integrated.gpuAcceleration': 'off',
    'terminal.integrated.profiles.osx': {Study: {path: child[0], args: [...child.slice(1), root]}},
    'terminal.integrated.defaultProfile.osx': 'Study',
    'update.mode': 'none', 'telemetry.telemetryLevel': 'off'
  }))
  const instance = await electron.launch({executablePath: app + 'MacOS/Code', env,
    args: ['--user-data-dir=' + root + '/profile', '--extensions-dir=' + root + '/extensions',
      '--disable-extensions', '--skip-welcome', '--skip-release-notes', '--new-window'], timeout: 18000})
  try {
    const page = await instance.firstWindow({timeout: 12000})
    await page.waitForSelector('.monaco-workbench', {timeout: 12000})
    await page.keyboard.press('Control+Backquote')
    await observe(page, root, result, () => instance.evaluate(({BrowserWindow}) => {
      const win = BrowserWindow.getAllWindows().find(w => w.isVisible())
      const [width, height] = win.getSize()
      win.setSize(width > 980 ? 870 : 1120, height)
    }))
  } finally {
    await instance.close()
    result.shutdown = true
  }
}

for (const name of hosts) {
  const result = output.hosts[name] = {}
  const root = mkdtempSync('/tmp/terminal-host-')
  const env = {PATH: '/opt/homebrew/bin:/usr/bin:/bin', HOME: root, TMPDIR: root,
    SHELL: '/bin/zsh', ZDOTDIR: root, LANG: 'en_US.UTF-8'}
  try {
    if (name === 'jupyter') result.version = process.env.LAB_VERSION
    await ({jupyter, code})[name](root, env, result)
  } catch (error) {
    result.failure = error.name
    console.error(name, error.name, error.message.split('\n')[0].split('http')[0].slice(0, 120))
    process.exitCode = 1
  } finally {
    rmSync(root, {recursive: true, force: true})
    result.removed = !existsSync(root)
  }
}
console.log(JSON.stringify(output, null, 2))
