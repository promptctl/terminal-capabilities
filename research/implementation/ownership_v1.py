"""M32.1. Installed owner handling over recorded interventions."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_trial import run

if __name__ == '__main__':
    run('Q32.1','M32.1',['evidence/E55.json','evidence/E114.json','evidence/E69.json','evidence/E70.json'])
