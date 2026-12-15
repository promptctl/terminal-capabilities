"""Shared offline checks on the window under test. No terminal or GUI imports."""


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def children(run, routes=("direct", "tmux")):
    require("failure" not in run and set(run["runs"]) == set(routes), "missing run")
    for name, host in run["runs"].items():
        require(host["removed"] and not host["host_exit"] and "terminated" not in host, "host cleanup")
        row = host["child"]
        require("failure" not in row and row["restored"] and row["foreground"], "foreground or cleanup")
        require(row["size"] == [80, 24], "initial geometry")
        yield name, row


def stripe(screen, columns):
    x, y, w, h = screen["stripe"]
    width, height = screen["dimensions"]
    require(4 <= w <= 80 and w < h < 4*w and x >= 0 and y >= 0 and y + 2*h <= height
            and 0 <= width - x - columns*w <= w, "uncalibrated geometry")
    r, g, b = screen["reference"]
    require(g - r > 110 and g > b, "reference colour")
    return w, h
