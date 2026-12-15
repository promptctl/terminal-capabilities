"""Published comparisons. Each invocation is an offline reader and its explicit inputs."""
from dataclasses import dataclass
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def section_ids(article):
    return set(re.findall(r"^## (\S+)", article, re.M))


@dataclass(frozen=True)
class Study:
    folder: str
    question: str
    finding: str
    commands: tuple[str, ...]

    def trace(self, root):
        folder = root / self.folder
        article = (folder / "study.md").read_text(encoding="utf-8")
        headings = section_ids(article)
        if not {self.question, self.finding} <= headings:
            raise ValueError(f"Missing registration or finding in {folder}")
        sources, supporting = [], []
        for invocation in self.commands:
            reader, *arguments = invocation.split()
            if not (folder / reader).is_file():
                raise ValueError(f"Missing reader {self.folder}/{reader}")
            for arg in arguments:
                if arg.startswith("--"):
                    continue
                record = json.loads((folder / arg).read_bytes())
                if not re.fullmatch(r"(?:.*/)?E\d+[a-z]?\.json", arg):
                    supporting.append(arg)
                    continue
                # [LAW:one-source-of-truth] Cross-study inputs retain their own registration.
                relative = (folder / arg).resolve().relative_to(root.resolve())
                owner = relative.parts[0]
                registration = (article if owner == self.folder
                                else (root / owner / "study.md").read_text(encoding="utf-8"))
                registered = section_ids(registration)
                if not {record["question"], record["method"]} <= registered:
                    raise ValueError(f"Unregistered question or method for {arg}")
                if owner != self.folder:
                    supporting.append(f"{relative.with_suffix('')}/{record['method']} ({record['question']})")
                    continue
                if record["question"] != self.question:
                    raise ValueError(f"Question mismatch for {arg}")
                sources.append(f"{arg[:-5]}/{record['method']}")
        if not sources:
            raise ValueError(f"No record for {self.finding}")
        context = "Also uses " + ", ".join(supporting) + " · " if supporting else ""
        return (f"{', '.join(sources)} → {self.question} → {self.finding} · {context}"
                f"{article.splitlines()[0].lstrip('# ')} · foundations/{self.folder}/study.md")

    def replay(self, root):
        # [LAW:effects-at-boundaries] Run the reader as published, without collector dependencies.
        folder = root / self.folder
        for invocation in self.commands:
            process = subprocess.run([sys.executable, "-IB", "-X", "utf8", *invocation.split()],
                                     cwd=folder, encoding="utf-8", stdout=subprocess.PIPE, timeout=30)
            if process.returncode or not process.stdout.strip():
                raise ValueError(f"{self.folder} {invocation} failed\n{process.stdout}")
            yield process.stdout.rstrip()


STUDIES = (
    Study("model", "Q26.1", "F26", ("read.py E21.json ../browser/E26.json ../clipboard/E32.json",)),
    Study("macos", "Q13.1", "F27", ("read.py E22.json",)),
    Study("linux", "Q13.1", "F28", ("read.py --retained evidence/ubuntu-24.04/E23.json",
                                    "read.py --retained evidence/ubuntu-26.04/E23.json",
                                    "read.py evidence/E23b.json")),
    Study("windows", "Q13.1", "F29", ("read.py E24.json",)),
    Study("wsl", "Q13.1", "F30", ("compare.py E25.json ../windows/E24.json ../linux/evidence/ubuntu-24.04/E23.json",)),
    Study("browser", "Q13.1", "F31", ("read.py E26.json products.json",)),
    Study("transport", "Q16.1", "F32", ("read.py container.json clicks.json E27a.json E27b.json E27c.json",)),
    Study("builds", "Q07.1", "F33", ("read.py E28.json", "read.py E28b.json",
                                    "read_native.py E28c.json", "read.py E28d.json", "read.py E28e.json")),
    Study("policy", "Q19.1", "F34", ("read.py E29.json",)),
    Study("widget", "Q14.1", "F35", ("read.py E30.json",)),
    Study("input", "Q17.1", "F36", ("read.py E31c.json",)),
    Study("clipboard", "Q11.1", "F37", ("read.py E32.json",)),
    Study("progress", "Q12.1", "F38", ("read.py E33.json",)),
    Study("shell", "Q15.1", "F39", ("read.py E34a.json E34b.json E34c.json",)),
    Study("images", "Q10.1", "F40", ("read.py E35a.json E35b.json",)),
    Study("colour", "Q18.1", "F41", ("read.py E36.json",)),
)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", nargs="*", help="Study folders. Omit to replay every study.")
    parser.add_argument("--details", action="store_true", help="Print each reader's output.")
    parser.add_argument("--tests", action="store_true", help="Run the offline challenges as well.")
    args = parser.parse_args()
    unknown = set(args.folders) - {s.folder for s in STUDIES}
    if unknown:
        parser.error(f"Unknown studies {sorted(unknown)}")
    for study in STUDIES:
        if args.folders and study.folder not in args.folders:
            continue
        print(study.trace(ROOT), flush=True)
        for output in study.replay(ROOT):
            if args.details:
                print(output)
        if args.tests:
            subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", ROOT / study.folder],
                           check=True, timeout=60)
