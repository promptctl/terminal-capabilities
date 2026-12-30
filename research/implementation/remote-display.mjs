// Independent xterm.js endpoint. Its only inputs are fixture bytes and sample requests.
import {readFileSync} from 'node:fs'
import {createRequire} from 'node:module'
import {join} from 'node:path'
import {createInterface} from 'node:readline'
import {createHash} from 'node:crypto'

const root = process.argv[2]
const {chromium} = createRequire(join(root,'package.json'))('playwright-core')
const xterm = join(root,'node_modules/@xterm/xterm')
const browser = await chromium.launch({channel:'chrome',headless:true})
const log = data => process.stdout.write(JSON.stringify(data)+'\n')
const errors = []
let page
async function reset() {
  await page?.close()
  page=await browser.newPage({viewport:{width:1120,height:630},deviceScaleFactor:1})
  page.on('pageerror', err=>errors.push(err.message))
  await page.route('**/*', route=>route.abort())
  await page.addStyleTag({path:join(xterm,'css/xterm.css')})
  await page.addScriptTag({path:join(xterm,'lib/xterm.js')})
  await page.evaluate(()=>{
    document.body.style.margin='0'
    window.events=[]
    window.term=new Terminal({cols:80,rows:24,cursorBlink:false,allowProposedApi:true,
      theme:{background:'#000000',foreground:'#ffffff'}})
    term.open(document.body)
    term.onData(bytes=>events.push(Array.from(new TextEncoder().encode(bytes))))
  })
}
async function sample() {
  await page.evaluate(()=>new Promise(requestAnimationFrame).then(()=>new Promise(requestAnimationFrame)))
  const bounds = await page.locator('.xterm-screen').boundingBox()
  if (!bounds) throw new Error('No composited widget')
  const clip = {x:Math.round(bounds.x)+2,y:Math.round(bounds.y+bounds.height/24)+4,width:4,height:4}
  const png = await page.screenshot({clip})
  const rgba = await page.evaluate(async encoded=>{
    const image=new Image()
    image.src='data:image/png;base64,'+encoded
    await image.decode()
    const canvas=document.createElement('canvas')
    canvas.width=4;canvas.height=4
    const ctx=canvas.getContext('2d')
    ctx.drawImage(image,0,0)
    return Array.from(ctx.getImageData(0,0,4,4).data)
  },png.toString('base64'))
  return {clip,rgba:Buffer.from(rgba).toString('hex'), png:png.toString('base64'),
    sha256:createHash('sha256').update(png).digest('hex')}
}
try {
  log({engine:JSON.parse(readFileSync(join(xterm,'package.json'))).version,chrome:browser.version()})
  for await (const line of createInterface({input:process.stdin})) {
    const msg=JSON.parse(line)
    if (msg.reset) await reset()
    const state=await page.evaluate(async bytes=>{
      if (bytes.length) await new Promise(done=>term.write(new Uint8Array(bytes),done))
      const buffer=term.buffer.active
      return {replies:events.splice(0).map(frame=>frame.map(b=>b.toString(16).padStart(2,'0')).join('')),
        label:buffer.getLine(0).translateToString(true),cursor:[buffer.cursorY+1,buffer.cursorX+1],grid:[term.cols,term.rows]}
    },[...Buffer.from(msg.hex ?? '', 'hex')])
    log({...state,...(msg.sample && {pixel:await sample()})})
  }
  await page?.close()
} finally { await browser.close() }
log({closed:!browser.isConnected(),errors})
