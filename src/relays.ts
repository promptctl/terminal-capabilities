import {profileBinary} from './facts.js'
import {copyClient, type TmuxClient} from './tmux.js'
import {copyRGB, type Reply} from './replies.js'
import {parseVersion} from './versions.js'

export type LayerObservation = Readonly<{
  version?: string
  limit?: number
  /** Responses already attributed to this layer on this attachment. */
  replies?: readonly Reply[]
} & (
  | {kind: 'tmux'; client: TmuxClient}
  | {kind: 'screen'; binary?: string; term?: string; passthrough?: boolean}
  | {kind: 'zellij'; binary?: string; settings: Readonly<Record<string, string>>}
  | {kind: 'ssh'; implementation?: string; remotePty?: boolean; remotePlatform?: string}
  | {kind: 'unknown'}
)>

// [LAW:effects-at-boundaries] Retain only the reports and settings used by these rules.
export function reports(replies: readonly Reply[] = []) {
  const result: Reply[] = []
  for (const reply of replies) {
    const {kind} = reply
    if (kind === 'version') result.push(Object.freeze({kind, identity: reply.identity}))
    if (kind === 'cursor') result.push(Object.freeze({kind, row: reply.row, column: reply.column}))
    if (kind === 'palette') result.push(Object.freeze({kind, index: reply.index, rgb: copyRGB(reply.rgb)}))
  }
  return Object.freeze(result)
}

export function latestIdentity(replies: readonly Reply[] | undefined) {
  let latest: string | undefined
  for (const r of replies ?? []) if (r.kind === 'version') latest = r.identity
  return latest
}

export function copyLayer(layer: LayerObservation): LayerObservation {
  const {kind, limit, version, replies} = layer
  if (limit !== undefined && (!Number.isSafeInteger(limit) || limit < 0)) throw new TypeError('Invalid envelope limit')
  const common = {...(typeof version === 'string' && {version}), ...(limit !== undefined && {limit}),
    ...(replies && {replies: reports(replies)})}
  switch (kind) {
    case 'unknown': return Object.freeze({kind})
    case 'tmux': {
      const client = copyClient(layer.client)
      // F05. An incompatible current report prevents reusing an older client match.
      const report = latestIdentity(common.replies)
      const versions = [client.version, common.version, report].filter(v => v !== undefined)
        .map(v => parseVersion('tmux', v.replace(/^tmux /, '')).exact)
      const exact = versions.every(v => v === versions[0]) ? versions[0] : undefined
      const effective = versions.length ? Object.freeze({...client, version: exact ?? 'unknown'}) : client
      return Object.freeze({kind, ...common, client: effective})
    }
    case 'screen': {
      const {binary, term, passthrough} = layer
      return Object.freeze({kind, ...common, ...(typeof binary === 'string' && {binary}),
        ...(typeof term === 'string' && {term}), ...(typeof passthrough === 'boolean' && {passthrough})})
    }
    case 'zellij': {
      const {binary, settings: {pane_frames}} = layer
      const settings = Object.freeze(typeof pane_frames === 'string' ? {pane_frames} : {})
      return Object.freeze({kind, ...common, ...(typeof binary === 'string' && {binary}), settings})
    }
    case 'ssh': {
      const {implementation, remotePty, remotePlatform} = layer
      return Object.freeze({kind, ...common, ...(typeof implementation === 'string' && {implementation}),
        ...(typeof remotePty === 'boolean' && {remotePty}), ...(typeof remotePlatform === 'string' && {remotePlatform})})
    }
  }
}

// [LAW:verifiable-goals] E27 and E158c bound these matches to observed builds and effective settings.
export function measured(layer: LayerObservation) {
  switch (layer.kind) {
    case 'unknown': return false
    case 'ssh': return layer.implementation === 'AsyncSSH' && layer.version === '2.24.2' && layer.remotePty !== undefined
    case 'zellij': return layer.version === '0.46.1' && layer.settings.pane_frames === 'false' &&
      layer.binary === '75db45eacedeb7cb09bd37654f04345fb8817e399e6197b08998e69e4a7e7c0e'
    case 'screen': return layer.version === '4.00.03' &&
      layer.binary === '62f72353da838904561822411b16470aaceb48e8b097bc98d07b534705e4e5a5'
    case 'tmux': {
      const {version, binary, term, visible} = layer.client
      return version === '3.8a' && binary === profileBinary && visible === true &&
        (term === 'xterm-256color' || term === 'screen.xterm-256color')
    }
  }
}
