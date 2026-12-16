"""M29.1. Replay one published rule, or audit the whole catalogue, offline."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from claim_sources import LINUX_PATHS, LOCATIONS, build, evidence, freeze, resolve, section
from claim_read import comparisons, destination, URI
from description_read import read as description
from link_records import HERE, ROOT, digest, require, same_json
from withdrawals_read import impacts, register, trial_controls, WRAPPER

INDEX = ROOT/evidence('E90')
READERS = ['claims.py', 'claim_sources.py', 'claim_read.py', 'link_records.py', 'diagnostics_read.py', '../read_npm.py']
PACKAGES = [evidence('E88b'), evidence('E89b')]


def identity():
    return dict(question='Q29.1', method='M29.1', registration=section('comparisons.md', '## Q29.1 · M29.1'),
                readers={file: digest(HERE/file) for file in READERS})


def swaps(index):
    # [LAW:verifiable-goals] Require both originals to verify before challenging either binding.
    local = evidence('E49c')
    wrapped = build('E28')
    require(description(resolve(index, local))['frames'] == 2, 'description control')
    resolve(index, wrapped)
    blocked = []
    for a, b in [(wrapped, local), tuple(LINUX_PATHS.values())]:
        for expected, replacement in ((a, b), (b, a)):
            try:
                resolve(index, expected, (ROOT/replacement).read_bytes())
            except ValueError as error:
                require(str(error) == 'binding mismatch '+expected, 'unexpected failure')
                blocked.append(dict(expected=expected, rejected=replacement))
            else:
                raise ValueError('swapped record accepted')
    return blocked


def challenge(index):
    original = resolve(index, build('E28'))
    arm, = [r for r in original['cases'] if r['version'] == 'tmux 3.8a' and r['setting'] == 'on']
    raw = bytes.fromhex(arm['output_hex'])
    specimens = [raw, raw.replace(URI, b'https://synthetic.invalid/no'), raw.replace(b'SAFE_CONTROL', b'LOST_CONTROL')]
    readings = []
    for sample in specimens:
        try:
            uri = destination(sample)
        except ValueError as error:
            readings.append(dict(output_hex=sample.hex(), verdict='invalid', error=str(error)))
        else:
            readings.append(dict(output_hex=sample.hex(), verdict='agrees' if uri == URI else 'contrary',
                                 destination=uri.decode() if uri else None))
    require([r['verdict'] for r in readings] == ['agrees', 'contrary', 'invalid'], 'challenge misclassified')
    return dict(rule=WRAPPER, original=readings[0], changed_target=readings[1],
                failed_control=readings[2])


def replay(index, selected=None):
    require(all(same_json(index[k], v) for k, v in identity().items()), 'method or reader changed')
    previous, caller = [resolve(index, path) for path in PACKAGES]
    old = register(previous, 'E88b')
    new = register(caller, 'E89b')
    require(selected is None or selected in old, 'unknown rule')
    if not selected:
        earlier = resolve(index, evidence('E89'))
        first = register(earlier, 'E89')
        require(same_json(first, new) and same_json(earlier['inputs'], caller['inputs']) and
                same_json(earlier['trials'], caller['trials']), 'installed repeat')
    claims = {}
    # [LAW:single-enforcer] Use the recorded address to locate the comparison, then derive the
    # whole point independently. A changed address cannot substitute another arm's result.
    for paths, read in comparisons():
        if selected and index['claims'][selected]['sources'] != paths:
            continue
        for rule in read(*(resolve(index, path) for path in paths)):
            key = rule['id']
            if selected and selected != key:
                continue
            require(rule['supported'] != 'contrary', 'contrary link observation '+key)
            require(key not in claims and same_json(old[key], rule) and same_json(new[key], rule),
                    'catalogue disagreement '+key)
            claims[key] = dict(sources=paths, rule=rule)
    if selected:
        require(set(claims) == {selected}, 'missing comparison')
    else:
        require(set(index['sources']) == set(LOCATIONS) and set(claims) == set(old) == set(new), 'rule population')
    return dict(claims=claims, trials=impacts(index, caller, new, selected))


def check(index, selected=None):
    actual = replay(index, selected)
    if selected:
        require(same_json(index['claims'][selected], actual['claims'][selected]), 'retained claim changed')
        saved = [row for row in index['trials'] if row['rule'] == selected]
        require(same_json(saved, actual['trials']), 'retained trial changed')
    else:
        require(all(same_json(index[k], v) for k, v in actual.items()), 'retained replay changed')
        require(same_json(index['swaps'], swaps(index)), 'retained swaps changed')
    if selected in (None, WRAPPER):
        require(same_json(index['challenge'], challenge(index)), 'retained challenges changed')
    return actual


def collect():
    index = dict(**identity(), utc=datetime.now(timezone.utc).isoformat(), python=platform.python_version(),
                 system=platform.platform(), sources={path: freeze(path) for path in LOCATIONS})
    index.update(replay(index))
    index['challenge'] = challenge(index)
    index['swaps'] = swaps(index)
    return index


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('rule', nargs='?')
    action.add_argument('--list', action='store_true')
    action.add_argument('--check', action='store_true')
    action.add_argument('--challenge', action='store_true')
    action.add_argument('--record', type=Path)
    args = parser.parse_args()
    if args.record:
        index = collect()
        with args.record.open('x') as out:
            print(json.dumps(index, indent=2), file=out)
        return
    index = json.loads(INDEX.read_bytes())
    if args.list:
        print(*index['claims'], sep='\n')
    elif args.rule:
        result = check(index, args.rule)
        claim = result['claims'][args.rule]
        paths = claim['sources']+PACKAGES+trial_controls(args.rule)
        print(json.dumps(dict(rule=claim['rule'], sources={p: index['sources'][p] for p in paths},
                              installed_trials=result['trials']), indent=2))
    else:
        result = check(index, WRAPPER if args.challenge else None)
        if args.challenge:
            print(json.dumps(index['challenge'], indent=2))
        else:
            print(len(result['claims']), 'rules,', len(result['trials']), 'installed trials,',
                  len(index['swaps']), 'rejected swaps. Original agrees, changed URI contrary, lost control invalid.')


if __name__ == '__main__':
    main()
