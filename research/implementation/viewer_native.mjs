import {createServer} from 'node:net'
import {createInterface} from 'node:readline'
import {connectTerminal, createViewer, detectGeometry, measureFrame, watchLayout} from 'terminal-capabilities'

const [, , address] = process.argv
let who, scope, connection, viewer, layout, output, pending, old
const plans = new Map()
const operation = 'image.kitty.inline'
const tile = Buffer.from(Array.from({length:192}, (_, i) => [255,0,240][i%3])).toString('base64')
const id = () => who === 'A' ? 85 : 86
const graphic = (columns, rows) => '\x1b_Ga=T,C=1,t=d,f=24,i=' + id() +
  ',s=8,v=8,c=' + columns + ',r=' + rows + ';' + tile + '\x1b\\'
const wire = s => Buffer.from(s).toString('hex')
const box = moved => ({row:20-Number(!!moved),column:76,columns:4,rows:2})
const observed = JSON.parse(process.env.TC_VIEWER_TRIALS)
const facts = () => ({scope, path:'direct', output, observations:[
  {scope,operation,kind:'permission',source:'host',value:'allow',when:'before'},
]})
const grants = () => ({scope,trials:observed})

function plan(key, moved) {
  const target = box(moved)
  const item = viewer.plan(grants(), [{operation,
    frames:[measureFrame(Buffer.from(graphic(target.columns,target.rows)))],receiverLimit:4096,
  }], target)
  plans.set(key,item)
  return {action:item.action,current:item.current(),recipient:item.scope.recipient}
}

function paint(item) {
  if (!item.current() || !['place','repaint'].includes(item.action.kind) || !viewer.commit(item)) return ''
  const {row,column,columns,rows} = item.action.bounds
  return wire('\x1b[' + row + ';' + column + 'H' + graphic(columns,rows))
}

function erase(item) {
  return item.kind === 'remove' && item.current() && viewer.commit(item) ? wire('\x1b_Ga=d,d=I,i=' + id() + '\x1b\\') : ''
}

function dispatch({op,key,moved,who:recipient,columns,rows}) {
  switch (op) {
    case 'attach':
      who = recipient
      scope = {target:'viewer',recipient:who,generation:who === 'A' ? 1 : 2}
      output = {kind:'tty', columns,rows}
      if (!connection) {
        layout = watchLayout(() => detectGeometry(output))
        connection = connectTerminal(facts(),{layout})
        viewer = createViewer(connection)
      } else {
        connection.update(facts())
        layout.refresh()
      }
      return {recipient:who,grid:[connection.current().geometry.columns,connection.current().geometry.rows]}
    case 'plan': return plan(key,moved)
    case 'write': return {wire:paint(plans.get(key)),recipient:who}
    case 'placed': return {accepted:viewer.placed(plans.get(key))}
    case 'scroll':
      connection.invalidate('output')
      return {previous:plans.get('initial').current()}
    case 'resize':
      output = {...output,columns,rows}
      layout.refresh()
      return {previous:plans.get('after_scroll').current(),grid:[connection.current().geometry.columns,connection.current().geometry.rows]}
    case 'removal':
      pending = viewer.remove()
      return {action:pending.kind,current:pending.kind === 'remove' && pending.current(),recipient:pending.scope?.recipient}
    case 'erase': return {wire:erase(pending),recipient:who}
    case 'removed': return {accepted:viewer.removed(pending)}
    case 'defer':
      plan('deferred_A')
      old = {item:plans.get('deferred_A'), remove:viewer.remove()}
      return {place:old.item.current(),kind:old.item.action.kind,remove:old.remove.kind === 'remove' && old.remove.current()}
    case 'deliverOld': {
      const place = paint(old.item)
      const removal = erase(old.remove)
      return {wire:place+removal,place:old.item.current(),remove:old.remove.kind === 'remove' && old.remove.current(),
        received:viewer.placed(old.item),released:viewer.removed(old.remove),recipient:who}
    }
    case 'close':
      viewer.close()
      connection.close()
      layout.close()
      return {closed:true}
    default: throw new Error('Unknown native viewer command')
  }
}

const server = createServer(peer => {
  const request = createInterface({input:peer})
  request.once('line', line => {
    try {
      const command = JSON.parse(line)
      peer.end(JSON.stringify(dispatch(command)) + '\n')
      if (command.op === 'close') server.close()
    } catch (error) {
      peer.end(JSON.stringify({error:error.message}) + '\n')
    }
  })
})
server.listen(address)
