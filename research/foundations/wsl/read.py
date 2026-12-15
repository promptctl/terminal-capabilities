"""Read E25 WSL evidence and optionally pair its POSIX child with E23."""
import argparse
import json
import sys
from pathlib import Path


NATIVE_CASE = "gnome-terminal-direct"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def status(value):
    return value.get("status", "missing") if isinstance(value, dict) else "missing"


def validate(record):
    if record.get("evidence") != "E25" or record.get("question") != "Q13.1":
        raise ValueError("not an E25 Q13.1 record")
    if record.get("schema") != "promptctl-wsl-evidence/1":
        raise ValueError("unsupported E25 schema")
    wsl = record.get("wsl", {})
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
    if status(host) == "observed":
        if not isinstance(probe, dict) or probe.get("schema") != "promptctl-linux-probe/1":
            raise ValueError("WSL host observed without the POSIX child record")
        if (probe.get("case") != "wsl-conpty"
                or status(probe.get("ordinary_input")) != "observed"
                or probe.get("ordinary_input", {}).get("response_hex") != "78"
                or status(probe.get("resize_observation")) != "observed"
                or probe.get("termios_restored") is not True
                or status(probe.get("cleanup")) != "completed"):
            raise ValueError("WSL host observed without input, resize, restoration, and cleanup controls")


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


def render(record, pair=None):
    validate(record)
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
    print(f"synthetic ConPTY host={status(host)} child={status(probe)} "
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
        record.setdefault("comparison", {})["paired_native_reference"] = NATIVE_CASE
        record["comparison"]["same_probe_bytes"] = digest_match
        record["comparison"]["pair_status"] = "observed" if digest_match else "invalid_control"
        print(f"native Linux pair={NATIVE_CASE} same_probe_bytes={digest_match}; "
              "endpoints differ (GNOME Terminal direct vs synthetic Windows ConPTY), so values are reported side by side")
        probe_summary("Ubuntu native", native)
    print(f"isolated distro cleanup={status(record.get('cleanup'))} "
          f"unregistered={record.get('cleanup', {}).get('isolated_distro_unregistered')}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--pair", type=Path,
                        default=Path(__file__).resolve().parents[1] / "linux" / "evidence" / "ubuntu-24.04" / "E23.json")
    args = parser.parse_args(argv)
    try:
        record = load(args.evidence)
        pair = load(args.pair) if args.pair.is_file() else None
        render(record, pair)
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"invalid evidence: {type(error).__name__}: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
