import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {mkdtempSync, rmSync, writeFileSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import test from 'node:test'
import {checkRelease, nextVersion, publication} from '../scripts/release.mjs'

test('a result-changing fix advances the minor even during 0.x', () => {
  assert.equal(nextVersion('0.0.0', 'behaviour'), '0.1.0')
  assert.equal(nextVersion('0.8.4', 'behaviour'), '0.9.0')
  assert.equal(nextVersion('0.8.4', 'maintenance'), '0.8.5')
  assert.throws(() => nextVersion('0.8.4', 'fix'), /Classify/)
  assert.throws(() => nextVersion('0.8', 'behaviour'), /previous/)
})

// [LAW:behavior-not-structure] Git itself distinguishes local names, tag objects and their targets.
test('only the clean commit behind the matching origin tag may ship', t => {
  const root = mkdtempSync(join(tmpdir(), 'release-'))
  t.after(() => rmSync(root, {recursive: true, force: true}))
  const cwd = join(root, 'work')
  const run = (dir, ...args) => execFileSync('git', ['-c', 'core.hooksPath=/dev/null', '-c', 'user.name=Fixture',
    '-c', 'user.email=fixture@example.invalid', '-c', 'commit.gpgsign=false',
    '-c', 'tag.gpgSign=false', ...args], {cwd: dir, encoding: 'utf8'}).trim()
  run(root, 'init', '--bare', '-q', 'remote')
  run(root, 'init', '-q', 'work')
  const git = (...args) => run(cwd, ...args)
  git('remote', 'add', 'origin', join(root, 'remote'))
  function commit(version, releaseChange) {
    writeFileSync(join(cwd, 'package.json'), JSON.stringify({version, releaseChange}))
    git('add', 'package.json')
    git('commit', '-qm', version)
  }
  commit('0.0.0')
  commit('0.1.0', 'behaviour')
  assert.throws(() => checkRelease(cwd), /on origin/)
  git('tag', 'v0.1.0')
  assert.throws(() => checkRelease(cwd), /on origin/)
  git('push', '-q', 'origin', 'v0.1.0')
  assert.equal(checkRelease(cwd).head, git('rev-parse', 'HEAD'))
  git('tag', '-am', 'maintenance', 'v0.1.1')
  git('push', '-q', 'origin', 'v0.1.1')
  commit('0.1.1', 'maintenance')
  assert.throws(() => checkRelease(cwd), /on origin/)
  commit('0.2.0', 'behaviour')
  commit('0.3.0', 'behaviour')
  git('tag', '-am', 'release', 'v0.3.0')
  git('push', '-q', 'origin', 'v0.3.0')
  assert.equal(checkRelease(cwd).version, '0.3.0')
  commit('0.3.1', 'behaviour')
  assert.throws(() => checkRelease(cwd), /Expected 0.4.0/)
  commit('0.4.0', 'maintenance')
  assert.throws(() => checkRelease(cwd), /Expected 0.3.2/)
  commit('1.0.0', 'behaviour')
  assert.throws(() => checkRelease(cwd), /owner authorisation/)
  writeFileSync(join(cwd, 'package.json'), '{}')
  assert.throws(() => checkRelease(cwd), /dirty/)
})

test('registry propagation never authorises a duplicate upload or rolling latest backwards', () => {
  const current = {dist: {integrity: 'sha512-reviewed'}}
  const state = (latest, versions = {}) => publication({'dist-tags': {latest}, versions}, '0.10.0', current.dist.integrity)
  const uploaded = {'0.10.0': current}
  assert.equal(state('0.9.9'), 'unpublished')
  assert.equal(state('0.9.9', uploaded), 'waiting')
  assert.equal(state('0.10.0'), 'waiting')
  assert.equal(state('0.10.0', uploaded), 'ready')
  assert.throws(() => state('0.10.0', {'0.10.0': {dist: {integrity: 'changed'}}}), /differs/)
  for (const newer of ['0.10.1', '0.11.0']) assert.throws(() => state(newer), /newer/)
  assert.throws(() => publication({'dist-tags': {latest: '0.9.9'}, versions: {}}, '1.0.0', 'hash'), /0.x/)
})
