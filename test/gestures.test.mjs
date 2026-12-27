import assert from 'node:assert/strict'
import test from 'node:test'
import {createSession,detectGestures,watchLayout} from 'terminal-capabilities'

const scope={target:'ui',recipient:'panel',generation:1}
const raw={platform:'posix',direction:'input',handle:'tty',transport:'pty',foreground:true,
  isTTY:true,reader:'caller',termios:{canonical:false,echo:false,signals:false,vmin:1,vtime:0}}
const states=(...on)=>[1000,1002,1003,1006,1016].map(mode=>({kind:'mode',mode,status:on.includes(mode)?'set':'reset'}))

function host(observations=[],current=states()){
  const layout=watchLayout({isTTY:true,columns:20,rows:10,cellPixels:{width:10,height:20,unit:'css'}})
  const s=createSession({output:{kind:'tty'},scope,path:'direct',inputs:[raw],observations})
  for(const state of current)s.declare(state)
  function trial(kind,frame,active=states(1002,1006)){
    return {scope,attempt:'one',layout:layout.current,stimulus:kind,active,restored:states(),bytes:Buffer.from('\x1b[<'+frame),
      modifiers:[],callback:{kind,at:{column:3,row:2},modifiers:[]}}
  }
  const press=trial('press','0;3;2M'),release=trial('release','0;3;2m'),drag=trial('drag','32;3;2M')
  return {layout,s,trial,press,release,drag,detect:(...rows)=>detectGestures(s.snapshot(),layout,rows)}
}

test('require compatible buttons and release in the same protocol and layout',()=>{
  const {layout,detect,press,release,drag,trial}=host()
  const pointer=detect(press,drag,release)
  assert.deepEqual(pointer.choose('drag').action.tracking.action.finally,
    ['mouse.mode.1006.restore','mouse.mode.1002.restore'])
  for(const lost of [{...release,callback:undefined},trial('release','2;3;2m'),
    trial('release','0;4;2m'),trial('release','0;3;2m',states(1000,1006)),
    {...release,restored:states(1002)}, {...release,scope:{...scope,generation:0}}]){
    assert.equal(detect(press,drag,lost).choose('drag').action.kind,'keyboard')
  }
  assert.equal(detect(press,release,{...release,callback:undefined}).events.release,'conflict')
  layout.refresh()
  assert.equal(pointer.choose('press').action.kind,'keyboard')
  assert.equal(pointer.events.press,'unknown')
  layout.close()
})

test('modes alone cannot identify cells when pixel units disagree',()=>{
  const {detect,trial}=host()
  const pixels={unit:'css',origin:0}, active=states(1000,1016)
  const a={...trial('press','0;20;20M',active),pixels}
  const b={...trial('release','0;20;20m',active),pixels}
  assert.equal(detect(a,b).choose('press').action.request.coordinates,'pixel')
  assert.equal(detect(a,{...b,pixels:{unit:'device',origin:0}}).choose('press').action.kind,'keyboard')
  assert.equal(detect({...a,pixels:undefined}).events.press,'unknown')
})

test('a measured callback cannot override a denial, reservation or inherited tracker',()=>{
  const denied=host([{scope,when:'before',operation:'mouse.press',kind:'permission',value:'deny',source:'host'}])
  assert.equal(denied.detect(denied.press,denied.release).choose('press').action.kind,'preserve')
  const {detect,press,release}=host([],states(1003))
  assert.equal(detect(press,release).choose('press').action.kind,'preserve')
  assert.equal(detect({...press,reservedBy:'pane'},release).choose('press').action.kind,'keyboard')
})

test('another gesture cannot supply a missing release or mask a changed tracker',()=>{
  const {detect,press,release,drag,trial}=host()
  const elsewhere=trial('release','0;6;2m')
  elsewhere.callback.at.column=6
  assert.equal(detect(press,elsewhere).choose('press').action.kind,'keyboard')
  assert.equal(detect(press,drag,{...release,attempt:'two'}).choose('drag').action.kind,'keyboard')
  assert.equal(detect(press,release,drag).choose('drag').action.kind,'keyboard')
  assert.equal(detect(press,release,{...release,attempt:'two',restored:states(1003)})
    .choose('press').action.kind,'keyboard')
})

test('a display tracker survives reset reports from the pane',()=>{
  const {layout,press,release}=host()
  const handles=Object.fromEntries(['press','release','encoding.sgr','coordinates.cell',
    'mode.1002.enable','mode.1006.enable','mode.1002.restore','mode.1006.restore'].map(x=>['mouse.'+x,'native']))
  const s=createSession({output:{kind:'tty'},scope,inputs:[raw],path:{hops:[{kind:'layer',handles}],end:'display'}})
  for(const report of states())s.declare(report,{responder:0})
  s.declare({kind:'mode',mode:1003,status:'set'},{responder:1})
  assert.equal(detectGestures(s.snapshot(),layout,[press,release]).choose('press').action.kind,'preserve')
})

test('a second failed release contradicts the same click without merging attempts',()=>{
  const {detect,press,release}=host()
  const choices=detect(press,release,{...press,attempt:'two'},{...release,attempt:'two',callback:undefined})
  assert.equal(choices.events.release,'conflict')
  assert.equal(choices.choose('press').action.kind,'keyboard')
})
