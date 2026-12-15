"""M13.8. Only in one disposable foreground console or WSL PTY."""
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import time

SOURCE = Path(__file__).resolve()
REQUESTS = {
    "cursor": b"\x1b[3;7H\x1b[6n",
    "attributes": b"\x1b[c",
    "size": b"\x1b[18t",
    "unknown": b"\x1b]999;C8-control\x1b\\",
}


def publish(path, record):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(record), encoding="utf-8")
    tmp.replace(path)


def writer(folder, phase):
    # [LAW:verifiable-goals] A new process measures its own stdout. No grid is passed in.
    columns, rows = os.get_terminal_size(1)
    if columns < 16 or rows < 8:
        raise ValueError("no space for independent markers")
    frame = b"\x1b[0m\x1b[2J\x1b[H\x1b[48;2;0;255;0m"
    for top, left in [(2, 2), (2, columns - 6), (rows - 2, 2)]:
        for row in (top, top + 1):
            frame += f"\x1b[{row};{left}H      ".encode("ascii")
    frame += b"\x1b[0m\x1b[H"
    sent = os.write(1, frame)
    publish(folder / f"{phase}.json", dict(grid=[columns, rows], bytes=frame.hex(), sent=sent))
    if sent != len(frame):
        raise OSError("incomplete frame")


# [LAW:effects-at-boundaries] The same four requests use different kernel interfaces.
if os.name == "nt":
    import ctypes as ct
    from ctypes import wintypes as wt
    import msvcrt

    kernel = ct.WinDLL("kernel32", use_last_error=True)
    ui = ct.WinDLL("user32", use_last_error=True)
    kernel.GetConsoleWindow.restype = wt.HWND
    kernel.OpenProcess.restype = wt.HANDLE

    def checked(ok):
        if not ok:
            raise ct.WinError(ct.get_last_error())

    class InputRecord(ct.Structure):
        # INPUT_RECORD includes a DWORD-aligned union. Only KEY_EVENT has a character.
        _fields_ = [("kind", wt.WORD), ("down", wt.BOOL), ("repeat", wt.WORD),
                    ("vk", wt.WORD), ("scan", wt.WORD), ("char", wt.WCHAR), ("state", wt.DWORD)]

    def mapping():
        window = wt.HWND(kernel.GetConsoleWindow())
        if not window:
            return None
        observed = dict(owner=None, size=None, visible=bool(ui.IsWindowVisible(window)))
        rect, pid = wt.RECT(), wt.DWORD()
        if ui.GetWindowRect(window, ct.byref(rect)):
            observed["size"] = [rect.right - rect.left, rect.bottom - rect.top]
        if ui.GetWindowThreadProcessId(window, ct.byref(pid)):
            process = wt.HANDLE(kernel.OpenProcess(0x1000, False, pid))
            if process:
                try:
                    path, size = ct.create_unicode_buffer(4096), wt.DWORD(4096)
                    if kernel.QueryFullProcessImageNameW(process, 0, path, ct.byref(size)):
                        observed["owner"] = Path(path.value).name
                finally:
                    kernel.CloseHandle(process)
        return observed

    class Endpoint:
        def __init__(self):
            self.handles = [wt.HANDLE(msvcrt.get_osfhandle(i)) for i in range(3)]
            self.initial = self.modes()

        def modes(self):
            def mode(handle):
                flags = wt.DWORD()
                return flags.value if kernel.GetConsoleMode(handle, ct.byref(flags)) else None
            return dict(zip(("input", "output", "error"), map(mode, self.handles), strict=True))

        def enter(self, title):
            i, o = self.initial["input"], self.initial["output"]
            if i is None or o is None:
                raise OSError("unavailable console mode")
            checked(kernel.SetConsoleMode(self.handles[0], (i | 0x200) & ~0x6))
            checked(kernel.SetConsoleMode(self.handles[1], o | 0x5))
            checked(kernel.SetConsoleTitleW(title))

        def restore(self):
            for handle, key in zip(self.handles[:2], ("input", "output"), strict=True):
                if self.initial[key] is not None:
                    # Read back both even if the first restoration call fails.
                    kernel.SetConsoleMode(handle, self.initial[key])

        def grid(self):
            # Size, cursor, attributes, inclusive viewport rectangle, maximum size.
            info = (ct.c_short * 11)()
            checked(kernel.GetConsoleScreenBufferInfo(self.handles[1], info))
            return [info[7] - info[5] + 1, info[8] - info[6] + 1]

        def receive(self):
            # A window resize also signals the input handle. Read records, never block
            # waiting for text when the queue contains only a window event.
            handle = self.handles[0]
            pending = wt.DWORD()
            checked(kernel.GetNumberOfConsoleInputEvents(handle, ct.byref(pending)))
            if not pending.value:
                return b""
            records, n = (InputRecord * min(pending.value, 256))(), wt.DWORD()
            checked(kernel.ReadConsoleInputW(handle, records, len(records), ct.byref(n)))
            return "".join(event.char * event.repeat for event in records[:n.value]
                           if event.kind == 1 and event.down and event.char != "\0").encode("ascii", "replace")

        def foreground(self):
            # Window ownership is checked by the host. Windows has no PTY foreground pgrp.
            return None

