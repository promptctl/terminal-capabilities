import {execFileSync} from 'node:child_process'

// [LAW:parse-dont-validate] The reviewed category determines the only possible next 0.x version.
export function nextVersion(previous, change) {
  const match = /^0\.(0|[1-9]\d*)\.(0|[1-9]\d*)$/.exec(previous)
  if (!match) throw new Error('Expected a previous 0.x release')
  const [, minor, patch] = match
  switch (change) {
    case 'behaviour': return '0.' + (BigInt(minor) + 1n) + '.0'
    case 'maintenance': return '0.' + minor + '.' + (BigInt(patch) + 1n)
    default: throw new Error('Classify the release as behaviour or maintenance')
  }
}

// [LAW:effects-at-boundaries] Resolve the remote ref directly. A local tag can be stale or private.
export function checkRelease(cwd) {
  const git = (...args) => execFileSync('git', args, {cwd, encoding: 'utf8'}).trim()
  if (git('status', '--porcelain', '--untracked-files=all')) throw new Error('Release checkout is dirty')
  const head = git('rev-parse', 'HEAD')
  const manifest = commit => JSON.parse(git('show', commit + ':package.json'))
  const {version, releaseChange} = manifest(head)
  if (!version.startsWith('0.')) throw new Error('Stable releases require explicit project owner authorisation')
  const expected = nextVersion(manifest(head + '^').version, releaseChange)
  if (version !== expected) throw new Error('Expected ' + expected + ' for ' + releaseChange)
  const ref = 'refs/tags/v' + version
  const tags = new Map(git('ls-remote', '--tags', 'origin', ref, ref + '^{}')
    .split('\n').filter(Boolean).map(row => row.split('\t').reverse()))
  if ((tags.get(ref + '^{}') ?? tags.get(ref)) !== head) {
    throw new Error(ref + ' on origin must identify ' + head)
  }
  return {version, releaseChange, head}
}
