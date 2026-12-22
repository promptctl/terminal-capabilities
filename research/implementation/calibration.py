"""M09.3b. Apply the three observed advances to an installed caller."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_trial import run

if __name__ == '__main__':
    run('Q09.1', 'M09.3b', ['evidence/E130b.json'])
