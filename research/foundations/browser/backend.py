"""The writer owns a PTY slave. The widget can speak only through its master."""
import fcntl
import json
import os
import select
import struct
import sys
import termios
import time
import tty

master, writer = os.openpty()
initial = termios.tcgetattr(writer)


def size(fd):
    rows, cols, x, y = struct.unpack("HHHH", fcntl.ioctl(fd, termios.TIOCGWINSZ, bytes(8)))
    return [cols, rows, x, y]


def read(fd):
    if not select.select([fd], [], [], 2)[0]:
        raise TimeoutError("no delivery")
    return os.read(fd, 512)


def emit(**row):
    print(json.dumps(dict(ns=time.monotonic_ns() - start, **row)), flush=True)


start = time.monotonic_ns()
try:
    tty.setraw(writer, termios.TCSANOW)
    for line in sys.stdin:
        event = json.loads(line)
        if "reply" in event:
            raw = bytes.fromhex(event["reply"])
            os.write(master, raw)
            emit(received=read(writer).hex())
            continue
        if event["forward"]:
            cols, rows = event["widget"][:2]
            # A common cells-only bridge leaves the pixel pair unspecified.
            fcntl.ioctl(master, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
        os.write(writer, b"\x1b[999;999H\x1b[6n")
        emit(master=size(master), writer=size(writer), request=read(master).hex())
finally:
    termios.tcsetattr(writer, termios.TCSAFLUSH, initial)
    restored = termios.tcgetattr(writer) == initial
    os.close(master)
    os.close(writer)
    emit(restored=restored)
