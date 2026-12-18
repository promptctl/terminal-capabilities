"""M18.4. Replay indexed requests in an installed host."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_trial import run

if __name__ == '__main__':
    run('Q18.2', 'M18.4', ['evidence/E55.json', 'evidence/E114.json'])
