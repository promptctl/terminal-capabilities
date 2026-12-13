import {readFileSync} from 'node:fs'
import {isDeepStrictEqual} from 'node:util'

// [LAW:effects-at-boundaries] Replay derives findings from the record and has no collection effects.
const path = process.argv[2]
if (!path) throw new Error('usage: node replay.mjs <E05.json>')
const evidence = JSON.parse(readFileSync(path, 'utf8'))
const expectedRows = [
  'baseline', 'stdout-redirected', 'no-color', 'no-color-force-2', 'force-color-0',
  'force-color-empty', 'clicolor-0', 'ci-false', 'term-dumb', 'term-xterm-only',
  'vte-5000', 'vte-0.50.0', 'wezterm', 'tmux-colorterm', 'stderr-redirected', 'both-redirected',
]
const baselineHints = {TERM: 'xterm-256color', TERM_PROGRAM: 'iTerm.app', TERM_PROGRAM_VERSION: '3.5.0'}
const expectedInputs = [
  baselineHints,
  baselineHints,
  {...baselineHints, NO_COLOR: '1'},
  {...baselineHints, NO_COLOR: '1', FORCE_COLOR: '2'},
  {...baselineHints, FORCE_COLOR: '0'},
  {...baselineHints, FORCE_COLOR: ''},
  {...baselineHints, CLICOLOR: '0'},
  {...baselineHints, CI: 'false'},
  {TERM: 'dumb'},
  {TERM: 'xterm-256color'},
  {TERM: 'xterm-256color', VTE_VERSION: '5000'},
  {TERM: 'xterm-256color', VTE_VERSION: '0.50.0'},
  {TERM: 'xterm-256color', TERM_PROGRAM: 'WezTerm', TERM_PROGRAM_VERSION: '0-unstable-2025-02-09'},
  {TERM: 'screen-256color', TMUX: '/test,123,0', COLORTERM: 'truecolor'},
  baselineHints,
  baselineHints,
]
const expectedStdio = [
  ['devnull', 'pty', 'pty'], ['devnull', 'devnull', 'pty'],
  ...Array.from({length: 12}, () => ['devnull', 'pty', 'pty']),
  ['devnull', 'pty', 'devnull'], ['devnull', 'devnull', 'devnull'],
]
const fail = (message) => { throw new Error(`invalid M04.1 record, ${message}`) }
if (evidence.question !== 'Q04.1' || evidence.method !== 'M04.1') fail('identity mismatch')
if (JSON.stringify(evidence.rows.map(({id}) => id)) !== JSON.stringify(expectedRows)) fail('row list or order mismatch')
const resolution = evidence.capture.resolved
const directVersions = {'supports-color': '11.0.0', 'supports-hyperlinks': '5.0.0', 'is-interactive': '2.0.0', 'is-unicode-supported': '2.1.0', 'terminal-link': '5.0.0'}
for (const [name, version] of Object.entries(directVersions)) {
  if (resolution.direct[name]?.version !== version) fail(`${name}: direct resolution is not ${version}`)
}
if (resolution.terminalLinkDependencies['supports-hyperlinks']?.version !== '4.6.0' || resolution.terminalLinkDependencies['supports-color']?.version !== '10.2.2') fail('terminal-link nested dependency versions do not match the captured tree')
const baseline = evidence.rows[0].measured
for (const row of evidence.rows) {
  const index = expectedRows.indexOf(row.id)
  if (!isDeepStrictEqual(row.env, expectedInputs[index])) fail(`${row.id}: environment does not match the registered stimulus`)
  if (JSON.stringify(row.stdio) !== JSON.stringify(expectedStdio[index])) fail(`${row.id}: declared descriptor topology is incorrect`)
  const {measured} = row
  if (measured.row !== row.id) fail(`${row.id}: row label mismatch`)
  if (measured.stdinIsTTY !== false) fail(`${row.id}: stdin topology changed`)
  for (const name of ['stdout', 'stderr']) {
    const writer = measured.writers[name]
    const descriptor = row.stdio[name === 'stdout' ? 1 : 2]
    if (!['pty', 'devnull'].includes(descriptor)) fail(`${row.id}: unknown ${name} descriptor type`)
    const expectedTty = descriptor === 'pty'
    if (writer.isTTY !== expectedTty) fail(`${row.id}: ${name} descriptor does not match declared topology`)
    if (writer.fdType.character !== true || writer.fdType.fifo !== false || writer.fdType.file !== false) fail(`${row.id}: ${name} is not the expected PTY or /dev/null character descriptor`)
    if (typeof writer.links !== 'boolean' || typeof writer.interactive !== 'boolean' ||
        typeof measured.unicode !== 'boolean') fail(row.id + ' missing detector answer')
    if (writer.colorLevel !== (writer.supportsColor === false ? 0 : writer.supportsColor.level) ||
        ![0, 1, 2, 3].includes(writer.colorLevel)) fail(row.id + ' inconsistent color level')
    if (expectedTty && ![1, 4, 8, 24].includes(writer.colorDepthBits)) fail(row.id + ' missing depth')
    if (!expectedTty && writer.colorDepthBits !== null) fail(`${row.id}: non-TTY depth must be unavailable, not zero`)
    if (writer.terminalLink.utf8Hex !== Buffer.from(writer.terminalLink.text, 'utf8').toString('hex')) fail(`${row.id}: ${name} consumer bytes do not encode its output`)
  }
}
const simple = (row, name) => {
  const w = row.measured.writers[name]
  return `${w.colorLevel}/${w.colorDepthBits ?? 'na'} ${w.links ? 'link' : 'plain'} ${w.interactive ? 'interactive' : 'quiet'}`
}
console.log(`M04.1 · ${evidence.capture.runtime} · ${evidence.capture.platform}/${evidence.capture.arch} · ${evidence.rows.length} rows`)
console.log('row                         stdout                  stderr                  unicode  consumer bytes')
for (const row of evidence.rows) {
  const outputs = ['stdout', 'stderr'].map((name) => row.measured.writers[name].terminalLink.utf8Hex)
  console.log(`${row.id.padEnd(27)} ${simple(row, 'stdout').padEnd(23)} ${simple(row, 'stderr').padEnd(23)} ${String(row.measured.unicode).padEnd(8)} ${outputs.join(' | ')}`)
}
console.log('\nDifferences from baseline (per stream, fields: colorLevel, colorDepthBits, links, interactive, terminalLink.utf8Hex, unicode):')
for (const row of evidence.rows.slice(1)) {
  const changes = []
  for (const name of ['stdout', 'stderr']) {
    const before = baseline.writers[name]
    const after = row.measured.writers[name]
    for (const field of ['colorLevel', 'colorDepthBits', 'links', 'interactive', 'terminalLink.utf8Hex']) {
      const value = writer => field === 'terminalLink.utf8Hex' ? writer.terminalLink.utf8Hex : writer[field]
      if (value(before) !== value(after)) changes.push(`${name}.${field}=${JSON.stringify(value(after))}`)
    }
  }
  if (baseline.unicode !== row.measured.unicode) changes.push(`unicode=${row.measured.unicode}`)
  console.log(`${row.id}: ${changes.length ? changes.join(', ') : 'no answer changes'}`)
}
console.log('\nResolution:')
console.log(JSON.stringify({direct: Object.fromEntries(Object.entries(resolution.direct).map(([name, item]) => [name, item.version])), terminalLinkDependencies: Object.fromEntries(Object.entries(resolution.terminalLinkDependencies).map(([name, item]) => [name, item.version])), sourceSha256: evidence.capture.sha256}, null, 2))
console.log(`\nLimit: injected environment and pseudo-terminal descriptors describe these local package builds. Physical terminals and fonts were unobserved.`)
