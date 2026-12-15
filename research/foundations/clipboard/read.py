"""Group outcomes by the bytes distinguishable at the sending application."""
import json
import sys
from pathlib import Path


def compare(run):
    if run["errors"] or not run["disconnected"]:
        raise ValueError("browser errors or failed cleanup")
    policies = {"both", "read-only", "write-only", "neither", "empty",
                "unavailable", "filtered", "unsupported"}
    required = {(policy, op) for policy in policies for op in ("read", "write")}
    groups = {}
    for row in run["results"]:
        op, policy = row["operation"], row["policy"]
        if (policy, op) not in required:
            raise ValueError("unexpected or duplicate comparison")
        required.remove((policy, op))
        replies = row["responses"]
        if not (row["cleared"] and row["marker"] == "X" and replies and replies[-1] == "cursor"):
            raise ValueError("failed round trip or cleanup")
        events = row["events"]
        if policy in ("filtered", "unsupported"):
            if events:
                raise ValueError("unexpected provider call")
            decision = "unreached"
        else:
            event, = events
            if event[:2] != [op, "c"]:
                raise ValueError("wrong provider operation")
            decision = event[2]
        if replies[:-1] not in ([], ["seed"], ["empty"]):
            raise ValueError("unclassified response")
        key = op + "/" + (replies[0] if len(replies) > 1 else "silent")
        groups.setdefault(key, {})[policy] = [decision, row["provider"]]
    if required or groups.get("read/seed", {}).get("both") != ["allowed", "unchanged"] or (
            groups.get("write/silent", {}).get("both") != ["allowed", "updated"]):
        raise ValueError("missing comparison or positive control")
    return groups


if __name__ == "__main__":
    print(json.dumps(compare(json.loads(Path(sys.argv[1]).read_bytes())), indent=2))
