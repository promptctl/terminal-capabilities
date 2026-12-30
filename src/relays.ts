import {profileBinary} from './facts.js'
import {copyClient, type TmuxClient} from './tmux.js'
import {copyReply, type Reply} from './replies.js'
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
    if (kind === 'version' || kind === 'cursor') result.push(copyReply(reply))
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
    case 'unknown': return Object.freeze({kind, ...common})
    case 'tmux': {
      return Object.freeze({kind, ...common, client: copyClient(layer.client)})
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

// [LAW:one-source-of-truth] Resolve conflicting versions without rewriting either observation.
export function effectiveClient(layer: Extract<LayerObservation, {kind: 'tmux'}>): TmuxClient {
  const {client, version, replies} = layer
  const tokens = [client.version, version, latestIdentity(replies)].filter(v => v !== undefined)
    .map(v => parseVersion('tmux', v.replace(/^tmux /, '')).exact)
  const exact = tokens.every(v => v === tokens[0]) ? tokens[0] : undefined
  return {...client, version: exact ?? 'unknown'}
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
      const {version, binary, term, visible} = effectiveClient(layer)
      return version === '3.8a' && binary === profileBinary && visible === true &&
        (term === 'xterm-256color' || term === 'screen.xterm-256color')
    }
  }
}
