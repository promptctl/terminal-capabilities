import {chromium} from 'playwright-core'
import {createHash} from 'node:crypto'
import {readFileSync} from 'node:fs'
import {release} from 'node:os'
import {fileURLToPath} from 'node:url'

const resolve = name => fileURLToPath(new URL(name, import.meta.url))
export const digest = url => createHash('sha256').update(readFileSync(url)).digest('hex')
const modules = resolve('node_modules/')
const version = name => JSON.parse(readFileSync(modules + name + '/package.json')).version

// [LAW:effects-at-boundaries] A new profile, no network destinations and one disposable page per run.
export async function capture(url, question, method, addon, experiment) {
  const browser = await chromium.launch({channel: 'chrome', headless: true})
  const record = {question, method, utc: new Date().toISOString(), recorder_sha256: digest(new URL(url)),
    harness_sha256: digest(new URL(import.meta.url)), lock_sha256: digest(resolve('package-lock.json')),
    system: process.platform, release: release(), arch: process.arch, node: process.version,
    chrome: browser.version(), playwright: version('playwright-core'), engine: version('@xterm/xterm')}
  try {
    const page = await browser.newPage({viewport: {width: 960, height: 600}})
    await page.route('**/*', route => route.abort())
    const errors = []
    page.on('pageerror', error => errors.push(error.name))
    await page.addStyleTag({path: modules + '@xterm/xterm/css/xterm.css'})
    await page.addScriptTag({path: modules + '@xterm/xterm/lib/xterm.js'})
    if (addon) {
      const name = '@xterm/addon-' + addon
      record.addon = {name, version: version(name)}
      await page.addScriptTag({path: modules + name + '/lib/addon-' + addon + '.js'})
    }
    await page.evaluate(() => {
      window.write = (term, bytes) => new Promise(done => term.write(bytes, done))
      window.painted = () => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))
    })
    Object.assign(record, await experiment(page), {errors})
  } finally {
    await browser.close()
    record.disconnected = !browser.isConnected()
    console.log(JSON.stringify(record, null, 2))
  }
}
