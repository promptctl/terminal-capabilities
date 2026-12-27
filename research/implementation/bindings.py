"""Installed comparison M17.5."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_trial import run

if __name__ == '__main__':
    run('Q17.1', 'M17.5', ["evidence/E61d.json","evidence/E61g.json"])
