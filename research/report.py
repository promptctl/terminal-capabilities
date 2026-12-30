"""Read the published studies without a terminal, emulator, network or detector."""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# Isolated Python omits the script directory. Load only the sibling offline readers.
if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(ROOT))

# [LAW:one-way-deps] Both entry points compose offline readers without importing collectors.
if __package__:
    from . import read_clients, read_delivery, read_editor, read_fzf, read_ink, read_native, read_npm, read_sync
    from .foundations.catalogue import STUDIES
    from .implementation.description_read import read as description
else:
    import read_clients, read_delivery, read_editor, read_fzf, read_ink, read_native, read_npm, read_sync
    from foundations.catalogue import STUDIES
    from implementation.description_read import read as description

# Each use is a candidate inference with a named reader. Recheck it if the finding changes.
INDEX = {
    "F01": (["Q01.1", "Q01.2"], ["E01", "E02", "E03", "E53"], "Theme selection · scope samples to a pane"),
    "F02": (["Q02.1"], ["E04", "E08"], "Link fallback · keep the destination when activation is uncertain"),
    "F03": (["Q03.1"], ["E04", "E08"], "Editor diagnostics · check inverse as well as underline"),
    "F44": (["Q02.1", "Q03.1"], ["E39"], "Second parser · separate native link scope and changed styles"),
    "F46": (["Q02.1", "Q03.1"], ["E41"], "Development renderer · compare activation with cleared cells and pixels"),
    "F47": (["Q14.1"], ["E42"], "Picker · check paste restoration before an editor can change the mode"),
    "F04": (["Q04.1"], ["E05"], "CLI policy · evaluate each operation per writer"),
    "F42": (["Q04.1"], ["E37b", "E37c"], "Installed CLI · compare link advice with the bytes on each writer"),
    "F43": (["Q04.1"], ["E38", "E38b"], "Colour policy · a force request changes encoding without proving capability"),
    "F05": (["Q05.1"], ["E06", "E07"], "Input owners · distinguish reset, unrecognised and silent"),
    "F06": (["Q06.1"], ["E11", "E12"], "Input owners · check attribution before reusing a reply shape"),
    "F45": (["Q06.1"], ["E40"], "Handoff · a skipped request can still leave bytes in the successor’s line"),
    "F48": (["Q06.1"], ["E43"], "Installed renderer · inspect incoming keys and post-exit flags separately"),
    "F07": (["Q07.1"], ["E09"], "Version catalogue · verify the installed build separately"),
    "F08": (["Q08.1"], ["E13", "E14"], "Shared panes · evaluate each display and the common input separately"),
    "F49": (["Q08.1"], ["E44"], "Installed clients · preserve the destination on a mixed audience"),
    "F09": (["Q09.1"], ["E07"], "Text layout · check wrapping and glyphs on the target"),
    "F50": (["Q13.1"], ["E45"], "Warp · distinguish direct replies from pane state and observed paint"),
    "F51": (["Q13.1"], ["E46a", "E46b", "E46c", "E46d", "E46e", "E46f", "E46g"],
            "Composited desktop · verify client coordinates and later replies separately"),
    "F52": (["Q13.1"], ["E47a", "E47b", "E47c"],
            "Editor · pair the live guest with the widget and check the actual callback after replacement"),
    "F53": (["Q13.1"], ["E48b"], "Windows and WSL · check the foreground writer against the visible grid"),
    "F54": (["Q07.1"], ["E49c"], "Separate a local lookup from delivery to the PTY"),
    "F55": (["Q05.2"], ["E50"], "Named advertisements · measure the visible mark separately"),
    "F56": (["Q16.2"], ["E51"], "Position · preserve the reported coordinate system and wrap state"),
    "F57": (["Q06.1"], ["E52"], "Deadline · account for the next reader after timeout"),
    "F58": (["Q03.1", "Q18.1"], ["E54"], "Distinguish encoding, stored attributes and visible colour"),
    "F59": (["Q18.2"], ["E55"], "Recover the actual palette entry after interruption"),
    "F60": (["Q09.1"], ["E56a", "E56b"], "Measure the same sample on each grid"),
    "F61": (["Q09.2"], ["E57"], "Compare a widget copy to logical text and separate ink controls"),
    "F62": (["Q16.1"], ["E58b"], "Retain each grid through a delayed resize"),
    "F63": (["Q14.1"], ["E59"], "Recover the original buffer and cursor on interruption"),
    "F64": (["Q22.1"], ["E60"], "Keep reply timing independent of frame close and paint"),
    "F67": (["Q17.1"], ["E63"], "Resample focus and paste state on resume"),
    "F19": (["Q19.1"], ["E10"], "Caller study · verify the application decision on the installed build"),
    "F20": (["Q20.1"], ["E15"], "CLI output · check the formatter and the final sink"),
    "F21": (["Q21.1"], ["E16"], "Shell widgets · test the next paste after accept and cancel"),
    "F22": (["Q22.1"], ["E17"], "Frame scheduling · avoid a wait that blocks release"),
    "F23": (["Q23.1"], ["E18"], "Frameworks · observe the input hook, host flags and cleanup writers"),
    "F24": (["Q24.1"], ["E19"], "Input readiness · verify echo before requesting a reply"),
    "F25": (["Q25.1"], ["E20"], "Shell integration · observe what the returning editor actually accepts"),
    "F71": (["Q12.1"], ["E67"], "Require a progress recipient for update and clear"),
    "F72": (["Q12.2"], ["E68"], "Check presentation, activation return and dismissal separately"),
    "F73": (["Q14.1"], ["E69", "E69b"], "Recover only the changed surface"),
    "F74": (["Q14.1"], ["E70"], "Distinguish text cursor recovery from pointer recovery"),
    "F75": (["Q15.1"], ["E71"], "Preserve shell ownership, status and disclosure boundaries"),
    "F65": (["Q17.1"], ["E61d", "E61g", "E61j"], "Check host keys, public callbacks and the actual application slave"),
    "F66": (["Q17.1"], ["E62d", "E62f"], "Observe encoding, tracking and units independently after resize"),
    "F68": (["Q20.1"], ["E64", "E77"], "Preserve machine output and diagnosis through a real logger"),
    "F69": (["Q06.1", "Q14.1"], ["E65", "E65b", "E65c", "E78", "E78b", "E78c"], "Keep the first frame, input dispatcher and next line independent"),
    "F70": (["Q08.1"], ["E66", "E66b", "E66c", "E79", "E79b", "E79c"], "Reassess a changed client at the same size"),
    "F76": (["Q10.1"], ["E72"], "Require visible Sixel support past the relay"),
    "F77": (["Q10.1"], ["E73d"], "Distinguish quiet image placement from rejection"),
    "F78": (["Q10.1"], ["E74"], "Check inline string size and receiver assembly"),
    "F79": (["Q11.1"], ["E75"], "Separate tmux policy, capability, wrapping and provider"),
    "F80": (["Q11.1"], ["E76"], "Do not infer a read grant from a copy or empty response"),
    "F81": (["Q27.1"], ["E80"], "Renderer · separate inferred choices from supplied support"),
    "F82": (["Q28.1"], ["E81"], "Check the fallback on the same recipient"),
    "F83": (["Q28.1"], ["E82", "E82b"], "Diagnostic writer · preserve the report and deliver one human line"),
    "F84": (["Q28.1"], ["E83"], "Foreground keyboard · select a binding and preserve queued input"),
    "F85": (["Q28.1"], ["E84"], "Fallback corrections · preserve the reason and the original report"),
    "F86": (["Q07.1"], ["E85", "E85b", "E85c", "E85d", "E85e", "E85f"], "Link identity · bind the actual display before inferring parsing"),
    "F87": (["Q02.1"], ["E86", "E86b", "E87", "E87b", "E87c"], "tmux · check native and wrapped labels per client"),
    "F88": (["Q29.1"], ["E88", "E88b", "E89", "E89b", "E90"], "Correction · replay one hyperlink rule and trace its withdrawal"),
    "F89": (["Q04.1"], ["E91", "E91b", "E91c", "E91d", "E91e"], "Colour · compare declared, measured and requested depth per writer"),
    "F90": (["Q30.1"], ["E92", "E92b", "E92c", "E92d"], "Colour · follow a diagnostic through formatter, conversion and pager"),
    "F91": (["Q13.1"], ["E93", "E93b", "E93c", "E93d", "E93e", "E93f"], "Writer · choose VT controls from the selected Windows output"),
    "F92": (["Q13.1"], ["E94","E94b","E94c"], "Writer · separate the descriptor from the widget and callback"),
    "F93": (["Q20.1"], ["E95","E95b","E95c", "E95d"], "Diagnostic · select the actual writer before composing logger effects"),
    "F94": (["Q13.1"], ["E96","E97b","E98","E99","E99b"], "Writer · foreground VT before and after resize"),
    "F95": (["Q03.1"], ["E100","E100b","E101","E101b"], "Underline shapes on four paths"),
    "F96": (["Q03.1"], ["E102","E103","E103b","E103c"], "Independent line colour and reset"),
    "F97": (["Q03.1"], ["E104","E104b","E105","E105b","E105c"], "A linked diagnostic and its clean neighbours"),
    "F98": (["Q31.1"], ["E106","E106b","E107","E107b"], "Current registration and displayed link"),
    "F99": (["Q31.1"], ["E108","E109","E109b","E109c","E110","E109d","E109e","E109f","E110b"], "Competing actions under a stationary pointer"),
    "F100": (["Q01.3"], ["E111","E112"], "Independent defaults on each surface"),
    "F101": (["Q18.1"], ["E113","E113b"], "Theme selection on the current surface"),
    "F102": (["Q18.2"], ["E114","E115","E115b","E115c"], "Indexed palette readback and explicit recovery"),
    "F103": (["Q32.1"], ["E116","E116b","E116c","E116d","E116e"], "Ownership and interrupted appearance changes"),
    "F104": (["Q32.1"], ["E117","E117b","E117c","E118"], "Preview paint and a competing owner"),
    "F105": (["Q01.4"], ["E119","E120","E121","E122","E123","E124","E125","E126","E127"], "CLI defaults and handoff to the next reader"),
    "F106": (["Q16.1", "Q16.2"], ["E51", "E58b", "E128", "E129"], "Select the current grid of the actual recipient"),
    "F107": (["Q09.1"], ["E130","E130b","E131","E132","E133"], "Calibrate interior advance separately from edge behaviour"),
    "F108": (["Q09.2","Q16.1"], ["E134","E135"], "Shared layout and logical copy through resize"),
    "F109": (["Q09.2"], ["E57","E136","E137","E138","E139"], "Font coverage, shaping, display order and logical text"),
    "F110": (["Q14.1"], ["E59","E140","E141","E142"], "Detect reversible cursor and screen controls"),
    "F111": (["Q14.1","Q16.2"], ["E51","E59","E143","E144","E145","E146"], "Scroll regions and retained history"),
    "F112": (["Q03.1"], ["E54","E104","E147","E148"], "Nested attributes and selective resets"),
    "F113": (["Q14.1","Q09.2","Q03.1"], ["E135","E142","E146","E148","E149","E150"], "Renderer frame decisions and recovery"),
    "F114": (["Q30.1"], ["E151"], "Renderer adoption and remaining host checks"),
    "F115": (["Q17.1"], ["E152", "E152b"], "Keyboard bindings from delivered events"),
    "F116": (["Q06.1"], ["E153", "E153b", "E153c"], "One dispatcher through a reader change"),
    "F117": (["Q22.1"], ["E154", "E154b", "E154c"], "First paint and the next probe window"),
    "F118": (["Q17.1"], ["E155", "E155b", "E155c"], "Picker ownership and the next accepted line"),
    "F119": (["Q17.1"], ["E156", "E156b", "E156c"], "Pointer events at the editor target"),
    "F120": (["Q30.1"], ["E157", "E157b"], "One connection across input, repaint and replacement"),
    "F121": (["Q05.3"], ["E158", "E158b", "E158c", "E159", "E159b", "E159c"], "Ordered layer delivery and native responder"),
    "F122": (["Q08.1"], ["E160", "E160b", "E160c"], "Shared and private delivery choices"),
    "F123": (["Q30.1"], ["E161", "E161b"], "Same-size audience replacement through a borrowed dispatcher"),
    "F124": (["Q06.1"], ["E162", "E162b", "E162c"], "Repeatable remote PTY, paint and reply timing"),
    "F125": (["Q10.1"], ["E163", "E163b", "E163c", "E163d"], "Per-operation graphics evidence and usable preview"),
    "F128": (["Q10.1"], ["E166", "E166d"], "Kitty frame progression, composition and anchor cells"),
    "F127": (["Q10.1"], ["E165d"], "Preview placement, replacement and cleanup"),
    "F126": (["Q10.1"], ["E164", "E164b", "E164c"], "Receiver reference access and framed image transfer"),
}
# [LAW:one-source-of-truth] A reused stimulus can change a finding without answering its question.
CONTROLS = {"F08": "E04", "F23": "E17", "F24": "E18", "F25": "E16", "F81": "E78", "F82": "E78"}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def trace(index, records, questions, methods, findings, superseded, controls, studies=()):
    answered = set(studies)
    for finding, (ids, evidence, use) in index.items():
        if finding not in findings:
            raise ValueError(f"Missing finding {finding}")
        inputs = set()
        for key in evidence:
            item = records[key]
            if item["method"] not in methods:
                raise ValueError(f"Missing method for {key}")
            scope = set(item.get("questions") or [item["question"]])
            if not scope.intersection(ids) or not scope <= questions:
                raise ValueError(f"Question mismatch for {key}")
            inputs.update(scope)
        if not set(ids) <= inputs:
            raise ValueError(f"Missing evidence for {finding}")
        if finding in superseded:
            successor = superseded[finding]
            if successor not in index or successor in superseded:
                raise ValueError(f"Missing current successor for {finding}")
            use = f"Superseded by {successor}. Recheck {use}"
        else:
            answered.update(ids)
        sources = ", ".join(key + "/" + records[key]["method"] for key in evidence)
        if finding in controls:
            key = controls[finding]
            method = records[key]["method"]
            if method not in methods:
                raise ValueError(f"Missing control method for {key}")
            sources = f"Control {key}/{method} · {sources}"
        yield f"{sources} → {' + '.join(ids)} → {finding} → {use}"
    if missing := questions - answered:
        yield "No retained comparison yet · " + ", ".join(sorted(missing))


