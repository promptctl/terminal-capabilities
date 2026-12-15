import assert from 'node:assert/strict'
import {chromium} from 'playwright-core'

async function load(guarded) {
  if ('process' in globalThis) throw new Error('Expected a browser without process')
  const hits = []
  const original = new Map()
  const keys = ['process', 'navigator', 'console', 'Deno', 'Bun', 'setTimeout', 'setInterval',
    'requestAnimationFrame', 'addEventListener', 'queueMicrotask', 'fetch', 'document']
  try {
    if (guarded) {
      for (const key of keys) {
        const descriptor = Object.getOwnPropertyDescriptor(globalThis, key)
        if (descriptor && !descriptor.configurable) continue
        original.set(key, descriptor)
        Object.defineProperty(globalThis, key, {configurable: true,
          get() { hits.push('read ' + key) }, set() { hits.push('write ' + key) }})
      }
      void globalThis.process
      globalThis.process = null
    }
    await import('/index.js')
    return hits
  } finally {
    for (const [key, descriptor] of original) {
      if (descriptor) Object.defineProperty(globalThis, key, descriptor)
      else delete globalThis[key]
    }
  }
}

export async function browserCheck(modules) {
  const browser = await chromium.launch({channel: 'chrome', headless: true})
  try {
    for (const guarded of [false, true]) {
      const page = await browser.newPage()
      await page.route('**/*', route => {
        const url = new URL(route.request().url())
        if (url.origin !== 'https://fixture.invalid') return route.abort()
        if (url.pathname === '/') return route.fulfill({contentType: 'text/html', body: '<!doctype html>'})
        const body = modules.get(url.pathname.slice(1))
        return body ? route.fulfill({contentType: 'text/javascript', body}) : route.abort()
      })
      await page.goto('https://fixture.invalid/')
      assert.deepEqual(await page.evaluate(load, guarded), guarded ? ['read process', 'write process'] : [])
      await page.close()
    }
    return browser.version()
  } finally {
    await browser.close()
  }
}
