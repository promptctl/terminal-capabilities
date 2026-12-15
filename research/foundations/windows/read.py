"""Read the retained native Windows console and ConPTY evidence record."""
import argparse
import json
import hashlib
import re
import sys
from pathlib import Path


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def status(value):
    if isinstance(value, dict):
        return value.get("status", "unobserved")
    return value if isinstance(value, str) else "unobserved"


def handle_category(value):
    if not isinstance(value, dict) or "get_console_mode" not in value or value["get_console_mode"] is None:
        return "unobserved"
    return "console" if value["get_console_mode"] else "not-console"


def restored(child):
    modes = child.get("mode_restoration", {})
    return (status(modes) == "completed" and modes.get("exactly_restored") is True
            and all(type(modes.get(f"{side}_before")) is int
                    and modes[f"{side}_before"] == modes.get(f"{side}_after")
                    for side in ("input", "output")))


def disposal(record):
    # [LAW:verifiable-goals] The original aggregate flag was unconditional. Each launched
    # process supplies its own exit result. The pipe child has no console modes to undo.
    def checked(case, process_exit, child):
        if status(case) in {"not_attempted", "unobserved"}:
            return "not_attempted"
        if not process_exit:
            return "unverified"
        if child is not None and (status(child.get("cleanup")) != "completed" or not restored(child)):
            return "unverified"
        return "completed"

    direct = record["direct_console"]
    launch = direct.get("launch", {})
    pipe = record["redirected_pipes"]
    conpty = record["conpty"]
    host = conpty.get("host") or {}
    states = {
        "direct_console": checked(direct, launch.get("exit_code") == 0 and launch.get("cleanup") == "completed", direct.get("child")),
        "redirected_pipes": checked(pipe, pipe.get("exit_code") == 0, None),
        "conpty": checked(conpty, host.get("child_exit_code") == 0 and status(host.get("cleanup")) == "completed", conpty.get("child")),
    }
    for name, attempt in record["frontends"].items():
        if name != "console_host":
            cleanup = attempt.get("cleanup", {})
            states[name] = checked(attempt, status(cleanup) == "completed" and cleanup.get("process_exited") is True,
                                   attempt.get("probe"))
    return states


