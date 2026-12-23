// STUB D8.6 · promptctl-input-owner-fjg.e8w · connectTerminal and readCapability
// W1/W2 · C8.md, D7.3.md and D14.3.md E151. Both calls use the same passive selector.
// [LAW:one-way-deps] Selectors consume immutable views. A connection owns session lifetime,
// borrows the D8.2 dispatcher and LiveLayout, and leaves scheduling with the host.
import type {SessionSnapshot, createSession} from './session.js'
import type {LiveLayout, Layout} from './layout.js'
import type {Target, Reasons} from './evidence.js'
import type {Dispatcher} from './dispatcher.stub.js'

export type TerminalView = Readonly<{
  session: SessionSnapshot
  layout?: Layout
  systemAppearance?: 'dark' | 'light' | 'unknown'
}>
export type CapabilityAnswer<T> = Readonly<{
  status: 'available' | 'unsupported' | 'denied' | 'unavailable-now' | 'unknown' | 'conflict'
  result: T
  reasons: Reasons<string>
}>
// Library-supplied selectors derive status and reasons. Extra host facts may change
// independently of session state, for example when a widget replaces a handler.
export type CapabilitySelector<T> = Readonly<{
  select(view: TerminalView): CapabilityAnswer<T>
  subscribeFacts?(changed: () => void): () => void
}>
export type ReadCapability = <T>(target: Target, select: CapabilitySelector<T>) => CapabilityAnswer<T>
export type Connection = Readonly<{
  current(): TerminalView
  read<T>(select: CapabilitySelector<T>): CapabilityAnswer<T>
  subscribe<T>(select: CapabilitySelector<T>, notify: (value: CapabilityAnswer<T>) => void): () => void
  probe: ReturnType<typeof createSession>['probe']
  invalidate: ReturnType<typeof createSession>['invalidate']
  update(target: Target, systemAppearance?: TerminalView['systemAppearance']): void
  suspend(): void
  resume(target: Target): void
  close(): void
}>
export type ConnectTerminal = (target: Target, host?: Readonly<{
  dispatcher?: Dispatcher
  layout?: LiveLayout
  systemAppearance?: TerminalView['systemAppearance']
}>) => Connection
// First answer without I/O. Validate stream pairing before explicit refinement.
// Compare two independent subscriptions through changed mode, link provider, formatter
// and OS preference at fixed size. Retire stale replies and report only affected changes.
