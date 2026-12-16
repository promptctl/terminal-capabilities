export type Scope = Readonly<{target: string; generation: number; recipient: string}>
export type Support = 'supported' | 'unsupported' | 'unknown' | 'conflict'

// [LAW:parse-dont-validate] Turn untrusted JavaScript inputs into owned, immutable facts.
export function copyScope({target, generation, recipient}: Scope): Scope {
  if (typeof target !== 'string' || !target || typeof recipient !== 'string' || !recipient || !Number.isSafeInteger(generation) || generation < 0) {
    throw new TypeError('A scope needs a target, recipient and non-negative generation')
  }
  return Object.freeze({target, generation, recipient})
}

export function sameScope(a: Scope, b: Scope): boolean {
  return a.target === b.target && a.generation === b.generation && a.recipient === b.recipient
}

export function supportOf(positive: boolean, negative: boolean): Support {
  if (positive) return negative ? 'conflict' : 'supported'
  return negative ? 'unsupported' : 'unknown'
}
