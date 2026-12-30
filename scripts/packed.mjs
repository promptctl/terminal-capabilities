import assert from 'node:assert/strict'
import {execFileSync, spawnSync} from 'node:child_process'
import {createHash} from 'node:crypto'
import {mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {basename, join, resolve} from 'node:path'
import {browserCheck} from './browser.mjs'
import {dependencies} from './graph.mjs'

const root = mkdtempSync(join(tmpdir(), 'terminal-consumer-'))
const node = (cwd, ...args) => execFileSync(process.execPath, args, {cwd, encoding: 'utf8'})
const npm = (cwd, ...args) => node(cwd, process.env.npm_execpath, ...args)

try {
  npm(process.cwd(), 'pack', '--silent', '--pack-destination', root)
  const archive = join(root, ...readdirSync(root))
  const sha256 = createHash('sha256').update(readFileSync(archive)).digest('hex')
  writeFileSync(join(root, 'package.json'), '{"private":true,"type":"module"}')
  npm(root, 'install', '--offline', '--ignore-scripts', '--no-audit', '--no-fund', archive)
  const lib = join(root, 'node_modules', 'terminal-capabilities')
  const pkg = JSON.parse(readFileSync(join(lib, 'package.json'), 'utf8'))
  assert.deepEqual(pkg.exports, {'.': './dist/index.js'})
  for (const field of ['dependencies', 'peerDependencies', 'optionalDependencies']) {
    assert.deepEqual(Object.keys(pkg[field] ?? {}), [])
  }
  // [LAW:single-enforcer] Traverse from the installed public entry. Extra artifacts fail even if unused.
  const modules = new Map()
  function visit(file) {
    if (modules.has(file)) return
    const source = readFileSync(join(lib, 'dist', file), 'utf8')
    modules.set(file, source)
    for (const dependency of dependencies(source)) visit(dependency)
  }
  visit('index.js')
  assert.deepEqual(readdirSync(lib).sort(), ['README.md', 'dist', 'package.json'])
  const expected = [...modules.keys()].flatMap(name => [name, name.replace(/\.js$/, '.d.ts')])
  assert.deepEqual(readdirSync(join(lib, 'dist')).sort(), expected.sort())

  writeFileSync(join(root, 'consumer.mts'), readFileSync('test/consumer.mts'))
  node(root, resolve('node_modules/typescript/bin/tsc'), '--module', 'NodeNext', '--lib', 'ES2022',
    '--strict', '--exactOptionalPropertyTypes', 'consumer.mts')
  assert.equal(node(root, 'consumer.mjs'), '')
  const browserModules = new Map(modules)
  for (const file of ['examples/renderer.mjs', 'test/frame-consumer.mjs', 'examples/run.mjs']) {
    const source = readFileSync(file, 'utf8')
    writeFileSync(join(root, basename(file)), source)
    if (file !== 'examples/run.mjs') browserModules.set(basename(file), source)
  }
  node(root, 'frame-consumer.mjs')
  const diagnostic = spawnSync(process.execPath, ['run.mjs'], {cwd: root, encoding: 'utf8', env: {}})
  assert.equal(diagnostic.status, 0)
  assert.equal(diagnostic.stdout, '{"ok":false}\n')
  assert.equal(diagnostic.stderr, '! 中Ω https://a\r\n')
  // [LAW:verifiable-goals] Multiple comparisons can share one installed archive and hash.
  const instruments = new Map([
    ['--membership', ['membership.mjs', 'membership.py', 'membership-observer.mjs']],
    ['--delivery', ['delivery.mjs', 'delivery.py']],
    ['--graphics', ['graphics.mjs', 'graphics.py']],
    ['--image-transfer', ['image_transfer_trial.mjs', 'image_transfer_trial.py']],
    ['--viewer', ['viewer_native.mjs', 'viewer_trial.py', 'viewer_widget.mjs']],
    ['--image-animation', ['image_animation_trial.mjs', 'image_animation_trial.py']],



    ['--layers', ['layers.mjs', 'layers.py']],
    ['--connection', ['connection.mjs', 'connection.py', 'd14/widget.mjs']],
    ['--gestures', ['gestures.mjs', 'gestures.py', 'd14/widget.mjs']],
    ['--picker', ['picker.mjs', 'picker.py']],
    ['--frame_window', ['frame_window.mjs', 'frame_window.py', 'd14/widget.mjs']],
    ['--input_loop', ['input_loop.mjs', 'input_loop.py']],
    ['--bindings', ['bindings.mjs', 'bindings.py', '../../test/probe-host.mjs']],['--writers', ['writer.mjs', 'writers.py']], ['--pipes', ['pipe.mjs', 'pipe.py']],
    ['--handoff', ['handoff.mjs', 'handoff.py']], ['--paste', ['../effects/paste.mjs', 'paste.py']],
    ['--pilot', ['pilot.mjs', 'pilot.py']], ['--audience', ['audience.mjs', 'audience.py']],
    ['--colour-path', ['colour_path.mjs', 'colour_path.py']],
    ['--frames', ['frames.mjs', 'frames.py', 'd14/widget.mjs', '../../test/probe-host.mjs', 'region_pane.py', '../clients.py']],
    ['--nested', ['nested.mjs', 'nested.py']],
    ['--confined', ['confined.mjs', 'confined.py', 'd14/widget.mjs', 'regions.mjs', 'region_pane.py', '../clients.py']],
    ['--regions', ['regions.mjs', 'regions.py', 'd14/widget.mjs', 'region_pane.py', '../clients.py']],
    ['--slot', ['slot.mjs', 'slot.py', 'd14/widget.mjs']],
    ['--redraw', ['redraw.mjs', 'redraw.py', 'd14/widget.mjs']],
    ['--glyphs', ['glyphs.mjs', 'glyphs.py']],
    ['--live-layout', ['live_layout.mjs', 'live_layout_release.py']],
    ['--calibration', ['calibration.mjs', 'calibration.py']],
    ['--grids', ['grids.mjs', 'grids.py']],
    ['--simple', ['simple.mjs', 'simple.py']],
    ['--defaults', ['defaults.mjs', 'defaults.py', '../../test/probe-host.mjs']],
    ['--layered', ['layered.mjs', 'layered.py', '../../test/probe-host.mjs']],
    ['--repair', ['repair.mjs', 'repair.py']],
    ['--paint', ['paint_trial.mjs', 'paint_trial.py', '../../test/probe-host.mjs']],
    ['--ownership', ['ownership.mjs', 'ownership.py']],
    ['--entries', ['entries.mjs', 'entries.py', '../../test/probe-host.mjs']],
    ['--theme', ['theme.mjs', 'theme.py', '../../test/probe-host.mjs']],
    ['--overlap', ['overlap_trial.mjs', 'overlap_trial.py']],
    ['--dispatch', ['dispatches.mjs', 'dispatches.py']],
    ['--spans', ['spans.mjs', 'span_trial.py', 'adopters.mjs']],
    ['--tint', ['tint.mjs', 'tint.py']],
    ['--shapes', ['shapes.mjs', 'stripes.py']],
    ['--foreground', ['foreground.mjs', 'foreground_replay.py']],
    ['--logger', ['logger.mjs', 'logger.py']],
    ['--adapters', ['adapters.mjs', 'adapters.py']],
    ['--vt-writer', ['vt_writer.mjs', 'vt_writer.py']],
    ['--depth', ['depth.mjs', 'depth.py']],
    ['--withdrawals', ['withdrawals.mjs', 'withdrawals.py']],
    ['--tmux-links', ['tmux_links.mjs', 'tmux_links.py']],
    ['--identity', ['identity.mjs', 'identity.py']],
    ['--corrections', ['corrections.mjs', 'corrections.py']],
    ['--input', ['input.mjs', 'input.py']],
    ['--diagnostics', ['diagnostics.mjs', 'diagnostics.py']],
    ['--command', ['adopt-cli.mjs', 'adopt_cli.py']], ['--adopters', ['adopters.mjs', 'adopters.py']]])
  for (let i = 2; i < process.argv.length; i += 2) {
    const instrument = instruments.get(process.argv[i])
    if (!instrument || !process.argv[i + 1]) throw new Error('Expected one of ' + [...instruments.keys()].join(', ') + ' and a new output path')
    // [LAW:one-source-of-truth] Each study declares its own private files alongside the entry point.
    const [child, recorder, ...support] = instrument
    for (const file of [child, ...support]) {
      writeFileSync(join(root, basename(file)), readFileSync(join('research/implementation', file)))
    }
    execFileSync('python3', ['-IB', resolve('research/implementation', recorder), process.execPath,
      process.version, sha256, pkg.version, resolve(process.argv[i + 1])], {cwd: root, stdio: 'inherit'})
    // [LAW:no-ambient-temporal-coupling] A subsequent recorder must see only its own instruments.
    for (const file of [child, ...support]) rmSync(join(root, basename(file)))
  }
  const chrome = await browserCheck(browserModules)
  console.log(JSON.stringify({version: pkg.version, node: process.version, chrome, sha256, modules: [...modules.keys()]}))
} finally {
  rmSync(root, {recursive: true, force: true})
}
