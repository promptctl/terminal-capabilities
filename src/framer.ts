import {frameLimit} from './replies.js'

export type Offer = (frame: Uint8Array) => boolean
const pasteStart = '\x1b[200~'
const pasteEnd = '\x1b[201~'

// [LAW:effects-at-boundaries] One host owns the byte stream and decides when ambiguity expires.
export function createFramer(offer: Offer, release: (bytes: Uint8Array) => void) {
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
    if (String.fromCharCode(...bytes) === pasteStart) paste = true
    if (paste || !offer(bytes)) release(bytes)
  }

  function feed(chunk: Uint8Array) {
    for (const byte of chunk) {
      if (paste) {
        closing = byte === pasteEnd.charCodeAt(closing) ? closing + 1 : byte === 27 ? 1 : 0
        if (closing === pasteEnd.length) {
          paste = false
          closing = 0
        }
        release(Uint8Array.of(byte))
        continue
      }
      if (!string && byte === 27) {
        flush()
        pending.push(byte)
        continue
      }
      if (!pending.length && !overflow) {
        release(Uint8Array.of(byte))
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
  }
  return Object.freeze({feed, flush, get pending() { return pending.length }, get pasting() { return paste }})
}
