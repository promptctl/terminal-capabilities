"""Keep the visible recipient independent of the parser callback."""
import json
import sys
from pathlib import Path


def compare(run):
    if run["errors"] or not run["disconnected"]:
        raise ValueError("browser errors or failed cleanup")
    result = {}
    for row in run["results"]:
        policy = row["policy"]
        if not row["disposed"] or row["dismissed"] or policy in result:
            raise ValueError("cleanup or duplicate comparison")
        steps = row["steps"]
        if [s["payload"] for s in steps] != ["4;1;30", "4;1;30", "4;2;30", "4;0;0"]:
            raise ValueError("different payloads")
        if any(s["marker"] != "X" * i for i, s in enumerate(steps, 1)):
            raise ValueError("missing following text")
        result[policy] = dict(
            callbacks=[len(s["events"]) for s in steps],
            progress=[[s["progress"], s["caption"]] for s in steps],
            alerts=[len(s["alerts"]) for s in steps],
            replies=[len(s["replies"]) for s in steps])
    if (set(result) != {"progress", "notification", "none", "filtered"}
            or result["progress"]["progress"][0] != [30, "running"]
            or result["notification"]["alerts"][0] != 1):
        raise ValueError("missing positive surface or comparison")
    return result


if __name__ == "__main__":
    print(json.dumps(compare(json.loads(Path(sys.argv[1]).read_bytes())), indent=2))
