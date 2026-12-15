// [LAW:effects-at-boundaries] Development renderers return bytes and leave the writer to the caller.
export function underline(style, text) {
  const code = {single: '4', double: '4:2', curly: '4:3'}[style]
  if (!code) throw new TypeError('Unknown underline style')
  return '\x1b[' + code + 'm' + text + '\x1b[24m'
}

export function hyperlink(target, text) {
  return '\x1b]8;;' + target + '\x1b\\' + text + '\x1b]8;;\x1b\\'
}