def validate(record, evidence_directory=None):
    if record.get("evidence") != "E24" or record.get("question") != "Q13.1":
        raise ValueError("not an E24 Q13.1 record")
    if record.get("schema") != "promptctl-windows-evidence/1":
        raise ValueError("unsupported E24 schema")
    direct = record.get("direct_console", {})
    direct_child = direct.get("child")
    direct_handles = (direct_child or {}).get("handles", {})
    direct_control_valid = bool(
        status(direct.get("launch")) == "observed" and isinstance(direct_child, dict)
        and status(direct_child) == "observed"
        and all(isinstance(direct_handles.get(name), dict)
                and direct_handles[name].get("get_console_mode") is True
                and isinstance(direct_handles[name].get("mode_flags"), int)
                for name in ("stdin", "stdout", "stderr"))
        and status(direct_child.get("cleanup")) == "completed"
        and restored(direct_child)
        and status(direct_child.get("input_events")) == "observed"
        and direct_child.get("input_events", {}).get("response_hex") == "78")
    if status(direct) == "observed" and not direct_control_valid:
        raise ValueError("new-console observed without child, input, or restoration controls")
    if status(direct) == "failed_setup" and direct_control_valid:
        raise ValueError("new-console controls pass but status says failed_setup")

    pipe = record.get("redirected_pipes", {})
    pipe_child = pipe.get("child")
    pipe_control_valid = bool(
        isinstance(pipe_child, dict) and status(pipe_child.get("exit_status")) == "observed"
        and pipe_child.get("synthetic_input_hex") == "78"
        and all(pipe_child.get("console_api_handles", {}).get(name, {}).get("get_console_mode") is False
                for name in ("stdin", "stdout", "stderr"))
        and all(pipe_child.get("console_redirected", {}).get(name) is True for name in ("stdin", "stdout", "stderr"))
        and pipe.get("stdout_hex") == "43385f5354444f5554"
        and pipe.get("stderr_hex") == "43385f535444455252"
        and pipe.get("exit_code") == 0)
    if status(pipe) == "observed" and not pipe_control_valid:
        raise ValueError("pipe control observed without split-stream and synthetic-input controls")
    if status(pipe) == "failed_setup" and pipe_control_valid:
        raise ValueError("pipe controls pass but status says failed_setup")

    conpty = record.get("conpty", {})
    host = conpty.get("host") or {}
    child = conpty.get("child")
    requested = host.get("requested_cells", {})
    initial = host.get("initial_cells", {})
    child_dimensions = (child or {}).get("dimensions_after", {})
    device_handles = (child or {}).get("console_device_handles", {})
    child_handles = (child or {}).get("handles", {})
    output_redactions = host.get("output_redactions", {})
    conpty_control_valid = bool(
        status(host) == "observed" and isinstance(child, dict) and status(child) == "observed"
        and status(host.get("resize")) == "observed" and status(host.get("input")) == "observed"
        and status(host.get("cleanup")) == "completed"
        and status(child.get("cleanup")) == "completed"
        and status(child.get("input")) == "observed"
        and child.get("input", {}).get("response_hex") == "78"
        and all(isinstance(child_handles.get(name), dict)
                and isinstance(child_handles[name].get("get_console_mode"), bool)
                for name in ("stdin", "stdout", "stderr"))
        and all(isinstance(device_handles.get(name), dict)
                and device_handles[name].get("get_console_mode") is True
                for name in ("CONIN$", "CONOUT$"))
        and initial.get("columns") == 80 and initial.get("rows") == 24
        and (child.get("dimensions_before") or {}).get("window_columns") == 80
        and (child.get("dimensions_before") or {}).get("window_rows") == 24
        and requested.get("columns") == 100 and requested.get("rows") == 32
        and restored(child)
        and output_redactions.get("length_preserved") is True
        and isinstance(output_redactions.get("osc8_numeric_ids"), int)
        and child_dimensions.get("window_columns") == requested.get("columns")
        and child_dimensions.get("window_rows") == requested.get("rows"))
    if status(conpty) == "observed" and not conpty_control_valid:
        raise ValueError("ConPTY observed without resize, synthetic-input, child, or cleanup controls")
    if status(conpty) == "failed_setup" and conpty_control_valid:
        raise ValueError("ConPTY controls pass but status says failed_setup")

    states = disposal(record)
    arms = {**record["frontends"], "direct_console": direct, "conpty": conpty, "redirected_pipes": pipe}
    for name, result in states.items():
        if status(arms[name]) in {"observed", "not_observed"} and result != "completed":
            raise ValueError(f"{name} lacks verified process exit or mode restoration")

    for name, attempt in record.get("frontends", {}).items():
        if name == "console_host" or not isinstance(attempt, dict):
            continue
        if status(attempt) == "observed":
            probe = attempt.get("probe")
            response = ((probe or {}).get("input") or {}).get("response_hex")
            if (not isinstance(probe, dict) or status(probe) != "observed"
                    or response != "78" or status(probe.get("cleanup")) != "completed"
                    or not restored(probe)
                    or status(attempt.get("ready_marker")) != "observed"
                    or status(attempt.get("synthetic_input")) != "observed"
                    or status(attempt.get("cleanup")) != "completed"):
                raise ValueError(f"frontend {name} observed without input, readiness, probe, or disposal controls")
        screenshot = attempt.get("screenshot", {})
        if status(screenshot) == "observed":
            filename = screenshot.get("file", "")
            digest = screenshot.get("sha256", "")
            if (not filename or Path(filename).name != filename or not filename.endswith(".png")
                    or not re.fullmatch(r"[0-9a-f]{64}", digest)):
                raise ValueError(f"frontend {name} screenshot reference is malformed")
            if evidence_directory is not None:
                image_path = Path(evidence_directory) / filename
                if (not image_path.is_file()
                        or hashlib.sha256(image_path.read_bytes()).hexdigest() != digest):
                    raise ValueError(f"frontend {name} screenshot digest does not match retained image")



