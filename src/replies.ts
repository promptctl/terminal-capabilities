type Named = Readonly<{kind: 'capability'; name: string}>
type Advertisement = Named & Readonly<
  | {status: 'present' | 'refused'}
  | {status: 'value'; valueHex: string}
>
const windows = {pixels: 14, cellPixels: 16, cells: 18} as const
export type WindowMeasure = keyof typeof windows
type WindowQuery = Readonly<{kind: 'window'; measure: WindowMeasure}>
type WindowReport = WindowQuery & Readonly<{width: number; height: number}>
function windowMeasure(value: WindowMeasure) { return typeof value === 'string' && Object.hasOwn(windows, value) }
export type RGB = readonly [string, string, string]

// [LAW:single-enforcer] Scale each reported component using its own hexadecimal precision.
export function channel(hex: string) {
  return parseInt(hex, 16) / (16 ** hex.length - 1)
}

// [LAW:single-enforcer] Queries, saved entries and host observations use the same index and channel domain.
export function paletteIndex(index: number) {
  return Number.isInteger(index) && index >= 0 && index <= 255
}

export function copyRGB(rgb: RGB): RGB {
  if (!Array.isArray(rgb) || rgb.length !== 3) throw new TypeError('Expected three components')
  const components = [rgb[0], rgb[1], rgb[2]] as const
  if (components.some(c => typeof c !== 'string' || !/^[0-9a-f]{1,4}$/i.test(c))) {
    throw new TypeError('Invalid hexadecimal component')
  }
  return Object.freeze(components)
}

export type Query =
  | Named
  | WindowQuery
  | Readonly<{kind: 'version' | 'attributes' | 'keyboard' | 'cursor'}>
  | Readonly<{kind: 'mode'; mode: number}>
  | Readonly<{kind: 'palette'; index: number}>
  | Readonly<{kind: 'colour'; selector: 10 | 11}>
  | Readonly<{kind: 'image'; id: number}>

export const statuses = ['unrecognised', 'set', 'reset', 'permanent-set', 'permanent-reset'] as const
export type Reply =
  | Advertisement
  | WindowReport
  | Readonly<{kind: 'version'; identity: string}>
  | Readonly<{kind: 'attributes'; codes: readonly number[]}>
  | Readonly<{kind: 'keyboard'; flags: number}>
  | Readonly<{kind: 'cursor'; row: number; column: number}>
  | Readonly<{kind: 'mode'; mode: number; status: typeof statuses[number]}>
  | Readonly<{kind: 'palette'; index: number; rgb: RGB}>
  | Readonly<{kind: 'colour'; selector: 10 | 11; rgb: RGB}>
  | Readonly<{kind: 'image'; id: number; result: 'ok' | 'error'; code: string}>

// [LAW:one-source-of-truth] Both input adapters use the same per-candidate budget registered in B3.
export const frameLimit = 512

// [LAW:single-enforcer] Retain zero pixel reports as received. They supply no usable extent.
export function copyWindow({measure, width, height}: WindowReport): WindowReport | undefined {
  if (windowMeasure(measure) && [width, height].every(n =>
    Number.isSafeInteger(n) && (measure === 'cells' ? n > 0 : n >= 0))) {
    return Object.freeze({kind: 'window', measure, width, height})
  }
  return
}

// [LAW:single-enforcer] Budget the echoed name in the reply, including DCS, status, +r and ST.
function named(name: string) {
  return typeof name === 'string' && 7 + 2 * name.length <= frameLimit && /^[!-~]+$/.test(name)
}

// [LAW:parse-dont-validate] A bare positive and an explicitly empty byte string differ.
export function copyCapability({name, status, valueHex}: {
  name: string; status: Advertisement['status']; valueHex?: string | undefined
}): Advertisement | undefined {
  if (!named(name)) return
  if ((status === 'present' || status === 'refused') && valueHex === undefined) {
    return Object.freeze({kind: 'capability', name, status})
  }
  if (status === 'value' && typeof valueHex === 'string' &&
      8 + 2 * name.length + valueHex.length <= frameLimit && /^(?:[\da-fA-F]{2})*$/.test(valueHex)) {
    return Object.freeze({kind: 'capability', name, status, valueHex})
  }
  return
}

