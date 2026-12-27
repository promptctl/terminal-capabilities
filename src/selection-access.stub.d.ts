// STUB D13.1 · promptctl-selections-s2j.2c7 · detectClipboard
// Q11.1 · F37/F79–80, C7.md E75–76. Evaluate protocol, provider, selection and
// direction separately. Reuse tmuxClipboard for the pane gate and planClipboard for policy.
import type {ClipboardRequest, tmuxClipboard} from './clipboard.js'
import type {Reasons, Scope, Support} from './evidence.js'
import type {SessionSnapshot} from './session.js'

type Direction = ClipboardRequest['direction']
export type Selection<D extends Direction = Direction> = Readonly<{
  provider: 'pane' | 'external'
  selection: ClipboardRequest['selection']
  direction: D
}>
export type SelectionProvider = Readonly<{
  scope: Scope
  registration: number
  provider: Selection['provider']
  protocol: ClipboardRequest['protocol']
  grants: readonly Readonly<{selection: Selection['selection']; direction: Selection['direction']; grant: 'allow' | 'deny'}>[]
}>
export type ClipboardAccess<D extends Direction = Direction> = Readonly<{
  request: Selection<D>
  candidates: readonly Readonly<{
    scope: Scope
    registration: number
    protocol: ClipboardRequest['protocol']
    support: Support
    grant: 'allow' | 'deny' | 'unknown'
    route: ReturnType<typeof tmuxClipboard>
    reasons: Reasons<string>
  }>[]
  reasons: Reasons<string>
}>
// [LAW:effects-at-boundaries] Inventory and permission changes do not require reading data.
export type DetectClipboard = <D extends Direction>(
  view: SessionSnapshot, request: Selection<D>, providers: readonly SelectionProvider[],
  tmux?: Readonly<{setting: Parameters<typeof tmuxClipboard>[0]; ms: Parameters<typeof tmuxClipboard>[1]}>
) => ClipboardAccess<D>
// Check pane-only copy vs external write, missing provider, denied read and a stale grant.
// Verify exactly which disposable provider changed and count reads during detection.
