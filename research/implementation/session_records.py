"""Replay a packed session study with its exact collector, dispatcher and source archive."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from link_records import ROOT, HERE, digest, installed, require, same_json


def load(name):
    return json.loads((ROOT/'evidence'/f'{name}.json').read_bytes())


def inputs(trial, question, method, name, files, version, study, *, dispatcher=True):
    tools = [HERE/'session_trial.py']
    if dispatcher:
        tools.append(ROOT.parent/'test/probe-host.mjs')
    require(trial['tools'] == {p.name: digest(p) for p in tools} and trial['elapsed_ns'] > 0, 'tools')
    return installed(trial, question, method, name, files, version, study)


def report(checks):
    challenged = [key for key, ok in checks.items() if not ok]
    print(len(checks), 'checks. Challenged', challenged)
    sys.exit(bool(challenged))
