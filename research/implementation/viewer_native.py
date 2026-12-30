"""M10.7. Installed connection caller and two independent Kitty receivers."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kitty_scroll import measure, ready, surface


def request(address, **message):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as peer:
        peer.settimeout(6)
        peer.connect(address)
        peer.sendall(json.dumps(message).encode() + b"\n")
        with peer.makefile("rb") as replies:
            result = json.loads(replies.readline(16384))
    if "error" in result:
        raise RuntimeError(result["error"])
    return result


def resize(root, columns, rows):
    surface.control(root, "resize-os-window", "--width", str(columns), "--height", str(rows))
    end = time.monotonic() + 3
    while tuple(os.get_terminal_size(1)) != (columns, rows):
        if time.monotonic() > end:
            raise RuntimeError("private grid did not resize")
        time.sleep(.025)


def child(root, route, row, address, who):
    def call(op, **params):
        return request(address, op=op, **params)

    def draw(name, **params):
        mark = row[name] = {"plan":call("plan", key=name, **params)}
        mark["commit"] = call("write", key=name)
        data = bytes.fromhex(mark["commit"]["wire"])
        if not data:
            raise RuntimeError("selected tile did not reach writer")
        measure(root, mark, "scrolled", data)
        mark["receipt"] = call("placed", key=name)

    def erase(name):
        mark = row[name] = {"plan":call("removal")}
        mark["commit"] = call("erase")
        data = bytes.fromhex(mark["commit"]["wire"])
        if not data:
            raise RuntimeError("current tile has no removal")
        measure(root, mark, "deleted", data)
        mark["receipt"] = call("removed")

    with surface.owner(row):
        if who == "B":
            resize(root,64,20)
        ready(root,row)
        cols, rows = os.get_terminal_size(1)
        surface.emit(b"\x1b[7;1H[viewer-" + who.encode() + b"]")
        row["attach"] = call("attach", who=who, columns=cols, rows=rows)
        if who == "A":
            draw("initial")
            measure(root,row,"scrolled",b"\x1b[S" + surface.CALIBRATION)
            row["scroll_notice"] = call("scroll")
            draw("after_scroll", moved=True)
            resize(root,64,20)
            row["resize_notice"] = call("resize",columns=64,rows=20)
            measure(root,row,"before_resize_paint",surface.CALIBRATION)
            draw("after_resize")
            erase("clean_A")
            draw("last_A")
            row["deferred"] = call("defer")
        else:
            row["old"] = call("deliverOld")
            old = bytes.fromhex(row["old"]["wire"])
            measure(root,row,"before_B",old)
            draw("paint_B")
            erase("clean_B")


def collect(app, node, caller):
    exe = Path(app) / "Contents/MacOS/kitty"
    result = {"question":"Q10.1","method":"M10.7","binary_sha256":surface.digest(exe),
              "build":subprocess.check_output([exe,"--version"],text=True).strip(),"runs":{}}
    with tempfile.TemporaryDirectory(prefix="tc-view-", dir="/tmp") as temporary:
        address = str(Path(temporary) / "caller")
        with subprocess.Popen([node, caller, address], stdout=subprocess.DEVNULL) as host:
            try:
                deadline = time.monotonic() + 4
                while not Path(address).exists():
                    if host.poll() is not None or time.monotonic() > deadline:
                        raise RuntimeError("installed native caller unavailable")
                    time.sleep(.01)
                for recipient in ("A","B"):
                    run = result["runs"][recipient] = {}
                    with tempfile.TemporaryDirectory(prefix="tc-kitty-", dir="/tmp") as workspace:
                        surface.launch(Path(workspace), exe, Path(__file__), "direct", run, [address,recipient], 23)
                    run["removed"] = not Path(workspace).exists()
                result["closed"] = request(address, op="close")
                result["exit"] = host.wait(timeout=4)
            finally:
                if host.poll() is None:
                    host.terminate()
    print(json.dumps(result))


if __name__ == "__main__":
    if sys.argv[1] == "--child":
        root = Path(sys.argv[2])
        row = {}
        try:
            child(root, *sys.argv[3:4], row, *sys.argv[4:])
        except Exception as error:
            row["failure"] = type(error).__name__
            row["control"] = str(error)[:180]
        finally:
            (root / "sample").write_text(json.dumps(row))
    else:
        collect(*sys.argv[1:])
