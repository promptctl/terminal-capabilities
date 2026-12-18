"""M32.5. Replay the collected schedule with the installed package."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_trial import run

if __name__ == '__main__':
    run('Q32.1','M32.5',['evidence/E114.json','evidence/E117c.json'])
