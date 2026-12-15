"""Compare a private widget's copy sink, selection, logical cells and measured ink."""
import base64
import hashlib
import json
from pathlib import Path
import sys
import zlib

DISPLAY = Path(__file__).resolve().parents[1] / "display"


def read(record):
    for name, field in [("logical.py", "collector"), ("capture.py", "harness"),
                        ("logical.mjs", "browser_tool"), ("package-lock.json", "lock")]:
        if hashlib.sha256((DISPLAY / name).read_bytes()).hexdigest() != record[field]:
            raise ValueError("source mismatch")
    if not record["disconnected"] or set(record["runs"]) != {"tmux", "direct"}:
        raise ValueError("incomplete pair")
    coverage = record["coverage"]
    if any(coverage[c] for c in "\u0378\u0379") or not coverage["x"]:
        raise ValueError("missing font control")
    expected = "[Aب12سZ]"
    results = {}
    for route, row in record["runs"].items():
        if (row["errors"] or row["client_exit"] or not row["acknowledged"]
                or not row["closed"] or not row["removed"]):
            raise ValueError("client control")
        if (row["control"] != {"handled": True, "selection": "CTRL", "copied": "CTRL"} or
                row["rows"][3][0] != "CLEAR" or row["rows"][7][0] != "]END"):
            raise ValueError("adjacent marker")
        frame = bytes.fromhex(row["frame_hex"])
        if not frame.endswith(b"]END") or expected.encode() not in bytes.fromhex(record["stimulus"]):
            raise ValueError("writer controls")
        s = row["screen"]
        raw = zlib.decompress(base64.b64decode(s["red"]))
        w, h = s["width"] // 12, s["height"] // 4
        if not w or not h or len(raw) != 48*w*h:
            raise ValueError("uncalibrated raster")

        def patch(line, start, columns=1):
            return b"".join(raw[i*w*12 + start*w:i*w*12 + (start+columns)*w]
                            for i in range(line*h, (line+1)*h))

        if not all(max(patch(0, column)) for column in (5, 8)):
            raise ValueError("missing visible control")
        one, two = patch(0, 6), patch(0, 7)
        logical = row["rows"][4][0][76:] + row["rows"][5][0]
        results[route] = dict(missing_match=one == two, missing_ink=bool(max(one)),
                              joining_differs=patch(1, 0, 4) != patch(2, 0, 4),
                              wrapped=row["rows"][5][1], cells=logical == expected,
                              selected=row["mixed"]["selection"] == expected,
                              copied=row["mixed"]["handled"] and row["mixed"]["copied"] == expected)
    return results


if __name__ == "__main__":
    print(read(json.loads(Path(sys.argv[1]).read_bytes())))
