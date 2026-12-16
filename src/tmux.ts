import {catalogue, references} from './catalogue.js'
import {nativeProfile} from './facts.js'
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

export function copyClient(client: TmuxClient): TmuxClient {
  const {version, binary, term, features, request, visible, allowPassthrough} = client
  if (features !== undefined && typeof features !== 'string' && !Array.isArray(features)) {
    throw new TypeError('Expected a tmux client feature list')
  }
  if (request !== undefined && request !== 'default' && request !== 'hyperlinks') throw new TypeError('Invalid feature request')
  if (allowPassthrough !== undefined && !['unsupported', 'on', 'off', 'all'].includes(allowPassthrough)) {
    throw new TypeError('Invalid allow-passthrough readback')
  }
  const tokens = typeof features === 'string' ? features.split(',') : features && [...features]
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
function candidate(reason: string, match?: Lookup) {
  return Object.freeze({reason, support: match?.support ?? 'unknown', rules: references(match?.matches ?? [])})
}

export function tmuxLink(client: TmuxClient, rules = catalogue()) {
  const {version: raw, binary, term, visible, features, request, allowPassthrough: setting} = copyClient(client)
  const version = parseVersion('tmux', raw?.replace(/^tmux /, '')).exact
  const subject = {product: 'tmux', version: version ?? '', binary: binary ?? ''} as const

  function nativePath() {
    if (!Array.isArray(features) || !features.length || features.some(f => !/^[a-zA-Z0-9_-]+$/.test(f))) {
      return candidate('features.missing')
    }
    const featureActive = features.includes('hyperlinks')
    if (!featureActive && request === 'hyperlinks') return candidate('features.unconfirmed')
    // [LAW:domain-language] The E28c negative arm required a default request. E86 held the option fixed per pair.
    const profile = nativeProfile(version)
    const match = rules.lookup({...subject, profile, featureActive,
      ...(request !== undefined && {request}),
      ...(setting && setting !== 'all' && {setting})}, 'native.delivery')
    return candidate(match.matches.length ? 'features.measured' : 'native.unmeasured', match)
  }

  function wrappedPath() {
    if (setting !== 'unsupported' && setting !== 'off' && setting !== 'on') return candidate('gate.unmeasured')
    const match = rules.lookup({...subject, profile: 'M07.2', setting}, 'passthrough.delivery')
    return candidate(match.matches.length ? 'gate.' + setting : 'wrapped.unmeasured', match)
  }

  // [LAW:verifiable-goals] Only visible panes on the measured outer description were observed.
  const missing = !version ? 'version.unknown' : !binary ? 'binary.missing' : term !== 'xterm-256color'
    ? 'description.unmeasured' : visible !== true ? visible === false ? 'pane.hidden' : 'visibility.unknown' : undefined
  const native = missing ? candidate(missing) : nativePath()
  const wrapped = missing ? candidate(missing) : wrappedPath()
  const route = native.support === 'supported' ? 'native' : wrapped.support === 'supported' ? 'wrapped'
    : native.support === 'unsupported' && wrapped.support === 'unsupported' ? 'unavailable' : 'unknown'
  return Object.freeze({route, native, wrapped} as const)
}
