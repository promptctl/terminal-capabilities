import {frameLimit} from './replies.js'

export type PickerEvent = 'paste-start' | 'paste-end' | 'focus-gained' | 'focus-lost'
export type Release = (bytes: Uint8Array, event?: PickerEvent) => void
export type Offer = (frame: Uint8Array) => boolean
const pasteStart = '\x1b[200~'
const pasteEnd = '\x1b[201~'

// [LAW:effects-at-boundaries] One host owns the byte stream and decides when ambiguity expires.
export function createFramer(offer: Offer, release: Release) {
  let pending: number[] = []
  let paste = false, closing = 0
  let string: 'osc' | 'other' | undefined
  let escape = false, overflow = false

  function drain() {
    const bytes = Uint8Array.from(pending)
    pending = []
    return bytes
  }

  function flush() {
    string = undefined
    escape = overflow = false
    if (pending.length) release(drain())
  }

  function finish() {
    const discard = overflow
    string = undefined
    escape = overflow = false
    const bytes = drain()
    if (discard || !bytes.length) return
    const text = String.fromCharCode(...bytes)
    if (text === pasteStart) paste = true
    // [LAW:effects-at-boundaries] A declining consumer cannot alter the host's retained input.
    if (paste) release(bytes, 'paste-start')
    else if (!offer(bytes.slice())) {
      if (text === '\x1b[I') release(bytes, 'focus-gained')
      else if (text === '\x1b[O') release(bytes, 'focus-lost')
      else release(bytes)
    }
  }

  function feed(chunk: Uint8Array) {
    // [LAW:carrying-cost] Forward ordinary input and large pastes as spans, without a callback per byte.
    let start = 0
    function forward(end: number, event?: PickerEvent) {
      if (start < end) release(chunk.subarray(start, end), event)
      start = end
    }
    for (let i = 0; i < chunk.length; ++i) {
      const byte = chunk[i]!
      if (paste) {
        closing = byte === pasteEnd.charCodeAt(closing) ? closing + 1 : byte === 27 ? 1 : 0
        if (closing === pasteEnd.length) {
          paste = false
          closing = 0
          forward(i + 1, 'paste-end')
        }
        continue
      }
      if (!pending.length && !overflow && byte !== 27) continue
      forward(i)
      start = i + 1
      if (!string && byte === 27) {
        flush()
        pending.push(byte)
        continue
      }
      if (pending.length === frameLimit) {
        overflow = true
        release(drain())
      }
      if (overflow) release(Uint8Array.of(byte))
      else pending.push(byte)
      if (string) {
        // [LAW:domain-language] An overlong string stays opaque to the next ST, including embedded CSI.
        if ((escape && byte === 92) || (string === 'osc' && byte === 7)) finish()
        else if (byte === 24 || byte === 26) flush()
        else escape = byte === 27
      } else if (pending.length === 2) {
        if (byte === 93) string = 'osc'
        else if (byte === 80 || byte === 95 || byte === 94 || byte === 88) string = 'other'
        else if (byte !== 91) flush()
      } else if (byte >= 64 && byte <= 126) finish()
      else if (byte < 32 || byte > 126) flush()
    }
    forward(chunk.length)
  }
  return Object.freeze({feed, flush, get pending() { return pending.length }, get pasting() { return paste }})
}
