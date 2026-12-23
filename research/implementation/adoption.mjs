import {detectGeometry, snapshot, watchLayout} from 'terminal-capabilities'
import {draw, diagnostic} from './renderer.mjs'
import {facts, observe} from './widget.mjs'

const term = 'xterm-256color'
const values = facts.descriptions[term]
const output = {kind:'browser',columns:16,rows:6}
const build = {product:'xterm.js',version:'6.0.0'}
const state = {origin:'screen',buffer:'main',margins:{top:1,bottom:6},saved:'free',autoWrap:true,pendingWrap:false}
const measure = s => [...s].length + Number(s.includes('中'))
const report = {sink:'stdout',view:snapshot({output:{kind:'pipe'},role:'machine'})}
const clock = () => process.hrtime.bigint()
const since = start => Number(clock()-start)

// Local reference for this one task. Use E143's index recipe and E147's measured intensity pair.
async function local({sink, target, screen, samples}, emit) {
  if (sink === report.sink) return 'decline'
  const {label,url,symbol} = diagnostic
  const text = symbol.ascii+' '+label+' '+url
  const widget = target.build.product === 'xterm.js' && target.build.version === '6.0.0'
  const bytes = widget ? '! \x1b[1m\x1b]8;;'+url+'\x1b\\'+label+'\x1b]8;;\x1b\\\x1b[22m '+url : text
  const {top,bottom} = diagnostic.mode
  const fit = samples?.length && samples.every(s => measure(s.text) === s.cells) && measure(text) < output.columns
  if (!fit || !screen || screen.buffer !== 'main' || screen.saved !== 'free' ||
      screen.margins.top !== 1 || screen.margins.bottom !== output.rows || screen.pendingWrap ||
      screen.origin !== 'screen' || !values.sc || !values.rc || !values.cup || !values.csr || !values.ind ||
      target.formatter['margins.reset'] === 'strip') {
    await emit(1,bytes+'\r\n','append')
    return 'append'
  }
  await emit(1,values.sc+'\x1b['+top+';'+bottom+'r','enter')
  try {
    await emit(1,'\x1b['+bottom+';1H'+values.ind+bytes,'paint')
  } finally { await emit(1,'\x1b[r'+values.rc,'leave') }
  return 'partial'
}

await observe(async ({open, send, page, dispose}) => {
  const cases = {}
  for (const [caller, change] of [
    ['local','direct'],['ordinary','direct'],['host','direct'],
    ['local','filtered'],['ordinary','filtered'],['host','filtered'],
    ['host','withheld'],['host','stale']]) {
    await open()
    const row = cases[caller+'/'+change] = {caller,change,sent:{},seen:{}}
    const started = clock()
    const extra = caller !== 'ordinary'
    const filtered = change === 'filtered' || change === 'stale'
    const target = {output, build, env:{TERM:term},path:'direct',motion:'always',
      terminfo:{term,origin:'curses',status:'found',values},
      formatter:change === 'filtered' ? {'margins.reset':'strip'} : {}}
    const sink = 'stderr'
    let samples
    if (extra && change !== 'withheld') {
      row.calibration = await send('中Ω')
      samples = [{text:'中Ω',cells:row.calibration.cursor[0]}]
    }
    row.inputs = {sink,target,samples,screen:extra ? state : undefined}
    row.hostNs = since(started)
    row.seed = await send('\x1b[H\x1b[2JHISTORY\r\nHEADER\r\nA\r\nB\r\nC\r\nD\r\nFOOTER\x1b[3;1H')
    const begin = clock()
    async function emit(index,bytes,step,frame) {
      if (index !== 1) throw Error('machine destination')
      if (!row.firstNs) row.firstNs = since(begin)
      if (frame) row.action = frame.action
      row.sent[step] = bytes
      // An append uses the host's reserved append position, never the editor's current cursor.
      if (step === 'append') row.position = await send('\x1b[4;1H')
      const actual = filtered ? bytes.replaceAll('\x1b[r','') : bytes
      const result = row.seen[step] = await send(actual)
      if (step !== 'paint' && step !== 'append') return
      row.paintNs = since(begin)
      row.label = await page.evaluate(y => {
        const t = window.term
        const b = t.buffer.active
        const line = b.getLine(b.baseY+y)
        const cells = Array.from({length:t.cols},(_,i) => {
          const cell = line.getCell(i)
          const id = cell.extended.urlId
          return [cell.getChars(),!!cell.isBold(),id ? t._core._oscLinkService.getLinkData(id).uri : null]
        })
        t.select(0,b.baseY+y,15)
        const data = new DataTransfer()
        t.element.dispatchEvent(new ClipboardEvent('copy',{clipboardData:data,bubbles:true,cancelable:true}))
        const result = {cells,selection:t.getSelection(),copy:data.getData('text/plain')}
        t.clearSelection()
        return result
      },step === 'append' ? 3 : 4)
    }
    if (caller === 'local') row.action = {kind:await local(row.inputs,emit)}
    else {
      const layout = watchLayout(() => detectGeometry(output), () => extra ? {
        context:{id:'editor',font:'widget',providers:[{name:'fixture',version:'1',measure}]},samples} : {})
      try {
        await draw([report,{sink,view:snapshot(target),layout,state:row.inputs.screen}],diagnostic,emit)
      } finally { layout.close() }
    }
    row.next = await send('NEXT')
    row.disposed = await dispose()
  }
  return cases
})
