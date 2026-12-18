"""Replay the two registration orders through an isolated installed package."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dispatches import run

if __name__ == '__main__':
    run(*sys.argv[1:], ['evidence/E108.json', 'evidence/E109d.json', 'evidence/E109f.json'], 'M31.2c', 'overlap_trial')
