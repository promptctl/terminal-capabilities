// The same host loop runs against the installed modules in Node and guarded Chrome.
import {watchLayout, detectGeometry, snapshot} from 'terminal-capabilities'
import {draw, diagnostic} from './renderer.mjs'

const output = {kind: 'browser', columns:16, rows:6}
const layout = watchLayout(() => detectGeometry(output), () => ({
  context:{id:'widget', font:'host', providers:[{name:'fixture',version:'1',measure:s => [...s].length+Number(s.includes('中'))}]},
  samples:[{text:'中',cells:2}]}))
const state = {origin:'screen', buffer:'main', margins:{top:1,bottom:6}, saved:'free', autoWrap:true, pendingWrap:false}
const terminfo = {term:'vt', origin:'host', status:'found', values:{cup:'move', sc:'save', rc:'restore', csr:'region', el:'erase', dl1:'delete'}}
const view = snapshot({output, motion:'always', build:{product:'xterm.js',version:'6.0.0'},terminfo})
const frames = []
try {
  for (let i = 0; i < 2; i++) {
    await draw([{view, state, layout}], diagnostic, (_,bytes,step) => {
      frames.push(bytes)
      if (!i && step === 'enter') {
        output.columns = 20
        layout.refresh()
      }
    })
  }
  if (frames.length !== 5 || frames[1] !== '\x1b[r\x1b8' || frames[4] !== frames[1] ||
      !frames[3].includes('\x1b[1m\x1b]8;;https://a\x1b\\中Ω\x1b]8;;\x1b\\\x1b[22m https://a')) {
    throw Error('Resize, linked text or cleanup failed')
  }
} finally { layout.close() }
