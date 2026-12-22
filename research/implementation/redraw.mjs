import {capture, detectScreen} from 'terminal-capabilities'
import {observe, facts} from './widget.mjs'

await observe(async ({open, send, dispose}) => {
  const cases = {}
  for (const variant of ['normal','cancel','hidden','hiddenCancel','missing','noShow','inherited','pipe','blocked','occupied']) {
    await open()
    const values = {...facts.descriptions['xterm-256color']}
    const hidden = variant.startsWith('hidden')
    const initial = await send('HISTORY\r\nMAIN\r\n\r\n\r\n\r\n\r\n\x1b[3;4H' +
      (hidden ? values.civis : '') + (variant === 'inherited' ? values.smcup+'PARENT' : ''))
    if (variant === 'missing') delete values.rmcup
    if (variant === 'noShow') delete values.cnorm
    const input = capture({output: {kind: variant === 'pipe' ? 'pipe' : 'browser'},
      formatter: variant === 'blocked' ? {'screen.main': 'strip'} : {},
      terminfo: {term: 'xterm-256color', origin: 'curses', status: 'found', values}})
    const plan = detectScreen(input, {buffer: initial.screen === 'normal' ? 'main' : 'alternate',
      cursor: initial.hidden ? 'hidden' : 'visible', saved: variant === 'occupied' ? 'occupied' : 'free'})
    const {absolute, relative, line, display, hide, save, alternate, position} = plan
    const row = cases[variant] = {initial, alternate: alternate.reason, hide: hide.reason, save: save.reason,
      query: position.query.selected, absolute: absolute.usable, inspected: await send('')}
    const entered = alternate.usable && save.usable && absolute.usable && line.usable && display.usable &&
      relative.down.usable && relative.right.usable
    try {
      if (entered) {
        row.enter = await send(values.smcup + (hide.usable ? values.civis : '') + '\x1b[2;3HA')
        row.move = await send('\x1b[2B\x1b[3CB' + (position.query.usable ? values.u7 : ''))
        row.saved = await send(values.sc + '\x1b[1;1HX' + values.rc + 'C')
        row.line = await send('\x1b[4;7H' + values.el)
        row.marker = await send('\x1b[2;1H' + values.ed + 'ALT')
        if (variant.toLowerCase().includes('cancel')) throw Error('interrupt')
      }
    } catch (error) {
      if (error.message !== 'interrupt') throw error
      row.interrupted = true
    } finally {
      row.final = await send(entered ? (hide.usable ? values.cnorm : '') + values.rmcup : '')
      row.next = await send('NEXT')
      row.disposed = await dispose()
    }
  }
  return cases
})
