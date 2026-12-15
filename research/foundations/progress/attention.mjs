import {capture} from '../chrome.mjs'

// [LAW:effects-at-boundaries] In-page handlers only. The host never invokes an OS attention service.
await capture(import.meta.url, 'Q12.2', 'M12.3', null, async page => {
  const trials = []
  for (const [route, count] of [['complete', 1], ['no-return', 1], ['no-close', 1], ['broadcast', 2]]) {
    await page.evaluate(({route, count}) => {
      document.body.replaceChildren()
      window.hosts = []
      for (let i = 0; i < count; i++) {
        const root = document.createElement('section')
        root.innerHTML = '<main></main><output>0</output><aside></aside>'
        document.body.append(root)
        const t = new Terminal({cols: 40, rows: 4})
        t.open(root.querySelector('main'))
        const host = {t, generated: [], delivered: []}
        hosts.push(host)
        t.onBell(() => { root.querySelector('output').textContent = String(+root.querySelector('output').textContent + 1) })
        for (const selector of [9, 99, 777]) {
          t.parser.registerOscHandler(selector, data => {
            const box = root.querySelector('aside')
            const identified = selector === 99
            const id = identified ? data.match(/^i=([\w-]+)/)[1] : String(selector)
            const old = box.querySelector('[data-id="' + id + '"]')
            if (identified && data.includes(':p=close;')) {
              if (route !== 'no-close') old?.remove()
              return true
            }
            const item = document.createElement('button')
            item.dataset.id = id
            item.textContent = data.split(';').at(-1)
            if (identified && data.includes(':a=report;')) {
              item.onclick = () => {
                const answer = '\x1b]99;i=' + id + ';\x1b\\'
                host.generated.push(answer)
                if (route !== 'no-return') host.delivered.push(answer)
              }
            }
            if (identified && old) old.replaceWith(item)
            else box.append(item)
            return true
          })
        }
      }
    }, {route, count})
    const sequence = [['ordinary', ''], ['attention', '\x07'], ['basic', '\x1b]9;ONE\x07'],
      ['other', '\x1b]777;notify;TEST;TWO\x07'], ['open', '\x1b]99;i=sample:a=report;THREE\x1b\\'],
      ['update', '\x1b]99;i=sample:a=report;FOUR\x1b\\'], ['activate', ''],
      ['close', '\x1b]99;i=sample:p=close;\x1b\\']]
    const log = []
    for (const [stage, bytes] of sequence) {
      if (stage === 'activate') await page.locator('[data-id=sample]').first().click()
      const observed = await page.evaluate(async bytes => {
        const start = performance.now()
        for (const {t} of hosts) await write(t, bytes + 'X')
        await painted()
        return {ms: performance.now() - start, states: hosts.map(({t, generated, delivered}) => ({
          marker: t.buffer.active.getLine(0).translateToString(true), generated, delivered}))}
      }, bytes)
      for (const [i, state] of observed.states.entries()) {
        const section = page.locator('section').nth(i)
        state.notices = await section.locator('button:visible').allTextContents()
        state.bells = await section.locator('output').innerText()
      }
      log.push({stage, bytes, ...observed})
    }
    const cleanup = await page.evaluate(() => {
      hosts.forEach(h => h.t.dispose())
      const disposed = !document.querySelector('.xterm')
      document.body.replaceChildren()
      return disposed && !document.querySelector('button')
    })
    trials.push({route, log, cleanup})
  }
  return {trials}
})
