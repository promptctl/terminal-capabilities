// STUB D8.4 · promptctl-input-owner-fjg.w3m · createPicker
// F25/F47/F67 · C3.md E63. Observe 2004 and 1004 separately on the controlling terminal.
// [LAW:effects-at-boundaries] D8.2 owns framing and paste exclusion. Deliver events from
// the host loop. Track successful transitions so exit never disables an inherited mode.
import type {planMode} from './interaction.js'
import type {SessionSnapshot} from './session.js'
import type {selectInput} from './input.js'
import type {Reasons} from './evidence.js'

export type PickerEvent = 'paste-start' | 'paste-end' | 'focus-gained' | 'focus-lost'
type Mode = 1004 | 2004
type PickerState = Readonly<{
  input: ReturnType<typeof selectInput>
  modes: Readonly<Record<Mode, ReturnType<typeof planMode>>>
  events: Readonly<Record<PickerEvent, 'observed' | 'filtered' | 'unknown'>>
  restore: readonly Mode[]
  reasons: Reasons<string>
}>
export type CreatePicker = (view: SessionSnapshot) => Readonly<{
  current(): PickerState
  observe(trial: Readonly<{stimulus: PickerEvent; callbacks: readonly PickerEvent[]}>): void
  report(mode: Mode, change: 'enable' | 'disable', result: 'accepted' | 'failed' | 'uncertain'): void
  suspend(): PickerState
  resume(view: SessionSnapshot): PickerState
  exit(): PickerState
}>
// Challenge a mid-paste query lookalike and lost focus event with both pipes occupied.
// Compare the selected row, the raw successor paste and the line zsh actually accepts.
