"""M32.2. Reconcile an outstanding decoration without replacing the attachment."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_trial import run

if __name__ == '__main__':
    run('Q32.1','M32.2',['evidence/E70.json'])
