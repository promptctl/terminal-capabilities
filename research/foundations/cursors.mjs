import {deflateSync} from 'node:zlib'
import {capture} from './chrome.mjs'

await capture(import.meta.url, 'Q14.1', 'M14.5', null, async page => {
  const cases = []
  for (const adapter of [false, true]) {
    await page.evaluate(async adapter => {
      document.body.innerHTML = '<button>Outside</button><main></main><style id="pointer"></style>'
      const t = window.t = new Terminal({cols: 24, rows: 4, cursorBlink: false, fontFamily: 'Menlo',
        fontSize: 20, theme: {background: '#000000', foreground: '#ffffff', cursor: '#ffffff'}})
      t.open(document.querySelector('main'))
      if (adapter) {
        const stack = []
        t.parser.registerOscHandler(22, payload => {
          if (payload === '<') stack.pop()
          else if (payload.startsWith('>')) stack.push(payload.slice(1))
          else if (payload) stack.splice(-1, 1, payload)
          else stack.length = 0
          document.querySelector('#pointer').textContent =
            'main * {cursor: ' + (stack.at(-1) ?? 'text') + ' !important}'
          return true
        })
      }
      await write(t, '    X\x1b[H')
      t.focus()
      await document.fonts.ready
      await painted()
    }, adapter)
    const rows = []
    const parent = '\x1b[2 q\x1b]12;#ff3030\x07\x1b]22;crosshair\x07'
    async function step(stage, request, focus = true) {
      const state = await page.evaluate(async ({request, focus}) => {
        const start = performance.now()
        if (focus) t.focus()
        else document.querySelector('button').focus()
        if (request) await write(t, request)
        await painted()
        const r = t.element.querySelector('.xterm-screen').getBoundingClientRect()
        const w = r.width/24, h = r.height/4
        return {focused: document.activeElement === t.textarea,
          style: getComputedStyle(document.elementFromPoint(r.x+w, r.y+h/2)).cursor,
          marker: t.buffer.active.getLine(0).translateToString(true),
          ms: performance.now()-start, clip: {x: r.x, y: r.y, width: 3*w, height: h}}
      }, {request, focus})
      const png = await page.screenshot({clip: state.clip})
      const raster = await page.evaluate(async bytes => {
        const img = await createImageBitmap(new Blob([new Uint8Array(bytes)]))
        const ctx = new OffscreenCanvas(img.width, img.height).getContext('2d')
        ctx.drawImage(img, 0, 0)
        return {width: img.width, height: img.height, data: [...ctx.getImageData(0,0,img.width,img.height).data]}
      }, [...png])
      rows.push({stage, request, ...state, width: raster.width, height: raster.height,
        pixels: deflateSync(Buffer.from(raster.data)).toString('base64')})
    }
    await step('parent', parent)
    await step('shape', '\x1b[6 q')
    await step('colour', '\x1b]12;#3060ff\x07')
    await step('pointer', '\x1b]22;>wait\x07')
    try {
      await step('nested', '\x1b[4 q\x1b]22;>pointer\x07')
      await step('blur', '', false)
      await step('focus', '')
      throw new Error('interrupt')
    } catch (e) {
      if (e.message !== 'interrupt') throw e
    } finally {
      await step('inner-cleanup', '\x1b]22;<\x07\x1b[6 q')
      await step('outer-cleanup', '\x1b]22;<\x07\x1b[2 q')
    }
    await step('reset', '\x1b]112\x07\x1b]22;\x07')
    await step('restore', parent)
    const disposed = await page.evaluate(() => { t.dispose(); return !document.querySelector('.xterm') })
    cases.push({adapter, rows, disposed})
  }
  return {cases}
})
