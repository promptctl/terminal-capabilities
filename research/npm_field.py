"""Collect M20.1 offline from the installed npm on private pipes and disposable PTYs."""
import errno
import hashlib
import json
import os
import platform
import select
import shutil
import stat
import subprocess
import sys
import tempfile
import termios
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from time import monotonic_ns

HERE = Path(__file__).resolve()
ADAPTER = HERE.with_name("npm-display.mjs")
if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(HERE.parent))
from read_npm import ENV, trials


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sink(readers, writers, pty):
    read, write = os.openpty() if pty else os.pipe()
    readers.callback(os.close, read)
    writers.callback(os.close, write)
    if pty:
        termios.tcsetwinsize(write, (24, 80))
    if os.isatty(write):
        grid = list(reversed(termios.tcgetwinsize(write)))
        kind = "pty"
    elif stat.S_ISFIFO(os.fstat(write).st_mode):
        kind, grid = "pipe", None
    else:
        raise RuntimeError("Expected PTY or pipe")
    return read, write, dict(kind=kind, grid=grid, reads=[], eof=False)


def drain(sinks, start, root):
    """Simultaneous reads through hangup, retaining per-sink order and original chunk sizes."""
    pending = sinks.copy()
    buffers = {fd: bytearray() for fd in sinks}
    try:
        while pending:
            left = 10 - (monotonic_ns() - start) / 1e9
            ready = select.select(list(pending), [], [], max(left, 0))[0]
            if not ready or left <= 0:
                raise TimeoutError("Unfinished sink after 10 s")
            for fd in ready:
                result = pending[fd]
                try:
                    data = os.read(fd, 8192)
                except OSError as exc:
                    # Linux PTY masters report EIO after the last slave closes.
                    if result["kind"] != "pty" or exc.errno != errno.EIO:
                        raise
                    data = b""
                elapsed = monotonic_ns() - start
                if data:
                    result["reads"].append([elapsed, len(data)])
                    buffers[fd].extend(data)
                    if len(buffers[fd]) > 65536:
                        raise ValueError("Excess output")
                else:
                    result.update(eof=True, end_ns=elapsed)
                    del pending[fd]
    finally:
        for fd, raw in buffers.items():
            encoded = bytes(raw).replace(os.fsencode(root), b"<fixture>")
            sinks[fd].update(utf8=encoded.decode(), bytes=len(encoded),
                             replacements=raw.count(os.fsencode(root)))


def run(case, node, cli, root):
    request = case["request"]
    project = root / "project"
    project.mkdir()
    (root / "home").mkdir()
    for filename in ("user.npmrc", "global.npmrc"):
        (root / filename).touch()
    manifest = project / "package.json"
    manifest.write_text(json.dumps(request["manifest"]))
    env = {k: v.replace("<fixture>", str(root)) for k, v in (ENV | request["env"]).items()}
    entry = ([ADAPTER, cli, request["writer"], request["message"]]
             if "writer" in request else [cli])
    route = request["route"]
    with ExitStack() as readers, ExitStack() as writers:
        # [LAW:effects-at-boundaries] One kernel pipe for 2>&1. Never reassemble separate reads.
        out = sink(readers, writers, route == "ptys")
        err = out if route == "merged" else sink(readers, writers, route in ("ptys", "split"))
        actual = {"merged": out} if out is err else {"stdout": out, "stderr": err}
        case["sinks"] = {key: meta for key, (_, _, meta) in actual.items()}
        start = monotonic_ns()
        with subprocess.Popen([node, *entry, *request["argv"]], cwd=project, env=env,
                              stdin=subprocess.DEVNULL, stdout=out[1], stderr=err[1],
                              start_new_session=True) as child:
            try:
                writers.close()
                drain({fd: meta for fd, _, meta in actual.values()}, start, root)
                child.wait(timeout=5)
            finally:
                if child.poll() is None:
                    child.kill()
                case.update(exit=child.wait(timeout=5), elapsed_ns=monotonic_ns() - start)
    if json.loads(manifest.read_bytes()) != request["manifest"] or (project / "node_modules").exists():
        raise ValueError("Changed fixture")


def executable(name):
    filename = shutil.which(name)
    if not filename:
        raise FileNotFoundError(f"{name} is required on PATH")
    return Path(filename).resolve(strict=True)


def collect(record):
    node, cli = map(executable, ("node", "npm"))
    if cli.name != "npm-cli.js":
        raise ValueError("Expected installed npm symlink to npm-cli.js")
    npm = cli.parent.parent
    versions = {}
    for pkg in ("npm", "proc-log", "@npmcli/config", "chalk", "supports-color", "@npmcli/redact"):
        directory = npm if pkg == "npm" else npm / "node_modules" / pkg
        versions[pkg] = json.loads((directory / "package.json").read_bytes())["version"]
    node_info = subprocess.check_output([node, "-p", "process.version + ' ' + process.arch"],
                                        env={}, timeout=5).decode().strip()
    record.update(versions=versions, node=node_info, node_sha256=digest(node),
                  npm_sha256={p: digest(npm / p) for p in (
                      "bin/npm-cli.js", "lib/commands/ls.js", "lib/utils/display.js", "lib/utils/format.js",
                      "node_modules/@npmcli/config/lib/definitions/definitions.js")})
    for name, request in trials():
        case = record["cases"][name] = dict(request=request, timestamp=datetime.now(timezone.utc).isoformat())
        directory = tempfile.TemporaryDirectory(dir="/tmp", prefix="tc-npm-")
        root = Path(directory.name).resolve()
        case["prefix_bytes"] = len(os.fsencode(root))
        try:
            with directory:
                run(case, node, cli, root)
        finally:
            case["removed"] = not root.exists()
        if not case["removed"]:
            raise RuntimeError("Private fixture remains")


if __name__ == "__main__":
    record = dict(question="Q20.1", method="M20.1", timestamp=datetime.now(timezone.utc).isoformat(),
                  recorder_sha256=digest(HERE), display_sha256=digest(ADAPTER),
                  protocol_sha256=digest(HERE.with_name("read_npm.py")),
                  python=platform.python_version(), system=platform.system(), kernel=platform.release(),
                  arch=platform.machine(), os_version=platform.mac_ver()[0], env=ENV,
                  stdin="devnull", cwd="<fixture>/project", user_and_global_npmrc="empty",
                  bytes="UTF-8 with private root replaced by <fixture>. Reads are [ns, original bytes].",
                  cases={})
    try:
        collect(record)
    except Exception as error:
        record["failure"] = type(error).__name__
        raise
    finally:
        print(json.dumps(record, indent=2))