def render(record, evidence_directory=None):
    validate(record, evidence_directory)
    source = record.get("source_versions", {})
    windows = source.get("windows", {})
    image = source.get("runner_image", {})
    print(f"E24 {record.get('utc', 'missing')} Windows build={windows.get('build', 'missing')} "
          f"runner={image.get('image_os', 'missing')}@{image.get('image_version', 'missing')} "
          f"PowerShell={source.get('powershell', 'missing')}")
    handles = record.get("runner_handles", {})
    print("workflow handles=" + ", ".join(
        f"{name}:{handle_category(handles.get(name))}"
        for name in ("stdin", "stdout", "stderr")))
    direct = record.get("direct_console", {})
    child = direct.get("child") or {}
    print(f"new console launch={status(direct.get('launch'))} child={status(child)}")
    if child:
        print("  per-handle=" + ", ".join(
            f"{name}:{handle_category(child.get('handles', {}).get(name))}"
            for name in ("stdin", "stdout", "stderr")))
        print(f"  dimensions={child.get('dimensions_before')}→{child.get('dimensions_after')} "
              f"mode-restored={child.get('mode_restoration', {}).get('exactly_restored')} "
              f"synthetic-console-key={status(child.get('input_events'))}")
        window = child.get("window") or {}
        process = window.get("serving_process") or "unobserved"
        identity = "observed" if isinstance(process, str) and process.lower() in ("openconsole.exe", "conhost.exe") else "unestablished"
        lookup = "observed" if window.get("available") is True else "not_observed"
        print(f"  console-window lookup={lookup} visible={window.get('visible', 'unobserved')} "
              f"serving-process={process} geometry={window.get('pixel_width', 'unobserved')}x{window.get('pixel_height', 'unobserved')} "
              f"Console Host identity={identity}")
        print("  queries=" + ", ".join(
            f"{name}:{status(value)}:{value.get('response_hex', '')}"
            for name, value in child.get("queries", {}).items()))
    pipe = record.get("redirected_pipes", {})
    pipe_child = pipe.get("child") or {}
    print(f"redirected-pipe control={status(pipe)} stdin/stdout/stderr redirected="
          f"{pipe_child.get('console_redirected')} stdout={pipe.get('stdout_hex')} stderr={pipe.get('stderr_hex')}")
    conpty = record.get("conpty", {})
    host = conpty.get("host") or {}
    child = conpty.get("child") or {}
    print(f"synthetic ConPTY host={status(host)} child={status(child)} "
          f"resize={status(host.get('resize'))} input={status(host.get('input'))} "
          f"cleanup={status(host.get('cleanup'))}")
    if child:
        print("  per-handle=" + ", ".join(
            f"{name}:{handle_category(child.get('handles', {}).get(name))}"
            for name in ("stdin", "stdout", "stderr")))
        devices = child.get("console_device_handles", {})
        print("  console-device-apis=" + ", ".join(
            f"{name}:{handle_category(value.get('mode')) if value.get('opened') else 'unobserved'}"
            for name, value in devices.items()))
        print(f"  dimensions={child.get('dimensions_before')}→{child.get('dimensions_after')} "
              f"mode-restored={child.get('mode_restoration', {}).get('exactly_restored')}")
    frontends = record.get("frontends", {})
    if frontends:
        packages = record.get("frontend_packages", {})
        print("named frontend attempts:")
        for name, value in frontends.items():
            if name == "console_host":
                continue
            package = packages.get(name.replace("windows_terminal", "windows-terminal"), {})
            window = value.get("window") or {}
            print(f"  {name}: {status(value)} version={value.get('version', package.get('version', 'unobserved'))} "
                  f"launch={value.get('launch_category', 'unobserved')} ready={status(value.get('ready_marker'))} "
                  f"visible={window.get('visible', 'unobserved')} screenshot={status(value.get('screenshot'))} "
                  f"screenshot-sha256={value.get('screenshot', {}).get('sha256', 'unobserved')} "
                  f"synthetic-input={status(value.get('synthetic_input'))}")
            if isinstance(value.get("probe"), dict):
                probe = value["probe"]
                print(f"    probe={status(probe)} handles={probe.get('handles')} input={probe.get('input')}")
    print("per-arm disposal=" + ", ".join(f"{name}:{value}" for name, value in disposal(record).items()))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    args = parser.parse_args(argv)
    try:
        render(load(args.evidence), args.evidence.resolve().parent)
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"invalid evidence: {type(error).__name__}: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
