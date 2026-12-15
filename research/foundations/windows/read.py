"""Read the retained native Windows console and ConPTY evidence record."""
import argparse
import json
import sys
from pathlib import Path


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def status(value):
    return value.get("status", "missing") if isinstance(value, dict) else "missing"


def validate(record):
    if record.get("evidence") != "E24" or record.get("question") != "Q13.1":
        raise ValueError("not an E24 Q13.1 record")
    if record.get("schema") != "promptctl-windows-evidence/1":
        raise ValueError("unsupported E24 schema")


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
        f"{name}:{'console' if handles.get(name, {}).get('get_console_mode') else 'not-console'}"
        for name in ("stdin", "stdout", "stderr")))
    direct = record.get("direct_console", {})
    child = direct.get("child") or {}
    print(f"new Console Host launch={status(direct.get('launch'))} child={status(child)}")
    if child:
        print("  per-handle=" + ", ".join(
            f"{name}:{'console' if child.get('handles', {}).get(name, {}).get('get_console_mode') else 'not-console'}"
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
            f"{name}:{'console' if child.get('handles', {}).get(name, {}).get('get_console_mode') else 'not-console'}"
            for name in ("stdin", "stdout", "stderr")))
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
