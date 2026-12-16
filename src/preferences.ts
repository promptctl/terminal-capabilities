// [LAW:domain-language] A requested encoding and a minimum depth are different preferences.
export type Depth = 'basic' | 'indexed' | 'rgb'
export type ColourChoice = 'auto' | 'never' | 'minimum' | Depth
export type ColourIntent = Readonly<{source: 'call' | 'flag' | 'config' | 'host'; value: ColourChoice}>
export type Resolver = (env: Readonly<Record<string, string | undefined>>) => ColourChoice | undefined

// [LAW:one-source-of-truth] This order and the exact tokens implement design-docs/06-policy.md.
const sources = ['NO_COLOR', 'FORCE_COLOR', 'CLICOLOR_FORCE', 'CLICOLOR'] as const
type Convention = typeof sources[number]

function convention(key: Convention, value: string): ColourChoice | undefined {
  switch (key) {
    case 'NO_COLOR': return value ? 'never' : undefined
    case 'FORCE_COLOR':
      switch (value) {
        case '0': case 'false': return 'never'
        case '1': return 'basic'
        case '2': return 'indexed'
        case '3': return 'rgb'
        case '': case 'true': return 'minimum'
        default: return undefined
      }
    case 'CLICOLOR_FORCE': return value && value !== '0' && value !== 'false' ? 'minimum' : undefined
    case 'CLICOLOR': return value === '0' || value === 'false' ? 'never' : undefined
  }
}

export function preferences(env: Parameters<Resolver>[0], explicit?: ColourIntent, resolve?: Resolver) {
  // [LAW:single-enforcer] Explicit auto wins here too. The host resolver runs once per capture.
  const custom = explicit ? undefined : resolve?.(env)
  const value = explicit ? explicit.value : custom
  const supplied = explicit?.source
  if (explicit && (!supplied || !['call', 'flag', 'config', 'host'].includes(supplied))) throw new TypeError('Invalid colour source')
  if ((explicit || value !== undefined) && !['auto', 'never', 'basic', 'indexed', 'rgb', 'minimum'].includes(value!)) {
    throw new TypeError('Invalid colour preference')
  }
  let requested = value
  let source: ColourIntent['source'] | Convention | 'automatic' = supplied ?? (value ? 'host' : 'automatic')
  const suppressed: Convention[] = []
  let malformed = false
  for (const key of sources) {
    const token = env[key]
    if (token === undefined) continue
    const candidate = convention(key, token)
    if (!candidate) {
      if (key === 'FORCE_COLOR') malformed = true
    } else if (requested !== undefined) suppressed.push(key)
    else {
      requested = candidate
      source = key
    }
  }
  const token = env.CLICOLOR
  const unrecognisedCli = !!token && !/^(?:false|true|[0-9]+)$/.test(token)
  return Object.freeze({requested: requested ?? 'auto', source, malformed, unrecognisedCli, suppressed: Object.freeze(suppressed)})
}
