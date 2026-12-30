import {effect} from './decision.js'
import {copyScope, sameScope, type Capture, type Observation, type Operation, type Scope} from './evidence.js'
import {operations, previews} from './operations.js'
import {planPreview, type Preview} from './preview.js'
import {replyKey} from './replies.js'
import type {SessionSnapshot} from './session.js'

export type ImageOperation = Extract<Operation, `image.${string}`>
export type ImageTrial = Readonly<{
  operation: ImageOperation
  observer: 'decoder' | 'pixels' | 'transfer' | 'assembler'
  /** Missing means an expected effect was absent with the observer's controls intact. */
  result: 'observed' | 'missing' | 'inconclusive'
}>
export type GraphicsObservation = Readonly<{
  scope: Scope
  handlers?: readonly string[]
  kittyQuery?: number
  widget?: Readonly<{
    addon: string
    version: string
    bundle: string
    sixel?: 'enabled' | 'disabled'
    sixelScrolling?: boolean
    inline?: 'enabled' | 'disabled'
  }>
  trials?: readonly ImageTrial[]
}>

type Reading = ReturnType<typeof observe>
export type Graphics = Readonly<{
  scope: Scope
  /** Keep the original capture with the local viewer. */
  input: Capture
  attachment: symbol
  evidence: Reading['evidence']
  check(operation: ImageOperation): ReturnType<typeof effect>
  plan(candidates: readonly Preview[]): ReturnType<typeof planPreview>
}>
export type DetectGraphics = (view: SessionSnapshot, observations: GraphicsObservation) => Graphics

function images() {
  return operations().filter((operation): operation is ImageOperation => operation.startsWith('image.'))
}

// [LAW:domain-language] A successful transmission is separate from each visible effect.
function observerFor({operation, observer}: ImageTrial) {
  switch (operation) {
    case 'image.kitty.inline':
    case 'image.kitty.file':
    case 'image.kitty.shared':
      return observer === 'transfer' || observer === 'pixels'
    case 'image.iterm.multipart': return observer === 'assembler' || observer === 'pixels'
    case 'image.iterm.single': return observer === 'pixels' || observer === 'decoder'
    default: return observer === 'pixels'
  }
}

function displayAt({path}: Capture) {
  if (path === 'direct') return 0
  if (typeof path === 'object' && 'hops' in path && path.end === 'display') return path.hops.length
  return undefined
}

// [LAW:verifiable-goals] E72 and E74 bind predictions to their measured add-on and effective settings.
function measuredWidget(view: SessionSnapshot, widget: GraphicsObservation['widget']) {
  const {build} = view.input
  if (build?.product !== 'xterm.js' || build.version !== '6.0.0' || build.variant !== 'upstream' ||
      widget?.addon !== '@xterm/addon-image' || widget.version !== '0.9.0' ||
      widget.bundle !== '1f28c132c9c43e7d649d49e5acddad63660291296855bed59511e60a0558b61e') return []
  const {sixel, sixelScrolling, inline} = widget
  const rows: [ImageOperation, boolean][] = []
  if (sixel === 'enabled' || sixel === 'disabled') {
    rows.push(['image.sixel', sixel === 'enabled'])
    if (sixel === 'enabled' && typeof sixelScrolling === 'boolean') rows.push(['image.sixel.scroll', sixelScrolling])
  }
  if (inline === 'enabled' || inline === 'disabled') {
    rows.push(['image.iterm.single', inline === 'enabled'])
    if (inline === 'enabled') rows.push(['image.iterm.cells', true], ['image.iterm.pixels', true])
  }
  return rows
}

