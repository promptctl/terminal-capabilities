// [LAW:one-source-of-truth] Scoped observations, path declarations and style advice share one vocabulary.
export const shapes = ['underline.single', 'underline.double', 'underline.curly'] as const
export type Shape = typeof shapes[number]
export function isShape(op: string): op is Shape { return shapes.some(shape => shape === op) }
// [LAW:single-enforcer] Trace exactly the fallback the renderer may choose.
export function canSimplify(operation: string) {
  return operation === 'underline.dotted' || operation === 'underline.dashed' ||
    isShape(operation) && operation !== 'underline.single'
}
// [LAW:one-source-of-truth] The same operations enter both route and endpoint lookup.
export const lineControls = ['underline.colour', 'underline.colour.reset', 'underline.reset', 'style.reset'] as const
export type LineOperation = Shape | typeof lineControls[number]
export function isLine(op: string): op is LineOperation {
  return isShape(op) || lineControls.some(control => control === op)
}
// [LAW:one-source-of-truth] SGR 22 clears both intensities on every measured path.
export const resetOf = {bold: 'intensity.reset', faint: 'intensity.reset', italic: 'italic.reset',
  inverse: 'inverse.reset', strike: 'strike.reset', overline: 'overline.reset'} as const
export type Emphasis = keyof typeof resetOf
export type SelectiveReset = typeof resetOf[Emphasis]
export function selective() {
  return [...Object.keys(resetOf) as Emphasis[], ...new Set(Object.values(resetOf))]
}
export function isSelective(op: string): op is Emphasis | SelectiveReset {
  return Object.hasOwn(resetOf, op) || Object.values(resetOf).some(key => key === op)
}

export type RoutedStyle = LineOperation | Emphasis | SelectiveReset | 'colour.basic' | 'colour.indexed'
export function routedStyle(operation: string): operation is RoutedStyle {
  return isLine(operation) || isSelective(operation) || operation === 'colour.basic' || operation === 'colour.indexed'
}
export function attributes() {
  return [...selective(),
    ...shapes, 'underline.dotted', 'underline.dashed',
    ...lineControls] as const
}
export type Attribute = ReturnType<typeof attributes>[number]
export function colourEncoding(operation: ReturnType<typeof operations>[number]) {
  return operation.startsWith('colour.')
}

// [LAW:domain-language] A visible span needs text delivery. Its independent cleanup sequences do not.
export function carriesText(operation: ReturnType<typeof operations>[number]) {
  return operation === 'text' || operation === 'colour' || colourEncoding(operation) || operation === 'glyph' || operation === 'hyperlink' ||
    attributes().some(op => op === operation && !op.endsWith('.reset'))
}

export const palette = ['palette.query', 'palette.set', 'palette.reset', 'palette.push', 'palette.pop'] as const
export const screen = ['cursor.absolute', 'cursor.relative', 'cursor.hide', 'cursor.save',
  'erase.line', 'erase.display', 'margins.set', 'scroll.index', 'scroll.up', 'scroll.down', 'wrap.disable', 'screen.alternate'] as const
export type ScreenOperation = typeof screen[number]
const mouse = ['mouse.press', 'mouse.move', 'mouse.drag', 'mouse.release', 'mouse.wheel', 'mouse.modifier',
  'mouse.reserved', 'mouse.encoding.legacy', 'mouse.encoding.sgr', 'mouse.coordinates.cell', 'mouse.coordinates.pixel',
  'mouse.mode.1000.enable', 'mouse.mode.1000.restore',
  'mouse.mode.1002.enable', 'mouse.mode.1002.restore',
  'mouse.mode.1003.enable', 'mouse.mode.1003.restore',
  'mouse.mode.1006.enable', 'mouse.mode.1006.restore',
  'mouse.mode.1016.enable', 'mouse.mode.1016.restore'] as const
export const previews = ['image.sixel', 'image.kitty.inline', 'image.kitty.file', 'image.kitty.shared',
  'image.iterm.single', 'image.iterm.multipart'] as const
export const kittyFeatures = ['image.kitty.delete', 'image.kitty.frames', 'image.kitty.animation', 'image.kitty.composition',
  'image.kitty.placeholders'] as const
const selections = ['clipboard.52.clipboard.write', 'clipboard.52.primary.write',
  'clipboard.52.clipboard.read', 'clipboard.52.primary.read', 'clipboard.5522.clipboard.write',
  'clipboard.5522.primary.write', 'clipboard.5522.clipboard.read', 'clipboard.5522.primary.read'] as const
// [LAW:one-source-of-truth] A required reply is inherent to a read even if the caller omits it.
export function asksForReply(operation: ReturnType<typeof operations>[number]) {
  return operation.endsWith('.query') || operation.endsWith('.read')
}

export function operations() {
  return ['hyperlink', 'clipboard.write', 'colour', 'motion', 'glyph', 'input.raw', 'input.line',
    'text', 'cursor.query', 'prompt.mark', 'image', ...attributes(), ...previews, ...selections, ...kittyFeatures,
    'image.kitty.place', 'image.kitty.scroll', 'image.iterm.cells', 'image.iterm.pixels', 'image.sixel.scroll',
    ...palette, ...screen, ...mouse,
    'screen.main', 'cursor.restore', 'cursor.show', 'margins.reset', 'wrap.enable',
    'frame.open', 'frame.close', 'frame.paint', 'paste.enable', 'paste.disable', 'paste.event',
    'focus.enable', 'focus.disable', 'focus.event',
    'colour.basic', 'colour.indexed', 'colour.rgb', 'text.decode', 'text.glyph', 'text.shaping',
    'text.bidi', 'text.selection', 'text.copy', 'shell.133', 'shell.633', 'shell.cwd',
    'progress.update', 'progress.clear', 'notice.9', 'notice.99', 'notice.777', 'notice.bell',
    'notice.action', 'notice.close', 'title.set', 'title.push', 'title.pop', 'title.reset',
    'tab.colour', 'badge', 'session.status', 'cursor.shape', 'cursor.colour', 'cursor.reset',
    'pointer.set', 'pointer.push', 'pointer.pop', 'pointer.reset'] as const
}
