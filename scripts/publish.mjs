import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {createHash} from 'node:crypto'
import {mkdtempSync, readFileSync, rmSync, writeFileSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import {setTimeout as sleep} from 'node:timers/promises'
import {publication} from './release.mjs'

const [version, archive] = process.argv.slice(2)
const registry = 'https://registry.npmjs.org'
const name = 'terminal-capabilities'
const manifest = JSON.parse(execFileSync('tar', ['-xOf', archive, 'package/package.json']))
assert.equal(manifest.name, name)
assert.equal(manifest.version, version)
const integrity = 'sha512-' + createHash('sha512').update(readFileSync(archive)).digest('base64')

async function status() {
  const response = await fetch(registry + '/' + name, {cache: 'no-store', signal: AbortSignal.timeout(15000)})
  if (!response.ok) throw new Error('npm registry returned ' + response.status)
  return publication(await response.json(), version, integrity)
}

// [LAW:effects-at-boundaries] Only the upload runs with the job's OIDC context. Never run package hooks here.
if (await status() === 'unpublished') {
  execFileSync('npm', ['publish', archive, '--ignore-scripts', '--access=public', '--tag=latest',
    '--registry=' + registry], {stdio: 'inherit'})
}
const deadline = Date.now() + 10 * 60_000
async function available() {
  if (await status() !== 'ready') return false
  // [LAW:verifiable-goals] 0.54.0 metadata advanced while the public tarball still returned CDN 404s.
  const url = registry + '/' + name + '/-/' + name + '-' + version + '.tgz'
  const artifact = await fetch(url, {signal: AbortSignal.timeout(15000)})
  if (artifact.status === 404) {
    await artifact.body?.cancel()
    return false
  }
  if (!artifact.ok) throw new Error('npm archive returned ' + artifact.status)
  const received = 'sha512-' + createHash('sha512')
    .update(Buffer.from(await artifact.arrayBuffer())).digest('base64')
  assert.equal(received, integrity)
  return true
}
while (!await available()) {
  if (Date.now() >= deadline) throw new Error('Check registry processing and latest before retrying')
  console.log('Waiting for ' + name + '@' + version + ' to be available as latest')
  await sleep(15000)
}

// [LAW:verifiable-goals] A successful upload need not be the package an anonymous install gets.
for (const spec of [name + '@' + version, name]) {
  const cwd = mkdtempSync(join(tmpdir(), 'public-install-'))
  try {
    const env = {PATH: process.env.PATH, HOME: cwd}
    writeFileSync(join(cwd, 'package.json'), '{"private":true,"type":"module"}')
    execFileSync('npm', ['install', spec, '--no-fund', '--ignore-scripts', '--no-audit',
      '--registry=' + registry, '--cache=' + join(cwd, 'cache')], {cwd, env, stdio: 'inherit'})
    const installed = JSON.parse(readFileSync(join(cwd, 'package-lock.json'))).packages['node_modules/' + name]
    assert.equal(installed.version, version)
    assert.equal(installed.resolved, registry + '/' + name + '/-/' + name + '-' + version + '.tgz')
    assert.equal(installed.integrity, integrity)
    execFileSync(process.execPath, ['--input-type=module', '-e', "await import('terminal-capabilities')"], {cwd, env})
    console.log(spec, installed.version, installed.resolved, installed.integrity)
  } finally {
    rmSync(cwd, {recursive: true, force: true})
  }
}
