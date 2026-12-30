"""M05.4b. A private installation receives the observations for each route."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_trial import run

FILES = ['evidence/E158c.json', 'evidence/E86b.json', 'evidence/E06.json', 'evidence/E14.json',
         *[f'foundations/transport/{name}.json' for name in ('E27a', 'E27b', 'E27c', 'clicks')]]

if __name__ == '__main__':
    run('Q05.3', 'M05.4b', FILES)
