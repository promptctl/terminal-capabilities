import {canSimplify, routedStyle, asksForReply, colourEncoding, previews} from './operations.js'
import type {catalogue} from './catalogue.js'
import {measuredLine, tmuxLink} from './tmux.js'
import {copyLayer, effectiveClient, measured, type LayerObservation} from './relays.js'
import type {WriterFacts, Operation} from './evidence.js'

const handling = ['native', 'blocked', 'unknown', 'consumed', 'answered', 'wrapped'] as const
type Handling = typeof handling[number]
type Declarations = Readonly<Partial<Record<Operation, Handling>>>
export type Forwarder = Readonly<{limit: number} & (
  | {kind: 'tmux'; setting: 'off' | 'on' | 'all' | 'unknown'; visible: boolean | 'unknown'}
  | {kind: 'screen'; enabled: boolean | 'unknown'}
)>

export function copyForwarder(value: Forwarder): Forwarder {
  const {kind, limit} = value
  if (!Number.isSafeInteger(limit) || limit < 0) throw new TypeError('Invalid envelope limit')
  if (kind === 'tmux') {
    const {setting, visible} = value
    if (['off', 'on', 'all', 'unknown'].includes(setting) && [true, false, 'unknown'].includes(visible)) {
      return Object.freeze({kind, limit, setting, visible})
    }
  } else if (kind === 'screen') {
    const {enabled} = value
    if ([true, false, 'unknown'].includes(enabled)) return Object.freeze({kind, limit, enabled})
  }
  throw new TypeError('Invalid forwarding declaration')
}
// [LAW:domain-language] A profile names the whole recorded setup. A version alone never selects it.
type Less = Readonly<{kind: 'less'; version: string; output: 'tty' | 'redirected' | 'unknown'
  options: readonly string[] | 'unknown'}>

// [LAW:parse-dont-validate] Only retain the effective short switches we understand, never filenames or prompts.
function less({version, output, options}: Less): Less {
  if (typeof version !== 'string' || !['tty', 'redirected', 'unknown'].includes(output) ||
      options !== 'unknown' && !Array.isArray(options)) throw new TypeError('Invalid pager facts')
  const flags = options === 'unknown' ? [] : Array.from({length: options.length}, (_, i) => options[i]!)
  const known = options !== 'unknown' && flags.every(s => typeof s === 'string' && /^-[FRX]+$/.test(s))
  return Object.freeze({kind: 'less', version: version === '668' ? version : 'unknown', output,
    options: known ? Object.freeze(flags) : 'unknown'})
}

export type Hop =
  | Less
  | Readonly<{kind: 'quantize'; palette: 'xterm-256'}>
  | LayerObservation
  | Readonly<{kind: 'layer'; handles: Declarations; overrides?: Declarations; forward?: Forwarder; imageLimit?: number}>
  | Readonly<{kind: 'tmux'; version: string; profile: 'E04'; hyperlinks: boolean; usstyle: boolean}>
  | Readonly<{kind: 'screen'; version: string; profile: 'E04'}>
export type Path = Readonly<{hops: readonly Hop[]; end: 'display' | 'unknown'}>
export type RouteStep = Readonly<{at: number; kind: Handling | 'transformed'
  tmux?: ReturnType<typeof tmuxLink>
  line?: ReturnType<typeof measuredLine>
  needs?: 'payload-size' | 'composition'
  source: 'less' | 'cube' | 'tmux' | 'declaration' | 'override' | 'F02' | 'F03' | 'screen' | 'ssh' | 'zellij' | 'reply' | 'endpoint' | 'unknown'
  effect?: 'italic-to-inverse' | 'line-rgb-rewritten' | 'foreground-and-line-reset' | 'rgb-to-indexed' | 'single-underline' | 'single-underline-and-inverse' | 'rewritten-id'}>

