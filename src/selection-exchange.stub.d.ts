// STUB D13.3 · promptctl-selections-s2j.7cm · createClipboardExchange
// W12 · C7.md E76. One explicit user operation uses the D8.6 connection and its
// D8.2 host dispatcher. Recheck the live registration, grant and D13.2 fit at commit.
// [LAW:effects-at-boundaries] The editor matches and handles private data. Send only
// metadata to clipboardOutcome. Keep unclaimed input available to the host.
import type {Connection} from './connection.stub.js'
import type {ClipboardAccess, SelectionProvider} from './selection-access.stub.js'
import type {SelectionResponse, clipboardOutcome} from './clipboard.js'
import type {Reasons} from './evidence.js'

type Exchange = Readonly<{
  commit(): Readonly<
    | {kind: 'send'; registration: number; protocol: SelectionProvider['protocol']; route: 'native' | 'consumed' | 'wrapped'}
    | {kind: 'skip'; reasons: Reasons<string>}
  >
  offer(status: SelectionResponse): boolean
  cancel(): void
  result: Promise<Readonly<{
    outcome: 'unattempted' | Exclude<ReturnType<typeof clipboardOutcome>, 'pass-through'>
    reasons: Reasons<string>
  }>>
}>
export type CreateClipboardExchange = (connection: Connection) => Readonly<{
  update(providers: readonly SelectionProvider[]): void
  start(request: Readonly<
    | {access: ClipboardAccess<'read'>; sourceBytes?: never}
    | {access: ClipboardAccess<'write'>; sourceBytes: number}
  >): Exchange
  close(): void
}>
// Bind offers to the original exchange and retain unresolved reply ambiguity. A replacement
// at the same size or grant revocation retires eligibility. Exercise empty, denied, late,
// unattempted and successful cases. Count one private handoff and no lost normal key.
