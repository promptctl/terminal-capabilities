// [LAW:types-are-the-program] Forks and backports are distinct from upstream points.
export const products = ['alacritty', 'tmux', 'vte', 'wezterm', 'xterm.js', 'screen'] as const
export type Product = typeof products[number]
export type Build = Readonly<{
  product: Product
  version?: string
  variant?: 'upstream' | 'fork' | 'backport' | 'unknown'
  binary?: string
}>

// [LAW:domain-language] A build hash is part of the identity, never a sortable patch number.
function exact(product: Product, token: string): string | undefined {
  switch (product) {
    case 'screen': return /^\d+\.\d{2}\.\d{2}$/.test(token) ? token : undefined
    case 'tmux': return /^(0|[1-9]\d*)\.(0|[1-9]\d*)[a-z]?$/.test(token) ? token : undefined
    case 'wezterm': return /^\d{8}-\d{6}-[0-9a-f]{8}$/.test(token) ? token : undefined
    case 'vte': {
      // [LAW:one-source-of-truth] E05 supplies both spellings. Preserve raw input outside this identity key.
      if (/^[1-9]\d{2,5}$/.test(token)) {
        const n = Number(token)
        return [Math.floor(n / 10000), Math.floor(n / 100) % 100, n % 100].join('.')
      }
      return /^(0|[1-9]\d?)\.(0|[1-9]\d?)\.(0|[1-9]\d?)$/.test(token) ? token : undefined
    }
    case 'alacritty':
    case 'xterm.js': return /^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$/.test(token) ? token : undefined
  }
}

export function parseVersion(product: Product, raw?: string) {
  if (raw !== undefined && typeof raw !== 'string') throw new TypeError('Expected a version string')
  return Object.freeze({product, raw, exact: raw === undefined ? undefined : exact(product, raw)})
}
