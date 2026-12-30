import {deflateSync} from 'node:zlib'
import {readFileSync} from 'node:fs'
import {join} from 'node:path'
import {pathToFileURL} from 'node:url'
import {connectTerminal, createViewer, measureFrame} from 'terminal-capabilities'

const root = process.env.TC_VIEWER_RESEARCH
const {capture,digest} = await import(pathToFileURL(join(root,'foundations/chrome.mjs')))
const plugin = join(root,'previews/node_modules/@xterm/addon-image/lib/addon-image.js')
const e74 = JSON.parse(readFileSync(join(root,'evidence/E74.json')))
const fixture = e74.trials.find(row => row.name === 'cell').strings[0]
const operation = 'image.iterm.single'

async function pixels(page, clip) {
  const png = await page.screenshot({clip})
  const raster = await page.evaluate(async bytes => {
    const img = await createImageBitmap(new Blob([new Uint8Array(bytes)]))
    const ctx = new OffscreenCanvas(img.width,img.height).getContext('2d')
    ctx.drawImage(img,0,0)
    return {width:img.width,height:img.height,rgba:[...ctx.getImageData(0,0,img.width,img.height).data]}
  },[...png])
  return {clip,width:raster.width,height:raster.height,pixels:deflateSync(Buffer.from(raster.rgba)).toString('base64')}
}

await capture(import.meta.url,'Q10.1','M10.7w',null,async page => {
  await page.addScriptTag({path:plugin})
  const results = []
  for (const enabled of [true,false]) {
    const scope = {target:'viewer', recipient:enabled?'enabled':'disabled', generation:1}
    const output = {kind:'browser', columns:24, rows:8}
    const terminal = connectTerminal({scope,output,build:{product:'xterm.js',version:e74.engine},
      observations:[{scope,operation,kind:'permission',value:'allow',source:'host',when:'before'}]})
    const viewer = createViewer(terminal)
    const widget = {addon:'@xterm/addon-image',version:e74.addon,bundle:digest(plugin),inline:enabled?'enabled':'disabled'}
    const plan = viewer.plan({scope,widget},[{operation,sizing:'cells',frames:[measureFrame(Buffer.from(fixture))],receiverLimit:512}],
      {row:3,column:4,rows:2,columns:4})
    if (!plan.current()) throw new Error('Widget plan expired')
    if (plan.action.kind === 'place' && !viewer.commit(plan)) throw new Error('Widget write was not committed')
    const bytes = plan.action.kind === 'place' ?
      '\x1b[' + plan.action.bounds.row + ';' + plan.action.bounds.column + 'H' + fixture :
      plan.action.kind === 'text' ? '\x1b[3;4H[preview unavailable]' : ''
    const observed = await page.evaluate(async ({enabled,bytes}) => {
      const t = new Terminal({cols:24,rows:8,fontFamily:'Menlo',fontSize:20,
        allowProposedApi:true,theme:{background:'#000000'}})
      t.open(document.body)
      window.t = t
      t.loadAddon(new ImageAddon.ImageAddon({iipSupport:enabled}))
      let downloads = 0
      t.parser.registerOscHandler(1337, data => {
        if (!data.startsWith('File=inline=0')) return false
        downloads++
        return true
      })
      await document.fonts.ready
      await write(t,'\x1b[?25l'+bytes)
      await painted()
      const screen = t.element.querySelector('.xterm-screen').getBoundingClientRect()
      const b = t.buffer.active
      return {downloads,clip:{x:screen.x,y:screen.y,width:screen.width,height:screen.height},
        text:Array.from({length:b.length},(_,i)=>b.getLine(i).translateToString(true))}
    },{enabled,bytes})
    if (plan.action.kind === 'place' && !viewer.placed(plan)) throw new Error('Widget placement was not accepted')
    const raster = await pixels(page,observed.clip)
    const cleanup = await page.evaluate(async () => {
      await write(t,'\x1b[2J\x1b[H[viewer closed]')
      await painted()
      return t.buffer.active.getLine(0).translateToString(true)
    })
    const after = await pixels(page,observed.clip)
    const cleared = enabled && viewer.cleared(plan)
    const disposed = await page.evaluate(() => { t.dispose(); return !document.querySelector('.xterm') })
    results.push({enabled,action:plan.action,wire:Buffer.from(bytes).toString('hex'),...observed,disposed,
      ...raster,cleanup,after,cleared})
    viewer.close()
    terminal.close()
  }
  const terminal = connectTerminal({output:{kind:'pipe'}, role:'machine'})
  const viewer = createViewer(terminal)
  const machine = viewer.plan({scope:{target:'machine',recipient:'pipe',generation:1}},[],{row:1,column:1,rows:2,columns:4})
  viewer.close()
  terminal.close()
  return {results,machine:machine.action,addon_sha256:digest(plugin)}
})
