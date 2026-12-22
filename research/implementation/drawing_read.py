"""Offline checks shared by the independent installed drawing comparisons."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_records import HERE, ROOT, installed, load, require, same_json, report, digest


def inspect(record, name, study, caller, version, question, method, sources=(), helpers=()):
    files = ['display/package-lock.json', *sources]
    installed(record, question, method, caller, files, version, study)
    receipt = (HERE/study).read_text().partition(f'### {name} archive\n')[2].partition('\n#')[0]
    require(any(line.startswith(f"Node {record['node']} passed") and record['sha256'] in line
                for line in receipt.splitlines()), 'archive for '+name)
    tools = [HERE/'drawing.py', HERE/'d14/widget.mjs', *[HERE/p for p in helpers]]
    require(record['tools'] == {p.name: digest(p) for p in tools}, 'tools')
    result = record['result']
    require(record['system'].startswith('macOS-27.3-') and record['node'] == 'v26.15.0' and
            result['chrome'] == '159.0.8154.113' and result['engine'] == '6.0.0' and
            result['closed'] is True and result['disconnected'] is True and result['errors'] == [] and
            0 < record['elapsed_ns'] < 60_000_000_000, 'observer')
    return result['cases']


def replay(reader, names):
    report({name+'/'+key: value for name in names for key, value in reader(load(name), name).items()})
