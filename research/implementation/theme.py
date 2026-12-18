"""M18.3. Replay calibrated references and held colour replies into the installed renderer."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_trial import run

if __name__ == '__main__':
    run('Q18.1', 'M18.3', ['foundations/colour/E36.json','evidence/E60.json','evidence/E111.json'])
