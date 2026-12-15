"""Replay E52 and rederive its measured and forced timing separately."""
import hashlib
import json
from math import ceil
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
PASTE = bytes.fromhex('1b5b3230307e1b5b3f30751b5b3230317e')
CASES = {
    'prompt': ('single', 0), 'near-deadline': ('single', 180),
    'after-deadline': ('single', 220), 'silence': ('single', None),
    'declined': ('single', None), 'pending-write': ('single', None),
    'held-frame': ('single', 180), 'shared-subscribers': ('shared', 0),
    'independent-requests': ('independent', 0),
}


def percentile(values, p):
    ordered = sorted(values)
    return ordered[ceil(p * len(ordered)) - 1] if ordered else None


def _events(trial):
    events = trial['events']
    times = [event['at'] for event in events]
    if any(type(value) not in (int, float) for value in times) or times != sorted(times):
        raise ValueError('event clock ordering failed')
    return events


def _successor_control(trial, events):
    actual = bytes.fromhex(trial['successorHex'])
    observed = b''.join(bytes.fromhex(event['hex']) for event in events
                        if event['event'] == 'successor-read')
    if observed != actual:
        raise ValueError('successor transcript disagrees with reader events')
    # [LAW:single-enforcer] A selector can serve two subscribers. Count its actual wire response once.
    received = {}
    for outcome in trial['outcomes']:
        if outcome['kind'] == 'reply':
            timing = outcome['timing']
            key = outcome['key']
            if received.setdefault(key, timing) != timing:
                raise ValueError('shared reply has inconsistent timing')
    frames = {b'\x1bP1+r544e=7063746c\x1b\\': 'capability/TN',
              b'\x1bP1+r524742=333233323332\x1b\\': 'capability/RGB'}
    late, flights = [], []
    for event in events:
        if event['event'] != 'response-released':
            continue
        raw = bytes.fromhex(event['replyHex'])
        if raw not in frames:
            raise ValueError('unexpected wire reply')
        timing = received.pop(frames[raw], None)
        if timing is None:
            late.append(raw)
        else:
            if not timing['sentAt'] <= event['at'] <= timing['receivedAt'] <= trial['completedAt']:
                raise ValueError('release outside the measured interval')
            flights.append(timing['receivedAt'] - timing['sentAt'])
    if received:
        raise ValueError('reply outcome has no released response')
    expected = b'a' + PASTE + b'b' + b''.join(late) + b'NEXT'
    if actual != expected:
        raise ValueError('successor input control failed')
    return flights, len(late)