export function copyPath(path: Path, operations: readonly Operation[]): Path {
  const {hops, end} = path
  if (!Array.isArray(hops) || !['display', 'unknown'].includes(end)) throw new TypeError('Invalid path')
  function copy(hop: Hop): Hop {
    const {kind} = hop
    switch (kind) {
      case 'less': return less(hop)
      case 'quantize': {
        const {palette} = hop
        if (palette !== 'xterm-256') throw new TypeError('Invalid colour cube')
        return Object.freeze({kind, palette})
      }
      case 'unknown':
      case 'zellij':
      case 'ssh': return copyLayer(hop)
      case 'layer': {
        function copyRules(rules: Declarations) {
          const handles: Partial<Record<Operation, Handling>> = {}
          for (const op of operations) {
            const value = rules[op]
            if (value === undefined) continue
            if (!handling.includes(value) || (value === 'answered' && op !== 'cursor.query' && op !== 'palette.query') ||
                (value === 'wrapped' && op !== 'image' && !previews.some(transfer => transfer === op) && !op.startsWith('clipboard.52.'))) throw new TypeError('Invalid handling for ' + op)
            handles[op] = value
          }
          return Object.freeze(handles)
        }
        const {handles, overrides, forward, imageLimit} = hop
        if (imageLimit !== undefined && (!Number.isSafeInteger(imageLimit) || imageLimit < 0)) throw new TypeError('Invalid image relay limit')
        return Object.freeze({kind, handles: copyRules(handles),
          ...(overrides && {overrides: copyRules(overrides)}),
          ...(forward && {forward: copyForwarder(forward)}), ...(imageLimit !== undefined && {imageLimit})})
      }
      case 'tmux':
      case 'screen': {
        if (!('profile' in hop)) return copyLayer(hop)
        if (kind === 'tmux' && 'client' in hop) throw new TypeError('Choose a client or a profile')
        const {version, profile} = hop
        if (profile !== 'E04' || typeof version !== 'string') break
        // [LAW:parse-dont-validate] Keep only recognized build tokens in shared diagnostics.
        if (kind === 'screen') return Object.freeze({kind: 'screen', profile,
          version: version === '4.00.03' ? version : 'unknown'})
        const {hyperlinks, usstyle} = hop
        if (typeof hyperlinks !== 'boolean' || typeof usstyle !== 'boolean') break
        return Object.freeze({kind: 'tmux', profile, hyperlinks, usstyle,
          version: version === '3.8a' ? version : 'unknown'})
      }
    }
    throw new TypeError('Invalid hop')
  }
  return Object.freeze({hops: Object.freeze(Array.from({length: hops.length}, (_, i) => copy(hops[i]!))), end})
}

// [LAW:effects-at-boundaries] Reports expose the matched rules and omit private client reports and hashes.
export function publicPath(path: WriterFacts['path']) {
  if (typeof path !== 'object' || !('hops' in path)) return path
  return Object.freeze({end: path.end, hops: Object.freeze(path.hops.map(hop =>
    'client' in hop ? Object.freeze({kind: 'tmux', client: Object.freeze({})} as const)
      : hop.kind === 'unknown' || hop.kind === 'ssh' || hop.kind === 'zellij' || hop.kind === 'screen' && !('profile' in hop)
        ? Object.freeze({kind: hop.kind}) : hop))})
}

type Rules = ReturnType<typeof catalogue>

