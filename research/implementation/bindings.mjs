import {readFileSync} from 'node:fs'
import {detectKeyboard} from 'terminal-capabilities'
import {fixture} from './probe-host.mjs'

const [trace, legacy] = JSON.parse(readFileSync(0,'utf8'))
const cases = {}
const ctrl = {key:'c',modifiers:['ctrl']}
const screen = {provider:'kitty',version:'0.51.1',screen:'alternate',attachmentGeneration:'1'}
function trial(scope, row, stimulus) {
  const callbacks = row.callbacks.map(({input,key}) => ({
    key:key.escape ? 'Escape' : input, phase:key.eventType ?? 'press',
    modifiers:['ctrl','shift','meta','super','hyper'].filter(m => key[m])
  }))
  return {scope, source:row.source === 'kitty-send-key-synthetic' ? 'synthetic' : 'injected',
    stimulus, bytes:Buffer.from(row.forwarded_hex, 'hex'), callbacks}
}
function check(scope, rows, stimulus, phase) {
  const {action,selection,candidates} = detectKeyboard(scope, rows).choose({...stimulus,phase})
  return [action, selection.outcome, candidates]
}
for (const [path,run] of Object.entries(trace.runs)) {
  const route = path === 'tmux' ? 'pane' : 'direct'
  const trials = []
  for (const [protocolGeneration,mode] of Object.entries(run.child.modes)) {
    const scope = {...screen, route, protocolGeneration}
    const byKey = {ctrl_c:ctrl, shifted_punctuation:{key:'1',modifiers:['shift']},
      plain_x:{key:'x',modifiers:[]}, repeat_a:{key:'a',modifiers:[]}}
    for (const [event,key] of Object.entries(byKey)) trials.push(trial(scope,mode.events[event],key))
    const here = path+'/'+protocolGeneration
    cases[here] = {press:check(scope,trials,ctrl,'press'), release:check(scope,trials,ctrl,'release'),
      repeat:check(scope,trials,byKey.repeat_a,'repeat'), shift:check(scope,trials,byKey.shifted_punctuation,'press'),
      control:check(scope,trials,byKey.plain_x,'press')}
  }
}
for (const [route, proxy] of [['direct',trace.runs.direct.child.modes.kitty_events.drop_proxy],
                              ['pane',legacy.runs.tmux.child.modes.legacy.drop_proxy]]) {
  const scope = {...screen,route,protocolGeneration:'filter'}
  const phase = route === 'direct' ? 'release' : 'press'
  cases[route+'/before'] = check(scope,[trial(scope,proxy.control,ctrl)],ctrl,phase)
  cases[route+'/after'] = check(scope,[proxy.dropped_trial,proxy.injected_release_control ?? proxy.injected_control]
    .map(e=>trial(scope,e,ctrl)),ctrl,phase)
}
const scope = {...screen,route:'direct',protocolGeneration:'report'}
for (const control of ['zero','refusal','timeout']) {
  const f = fixture(true)
  if (control === 'refusal') f.host.write = (_, begin, report) => {
    report('skipped')
    return () => {}
  }
  const answer = f.coordinator.probe({kind:'keyboard'},{timeoutMs:200})
  if (control === 'zero') f.send(Buffer.from(trace.runs.direct.child.query_only.reply_hex,'hex'))
  f.advance(200)
  const {report} = detectKeyboard(scope,[],{scope,result:await answer})
  cases[control] = report
  f.clean()
}
const tab = {key:'Tab',modifiers:[]}
cases.alias = check(scope,[{scope,stimulus:tab,source:'synthetic',bytes:Uint8Array.of(9),
  callbacks:[{...tab,phase:'press'}]}],tab,'press')
console.log(JSON.stringify(cases))
