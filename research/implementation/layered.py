"""M18.5. Keep the write path fixed and move the answer point."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_trial import run

if __name__ == '__main__':
    run('Q18.2', 'M18.5', ['evidence/E114.json'])
