// STUB D8.3 · promptctl-input-owner-fjg.7f2 · detectFrameWindow
// F22–24/F64 · C3.md E60. Feed this decision to the D14 renderer and D8.2 readiness.
// [LAW:effects-at-boundaries] The scheduler owns begin/end writes on the selected sink.
// A set mode can be inherited. Only an accepted local open creates a close obligation.
import type {planMode} from './interaction.js'
import type {SessionSnapshot} from './session.js'
import type {FramePlan} from './frame.js'
import type {Readiness} from './coordinator.js'
import type {Reasons} from './evidence.js'

export type DetectFrameWindow = (
  view: SessionSnapshot, frame: FramePlan, readiness: Readiness,
  owner: 'caller' | 'inherited' | 'none' | 'unknown'
) => Readonly<{
  mode: ReturnType<typeof planMode>
  update: 'pair' | 'preserve' | 'close-owned' | 'unsynchronised'
  probe: 'eligible' | 'defer' | 'decline'
  reasons: Reasons<string>
}>
// Distinguish mode 2026, the responding hop and observed paint. Time first paint,
// probe commit and reply independently. Interrupt with close unavailable and keep input live.
