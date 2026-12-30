import assert from 'node:assert/strict'
import test from 'node:test'
import {connectTerminal, createViewer, measureFrame} from 'terminal-capabilities'

const scope = {target:'viewer',recipient:'A',generation:1}
const operation = 'image.kitty.inline'
const place = 'image.kitty.place'
const deletion = 'image.kitty.delete'
const observation = (operation,result='observed')=>({operation,observer:'pixels',result})
const observed = {scope,trials:[observation(operation),observation(place),observation(deletion)]}
const target = {row:22,column:78,rows:2,columns:4}
const frames = [measureFrame(Buffer.from('\x1b_Ga=T;AAAA\x1b\\'))]
const frame = {operation,frames,receiverLimit:512}
const destination = (scope,columns=80,rows=24)=>({scope,output:{kind:'tty',columns,rows},
  observations:[{scope,operation,source:'host',kind:'permission',when:'before',value:'allow'}]})

test('a resize expires unwritten plans and still accepts an in-flight receipt',()=>{
  const connection = connectTerminal(destination(scope))
  const viewer = createViewer(connection)
  const old = viewer.plan(observed,[frame],target)
  assert.equal(viewer.commit({...old}),false)
  assert.equal(viewer.commit(old),true)
  connection.update(destination(scope,64,20))
  assert.equal(old.current(),false)
  assert.equal(viewer.placed(old),true)
  assert.equal(viewer.placed(old),false)
  const next = viewer.plan(observed,[frame],target)
  assert.deepEqual(next.action,{kind:'repaint',index:0,bounds:{row:19,column:61,rows:2,columns:4}})
  connection.invalidate('output')
  assert.equal(viewer.commit(next),false)
  const remove = viewer.remove()
  assert.equal(viewer.commit(remove),true)
  assert.equal(viewer.removed(remove),true)
  assert.equal(viewer.remove().kind,'skip')
  viewer.close()
  connection.close()
})

test('new deletion evidence and equal-size replacement each retire pending cleanup',()=>{
  const connection = connectTerminal(destination(scope))
  const viewer = createViewer(connection)
  const original = viewer.plan(observed,[frame],target)
  assert.equal(viewer.commit(original),true)
  assert.equal(viewer.placed(original),true)
  const cleanup = viewer.remove()
  const conflict = {...observed,trials:[...observed.trials,observation(deletion,'missing')]}
  viewer.plan(conflict,[frame],target)
  assert.equal(cleanup.current(),false)
  assert.equal(viewer.remove().kind,'skip')
  const held = viewer.plan(observed,[frame],target)
  const again = viewer.remove()
  assert.equal(again.current(),true)
  const successor = {...scope,recipient:'B',generation:2}
  connection.update(destination(successor))
  assert.equal(held.current(),false)
  assert.equal(viewer.commit(again),false)
  assert.equal(viewer.remove().reasons[0].rule,'viewer.retired-placement')
  assert.equal(viewer.plan({...observed,scope:successor},[frame],target).action.kind,'place')
  viewer.close()
  connection.close()
})

test('the viewer positions a relayed tile on its attributed display grid',()=>{
  const facts = destination(scope,64,20)
  const path = {end:'display',hops:[{kind:'layer',handles:{[operation]:'wrapped',text:'native'},
    forward:{kind:'tmux',limit:512,setting:'on',visible:true}}]}
  const connection = connectTerminal({...facts,path})
  const viewer = createViewer(connection)
  assert.equal(viewer.plan(observed,[frame],target).action.kind,'text')
  connection.declare({kind:'window',measure:'cells',width:80,height:24},{responder:1})
  assert.deepEqual(viewer.plan(observed,[frame],target).action,
    {kind:'place',index:0,bounds:{row:22,column:77,rows:2,columns:4}})
  viewer.close()
  connection.close()
})
test('a queued placement expires when an in-flight placement changes the ownership basis',()=>{
  const connection = connectTerminal(destination(scope))
  const viewer = createViewer(connection)
  const original = viewer.plan(observed,[frame],target)
  assert.equal(viewer.commit(original),true)
  const queued = viewer.plan(observed,[frame],target)
  assert.equal(queued.action.kind,'place')
  assert.equal(viewer.commit(queued),false)
  assert.equal(viewer.placed(original),true)
  assert.equal(queued.current(),false)
  assert.equal(viewer.commit(queued),false)
  assert.equal(viewer.plan(observed,[frame],target).action.kind,'repaint')
  viewer.close()
  connection.close()
})
