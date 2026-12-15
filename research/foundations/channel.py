"""Local binary SSH channel. Observe terminal bytes on opposite sides of a real server PTY."""
from contextlib import asynccontextmanager
import asyncio
import os
import select
import socket
import termios
import tty

import asyncssh
import cryptography


def through(fd_out, fd_in, data):
    if not data:
        return data
    if os.write(fd_out, data) != len(data):
        raise RuntimeError("short PTY write")
    observed = bytearray()
    while len(observed) < len(data):
        if not select.select([fd_in], [], [], 1)[0]:
            raise RuntimeError("missing PTY traffic")
        chunk = os.read(fd_in, 4096)
        if not chunk:
            raise EOFError("server PTY")
        observed.extend(chunk)
    if observed != data:
        raise RuntimeError("PTY changed payload")
    return bytes(observed)


@asynccontextmanager
async def route(row, pty, term, size):
    """Use ephemeral credentials on a connected socket pair, as in M06.1."""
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
                line_editor=False, allow_pty=True, rdns_lookup=False),
            asyncssh.connect(
                "localhost", sock=right, **options, username="fixture", client_keys=[user],
                agent_path=None, known_hosts=([host.convert_to_public()], [], [])))
        async with server, client:
            proc = await client.create_process(subsystem="study", request_pty=pty, encoding=None,
                                               term_type=term if pty else None, term_size=size)
            relay = await ready
            row.update(pty=pty, term=relay.get_terminal_type(), size=relay.get_terminal_size(),
                       cipher=client.get_extra_info("recv_cipher"), socket=left.family.name,
                       asyncssh=asyncssh.__version__, cryptography=cryptography.__version__)
            if bool(row["term"]) != pty:
                raise RuntimeError("PTY allocation")
            if pty:
                master, slave = os.openpty()
                original = termios.tcgetattr(slave)
                tty.setraw(slave, termios.TCSANOW)
                width, height, *_ = row["size"]
                termios.tcsetwinsize(slave, (height, width))
                row["slave"] = list(os.get_terminal_size(slave))

            async def transfer(direction, data):
                if direction == "resize":
                    if not pty:
                        raise ValueError("no PTY")
                    proc.change_terminal_size(*data)
                    try:
                        await asyncio.wait_for(relay.stdin.read(1), 2)
                    except asyncssh.TerminalSizeChanged as event:
                        termios.tcsetwinsize(slave, (event.height, event.width))
                        return list(os.get_terminal_size(slave))
                    raise RuntimeError("no window change")
                if direction not in ("out", "in"):
                    raise ValueError("invalid direction")
                out = direction == "out"
                if out and pty:
                    data = through(slave, master, data)
                writer, reader = ((relay.stdout, proc.stdout) if out else (proc.stdin, relay.stdin))
                writer.write(data)
                await writer.drain()
                observed = await asyncio.wait_for(reader.readexactly(len(data)), 2)
                if observed != data:
                    raise RuntimeError("channel changed payload")
                if pty and not out:
                    return through(master, slave, observed)
                return observed

            try:
                yield transfer
                proc.stdin.write_eof()
                if await asyncio.wait_for(relay.stdin.read(1), 2):
                    raise RuntimeError("extra SSH input")
                relay.exit(0)
                await asyncio.wait_for(proc.wait_closed(), 2)
                if await proc.stdout.read(1) or await proc.stderr.read(1) or proc.exit_status != 0:
                    raise RuntimeError("SSH output or exit")
            finally:
                if pty:
                    termios.tcsetattr(slave, termios.TCSAFLUSH, original)
                    row["restored"] = termios.tcgetattr(slave) == original
                    os.close(master)
                    os.close(slave)
    row["closed"] = left.fileno() == right.fileno() == -1
