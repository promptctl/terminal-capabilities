"""Verify the ordered tmux controls, then interpret pane bytes offline."""
import hashlib
import json
import sys
from pathlib import Path

QUERY = b"\033[6n"
REQUEST = b"\033[7;13H" + QUERY
WRAPPED = b"\033Ptmux;" + REQUEST.replace(b"\033", b"\033\033") + b"\033\\"
ANSWER = b"l\033[7;13Rr"
FEATURES = "hyperlinks,usstyle"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def classify(data):
    if data == ANSWER:
        return "intact"
    if data == b"lr":
        return "sentinels only"
    if not data:
        return "silent"
    return "different bytes"


def observe(event):
    require(event["elapsed_ns"] >= 150_000_000, "Short pane window")
    return bytes.fromhex(event["hex"])


def summary(record, source):
    """source is the E04 file whose exact input is replayed on the shared pane."""
    require("failure" not in record, "Excluded run")
    require(record["method"] in ("M08.1", "M08.2") and record["question"] == "Q08.1", "Wrong study")
    fixed = record["method"] == "M08.2"
    initial_gate = "on" if fixed else "off"
    require(record["config"].splitlines() == ["set -g status off", "set -g set-titles off",
                                               f"set -g allow-passthrough {initial_gate}"], "Config")
    require(record["discovery_replies"] is False, "Uncontrolled discovery")
    require(hashlib.sha256(source).hexdigest() == record["stimulus_sha256"], "Wrong E04")
    stimulus = bytes.fromhex(json.loads(source)["stimulus_hex"])
    events = iter(record["events"])
    last = 0
    rows = [f"{record['method']} · {record['tmux']} · 80×24 shared pane"]
    if fixed:
        require(record["server_observed"] is True and record["pane_term"]
                and len(bytes.fromhex(record["terminfo_sha256"])) == 32, "Missing setup")
    else:
        rows.append("Caution · historical run · session lookup failed, server exit unverified")

    def take(kind, **expected):
        nonlocal last
        event = next(events, None)
        require(event and event["kind"] == kind, f"Expected {kind} {expected}")
        require(event["ns"] >= last, "Reordered events")
        if kind == "read":
            require(event["elapsed_ns"] <= event["ns"] - last, "Impossible read interval")
        last = event["ns"]
        for key, value in expected.items():
            require(event[key] == value, f"{kind} {key} should be {value!r}")
        return event

    def membership(names, gate):
        clients = take("membership", pane_grid=[80, 24], same_pane=True, gate=gate)["clients"]
        require(set(clients) == set(names), f"Expected clients {names}")
        for name, client in clients.items():
            require(client["grid"] == [80, 24] and client["term"] == "xterm-256color", name)
            features = client["features"]
            require(isinstance(features, list) and features
                    and all(isinstance(f, str) and f for f in features), f"Unknown features on {name}")
            relevant = set(FEATURES.split(","))
            if set(features) & relevant != (set() if name == "B" else relevant):
                rows.append(f"Caution · {name} · effective features differ from intended contrast")
        rows.append(f"{gate} · " + " · ".join(n + " " + ",".join(clients[n]["features"]) for n in names))

    def frame(names, label, payload):
        marker = label.encode()
        outputs = take("output", label=label, sent=(payload + b"\033[2;1H" + marker).hex())["clients"]
        require(set(outputs) == set(names), f"Wrong clients at {label}")
        streams = {n: bytes.fromhex(value["hex"]) for n, value in outputs.items()}
        for name, data in streams.items():
            # [LAW:single-enforcer] Node stops decoding at whitespace that Python skips.
            require(data.hex() == outputs[name]["hex"], f"Noncanonical hex at {name} {label}")
            require(marker in data, f"No frame boundary at {name} {label}")
        return streams

    def paint(names, gate, phase):
        membership(names, gate)
        frame(names, "WIPE" + phase, b"\033[H\033[2J")
        shown = frame(names, "SHOW" + phase, b"\033[H" + stimulus)
        for name, data in shown.items():
            rows.append(f"{phase} {name} · raw URL occurrences {data.count(b'https://example.org')}")

    def probe(names, label, payload):
        streams = frame(names, label, payload)
        counts = {n: data.count(QUERY) for n, data in streams.items()}
        if label in ("FORWARD", "FRESH"):
            require(all(data.count(REQUEST) == counts[n] == 1 for n, data in streams.items()),
                    f"Missing or repeated outward request at {label}")
        reply = observe(take("read", label=label))
        rows.append(f"{label} · outward CSI 6 n {counts} · pane {reply.hex() or 'silent'}")

    def control(name):
        take("inject", client=name, hex=name.encode().hex())
        require(observe(take("read", label=name)) == name.encode(), f"Failed input control {name}")

    def detach(name):
        event = take("detach", client=name, exit=0, restored=True)
        rows.append(f"{name} exit · termios fields changed {event['changed']}, "
                    f"lflag delta {event['lflag_delta']:#x} · fixture restored")

    # [LAW:verifiable-goals] Establish the sender and timing from the schedule, never the reply.
    take("attach", client="B", features="")
    paint("B", initial_gate, "ONE")
    take("attach", client="A", features=FEATURES)
    paint("BA", initial_gate, "TWO")
    if fixed:
        membership("BA", "off")
    probe("BA", "NATIVE", QUERY)
    probe("BA", "BLOCKED", WRAPPED)
    membership("BA", "on")
    probe("BA", "FORWARD", WRAPPED)
    control("A")
    control("B")
    take("inject", client="B", hex=ANSWER.hex())
    pending = take("queue")["pending"]
    detach("B")
    paint("A", "on", "THREE")
    queued = observe(take("read", label="queued"))
    require(pending > 0, "Unverified queue at departure")
    rows.append(f"B · {pending} pending before departure · {len(queued)} read afterwards")
    if pending != len(ANSWER):
        rows.append("Caution · pending count differs from the full injected reply")
    take("attach", client="C", features=FEATURES)
    paint("AC", "on", "FOUR")
    take("inject", client="A", hex=ANSWER.hex())
    held = observe(take("read", label="held"))
    probe("AC", "FRESH", WRAPPED)
    control("C")
    take("inject", client="C", hex=ANSWER.hex())
    fresh = observe(take("read", label="fresh"))
    for name in ("C", "A"):
        detach(name)
    if fixed:
        take("cleanup", pane_restored=True, server_exited=True)
    else:
        take("cleanup", pane_restored=True, session_gone=True)
    require(next(events, None) is None, "Unexpected trailing events")
    for case, data in (("after B left", queued), ("held A", held), ("fresh C", fresh)):
        rows.append(f"{case} · {classify(data)} · {data.hex() or 'empty'}")
    return rows


if __name__ == "__main__":
    source = Path(__file__).with_name("evidence") / "E04.json"
    raw = sys.stdin.buffer.read() if sys.argv[1] == "-" else Path(sys.argv[1]).read_bytes()
    for row in summary(json.loads(raw), source.read_bytes()):
        print(row, file=sys.stderr if row.startswith("Caution ·") else sys.stdout)
