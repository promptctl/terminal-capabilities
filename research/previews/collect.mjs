import {deflateSync} from 'node:zlib'
import {fileURLToPath} from 'node:url'
import {capture, digest} from '../foundations/chrome.mjs'

const sixel = process.argv[2] === 'sixel'
if (!sixel && process.argv[2] !== 'inline') throw Error('Choose sixel or inline')
const osc = body => '\x1b]1337;' + body + '\x07'
const dcs = '\x1bPq"1;1;36;24#1;2;100;0;100#2;2;0;100;100' +
  Array(4).fill('#1!18~#2!18~').join('-') + '\x1b\\'

function cases(png) {
  if (sixel) return ['enabled', 'disabled', 'filter', 'fixed'].map(name => ({name, strings: [dcs]}))
  function make(name, {cell = true, multipart = false, limit, join = false, file = false} = {}) {
    const args = 'inline=' + (file ? 0 : 1) + ';size=' + Buffer.from(png, 'base64').length +
      ';preserveAspectRatio=0;' + (cell ? 'width=4;height=2' : 'width=36px;height=24px')
    const strings = multipart ? [osc('MultipartFile=' + args),
      ...png.match(/.{1,64}/g).map(s => osc('FilePart=' + s)), osc('FileEnd')] :
      [osc('File=' + args + ':' + png)]
    return {name, limit, join, strings}
  }
  return [make('cell'), make('pixel', {cell: false}), make('oversize', {limit: 128}),
    make('native-parts', {multipart: true, limit: 128}),
    make('joined', {multipart: true, limit: 128, join: true}), make('download', {file: true})]
}

// [LAW:effects-at-boundaries] The synthetic file handler counts requests. No file is created.
function relay({strings, name, limit, join}) {
  const accepted = strings.filter(s => name !== 'filter' && (!limit || s.length <= limit))
  const downloads = accepted.filter(s => s.startsWith('\x1b]1337;File=inline=0')).length
  let delivered = downloads ? [] : accepted
  if (join) {
    if (!accepted[0].startsWith(osc('MultipartFile=').slice(0,-1)) || accepted.at(-1) !== osc('FileEnd')) {
      throw Error('Incomplete multipart request')
    }
    delivered = [osc('File=' + accepted[0].split('MultipartFile=')[1].slice(0,-1) + ':' +
      accepted.slice(1,-1).map(s => s.split('FilePart=')[1].slice(0,-1)).join(''))]
  }
  return {accepted: accepted.length, downloads, delivered}
}

const local = name => new URL(name, import.meta.url)
await capture(import.meta.url, 'Q10.1', sixel ? 'M10.2' : 'M10.4', null, async page => {
  const script = local('node_modules/@xterm/addon-image/lib/addon-image.js')
  await page.addScriptTag({path: fileURLToPath(script)})
  const png = await page.evaluate(() => {
    const canvas = document.createElement('canvas')
    canvas.width = 36
    canvas.height = 24
    const ctx = canvas.getContext('2d')
    ctx.fillStyle = '#ff00ff'
    ctx.fillRect(0,0,18,24)
    ctx.fillStyle = '#00ffff'
    ctx.fillRect(18,0,18,24)
    return canvas.toDataURL().split(',')[1]
  })
  const trials = []
  for (const item of cases(png)) {
    const route = relay(item)
    const setup = await page.evaluate(async name => {
      document.body.replaceChildren()
      const term = window.t = new Terminal({cols: 24, rows: 8, fontFamily: 'Menlo',
        fontSize: 20, allowProposedApi: true, theme: {background: '#000000'}})
      const options = {sixelSupport: name !== 'disabled', sixelScrolling: name !== 'fixed', iipSupport: true}
      term.open(document.body)
      term.loadAddon(new ImageAddon.ImageAddon(options))
      const replies = []
      term.onData(d => replies.push(d))
      await document.fonts.ready
      await write(t, '\x1b[?25l\x1b[2;1H[text]\x1b[8;4H\x1b[c')
      await painted()
      return {options, replies}
    }, item.name)

    const rows = []
    for (const [stage, data] of [['baseline',''], ['place', route.delivered.join('')],
      ['refresh',''], ['scroll','\x1b[8;1H\r\n'], ['resize',''], ['erase','\x1b[2J\x1b[H[text] AFTER']]) {
      const state = await page.evaluate(async ({stage, data}) => {
        const start = performance.now()
        if (stage === 'resize') t.resize(28,10)
        if (stage === 'refresh') t.refresh(0,t.rows-1)
        if (data) await write(t, data)
        await painted()
        const screen = t.element.querySelector('.xterm-screen').getBoundingClientRect()
        const b = t.buffer.active
        return {ms: performance.now()-start, grid: [t.cols,t.rows], base: b.baseY,
          cursor: [b.cursorX,b.cursorY], text: Array.from({length:b.length}, (_,i) => b.getLine(i).translateToString(true)),
          clip: {x:screen.x,y:screen.y,width:screen.width,height:screen.height}}
      }, {stage, data})
      const image = await page.screenshot({clip:state.clip})
      const raster = await page.evaluate(async bytes => {
        const img = await createImageBitmap(new Blob([new Uint8Array(bytes)]))
        const ctx = new OffscreenCanvas(img.width,img.height).getContext('2d')
        ctx.drawImage(img,0,0)
        return {width:img.width, height:img.height, rgba:[...ctx.getImageData(0,0,img.width,img.height).data]}
      }, [...image])
      rows.push({stage, data, ...state, width:raster.width, height:raster.height,
        pixels:deflateSync(Buffer.from(raster.rgba)).toString('base64')})
    }
    const disposed = await page.evaluate(() => {
      t.dispose()
      return !document.querySelector('.xterm')
    })
    trials.push({...item, ...route, ...setup, rows, disposed})
  }
  return {addon:'0.9.0', addon_sha256:digest(script), preview_lock:digest(local('package-lock.json')), trials}
})
