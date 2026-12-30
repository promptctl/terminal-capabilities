import {readFileSync} from 'node:fs'
import {PassThrough} from 'node:stream'
import {createSession, detectGraphics, measureFrame, selectTransfer} from 'terminal-capabilities'

const [native, widget] = JSON.parse(readFileSync(0))
const paints = JSON.parse(process.env.TC_TRANSFER_PAINT)
const scope = {target: 'image-viewer', recipient: 'display', generation: 1}
const place = 'image.kitty.place'
const inline = 'image.kitty.inline'
const file = 'image.kitty.file'
const shared = 'image.kitty.shared'
const single = 'image.iterm.single'
const multipart = 'image.iterm.multipart'
const sizing = 'image.iterm.cells'
const text = 'text'
const exactFrame = Buffer.from('\x1b_Ga=T,f=24,s=8,v=8,i=84,c=4,r=2,t=d;' +
  Buffer.from([255,0,240, ...Array.from({length:189}, (_, i) => [255,0,240][i % 3])]).toString('base64') + '\x1b\\')
const frame = measureFrame(exactFrame)
const {direct, tmux} = native.runs
const trial = (operation, observer, result = 'observed') => ({operation, observer, result})
const mk = (operation, source, extra = {}) =>
  ({operation, frames:[{bytes: source.scrolled.frame_bytes, escapes: 2, containsST: true}], receiverLimit: 4096, ...extra})

function wrap(bytes) {
  return Buffer.from('\x1bPtmux;' + bytes.toString('latin1').replaceAll('\x1b','\x1b\x1b') + '\x1b\\', 'latin1')
}

function run(name, candidates, trials, path, extra, payloads) {
  const observations = candidates.map(({operation}) => ({
    scope, operation, kind:'permission', source:'host', value:'allow', when:'before',
  }))
  const session = createSession({scope, output:{kind:'browser'}, observations, path, ...extra?.target})
  const g = detectGraphics(session.snapshot(), {scope, trials, widget:extra?.widget})
  const result = selectTransfer(g.input, g, candidates)
  const {action} = result.plan
  const chunks = []
  const sink = new PassThrough()
  sink.on('data', bytes => chunks.push(bytes))
  if (action.kind === 'preview') {
    const selected = result.candidates[action.index]
    const commands = payloads?.[action.index]
    if (!commands || commands.length !== selected.frames.length) throw new Error(name + ': missing chosen fixture')
    for (const [at, part] of selected.frames.entries()) {
      const data = commands[at]
      if (data.length !== part.bytes) throw new Error(name + ': changed frame size')
      const transmitted = selected.recipe.reduce((bytes, {kind}) => {
        if (kind !== 'tmux') throw new Error('Unsupported test wrapper')
        return wrap(bytes)
      }, data)
      sink.write(transmitted)
    }
  }
  sink.end()
  const writes = chunks.map(bytes => bytes.length)
  session.close()
  return {name, action, writes, choices:result.plan.choices.map(choice => ({
    operation:choice.operation, failure:choice.failure, limit:choice.frames?.map(({bytes,envelope,failure,at}) =>
      ({bytes, transmitted:envelope.steps[0]?.size ?? bytes, failure, at})), recipe:choice.recipe,
  }))}
}

