"""Installed comparison M06.6."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_trial import run

if __name__ == '__main__':
    run('Q06.1', 'M06.6', ["evidence/E65.json","evidence/E65b.json"])
