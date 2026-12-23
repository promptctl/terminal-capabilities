// STUB D12.1 · promptctl-navigation-57c.ifk · detectShellMarks
// Q15.1 · F39/F75, lifecycle.md. A pane can consume marks without updating the UI.
// [LAW:domain-language] Match observed marks and active handler registrations to
// navigation destinations. Identify the emitter independently of the receiving layer.
import type {LifecycleRequest} from './lifecycle.js'
import type {SessionSnapshot} from './session.js'
import type {Scope, Reasons} from './evidence.js'

export type Boundary = 'prompt' | 'command' | 'output' | 'end'
type Protocol = LifecycleRequest['protocol']
export type ShellFacts = Readonly<{
  scope: Scope
  owner: LifecycleRequest['owner']
  registrations: readonly Readonly<{protocol: Protocol; at: number; registration: number}>[]
  marks: readonly Readonly<{protocol: Protocol; boundary: Boundary; at: number; row: number}>[]
  stops: readonly Readonly<{registration: number; row: number}>[]
}>
export type ShellMarks = Readonly<{
  route: Readonly<{kind: 'use'; protocol: Protocol; at: number} | {kind: 'skip'}>
  reasons: Reasons<string>
}>
export type DetectShellMarks = (view: SessionSnapshot, facts: ShellFacts) => ShellMarks
// Compare direct and nested OSC 133/633, an absent integration and a pane consumer.
// An ordinary command observing a mark cannot assume the shell's authority.