const args = medium => ({namespace:'shared',grant:'allow', ...medium})
const host = direct.child
function replayReference(name) {
  // Restore the redacted frame's shape only. These bytes reach the test sink.
  const source = host[name].scrolled
  const sent = Buffer.from(source.sent, 'hex').toString('latin1')
  const start = sent.indexOf('\x1b_G')
  const frame = sent.slice(start, sent.indexOf('\x1b\\', start) + 2)
  const placeholder = '<reference>'
  if (start < 0 || !frame.includes(placeholder)) throw new Error('Missing reference fixture')
  const length = source.frame_bytes - frame.length + placeholder.length
  return Buffer.from(frame.replace(placeholder, 'A'.repeat(length)), 'latin1')
}
const visible = name => paints.native[name]
const facts = [
  trial(inline, 'transfer', visible('inline') ? 'observed' : 'missing'),
  trial(file, 'transfer', visible('file') ? 'observed' : 'missing'),
  trial(shared, 'transfer', visible('shared') ? 'observed' : 'missing'),
  trial(place, 'pixels', visible('inline') ? 'observed' : 'missing'),
]
const emitInline = mk(inline, host.inline)
const sshPath = {end:'display', hops:[{kind:'layer', handles:{[inline]:'native',[file]:'native',[place]:'native',[text]:'native'}, imageLimit:4096}]}
const relay = (operation, limit) => ({end:'display',hops:[{kind:'layer',
  handles:{[operation]:'wrapped',[place]:'native',[text]:'native'},
  forward:{kind:'tmux',limit,setting:'on',visible:true},
}]})
const wrappedLength = wrap(exactFrame).length
const cases = [
  run('inline',[emitInline],facts,'direct',null,[[exactFrame]]),
  run('file',[mk(file,host.file,args())],facts,'direct',null,[[replayReference('file')]]),
  run('shared',[mk(shared,host.shared,args())],facts,'direct',null,[[replayReference('shared')]]),
  run('missing-shared',[mk(shared,host.shared_missing,args({namespace:'local-only'}))],facts,'direct'),
  run('ssh-visible',[mk(file,host.ssh_visible,args({namespace:host.ssh_visible.receiver_file?'shared':'local-only'}))],facts,sshPath,null,[[replayReference('ssh_visible')]]),
  run('ssh-guest-only',[mk(file,host.ssh_guest_only,args({namespace:host.ssh_guest_only.receiver_file?'shared':'local-only'}))],facts,sshPath),
  run('ssh-fallback',[mk(file,host.ssh_guest_only,args({namespace:'local-only'})),emitInline],facts,sshPath,null,[null,[exactFrame]]),
  run('grant-refused',[mk(file,host.ssh_visible,args({grant:'deny'}))],facts,sshPath),
  run('wrapped-exact',[mk(inline,tmux.child.wrapped)],facts,relay(inline,wrappedLength),null,[[exactFrame]]),
  run('wrapped-overflow',[mk(inline,tmux.child.wrapped)],facts,relay(inline,wrappedLength-1),null,[[exactFrame]]),
]

const packet = data => Buffer.from(data, 'utf8')
const received = Object.fromEntries(widget.trials.map(({name,...trial}) => [name,trial]))
const joined = received.joined
const decoderTrial = trial(single,'decoder', paints.widget.cell ? 'observed' : 'missing')
const widgetFacts = [
  decoderTrial,trial(sizing,'pixels',paints.widget.cell ? 'observed' : 'missing'),
  trial(multipart,'pixels',paints.widget.native ? 'observed' : 'missing'),
  trial(multipart,'assembler',joined.delivered[0] === received.cell.strings[0] ? 'observed' : 'missing'),
]
const widgetPath = {end:'display', hops:[{kind:'layer', imageLimit:joined.limit,
  handles:{[single]:'native',[multipart]:'native',[sizing]:'native',[text]:'native'}}]}
const parts = joined.strings.map(packet)
const singleBytes = received.cell.strings.map(packet)
const alone = {operation:single, sizing:'cells', frames:singleBytes.map(measureFrame), receiverLimit:512}
const split = {operation:multipart, sizing:'cells', frames:parts.map(measureFrame), receiverLimit:128,
  assembly:{bytes:packet(joined.delivered[0]).length,decoderLimit:512}}
cases.push(
  run('iterm-decoder',[alone],widgetFacts,'direct',null,[singleBytes]),
  run('iterm-relay',[alone,split],widgetFacts,widgetPath,null,[singleBytes,parts]),
  run('iterm-native-parts',[{...split,assembly:'native'}],widgetFacts,widgetPath,null,[parts]),
  run('iterm-assembly-overflow',[{...split,assembly:{...split.assembly,decoderLimit:split.assembly.bytes-1}}],
    widgetFacts,widgetPath,null,[parts]),
)

const first = Buffer.from('\x1b]' + 'x'.repeat(79) + '\x07')
const second = Buffer.from('\x1b]' + 'x'.repeat(77) + '\x1b\\')
const nested = {end:'display',hops:[
  {kind:'layer',handles:{[multipart]:'wrapped',[sizing]:'native',[text]:'native'},
    forward:{kind:'tmux',limit:wrap(wrap(second)).length - 1,setting:'on',visible:true}},
  {kind:'layer',handles:{[multipart]:'wrapped',[sizing]:'native',[text]:'native'},
    forward:{kind:'tmux',limit:120,setting:'on',visible:true}},
]}
cases.push(run('shorter-frame-overflow',[{...split,frames:[first,second].map(measureFrame)}],widgetFacts,
  nested,null,[[first,second]]))
console.log(JSON.stringify(cases))
