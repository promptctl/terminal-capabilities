from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from drawing import run

run('Q14.1', 'M14.7', 'cup csr ind ri sc rc rmam smam', helpers=('region_pane.py', 'clients.py'))
