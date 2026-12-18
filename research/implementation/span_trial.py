"""Installed comparison with incoming tint and independent fallback controls."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stripes import installed

if __name__ == '__main__':
    installed(*sys.argv[1:], name='spans', method='M03.5c')
