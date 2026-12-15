"""Check M02.2 independently of kitty, xterm.js and the package."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


def compare(record):
    source = (ROOT / "evidence/E04.json").read_bytes()
    frames = json.loads(source)["frames"]
    if (record["source_sha256"] != hashlib.sha256(source).hexdigest() or
            record["method"] != "M02.2" or len(frames) != 6 or not record["allow_hyperlinks"]):
        raise ValueError("unpaired replay")
    rows = []
    scope = [None]*4 + ["https://example.org"]*5 + [None]*4
    for original, row in zip(frames, record["frames"], strict=True):
        data = bytes.fromhex(original["frame_hex"])
        if (row["frame_sha256"] != hashlib.sha256(data).hexdigest() or
                any(row[key] != original[key] for key in ("host", "features")) or
                row["text"] != "PUC[there]END" or row["elapsed_ns"] <= 0):
            raise ValueError("different stimulus or incomplete row")
        uri, underline, inverse = row["uri"], row["underline"], row["inverse"]
        if any(len(values) != 13 for values in (uri, underline, inverse)) or any(
                i != 2 and (underline[i] != int(i == 1) or inverse[i]) for i in range(13)):
            raise ValueError("missing neighbour or bad reset")
        effect = "scoped" if uri == scope else "other" if any(uri) else "absent"
        rows.append((row["host"], row["features"], effect, underline[2], inverse[2]))
    if rows[0] != ("direct", "", "scoped", 3, False):
        raise ValueError("failed direct control")
    return rows


if __name__ == "__main__":
    for result in compare(json.loads(Path(sys.argv[1]).read_bytes())):
        print(result)
