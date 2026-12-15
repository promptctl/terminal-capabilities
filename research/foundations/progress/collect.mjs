import {capture} from '../chrome.mjs'

await capture(import.meta.url, 'Q12.1', 'M12.1', 'progress', async page => {
  const frames = ['4;1;30', '4;1;30', '4;2;30', '4;0;0']
  const results = []
  for (const policy of ['progress', 'notification', 'none', 'filtered']) {
    await page.evaluate(policy => {
      document.body.innerHTML = '<progress max="100" hidden></progress><output></output>' +
        '<aside></aside><button>Dismiss</button><main></main>'
      const bar = document.querySelector('progress')
      const notices = document.querySelector('aside')
      document.querySelector('button').onclick = () => notices.replaceChildren()
      const term = window.term = new Terminal({cols: 40, rows: 4})
      term.open(document.querySelector('main'))
      window.events = []
      window.replies = []
      term.onData(data => replies.push(data))
      if (policy === 'progress' || policy === 'filtered') {
        const addon = new ProgressAddon.ProgressAddon()
        term.loadAddon(addon)
        addon.onChange(({state, value}) => {
          events.push([state, value])
          bar.hidden = state === 0
          bar.value = value
          document.querySelector('output').textContent = ['', 'running', 'error'][state]
        })
      } else if (policy === 'notification') {
        term.parser.registerOscHandler(9, text => {
          events.push(text)
          const alert = document.createElement('div')
          alert.setAttribute('role', 'alert')
          alert.textContent = text
          notices.append(alert)
          return true
        })
      }
    }, policy)
    const steps = []
    for (const payload of frames) {
      const trace = await page.evaluate(async ({policy, payload}) => {
        const start = performance.now()
        await write(term, (policy === 'filtered' ? '' : '\x1b]9;' + payload + '\x07') + 'X')
        await painted()
        return {events: events.splice(0), elapsed_ms: performance.now() - start,
          marker: term.buffer.active.getLine(0).translateToString(true), replies: replies.splice(0)}
      }, {policy, payload})
      const bar = page.locator('progress:visible')
      steps.push({payload, ...trace,
        progress: await bar.count() ? await bar.evaluate(node => node.value) : null,
        caption: await page.locator('output').innerText(),
        alerts: await page.locator('[role=alert]:visible').allInnerTexts()})
    }
    await page.getByRole('button').click()
    const dismissed = await page.locator('[role=alert]').count()
    const disposed = await page.evaluate(() => {
      term.dispose()
      return document.querySelector('.xterm') === null
    })
    results.push({policy, steps, dismissed, disposed})
  }
  return {results}
})
