"""Read the retained native Windows console and ConPTY evidence record."""
import argparse
import json
import sys
from pathlib import Path


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def status(value):
    if isinstance(value, dict):
        return value.get("status", "missing")
    return value if isinstance(value, str) else "missing"


def handle_category(value):
    if not isinstance(value, dict) or "get_console_mode" not in value or value["get_console_mode"] is None:
        return "unobserved"
    return "console" if value["get_console_mode"] else "not-console"


def validate(record):
    if record.get("evidence") != "E24" or record.get("question") != "Q13.1":
        raise ValueError("not an E24 Q13.1 record")
    if record.get("schema") != "promptctl-windows-evidence/1":
        raise ValueError("unsupported E24 schema")
    direct = record.get("direct_console", {})
    direct_child = direct.get("child")
    direct_control_valid = bool(
        status(direct.get("launch")) == "observed" and isinstance(direct_child, dict)
        and status(direct_child) == "observed"
        and status(direct_child.get("cleanup")) == "completed"
        and direct_child.get("mode_restoration", {}).get("exactly_restored") is True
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
        and all(pipe_child.get("console_redirected", {}).get(name) is True for name in ("stdin", "stdout", "stderr"))
        and pipe.get("stdout_hex") == "43385f5354444f5554"
        and pipe.get("stderr_hex") == "43385f535444455252"
        and pipe.get("exit_code") == 0)
    if status(pipe) == "observed" and not pipe_control_valid:
        raise ValueError("pipe control observed without split-stream and synthetic-input controls")
    if status(pipe) == "failed_setup" and pipe_control_valid:
        raise ValueError("pipe controls pass but status says failed_setup")

    conpty = record.get("conpty", {})
    host = conpty.get("host", {})
    child = conpty.get("child")
    conpty_control_valid = bool(
        status(host) == "observed" and isinstance(child, dict) and status(child) == "observed"
        and status(host.get("resize")) == "observed" and status(host.get("input")) == "observed"
        and status(host.get("cleanup")) == "completed"
        and status(child.get("cleanup")) == "completed"
        and status(child.get("input")) == "observed"
        and child.get("input", {}).get("response_hex") == "78")
    if status(conpty) == "observed" and not conpty_control_valid:
        raise ValueError("ConPTY observed without resize, synthetic-input, child, or cleanup controls")
    if status(conpty) == "failed_setup" and conpty_control_valid:
        raise ValueError("ConPTY controls pass but status says failed_setup")

    if status(record.get("cleanup")) == "observed" and record.get("cleanup", {}).get("collector_owned_children_closed") is not True:
        raise ValueError("collector cleanup marked observed without closure confirmation")


def render(record):
    validate(record)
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
    print(f"new Console Host launch={status(direct.get('launch'))} child={status(child)}")
    if child:
        print("  per-handle=" + ", ".join(
            f"{name}:{handle_category(child.get('handles', {}).get(name))}"
            for name in ("stdin", "stdout", "stderr")))
        print(f"  dimensions={child.get('dimensions_before')}→{child.get('dimensions_after')} "
              f"mode-restored={child.get('mode_restoration', {}).get('exactly_restored')} "
              f"synthetic-console-key={status(child.get('input_events'))}")
        print("  queries=" + ", ".join(
            f"{name}:{status(value)}:{value.get('response_hex', '')}"
            for name, value in child.get("queries", {}).items()))
    pipe = record.get("redirected_pipes", {})
    pipe_child = pipe.get("child") or {}
    print(f"redirected-pipe control={status(pipe)} stdin/stdout/stderr redirected="
          f"{pipe_child.get('console_redirected')} stdout={pipe.get('stdout_hex')} stderr={pipe.get('stderr_hex')}")
    conpty = record.get("conpty", {})
    host = conpty.get("host", {})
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
        print("named frontends=" + ", ".join(f"{name}:{status(value)}" for name, value in frontends.items()))
    print(f"collector cleanup={status(record.get('cleanup'))}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    args = parser.parse_args(argv)
    try:
        render(load(args.evidence))
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"invalid evidence: {type(error).__name__}: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
