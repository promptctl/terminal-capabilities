"""Record M06.1 delivery on private raw PTYs. Only the recorder needs AsyncSSH."""
import array
import asyncio
import fcntl
import hashlib
import json
import os
import platform
import select
import socket
import termios
import tty
from contextlib import asynccontextmanager, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from time import monotonic_ns

import asyncssh
import cryptography


@asynccontextmanager
async def ssh_channel(setup):
    """A binary subsystem on a connected UNIX socket pair, with both endpoints here."""
    host, user = (asyncssh.generate_private_key("ssh-ed25519") for _ in range(2))
    ready = asyncio.get_running_loop().create_future()
    options = dict(config=None, encoding=None, gss_host=None, agent_forwarding=False,
                   x509_trusted_certs=None, x509_trusted_cert_paths=[])
    left, right = socket.socketpair()
    with left, right:
        server, client = await asyncio.gather(
            asyncssh.run_server(
                left, **options, server_host_keys=[host], process_factory=ready.set_result,
                authorized_client_keys=asyncssh.import_authorized_keys(user.export_public_key().decode()),
                allow_pty=False, rdns_lookup=False),
            asyncssh.connect(
                "localhost", sock=right, **options, username="fixture", client_keys=[user],
                agent_path=None, known_hosts=([host.convert_to_public()], [], [])))
        async with server, client:
            tx, rx, err = await client.open_session(subsystem="cpr", request_pty=False, encoding=None)
            relay = await ready
            setup.update(subsystem=relay.subsystem, socket=left.family.name,
                         cipher=client.get_extra_info("recv_cipher"),
                         return_cipher=client.get_extra_info("send_cipher"))

            async def transfer(direction, data):
                # A program on the server sends terminal queries to the client.
                writer, reader = ((relay.stdout, rx) if direction == "out"
                                  else (tx, relay.stdin))
                writer.write(data)
                await writer.drain()
                received = bytearray()
                while len(received) < len(data):
                    chunk = await reader.read(4096)
                    if not chunk:
                        raise EOFError("SSH channel closed")
                    received.extend(chunk)
                return bytes(received)

            yield transfer
            # [LAW:no-silent-failure] Check both streams through EOF, including stderr.
            tx.write_eof()
            if await relay.stdin.read(4096):
                raise ValueError("trailing SSH client data")
            relay.exit(0)
            if await rx.read(4096) or await err.read(4096):
                raise ValueError("trailing SSH server data")
            await tx.wait_closed()
        setup["closed"] = left.fileno() == right.fileno() == -1
        if not setup["closed"]:
            raise ValueError("SSH sockets still open")


@asynccontextmanager
async def direct(setup):
    async def transfer(direction, data):
        return data
    yield transfer


def chunks(fd, until, minimum=None):
    """Read whole chunks up to a deadline. Never trim to the expected payload."""
    size = 0
    while minimum is None or size < minimum:
        seconds = max(0, (until - monotonic_ns()) / 1e9)
        if not select.select([fd], [], [], seconds)[0]:
            if monotonic_ns() >= until:
                break
            continue
        chunk = os.read(fd, 4096)
        size += len(chunk)
        if not chunk or size > 4096:
            raise ValueError("closed PTY or excess data")
        yield chunk


def receive(fd, minimum):
    return b"".join(chunks(fd, monotonic_ns() + 10**9, minimum))


def write(fd, data):
    if os.write(fd, data) != len(data):
        raise ValueError("short PTY write")


