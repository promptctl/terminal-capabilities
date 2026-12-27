from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from drawing import run

run('Q22.1', 'M22.3', 'cup el ed sc rc csr dl1 ri smcup rmcup', files=["evidence/E60.json"])
