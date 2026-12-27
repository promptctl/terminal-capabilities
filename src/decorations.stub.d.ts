// STUB D12.3 · promptctl-navigation-57c.bdk · detectDecorations
// Q14.1/Q15.1 · C6.md E69/E69b and D6.4.md. Inspect OSC 7 independently of marks.
// [LAW:effects-at-boundaries] Keep the actual directory, title and decoration values
// with the runner. The session's appearance controller owns acquisition and recovery.
import type {SessionSnapshot} from './session.js'
import type {Surface, SavedAppearance, planAppearance} from './surfaces.js'
import type {LifecycleRequest, planLifecycle} from './lifecycle.js'
import type {Reasons, Scope} from './evidence.js'

type Decoration = Extract<Surface, 'title.set' | 'tab.colour' | 'badge' | 'session.status'>
export type SurfaceFacts = Readonly<{
  scope: Scope
  surface: 'pane' | 'window' | 'tab' | 'session' | 'view'
  handlers: readonly Readonly<{selector: string; registration: number}>[]
  ownership: 'exclusive' | 'inherited' | 'unknown'
  saved?: SavedAppearance
}>
export type DetectDecorations = (
  view: SessionSnapshot, surfaces: readonly SurfaceFacts[],
  shell: Readonly<{owner: LifecycleRequest['owner']; directoryGrant: 'allow' | 'deny' | 'unknown'}>
) => Readonly<{
  cwd: ReturnType<typeof planLifecycle>['cwd']
  evaluate(operation: Decoration): Readonly<{
    recipient?: Scope
    plan: ReturnType<typeof planAppearance>
    reasons: Reasons<string>
  }>
}>
// Contrast set, push/pop, reset and custom restore. Refuse directory disclosure,
// replace a handler and interrupt a nested title while preserving a newer shell title.