def read(record):
    if (record.get('evidence'), record.get('method'), record.get('questions')) != (
            'E52', 'M06.4', ['Q06.1']):
        raise ValueError('wrong evidence registration')
    settings = record['settings']
    if (settings['budgetMs'] != 200 or settings['cohortPerCondition'] != 10 or
            settings['execution'] != 'serial' or settings['pasteHex'] != PASTE.hex()):
        raise ValueError('budget or cohort registration changed')
    if hashlib.sha256(Path(__file__).with_name('latency.mjs').read_bytes()).hexdigest() != record['collectorSha256']:
        raise ValueError('wrong measurement tool')
    for prior in record['priorRecords']:
        path = ROOT / prior['path']
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != prior['sha256']:
            raise ValueError(f"prior record changed: {prior['path']}")
    # [LAW:verifiable-goals] Reuse the registered parsers for the measured PTY and parser controls.
    if str(ROOT / 'research') not in sys.path:
        sys.path.insert(0, str(ROOT / 'research'))
    from read_delivery import latency as delivery_latency
    from read_sync import summary as sync_summary
    e11 = json.loads((ROOT / 'research/evidence/E11.json').read_bytes())
    e12 = json.loads((ROOT / 'research/evidence/E12.json').read_bytes())
    prior_summary = {
        'E11_direct': delivery_latency(e11['paths']['direct']['trials']['latency']),
        'E11_ssh': delivery_latency(e11['paths']['ssh']['trials']['latency']),
        'E12': list(sync_summary(e12)),
    }
    groups = {}
    successor_controls = {}
    for trial in record['trials']:
        condition, shape = trial['condition'], trial['shape']
        if condition not in CASES or CASES[condition] != (shape, trial['delayMs']):
            raise ValueError('condition or shape control failed')
        events = _events(trial)
        outcomes = trial['outcomes']
        count = 2 if shape in ('shared', 'independent') else 1
        if len(outcomes) != count:
            raise ValueError('outcome count does not match subscription shape')
        writes = [event for event in events if event['event'] == 'caller-write']
        if [event['text'] for event in writes] != ['READY\n', 'DONE ' + ','.join(o['kind'] for o in outcomes) + '\n']:
            raise ValueError('caller output control failed')
        sent = [event for event in events if event['event'] == 'request-sent']
        expected_sends = 0 if condition in ('declined', 'pending-write') else (2 if shape == 'independent' else 1)
        if len(sent) != expected_sends or trial['requestHex'] != [event['requestHex'] for event in sent]:
            raise ValueError('request count or wire transcript failed')
        if any(event['requestHex'] not in settings['requestsHex'] for event in sent):
            raise ValueError('unexpected request bytes')
        releases = [event for event in events if event['event'] == 'response-released']
        if condition in ('silence', 'declined', 'pending-write') and releases:
            raise ValueError('unexpected response in negative control')
        for outcome in outcomes:
            if outcome['kind'] == 'reply':
                timing = outcome.get('timing')
                if not isinstance(timing, dict) or not all(isinstance(timing.get(k), (int, float)) for k in ('sentAt', 'receivedAt')):
                    raise ValueError('reply missing measured timing')
                if timing['receivedAt'] < timing['sentAt']:
                    raise ValueError('reply timing reversed')
            elif 'timing' in outcome:
                raise ValueError('non-reply outcome invented reply timing')
        cleanup = trial['cleanup']
        if (cleanup != {'claimReleased': True, 'deadlineTimers': 0, 'responderTimers': 0,
                        'inputPending': 0, 'pasting': False, 'frameOpen': False}):
            raise ValueError('host cleanup control failed')
        flights, late_count = _successor_control(trial, events)
        key = condition + '/' + shape
        successor_controls[key] = successor_controls.get(key, 0) + 1
        elapsed = trial['completedAt'] - trial['startAt']
        ready_at = writes[0]['at']
        if elapsed != trial['elapsedMs'] or not trial['startAt'] <= ready_at <= trial['completedAt'] <= writes[1]['at']:
            raise ValueError('caller interval')
        if ''.join(w['hex'] for w in writes) != trial['callerOutputHex']:
            raise ValueError('caller sink')
        groups.setdefault(key, []).append({
            'caller_result_ms': elapsed,
            'first_useful_write_ms': ready_at - trial['startAt'],
            'reply_flights_ms': flights,
            'outcomes': [o['kind'] for o in outcomes],
            'round_trips': len(flights),
            'request_sends': len(sent),
            'late_responses': late_count,
        })
    if {row['condition'] for row in record['trials']} != set(CASES):
        raise ValueError('condition cohort missing')
    summary = {}
    for key, rows in sorted(groups.items()):
        if len(rows) != settings['cohortPerCondition']:
            raise ValueError('cohort sample count mismatch')
        elapsed = [row['caller_result_ms'] for row in rows]
        first_useful = [row['first_useful_write_ms'] for row in rows]
        flights = [value for row in rows for value in row['reply_flights_ms']]
        kinds = [kind for row in rows for kind in row['outcomes']]
        summary[key] = {
            'n': len(rows), 'caller_result_samples': len(elapsed),
            'caller_result_p50_ms': percentile(elapsed, .5), 'caller_result_p95_ms': percentile(elapsed, .95),
            'first_useful_write_p50_ms': percentile(first_useful, .5),
            'first_useful_write_p95_ms': percentile(first_useful, .95),
            'reply_flight_samples': len(flights), 'reply_flight_p50_ms': percentile(flights, .5),
            'reply_flight_p95_ms': percentile(flights, .95),
            'outcomes': {kind: kinds.count(kind) for kind in sorted(set(kinds))},
            'request_count': sum(row['request_sends'] for row in rows),
            'completed_round_trips': sum(row['round_trips'] for row in rows),
            'late_responses': sum(row['late_responses'] for row in rows),
            'successor_control_passes': successor_controls[key],
        }
    return {'cohorts': summary, 'retained_measurements': prior_summary,
            'interpretation': 'E52 controlled-host timings are reported separately from real PTY, parser, application and paint records'}


if __name__ == '__main__':
    for arg in sys.argv[1:]:
        print(json.dumps(read(json.loads(Path(arg).read_bytes())), sort_keys=True))
