import {capture, detectScreen} from 'terminal-capabilities'
import {observe, facts} from './widget.mjs'

await observe(async ({open, send, dispose}) => {
  const {sc, rc, u7, smcup, rmcup} = facts.descriptions['xterm-256color']
  const cases = {}
  for (const variant of ['control', 'forced', 'occupied', 'unknown', 'free']) {
    await open()
    const initial = await send('HISTORY\r\nMAIN\r\n\r\n\r\n\r\n\r\n\x1b[1;2H' +
      (variant === 'free' ? '' : sc) + '\x1b[3;4H')
    const input = capture({output: {kind: 'browser'}, terminfo: {term: 'xterm-256color',
      status: 'found', origin: 'curses', values: {smcup, rmcup}}})
    const state = {buffer: 'main', saved: variant === 'free' ? 'free' : variant === 'unknown' ? undefined : 'occupied'}
    const {alternate} = detectScreen(input, state)
    const draw = variant === 'forced' || (variant !== 'control' && alternate.usable)
    const frame = await send(draw ? smcup+'ALT' : '')
    const final = await send(draw ? rmcup : '')
    const parent = await send((variant === 'free' ? '' : rc) + u7)
    cases[variant] = {initial, frame, final, parent, reason: alternate.reason, disposed: await dispose()}
  }
  return cases
})
