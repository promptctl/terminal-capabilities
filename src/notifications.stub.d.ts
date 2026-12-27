// STUB D11.3 · promptctl-attention-xkx.nd2 · detectAttention
// Q12.2 · C6.md E68. Match requested interactions to BEL, OSC 9, 99 or 777.
// [LAW:domain-language] A handler invocation can establish an event. Audible or visible
// output, replacement, activation and dismissal each need their own observation.
import type {Handlers} from './progress-handler.stub.js'
import type {AttentionRequest, planAttention} from './surfaces.js'
import type {SessionSnapshot} from './session.js'
import type {Reasons, Support} from './evidence.js'

type Effect = 'event' | 'audible' | 'visible' | 'present' | 'replace' | 'activate' | 'dismiss'
export type AttentionIntent = Readonly<
  | {kind: 'bell'; effect: 'event' | 'audible' | 'visible'}
  | {kind: 'notice'; required: readonly ('replace' | 'activate' | 'dismiss')[]}
>
export type DetectAttention = (
  view: SessionSnapshot, handlers: Handlers, intent: AttentionIntent,
  channel: Pick<AttentionRequest, 'recipients' | 'returnPath'> & Readonly<{
    permission: 'allow' | 'deny' | 'unknown'
    observations: readonly Readonly<{registration: number; effect: Effect; count: number}>[]
  }>
) => Readonly<{
  effects: Readonly<Record<Effect, Support>>
  candidates: readonly ReturnType<typeof planAttention>[]
  action: Readonly<{kind: 'use'; protocol: AttentionRequest['protocol']} | {kind: 'skip'}>
  reasons: Reasons<string>
}>
// Inspection emits nothing. Keep IDs with the application. Compare a replaced handler,
// a broadcast, a lost callback and a failed dismissal against a single recipient.
