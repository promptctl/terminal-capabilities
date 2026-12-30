"""M08.6b installed audience decision against retained recipient controls."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_trial import run

FILES = [f'evidence/{name}.json' for name in ('E86b', 'E158c', 'E79b', 'E79c', 'E14')]

if __name__ == '__main__':
    run('Q08.1', 'M08.6b', FILES)
