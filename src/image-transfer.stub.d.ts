// STUB D10.2 · promptctl-preview-5x1.fzd · selectTransfer
// F40/F78 · C5.md E74. Check every frame after D9.2 escaping and framing, including
// multipart headers and final assembly. Feed per-candidate constraints into planPreview.
import type {FrameSize} from './delivery.stub.js'
import type {Graphics} from './graphics.stub.js'
import type {Preview, planPreview} from './preview.js'
import type {Capture, Reasons} from './evidence.js'

// [LAW:effects-at-boundaries] The viewer retains files and bytes. An SSH sender's
// reference may be meaningless in the receiver's namespace even with a transfer grant.
export type ImageCandidate = Readonly<{
  frames: readonly [FrameSize, ...FrameSize[]]
} & (
  | {operation: 'image.sixel'; scrolling?: boolean}
  | {operation: 'image.kitty.inline'}
  | {operation: 'image.kitty.file' | 'image.kitty.shared'
      namespace: 'shared' | 'local-only' | 'unknown'; grant: 'allow' | 'deny' | 'unknown'}
  | {operation: 'image.iterm.single' | 'image.iterm.multipart'; sizing: 'cells' | 'pixels'}
)>
export type SelectTransfer = (
  input: Capture, graphics: Graphics, candidates: readonly ImageCandidate[]
) => Readonly<{
  candidates: readonly Readonly<{index: number; preview?: Preview; reasons: Reasons<string>}>[]
  plan: ReturnType<typeof planPreview>
}>
// Check exact fit and one byte over after wrapping. Count actual transfers separately.
