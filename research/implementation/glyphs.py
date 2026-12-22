"""M09.5. Feed primary mappings, renderer observations and logical text to the installed editor."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_trial import run

if __name__ == '__main__':
    run('Q09.2', 'M09.5', ['evidence/E57.json', 'evidence/E136.json'])
