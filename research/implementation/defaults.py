"""M01.3. Present measured pane and display answers to the installed session."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_trial import run

if __name__ == '__main__':
    run('Q01.3', 'M01.3', ['evidence/E111.json', 'foundations/colour/E36.json'])
