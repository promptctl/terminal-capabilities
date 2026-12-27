// STUB D8.2 · promptctl-input-owner-fjg.ht4 · createDispatcher
// F06/F45/F57/F69 · C8.md E65. One long-lived adapter per host input stream.
// [LAW:single-enforcer] Feed createFramer once. It offers complete frames to the coordinator's
// current claim. All unclaimed bytes, including pasted reply lookalikes, go to release once.
import type {createCoordinator, ProbeHost} from './coordinator.js'
import type {createFramer} from './framer.js'
import type {LiveLayout} from './layout.js'

export type DispatchHost = Omit<ProbeHost, 'claim'> & Readonly<{
  release(bytes: Uint8Array): void
  layout?: LiveLayout
}>
export type Dispatcher = Pick<ReturnType<typeof createFramer>, 'feed' | 'flush' | 'pending' | 'pasting'> &
  Readonly<{
    owner: ReturnType<typeof createCoordinator>
    handoff(release: DispatchHost['release']): void
    close(): void
  }>
export type CreateDispatcher = (host: DispatchHost) => Dispatcher
// Register before write.begin can trigger a reply. Recheck readiness at commit.
// Keep unresolved shapes across handoff. Cancel one of two subscribers during a split
// reply and then change readers. Expose pending input without closing the host reader.