// [LAW:one-source-of-truth] These are the F02/F03 first-frame effects, independent of intent.
function step(hop: Hop, at: number, operation: Operation, single: boolean, rules?: Rules): RouteStep {
  // [LAW:domain-language] F90 concerns ordinary text and foreground SGR on a single line.
  if (hop.kind === 'less' || hop.kind === 'quantize') {
    const source = hop.kind === 'less' ? 'less' : 'cube'
    if (operation === 'text') return {at, kind: 'native', source}
    if (operation !== 'colour' && !colourEncoding(operation)) return {at, kind: 'unknown', source}
    if (hop.kind === 'less') {
      if (hop.version === 'unknown' || hop.output !== 'tty' || hop.options === 'unknown') return {at, kind: 'unknown', source}
      return {at, kind: hop.options.some(s => s.includes('R')) ? 'native' : 'blocked', source}
    }
    return operation === 'colour.rgb' ? {at, kind: 'transformed', effect: 'rgb-to-indexed', source}
      : {at, kind: 'native', source}
  }
  if (hop.kind === 'layer') {
    // [LAW:single-enforcer] A layer removing all SGR cannot pass one particular colour encoding.
    const common = hop.overrides?.colour ?? hop.handles.colour
    if (colourEncoding(operation) && (common === 'blocked' || common === 'consumed')) {
      return {at, kind: common, source: hop.overrides?.colour ? 'override' : 'declaration'}
    }
    const override = hop.overrides?.[operation]
    if (override) return {at, kind: override, source: 'override'}
    return {at, kind: hop.handles[operation] ?? 'unknown', source: 'declaration'}
  }
  if (!('profile' in hop)) {
    const source = hop.kind
    if (operation === 'cursor.query' && hop.replies?.some(r => r.kind === 'cursor')) {
      return {at, kind: 'answered', source: 'reply'}
    }
    const known = measured(hop)
    // F32 establishes a return from inside a nested path, without locating the exact pane.
    if (operation === 'cursor.query' && known && single && (hop.kind !== 'tmux' || hop.client.term === 'xterm-256color')) {
      return {at, kind: source === 'ssh' ? 'native' : 'answered', source}
    }
    if (source === 'ssh' || source === 'zellij' || source === 'screen') {
      if (known && operation === 'text') return {at, kind: 'native', source}
      if (known && operation === 'hyperlink') return {at, kind: source === 'screen' ? 'consumed' : 'native', source}
      if (source !== 'screen' || !known || hop.term !== 'xterm-256color') return {at, kind: 'unknown', source}
    }
  }
  if ((hop.kind === 'tmux' || hop.kind === 'screen') && routedStyle(operation)) {
    const line = measuredLine('client' in hop ? effectiveClient(hop) : 'profile' in hop ? hop :
      {kind: 'screen', profile: 'E04', version: hop.version!}, operation, rules)
    const source = hop.kind === 'tmux' ? 'tmux' : 'screen'
    if (line.effect) return {at, kind: 'transformed', effect: line.effect, source, line}
    const kind = line.support === 'supported' ? 'native' : line.support === 'unsupported' ? 'blocked' : 'unknown'
    return {at, kind, line, source}
  }
  if ('client' in hop) {
    if (operation === 'text' && hop.client.visible === true) return {at, kind: 'native', source: 'tmux'}
    if (operation !== 'hyperlink') return {at, kind: 'unknown', source: 'unknown'}
    const tmux = tmuxLink(effectiveClient(hop), rules)
    // [LAW:composability] A native repaint cannot construct an enclosing DCS for another layer.
    if (tmux.route === 'wrapped' && (!single || hop.limit !== undefined)) {
      return {at, kind: 'unknown', source: 'tmux', tmux, needs: single ? 'payload-size' : 'composition'}
    }
    const kind = tmux.route === 'unavailable' ? 'blocked' : tmux.route
    return {at, kind, source: 'tmux', tmux}
  }
  if ('profile' in hop && hop.version !== 'unknown') {
    switch (operation) {
      case 'hyperlink': return hop.kind === 'tmux' && hop.hyperlinks
        ? {at, kind: 'native', effect: 'rewritten-id', source: 'F02'}
        : {at, kind: 'blocked', source: 'F02'}
      case 'text': return {at, kind: 'native', source: 'F03'}
    }
  }
  return {at, kind: 'unknown', source: 'unknown'}
}

