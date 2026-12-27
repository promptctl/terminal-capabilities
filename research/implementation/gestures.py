from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from drawing import run

run('Q17.1', 'M17.7', 'cup el ed sc rc csr dl1 ri smcup rmcup', files=["evidence/E62d.json","evidence/E62f.json"])