function observe(view: SessionSnapshot, observations: GraphicsObservation) {
  const {input, generation, status} = view
  const scope = copyScope(observations.scope)
  const valid = status === 'attached' && input.scope !== undefined && sameScope(scope, input.scope) &&
    generation === scope.generation
  const end = valid ? displayAt(input) : undefined
  const {kittyQuery, handlers = [], trials = [], widget} = observations
  if (kittyQuery !== undefined) replyKey({kind: 'image', id: kittyQuery})
  const attributes = end === undefined ? undefined : view.read({kind: 'attributes'}, end)
  const image = end === undefined || kittyQuery === undefined ? undefined : view.read({kind:'image', id: kittyQuery}, end)
  const matched = attributes?.responder === end && attributes?.generation === generation && attributes.reply.kind === 'attributes'
  const kitty = image?.responder === end && image?.generation === generation && image.reply.kind === 'image' &&
    image.reply.id === kittyQuery ? Object.freeze({id: image.reply.id, result: image.reply.result, code: image.reply.code}) : undefined
  const supported = images()
  const registered = valid ? supported.filter(operation =>
    handlers.includes(operation) || Object.hasOwn(input.receiver?.handlers ?? {}, operation)) : []
  const evaluated: ImageTrial[] = []
  const derived: Observation[] = []
  function claim(operation: ImageOperation, value: boolean) {
    derived.push(Object.freeze({scope, operation, value, kind:'support', source:'measurement', when:'before'}))
  }
  let multipartPaths = {native: false, assembled: false}
  if (valid) {
    const profile = measuredWidget(view, widget)
    for (const [operation, value] of profile) claim(operation, value)
    for (const {operation, observer, result} of trials) {
      if (!supported.includes(operation) || !['decoder','pixels','transfer','assembler'].includes(observer) ||
          !['observed','missing','inconclusive'].includes(result)) throw new TypeError('Invalid graphics trial')
      const trial = Object.freeze({operation, observer, result})
      if (observerFor(trial)) evaluated.push(trial)
    }
    const decoder = profile.filter(([operation]) => operation === 'image.iterm.single').map(([, value]) => value)
    for (const row of evaluated) if (row.operation === 'image.iterm.single' && row.observer === 'decoder' &&
      row.result !== 'inconclusive') decoder.push(row.result === 'observed')
    const decoded = decoder.includes(true) && !decoder.includes(false)
    // [LAW:domain-language] Host assembly and native multipart paint are alternative ways to decode.
    for (const {operation, result} of evaluated) {
      if (result !== 'inconclusive' && operation !== 'image.iterm.multipart') claim(operation, result === 'observed')
    }
    const native = multipart('pixels')
    const assembled = multipart('assembler')
    multipartPaths = {native: native === 'positive', assembled: decoded && assembled === 'positive'}
    const working = multipartPaths.native || multipartPaths.assembled
    const conflict = native === 'conflict' || decoded && assembled === 'conflict'
    if (working || conflict) claim('image.iterm.multipart', true)
    if (!working && (conflict || native === 'negative' || assembled === 'negative')) claim('image.iterm.multipart', false)
  }
  function multipart(observer: 'pixels' | 'assembler') {
    const observed = evaluated.some(t => t.operation === 'image.iterm.multipart' && t.observer === observer && t.result === 'observed')
    const missing = evaluated.some(t => t.operation === 'image.iterm.multipart' && t.observer === observer && t.result === 'missing')
    return observed ? missing ? 'conflict' : 'positive' : missing ? 'negative' : 'unknown'
  }
  // [LAW:domain-language] An attributes class precedes its extension features.
  const sixel = matched ? attributes.reply.codes.slice(1).includes(4) : undefined
  const evidence = Object.freeze({sixel, kitty, multipart: Object.freeze(multipartPaths), registered: Object.freeze(registered), trials: Object.freeze(evaluated)})
  return {scope, valid, evidence, current: Object.freeze({...input, observations: Object.freeze([...input.observations,...derived])})}
}

export function detectGraphics(view: SessionSnapshot, observations: GraphicsObservation): Graphics {
  const {scope, valid, evidence, current} = observe(view, observations)
  function check(operation: ImageOperation) {
    if (!images().includes(operation)) throw new TypeError('Unknown image operation')
    const options = {block: valid ? undefined : 'image.stale-scope',
      ...(previews.some(transfer => transfer === operation) && {grant: 'image.grant-required'})}
    const initial = effect(current, operation, options)
    return initial.usable && initial.delivery.steps.some(step => step.kind === 'wrapped') ?
      effect(current, operation, {...options, block:'image.framing-required'}) : initial
  }
  function plan(candidates: readonly Preview[]) {
    const selected = planPreview(current, valid ? candidates : [])
    if (view.status !== 'attached') return Object.freeze({...selected, action: Object.freeze({kind:'skip', cause:'image.inactive'} as const)})
    if (!valid && selected.action.kind === 'text') {
      return Object.freeze({...selected, action: Object.freeze({kind:'text', cause:'image.stale-scope'} as const)})
    }
    return selected
  }
  const result = {scope, evidence, check, plan, input: view.input, attachment: view.attachmentId}
  Object.defineProperties(result, {input: {enumerable:false}, attachment: {enumerable:false}})
  return Object.freeze(result)
}
