import type {SessionSnapshot} from './session.js'
import type {Layout, LiveLayout} from './layout.js'
import type {Reply} from './replies.js'
import {mouseModes, inheritedTracking, mouseChanges, mouseKeyboard, planTracking, trackers, type MouseOperation, type MouseRequest} from './mouse.js'
import {reason, sameScope, supportOf, type Observation, type Scope} from './evidence.js'

export type Gesture = 'press' | 'release' | 'move' | 'drag' | 'wheel'
type Point = Readonly<{column: number; row: number}>
export type PointerReport = Extract<Reply, {kind:'mode'}>
export type PointerTrial = Readonly<{
  scope: Scope
  layout: Layout
  attempt: string
  stimulus: Gesture
  modifiers: readonly string[]
  bytes: Uint8Array
  callback?: Readonly<{kind: Gesture; at: Point; modifiers: readonly string[]}>
  reservedBy?: 'host' | 'pane'
  active: readonly PointerReport[]
  restored: readonly PointerReport[]
  pixels?: Readonly<{unit:'css'|'device'|'pty'; origin:0|1}>
}>
export type GestureDecision = ReturnType<typeof detectGestures>

function mask(modifiers: readonly string[]) {
  let value = 0
  for (const modifier of modifiers) {
    if (modifier === 'shift') value |= 4
    else if (modifier === 'alt') value |= 8
    else if (modifier === 'control' || modifier === 'ctrl') value |= 16
    else throw new TypeError('Unknown mouse modifier')
  }
  return value
}

function state(reports: readonly PointerReport[], mode: number) {
  const rows = reports.filter(r => r.kind === 'mode' && r.mode === mode)
  return rows.length === 1 ? rows[0]!.status : 'unknown'
}

function protocol({active}: PointerTrial): MouseRequest | undefined {
  const selected = trackers.filter(n => state(active,n) === 'set')
  if (selected.length !== 1) return
  const pixel = state(active,1016) === 'set'
  const sgr = state(active,1006) === 'set'
  if (pixel && sgr) return
  const unused = mouseModes().filter(n => n !== selected[0] && !(sgr && n===1006) && !(pixel && n===1016))
  if (unused.some(n => !['reset','permanent-reset','unrecognised'].includes(state(active,n)))) return
  return Object.freeze({mode:selected[0]!,encoding:sgr || pixel ? 'sgr' : 'legacy',coordinates:pixel ? 'pixel' : 'cell'})
}

// [LAW:parse-dont-validate] Only a whole isolated frame can corroborate a callback.
// The pane's output is authoritative here, even when the outer widget emitted SGR.
function wire(bytes: Uint8Array, encoding: MouseRequest['encoding']) {
  if (bytes.length < 6 || bytes.length > 48 || bytes[0] !== 27 || bytes[1] !== 91) return
  let code: number, x: number, y: number, up: boolean
  if (encoding === 'legacy') {
    if (bytes.length !== 6 || bytes[2] !== 77) return
    code = bytes[3]!-32
    x = bytes[4]!-32
    y = bytes[5]!-32
    up = (code & 3) === 3 && !(code & 96)
  } else {
    const m = /^<(\d+);(\d+);(\d+)([Mm])$/.exec(String.fromCharCode(...bytes.subarray(2)))
    if (!m) return
    code = Number(m[1])
    x = Number(m[2])
    y = Number(m[3])
    up = m[4] === 'm'
  }
  if (code < 0 || code > 127 || !Number.isSafeInteger(x) || !Number.isSafeInteger(y) ||
      ((code & 64) && (up || (code & 32))) || (up && (code & 32))) return
  const kind: Gesture = up ? 'release' : code & 64 ? 'wheel' : code & 32
    ? (code & 3) === 3 ? 'move' : 'drag' : 'press'
  const button = up && encoding === 'legacy' ? undefined : code & 3
  if (kind === 'press' && button === 3) return
  return {kind, button, modifiers:code & 28, x, y}
}

function delivered(trial: PointerTrial, request: MouseRequest, modifiers: number, frame: ReturnType<typeof wire>) {
  const {callback, layout, pixels, stimulus} = trial
  const {columns, rows, cellPixels} = layout.geometry
  if (!frame || !columns || !rows || !callback || trial.reservedBy ||
      stimulus !== frame.kind || callback.kind !== stimulus || frame.modifiers !== modifiers ||
      mask(callback.modifiers) !== modifiers || (stimulus === 'drag' && request.mode === 1000) ||
      (stimulus === 'move' && request.mode !== 1003)) return false
  let column = frame.x, row = frame.y
  if (request.coordinates === 'pixel') {
    const scale = cellPixels.value
    if (!pixels || !scale || pixels.unit !== scale.unit) return false
    column = Math.floor((frame.x-pixels.origin)/scale.width)+1
    row = Math.floor((frame.y-pixels.origin)/scale.height)+1
  }
  return column >= 1 && row >= 1 && column <= columns && row <= rows &&
    callback.at.column === column && callback.at.row === row
}

