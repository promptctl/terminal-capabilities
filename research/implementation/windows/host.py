"""M13.8 desktop observer for one private launch on a disposable Windows VM."""
import ctypes as C
from ctypes import wintypes as W
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

from PIL import ImageChops, ImageGrab
import psutil


def patches(image):
    # [LAW:verifiable-goals] Find solid areas without using the expected grid as a search hint.
    r, g, b = image.convert("RGB").split()
    mask = ImageChops.subtract(g, ImageChops.lighter(r, b)).point(lambda value: 255 if value > 80 else 0)
    pixels = mask.tobytes()
    blocks, active = [], {}
    for y in range(image.height + 1):
        line = pixels[y * image.width:(y + 1) * image.width]
        spans = {m.span() for m in re.finditer(b"\xff{16,}", line)}
        for (left, right), top in active.items():
            if (left, right) not in spans and y - top >= 8:
                blocks.append([left, top, right, y])
        active = {span: active.get(span, y) for span in spans}
    return dict(size=list(image.size), patches=sorted(blocks, key=lambda p: (p[1], p[0])),
                green=mask.histogram()[255])


def until(seconds, check):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        value = check()
        if value:
            return value
        time.sleep(.08)
    raise TimeoutError


def file_version(path):
    version = C.windll.version
    size = version.GetFileVersionInfoSizeW(path, None)
    if not size:
        return None
    data = C.create_string_buffer(size)
    info = C.POINTER(W.DWORD)()
    length = W.UINT()
    if (version.GetFileVersionInfoW(path, 0, size, data)
            and version.VerQueryValueW(data, "\\", C.byref(info), C.byref(length)) and length.value >= 16):
        return ".".join(map(str, (info[2] >> 16, info[2] & 0xffff, info[3] >> 16, info[3] & 0xffff)))
    return None


def owner(hwnd):
    pid = W.DWORD()
    C.windll.user32.GetWindowThreadProcessId(hwnd, C.byref(pid))
    return pid.value


def visible():
    found = set()

    @C.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
    def visit(hwnd, _):
        if C.windll.user32.IsWindowVisible(hwnd):
            found.add(hwnd)
        return True

    if not C.windll.user32.EnumWindows(visit, 0):
        raise C.WinError()
    return found


def rectangle(hwnd):
    rect = W.RECT()
    if not C.windll.user32.GetWindowRect(hwnd, C.byref(rect)):
        raise C.WinError()
    return rect.left, rect.top, rect.right, rect.bottom


def identify(config, baseline, pids, launcher, row):
    # [LAW:parse-dont-validate] Association needs a new window, a serving process and a ready child.
    expected = Path(config["exe"])
    candidates = []
    for hwnd in visible() - baseline:
        pid = owner(hwnd)
        if not pid or pid in pids:
            continue
        try:
            process = psutil.Process(pid)
            path = process.exe()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        title = C.create_unicode_buffer(1024)
        C.windll.user32.GetWindowTextW(hwnd, title, len(title))
        marker = "C8_READY_" + config["case"] in title.value
        if config["app"] == "console":
            if not marker or (pid != launcher.pid and Path(path).name.lower() not in
                              ("conhost.exe", "openconsole.exe", "windowsterminal.exe")):
                continue
        elif Path(path) != expected:
            continue
        left, top, right, bottom = rectangle(hwnd)
        if right > left and bottom > top:
            candidates.append((hwnd, process, path, marker))
    row["candidates"] = len(candidates)
    if len(candidates) != 1:
        return None
    hwnd, process, path, marker = candidates[0]
    row.update(owner=Path(path).name, version=file_version(path), match=True, marker=marker,
               launcher_owner=process.pid == launcher.pid)
    return hwnd, process


def focused(window):
    hwnd, process = window
    return (process.is_running() and owner(hwnd) == process.pid and C.windll.user32.IsWindowVisible(hwnd)
            and C.windll.user32.GetForegroundWindow() == hwnd)


def place(window, size):
    hwnd, process = window
    gui = C.windll.user32
    if not process.is_running() or owner(hwnd) != process.pid:
        raise RuntimeError("window changed")
    gui.ShowWindowAsync(hwnd, 9)  # SW_RESTORE
    gui.SetForegroundWindow(hwnd)
    until(3, lambda: focused(window))
    # [LAW:effects-at-boundaries] Change only the outer window. Measure actual bounds after snapping.
    if not gui.SetWindowPos(hwnd, None, 4, 4, *size, 0x4000):  # SWP_ASYNCWINDOWPOS
        raise C.WinError()
    last = None
    stable = 0
    deadline = time.monotonic() + 4
    while time.monotonic() < deadline:
        time.sleep(.12)
        current = rectangle(hwnd)
        stable = stable + 1 if current == last else 0
        if stable >= 4 and focused(window):
            return
        last = current
    raise TimeoutError


def measure(window, wait):
    # [LAW:effects-at-boundaries] Sample only the identified rectangle. Do not retain images.
    deadline = time.monotonic() + wait
    while True:
        if not focused(window):
            raise RuntimeError("foreground changed")
        box = rectangle(window[0])
        sample = patches(ImageGrab.grab(bbox=box))
        if not focused(window) or box != rectangle(window[0]):
            raise RuntimeError("unstable frame")
        sample["focused"] = True
        if len(sample["patches"]) >= 3 or time.monotonic() >= deadline:
            return sample
        time.sleep(.15)


