// STUB D10.4 · promptctl-preview-5x1.jjj · detectAnimation
// Q10.1 · kitty-scroll.md E73d only demonstrates static scroll and removal.
// Register new trials for frame progression, composition and placeholder anchoring.
import type {Graphics} from './graphics.stub.js'
import type {PreviewPlan} from './viewer.stub.js'
import type {kittyFeatures} from './operations.js'
import type {Reasons} from './evidence.js'

type Feature = Exclude<typeof kittyFeatures[number], 'image.kitty.delete'>
// [LAW:composability] Refine the viewer's placement. Preserve its static or text fallback.
export type DetectAnimation = (
  graphics: Graphics, placement: PreviewPlan, required: readonly Feature[]
) => Readonly<{
  features: Readonly<Record<Feature, ReturnType<Graphics['check']>>>
  action: 'animate' | 'static' | 'text' | 'skip'
  reasons: Reasons<string>
}>
// Observe two distinct frames, interrupt composition, scroll placeholder cells, then
// remove the tile. A transfer acknowledgement cannot establish animation.
