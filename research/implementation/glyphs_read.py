"""Compare the installed text planner to live glyph mappings, line rasters and selection sinks."""
from base64 import b64decode
from pathlib import Path
import math
import re
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_records import HERE, ROOT, inputs, load, require, report, digest, same_json
from logical_read import read as earlier_controls

MIXED = '[Aب12سZ]'
VISUAL = 'AאבZ'
ROWS = ['CTRL:x\u0378\u0379xس', 'سس', 'س\u200cس', '\ufeb3\ufeb2', VISUAL]


def order(pairs):
    require(''.join(c for c, _ in pairs) == VISUAL and len({x for _, x in pairs}) == 4 and
            all(math.isfinite(x) for _, x in pairs), 'position control')
    return ''.join(c for c, _ in sorted(pairs, key=lambda pair: pair[1]))


def observe(data):
    require((data['question'], data['method']) == ('Q09.2', 'M09.5') and
            data['tools'] == {p: digest(ROOT/'display'/p) for p in ['faces.py', 'faces.mjs', 'package-lock.json']},
            'registration')
    require(data['system'].startswith('macOS-27.3-') and data['node'] == 'v26.15.0' and
            data['engine'] == '6.0.0' and data['chrome'].startswith('159.') and data['fonttools'] == '4.69.1'
            and data['closed'] is True and data['disconnected'] is True and not data['errors'], 'host')
    faces = data['faces']
    require([f['family'] for f in faces] == ['Menlo', 'Arial Unicode MS'] and
            faces[0]['digest'] != faces[1]['digest'], 'face change')
    for face in faces:
        require(face['loaded'] == 'loaded' and face['configured'].strip('"') == face['family'] ==
                face['mounted'].strip('"') and re.fullmatch('[a-f0-9]{64}', face['digest']), 'mounted font')
        require(face['grid'] == [16, 9] and face['rows'] == ROWS and face['mixed'] == MIXED and
                face['frame'] == '\x1b[2J\x1b[H' + '\r\n'.join(ROWS) + '\x1b[6;13H' + MIXED + '\x1b[9;1HEND'
                and face['buffer'][8][0] == 'END' and face['buffer'][6][1] is True and
                face['selections']['control'] == dict(handled=True, selection='CTRL', copied='CTRL'), 'widget controls')
        screen = face['screen']
        width, height = screen['width'], screen['height']
        red = zlib.decompress(b64decode(screen['red']))
        require(len(red) == width*height and width > 0 and height > 0 and height % 9 == 0 and
                (face['clip']['width'], face['clip']['height']) == (width, height), 'screen size')
        lines = [red[i*width*height//9:(i+1)*width*height//9] for i in range(4)]
        require(all(max(line) for line in lines) and lines[2] != lines[3], 'visible references')
        require(order(face['visual']['reference']) == 'AבאZ', 'paragraph reference')
        require(face['glyphs']['x'] > 0 and face['glyphs']['\u0378'] is None and face['glyphs']['\u0379'] is None,
                'font controls')
        yield dict(joined=lines[1] == lines[3], separate=lines[1] == lines[2], order=order(face['visual']['widget']))


def expected(text, **values):
    facts = dict(decode='supported', glyph='unknown', shaping='unknown', bidi='unknown',
                 selection='unknown', copy='unknown', action=dict(kind='preserve', text=text))
    return {**facts, **values}


def substitute(cause='text.glyph'):
    return dict(kind='ascii', text='?', cause=cause)


def read(record, name='E137'):
    study = (HERE/'D7.4.md').read_text()
    receipt = study.split(f'### {name} archive\n', 1)[1].split('\n#', 1)[0]
    require(any(line.startswith(f"Node {record['node']} passed") and record['sha256'] in line
                for line in receipt.splitlines()), 'archive for '+name)
    old, data = inputs(record, 'Q09.2', 'M09.5', 'glyphs', ['evidence/E57.json', 'evidence/E136.json'],
                       '0.39.0', 'D7.4.md', dispatcher=False)
    cases = record['cases']
    checks = {}
    logical = dict(selection='supported', copy='supported')
    for path, controls in earlier_controls(old).items():
        result = cases['replay'][path]
        checks[path+'/controls'] = all(controls.values())
        checks[path+'/wrapped'] = same_json(result['wrap'], expected(MIXED, **logical))
        checks[path+'/without reference'] = same_json(result['joining'], expected('سس'))
    visuals = list(observe(data))
    checks['coverage change'] = [face['glyphs']['س'] for face in data['faces']] == [None, 1207]
    for index, key in enumerate(['first', 'second', 'unseen']):
        face = data['faces'][min(index, 1)]
        sight = visuals[min(index, 1)]
        result = cases[key]
        known = key != 'unseen'
        prefix = key+'/'
        checks[prefix+'advance'] = same_json(face['advances'], {'x': 1, '\u0378': 1, 'س': 1}) and same_json(
            result['advances'], [[s, dict(cells=1, action='fit')] for s in 'x\u0378س'])
        checks[prefix+'buffer'] = [line[0] for line in face['buffer'][:5]] == ROWS and (
            face['buffer'][5][0] + face['buffer'][6][0] == ' ' * 12 + MIXED)
        for field, text in [('present', 'x'), ('absent', '\u0378'), ('arabic', 'س'), ('prose', 'س')]:
            glyph = face['glyphs'][text] if known else None
            answer = expected(text, glyph='supported' if glyph else 'unknown')
            if known:
                answer['fontGlyph'] = glyph
            if not glyph and field != 'prose':
                answer['action'] = substitute()
            checks[prefix+field] = same_json(result[field], answer)
        for field, text in [('joined', ROWS[1]), ('separate', ROWS[2]), ('mixed', MIXED)]:
            selection = face['selections'][field]
            checks[prefix+field+'/selection'] = selection['selection'] == text
            checks[prefix+field+'/copy'] = selection['handled'] is True and selection['copied'] == text
            answer = expected(text, **logical)
            if known and field == 'joined':
                if sight['joined']:
                    answer['shaping'] = 'supported'
                elif sight['separate']:
                    answer['shaping'] = 'unsupported'
            checks[prefix+field] = same_json(result[field], answer)
        bidi = {'AבאZ': 'supported', VISUAL: 'unsupported'}.get(sight['order'], 'unknown') if known else 'unknown'
        checks[prefix+'visual'] = same_json(result['visual'], expected(VISUAL, bidi=bidi))
    checks['stale'] = same_json(cases['stale'], expected('x', decode='unknown', action=substitute('text.decode')))
    checks['original'] = same_json(cases['original'], expected('س', fontGlyph=None, action=substitute()))
    return checks


if __name__ == '__main__':
    report({name+'/'+key: value for name in ['E137', 'E138', 'E139'] for key, value in read(load(name), name).items()})
