"""M17.6. Use the private PTY supervisor and replay its actual writes in ZLE."""
from contextlib import ExitStack
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parent),str(HERE.parents[1])]
import paste
import editor
from handoff import digest

node, version, archive, package, dest = sys.argv[1:]
root = HERE.parents[1]
recording = Path('raw.json')
# The M14.2 supervisor launches its foreground consumer under this name.
Path('paste.mjs').symlink_to('picker.mjs')
try:
    paste.capture(node, version, archive, package, recording)
finally:
    Path('paste.mjs').unlink()
raw = json.loads(recording.read_bytes())
recording.unlink()
event_data = root/'evidence/E63.json'
trial = subprocess.run([node,'picker.mjs','events'],input=event_data.read_bytes(),capture_output=True,
                       check=True,timeout=10)
zsh = Path(shutil.which('zsh')).resolve()
edits = []
with subprocess.Popen([node,editor.HELPER],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as browser:
    info = paste.line(browser.stdout)
    def engine(**cmd):
        return paste.observe(browser,**cmd)
    try:
        for case in raw['trials']:
            if case['initial'] or case['case'] not in ('cancel','interrupt','restore'):
                continue
            stream = b'\x1b[?2004l'+bytes.fromhex(case['query']+case['shown']+case['tail'])
            previous = {'events':[dict(kind='output',hex=stream.hex())]}
            for suppress in (False, True):
                row = dict(case=case['case'],suppress=suppress,stream=stream.hex(),events=[])
                with ExitStack() as stack:
                    editor.observe(previous,suppress,engine,row,stack,zsh)
                edits.append(row)
    finally:
        browser.stdin.close()
        if browser.wait(timeout=6):
            raise RuntimeError('ZLE observer failed')

record = dict(question='Q17.1',method='M17.6',node=version,sha256=archive,package=package,utc=raw['utc'],
              python=raw['python'],system=raw['system'],caller=digest('picker.mjs'),recorder=digest(HERE),
              exit=trial.returncode,diagnostics=trial.stderr.hex(),
              controls={k:digest(root/k) for k in ['evidence/E63.json','display/package-lock.json']},
              editor=digest(editor.HERE),observer=digest(editor.HELPER),browser=info,
              zsh=subprocess.check_output([zsh,'--version'],text=True).strip(),binary=digest(zsh),
              cases=dict(raw=raw,edits=edits,focus=json.loads(trial.stdout)))
with Path(dest).open('x') as out:
    json.dump(record,out,indent=2)
    out.write('\n')