export function detectGestures(view: SessionSnapshot, source: Layout | LiveLayout, trials: readonly PointerTrial[]) {
  const live = 'current' in source ? source : undefined
  const layout = 'current' in source ? source.current : source
  const scope = view.input.scope
  const keyboard = mouseKeyboard(view)
  const valid = () => !!scope && view.status === 'attached' &&
    (!layout.geometry.recipient || layout.geometry.recipient === scope.recipient) &&
    (!live || live.isCurrent(layout))
  const samples = trials.flatMap((trial,index) => {
    if (!scope || trial.layout !== layout || !sameScope(scope,trial.scope)) return []
    const request = protocol(trial)
    const modifiers = mask(trial.modifiers)
    const scale = layout.geometry.cellPixels.value
    const measurable = request && (request.coordinates !== 'pixel' || (scale && trial.pixels?.unit === scale.unit))
    const frame = request && wire(trial.bytes,request.encoding)
    const ok = measurable ? delivered(trial,request,modifiers,frame) : undefined
    const restored = mouseModes().every(mode => {
      const original = view.read({kind:'mode',mode})?.reply
      return original?.kind === 'mode' && state(trial.restored,mode) === original.status
    })
    const at = trial.callback?.at
    const target = at && [at.column,at.row].join('/')
    return [{index,request,modifiers,attempt:trial.attempt,target,button:frame?.button,kind:trial.stimulus,
      ok,restored,reserved:trial.reservedBy}]
  })
  function support(key: Gesture | 'modifiers') {
    if (!valid()) return 'unknown'
    const rows = samples.filter(r => key === 'modifiers' ? r.modifiers !== 0 : r.kind === key)
    return supportOf(rows.some(r=>r.ok),rows.some(r=>r.ok === false))
  }
  function choose(gesture: Gesture, modifiers: readonly string[] = []) {
    const bits = mask(modifiers)
    const relevant = samples.filter(r => r.kind === gesture && r.modifiers === bits)
    const reasons = (cause:string) => Object.freeze([reason('mouse.'+cause,relevant.map(r=>r.index))] as const)
    function fallback(cause:string, preserve=false) {
      const kind = preserve ? 'preserve' : keyboard.kind === 'available' ? 'keyboard' : 'skip'
      return Object.freeze({keyboard,action:Object.freeze({kind} as const),reasons:reasons(cause)})
    }
    if (!scope || !valid()) return fallback('stale')
    if (relevant.some(r=>r.reserved)) return fallback('reserved')
    if (inheritedTracking(view)) return fallback('inherited',true)
    if (samples.some(sample => !sample.restored)) return fallback('restoration-unverified')
    let preserve: string | undefined
    for (const {request,ok,button,attempt} of relevant) {
      if (!request || !ok || !attempt) continue
      const group = samples.filter(r => r.attempt === attempt)
      if (!group.every(r=>r.ok && r.modifiers===bits && r.request?.mode===request.mode &&
        r.request.encoding===request.encoding && r.request.coordinates===request.coordinates)) continue
      if (gesture === 'press' || gesture === 'drag') {
        const down = group[0]!, up = group.at(-1)!
        const moves = group.slice(1,-1)
        if (down.kind !== 'press' || up.kind !== 'release' ||
            group.some(r => r.button !== undefined && r.button !== button)) continue
        if (gesture === 'press' ? moves.length || down.target !== up.target
          : !moves.length || moves.some(r=>r.kind!=='drag')) continue
      }
      const events: Gesture[] = gesture === 'drag' ? ['press','drag','release']
        : gesture === 'press' ? ['press','release'] : [gesture]
      // Losing a required phase on a second attempt contradicts this protocol,
      // even though the first attempt by itself was complete.
      if (samples.some(other => !other.ok && events.includes(other.kind) && other.modifiers === bits &&
          (other.button === undefined || other.button === button) && other.request?.mode === request.mode &&
          other.request.encoding === request.encoding && other.request.coordinates === request.coordinates)) continue
      const required: MouseOperation[] = events.map(key => `mouse.${key}` as const)
      if (bits) required.push('mouse.modifier')
      const measured = new Set<MouseOperation>([...required,`mouse.encoding.${request.encoding}`,
        `mouse.coordinates.${request.coordinates}`])
      for (const mode of mouseChanges(request)) {
        measured.add(`mouse.mode.${mode}.enable`)
        measured.add(`mouse.mode.${mode}.restore`)
      }
      const facts: Observation[] = [...measured].map(operation =>
        ({operation,scope,kind:'support',value:true,source:'measurement',when:'before'}))
      const tracking = planTracking(view,request,facts,required)
      if (tracking.action.kind === 'pair') return Object.freeze({keyboard,
        action:Object.freeze({kind:'track',request,tracking} as const),reasons:reasons('delivered')})
      preserve = tracking.action.cause
    }
    return fallback(preserve ?? (relevant.length ? 'incomplete' : 'unmeasured'),!!preserve)
  }

  return Object.freeze({choose,get events() {
    return Object.freeze({press:support('press'),release:support('release'),move:support('move'),
      drag:support('drag'),wheel:support('wheel'),modifiers:support('modifiers')})
  }})
}