else:
    import select
    import termios
    import tty

    def mapping():
        return None

    def remote_server_ancestor():
        pid = os.getppid()
        while pid > 1:
            try:
                directory = Path("/proc") / str(pid)
                if "/.vscode-server/" in os.readlink(directory / "exe"):
                    return True
                pid = int((directory / "stat").read_text().rsplit(")", 1)[1].split()[1])
            except OSError:
                return None
        return False

    class Endpoint:
        def __init__(self):
            self.initial = termios.tcgetattr(0)

        def modes(self):
            flags = termios.tcgetattr(0)
            def value(index):
                v = flags[6][index]
                return v if isinstance(v, int) else ord(v)
            return dict(iflag=flags[0], oflag=flags[1], cflag=flags[2], lflag=flags[3],
                        vmin=value(termios.VMIN), vtime=value(termios.VTIME))

        def enter(self, title):
            tty.setraw(0, termios.TCSANOW)

        def restore(self):
            termios.tcsetattr(0, termios.TCSANOW, self.initial)
            if termios.tcgetattr(0) != self.initial:
                raise OSError("incomplete termios reset")

        def grid(self):
            rows, columns = termios.tcgetwinsize(0)
            return [columns, rows]

        def receive(self):
            if not select.select([0], [], [], 0)[0]:
                return b""
            data = os.read(0, 4096)
            if not data:
                raise EOFError
            return data

        def foreground(self):
            return os.tcgetpgrp(0) == os.getpgrp()


def await_host(folder, marker):
    # [LAW:no-ambient-temporal-coupling] The desktop controls both paint barriers.
    deadline = time.monotonic() + 30
    while not (folder / marker).exists():
        if (folder / "abort").exists() or time.monotonic() >= deadline:
            raise TimeoutError(marker)
        time.sleep(.03)


def receive(endpoint, deadline, folder, key=False):
    raw = bytearray()
    while time.monotonic_ns() < deadline:
        raw.extend(endpoint.receive())
        if len(raw) > 4096:
            raise OverflowError("reply")
        if key:
            if (folder / "abort").exists():
                raise InterruptedError
            if raw:
                return raw.hex() if raw == b"x" else "excluded"
        time.sleep(.005)
    # [LAW:parse-dont-validate] Retain only the anticipated family of terminal replies.
    return raw.hex() if re.fullmatch(rb"(?:\x1b\[\??[0-9;]+[Rct])*", raw) else "excluded"


def sample(folder, endpoint, phase):
    row = dict(grid=endpoint.grid(), mapping=mapping(), probes={}, foreground=endpoint.foreground())
    subprocess.run([sys.executable, "-IB", str(SOURCE), str(folder), phase, "writer"],
                   check=True, timeout=5)
    row["writer"] = json.loads((folder / f"{phase}.json").read_bytes())
    for name, request in REQUESTS.items():
        started = time.monotonic_ns()
        sent = os.write(1, request)
        if sent != len(request):
            raise OSError("short request")
        response = receive(endpoint, started + 250_000_000, folder)
        row["probes"][name] = dict(request=request.hex(), sent=sent, response=response,
                                    elapsed_ns=time.monotonic_ns() - started)
    # Keep the cursor outside the top-left marker during both samples.
    if os.write(1, b"\x1b[H") != 3:
        raise OSError("incomplete cursor reset")
    row["final"] = endpoint.grid()
    return row


def main(folder, case):
    start = time.monotonic_ns()
    result = dict(case=case, python=platform.python_version(), system=platform.system(),
                  kernel=platform.release(), sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                  tty=[os.isatty(fd) for fd in range(3)], wsl="microsoft" in platform.release().lower(),
                  remote_server_ancestor=remote_server_ancestor() if os.name == "posix" else None,
                  samples=[], restored=False)
    path = folder / "child.json"
    pid = folder / "child.pid"
    stage = "identity"
    try:
        title = "C8_READY_" + case
        endpoint = Endpoint()
        result.update(before=endpoint.modes(), foreground=endpoint.foreground(), initial_mapping=mapping())
        if result["foreground"] is False or not all(result["tty"]):
            raise OSError("not a foreground console")
        try:
            stage = "activate"
            endpoint.enter(title)
            result["active"] = endpoint.modes()
            blank = f"\x1b]0;{title}\x07\x1b[0m\x1b[2J\x1b[H".encode("ascii")
            if os.write(1, blank) != len(blank):
                raise OSError("incomplete clear")
            pid.write_text(str(os.getpid()), encoding="ascii")
            publish(path, result)
            (folder / "ready").touch()
            for request, phase in [("draw1", "first"), ("draw2", "second")]:
                stage = request
                await_host(folder, request)
                stage = phase
                result["samples"].append(sample(folder, endpoint, phase))
                publish(path, result)
                (folder / phase).touch()
            stage = "input"
            key_start = time.monotonic_ns()
            result["key"] = receive(endpoint, key_start + 15_000_000_000, folder, key=True)
            result["key_ns"] = time.monotonic_ns() - key_start
            stage = "restore"
        finally:
            endpoint.restore()
            result["after"] = endpoint.modes()
            result["restored"] = result["after"] == result["before"]
    except Exception as error:
        # [LAW:no-silent-failure] Keep the failed stage, without paths or command lines.
        result.update(failure=stage, error=type(error).__name__, code=getattr(error, "winerror", None))
    finally:
        pid.unlink(missing_ok=True)
        result["elapsed_ns"] = time.monotonic_ns() - start
        publish(path, result)
        (folder / "done").touch()
    return int("failure" in result or not result["restored"])


if __name__ == "__main__":
    directory, label = Path(sys.argv[1]), sys.argv[2]
    if sys.argv[3:] == ["writer"]:
        writer(directory, label)
    else:
        raise SystemExit(main(directory, label))
