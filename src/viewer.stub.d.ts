// STUB D10.3 · promptctl-preview-5x1.1t5 · createViewer
// W9 · C5.md and kitty-scroll.md E73d. Re-evaluate transfer and placement on the
// current D8.6 view after scroll, resize or a change of display at identical dimensions.
import type {Connection} from './connection.stub.js'
import type {ImageCandidate, SelectTransfer} from './image-transfer.stub.js'
import type {GraphicsObservation} from './graphics.stub.js'
import type {Scope, Reasons} from './evidence.js'

export type Tile = Readonly<{row: number; column: number; columns: number; rows: number}>
export type PreviewPlan = Readonly<{
  scope: Scope
  transfer: ReturnType<SelectTransfer>
  action: Readonly<{kind: 'place' | 'repaint'; bounds: Tile; index: number} | {kind: 'text' | 'skip'}>
  reasons: Reasons<string>
  current(): boolean
}>
// [LAW:effects-at-boundaries] Only accepted placements need removal on the original display.
export type CreateViewer = (connection: Connection) => Readonly<{
  plan(observed: GraphicsObservation, candidates: readonly ImageCandidate[], target: Tile): PreviewPlan
  placed(plan: PreviewPlan): void
  remove(): Readonly<{kind: 'remove'; scope: Scope} | {kind: 'skip'; reasons: Reasons<string>}>
  close(): void
}>
// Inspect actual bounds and post-removal pixels. A text fallback needs a usable writer,
// and cannot trigger a download. Check native and embedded receivers separately.
