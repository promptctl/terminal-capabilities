from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from drawing import run

run('Q14.1', 'M14.7b', 'cup csr ind ri dl1 sc rc rmam smam', helpers=('regions.mjs', 'region_pane.py', 'clients.py'))
