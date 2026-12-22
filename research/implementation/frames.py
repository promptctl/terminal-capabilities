from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from drawing import run

run('Q14.1', 'M14.8b', 'cup el ed sc rc csr dl1 ri smcup rmcup',
    helpers=('renderer.mjs', 'run.mjs', 'probe-host.mjs', 'region_pane.py', 'clients.py'))
