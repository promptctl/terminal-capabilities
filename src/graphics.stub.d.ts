// STUB D10.1 · promptctl-preview-5x1.cl4 · detectGraphics
// Q10.1 · C5.md E72–74, kitty-scroll.md. Attribute DA1 and kitty image replies through
// SessionSnapshot.read. Inspect build, widget handlers and D9 routes for each operation.
import type {SessionSnapshot} from './session.js'
import type {Scope, Operation} from './evidence.js'
import type {effect} from './decision.js'

type ImageOperation = Extract<Operation, `image.${string}`>
export type GraphicsObservation = Readonly<{
  scope: Scope
  handlers: readonly string[]
  trials: readonly Readonly<{
    operation: ImageOperation
    observer: 'decoder' | 'pixels' | 'transfer' | 'assembler'
    result: 'observed' | 'missing' | 'inconclusive'
  }>[]
}>
// [LAW:domain-language] Support for transport, placement, scrolling and deletion can differ.
export type Graphics = Readonly<{
  scope: Scope
  check(operation: ImageOperation): ReturnType<typeof effect>
}>
export type DetectGraphics = (view: SessionSnapshot, observations: GraphicsObservation) => Graphics
// Check dropped Sixel despite DA1, silent placement, unknown multipart assembly and
// post-scroll pixels. Keep additional animation claims unknown until D10.4 has evidence.
