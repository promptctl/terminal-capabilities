import {capture} from '../chrome.mjs'

await capture(import.meta.url, 'Q12.1', 'M12.2', 'progress', async page => {
  const steps = [['start', ''], ['running', '1;30'], ['repeat', '1;30'], ['pause', '4;30'],
    ['error', '2;30'], ['unknown', '3;0'], ['complete', '1;100'], ['clear', '0;0'],
    ['restart', '1;12'], ['cancel', '0;0'], ['clear-again', '0;0']]
  const paths = {}
  for (const policy of ['bar', 'alert', 'both', 'none', 'filtered']) {
    await page.evaluate(policy => {
      document.body.innerHTML = '<progress hidden max="100"></progress><output></output><aside></aside><main></main>'
      const t = window.t = new Terminal({cols: 40, rows: 5})
      t.open(document.querySelector('main'))
      if (!['alert', 'none'].includes(policy)) {
        const addon = new ProgressAddon.ProgressAddon()
        t.loadAddon(addon)
        addon.onChange(({state, value}) => {
          const bar = document.querySelector('progress')
          bar.hidden = state === 0
          if (state === 3) bar.removeAttribute('value')
          else bar.value = value
          document.querySelector('output').textContent = ['', 'running', 'error', 'unknown', 'paused'][state]
        })
      }
      if (policy === 'alert' || policy === 'both') {
        t.parser.registerOscHandler(9, data => {
          const notice = document.createElement('div')
          notice.setAttribute('role', 'alert')
          notice.textContent = data
          document.querySelector('aside').append(notice)
          return true
        })
      }
    }, policy)
    const rows = []
    for (const [stage, value] of steps) {
      const raw = value ? '\x1b]9;4;' + value + '\x07' : ''
      const delivered = (policy === 'filtered' ? '' : raw) + 'X'
      const sample = await page.evaluate(async delivered => {
        const begin = performance.now()
        await write(t, delivered)
        await painted()
        return {ms: performance.now() - begin, marker: t.buffer.active.getLine(0).translateToString(true)}
      }, delivered)
      const progress = page.locator('progress:visible')
      rows.push({stage, raw, delivered, ...sample, caption: await page.locator('output').innerText(),
        value: await progress.count() ?
          await progress.evaluate(n => n.hasAttribute('value') ? n.value : 'indeterminate') : null,
        alerts: await page.locator('[role=alert]:visible').allTextContents()})
    }
    const disposed = await page.evaluate(() => {
      t.dispose()
      document.querySelector('aside').replaceChildren()
      return !document.querySelector('.xterm,[role=alert]')
    })
    paths[policy] = {rows, disposed}
  }
  return {paths}
})
