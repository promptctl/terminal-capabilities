// STUB D12.2 · promptctl-navigation-57c.w1x · trackCommands
// W11 · F75, lifecycle.md E71. Derive planLifecycle's emitter from nested events.
// [LAW:no-ambient-temporal-coupling] Bind boundaries to their command and current
// integration. A replacement or interruption retires the old emitter before reuse.
import type {Connection} from './connection.stub.js'
import type {Boundary, ShellFacts} from './shell-marks.stub.js'
import type {planLifecycle} from './lifecycle.js'
import type {Reasons} from './evidence.js'

export type CommandEvent = Readonly<
  | {kind: 'start-shell' | 'integration'; shell: string; facts: ShellFacts}
  | {kind: 'leave-shell' | 'interrupt'; shell: string}
  | {kind: Exclude<Boundary, 'end'>; shell: string; command: string}
  | {kind: 'end'; shell: string; command: string; status?: number}
>
export type TrackCommands = (connection: Connection) => Readonly<{
  accept(event: CommandEvent): Readonly<{
    boundary?: Boundary
    marks?: ReturnType<typeof planLifecycle>['marks']
    reasons: Reasons<string>
  }>
  close(): void
}>
// Observe one previous/next stop per command, exit 7 vs missing status, duplicate
// startup hooks, a removed integration and the returning outer prompt.
