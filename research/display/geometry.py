"""M16.4b · The writer speaks through a different PTY from /dev/tty."""
import fcntl
import json
import os
import select
import signal
import struct
import sys
import termios
import time
import tty


def emit(**row):
    print(json.dumps(dict(ns=time.monotonic_ns() - start, **row)), flush=True)


def size(fd):
    rows, columns, width, height = struct.unpack("HHHH", fcntl.ioctl(fd, termios.TIOCGWINSZ, bytes(8)))
    return [columns, rows, width, height]


def resize(fd, columns, rows):
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, columns, 0, 0))


def transfer(source, destination, data):
    sent = os.write(source, data)
    received = b""
    until = time.monotonic() + 2
    while len(received) < sent and select.select([destination], [], [], max(0, until-time.monotonic()))[0]:
        part = os.read(destination, 512)
        if not part:
            break
        received += part
    return received.hex()


start = time.monotonic_ns()
os.setsid()
signal.signal(signal.SIGHUP, signal.SIG_IGN)
controller, control = os.openpty()
master, writer = os.openpty()
fcntl.ioctl(control, termios.TIOCSCTTY, 0)
current = os.open("/dev/tty", os.O_RDWR)
initial = termios.tcgetattr(writer)
body = b"\x1b[2J\x1b[999;999HX\x1b[6n\x1b[14t\x1b[16t\x1b[18t"
try:
    resize(control, 37, 11)
    tty.setraw(writer, termios.TCSANOW)
    emit(python=sys.version.split()[0], distinct=os.ttyname(control) != os.ttyname(writer),
         foreground=os.tcgetpgrp(current) == os.tcgetpgrp(control) == os.getpgrp())
    for line in sys.stdin:
        event = json.loads(line)
        if "reply" in event:
            emit(received=transfer(master, writer, bytes.fromhex(event["reply"])))
        else:
            if event["forward"]:
                resize(writer, *event["grid"])
            emit(writer=size(writer), master=size(master), controlling=size(current), control=size(control),
                 request=body.hex(), delivered=transfer(writer, master, body))
finally:
    # The final reply has been read. Only the private PTY remains.
    termios.tcsetattr(writer, termios.TCSAFLUSH, initial)
    final = termios.tcgetattr(writer)
    for fd in (current, writer, master, control, controller):
        os.close(fd)
    emit(restored=final == initial, closed=True, before=initial[3], after=final[3])