// [LAW:domain-language] Input events and printable bytes do not require an output VT parser.
// A Windows bell needs processed output alone. Its OSC counterparts need both bits.
function writerBarrier(input: WriterFacts, operation: Operation) {
  const writer = input.vtOutput
  if (asksForReply(operation) && writer?.status === 'replay') return writer
  if (writer?.action !== 'literal') return
  if (operation === 'text' || operation.startsWith('text.') || operation === 'glyph' ||
      operation.startsWith('input.') || operation.endsWith('.event') || operation === 'notice.action' ||
      operation.startsWith('mouse.') && !operation.startsWith('mouse.mode.')) return
  if (operation === 'notice.bell' && writer.rule === 'vt.disabled') return
  return writer
}

type Outcome = 'delivered' | 'unknown' | 'blocked' | 'transformed' | 'answered' | 'consumed'
type Delivery = Readonly<{writer?: NonNullable<ReturnType<typeof writerBarrier>>['rule']; outcome: Outcome; at: number | 'formatter' | 'writer'; steps: readonly RouteStep[]}>
// [LAW:single-enforcer] An unknown span prevents attribution. A later known barrier still rules out delivery.
function walk(input: WriterFacts, operation: Operation, writer: ReturnType<typeof writerBarrier>, rules?: Rules): Delivery {
  const {path} = input
  const steps: RouteStep[] = []
  const finish = (outcome: Outcome, at: Delivery['at']) =>
    Object.freeze({outcome, at, steps: Object.freeze(steps), ...(writer && {writer: writer.rule})})
  if (writer && writer.status !== 'unknown') return finish('blocked', 'writer')
  const formatter = input.formatter[operation]
  if (formatter === 'escape' || formatter === 'strip') return finish('blocked', 'formatter')
  // Legacy blockedAt identifies a failed control sequence. It supplies no evidence about ordinary text.
  if (typeof path === 'object' && 'blockedAt' in path) {
    return finish(operation === 'text' ? 'unknown' : 'blocked', path.blockedAt)
  }
  const hops = typeof path === 'object' ? path.hops : []
  const end = typeof path === 'object' ? path.end : path === 'direct' ? 'display' : 'unknown'
  let gap: Delivery['at'] | undefined = writer ? 'writer' : formatter === 'unknown' ? 'formatter' : undefined
  for (const [at, hop] of hops.entries()) {
    const next = step(hop, at, operation, hops.length === 1 && end === 'display', rules)
    steps.push(Object.freeze(next))
    switch (next.kind) {
      case 'native':
      case 'wrapped': break
      case 'unknown': gap ??= at; break
      case 'blocked': return finish('blocked', at)
      case 'consumed':
        // [LAW:domain-language] An earlier gap obscures attribution, but the text cannot reach the far side.
        if (gap !== undefined) return finish('blocked', at)
        return finish('consumed', at)
      case 'answered':
      case 'transformed': return gap === undefined ? finish(next.kind, at) : finish('unknown', gap)
    }
  }
  if (end === 'unknown') {
    steps.push(Object.freeze({at: hops.length, kind: 'unknown', source: 'unknown'}))
    return finish('unknown', gap ?? hops.length)
  }
  if (gap !== undefined) return finish('unknown', gap)
  steps.push(Object.freeze({at: hops.length, kind: 'native', source: 'endpoint'}))
  return finish('delivered', hops.length)
}

// [LAW:domain-language] Delivery ends at the parser boundary. It cannot attest to activation or paint.
export function tracePath(input: WriterFacts, operation: Operation, rules?: Rules) {
  const alternatives: Operation[] = canSimplify(operation) ? ['underline.single', 'text']
    : operation === 'hyperlink' || operation === 'underline.single' ? ['text'] : []
  const candidates = alternatives.map(op => Object.freeze({operation: op, ...walk(input, op, writerBarrier(input, op), rules)}))
  return Object.freeze({operation, ...walk(input, operation, writerBarrier(input, operation), rules), alternatives: Object.freeze(candidates)})
}

// [LAW:domain-language] A saved reply still belongs to the layer that answered the query.
export function queryResponder(input: WriterFacts, operation: 'cursor.query' | 'palette.query') {
  const route = walk({...input, formatter: {}}, operation, undefined)
  return route.outcome === 'answered' && typeof route.at === 'number' ? route.at : undefined
}
