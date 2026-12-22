import {isSelective, isShape, type RoutedStyle} from './operations.js'
import {catalogue, references} from './catalogue.js'
import {methods, nativeProfile, profileBinary} from './facts.js'
import {parseVersion} from './versions.js'

// [LAW:domain-language] A request and a per-client feature readback are independent observations.
export type TmuxClient = Readonly<{
  version?: string
  binary?: string
  term?: string
  features?: string | readonly string[]
  request?: 'default' | 'hyperlinks'
  visible?: boolean
  allowPassthrough?: 'unsupported' | 'off' | 'on' | 'all'
}>

// [LAW:single-enforcer] A known closed gate always defeats a positive forwarding inference.
export function tmuxGate(setting: 'on' | 'off' | 'all' | 'unknown', visible: boolean | 'unknown') {
  switch (setting) {
    case 'all': return 'open'
    case 'off': return 'gate.off'
    case 'unknown': return 'gate.unknown'
    case 'on': return visible === 'unknown' ? 'visibility.unknown' : visible ? 'open' : 'hidden'
  }
}

// [LAW:parse-dont-validate] Preserve absent facts while normalizing actual feature records once.
export function copyClient(client: TmuxClient) {
  const {version, binary, term, features, request, visible, allowPassthrough} = client
  if (features !== undefined && typeof features !== 'string' && !Array.isArray(features)) {
    throw new TypeError('Expected a tmux client feature list')
  }
  if (request !== undefined && request !== 'default' && request !== 'hyperlinks') throw new TypeError('Invalid feature request')
  if (allowPassthrough !== undefined && !['unsupported', 'on', 'off', 'all'].includes(allowPassthrough)) {
    throw new TypeError('Invalid allow-passthrough readback')
  }
  // [LAW:parse-dont-validate] An explicit empty inventory differs from a missing observation.
  const tokens = features === '' ? [] : typeof features === 'string' ? features.split(',') : features && [...features]
  if (tokens && !tokens.every(t => typeof t === 'string')) {
    throw new TypeError('Expected a tmux client feature list')
  }
  return Object.freeze({
    ...(typeof version === 'string' && {version}), ...(typeof binary === 'string' && {binary}),
    ...(typeof term === 'string' && {term}), ...(tokens && {features: Object.freeze(tokens)}),
    ...(request !== undefined && {request}), ...(typeof visible === 'boolean' && {visible}),
    ...(allowPassthrough !== undefined && {allowPassthrough})
  })
}

type Rules = ReturnType<typeof catalogue>
type Lookup = ReturnType<Rules['lookup']>

// [LAW:one-source-of-truth] Keep both candidates. Another client may need the less preferred one.
function candidate(reason: string, match?: Lookup, support = match?.support ?? 'unknown') {
  const withdrawn = match?.withdrawn ?? references([])
  return Object.freeze({reason: withdrawn.length && !match?.matches.length ? 'rule.withdrawn' : reason,
    support, rules: references(match?.matches ?? []), withdrawn})
}

function measuredClient(client: TmuxClient) {
  const {version: raw, binary, term, visible, features, request, allowPassthrough: setting} = copyClient(client)
  const version = parseVersion('tmux', raw?.replace(/^tmux /, '')).exact
  const subject = {product: 'tmux', version: version ?? '', binary: binary ?? ''} as const

  // [LAW:verifiable-goals] Only visible panes on the measured outer description were observed.
  const missing = !version ? 'version.unknown' : !binary ? 'binary.missing' : term !== 'xterm-256color'
    ? 'description.unmeasured' : visible !== true ? visible === false ? 'pane.hidden' : 'visibility.unknown' : undefined
  const effective = Array.isArray(features) && features.every(f => /^[a-zA-Z0-9_-]+$/.test(f))
    ? features : undefined
  return {subject, version, request, setting, visible, features: effective, missing}
}

// [LAW:single-enforcer] E04 names the measured client. Both inputs resolve the same rule and withdrawals.
export function measuredLine(client: TmuxClient | {kind: 'tmux'; profile: 'E04'; version: string; usstyle: boolean}
  | {kind: 'screen'; profile: 'E04'; version: string},
  operation: RoutedStyle, rules = catalogue()) {
  if ('profile' in client && client.kind === 'screen') {
    return lineResult(rules.lookup({product: 'screen', version: client.version, profile: client.profile}, operation))
  }
  const {subject, features, missing} = measuredClient('profile' in client
    ? {version: client.version, binary: profileBinary, visible: true, term: 'xterm-256color',
      features: client.usstyle ? ['usstyle'] : []} : client)
  if (missing || !features) return lineResult(undefined, missing ?? 'features.missing')
  const profile = isSelective(operation) ? methods.nested : isShape(operation) ? methods.shape : operation.startsWith('underline.') ? methods.tint : methods.span
  return lineResult(rules.lookup({...subject, profile, featureActive: features.includes('usstyle')}, operation))
}

function lineResult(match?: Lookup, reason = match?.matches.length ? 'features.measured' : 'native.unmeasured') {
  const effect = match?.effect
  return Object.freeze({...candidate(reason, match),
    effect: effect === 'stored-white' || effect === 'hidden-retains-colour' ? undefined : effect})
}

export function tmuxLink(client: TmuxClient, rules = catalogue()) {
  const {subject, version, features, request, setting, visible, missing} = measuredClient(client)
  function nativePath() {
    if (!features) return candidate('features.missing')
    const featureActive = features.includes('hyperlinks')
    // [LAW:domain-language] The E28c negative arm required a default request. E86 held the option fixed per pair.
    const profile = nativeProfile(version)
    const match = rules.lookup({...subject, profile, featureActive,
      ...(request !== undefined && {request}),
      ...(setting && setting !== 'all' && {setting})}, 'native.delivery')
    if (!match.matches.length && !featureActive && request === 'hyperlinks') return candidate('features.unconfirmed', match)
    return candidate(match.matches.length ? 'features.measured' : 'native.unmeasured', match)
  }

  function wrappedPath() {
    if (setting !== 'unsupported' && setting !== 'off' && setting !== 'on') return candidate('gate.unmeasured')
    const match = rules.lookup({...subject, profile: 'M07.2', setting}, 'passthrough.delivery')
    // [LAW:domain-language] 3.2a has no option. Only its measured implicit forwarding is usable.
    if (setting !== 'unsupported' && tmuxGate(setting, visible ?? 'unknown') !== 'open' && match.support === 'supported') {
      return candidate('gate.off', match, 'unknown')
    }
    return candidate(match.matches.length ? 'gate.' + setting : 'wrapped.unmeasured', match)
  }

  const native = missing ? candidate(missing) : nativePath()
  const wrapped = missing ? candidate(missing) : wrappedPath()
  const route = native.support === 'supported' ? 'native' : wrapped.support === 'supported' ? 'wrapped'
    : native.support === 'unsupported' && wrapped.support === 'unsupported' ? 'unavailable' : 'unknown'
  return Object.freeze({route, native, wrapped} as const)
}
