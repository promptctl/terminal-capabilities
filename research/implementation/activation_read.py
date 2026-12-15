"""M08.5 · Compare separate observations of stored targets, painted cells and actual callbacks."""
import base64
from hashlib import sha256
import json
from pathlib import Path
import sys
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "implementation"))
from audience_read import URL, read as audience, require

TEXT = ["CLI[there]END " + URL, "APP[there]END " + URL, "REF[there]END", "FINISH"]


def channel(sample, key):
    return zlib.decompress(base64.b64decode(sample[key], validate=True))


def ink(sample):
    layout = sample["layout"]
    x, y, dx, dy = (layout[key] for key in ("x", "y", "dx", "dy"))
    edge = lambda col: int(x + col*dx + 0.5)
    width, height = edge(len(TEXT[0])) - edge(3), 3*dy
    require(layout["scale"] == 1 and dx > 2 and dy > 0 and
            layout["clip"] == dict(x=edge(3), y=y, width=width, height=height), "crop")
    blank, painted = channel(sample, "blank"), channel(sample, "painted")
    require(len(blank) == len(painted) == width*height, "incomplete capture")
    if any(blank):
        return None

    def present(row, col):
        left, right = edge(col)-edge(3)+1, edge(col+1)-edge(3)-1
        return any(any(painted[i*width+left:i*width+right]) for i in range(row*dy, (row+1)*dy))

    rows = []
    for row in range(3):
        if present(row, 13) or not all(present(row, col) for col in range(10, 13)):
            return None
        rows.append(dict(label=sum(present(row, col) for col in range(4, 9)),
                         address=sum(present(row, col) for col in range(14, len(TEXT[0])))))
    return rows


def observe(sample, original):
    require(sample["disposed"] and sample["grid"]["size"] == [80, 24]
            and sample["grid"]["text"] == TEXT, "recipient frame or cleanup")
    layout = sample["layout"]
    rows = ink(sample)
    clicks = sample["clicks"]
    last = sample["before_ms"]
    require(last > 0 and len(clicks) == 21, "missing click")
    for i, click in enumerate(clicks):
        row, offset = divmod(i, 7)
        point = [layout["x"] + (3.5 + offset)*layout["dx"], layout["y"] + (row+0.5)*layout["dy"]]
        require(click["point"] == point and last < click["ms"] < sample["elapsed_ms"], "click order")
        last = click["ms"]
        hits = click["hits"]
        require(isinstance(hits, list) and all(isinstance(uri, str) for uri in hits), "callback")
        if offset in (0, 6):
            require(not hits, "bracket callback")
    result = {}
    for i, name in enumerate(("cli", "app", "reference")):
        hits = [click["hits"] for click in clicks[7*i+1:7*i+6]]
        exact = hits.count([URL])
        if sample["path"] == "direct" and name == "reference":
            require(exact == 5, "direct handler")
        result[name] = dict(metadata=original[name], ink=rows[i] if rows else None,
                            exact=exact, silent=hits.count([]), other=5-exact-hits.count([]))
    return result


def read(data, record):
    source = json.loads(data)
    require(record["question"] == "Q08.1" and record["method"] == "M08.5"
            and record["engine"] == source["engine"] == "6.0.0", "observer")
    require(record["source_sha256"] == sha256(data).hexdigest() and record["package"] == source["package"]
            and record["archive_sha256"] == source["sha256"], "source or package")
    for name, key in (("adopt-links.mjs", "recorder_sha256"), ("package-lock.json", "lock_sha256")):
        require(record[key] == sha256((ROOT / "display" / name).read_bytes()).hexdigest(), "instrument")
    require(record["disconnected"] and not record["errors"] and record["pages"] == ["about:blank"], "browser")
    # [LAW:single-enforcer] The M08.3 reader owns membership, feature contrast and teardown.
    originals = {(r["kind"], r["audience"], r["client"]): r for r in audience(source)}
    results = {}
    for sample in record["samples"]:
        path, client = sample["path"], sample["client"]
        names = "A" if path == "direct" else "AB"
        key = path + "-" + client
        require(key not in results and (path, names, client) in originals, "unexpected recipient")
        trial, = (t for t in source["trials"] if t["kind"] == path and set(t["members"]) == set(names))
        stream = bytes.fromhex(trial["observed"][client]["hex"])
        require(sample["stream_sha256"] == sha256(stream).hexdigest(), "wrong stream")
        results[key] = observe(sample, originals[path, names, client])
    require(set(results) == {"direct-A", "tmux-A", "tmux-B"}, "missing client")
    return results


if __name__ == "__main__":
    print(json.dumps(read(Path(sys.argv[1]).read_bytes(), json.loads(Path(sys.argv[2]).read_bytes()))))