// [LAW:single-enforcer] The selector that identifies interest also defines which claims can collide.
export function replyKey(query: Query): string {
  switch (query.kind) {
    case 'window':
      if (windowMeasure(query.measure)) return 'window/' + query.measure
      break
    case 'capability':
      if (named(query.name)) return 'capability/' + query.name
      break
    case 'version':
    case 'attributes':
    case 'keyboard':
    case 'cursor': return query.kind
    case 'mode':
      if (Number.isInteger(query.mode) && query.mode >= 1 && query.mode <= 65535) return 'mode/' + query.mode
      break
    case 'palette':
      if (paletteIndex(query.index)) return 'palette/' + query.index
      break
    case 'colour':
      if (query.selector === 10 || query.selector === 11) return 'colour/' + query.selector
      break
    case 'image':
      if (Number.isInteger(query.id) && query.id >= 1 && query.id <= 0xffffffff) return 'image/' + query.id
  }
  throw new TypeError('Invalid query selector')
}

// [LAW:parse-dont-validate] Match entire seven-bit frames. Never decode the surrounding user input.
export function decodeHex(encoded: string) {
  return encoded.replace(/../g, pair => String.fromCharCode(parseInt(pair, 16)))
}

export function parseReply(frame: Uint8Array): Reply | undefined {
  if (frame.length > frameLimit || frame[0] !== 27) return
  const text = String.fromCharCode(...frame)
  const report = /^\x1b\[(\d);(\d{1,5});(\d{1,5})t$/.exec(text)
  if (report) {
    const measure = (Object.keys(windows) as WindowMeasure[]).find(key => windows[key] === 10 + Number(report[1]))
    return measure && copyWindow({kind: 'window', measure, height: +report[2]!, width: +report[3]!})
  }
  const capability = /^\x1bP([01])\+r((?:[\da-fA-F]{2})+)(?:=(.*))?\x1b\\$/.exec(text)
  if (capability) {
    const echo = capability[2]!, valueHex = capability[3]
    const name = decodeHex(echo)
    const status = capability[1] === '0' ? 'refused' : valueHex === undefined ? 'present' : 'value'
    return copyCapability({name, status, valueHex})
  }
  const version = /^\x1bP>\|([ -~]{1,256})\x1b\\$/.exec(text)
  if (version) return Object.freeze({kind: 'version', identity: version[1]!})
  const attrs = /^\x1b\[\?(\d{1,5}(?:;\d{1,5}){0,63})c$/.exec(text)
  if (attrs) return Object.freeze({kind: 'attributes', codes: Object.freeze(attrs[1]!.split(';').map(Number))})
  const mode = /^\x1b\[\?(\d{1,5});([0-4])\$y$/.exec(text)
  if (mode && +mode[1]! > 0 && +mode[1]! <= 65535) {
    return Object.freeze({kind: 'mode', mode: +mode[1]!, status: statuses[+mode[2]!]!})
  }
  const cursor = /^\x1b\[(\d{1,5});(\d{1,5})R$/.exec(text)
  if (cursor && +cursor[1]! && +cursor[2]!) {
    return Object.freeze({kind: 'cursor', row: +cursor[1]!, column: +cursor[2]!})
  }
  const keyboard = /^\x1b\[\?(\d{1,5})u$/.exec(text)
  if (keyboard) return Object.freeze({kind: 'keyboard', flags: +keyboard[1]!})
  const colour = /^\x1b\](10|11|4;(0|[1-9]\d{0,2}));rgb:([\da-f]{1,4})\/([\da-f]{1,4})\/([\da-f]{1,4})(?:\x07|\x1b\\)$/i.exec(text)
  if (colour) {
    const rgb = Object.freeze([colour[3]!, colour[4]!, colour[5]!] as const)
    if (colour[2] === undefined) return Object.freeze({kind: 'colour', selector: colour[1] === '10' ? 10 : 11, rgb})
    const index = Number(colour[2])
    if (paletteIndex(index)) return Object.freeze({kind: 'palette', index, rgb})
  }
  const image = /^\x1b_Gi=(\d{1,10});(OK|E[A-Z0-9_]+:[ -~]+)\x1b\\$/.exec(text)
  if (image && +image[1]! > 0 && +image[1]! <= 0xffffffff) {
    const code = image[2]!.split(':')[0]!
    return Object.freeze({kind: 'image', id: +image[1]!, result: code === 'OK' ? 'ok' : 'error', code})
  }
  return
}

export function matchReply(query: Query, frame: Uint8Array) {
  const key = replyKey(query)
  const reply = parseReply(frame)
  if (!reply) return Object.freeze({kind: 'unclaimed', reason: 'no-complete-reply'} as const)
  if (replyKey(reply) !== key) return Object.freeze({kind: 'unclaimed', reason: 'different-query'} as const)
  return Object.freeze({kind: 'matched', key, reply} as const)
}

// [LAW:domain-language] A single request cannot append a fence with a separate reply owner.
export function queryBytes(query: Query): Uint8Array {
  replyKey(query)
  function encode() {
    switch (query.kind) {
      case 'window': return '\x1b[' + windows[query.measure] + 't'
      case 'capability': return '\x1bP+q' + Array.from(query.name, c => c.charCodeAt(0).toString(16)).join('') + '\x1b\\'
      case 'attributes': return '\x1b[c'
      case 'version': return '\x1b[>0q'
      case 'cursor': return '\x1b[6n'
      case 'keyboard': return '\x1b[?u'
      case 'mode': return '\x1b[?' + query.mode + '$p'
      case 'palette': return '\x1b]4;' + query.index + ';?\x1b\\'
      case 'colour': return '\x1b]' + query.selector + ';?\x07'
      case 'image': return '\x1b_Gi=' + query.id + ',s=1,v=1,a=q,t=d,f=24;AAAA\x1b\\'
    }
  }
  return Uint8Array.from(encode(), c => c.charCodeAt(0))
}

// [LAW:parse-dont-validate] Copy caller-owned lists and keep only fields belonging to the observation.
export function copyReply(reply: Reply): Reply {
  const positive = (v: number) => Number.isSafeInteger(v) && v > 0
  const {kind} = reply
  switch (kind) {
    case 'window': {
      const saved = copyWindow(reply)
      if (saved) return saved
      break
    }
    case 'capability': {
      const saved = copyCapability(reply)
      if (saved) return saved
      break
    }
    case 'version': {
      const {identity} = reply
      if (typeof identity !== 'string' || !identity) break
      return Object.freeze({kind: 'version', identity})
    }
    case 'attributes': {
      const {codes} = reply
      if (!Array.isArray(codes)) break
      const values = [...codes]
      if (!values.length || !values.every(n => positive(n) || n === 0)) break
      return Object.freeze({kind, codes: Object.freeze(values)})
    }
    case 'mode': {
      const {mode, status} = reply
      if (!statuses.includes(status)) break
      return Object.freeze({kind, mode, status})
    }
    case 'keyboard': {
      const {flags} = reply
      if (!(positive(flags) || flags === 0)) break
      return Object.freeze({kind, flags})
    }
    case 'cursor': {
      const {row, column} = reply
      if (!positive(row) || !positive(column)) break
      return Object.freeze({kind, row, column})
    }
    case 'colour': return Object.freeze({kind, selector: reply.selector, rgb: copyRGB(reply.rgb)})
    case 'palette': return Object.freeze({kind, index: reply.index, rgb: copyRGB(reply.rgb)})
    case 'image': {
      const {code, id, result} = reply
      if (typeof code !== 'string' || !(result === 'ok' && code === 'OK' ||
        result === 'error' && /^E[A-Z0-9_]+$/.test(code))) break
      return Object.freeze({kind, id, result, code})
    }
  }
  throw new TypeError('Invalid terminal observation')
}
