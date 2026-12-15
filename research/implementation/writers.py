"""Q04.1 / M04.2. Capture only private writers, never the user's terminal."""
from contextlib import ExitStack
from datetime import datetime, timezone
import errno
import hashlib
import itertools
import json
import os
from pathlib import Path
import select
import subprocess
import sys


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def trial(node, terminals):
    # [LAW:effects-at-boundaries] Keep timing metadata off both measured channels.
    with ExitStack() as stack:
        pairs = []
        for tty in terminals:
            pair = os.openpty() if tty else os.pipe()
            pairs.append([stack.enter_context(os.fdopen(fd, mode)) for fd, mode in zip(pair, ('rb', 'wb'))])
        metadata = Path('report.json')
        metadata.unlink(missing_ok=True)
        subprocess.run([node, 'writer.mjs', str(metadata)], stdin=subprocess.DEVNULL,
                       stdout=pairs[0][1], stderr=pairs[1][1], check=True, timeout=10,
                       env={'TERM': 'xterm-256color', 'TERM_PROGRAM': 'Alacritty', 'TERM_PROGRAM_VERSION': '0.11.0'})
        sample = json.loads(metadata.read_text())
        for tty, (reader, writer), info in zip(terminals, pairs, sample['writers'], strict=True):
            # [LAW:effects-at-boundaries] The final slave close can discard unread PTY output.
            received = bytearray()
            if tty:
                while select.select([reader], [], [], 0)[0]:
                    part = os.read(reader.fileno(), 4096)
                    if not part:
                        break
                    received.extend(part)
            writer.close()
            while True:
                try:
                    part = os.read(reader.fileno(), 4096)
                except OSError as exc:
                    if tty and exc.errno == errno.EIO:
                        break
                    raise
                if not part:
                    break
                received.extend(part)
            info.update(channel='pty' if tty else 'pipe', hex=received.hex())
        return sample


if __name__ == '__main__':
    node, version, sha, archive, destination = sys.argv[1:]
    data = dict(question='Q04.1', method='M04.2', utc=datetime.now(timezone.utc).isoformat(),
                node=version, package=archive, sha256=sha, recorder_sha256=digest(Path(__file__)),
                child_sha256=digest(Path('writer.mjs')), platform=sys.platform,
                trials=[trial(node, condition) for condition in itertools.product([True, False], repeat=2)])
    with open(destination, 'x') as handle:
        json.dump(data, handle, indent=2)
        handle.write('\n')
