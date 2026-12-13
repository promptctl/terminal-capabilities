"""M07.1. Locate source evidence for review, without building or running upstream code."""
import hashlib
import json
import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen

PAIRS = [
    ("alacritty/alacritty", "alacritty_terminal/src/ansi.rs", ["v0.10.1", "v0.11.0"],
     "fn osc_dispatch(", ['b"8" if', "self.handler.set_hyperlink(None)", "self.handler.set_hyperlink(Some("]),
    ("tmux/tmux", "options-table.c", ["3.2a", "3.3"],
     "options_table[] = {", ['.name = "allow-passthrough"']),
    ("tmux/tmux", "tty-features.c", ["3.3a", "3.4"],
     "tty_features[] = {", ["&tty_feature_hyperlinks,"]),
]


def compare(repo, path, tags, anchor, markers):
    refs = subprocess.check_output(["git", "ls-remote", "--tags", f"https://github.com/{repo}.git",
                                    *(f"refs/tags/{tag}^{{}}" for tag in tags)], text=True)
    commits = {name: sha for sha, name in (line.split() for line in refs.splitlines())}
    versions = []
    for tag in tags:
        commit = commits[f"refs/tags/{tag}^{{}}"]
        with urlopen(f"https://raw.githubusercontent.com/{repo}/{commit}/{path}", timeout=20) as response:
            raw = response.read()
        lines = raw.decode().splitlines()
        start, = [i for i, line in enumerate(lines, 1) if anchor in line]
        hits = {needle: [i for i, line in enumerate(lines, 1) if i > start and needle in line]
                for needle in markers}
        versions.append(dict(tag=tag, commit=commit, sha256=hashlib.sha256(raw).hexdigest(),
                             blob=hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest(),
                             anchor_line=start, hits=hits))
    return dict(repo=repo, path=path, anchor=anchor, versions=versions)


if __name__ == "__main__":
    print(json.dumps(dict(question="Q07.1", method="M07.1", utc=datetime.now(timezone.utc).isoformat(),
                          python=platform.python_version(),
                          git=subprocess.check_output(["git", "--version"], text=True).strip(),
                          recorder_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                          pairs=[compare(*pair) for pair in PAIRS]), indent=2))
