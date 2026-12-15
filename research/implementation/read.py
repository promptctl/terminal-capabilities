"""Compare complete CLI bytes independently of the package or terminal."""
from itertools import product
import json
from pathlib import Path
import sys


def compare(record):
    if (record["question"], record["method"]) != ("Q04.1", "M04.2"):
        raise ValueError("Wrong registration")
    expected = set(product(["pty", "pipe"], repeat=2))
    results = []
    url = b"https://example.org/study"
    framed = b"[\x1b]8;;" + url + b"\x1b\\there\x1b]8;;\x1b\\] " + url
    plain = b"[there] " + url
    for trial in record["trials"]:
        channels = tuple(w["channel"] for w in trial["writers"])
        if channels not in expected or trial["iterations"] != 1000 or trial["importNs"] <= 0:
            raise ValueError("Invalid trial or duplicate pair")
        expected.remove(channels)
        for name, writer in zip(("stdout", "stderr"), trial["writers"], strict=True):
            if writer["tty"] is not (writer["channel"] == "pty"):
                raise ValueError("Wrong descriptor")
            wire = bytes.fromhex(writer["hex"])
            if not wire:
                raise ValueError("Empty writer sample")
            observed = "framed" if wire == framed else "plain" if wire == plain else "other"
            reason = writer["link"]["reasons"][0]["rule"]
            results.append((name, writer["channel"], observed, reason))
    if expected:
        raise ValueError("Missing redirection")
    return results


if __name__ == "__main__":
    for row in compare(json.loads(Path(sys.argv[1]).read_bytes())):
        print(*row)
