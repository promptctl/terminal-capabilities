"""Feed E04 to kitty's VT parser inside a disposable +runpy process."""
import hashlib
import json
from pathlib import Path
import platform
from time import monotonic_ns

from kitty.constants import str_version
from kitty.fast_data_types import Screen, set_options
from kitty.options.types import defaults


def parse(frame):
    started = monotonic_ns()
    screen = Screen(None, 24, 80, 100, 10, 20, 0, None)
    payload = bytes.fromhex(frame["frame_hex"])
    pending = memoryview(payload)
    while pending:
        count = screen.test_commit_write_buffer(pending, screen.test_create_write_buffer())
        if not 0 < count <= len(pending):
            raise RuntimeError("parser did not consume the input")
        pending = pending[count:]
        screen.test_parse_written_data(None)
    line = screen.line(0)
    cells = [line.cursor_from(i) for i in range(len(str(line)))]
    return dict(host=frame["host"], features=frame["features"], text=str(line),
                frame_sha256=hashlib.sha256(payload).hexdigest(),
                uri=[screen.hyperlink_at(i, 0) for i in range(len(cells))],
                underline=[c.decoration for c in cells], inverse=[c.reverse for c in cells],
                elapsed_ns=monotonic_ns() - started)


# [LAW:effects-at-boundaries] The parser starts without options in this process.
source = Path("research/evidence/E04.json").read_bytes()
frames = json.loads(source)["frames"]
pilot = parse(frames[0])
set_options(defaults)
print(json.dumps(dict(method="M02.2", questions=["Q02.1", "Q03.1"], kitty=str_version,
                      system=platform.system(), release=platform.release(), arch=platform.machine(),
                      source_sha256=hashlib.sha256(source).hexdigest(),
                      recorder_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                      uninitialized=pilot, allow_hyperlinks=defaults.allow_hyperlinks,
                      frames=[parse(frame) for frame in frames]), indent=2))
