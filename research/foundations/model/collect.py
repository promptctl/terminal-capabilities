"""Re-extract the M26.1 witnesses from one reviewed tree, including its controls."""
import hashlib
import json
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

COMMIT = "0620b05dee5efc16f881b160009d8c42885ffd58"
ROOT = Path(__file__).resolve().parents[3]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def take(row, *keys):
    return {key: row[key] for key in keys}


def extract(tree):
    # [LAW:verifiable-goals] Run the original offline readers before projecting away controls.
    subprocess.run([sys.executable, "-I", tree / "report.py"], stdout=subprocess.DEVNULL, check=True)
    files = {f"E{n}": tree / f"evidence/E{n}.json" for n in (11, 14, 15, 16, 17, 18, 19, 20)}
    data = {key: json.loads(file.read_bytes()) for key, file in files.items()}
    trials = data["E11"]["paths"]["direct"]["trials"]
    frame = data["E14"]["events"][5:8]
    cli = data["E15"]["cases"]
    picker, editor = data["E16"], data["E20"]
    # [LAW:one-source-of-truth] Retain the actual values, not labels from the old summaries.
    rows = {
        "E11": take(trials, "held", "fresh"),
        "E14": frame,
        "E15": take(cli, "pipes/missing", "merged/missing", "direct", "display/auto"),
        "E16": [dict(mode=c["mode"], events=[e for e in c["events"] if e["kind"] in
                 ("exit", "ready", "read", "cleanup")]) for c in picker["cases"]
                if c["mode"] != "reset" and c["action"] == "accept"],
        "E17": [dict(build=run["build"], calls=run["child"]["calls"]) for run in data["E17"]["runs"]],
        "E18": take(data["E18"], "gui_sha256", "config", "inputs"),
        "E19": take(data["E19"], "gui_sha256", "config", "inputs", "child"),
        "E20": {"source_sha256": editor["source_sha256"], "cases": [
            c for c in editor["cases"] if c["mode"] == "withhold" and c["action"] == "accept"]},
    }
    return dict(question="Q26.1", method="M26.1", utc=datetime.now(timezone.utc).isoformat(),
                recorder_sha256=digest(Path(__file__)), commit=COMMIT,
                sources={key: digest(file) for key, file in files.items()}, slices=rows)


def collect():
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "source.tar"
        subprocess.run(["git", "archive", "-o", archive, COMMIT, "research"], cwd=ROOT, check=True)
        subprocess.run(["tar", "-xf", archive, "-C", tmp], check=True)
        return extract(Path(tmp) / "research")


if __name__ == "__main__":
    print(json.dumps(collect(), indent=2))
