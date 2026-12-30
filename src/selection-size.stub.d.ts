// STUB D13.2 · promptctl-selections-s2j.9c0 · measureClipboard
// Q11.1 · C7.md E75. Apply protocol and selection framing to the source byte count,
// then pass FrameSize to measureEnvelope in audience.ts for the ordered wrapper and escaping costs.
// [LAW:effects-at-boundaries] No selection value, encoded frame or OS path crosses this API.
import type {ClipboardAccess} from './selection-access.stub.js'
import type {SessionSnapshot} from './session.js'
import type {Reasons} from './evidence.js'
import type {planClipboard} from './clipboard.js'

export type ClipboardSize = Readonly<{
  sourceBytes: number
  candidates: readonly Readonly<{
    index: number
    capacity: number | 'unknown'
    encodedBytes: number
    plan: ReturnType<typeof planClipboard>
    reasons: Reasons<string>
  }>[]
  choice: Readonly<{kind: 'write'; index: number} | {kind: 'skip'; reasons: Reasons<string>}>
}>
export type MeasureClipboard = (
  view: SessionSnapshot, access: ClipboardAccess<'write'>, sourceBytes: number
) => ClipboardSize
// Report capacity in original bytes. Test exact fit, one byte over, uncertain limits
// and a permitted wrapped route with the ordinary write denied. Never infer a grant from fit.
