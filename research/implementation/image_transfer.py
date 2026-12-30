"""M10.6. Measure receiver media and exact DCS framing on private terminals."""
import base64
from contextlib import contextmanager
import hashlib
from multiprocessing.shared_memory import SharedMemory
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kitty_scroll import REPLIES, TILE, measure, ready, surface

RGB = base64.b64decode(TILE)
START, END = b"\x1b_G", b"\x1b\\"
WRAPPER = b"\x1bPtmux;"
PEER = """
import base64, hashlib, os, sys, termios, tty
p = sys.argv[1]
tile = base64.b64decode(sys.argv[2])
assert os.tcgetpgrp(0) == os.getpgrp()
flags = termios.tcgetattr(0)
tty.setraw(0)
try:
    with open(p, "xb") as f:
        f.write(tile)
    digest = hashlib.sha256(open(p, "rb").read()).hexdigest()
    frame = b"\\x1b_Ga=T,f=24,s=8,v=8,i=84,c=4,r=2,t=f;" + base64.b64encode(os.fsencode(p)) + b"\\x1b\\\\"
    sys.stdout.buffer.write(digest.encode() + b"\\n" + base64.b64encode(frame) + b"\\n")
    sys.stdout.buffer.flush()
    assert sys.stdin.buffer.read(1) == b"!"
    assert os.path.isfile(p) and hashlib.sha256(open(p, "rb").read()).hexdigest() == digest
    os.unlink(p)
    termios.tcsetattr(0, termios.TCSAFLUSH, flags)
    assert termios.tcgetattr(0) == flags
    sys.stdout.buffer.write(b"retained-and-removed\\n")
    sys.stdout.buffer.flush()
finally:
    termios.tcsetattr(0, termios.TCSAFLUSH, flags)
    if os.path.isfile(p):
        os.unlink(p)
"""


def wrap(frame):
    return WRAPPER + frame.replace(b"\x1b", b"\x1b\x1b") + END


def image(medium, reference, ident=84, size=b""):
    return START + f"a=T,f=24,s=8,v=8,i={ident},c=4,r=2,t={medium}".encode() + size + b";" + reference + END


def redact(raw, original):
    return original.replace(raw, b"<reference>").hex()


def tile(root, steps, frame, ref=None, wrapped=False):
    wire = wrap(frame) if wrapped else frame
    setup = b"\x1b[2J" + surface.CALIBRATION + b"\x1b[3;5H"
    if wrapped:
        steps["cursor_preflight"] = surface.ask(setup + b"\x1b[6n", REPLIES, .45)
        setup = b""
    measure(root, steps, "scrolled", setup + wire)
    result = steps["scrolled"]
    result["frame_bytes"] = len(frame)
    result["wire_bytes"] = len(wire)
    result["attempts"] = 1
    if ref:
        result["sent"] = redact(ref, bytes.fromhex(result["sent"]))
    measure(root, steps, "deleted", (wrap(START + b"a=d,d=I,i=84" + END) if wrapped else
            START + b"a=d,d=I,i=84" + END))


def line(stream, proc):
    import select

    if not select.select([stream], [], [], 6)[0]:
        raise RuntimeError("SSH peer timeout")
    data = bytearray()
    while len(data) < 4096:
        if not select.select([stream], [], [], 6)[0]:
            raise RuntimeError("SSH peer line timeout")
        part = os.read(stream.fileno(), 1)
        if part in (b"", b"\n"):
            return bytes(data).rstrip(b"\r")
        data.extend(part)
    raise RuntimeError(f"SSH peer frame exceeded limit, exit {proc.poll()}")


def remote(root, row, config, accessible):
    import uuid

    path = "/tmp/tc-rgb-" + uuid.uuid4().hex
    asset = Path(path)
    if accessible:
        asset.write_bytes(RGB)
    command = shlex.join(["/usr/bin/python3", "-c", PEER, path, TILE.decode()])
    try:
        with subprocess.Popen(["/usr/bin/ssh", "-q", "-F", config, "-tt", "tc-d102", command],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as peer:
            try:
                row["sender_sha256"] = line(peer.stdout, peer).decode()
                frame = base64.b64decode(line(peer.stdout, peer), validate=True)
                ref = base64.b64encode(os.fsencode(path))
                if frame != image("f", ref) or row["sender_sha256"] != hashlib.sha256(RGB).hexdigest():
                    raise RuntimeError("unexpected sender frame")
                row["receiver_file"] = asset.exists()
                tile(root, row, frame, ref)
                peer.stdin.write(b"!")
                peer.stdin.flush()
                row["sender_cleanup"] = line(peer.stdout, peer) == b"retained-and-removed"
                row["peer_exit"] = peer.wait(timeout=6)
            finally:
                if peer.poll() is None:
                    peer.kill()
    finally:
        asset.unlink(missing_ok=True)
    row["receiver_cleanup"] = not asset.exists()


@contextmanager
def segment():
    mem = SharedMemory(create=True, size=len(RGB), track=False)
    try:
        mem.buf[:len(RGB)] = RGB
        yield mem
    finally:
        mem.close()
        try:
            mem.unlink()
        except FileNotFoundError:
            pass


def present(name):
    try:
        existing = SharedMemory(name=name, track=False)
    except FileNotFoundError:
        return False
    existing.close()
    return True


def observe(root, route, row, config):
    row["raster_sha256"] = surface.digest(Path(__file__).with_name("kitty_scroll.py"))
    if route == "direct":
        identity = subprocess.check_output(["/usr/bin/ssh", "-q", "-F", config, "tc-d102",
            "/usr/bin/sw_vers && /usr/bin/ssh -V && /usr/bin/python3 --version"],
            stderr=subprocess.STDOUT, text=True, timeout=6)
        row["peer"] = identity.splitlines()
    with surface.owner(row):
        ready(root, row)
        if route == "tmux":
            tile(root, row.setdefault("wrapped", {}), image("d", TILE), wrapped=True)
            return
        tile(root, row.setdefault("inline", {}), image("d", TILE))
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "receiver-tile"
            path.write_bytes(RGB)
            ref = base64.b64encode(os.fsencode(path))
            tile(root, row.setdefault("file", {}), image("f", ref), ref)
        row["file"]["removed"] = not path.exists()
        with segment() as mem:
            ref = base64.b64encode(("/" + mem.name).encode())
            arm = row["shared"] = {"present_before": present(mem.name)}
            tile(root, arm, image("s", ref, size=b",S=192"), ref)
            arm["present_after_receiver"] = present(mem.name)
        row["shared"]["present_after"] = present(mem.name)
        tile(root, row.setdefault("shared_missing", {}), image("s", ref, size=b",S=192"), ref)
        remote(root, row.setdefault("ssh_visible", {}), config, True)
        remote(root, row.setdefault("ssh_guest_only", {}), config, False)


if __name__ == "__main__":
    surface.run("Q10.1", "M10.6", observe, timeout=35)