class Trial:
    def __init__(self, origin, events, transfer):
        self.origin = origin
        self.events = events
        self.transfer = transfer
        self.requests = 0

    def log(self, action, value=None, *, at=None):
        self.events.append([monotonic_ns() - self.origin if at is None else at,
                            action, value.hex() if isinstance(value, bytes) else value])

    @contextmanager
    def terminal(self):
        master, slave = os.openpty()
        self.master, self.slave = master, slave
        with os.fdopen(master, "rb+", buffering=0), os.fdopen(slave, "rb+", buffering=0):
            original = termios.tcgetattr(slave)
            try:
                tty.setraw(slave, termios.TCSANOW)
                expected = original.copy()
                expected[6] = original[6].copy()
                tty.cfmakeraw(expected)
                if termios.tcgetattr(slave) != expected:
                    raise ValueError("raw mode readback failed")
                os.set_blocking(master, False)
                os.set_blocking(slave, False)
                self.log("raw")
                yield
                if select.select([master, slave], [], [], 0)[0]:
                    raise ValueError("unread PTY data after observation")
            finally:
                # Darwin sets PENDIN on re-entering canonical mode without a flush.
                # This PTY is disposable and both readers have already retired.
                termios.tcsetattr(slave, termios.TCSAFLUSH, original)
                restored = termios.tcgetattr(slave) == original
                self.log("restored", restored)
                if not restored:
                    raise ValueError("terminal settings not restored")
        self.log("closed")

    @contextmanager
    def reader(self, name):
        # [LAW:no-ambient-temporal-coupling] The slave stays open across both owners.
        with os.fdopen(os.dup(self.slave), "rb+", buffering=0) as reader:
            fd = reader.fileno()
            if not os.isatty(fd) or not os.path.sameopenfile(fd, self.slave):
                raise ValueError("different reader PTY")
            self.log("acquired", name)
            yield fd
        self.log("retired", name)

    async def query(self, fd, column):
        request = b"\x1b[6n"
        start = monotonic_ns() - self.origin
        write(fd, request)
        self.log("query", request, at=start)
        outbound = receive(self.master, len(request))
        self.log("master.read", outbound)
        if outbound != request:
            raise ValueError("wrong PTY request")
        observed = await self.transfer("out", outbound)
        self.log("endpoint.read", observed)
        if observed != request:
            raise ValueError("wrong endpoint request")
        self.requests += 1
        return self.requests, f"\x1b[1;{column}R".encode()

    async def release(self, number, data):
        # The source number stays in the controller's log, outside the channel.
        self.log(f"release.{number}", data)
        incoming = await self.transfer("in", data)
        if data != incoming:
            self.log("transport.mismatch", incoming)
            raise ValueError("wrong transport response")
        write(self.master, incoming)
        self.log("master.write", incoming)

    def observe(self, fd):
        self.log("window")
        for data in chunks(fd, monotonic_ns() + 50_000_000):
            self.log("read", data)
        self.log("window.end")

    async def latency(self):
        with self.reader(1) as fd:
            for column in range(1, 21):
                answer = await self.query(fd, column)
                await self.release(*answer)
                self.log("sample", receive(fd, len(answer[1])))
            self.observe(fd)

    async def handoff(self, case):
        async def send(answer):
            number, payload = answer
            await self.release(number, b"b" + payload + b"c\x1b[200~\x1b[1;1R\x1b[201~d")

        with self.reader(1) as first:
            await self.release("keys", b"a")
            self.log("prefix", receive(first, 1))
            earlier = await self.query(first, 1)
            if case == "silent":
                self.observe(first)
                await send(("keys", b""))
                self.observe(first)
                return
            if case in ("prompt", "queued"):
                await send(earlier)
            if case == "prompt":
                self.observe(first)
                return
            if case == "queued":
                if not select.select([first], [], [], 1)[0]:
                    raise ValueError("queued input not readable")
                pending = array.array("i", [0])
                fcntl.ioctl(first, termios.FIONREAD, pending)
                self.log("queued", pending[0])
            self.log("cancel", 1)

        with self.reader(2) as second:
            if case in ("held", "fresh"):
                current = await self.query(second, 1)
                await send(earlier if case == "held" else current)
            self.observe(second)


async def capture(record):
    origin = monotonic_ns()
    for name, channel in (("direct", direct), ("ssh", ssh_channel)):
        path = {"setup": {}, "trials": {}}
        record["paths"][name] = path
        async with asyncio.timeout(15), channel(path["setup"]) as transfer:
            path["ready_ns"] = monotonic_ns() - origin
            for case in ("latency", "prompt", "silent", "queued", "held", "fresh"):
                events = []
                path["trials"][case] = events
                trial = Trial(origin, events, transfer)
                with trial.terminal():
                    if case == "latency":
                        await trial.latency()
                    else:
                        await trial.handoff(case)
        path["finished_ns"] = monotonic_ns() - origin


if __name__ == "__main__":
    record = {
        "question": "Q06.1", "method": "M06.1",
        "captured_utc": datetime.now(timezone.utc).isoformat(),
        "recorder": "research/delivery.py",
        "recorder_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "host": {"os": platform.system(), "release": platform.release(),
                 "arch": platform.machine(), "python": platform.python_version(),
                 "asyncssh": asyncssh.__version__, "cryptography": cryptography.__version__},
        "settings": "openpty, raw, flush only at teardown, synthetic input only, one slave duplicate per reader",
        "ssh": "socketpair, ephemeral Ed25519 keys, binary subsystem, no shell/PTY/config/agent",
        "route": "slave → master → [SSH server → client] → scripted endpoint, reverse for input",
        "bounds": "15 s async timeout per path, 1 s PTY read, 4096 bytes, 50 ms observation windows",
        "events": ["monotonic ns since capture start", "action", "value (bytes as hex)"],
        "paths": {},
    }
    try:
        asyncio.run(capture(record))
    except BaseException as error:
        record["failure"] = type(error).__name__
        raise
    finally:
        print(json.dumps(record, indent=2))
