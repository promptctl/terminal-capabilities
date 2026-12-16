import {execFileSync} from 'node:child_process'

function experimental(version) {
  const match = /^0\.(0|[1-9]\d*)\.(0|[1-9]\d*)$/.exec(version)
  if (!match) throw new Error('Expected a previous 0.x release')
  return [BigInt(match[1]), BigInt(match[2])]
}

// [LAW:parse-dont-validate] The reviewed category determines the only possible next 0.x version.
export function nextVersion(previous, change) {
  const [minor, patch] = experimental(previous)
  switch (change) {
    case 'behaviour': return '0.' + (minor + 1n) + '.0'
    case 'maintenance': return '0.' + minor + '.' + (patch + 1n)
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

// [LAW:no-ambient-temporal-coupling] An accepted upload and an updated latest tag can become visible separately.
export function publication(registry, version, integrity) {
  const latest = registry['dist-tags'].latest
  const [minor, patch] = experimental(version)
  const [currentMinor, currentPatch] = experimental(latest)
  if (currentMinor > minor || currentMinor === minor && currentPatch > patch) {
    throw new Error('Refusing to replace newer latest ' + latest)
  }
  const existing = registry.versions[version]
  if (!existing) return latest === version ? 'waiting' : 'unpublished'
  if (existing.dist.integrity !== integrity) throw new Error('Published archive differs from the reviewed package')
  return latest === version ? 'ready' : 'waiting'
}
