"""M03.6. Compare the same frames in the installed browser observer and independent parser."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stripe import HOSTS, ROOT, digest, environment, save
from stripes import installed


def controls():
    def sgr(code):
        return '\x1b['+str(code)+'m'
    pairs = zip('BFIVSO', [1,2,3,7,9,53], [22,22,23,27,29,55], strict=True)
    applied = ''.join(sgr(start)+ch+sgr(stop)+ch.lower() for ch,start,stop in pairs)
    forward = sgr(1)+'A'+sgr(2)+'B'+sgr(22)+'C'+sgr(1)+'D'+sgr(22)
    reverse = sgr(2)+'a'+sgr(1)+'b'+sgr(22)+'c'+sgr(2)+'d'+sgr(22)
    for host in HOSTS:
        for name,data in [('plain','BbFfIiVvSsOo|ABCD|abcd'), ('probe',applied+'|'+forward+'|'+reverse)]:
            yield dict(host=host, name=name, emitted=('P['+data+']END').encode().hex())


def run(args):
    dest = args[-1]
    node = args[0] if len(args) > 1 else 'node'
    with TemporaryDirectory() as folder:
        path = Path(folder)/'rows'
        if len(args) == 1:
            save(path, dict(question='Q03.1', method='M03.6', recorder=digest(__file__),
                            **environment()), controls())
        else:
            installed(*args[:-1], path, name='nested', method='M03.6')
        data = json.loads(path.read_bytes())
    flags = ROOT/'display/flags.mjs'
    frames = [row['frame_hex'] for row in data['rows']]
    response = subprocess.run([node, flags], input=json.dumps(frames), text=True,
                              capture_output=True, check=True, timeout=10)
    if response.stderr:
        raise ValueError(response.stderr)
    data.update(parser=json.loads(response.stdout), instrument=digest(flags))
    with open(dest, 'x') as out:
        json.dump(data, out, indent=2)
        out.write('\n')


if __name__ == '__main__':
    run(sys.argv[1:])
