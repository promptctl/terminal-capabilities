// STUB D12.4 · promptctl-navigation-57c.3ix · detectIndicator
// Q14.1 · C6.md E70 and D6.4.md. Refresh on focus, handler and D8.6 client changes.
// [LAW:one-source-of-truth] Extend appearance.ts for missing subjects. Use its existing
// ownership and handoff rules for each operation, with planAppearance for recovery.
import type {SurfaceFacts} from './decorations.stub.js'
import type {SessionSnapshot} from './session.js'
import type {planAppearance} from './surfaces.js'
import type {Reasons, Support} from './evidence.js'

export type Indicator = Readonly<
  | {operation: 'cursor.shape'; shape: 'block' | 'beam' | 'underline'}
  | {operation: 'cursor.colour'}
  | {operation: 'pointer.set'; shape: string}
>
export type DetectIndicator = (
  view: SessionSnapshot, surface: SurfaceFacts, request: Indicator,
  focus: 'focused' | 'blurred' | 'unknown',
  observations: readonly Readonly<{
    indicator: Indicator
    observer: 'cell-pixels' | 'css' | 'native-pointer'
    scope: SurfaceFacts['scope']
    result: 'changed' | 'unchanged' | 'inconclusive'
  }>[]
) => Readonly<{
  support: Support
  observed: 'cell-pixels' | 'css' | 'native-pointer' | 'unobserved'
  plan: ReturnType<typeof planAppearance>
  reasons: Reasons<string>
}>
// Measure shape and colour separately. CSS alone cannot verify an OS pointer.
// Exercise stack loss, a missing handler and same-size replacement mid-override.
// Verify the original custom state or the newer owner's choice at the next editor.
