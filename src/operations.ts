// [LAW:one-source-of-truth] Scoped observations, path declarations and style advice share one vocabulary.
export const attributes = ['bold', 'faint', 'italic', 'inverse', 'strike', 'overline',
  'underline.single', 'underline.double', 'underline.curly', 'underline.dotted', 'underline.dashed',
  'underline.colour', 'underline.colour.reset', 'underline.reset'] as const
export type Attribute = typeof attributes[number]
export const palette = ['palette.query', 'palette.set', 'palette.reset', 'palette.push', 'palette.pop'] as const
export function operations() {
  return ['hyperlink', 'clipboard.write', 'colour', 'motion', 'glyph', 'input.raw',
    'text', 'cursor.query', 'prompt.mark', 'image', ...attributes, ...palette,
    'colour.basic', 'colour.indexed', 'colour.rgb', 'text.decode', 'text.glyph', 'text.shaping',
    'text.bidi', 'text.selection', 'text.copy'] as const
}
