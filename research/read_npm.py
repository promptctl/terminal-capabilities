"""M20.1. Consume the complete sink before inspecting any fields or stripping SGR."""
import json
import re
import sys
from pathlib import Path

PROJECT = {"name": "tc-fixture", "version": "1.0.0"}
PACKAGE = "tc-absent"
VERSION = "2.0.0"
MISSING = f"missing: {PACKAGE}@{VERSION}, required by {PROJECT['name']}@{PROJECT['version']}"
URL = "https://example.org"
LABEL = "dependency help"
PREFIX = f"Missing {PACKAGE}@{VERSION}. See "
LINK = f"{PREFIX}\x1b]8;;{URL}\x1b\\{LABEL}\x1b]8;;\x1b\\"
FALLBACK = f"{PREFIX}{LABEL} ({URL})"
SGR = re.compile(r"\x1b\[[0-9;:]*m")
ENV = {
    "HOME": "<fixture>/home", "PATH": "/bin:/usr/bin", "TERM": "xterm-256color",
    "TERM_PROGRAM": "iTerm.app", "TERM_PROGRAM_VERSION": "3.5.0",
    "npm_config_userconfig": "<fixture>/user.npmrc", "npm_config_globalconfig": "<fixture>/global.npmrc",
    "npm_config_cache": "<fixture>/cache", "npm_config_offline": "true",
    "npm_config_ignore_scripts": "true", "npm_config_update_notifier": "false",
    "npm_config_logs_max": "0", "npm_config_progress": "false",
}


def trials():
    """[LAW:one-source-of-truth] The same public stimuli specify collection and replay."""
    broken = {**PROJECT, "dependencies": {PACKAGE: VERSION}}
    for route in ("pipes", "merged"):
        for name, manifest in (("clean", PROJECT), ("missing", broken)):
            yield f"{route}/{name}", dict(route=route, manifest=manifest, env={}, argv=["ls", "--json"])
    for mode, flags, env in (
        ("auto", [], {}), ("--no-color", ["--no-color"], {}),
        ("NO_COLOR=0", [], {"NO_COLOR": "0"}), ("NO_COLOR=1", [], {"NO_COLOR": "1"}),
        ("FORCE_COLOR=0", [], {"FORCE_COLOR": "0"}),
    ):
        args = dict(route="split", manifest=broken, env=env, argv=["ls", "--json", *flags])
        yield f"split/{mode}", args
        yield f"display/{mode}", dict(args, writer="log.error", message=LINK)
    for fmt, flags in (("json", ["--json"]), ("human", [])):
        yield f"ptys/{fmt}", dict(route="ptys", manifest=broken, env={},
                                   argv=["ls", *flags, "--color=always"])
    base = dict(route="split", manifest=broken, env={}, argv=["ls", "--json"])
    yield "direct", dict(base, writer="direct", message=LINK)
    yield "fallback", dict(base, writer="log.error", message=FALLBACK)


def require(ok, why):
    if not ok:
        raise ValueError(why)


def read_sink(sink, kind, deadline, prefix_bytes):
    require(all(type(sink[key]) is int for key in ("bytes", "replacements", "end_ns")), "Expected integer counters")
    expected = [80, 24] if kind == "pty" else None
    require(sink["kind"] == kind and sink["grid"] == expected, "Wrong descriptor")
    payload = sink["utf8"]
    require(sink["eof"] is True and len(payload.encode()) == sink["bytes"], "Truncated sink")
    previous = total = 0
    for relative, size in sink["reads"]:
        require(type(relative) is int and type(size) is int and previous <= relative and size > 0, "Unordered reads")
        previous = relative
        total += size
    require(previous <= sink["end_ns"] <= deadline, "Incomplete read")
    require(payload.count("<fixture>") == sink["replacements"] and
            total == sink["bytes"] + sink["replacements"] * (prefix_bytes - len("<fixture>")),
            "Inconsistent raw lengths")
    return payload


def receive(case, request):
    # [LAW:parse-dont-validate] The shared pipe has one transcript, never a guessed partition.
    route = request["route"]
    sinks = {"merged": {"merged": "pipe"}, "pipes": {"stdout": "pipe", "stderr": "pipe"},
             "split": {"stdout": "pipe", "stderr": "pty"}, "ptys": {"stdout": "pty", "stderr": "pty"}}
    require(case["removed"] is True and case["request"] == request, "Changed or unremoved fixture")
    require(case["sinks"].keys() == sinks[route].keys(), "Changed routing")
    result = {}
    for name, kind in sinks[route].items():
        sink = case["sinks"][name]
        result[name] = read_sink(sink, kind, case["elapsed_ns"], case["prefix_bytes"])
    return result


def decoded_escapes(value):
    if isinstance(value, dict):
        return sum(decoded_escapes(k) + decoded_escapes(v) for k, v in value.items())
    if isinstance(value, list):
        return sum(map(decoded_escapes, value))
    return value.count("\x1b") if isinstance(value, str) else 0