def send_key(window):
    # [LAW:verifiable-goals] Only the guest's input record can establish receipt.
    class Key(C.Structure):
        _fields_ = [("kind", W.DWORD), ("alignment", W.DWORD), ("vk", W.WORD), ("scan", W.WORD),
                    ("flags", W.DWORD), ("time", W.DWORD), ("extra", C.c_size_t), ("pad", C.c_ulonglong)]

    keys = (Key * 2)(Key(kind=1, vk=ord("X")), Key(kind=1, vk=ord("X"), flags=2))
    if C.sizeof(Key) != 40 or not focused(window):
        raise RuntimeError("no verified x64 foreground")
    if C.windll.user32.SendInput(2, keys, C.sizeof(Key)) != 2:
        raise C.WinError()


def cleanup(proc, window, result):
    gui = C.windll.user32
    hwnd, process = window if window else (None, None)

    def closed():
        return proc.poll() is not None and (not window or not process.is_running())

    # [LAW:no-ambient-temporal-coupling] Give the editor its terminal-close event before WM_CLOSE.
    deadline = time.monotonic() + (5 if result["app"] == "vscode" else 1)
    while not closed() and time.monotonic() < deadline:
        time.sleep(.1)
    if window and process.is_running() and owner(hwnd) == process.pid:
        result["close_requested"] = bool(gui.PostMessageW(hwnd, 0x0010, 0, 0))
        deadline = time.monotonic() + 5
        while not closed() and time.monotonic() < deadline:
            time.sleep(.1)
    if not closed():
        result["forced"] = True
        roots = [process] if window and process.is_running() else []
        if proc.poll() is None:
            roots.append(psutil.Process(proc.pid))
        owned = set(roots)
        for root in roots:
            owned.update(root.children(recursive=True))
        for item in owned:
            try:
                item.terminate()
            except psutil.NoSuchProcess:
                continue
        _, alive = psutil.wait_procs(owned, timeout=4)
        result["remaining"] = len(alive)
    result.update(exit=proc.poll(), closed=closed() and (not window or owner(hwnd) != process.pid))


def observe(config, folder, result):
    gui = C.windll.user32
    gui.GetForegroundWindow.restype = W.HWND
    gui.SetProcessDPIAware()
    screen = [gui.GetSystemMetrics(0), gui.GetSystemMetrics(1)]
    result["screen"] = screen
    maximum = [screen[0] - 40, screen[1] - 80]
    baseline, pids = visible(), set(psutil.pids())
    console = config["app"] == "console"
    window = None
    info = subprocess.STARTUPINFO()
    info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    info.wShowWindow = 1  # SW_SHOWNORMAL
    errors = tempfile.TemporaryFile()
    proc = subprocess.Popen([config["exe"], *config["args"]], startupinfo=info,
                            creationflags=subprocess.CREATE_NEW_CONSOLE if console else 0,
                            **({} if console else dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                                       stderr=errors)))
    try:
        result["stage"] = "ready"
        until(145 if config["app"] == "vscode" else 35, (folder / "ready").exists)
        result["ready"] = True
        result["stage"] = "process"
        if config["target"] == "native":
            guest = psutil.Process(int((folder / "child.pid").read_text()))
            result["child_launched"] = guest.pid == proc.pid or proc.pid in [p.pid for p in guest.parents()]
        if console:
            result["console_children"] = [
                dict(name=p.name(), version=file_version(p.exe())) for p in guest.children()
                if p.name().lower() in ("conhost.exe", "openconsole.exe")]
        result["stage"] = "window"
        result["window"] = {}
        window = until(7, lambda: identify(config, baseline, pids, proc, result["window"]))
        result["stage"] = "blank"
        x, y, right, bottom = rectangle(window[0])
        place(window, [min(right - x, maximum[0]), min(bottom - y, maximum[1])])
        result["blank"] = measure(window, 0)
        for index, name in enumerate(("first", "second"), 1):
            result["stage"] = name
            (folder / f"draw{index}").touch()
            until(10, (folder / name).exists)
            result[name] = measure(window, 5)
            if index == 1:
                result["stage"] = "resize"
                size = [limit if n < limit - delta else n - delta
                        for n, limit, delta in zip(result[name]["size"], maximum, (170, 110), strict=True)]
                result["resize"] = dict(requested=size, applied=False)
                place(window, size)
                result["resize"]["applied"] = True
        if config["app"] == "vscode":
            result["stage"] = "editor"
            editor = folder / "editor.json"
            until(5, lambda: editor.exists() and json.loads(editor.read_bytes())["stage"] == "refocused")
        result["stage"] = "input"
        send_key(window)
        result["sent"] = "78"
        until(18, (folder / "done").exists)
        result.update(stage="completed", done=True)
    finally:
        if not result["done"]:
            (folder / "abort").touch()
        cleanup(proc, window, result)
        errors.seek(0)
        diagnostics = errors.read(65536).lower()
        result["diagnostics"] = [term for term in ("opengl", "adapter", "webgpu", "error", "panic", "failed")
                                 if term.encode() in diagnostics]
        errors.close()


def main(launch, folder):
    config = json.loads(launch.read_bytes())
    result = {k: config[k] for k in ("case", "app", "target", "version")}
    result.update(stage="launch", ready=False, done=False, forced=False)
    start = time.monotonic()
    try:
        observe(config, folder, result)
    except Exception as error:
        # [LAW:no-silent-failure] Paths and command lines in OS exception messages stay private.
        result.update(error=type(error).__name__, winerror=getattr(error, "winerror", None))
    result["elapsed_ms"] = round((time.monotonic() - start) * 1000)
    (folder / "host.json").write_text(json.dumps(result, indent=2), encoding="utf8")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
