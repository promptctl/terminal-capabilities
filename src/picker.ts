import {planMode} from './interaction.js'
import type {PickerEvent} from './framer.js'
import {selectInput} from './input.js'
import type {SessionSnapshot} from './session.js'
import {reason} from './evidence.js'

export type {PickerEvent} from './framer.js'
export type PickerMode = 1004 | 2004
export type Picker = ReturnType<typeof createPicker>
export type PickerState = ReturnType<Picker['current']>
type Delivery = 'observed' | 'filtered' | 'unknown'
type Phase = 'active' | 'suspended' | 'exited'
const family = {'paste-start':2004,'paste-end':2004,'focus-gained':1004,'focus-lost':1004} as const

// [LAW:single-enforcer] An acquisition is an accepted transition from a measured reset.
// Changing the reader or receiving a focus event never transfers that obligation.
export function createPicker(initial: SessionSnapshot) {
  let view = initial
  let interval = 0
  let observed = initial.observationSequence
  let phase: Phase = 'active'
  const acquired = new Set<PickerMode>()
  const uncertain = new Map<PickerMode, number>()
  const delivery = new Map<PickerEvent, Delivery>()
  const event = (key: PickerEvent) => delivery.get(key) ?? 'unknown'

  function current() {
    const input = view.input.inputs ?? selectInput([])
    const path = view.input.path
    const at = typeof path === 'object' && 'hops' in path && path.end === 'display' ? path.hops.length : 0
    const modes = Object.freeze({1004:planMode(view,1004,at),2004:planMode(view,2004,at)})
    const ready = phase === 'active' && view.status === 'attached' &&
      input.raw.kind === 'use' && input.raw.mode === 'inherited'
    function action(id: PickerMode) {
      if (uncertain.has(id)) return 'recheck'
      if (acquired.has(id)) return phase === 'active' ? 'owned' : 'restore'
      const mode = modes[id]
      if (!ready) return 'decline'
      if (mode.enable.delivery.outcome !== 'delivered' || (at && mode.reading?.responder !== at)) return 'preserve'
      if (mode.status === 'set' || mode.status === 'permanent-set') return 'inherited'
      if (mode.action.kind !== 'pair' || mode.disable.delivery.outcome !== 'delivered') return 'preserve'
      for (let i = 0; i < at; i++) {
        const earlier = view.read({kind:'mode',mode:id},i)?.reply
        if (earlier?.kind === 'mode' && earlier.status !== 'reset') return 'preserve'
      }
      return 'enable'
    }
    const actions = Object.freeze({1004:action(1004),2004:action(2004)})
    const events = Object.freeze({'paste-start':event('paste-start'),'paste-end':event('paste-end'),
      'focus-gained':event('focus-gained'),'focus-lost':event('focus-lost')})
    const restore = Object.freeze([...acquired].reverse().filter(id => !uncertain.has(id)))
    const reasons = Object.freeze([reason('focus.' + actions[1004]), reason('paste.' + actions[2004])] as const)
    return Object.freeze({input, phase, modes, actions, events, restore, reasons,
      recheck:Object.freeze([...uncertain.keys()])})
  }

  function observe(trial: Readonly<{stimulus: PickerEvent; callbacks: readonly PickerEvent[]}>) {
    if (phase !== 'active') return
    const {stimulus, callbacks} = trial
    delivery.set(stimulus, callbacks.includes(stimulus) ? 'observed' : 'filtered')
  }

  function report(mode: PickerMode, change: 'enable' | 'disable', result: 'accepted' | 'failed' | 'uncertain') {
    if (uncertain.has(mode) || (change === 'enable' ? current().actions[mode] !== 'enable' : !acquired.has(mode))) {
      throw new Error('Picker does not own this transition')
    }
    if (result === 'failed') return
    if (result === 'uncertain') uncertain.set(mode, observed)
    else if (change === 'enable') acquired.add(mode)
    else acquired.delete(mode)
    for (const key of delivery.keys()) if (family[key] === mode) delivery.delete(key)
  }

  // An inconclusive inverse keeps the obligation until its reset can be observed.
  function recheck(next: SessionSnapshot) {
    if (next.attachmentId !== view.attachmentId || next.status !== 'attached') {
      throw new Error('Picker needs its original attachment')
    }
    if (next.observationSequence < observed) return current()
    observed = next.observationSequence
    view = next
    const after = current().modes
    for (const [id, sequence] of uncertain) {
      const {reading, status} = after[id]
      if (!reading || reading.sequence <= sequence || (reading.at && reading.responder !== reading.at)) continue
      // Only a known owner can retry a failed inverse. Set alone cannot prove who enabled it.
      if (status === 'reset') acquired.delete(id)
      else if (status !== 'set' || !acquired.has(id)) continue
      uncertain.delete(id)
    }
    return current()
  }

  function suspend() {
    if (phase !== 'exited') phase = 'suspended'
    return current()
  }
  function resume(next: SessionSnapshot) {
    if (phase !== 'suspended' || acquired.size || uncertain.size || next.status !== 'attached') {
      throw new Error('Restore the suspended picker before resuming')
    }
    delivery.clear()
    observed = next.observationSequence
    interval++
    view = next
    phase = 'active'
    return current()
  }
  function exit() {
    phase = 'exited'
    return current()
  }
  // Hold the callback for the current reader interval. A late delivery cannot populate its successor.
  return Object.freeze({current, report, suspend, resume, exit, recheck,
    get observe() {
      const own = interval
      return (trial: Parameters<typeof observe>[0]) => { if (own === interval) observe(trial) }
    }})
}
