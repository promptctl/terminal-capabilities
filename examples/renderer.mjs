// A host-owned VT encoder for this example's measured controls and trusted labels.
import {planFrame} from 'terminal-capabilities'

const codes = {bold: 1, faint: 2, italic: 3, inverse: 7, strike: 9, overline: 53,
  'intensity.reset': 22, 'italic.reset': 23, 'inverse.reset': 27, 'strike.reset': 29, 'overline.reset': 55,
  'underline.single': 4, 'underline.double': '4:2', 'underline.curly': '4:3', 'underline.reset': 24, 'style.reset': 0}
const sgr = op => op ? '\x1b[' + codes[op] + 'm' : ''
const cup = row => '\x1b[' + row + ';1H'
const margins = ({top,bottom}) => '\x1b[' + top + ';' + bottom + 'r'
const link = uri => '\x1b]8;;' + uri + '\x1b\\'

function encode(frame) {
  const {prefix, label, address, span, marks, url, theme} = frame
  const linked = url && span.link.kind === 'use' && span.link.route.every(step => step.kind === 'native')
  const light = theme.variant === 'light'
  const foreground = {basic: light ? '34' : '36', indexed: light ? '38;5;21' : '38;5;51',
    rgb: light ? '38;2;0;0;255' : '38;2;0;255;255'}
  const ink = span.foreground ? '\x1b[' + foreground[span.foreground] + 'm' : ''
  const decorated = linked ? link(url) + label + link('') : label
  return prefix + sgr(span.begin) + ink + sgr(span.underline) + marks.open.map(sgr).join('') +
    decorated + marks.close.map(sgr).join('') + sgr(span.reset) + address
}

// send(index, bytes, step, frame) writes to the original attachment and resolves on acceptance.
// The caller serializes updates. Return the writer to its append position before a plain diagnostic.
export async function draw(outputs, request, send) {
  const frame = planFrame(outputs, request)
  if (frame.kind === 'decline') return {frame, painted: false}
  const {action, index} = frame
  const body = encode(frame)
  const write = (bytes, step) => send(index, bytes, step, frame)
  if (action.kind === 'append') {
    await write(body + '\r\n', 'append')
    return {frame, painted: true}
  }
  const partial = action.kind === 'partial'
  const open = partial ? '\x1b7' + margins(action.scroll) : '\x1b[?1049h'
  // A refused write owns no state. The host handles any partially accepted batch.
  await write(open, 'enter')
  try {
    if (!frame.current()) return {frame, painted: false}
    const move = partial
      ? cup(action.scroll.row) + (action.scroll.direction === 'up' ? '\x1b[M' : '\x1bM') +
        cup(action.paint) + '\x1b[K'
      : cup(1) + '\x1b[J'
    await write(move + body, 'paint')
    return {frame, painted: true}
  } finally {
    // DECSTBM without parameters restores full margins at the current size, even after a resize.
    await write(partial ? '\x1b[r\x1b8' : '\x1b[?1049l', 'leave')
  }
}

export const diagnostic = {label: '中Ω', url: 'https://a', attributes: ['bold'], active: [],
  symbol: {text: '✓', ascii: '!'}, mode: {top: 2, bottom: 5, direction: 'up'}}
