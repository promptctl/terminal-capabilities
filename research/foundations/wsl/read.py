"""Read E25 WSL evidence and optionally pair its POSIX child with E23."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path


NATIVE_CASE = "gnome-terminal-direct"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def status(value):
    return value.get("status", "unobserved") if isinstance(value, dict) else "unobserved"


def arm_cleanup(value):
    if not isinstance(value, dict):
        return "unobserved"
    if value.get("status") in ("not_attempted", "failed_setup") and not any(
            key in value for key in ("launch", "probe", "result", "cleanup")):
        return "not_applicable"
    own_cleanup = value.get("cleanup")
    if isinstance(own_cleanup, dict) and "status" in own_cleanup:
        if own_cleanup["status"] not in ("completed", "not_applicable"):
            return "failed"
    states = []
    for key in ("result", "probe"):
        nested = value.get(key)
        if isinstance(nested, dict):
            states.append(arm_cleanup(nested))
    if isinstance(own_cleanup, dict) and own_cleanup.get("status") == "completed":
        states.append("completed")
    if "termios_restored" in value and value.get("termios_restored") is not True:
        return "failed"
    if any(state == "failed" for state in states):
        return "failed"
    if any(state == "unobserved" for state in states):
        return "unobserved"
    return "completed" if states else "not_applicable" if value.get("status") in ("not_attempted", "failed_setup") else "unobserved"


def validate(record, evidence_directory=None):
    if record.get("evidence") != "E25" or record.get("question") != "Q13.1":
        raise ValueError("not an E25 Q13.1 record")
    if record.get("schema") != "promptctl-wsl-evidence/1":
        raise ValueError("unsupported E25 schema")
    wsl = record.get("wsl", {})
    if (status(record.get("host_harness")) == "observed"
            or any(status(value) == "observed" for value in record.get("frontend_attempts", {}).values())):
        if status(wsl) != "observed":
            raise ValueError("observed child without verified WSL installation")
    if status(wsl) == "observed":
        release = wsl.get("ubuntu_release", {})
        if wsl.get("generation") != 2 or release.get("id") != "ubuntu" or release.get("version_id") != "24.04":
            raise ValueError("WSL observed without verified Ubuntu 24.04 generation 2")
        if not wsl.get("install_source", "").startswith("https://releases.ubuntu.com/24.04.5/"):
            raise ValueError("WSL observed without the verified official image source")
        digest = wsl.get("install_digest_sha256", "")
        if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
            raise ValueError("WSL observed without a valid image digest")
    cleanup = record.get("cleanup", {})
    if cleanup.get("status") == "completed" and cleanup.get("isolated_distro_unregistered") is not True:
        raise ValueError("WSL cleanup completed without confirming unregister")
    host = record.get("host_harness", {})
    probe = host.get("probe")
    complete_frontend = any(status(value) == "observed" for value in record.get("frontend_attempts", {}).values())
    if (status(host) == "observed" or complete_frontend) and (
            status(cleanup) != "completed" or cleanup.get("isolated_distro_unregistered") is not True):
        raise ValueError("observed WSL data lacks verified distro disposal")
    if status(host) == "observed":
        if not isinstance(probe, dict) or probe.get("schema") != "promptctl-linux-probe/1":
            raise ValueError("WSL host observed without the POSIX child record")
        result = host.get("result", {})
        requested = result.get("requested_cells", {})
        initial = result.get("initial_cells", {})
        output_redactions = result.get("output_redactions", {})
        before = probe.get("controlling_tty_cells_before", {})
        cells = probe.get("controlling_tty_cells_after", {})
        if (probe.get("case") != "wsl-conpty"
                or status(probe.get("child_exit")) != "completed"
                or status(probe.get("ordinary_input")) != "observed"
                or probe.get("ordinary_input", {}).get("response_hex") != "78"
                or status(probe.get("resize_observation")) != "observed"
                or probe.get("termios_restored") is not True
                or status(probe.get("cleanup")) != "completed"
                or probe.get("collector_sha256") != wsl.get("probe_collector_sha256")
                or status(result) != "observed"
                or result.get("child_exit_code") != 0
                or status(result.get("resize")) != "observed"
                or status(result.get("input")) != "observed"
                or result.get("input", {}).get("stimulus_hex") != "78"
                or requested.get("columns") != 100 or requested.get("rows") != 32
                or initial.get("columns") != 80 or initial.get("rows") != 24
                or before.get("columns") != 80 or before.get("rows") != 24
                or cells.get("columns") != requested.get("columns")
                or cells.get("rows") != requested.get("rows")
                or status(result.get("cleanup")) != "completed"
                or output_redactions.get("length_preserved") is not True
                or not isinstance(output_redactions.get("osc8_numeric_ids"), int)
                or status(cleanup) != "completed"
                or cleanup.get("isolated_distro_unregistered") is not True):
            raise ValueError("WSL host observed without input, resize, restoration, and cleanup controls")
    for name, attempt in record.get("frontend_attempts", {}).items():
        if not isinstance(attempt, dict):
            continue
        if status(attempt) in {"observed", "not_observed"}:
            cleanup = attempt.get("cleanup", {})
            if status(cleanup) != "completed" or cleanup.get("process_exited") is not True:
                raise ValueError(f"WSL frontend {name} process exit unverified")
        if status(attempt) == "observed":
            probe = attempt.get("probe")
            if (not isinstance(probe, dict) or probe.get("schema") != "promptctl-linux-probe/1"
                    or status(probe.get("child_exit")) != "completed"
                    or probe.get("termios_restored") is not True
                    or probe.get("collector_sha256") != wsl.get("probe_collector_sha256")
                    or status(probe.get("ordinary_input")) != "observed"
                    or probe.get("ordinary_input", {}).get("response_hex") != "78"
                    or status(probe.get("cleanup")) != "completed"
                    or status(attempt.get("ready_marker")) != "observed"
                    or status(attempt.get("synthetic_input")) != "observed"
                    or status(attempt.get("cleanup")) != "completed"):
                raise ValueError(f"WSL frontend {name} observed without input, readiness, probe, or disposal controls")
        screenshot = attempt.get("screenshot", {})
        if status(screenshot) == "observed":
            filename = screenshot.get("file", "")
            digest = screenshot.get("sha256", "")
            if (not filename or Path(filename).name != filename or not filename.endswith(".png")
                    or not re.fullmatch(r"[0-9a-f]{64}", digest)):
                raise ValueError(f"WSL frontend {name} screenshot reference is malformed")
            if evidence_directory is not None:
                image_path = Path(evidence_directory) / filename
                if (not image_path.is_file()
                        or hashlib.sha256(image_path.read_bytes()).hexdigest() != digest):
                    raise ValueError(f"WSL frontend {name} screenshot digest does not match retained image")


def find_native_probe(pair):
    if pair.get("evidence") != "E23" or pair.get("schema") != "promptctl-linux-evidence/1":
        raise ValueError("pair must be an E23 promptctl-linux-evidence/1 record")
    matches = [row.get("probe") for row in pair.get("runs", [])
               if row.get("case") == NATIVE_CASE and isinstance(row.get("probe"), dict)]
    if len(matches) != 1:
        raise ValueError(f"expected one {NATIVE_CASE} probe, found {len(matches)}")
    return matches[0]


def probe_summary(label, probe):
    queries = probe.get("queries", {})
    print(f"{label} case={probe.get('case', 'missing')} schema={probe.get('schema', 'missing')} "
          f"sha256={probe.get('collector_sha256', 'missing')}")
    print(f"  distro={probe.get('source_versions', {}).get('distro')} "
          f"kernel={probe.get('source_versions', {}).get('kernel', 'missing')} "
          f"controlling-tty={probe.get('controlling_tty', 'missing')} "
          f"cells={probe.get('controlling_tty_cells_before')}→{probe.get('controlling_tty_cells_after')} "
          f"resize={status(probe.get('resize_observation'))}")
    print(f"  termios_restored={probe.get('termios_restored')} "
          f"cleanup={status(probe.get('cleanup'))} "
          f"synthetic_input={status(probe.get('ordinary_input'))}"
          f":{(probe.get('ordinary_input') or {}).get('response_hex', '')}")
    print("  queries=" + ", ".join(
        f"{name}:{status(value)}:{value.get('response_hex', '')}"
        for name, value in queries.items()))


def render(record, pair=None, evidence_directory=None):
    validate(record, evidence_directory)
    print(f"E25 {record.get('utc', 'missing')} WSL={status(record.get('wsl'))} "
          f"version={record.get('wsl', {}).get('version', 'missing')} "
          f"generation={record.get('wsl', {}).get('generation', 'missing')} "
          f"Ubuntu={record.get('wsl', {}).get('ubuntu_release', 'missing')}")
    wsl = record.get("wsl", {})
    if wsl.get("failure_stage") or wsl.get("failure_code"):
        print(f"  setup failure stage={wsl.get('failure_stage', 'missing')} "
              f"code={wsl.get('failure_code', wsl.get('failure_type', 'missing'))}")
    host = record.get("host_harness", {})
    probe = host.get("probe")
    result = host.get("result", {})
    probe_status = status(probe.get("child_exit")) if isinstance(probe, dict) else "unobserved"
    print(f"synthetic ConPTY host={status(host)} child={probe_status} "
          f"resize={status(result.get('resize'))} input={status(result.get('input'))} "
          f"cleanup={status(result.get('cleanup'))}")
    if probe:
        probe_summary("WSL", probe)
    if pair is None:
        print("native Linux pair=not_available (pass --pair E23.json)")
    else:
        native = find_native_probe(pair)
        paired_digest = native.get("collector_sha256")
        wsl_digest = (probe or {}).get("collector_sha256")
        expected_probe_digest = pair.get("collector_digests", {}).get("probe.py")
        digest_match = bool(paired_digest and wsl_digest and paired_digest == wsl_digest
                            and expected_probe_digest == paired_digest)
        if probe is not None and not digest_match:
            raise ValueError("paired native and WSL probe digests do not match")
        pair_status = "not_observed" if probe is None else str(digest_match)
        print(f"native Linux pair={NATIVE_CASE} same_probe_bytes={pair_status}; "
              "endpoints differ (GNOME Terminal direct vs synthetic Windows ConPTY), so values are reported side by side")
        probe_summary("Ubuntu native", native)
    print(f"isolated distro cleanup={status(record.get('cleanup'))} "
          f"unregistered={record.get('cleanup', {}).get('isolated_distro_unregistered')}")
    attempts = record.get("frontend_attempts", {})
    if attempts:
        packages = record.get("frontend_packages", {})
        print("named WSL frontend attempts:")
        for name, attempt in attempts.items():
            package_name = name.replace("windows_terminal", "windows-terminal").replace("vscode_wsl", "vscode")
            package = packages.get(package_name, {})
            extension = package.get("extension", {})
            print(f"  {name}: {status(attempt)} version={attempt.get('version', package.get('version', 'unobserved'))} "
                  f"launch={attempt.get('launch_category', 'unobserved')} ready={status(attempt.get('ready_marker'))} "
                  f"visible={attempt.get('window', {}).get('visible', 'unobserved')} "
                  f"screenshot={status(attempt.get('screenshot'))} synthetic-input={status(attempt.get('synthetic_input'))} "
                  f"screenshot-sha256={attempt.get('screenshot', {}).get('sha256', 'unobserved')} "
                  f"remote-extension={extension.get('version', extension.get('stage', 'unobserved'))}")
            if isinstance(attempt.get("probe"), dict):
                child = attempt["probe"]
                print(f"    probe={status(child.get('child_exit'))} input={child.get('ordinary_input')} resize={child.get('resize_observation')}")
    arm_states = {"process_stream_control": arm_cleanup(record.get("process_stream_control")),
                  "ConPTY": arm_cleanup(record.get("host_harness"))}
    arm_states.update({name: arm_cleanup(value) for name, value in attempts.items()})
    print("per-arm disposal=" + ", ".join(f"{name}:{value}" for name, value in arm_states.items()))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--pair", type=Path, help="Explicit Ubuntu E23 record for the cross-host comparison")
    args = parser.parse_args(argv)
    try:
        record = load(args.evidence)
        pair = load(args.pair) if args.pair is not None else None
        render(record, pair, args.evidence.resolve().parent)
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"invalid evidence: {type(error).__name__}: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
