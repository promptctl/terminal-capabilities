"""M30.5. Install the released archive into an empty project before loading the caller."""
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from drawing import run

VERSION = '0.43.0'
ARCHIVE = 'ee17ff76d3f54cc1b166d49b1c538c1a4580abbe44039ed6197e13f923bd4f66'


def collect(dest):
    node = shutil.which('node')
    version = subprocess.check_output([node, '-v'], text=True).strip()
    with TemporaryDirectory() as work:
        path = Path(work)
        archive = path/'installed.tgz'
        url = 'https://registry.npmjs.org/terminal-capabilities/-/terminal-capabilities-'+VERSION+'.tgz'
        subprocess.run(['curl','-fsSL',url,'-o',archive],check=True,timeout=45)
        if sha256(archive.read_bytes()).hexdigest() != ARCHIVE:
            raise ValueError('Unexpected public archive')
        (path/'package.json').write_text('{"private":true}')
        subprocess.run(['npm','install','--offline','--ignore-scripts','--no-audit','--no-fund',archive],
                       cwd=work, check=True, env={'HOME':work,'PATH':os.environ['PATH']},timeout=30)
        for source in [HERE/'adoption.mjs', HERE/'d14/widget.mjs', HERE.parents[1]/'examples/renderer.mjs']:
            shutil.copy(source,path)
        original = Path.cwd()
        try:
            os.chdir(work)
            sys.argv[:] = [str(HERE/'adoption.py'),node,version,ARCHIVE,VERSION,str(dest)]
            run('Q30.1','M30.5','cup el csr sc rc ind dl1',
                files=[f'evidence/E{n}.json' for n in (77,78,79,'79b',143,146,150)],helpers=('renderer.mjs',))
        finally:
            os.chdir(original)


if __name__ == '__main__':
    collect(Path(sys.argv[1]).resolve())
