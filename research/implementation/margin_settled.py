"""M09.3b. Separate launch from the first timed position comparison."""
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from margin import observe, surface


def settled(root, route, row):
    row['stimulus'] = surface.digest(Path(__file__).with_name('margin.py'))
    start = time.monotonic_ns()
    time.sleep(1.5)
    row['settle_ns'] = time.monotonic_ns() - start
    observe(root, route, row)


if __name__ == '__main__':
    surface.run('Q09.1', 'M09.3b', settled)