def activation(row):
    if row is None:
        return "unobserved"
    clicks = row["activations"]
    if row["clicked"] != "[there]" or len(clicks) != 7 or clicks[0] or clicks[-1]:
        raise ValueError("Missing or activated bracket control")
    hits = sum(destinations == ["https://example.org"] for destinations in clicks[1:-1])
    other = sum(bool(destinations) for destinations in clicks) - hits
    return f"{hits}/5 exact, {other} other"


def field_comparison(native, ink, echo):
    # [LAW:single-enforcer] Only the comparison sees both the executable and the child
    # terminal observed by all three studies. Each reader checks its own run.
    def terminal(run):
        child = run["child"]
        return run["gui_sha256"], child["version"], child["grid"], child["term"]

    host = terminal(ink)
    if (native["config"] != ink["config"] or native["recorder_sha256"] != ink["shared_sha256"]
            or not any(terminal(run) == host for run in native["runs"])):
        raise ValueError("Ink and native host controls differ")
    # [LAW:verifiable-goals] M24.1 changes ECHO while keeping the M23.2 application fixed.
    controls = ("config", "node", "inputs", "versions", "shared_sha256")
    if terminal(echo) != host or any(ink[key] != echo[key] for key in controls):
        raise ValueError("Echo contrast changed host or caller")
    yield from read_native.summary(native)
    yield from read_ink.summary(ink)
    yield from read_ink.summary(echo)


