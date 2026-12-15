"""Assemble child probes and raster observations into the E23 research record."""
import argparse
import hashlib
import json
import platform
import stat
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
STUDY = Path(__file__).resolve().parent
APPS = {
    "gnome-terminal": ["gnome-terminal", "--version"],
    "ptyxis": ["ptyxis", "--version"],
    "konsole": ["konsole", "--version"],
    "kitty": ["kitty", "--version"],
    "alacritty": ["alacritty", "--version"],
    "tmux": ["tmux", "-V"],
}
DEFAULTS = {
    "24.04": {
        "application": "GNOME Terminal",
        "source": "https://ubuntu.com/desktop/docs/en/24.04/how-to/change-the-default-terminal/",
    },
    "24.10": {
        "application": "GNOME Terminal",
        "source": "https://ubuntu.com/desktop/docs/en/24.04/how-to/change-the-default-terminal/",
    },
    "25.10": {
        "application": "Ptyxis",
        "source": "https://wiki.ubuntu.com/Ptyxis",
    },
    "26.04": {
        "application": "Ptyxis",
        "source": "https://wiki.ubuntu.com/Ptyxis",
    },
}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def version(command):
    try:
        result = subprocess.run(command, check=False, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, timeout=5)
        line = result.stdout.splitlines()[0][:200] if result.stdout else ""
        return {"status": "observed" if result.returncode == 0 else "failed_setup",
                "version_output": line, "exit_status": result.returncode}
    except (OSError, subprocess.TimeoutExpired) as error:
        return {"status": "failed_setup", "failure": type(error).__name__}


def release():
    values = {}
    try:
        for line in Path("/etc/os-release").read_text(encoding="utf-8").splitlines():
            key, separator, value = line.partition("=")
            if separator and key in ("ID", "VERSION_ID", "PRETTY_NAME"):
                values[key.lower()] = value.strip().strip('"')
    except OSError:
        pass
    return values


