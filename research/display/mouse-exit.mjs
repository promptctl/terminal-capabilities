import {capture} from '../foundations/chrome.mjs'

// [LAW:verifiable-goals] Compare actual clicks before and after cleanup on the same widget.
await capture(import.meta.url, 'Q17.1', 'M17.3b', null, async page => {
  const trials = []
  for (const scenario of ['tracking','encoding','inherited','omit']) {
    const start = await page.evaluate(async inherited => {
      document.body.replaceChildren()
      const t = window.t = new Terminal({cols:32,rows:8,fontFamily:'Menlo',fontSize:18})
      t.open(document.body)
      t.focus()
      window.out = []
      t.onData(bytes => out.push(bytes))
      t.onBinary(bytes => out.push(bytes))
      await document.fonts.ready
      await write(t,inherited ? '\x1b[?1003h\x1b[?1006h' : 'X')
      await painted()
      const box = document.querySelector('.xterm-screen').getBoundingClientRect()
      return {x:box.x+box.width*3.5/32,y:box.y+box.height*2.5/8}
    },scenario === 'inherited')
    await page.mouse.move(start.x,start.y)
    async function sample() {
      const state = await page.evaluate(async () => {
        const time = performance.now()
        out.length = 0
        for (const mode of [1000,1002,1003,1006,1016]) await write(t,'\x1b[?'+mode+'$p')
        return {time, reports:out.splice(0), grid:[t.cols,t.rows]}
      })
      await page.mouse.down()
      await page.mouse.up()
      return {...state,click:await page.evaluate(() => out.splice(0))}
    }
    const before = await sample()
    const sent = [], changes = []
    async function change(mode, on) {
      const bytes = '\x1b[?' + mode + (on ? 'h' : 'l')
      sent.push(bytes)
      await page.evaluate(bytes => write(t,bytes),bytes)
    }
    let active, interrupted = false
    try {
      if (scenario !== 'inherited') {
        for (const mode of scenario === 'tracking' ? [1002] : [1002,1006]) {
          changes.push(mode)
          await change(mode,true)
        }
      }
      active = await sample()
      throw Error('cancelled')
    } catch (error) {
      if (error.message !== 'cancelled') throw error
      interrupted = true
    } finally {
      if (scenario !== 'omit') for (const mode of changes.reverse()) await change(mode,false)
    }
    const next = await sample()
    await page.keyboard.type('x')
    const keyboard = await page.evaluate(() => out.splice(0))
    const disposed = await page.evaluate(() => { t.dispose(); return !document.querySelector('.xterm') })
    trials.push({scenario,start,before,active,interrupted,sent,next,keyboard,disposed})
  }
  return {trials}
})
