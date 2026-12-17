"""Archive and stream controls shared by the two colour comparisons."""
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from link_records import HERE, ROOT, digest, require, same_json

# [LAW:verifiable-goals] Verify the installed caller against its own package receipt.
def receipt(data, registration, study, name, version, heading='Package checks', tools=None):
    require((data['question'], data['method']) == registration and data['package'] == version, 'registration')
    require(data['utc'].endswith('+00:00') and data['python'] and data['system'] and
            data['node'].startswith('v26.') and data['elapsed_ns'] > 0 and
            same_json(data['exit'], 0) and data['removed'] is True, 'collection or cleanup')
    hashes = tools or (digest(HERE/(name+'.py')), digest(HERE/(name+'.mjs')))
    require((data['recorder'], data['caller']) == hashes, 'collector changed')
    section, = [s for s in (HERE/study).read_text().split('\n## ') if s.startswith(heading+'\n')]
    archive = data['sha256']
    label = f'The {version} archive SHA-256 was ' + chr(96) + archive + chr(96)
    require(re.fullmatch('[a-f0-9]{64}', archive) and
            any(line.startswith('Node '+data['node']+' passed ') and label in line
                for line in section.splitlines()), 'wrong package receipt')


# [LAW:behavior-not-structure] Decode both swatches and require the literal adjacent controls.
def swatches(raw):
    if raw == b'PRT.END':
        return 'plain'
    match = re.fullmatch(rb'P\x1b\[([0-9;]+)mR\x1b\[([0-9;]+)mT\x1b\[0m\.END', raw)
    require(match is not None, 'frame or reset control')
    codes = tuple(tuple(map(int, group.split(b';'))) for group in match.groups())
    return {((38, 2, 94, 135, 175), (38, 2, 96, 135, 175)): 'rgb',
            ((38, 5, 67), (38, 5, 67)): 'indexed', ((34,), (34,)): 'basic'}.get(codes, 'different')
