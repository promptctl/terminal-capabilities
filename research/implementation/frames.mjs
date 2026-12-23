import {execFileSync, spawnSync} from 'node:child_process'
import {createSession, detectGeometry, planFrame, snapshot, watchLayout, queryBytes} from 'terminal-capabilities'
import {draw, diagnostic} from './renderer.mjs'
import {fixture} from './probe-host.mjs'
import {facts, observe} from './widget.mjs'

const initial = 'HISTORY\r\nHEADER\r\nA\r\nB\r\nC\r\nD\r\nFOOTER\x1b[3;1H'
const state = {buffer:'main', saved:'free', autoWrap:true, pendingWrap:false, origin:'screen', margins:{top:1,bottom:6}}
const report = {sink:'stdout', view:snapshot({output:{kind:'pipe'}, role:'machine'})}
const script = spawnSync(process.execPath, ['run.mjs'], {encoding:'utf8',env:{}})

async function read(page, y) {
  return page.evaluate(y => {
    const t = window.term
    const b = t.buffer.active
    const line = b.getLine(b.baseY + y)
    const cells = Array.from({length:t.cols}, (_,i) => {
      const cell = line.getCell(i)
      const id = cell.extended.urlId
      return [cell.getChars(), cell.getWidth(), !!cell.isBold(), cell.getFgColor(),
        id ? t._core._oscLinkService.getLinkData(id).uri : null]
    })
    t.select(0, b.baseY + y, b.cursorX)
    const sink = new DataTransfer()
    const event = new ClipboardEvent('copy', {clipboardData:sink,bubbles:true,cancelable:true})
    t.element.dispatchEvent(event)
    const result = {cells, selected:t.getSelection(), copied:sink.getData('text/plain')}
    t.clearSelection()
    return result
  }, y)
}

async function patch(page) {
  const rect = await page.locator('.xterm-screen').boundingBox()
  const clip = {x: Math.floor(rect.x + rect.width - 7), y: Math.floor(rect.y + 6), width:3, height:3}
  const png = await page.screenshot({clip})
  return page.evaluate(async encoded => {
    const img = new Image()
    img.src = 'data:image/png;base64,' + encoded
    await img.decode()
    const ctx = document.createElement('canvas').getContext('2d')
    ctx.drawImage(img, 0, 0)
    return [...ctx.getImageData(0,0,3,3).data]
  },png.toString('base64'))
}

await observe(async ({open,send,dispose,page}) => {
  const cases = {pipeline:{out:script.stdout,err:script.stderr,exit:script.status},
    version:execFileSync('tmux',['-V'],{encoding:'utf8'}).trim()}
  for (const name of ['plain','resize','interrupted']) {
    await open()
    const trial = cases[name] = {}
    const host = fixture(true)
    const output = {kind:'browser',columns:16,rows:6}
    const term = 'xterm-256color'
    const target = {output, motion:'always', path:'direct', build:{product:'xterm.js',version:'6.0.0'},
      terminfo:{term,status:'found',origin:'curses',values:facts.descriptions[term]}}
    const session = createSession(target,host.coordinator)
    trial.calibration = await send('中Ω')
    const sample = {text:'中Ω', cells:trial.calibration.cursor[0]}
    const layout = watchLayout(() => detectGeometry(output), () => ({
      context:{id:'editor',font:'widget',providers:[{name:'fixture',version:'1',
        measure:s => [...s].length + Number(s.includes('中'))}]},samples:[sample],
      renderer:{font:'widget',grid:{id:'editor',columns:output.columns,rows:6}}}))
    const writers = () => [report,{sink:'stderr',view:session.snapshot(),layout,state,surface:{responder:0}}]
    trial.initial = await send('\x1b[H\x1b[2J'+initial)
    const request = name === 'interrupted' ? {...diagnostic,mode:'full'} : diagnostic
    async function paint(key, resize = false) {
      const steps = trial[key] = {}
      const start = process.hrtime.bigint()
      let choice
      try {
        const result = await draw(writers(), request, async (index, bytes, step, frame) => {
          if (!choice) {
            steps.ns = Number(process.hrtime.bigint()-start)
            choice = frame
            steps.plan = {index, text:frame.text, action:frame.action, theme:frame.theme.variant,
              width:frame.width, glyph:frame.glyph.action, open:frame.marks.open, link:frame.span.link.kind,
              foreground:frame.span.foreground ?? null, columns:layout.current.geometry.columns}
          }
          if (index !== 1) throw Error('machine sink')
          steps[step] = await send(bytes)
          if (step === 'paint' || step === 'append') steps.visibleNs = Number(process.hrtime.bigint()-start)
          if (step === 'enter' && resize) {
            output.columns = await page.evaluate(() => { window.term.resize(20,6); return window.term.cols })
            layout.refresh()
            steps.changed = await send('')
          }
          if (step === 'paint') {
            steps.label = await read(page, name === 'interrupted' ? 0 : 4)
            if (name === 'interrupted') throw Error('interrupt')
          }
        })
        steps.painted = result.painted
      } catch (error) {
        if (error.message !== 'interrupt') throw error
        steps.interrupted = true
      }
      steps.current = choice.current()
    }
    await paint('first', name === 'resize')
    if (name === 'resize') {
      trial.before = await patch(page)
      await page.evaluate(() => { window.term.options.theme = {background:'#ffffff',foreground:'#000000'} })
      trial.white = await send('')
      trial.after = await patch(page)
      const query = {kind:'colour',selector:11}
      const pending = session.probe(query,{responder:0,timeoutMs:500})
      trial.query = await send(Buffer.from(queryBytes(host.writes[0])).toString())
      host.send(Buffer.from(trial.query.reply))
      host.advance(500)
      trial.applied = (await pending).applied
      await paint('fresh')
      session.attach({...target,formatter:{'margins.reset':'strip'}})
      trial.alias = planFrame([report,{...writers()[1],sink:'stdout'}],request).kind
      // Hand back the editor's rows before using the normal diagnostic position.
      trial.appendPosition = await send('\x1b[H\x1b[2J')
      await paint('missing')
    }
    trial.next = await send('NEXT')
    if (name === 'interrupted') {
      const frames = Object.fromEntries(['enter','paint','leave'].map(step => [step,trial.first[step].bytes]))
      trial.shell = JSON.parse(execFileSync('python3',['-IB','region_pane.py'],{
        input:JSON.stringify({initial,...frames}), timeout:15000}))
    }
    layout.close()
    session.close()
    host.clean()
    trial.leftover = host.received().toString('hex')
    trial.disposed = await dispose()
  }
  return cases
})
