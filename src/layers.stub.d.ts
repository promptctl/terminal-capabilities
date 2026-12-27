// STUB D9.1 · promptctl-multi-client-b9b.b3u · detectDelivery
// F05/F08/F32/F70 · D2.1.md, D2.2.md and C8.md. Input order is process to display.
// [LAW:domain-language] A local platform, remote PTY, pane and display may each be
// a different subject. Preserve every unknown hop and bind replies to their own origin.
import type {Target, Operation, Reasons, Support} from './evidence.js'
import type {Reply} from './replies.js'
import type {TmuxClient} from './tmux.js'
import type {Path, tracePath} from './routes.js'
import type {Build} from './versions.js'

export type LayerObservation = Readonly<{
  version?: string
  limit?: number
  replies?: readonly Reply[]
} & (
  | {kind: 'tmux'; client: TmuxClient}
  | {kind: 'screen'; passthrough?: boolean}
  | {kind: 'zellij'; settings: Readonly<Record<string, string>>}
  | {kind: 'ssh'; remotePty?: boolean; remotePlatform?: string}
  | {kind: 'unknown'}
)>
export type Destination = Readonly<{
  writer: Target & {path?: never}
  localPlatform?: string
  layers: readonly LayerObservation[]
  display?: Readonly<{build?: Build; replies?: readonly Reply[]}>
}>
export type Delivery = Readonly<{
  path: Path
  trace: ReturnType<typeof tracePath>
  endpoint: Support
  responder: number | 'display' | 'unknown'
  reasons: Reasons<string>
}>
export type DetectDelivery = (destination: Destination, operation: Operation) => Delivery
// Extend routes.ts for measured hop kinds. Contrast reversed orders, missing build,
// stale TERM and pane-local answers. Observe outer bytes separately from the reply.