def invalid_number(token):
    raise json.JSONDecodeError("Non-JSON number", token, 0)


def report(text, broken):
    item = json.loads(text, parse_constant=invalid_number)
    require(isinstance(item, dict) and PROJECT.items() <= item.items(), "Wrong project")
    if broken:
        require(item["error"]["code"] == "ELSPROBLEMS" and MISSING in item["problems"],
                "Unrelated JSON error")
        dep = item["dependencies"][PACKAGE]
        require(dep["missing"] is True and dep["required"] == VERSION, "Wrong missing dependency")
    else:
        require(not any(item.get(k) for k in ("dependencies", "error", "problems")), "Bad clean control")
    return f"JSON {'missing' if broken else 'clean'}, decoded ESC {decoded_escapes(item)}"


def diagnosis(text):
    lines = SGR.sub("", text).splitlines()
    require("npm error code ELSPROBLEMS" in lines, "Unrelated CLI error")
    return "diagnosis present" if "npm error " + MISSING in lines else "diagnosis absent"


def display(request, sinks):
    metadata = json.loads(sinks["stdout"])
    require(metadata["writer"] == request["writer"] and metadata["message"] == request["message"]
            and metadata["tty"] == [False, True], "Wrong display input")
    stderr = sinks["stderr"]
    line = stderr.removesuffix("\n").removesuffix("\r")
    if request["writer"] == "direct":
        require(line == LINK, "Direct link control failed")
        return "intact OSC 8"
    # [LAW:verifiable-goals] Ignore styling on npm's prefix only. Removing an escape
    # from inside an OSC 8 URI could turn a corrupt destination into the intended one.
    heading, level_name, body = line.split(" ", 2)
    require(SGR.sub("", f"{heading} {level_name}") == "npm error", "No formatter prefix")
    if request["message"] == FALLBACK:
        require(body == FALLBACK, "Unreadable fallback")
        result = "readable label and URL"
    elif body == LINK:
        result = "intact OSC 8"
    elif body == LINK.replace("\x1b", "^["):
        result = "caret escapes, no OSC 8"
    else:
        result = "changed payload, inspect bytes"
    color, level = metadata["enabled"], metadata["level"]
    require(type(color) is bool and (level == "NaN" or type(level) is int and 0 <= level <= 3),
            "Unknown Display colour metadata")
    return f"{result} · stderr enabled {color}, Chalk {level}, SGR {len(SGR.findall(stderr))}"


def summary(record) -> list[str]:
    require("failure" not in record and (record["question"], record["method"]) == ("Q20.1", "M20.1")
            and record["env"] == ENV and record["stdin"] == "devnull"
            and record["cwd"] == "<fixture>/project" and record["user_and_global_npmrc"] == "empty",
            "Invalid npm fixture")
    cases = record["cases"]
    require(cases.keys() == dict(trials()).keys(), "Incomplete npm comparison")
    rows = [f"npm {record['versions']['npm']} · Node {record['node']} · SGR counts at each sink"]
    controls = {}
    for name, request in trials():
        case = cases[name]
        sinks = receive(case, request)
        broken = "dependencies" in request["manifest"]
        status = case["exit"]
        require(type(status) is int and status == int(broken and "writer" not in request),
                f"Unexpected exit for {name}")
        if "writer" in request:
            rows.append(f"{name} · {display(request, sinks)}")
            continue
        route = request["route"]
        stream = sinks["merged" if route == "merged" else "stdout"]
        if "--json" in request["argv"]:
            try:
                result = report(stream, broken)
            except json.JSONDecodeError:
                if not broken or route == "pipes":
                    raise ValueError(f"Invalid JSON control for {name}")
                result = "invalid JSON"
        else:
            require(f"UNMET DEPENDENCY {PACKAGE}@{VERSION}" in SGR.sub("", stream),
                    "Missing human dependency control")
            result = "human tree, unmet dependency"
        if broken:
            result += " · " + diagnosis(sinks["merged" if route == "merged" else "stderr"])
        elif route == "pipes":
            require(not sinks["stderr"], "Unexpected clean diagnostic")
        if route == "merged":
            # Test the recipient above on the entire stream. Also check for a
            # known control report split at line boundaries by diagnostics.
            intact = controls[broken] in stream
            if not intact:
                lines = stream.splitlines(keepends=True)
                require("".join(line for line in lines if not line.startswith("npm error ")) == controls[broken],
                        "Missing control report in shared pipe")
            result += " · report contiguous" if intact else " · report interleaved"
        if route == "pipes":
            controls[broken] = stream
        counts = ", ".join(f"{k} {len(SGR.findall(v))}" for k, v in sinks.items())
        rows.append(f"{name} · exit {status} · {result} · SGR {counts}")
    return rows


if __name__ == "__main__":
    print(*summary(json.loads(Path(sys.argv[1]).read_bytes())), sep="\n")
