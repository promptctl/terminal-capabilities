import {capture} from '../chrome.mjs'

await capture(import.meta.url, 'Q11.1', 'M11.1', 'clipboard', page => page.evaluate(async () => {
  const results = []
  for (const policy of ['both', 'write-only', 'read-only', 'neither', 'empty',
                         'unavailable', 'unsupported', 'filtered']) {
    for (const operation of ['read', 'write']) {
      const term = new Terminal({cols: 64, rows: 4})
      const target = document.createElement('section')
      document.body.append(target)
      term.open(target)
      const sample = crypto.getRandomValues(new Uint32Array(4)).join('-')
      const initial = policy === 'empty' ? '' : crypto.getRandomValues(new Uint32Array(4)).join('-')
      let selection = initial
      const events = []
      const responses = []
      const decision = op => {
        if (policy === 'unavailable') return 'missing'
        if (policy === 'neither' || (policy.endsWith('-only') && policy !== op + '-only')) return 'denied'
        return 'allowed'
      }
      const provider = {
        readText(type) {
          events.push(['read', type, decision('read')])
          return decision('read') === 'allowed' ? selection : ''
        },
        writeText(type, value) {
          events.push(['write', type, decision('write')])
          if (decision('write') === 'allowed') selection = value
        },
      }
      // An unavailable provider terminates at the adapter. Never fall through to the browser default.
      if (policy !== 'unsupported') term.loadAddon(new ClipboardAddon.ClipboardAddon(undefined, provider))
      term.onData(bytes => {
        if (bytes === '\x1b[1;2R') responses.push('cursor')
        else if (bytes === '\x1b]52;c;\x07') responses.push('empty')
        else if (bytes === '\x1b]52;c;' + btoa(initial) + '\x07') responses.push('seed')
        else throw new Error('unclassified response')
      })
      const frame = '\x1b]52;c;' + (operation === 'read' ? '?' : btoa(sample)) + '\x07'
      const start = performance.now()
      await write(term, (policy === 'filtered' ? '' : frame) + 'X\x1b[6n')
      await painted()
      const row = {policy, operation, events, responses, elapsed_ms: performance.now() - start,
        provider: selection === sample ? 'updated' : selection === initial ? 'unchanged' : 'unexpected',
        marker: term.buffer.active.getLine(0).translateToString(true)}
      selection = ''
      term.dispose()
      row.cleared = selection.length === 0 && !target.querySelector('.xterm')
      target.remove()
      results.push(row)
    }
  }
  return {results}
}))
