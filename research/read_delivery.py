"""Replay M06.1 delivery offline. Times are relative to one monotonic origin."""
import json
from math import ceil
from pathlib import Path
import sys

QUERY = b"\x1b[6n"
CPR = b"\x1b[1;1R"
PASTE = b"\x1b[200~" + CPR + b"\x1b[201~"
SUFFIX = b"c" + PASTE + b"d"
CASES = ("latency", "prompt", "silent", "queued", "held", "fresh")


def require(condition, message):
    if not condition:
        raise ValueError(message)


class Transcript:
    """Consume each event once, including the control observations."""
    def __init__(self, events):
        self.events = iter(events)
        self.check("raw")
        self.check("acquired", 1)

    def take(self, action):
        when, kind, value = next(self.events, (None, "end of trial", None))
        require(kind == action, f"expected {action}, found {kind}")
        return when, value

    def check(self, action, expected=None):
        when, actual = self.take(action)
        if isinstance(expected, bytes):
            expected = expected.hex()
        require(type(actual) is type(expected) and actual == expected,
                f"{action} expected {expected!r}, got {actual!r}")
        return when

    def query(self):
        start = self.check("query", QUERY)
        self.check("master.read", QUERY)
        return start, self.check("endpoint.read", QUERY)

    def release(self, source, payload):
        when = self.check(f"release.{source}", payload)
        written = self.check("master.write", payload)
        return when, written

    def window(self):
        start = self.check("window")
        data = bytearray()
        for end, action, value in self.events:
            if action == "window.end" and value is None:
                require(end - start >= 50_000_000, "short PTY observation")
                return bytes(data)
            require(action == "read" and value, "expected PTY read or end of window")
            data.extend(bytes.fromhex(value))
            require(len(data) <= 4096, "excess PTY input")
        raise ValueError("unterminated window")

    def finish(self, reader):
        self.check("retired", reader)
        self.check("restored", True)
        self.check("closed")
        require(not list(self.events), "unexpected events after cleanup")


def latency(events):
    log = Transcript(events)
    times = []
    missing, incomplete = [], []
    for column in range(1, 21):
        expected = f"\x1b[1;{column}R".encode()
        start, _ = log.query()
        _, written = log.release(column, expected)
        end, data = log.take("sample")
        actual = bytes.fromhex(data)
        if actual == expected:
            times.append(end - start)
        elif expected.startswith(actual):
            require(end - written >= 1_000_000_000, "short timing observation")
            (incomplete if actual else missing).append(column)
        else:
            raise ValueError(f"column {column} unexpected bytes {data}")
    require(not log.window(), "additional data after timing series")
    log.finish(1)
    times.sort()
    n = len(times)

    def percentile(p):
        return f"{times[ceil(p*n/100)-1] / 1e6:.6f} ms" if n else "unobserved"

    return (f"n={n}, median {percentile(50)}, p95 {percentile(95)}, "
            f">200 ms {sum(ns > 200_000_000 for ns in times)}, "
            f"missing columns {missing}, incomplete columns {incomplete}")


def handoff(events, case):
    log = Transcript(events)
    log.release("keys", b"a")
    log.check("prefix", b"a")
    _, first = log.query()
    packet = b"b" + CPR + SUFFIX
    if case in ("prompt", "silent"):
        if case == "silent":
            require(not log.window(), "silent endpoint produced input")
            packet = b"b" + SUFFIX
            log.release("keys", packet)
        else:
            log.release(1, packet)
        actual = log.window()
        log.finish(1)
        require(actual == packet, f"{case} control received {actual.hex()}")
        return actual, None

    if case == "queued":
        log.release(1, packet)
        queued = log.check("queued", len(packet))
    cancel = log.check("cancel", 1)
    log.check("retired", 1)
    ready = log.check("acquired", 2)
    if case == "queued":
        delay = f"queued to reader 2 acquisition {(ready - queued) / 1e6:.6f} ms"
    else:
        _, second = log.query()
        if case == "held":
            release, _ = log.release(1, packet)
            delay = (f"request 1 at endpoint to held release {(release - first) / 1e6:.6f} ms "
                     f"({(release - cancel) / 1e6:.6f} ms after cancel)")
        else:
            release, _ = log.release(2, packet)
            delay = f"request 2 at endpoint to fresh release {(release - second) / 1e6:.6f} ms"
    actual = log.window()
    log.finish(2)
    return actual, delay


def summary(record) -> list[str]:
    require((record["question"], record["method"]) == ("Q06.1", "M06.1")
            and "failure" not in record, "invalid M06.1 recording")
    require(set(record["paths"]) == {"direct", "ssh"}, "incomplete path comparison")
    lines = []
    previous = 0
    for name in ("direct", "ssh"):
        path = record["paths"][name]
        if name == "direct":
            require(path["setup"] == {}, "unexpected direct transport")
        else:
            setup = path["setup"]
            require(setup["subsystem"] == "cpr" and setup["socket"] == "AF_UNIX"
                    and setup["cipher"] and setup["return_cipher"] and setup["closed"] is True,
                    "unverified SSH channel or cleanup")
        trials = path["trials"]
        require(set(trials) == set(CASES), f"{name} incomplete trials")
        timeline = [previous, path["ready_ns"]]
        timeline.extend(event[0] for case in CASES for event in trials[case])
        previous = path["finished_ns"]
        timeline.append(previous)
        require(all(type(t) is int for t in timeline) and timeline == sorted(timeline),
                f"{name} time order")
        lines.append(f"{name} · " + latency(trials["latency"]))
        buffers, delays = {}, []
        for case in CASES[1:]:
            data, delay = handoff(trials[case], case)
            buffers[case] = data
            if delay:
                delays.append(delay)

        # [LAW:behavior-not-structure] Compare full ordered input. Removing every CPR
        # would also erase the same bytes inside the bracketed paste.
        expected = buffers["prompt"]
        for case in ("queued", "held", "fresh"):
            data = buffers[case]
            if data != expected:
                lines.append(f"{name} · {case} reader 2 differs, received {data.hex() or 'nothing'}")
        identical = buffers["held"] == buffers["fresh"] == expected
        lines.append(f"{name} · prompt and silent controls passed, "
                     f"queued preserved={buffers['queued'] == expected}, "
                     f"held and fresh exact={identical}")
        # Every prefix was checked independently. Include it when counting repeats.
        keys = [b"a" + bytes(c for c in buf if c in b"abcd") for buf in buffers.values()]
        lost = sum(key not in buf for buf in keys for key in b"abcd")
        extra = sum(max(0, buf.count(key) - 1) for buf in keys for key in b"abcd")
        lines.append(f"{name} · input a then {expected.hex()} (silent omits first CPR), "
                     f"keys lost {lost}, extra {extra}, ordered a,b,c,d in "
                     f"{keys.count(b'abcd')}/5, one intact paste in "
                     f"{sum(buf.count(PASTE) == 1 for buf in buffers.values())}/5")
        lines.append(f"{name} · " + ", ".join(delays))
    return lines


if __name__ == "__main__":
    print(*summary(json.loads(Path(sys.argv[1]).read_text())), sep="\n")
