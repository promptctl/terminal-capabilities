"""Compare the shared query subset in M13.3 and M13.4 after both endpoint checks."""
from pathlib import Path
import sys

# Isolated Python omits the script directory. Load the two independent offline readers.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from windows import read as native
from wsl import read as guest

# [LAW:verifiable-goals] Check the sent bytes as well as the labels in the two records.
STIMULI = {
    "cursor_position": b"\x1b[6n",
    "device_attributes": b"\x1b[c",
    "terminal_version": b"\x1b[>q",
    "foreground_color": b"\x1b]10;?\x1b\\",
    "background_color": b"\x1b]11;?\x1b\\",
    "unknown_private": b"\x1b]999;C8-control\x1b\\",
}


def replies(child):
    observed = {}
    for name, stimulus in STIMULI.items():
        row = child["queries"][name]
        if bytes.fromhex(row["stimulus_hex"]) != stimulus:
            raise ValueError(f"{name} query changed")
        value = bytes.fromhex(row["response_hex"])
        if row["status"] != ("observed" if value else "silent"):
            raise ValueError(f"{name} response incomplete or inconsistent")
        observed[name] = value
    if observed["cursor_position"] != b"\x1b[1;1R" or observed["unknown_private"]:
        raise ValueError("cursor or unrecognized-request control failed")
    return observed


def compare(windows, wsl, name):
    """Compare one desktop pair, independently of the synthetic host's resize."""
    left = windows["frontends"][name]
    right = wsl["frontend_attempts"][name]
    package = name.replace("_", "-")
    release = windows["frontend_packages"][package]
    if (release["status"] != "available" or not release["package_sha256"]
            or release != wsl["frontend_packages"][package]):
        raise ValueError(f"{name} release differs or was unavailable")
    for attempt, suffix in ((left, "native"), (right, "wsl")):
        if (attempt["status"] != "observed" or attempt["version"] != release["version"]
                or attempt["probe"]["case"] != f"{package}-{suffix}"
                or attempt["synthetic_input"]["foreground_verified"] is not True):
            raise ValueError(f"{name} missing verified {suffix} child")
    for key in ("serving_process", "serving_process_version"):
        if not left["window"][key] or left["window"][key] != right["window"][key]:
            raise ValueError(f"{name} window identity differs")
    win, linux = left["probe"], right["probe"]
    if (win["mode_restoration"]["exactly_restored"] is not True or linux["termios_restored"] is not True
            or linux["collector_sha256"] != wsl["collector_digests"]["linux_probe_py"]):
        raise ValueError(f"{name} restoration or probe control failed")
    size = linux["controlling_tty_cells_before"]
    grid = (size["columns"], size["rows"])
    for when in ("before", "after"):
        dimensions = win[f"dimensions_{when}"]
        if ((dimensions["window_columns"], dimensions["window_rows"]) != grid
                or linux[f"controlling_tty_cells_{when}"] != size):
            raise ValueError(f"{name} child grids differ")
    first, second = replies(win), replies(linux)
    return grid, first, second


def bridge_rows(windows, wsl):
    """Require both endpoints and compare the independent host output with their grid reports."""
    native_arm, linux_arm = windows["conpty"], wsl["host_harness"]
    if (native_arm["status"] != "observed" or linux_arm["status"] != "observed"
            or native_arm["host_harness"] != linux_arm["host"]):
        raise ValueError("missing or unmatched ConPTY paths")
    for label, host in (("native", native_arm["host"]), ("WSL", linux_arm["result"])):
        if (host["child_exit_code"] != 0 or host["cleanup"]["owned_child_terminated"] is not False
                or host["input"]["ready_marker_seen"] is not True or host["resize"]["hresult"] != 0):
            raise ValueError(f"{label} ConPTY launch, readiness, resize or exit failed")
        output = bytes.fromhex(host["output_hex"])
        if len(output) != host["output_bytes"] or b"C8_INPUT_READY" not in output:
            raise ValueError(f"{label} incomplete ConPTY output")
        # A changed bridge signal is an outcome, independent of the observed child grid.
        before, resize, after = output.partition(b"\x1b[8;32;100t")
        yield (f"{label} · outer resize frame={bool(resize)} · "
               f"label before={b'C8_LINK' in before} after={b'C8_LINK' in after if resize else 'unclassified'}")


def paired_rows(windows, wsl):
    for key in ("windows", "runner_image"):
        if windows["source_versions"][key] != wsl["source_versions"][key]:
            raise ValueError(f"different {key} builds")
    if windows["collector_digests"] != wsl["collector_digests"]:
        raise ValueError("collector revisions differ")
    yield from bridge_rows(windows, wsl)
    for name in ("windows_terminal", "conemu"):
        (columns, rows), first, second = compare(windows, wsl, name)
        yield f"{name} · {columns}×{rows} · native / WSL response bytes"
        for query in STIMULI:
            a, b = first[query], second[query]
            yield f"  {query} · {a.hex() or 'silent'} / {b.hex() or 'silent'} · {'same' if a == b else 'different'}"


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("usage: compare.py E25.json E24.json E23.json")
    wsl_path, native_path, linux_path = map(Path, sys.argv[1:])
    wsl, windows = guest.load(wsl_path), native.load(native_path)
    native.validate(windows, native_path.parent)
    guest.render(wsl, guest.load(linux_path), wsl_path.parent)
    print(*paired_rows(windows, wsl), sep="\n")