def package_versions(path):
    values = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        package, separator, value = line.partition("\t")
        if separator:
            values[package] = value
    try:
        result = subprocess.run(["dpkg-query", "-W", "-f=${binary:Package}\t${Version}\n",
                                 "libvte*", "libkonsole*", "libkf6*"], check=False,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        for line in result.stdout.splitlines():
            package, separator, value = line.partition("\t")
            if separator:
                values[package] = value
    except OSError:
        pass
    return dict(sorted(values.items()))


def read_optional(path):
    try:
        return Path(path).read_text(encoding="utf-8").strip()
    except OSError:
        return None


def read_json(path):
    try:
        return json.loads(Path(path).read_bytes())
    except (OSError, json.JSONDecodeError) as error:
        return {"status": "failed_setup", "failure": type(error).__name__}


def alternative_selection():
    try:
        result = subprocess.run(["update-alternatives", "--query", "x-terminal-emulator"],
                                check=False, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                text=True, timeout=5)
    except (OSError, subprocess.TimeoutExpired) as error:
        return {"status": "failed_setup", "failure": type(error).__name__}
    values = {}
    for line in result.stdout.splitlines():
        key, separator, value = line.partition(": ")
        if separator and key in ("Status", "Value"):
            values[key.lower()] = Path(value).name if key == "Value" else value
    return {"status": "observed" if result.returncode == 0 else "not_configured",
            **values}


LAUNCH_SETTINGS = {
    "gnome-terminal": ["--wait", "--window", "--geometry=80x24"],
    "ptyxis": ["--standalone", "--new-window", "--execute"],
    "konsole": ["--separate", "--nofork", "-e"],
    "kitty": ["--class", "--title", "initial_window_width=80", "initial_window_height=24"],
    "alacritty": ["--class", "--title", "window.dimensions.columns=80", "window.dimensions.lines=24", "-e"],
}


def profile_state(work, case, phase):
    path = Path(work) / f"{case}.profile-{phase}.json"
    try:
        return json.loads(path.read_bytes())
    except (OSError, json.JSONDecodeError):
        return None


def cases(work, surfaces):
    result = []
    for path in sorted(Path(work).glob("*-direct.json")) + sorted(Path(work).glob("*-tmux.json")):
        case = path.stem
        probe = json.loads(path.read_bytes())
        host_path = Path(work) / (case + ".host.json")
        host = json.loads(host_path.read_bytes()) if host_path.exists() else {
            "window_visible": False, "title_matched": False,
            "screenshot": {"status": "not_attempted"},
            "resize": {"status": "not_attempted"},
            "ordinary_input": {"status": "not_attempted"},
        }
        exit_text = read_optional(Path(work) / (case + ".launch-exit"))
        app = case.rsplit("-", 1)[0]
        record = {"case": case, "application": case.rsplit("-", 1)[0],
                  "layer": case.rsplit("-", 1)[1], "probe": probe,
                  "host_actions": host,
                  "settings": {
                      "launch_options": LAUNCH_SETTINGS.get(app, []),
                      "fresh_home_empty_before_launch": (profile_state(work, case, "start") or {}).get("empty"),
                      "profile_after_exit": profile_state(work, case, "end"),
                      "profile_removed_after_capture": not (Path(surfaces).parent / "profiles" / case).exists(),
                      "grid_requested_cells": {"columns": 80, "rows": 24},
                      "query_window_ns": 250_000_000,
                  },
                  "application_exit_status": int(exit_text) if exit_text and exit_text.isdigit() else None,
                  "tmux_cleanup": read_optional(Path(work) / (case + ".tmux-cleanup"))
                  if case.endswith("-tmux") else "not_applicable"}
        shot = host.get("screenshot", {})
        if shot.get("status") == "captured":
            image_path = Path(surfaces) / shot.get("image", "")
            record["surface_file_valid"] = image_path.is_file() and sha256(image_path) == shot.get("sha256")
        else:
            record["surface_file_valid"] = False
        result.append(record)
    return result


def not_attempted(path):
    rows = []
    try:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            name, separator, reason = line.partition("\t")
            if separator:
                rows.append({"application": name, "status": "not_attempted",
                             "reason": reason})
    except OSError:
        pass
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--surfaces", required=True, type=Path)
    parser.add_argument("--packages", required=True, type=Path)
    args = parser.parse_args()
    distro = release()
    defaults = DEFAULTS.get(distro.get("version_id"), {
        "application": None, "source": None})
    source_files = ("probe.py", "host_actions.py", "assemble.py", "run.sh",
                    "profile_state.py", "vte_policy.py")
    sources = {name: sha256(STUDY / name) for name in source_files}
    console_nodes = {}
    for name in ("tty0", "tty1"):
        try:
            metadata = Path("/dev", name).stat()
            console_nodes[name] = stat.S_ISCHR(metadata.st_mode)
        except OSError:
            console_nodes[name] = False
    try:
        console_reported = bool(Path("/proc/consoles").read_text(encoding="ascii").strip())
    except OSError:
        console_reported = None
    vte = read_json(Path(args.work) / "vte-policy.json")
    if isinstance(vte.get("runs"), list):
        for item in vte["runs"]:
            image = Path(args.surfaces) / item.get("appearance", {}).get("image", "")
            item["surface_file_valid"] = (image.is_file() and
                                          sha256(image) == item.get("appearance", {}).get("sha256"))
    record = {
        "evidence": "E23",
        "question": "Q13.1",
        "method": "M13.2",
        "schema": "promptctl-linux-evidence/1",
        "utc": datetime.now(timezone.utc).isoformat(),
        "source_versions": {"python": platform.python_version(), "platform": sys.platform,
                            "kernel": platform.release(), "machine": platform.machine(),
                            "distro": distro},
        "collector_digests": sources,
        "recorder_sha256": sources["run.sh"],
        "packages": package_versions(args.packages),
        "application_versions": {name: version(command) for name, command in APPS.items()},
        "ubuntu_desktop_default": defaults,
        "runner_terminal_alternative": alternative_selection(),
        "runs": cases(args.work, args.surfaces),
        "not_attempted": not_attempted(Path(args.work) / "not-attempted.tsv"),
        "vte_policy": vte,
        "virtual_console": {
            "status": "not_attempted",
            "device_nodes_observed": console_nodes,
            "registered_console_reported": console_reported,
            "reason": "Node presence is metadata only. This hosted job is not an isolated kernel-console control; no /dev/ttyN was opened or written.",
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.output.with_name(args.output.name + ".tmp")
    temporary.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(args.output)


if __name__ == "__main__":
    main()
