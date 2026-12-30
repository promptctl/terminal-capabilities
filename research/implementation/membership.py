"""M30.7. The installed server controls its two separate browser receivers."""
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
from session_trial import run

FILES = [f'evidence/{name}.json' for name in ('E79b', 'E79c', 'E86b', 'E157b', 'E14')]

if __name__ == '__main__':
    os.environ['TC_D93_DISPLAY'] = str(HERE.parents[1]/'display')
    run('Q30.1','M30.7b',FILES)