def report(root):
    files = root / "evidence"
    data = {file.stem: json.loads(file.read_text()) for file in files.glob("E*.json")}
    questions = set(re.findall(r"^(?:#{2,3} |\| )(Q\d+\.\d+)", (root / "questions.md").read_text(), re.M))
    procedures = (root / "README.md").read_text() + "\n" + (root / "comparisons.md").read_text()
    methods = set(re.findall(r"^## .*?(M\d+\.\d+[a-z]?)$", procedures, re.M))
    findings = set(re.findall(r"^## (F\d+)$", (root / "findings.md").read_text(), re.M))
    yield "Evidence → question → finding → candidate use"
    for study in STUDIES:
        if study.question not in questions:
            raise ValueError(f"Missing question {study.question}")
        yield study.trace(root / "foundations")
    yield from trace(INDEX, data, questions, methods, findings, {}, CONTROLS,
                     (study.question for study in STUDIES))
    yield "Replay each foundations reader with python3 -I research/foundations/catalogue.py --details"
    entry = description(data["E49c"])
    yield f"Installed description · {entry['colors']} colours · {entry['frames']} intact PTY frames"
    yield "\nMeasured backgrounds, OSC 11 reply bytes"
    for key in ("E01", "E02", "E03", "E53"):
        run = data[key]
        for case in ("control", "configured", "alternate"):
            if case in run:
                obs = run[case]
                yield f"{key} tmux {obs['tmux']} {obs['window_style']} {obs['reply_hex'] or 'silent'}"

    frames, browser = data["E04"], data["E08"]
    if browser["input_sha256"] != digest(files / "E04.json") or browser["screenshot_sha256"] != digest(files / "E08.png"):
        raise ValueError("Browser observations do not belong to these artefacts")
    yield (f"\nClient bytes and host effects · {frames['tmux']}, {frames['screen']}, "
           f"xterm.js {browser['engine']}, Chrome {browser['chrome']}")
    for frame, row in zip(frames["frames"], browser["rows"], strict=True):
        path = (frame["host"] + " " + frame["features"]).strip()
        if path != row["path"] or frame["client_exit"] != 0 or not frame["acknowledged"]:
            raise ValueError("Invalid frame or path mismatch")
        raw = bytes.fromhex(frame["frame_hex"])
        target = raw.count(b"https://example.org")
        # The control letters delimit the raw transition. Grid interpretation stays in the emulator.
        transition = re.search(rb"P\x1b\[4mU(.*?)C", raw, re.DOTALL)
        controls = repr(transition[1]) if transition else "unclassified"
        yield f"{path} · U to C {controls}, URL occurrences {target}, label clicks {activation(row)}"

    detectors = data["E05"]
    yield f"\nDetector output · Node {detectors['capture']['runtime']} · level/bits, links, interactive"
    for row in detectors["rows"]:
        values = []
        for name in ("stdout", "stderr"):
            writer = row["measured"]["writers"][name]
            bits = writer["colorDepthBits"]
            values.append(f"{name} {writer['colorLevel']}/{bits if bits is not None else '-'} "
                          f"{writer['links']} {writer['interactive']}")
        yield row["id"] + " · " + " · ".join(values)

    pty, parser = data["E06"], data["E07"]
    yield f"\nReplies · {pty['tools']['tmux_version']}, {pty['tools']['screen_version']}, headless {parser['engine']}"
    paths = {case["case"]: case["child"]["probes"] for case in pty["cases"]}
    for case in pty["cases"]:
        if not (case["setup"]["cleanup_verified"] and case["child"]["restored"] and case["child"]["tty_pair"]):
            raise ValueError(f"Failed PTY controls for {case['case']}")
        for p in case["child"]["probes"]:
            if p["window_ms"] != 150 or p["elapsed_ns"] < 150_000_000:
                raise ValueError(f"Invalid window for {p['name']}")
            if p["received_bytes"] != len(bytes.fromhex(p["reply_hex"])):
                raise ValueError(f"Truncated reply for {p['name']}")
    yield "Order · " + ", ".join([*paths, "headless"])
    for probes in zip(*paths.values(), parser["probes"], strict=True):
        if len({bytes.fromhex(probe["request_hex"]) for probe in probes}) != 1:
            raise ValueError("Stimuli differ between responders")
        yield probes[0]["name"] + " · " + " | ".join(
            repr(bytes.fromhex(p["reply_hex"])) if p["reply_hex"] else "silent" for p in probes)
    yield "Cursor after A · " + repr(bytes.fromhex(parser["cursorControl"][1]["reply_hex"]))
    yield "Paste control · " + " → ".join(repr(bytes.fromhex(p["reply_hex"])) for p in parser["pasteMode"][::2])
    for sample in parser["samples"]:
        x, y = sample["origin"]["cursor"]
        end, row = sample["result"]["cursor"]
        if x or y != row:
            raise ValueError("Not a fresh line or sample wrapped")
        yield f"{sample['text']} · {end - x} cells"

    yield "\nHandoff · direct and same-host SSH · scripted endpoint"
    yield from read_delivery.summary(data["E11"])
    yield from read_sync.summary(data["E12"])
    yield "\nClient changes · replay cell scope separately with display/clients.mjs"
    control = (files / (CONTROLS["F08"] + ".json")).read_bytes()
    for key in ("E13", "E14"):
        yield from read_clients.summary(data[key], control)

    yield "\nApplications · final sinks, next input owner and native host"
    yield from read_npm.summary(data["E15"])
    yield from read_fzf.summary(data["E16"])
    yield from field_comparison(data[CONTROLS["F23"]], data[CONTROLS["F24"]], data["E19"])
    yield from read_editor.summary(data["E20"], (files / (CONTROLS["F25"] + ".json")).read_bytes())

    yield "\nSource only · named entries at the pinned revisions"
    for pair in data["E09"]["pairs"]:
        for side in pair["versions"]:
            yield (f"{pair['repo']} {side['tag']} {side['commit']} {pair['path']} "
                   f"at {side['anchor_line']} · {side['hits']}")

    yield "Source only · reviewed caller files"
    for source in data["E10"]["sources"]:
        yield "https://github.com/{repo}/blob/{commit}/{path}".format(**source)


if __name__ == "__main__":
    print("\n".join(report(ROOT)))
