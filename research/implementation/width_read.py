"""Replay E56b's raw cursor advance observations independently of xterm.js."""
import json
from pathlib import Path
import re
import sys

TEXTS = {'ascii': 'x', 'combining': 'e\u0301', 'middle_dot': '·', 'wide': '中',
         'heart_text': '❤\ufe0e', 'heart_emoji': '❤\ufe0f', 'flag': '🇺🇸', 'zwj': '👩‍💻'}
CPR = b'\x1b[6n'


def _position(reply):
    match = re.fullmatch(rb'\x1b\[(\d+);(\d+)R', bytes.fromhex(reply))
    if not match:
        raise ValueError('cursor reply missing or malformed')
    return [int(match[2]), int(match[1])]


def read(record):
    if (record.get('evidence'), record.get('question'), record.get('method')) != ('E56b', 'Q09.1', 'M09.1'):
        raise ValueError('wrong evidence registration')
    if record.get('grid') != [80, 24] or record.get('engine_version') != '6.0.0' or not record.get('unicode_version'):
        raise ValueError('engine, Unicode or geometry control failed')
    for key in ('control_initial', 'control_final'):
        row = record[key]
        if bytes.fromhex(row['sent_hex']) != b'\x1b[3;7H' + CPR or _position(row['reply_hex']) != [7, 3]:
            raise ValueError('cursor position control failed')
    mode = record['decrqm_2027']
    if bytes.fromhex(mode['sent_hex']) != b'\x1b[?2027$p' or not mode['reply_hex']:
        raise ValueError('DECRQM 2027 control failed')
    if record['cleanup'] != {'terminal_disposed': True}:
        raise ValueError('terminal cleanup failed')
    expected = {(name, col) for name in TEXTS for col in (1, 80)}
    samples = {}
    for row in record['samples']:
        key = (row['name'], row['column'])
        if key not in expected or key in samples or row['text'] != TEXTS[row['name']]:
            raise ValueError('sample identity or order control failed')
        text = row['text'].encode('utf8')
        sent = b'\x1b[5;' + str(row['column']).encode() + b'H' + text + CPR
        if bytes.fromhex(row['utf8_hex']) != text or bytes.fromhex(row['sent_hex']) != sent:
            raise ValueError('stimulus bytes changed')
        if bytes.fromhex(row['next_sent_hex']) != b'Y' + CPR:
            raise ValueError('next-printable control failed')
        samples[key] = {'after_text': _position(row['reply_hex']),
                        'after_next': _position(row['next_reply_hex']),
                        'cursor_after_text': row['cursor'], 'cursor_after_next': row['next_cursor']}
        if [samples[key]['after_text'][0] - 1, samples[key]['after_text'][1] - 1] != row['cursor']:
            raise ValueError('text cursor and CPR disagree')
        if [samples[key]['after_next'][0] - 1, samples[key]['after_next'][1] - 1] != row['next_cursor']:
            raise ValueError('sentinel cursor and CPR disagree')
    if set(samples) != expected:
        raise ValueError('sample matrix incomplete')
    return {'unicode_version': record['unicode_version'], 'grid': record['grid'],
            'samples': {f'{name}@{column}': value for (name, column), value in sorted(samples.items())},
            'interpretation': 'measured cursor positions in xterm.js grid; no visible glyph or segmentation claim'}


if __name__ == '__main__':
    for arg in sys.argv[1:]:
        print(json.dumps(read(json.loads(Path(arg).read_bytes())), sort_keys=True))
