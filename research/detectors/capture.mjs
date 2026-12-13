import {spawnSync} from 'node:child_process'
import {fileURLToPath} from 'node:url'
import {dirname, join, relative} from 'node:path'
import {release} from 'node:os'
import {createRequire} from 'node:module'
import {createHash} from 'node:crypto'
import {readFileSync, fstatSync, writeFileSync} from 'node:fs'

// [LAW:effects-at-boundaries] Each measurement is a fresh child with explicit stdio and env.
const script = fileURLToPath(import.meta.url)
const rows = [
  ['baseline', {}, {}, 'baseline'],
  ['stdout-redirected', {}, {stdout: 'devnull'}, 'baseline'],
  ['no-color', {NO_COLOR: '1'}, {}, 'baseline'],
  ['no-color-force-2', {NO_COLOR: '1', FORCE_COLOR: '2'}, {}, 'baseline'],
  ['force-color-0', {FORCE_COLOR: '0'}, {}, 'baseline'],
  ['force-color-empty', {FORCE_COLOR: ''}, {}, 'baseline'],
  ['clicolor-0', {CLICOLOR: '0'}, {}, 'baseline'],
  ['ci-false', {CI: 'false'}, {}, 'baseline'],
  ['term-dumb', {TERM: 'dumb'}, {}, 'bare'],
  ['term-xterm-only', {TERM: 'xterm-256color'}, {}, 'bare'],
  ['vte-5000', {TERM: 'xterm-256color', VTE_VERSION: '5000'}, {}, 'bare'],
  ['vte-0.50.0', {TERM: 'xterm-256color', VTE_VERSION: '0.50.0'}, {}, 'bare'],
  ['wezterm', {TERM: 'xterm-256color', TERM_PROGRAM: 'WezTerm', TERM_PROGRAM_VERSION: '0-unstable-2025-02-09'}, {}, 'bare'],
  ['tmux-colorterm', {TERM: 'screen-256color', TMUX: '/test,123,0', COLORTERM: 'truecolor'}, {}, 'bare'],
  ['stderr-redirected', {}, {stderr: 'devnull'}, 'baseline'],
  ['both-redirected', {}, {stdout: 'devnull', stderr: 'devnull'}, 'baseline'],
]
const baselineHints = {
  TERM: 'xterm-256color', TERM_PROGRAM: 'iTerm.app', TERM_PROGRAM_VERSION: '3.5.0',
}
const here = dirname(script)

if (process.argv[2] === '--measure') {
  const color = (await import('supports-color')).default
  const links = (await import('supports-hyperlinks')).default
  const interactive = (await import('is-interactive')).default
  const unicode = (await import('is-unicode-supported')).default
  const link = (await import('terminal-link')).default
  const writers = Object.fromEntries(['stdout', 'stderr'].map((name) => {
    const stream = process[name]
    const output = (name === 'stderr' ? link.stderr : link)('label', 'https://example.org')
    const fdStat = fstatSync(stream.fd)
    return [name, {
      isTTY: Boolean(stream.isTTY),
      fdType: {character: fdStat.isCharacterDevice(), fifo: fdStat.isFIFO(), file: fdStat.isFile()},
      supportsColor: color[name],
      colorLevel: color[name] === false ? 0 : color[name]?.level ?? null,
      colorDepthBits: stream.isTTY ? stream.getColorDepth() : null,
      links: links[name],
      interactive: interactive({stream}),
      terminalLink: {text: output, utf8Hex: Buffer.from(output, 'utf8').toString('hex')},
    }]
  }))
  const reportFd = Number(process.env.REPORT_FD)
  if (!Number.isInteger(reportFd) || reportFd < 3) throw new Error('REPORT_FD missing')
  writeFileSync(reportFd, JSON.stringify({
    row: process.env.REPLICATION_ROW,
    stdinIsTTY: Boolean(process.stdin.isTTY),
    writers,
    unicode: unicode(),
  }))
} else {
  process.stdout.write(JSON.stringify(capture(), null, 2) + '\n')
}

function capture() {
  const require = createRequire(import.meta.url)
  const nested = createRequire(require.resolve('terminal-link'))
  function resolution(parent, packages) {
    return Object.fromEntries(packages.map(name => {
      const manifest = join(dirname(parent.resolve(name)), 'package.json')
      const data = JSON.parse(readFileSync(manifest))
      if (data.name !== name) throw new Error('Unexpected resolution for ' + name)
      return [name, {version: data.version, manifest: relative(here, manifest)}]
    }))
  }

  const results = rows.map(([id, overrides, redirections, hintSet]) => {
    const hints = hintSet === 'bare' ? {} : baselineHints
    const env = {...hints, ...overrides}
    const child = spawnSync('python3', ['-I', join(here, 'run_row.py'), process.execPath, script,
      JSON.stringify(redirections)], {
      env: {PATH: process.env.PATH, ...env, REPLICATION_ROW: id}, encoding: 'utf8', timeout: 15000,
    })
    if (child.status !== 0) throw new Error(id + ' failed ' + (child.error ?? child.stderr))
    const measured = JSON.parse(child.stdout)
    const stdio = ['devnull', redirections.stdout ?? 'pty', redirections.stderr ?? 'pty']
    if (measured.row !== id || measured.stdinIsTTY ||
        measured.writers.stdout.isTTY !== (stdio[1] === 'pty') ||
        measured.writers.stderr.isTTY !== (stdio[2] === 'pty')) throw new Error('Wrong descriptors for ' + id)
    return {id, env, stdio, measured}
  })

  const inputs = ['package.json', 'package-lock.json', 'capture.mjs', 'run_row.py']
  return {
    question: 'Q04.1', method: 'M04.1',
    capture: {
      timestamp: new Date().toISOString(), runtime: process.version,
      python: spawnSync('python3', ['--version'], {encoding: 'utf8'}).stdout.trim(),
      npm: spawnSync('npm', ['--version'], {encoding: 'utf8'}).stdout.trim(),
      platform: process.platform, release: release(), arch: process.arch,
      resolved: {
        direct: resolution(require, ['supports-color', 'supports-hyperlinks', 'is-interactive',
          'is-unicode-supported', 'terminal-link']),
        terminalLinkDependencies: resolution(nested, ['supports-hyperlinks', 'supports-color']),
      },
      sha256: Object.fromEntries(inputs.map(name =>
        [name, createHash('sha256').update(readFileSync(join(here, name))).digest('hex')])),
    },
    rows: results,
  }
}
