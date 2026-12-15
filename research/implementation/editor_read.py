"""Independent M13.7 reader. Nothing here loads VS Code or the library."""
import json
from pathlib import Path
import sys

PATCH = (b"\x1b[H[\x1b]8;;https://example.org/study\x1b\\there\x1b]8;;\x1b\\] HOST-CONTROL"
         b"\x1b[48;2;16;197;55m        \x1b[0m\x1b[2;1H[there] PROVIDER")
REQUEST = b"\x1b[3;7H\x1b[6n"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def marker(image, grid):
    width, height = image["width"], image["height"]
    if not image["bounds"] or not image["count"]:
        return False
    x, y, right, bottom = image["bounds"]
    cols, rows = grid
    # [LAW:verifiable-goals] Eight cells after the twenty plain and linked cells, on the first row.
    return (0 <= x < right <= width and y == 0 and 0 < bottom <= height and
            abs(x - 20 * width / cols) <= 2 and abs(right - 28 * width / cols) <= 2 and
            abs(bottom - height / rows) <= 2 and (right - x) * bottom == image["count"])


def clicks(record):
    extended = record["method"] == "M13.7b"
    order = record["order"] if extended else "AB"
    require(order in ("AB", "BA"), "wrong provider order")
    before, after = order
    sequence = [("left", 0, before), ("right", 6, before), ("positive", 3, before),
                ("stationary", 3, after), ("return", 3, after), ("left-again", 0, after),
                ("right-again", 6, after)]
    if extended:
        sequence += [("confirmed", 3, after), ("plain", 3, None)]
    events = record["editor"]["callbacks"]
    observations = {}
    cursor = 0
    for action, (name, column, provider) in zip(record["actions"], sequence, strict=True):
        require((action["label"], action["column"], action["provider"]) == (name, column, provider)
                and action["revisit"] == (name != "stationary"), "wrong gesture or registration")
        end = action["end"]
        require(action["first"] == cursor and cursor <= end <= len(events), "unassigned callback")
        if extended:
            require(0 <= action["offered"] <= action["offers"] <= len(record["editor"]["offers"])
                    and action["elapsed_ms"] >= 500, "missing gesture control")
        observations[name] = events[cursor:end]
        cursor = end
    require(cursor == len(events), "unassigned callback")
    def expected(name):
        return [dict(name=name, start=1, length=5)]

    if observations["positive"] != expected(before):
        return dict(incomplete="no first provider positive", events=observations)
    return dict(events=observations, new_positive=any(
        observations.get(label) == expected(after) for label in ("return", "confirmed")))


def read(record):
    require(record["question"] == "Q13.1" and record["method"] in ("M13.7", "M13.7b"), "wrong registration")
    require(record["stage"] == "completed" and record["exit"] == [0, None] and record["removed"]
            and "failure" not in record, "incomplete editor")
    editor, child = record["editor"], record["child"]
    require(editor["desktop"] and not editor["remote"] and editor["active"] and editor["count"] == 1 and
            record["paired"] and child["paired"] and child["tty"] == [True] * 3 and child["foreground"],
            "unpaired child")
    require(editor["closed"] and editor["exit"] == 0 and child["restored"], "teardown")
    require(bytes.fromhex(child["row"]) == PATCH and child["write"] == len(PATCH) and
            bytes.fromhex(child["query"]) == REQUEST, "changed stimulus")
    first, second = child["sizes"]
    samples = []
    for name, sample in zip(("first", "second"), (first, second), strict=True):
        # [LAW:verifiable-goals] Cover the entire read window so a second reply cannot disappear.
        require(sample["foreground"] and sample["grid"] == sample["final"] and
                sample["sent"] == len(REQUEST) and sample["elapsed_ns"] >= 500_000_000, "unpaired read")
        view = record[name]
        require(all(n > 0 for n in (*sample["grid"], *view["css"])) and
                sample["grid"][0] >= 28 and sample["grid"][1] >= 4, "insufficient geometry")
        samples.append(dict(grid=sample["grid"], css=view["css"], cpr=sample["reply"],
                            marker=marker(view["raster"], sample["grid"])))
    result = dict(sizes=samples)
    empty = record["empty"]
    # [LAW:verifiable-goals] Preserve the resize evidence if pointer attribution fails.
    if (empty["css"] != record["first"]["css"] or empty["raster"]["count"] or empty["raster"]["bounds"]
            or any(empty["raster"][k] != record["first"]["raster"][k] for k in ("width", "height"))
            or not all(s["marker"] and s["cpr"] == "1b5b333b3752" for s in samples)):
        return dict(result, incomplete="missing stripe or cursor control")
    left, centre, right = record["hover"]
    result.update(hover=[left, centre, right], provider=clicks(record))
    return result


if __name__ == "__main__":
    for path in sys.argv[1:]:
        print(Path(path).name, json.dumps(read(json.loads(Path(path).read_bytes()))))
