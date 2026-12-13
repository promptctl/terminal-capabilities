"""M19.1. Resolve caller sources or check the immutable files in a published snapshot."""
import hashlib
import json
import platform
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen

HERE = Path(__file__).resolve()
SURVEY = HERE.parents[1] / "design-docs" / "01-current-practice.md"


def resolve(repo, ref):
    if re.fullmatch("[0-9a-f]{40}", ref):
        return ref
    refs = subprocess.check_output(["git", "ls-remote", f"https://github.com/{repo}.git",
                                    f"refs/heads/{ref}", f"refs/tags/{ref}", f"refs/tags/{ref}^{{}}"],
                                   text=True, timeout=30)
    targets = {key: sha for sha, key in (line.split() for line in refs.splitlines())}
    if f"refs/heads/{ref}" in targets:
        return targets[f"refs/heads/{ref}"]
    return targets.get(f"refs/tags/{ref}^{{}}") or targets[f"refs/tags/{ref}"]


def snapshot():
    survey = SURVEY.read_text().split("## The call sites\n")[1].split("## What the detectors")[0]
    files = re.findall(r"https://github.com/([\w.-]+/[\w.-]+)/blob/([\w.-]+)/([^)]+)", survey)
    if not files:
        raise ValueError("No caller files found")
    revisions = {}
    for repo, ref, path in files:
        if (repo, ref) not in revisions:
            revisions[repo, ref] = resolve(repo, ref)
        yield dict(repo=repo, ref=ref, commit=revisions[repo, ref], path=path)


def read(source):
    url = "https://raw.githubusercontent.com/{repo}/{commit}/{path}".format(**source)
    with urlopen(url, timeout=30) as response:
        raw = response.read()
    return hashlib.sha256(raw).hexdigest()


if __name__ == "__main__":
    if len(sys.argv) == 1:
        started = datetime.now(timezone.utc).isoformat()
        sources = [dict(file, sha256=read(file)) for file in snapshot()]
        print(json.dumps(dict(question="Q19.1", method="M19.1", utc=started, python=platform.python_version(),
                              recorder_sha256=hashlib.sha256(HERE.read_bytes()).hexdigest(),
                              sources=sources), indent=2))
    elif len(sys.argv) == 2:
        sources = json.loads(Path(sys.argv[1]).read_text())["sources"]
        for source in sources:
            if source["sha256"] != read(source):
                raise ValueError(f"Changed source {source}")
        print(f"Verified {len(sources)} source digests")
    else:
        raise SystemExit("Usage: python3 -I research/callers.py [record.json]")
